"""Reconcile raw sequences, feature inputs and frozen bundle without training a model."""

import csv
import hashlib
import itertools
import json
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash, load_corpus, playlists, windows
from data_pipeline.sequence_audit import contiguous_runs
from deployment.service import DEFAULT_BUNDLE, FREEZE, FREEZE_SHA, load_release
from experiments.cross_cohort import memberships
from experiments.raw_rebuild import REFERENCE, SOURCES
from experiments.retrieval_controls import tag_indexes
from mlops.bundle import contract, require

COLD = Path("data/processed/unseen_catalog_v1/metadata_only_ids.csv")
CATALOG = DEFAULT_BUNDLE / "catalog.csv"
REPLAY = Path("experiments/results/raw_rebuild_v1_d43f516a/run_metadata.json")
ARCHIVE = Path(SOURCES["aotm"])
GRAPH = Path("data/processed/neptune_v1")
GRAPH_RECORD = Path("experiments/results/graph_export_v1/manifest.json")


def frozen_service(device="cpu"):
    require(file_hash(FREEZE) == FREEZE_SHA, "Freeze hash")
    baseline = json.loads(FREEZE.read_text())["commit"]
    paths = [
        "data_pipeline",
        "retrieval",
        "evaluation",
        "mlops",
        "experiments/*.py",
        "configs/release_v1.json",
    ]
    subprocess.run(["git", "diff", "--quiet", baseline, "--", *paths], check=True)
    require(
        not subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard", "--", *paths]
        ),
        "Untracked frozen source",
    )
    return load_release(device=device).service


def source_hashes():
    prior = json.loads(REPLAY.read_text())["source_and_catalog_sha256"]
    sources = {
        **SOURCES,
        "strict_catalog": "data/processed/msd_exact_catalog.csv",
        "multimodal_catalog": "data/processed/multimodal_catalog_v1.csv",
        "cold_identity_catalog": COLD,
    }
    for key, path in sources.items():
        require(file_hash(path) == prior[key], "Source integrity " + key)
    require(file_hash(CATALOG) == prior["multimodal_catalog"], "Serving catalog drift")
    return prior


def check_boundaries(ranges):
    for left, right in itertools.pairwise(ranges):
        require(max(left) < min(right), "Chronology overlap")


def history(corpus):
    dates = [[], [], []]
    ids = set()
    counts = Counter()
    seen = set()
    members = Counter()
    membership_hash = hashlib.sha256()
    index = {key: i for i, key in enumerate(corpus.songs)}
    later = set()
    later_users = set()
    train_users = set()
    first = corpus.summary["validation_start"]
    second = corpus.summary["test_start"]
    for record in playlists(ARCHIVE):
        key = record["mix_id"]
        require(
            key is not None and str(key).strip() and key not in ids,
            "Null or duplicate playlist ID",
        )
        ids.add(key)
        ts = record["timestamp"]
        date = datetime.fromisoformat(ts)
        require(ts == date.isoformat(), "Noncanonical timestamp")
        split = 0 if ts < first else (1 if ts < second else 2)
        dates[split].append(date)
        raw = [item[1] for item in record["playlist"]]
        runs = list(contiguous_runs(raw))
        require(
            runs == [tuple(s) for s in record["filtered_lists"] if s],
            "Gap or segmentation mismatch",
        )
        unique = set(filter(None, raw))
        user = (record.get("user") or {}).get("name")
        if split:
            later.update(unique)
            if user:
                later_users.add(user)
            continue
        if user and unique:
            train_users.add(user)
        counts["positions"] += len(raw)
        counts["matched"] += sum(map(len, runs))
        members.update(unique)
        if unique:
            membership_hash.update(
                np.asarray(
                    [len(unique), *sorted(index[s] for s in unique)], dtype="<i8"
                ).tobytes()
            )
        for run in runs:
            for w in windows(run):
                counts["valid_windows"] += 1
                seen.add(w)
    check_boundaries(dates)
    require([len(d) for d in dates] == [70940, 15201, 15202], "Split count")
    require(
        set(members) == set(corpus.songs)
        and [members[s] for s in corpus.songs] == corpus.popularity.tolist(),
        "Training popularity",
    )
    require(len(train_users) == corpus.interactions.shape[0], "Curator support")
    counts.update(
        unique_windows=len(seen),
        duplicate_windows=counts["valid_windows"] - len(seen),
        later_only_songs=len(later - members.keys()),
        later_users_outside_interactions=len(later_users - train_users),
    )
    return {
        **counts,
        "membership_sha256": membership_hash.hexdigest(),
        "null_primary_ids": 0,
        "duplicate_playlist_ids": 0,
        "gap_mismatches": 0,
        "chronology": {
            label: [len(d), min(d).isoformat(), max(d).isoformat()]
            for label, d in zip(("train", "validation", "test"), dates)
        },
    }


def identities(corpus):
    songs = set(corpus.songs)
    tracks = set()
    tags = []
    stats = Counter()
    with CATALOG.open(newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            require(
                row["song_id"] and row["song_id"] == corpus.songs[i], "Warm alignment"
            )
            strict = row["strict_metadata"] == "True"
            require(
                strict
                == bool(row["track_id"])
                == bool(row["artist_id"])
                == (row["hdf5_matched"] == "True"),
                "Metadata identity",
            )
            require(
                int(row["playlist_count"]) == corpus.popularity[i], "Catalog popularity"
            )
            if strict:
                require(row["track_id"] not in tracks, "Duplicate track")
                tracks.add(row["track_id"])
            doc = json.loads(row["tags_json"])
            require(
                len(doc) == int(row["tag_count"])
                and bool(doc) == (row["has_tags"] == "True"),
                "Tag mask",
            )
            require(
                all(t.strip() and np.isfinite(w) and w > 0 for t, w in doc.items()),
                "Tag weight",
            )
            tags.append(row["tags_json"])
            stats["positive_tags"] += bool(doc)
            stats["core_acoustic"] += row["has_core_acoustic"] == "True"
            stats["strict"] += strict
    with COLD.open(newline="") as f:
        for row in csv.DictReader(f):
            song, track = row["song_id"], row["track_id"]
            require(
                song.strip()
                and song not in songs
                and track.strip()
                and track not in tracks,
                "Cold identity overlap",
            )
            songs.add(song)
            tracks.add(track)
            stats["metadata_only"] += 1
    stats.update(warm=len(tags), combined=len(songs), strict_total=len(tracks))
    require(
        len(tags) == 85051 and stats["strict"] == 84758 and len(songs) == 998453,
        "Catalog coverage",
    )
    return dict(stats), tags


def audit(service):
    hashes = source_hashes()
    prior = json.loads(REPLAY.read_text())
    corpus = load_corpus(ARCHIVE, 1000000, 450, endpoint_catalog_size=2500)
    require(
        hashlib.sha256(json.dumps(corpus.validation).encode()).hexdigest()
        == prior["panel_sha256"],
        "Development cohort drift",
    )
    require(
        service.c.songs == corpus.songs
        and service.c.summary["training_cutoff"] == corpus.summary["validation_start"],
        "Serving order or cutoff",
    )
    require(np.array_equal(service.c.popularity, corpus.popularity), "Popularity drift")
    times = history(corpus)
    stats, raw = identities(corpus)
    with threadpool_limits(limits=1):
        tags, support = tag_indexes(raw)
        require(
            support
            == json.loads((REFERENCE / "lineage.json").read_text())["tag_support"],
            "DF3 vocabulary",
        )
        for name in ("interactions", "edges", "skips", "tags"):
            matrix = tags["tags_df3"] if name == "tags" else getattr(corpus, name)
            bundled = service.tags if name == "tags" else getattr(service.c, name)
            require(
                contract(matrix) == prior["matrices"][name] == contract(bundled),
                "Training matrix " + name,
            )
        # Invoke the actual SVD input builder and verify the columns against independent raw counts.
        B, _ = memberships(ARCHIVE, corpus)
        digest = hashlib.sha256()
        for a, b in zip(B.indptr[:-1], B.indptr[1:]):
            digest.update(np.asarray([b - a, *B.indices[a:b]], dtype="<i8").tobytes())
        require(
            digest.hexdigest() == times["membership_sha256"],
            "Training SVD playlist mismatch",
        )
        require(
            B.shape == (68312, 85051) and B.nnz == 621027 and (B.data == 1).all(),
            "SVD membership dimensions",
        )
        require(
            np.array_equal(np.asarray(B.sum(axis=0)).ravel(), corpus.popularity),
            "SVD membership frequencies",
        )
    require(
        service.snapshot.features.shape == (85051, 128)
        and service.snapshot.support.all(),
        "Latent support",
    )
    return {
        "hashes": hashes,
        "history": times,
        "catalog": stats,
        "df": support,
        "svd_input": contract(B),
        "training_matrices": prior["matrices"],
        "development_sha256": prior["panel_sha256"],
    }, corpus.validation
