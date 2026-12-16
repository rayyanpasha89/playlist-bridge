"""Chronological experiment slices. Never access protected targets."""

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash, playlists, windows
from deployment.day11.audit import ARCHIVE, CATALOG, DEFAULT_BUNDLE, FREEZE
from experiments.cohort_design import select_panels
from mlops.bundle import require


def digest(rows):
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def sample(records, seen, index, blocked, limit):
    rng = np.random.default_rng(42)
    eligible = {}
    for _, source, segments in sorted(records):
        choices = []
        for seg in segments:
            for window in windows(seg):
                if window in seen:
                    continue
                seen.add(window)
                if window[0] in index and window[3] in index:
                    choices.append(tuple(index.get(s, -1) for s in window))
        if choices and source not in blocked and source not in eligible:
            eligible[source] = choices[rng.integers(len(choices))]
    rows = list(eligible.items())
    return [rows[i] for i in rng.permutation(len(rows))[:limit]], len(rows)


def partition(songs, start, stop, validation):
    release = json.loads(FREEZE.read_text())
    require(
        file_hash(ARCHIVE) == release["source_sha256"]
        and file_hash(CATALOG) == release["catalog_sha256"],
        "Input drift",
    )
    cutoff = json.loads((DEFAULT_BUNDLE / "manifest.json").read_text())[
        "training_cutoff"
    ]
    require(
        start < stop
        and (
            (start, stop) == (cutoff, release["test_start"])
            if validation
            else stop == cutoff
        ),
        "Unauthorized split",
    )
    index = {song: i for i, song in enumerate(songs)}
    seen, records, cols, offsets = set(), [], [], [0]
    for p in playlists(ARCHIVE):
        ts = p.get("timestamp")
        if not ts or ts >= stop:
            continue
        segs = p["filtered_lists"]
        if ts >= start:
            records.append((ts, p["mix_id"], segs))
            continue
        members = set()
        for seg in segs:
            seen.update(windows(seg))
            members.update(index[x] for x in seg if x in index)
        cols.extend(sorted(members))
        offsets.append(len(cols))
    matrix = csr_matrix(
        (np.ones(len(cols), np.float32), cols, offsets),
        shape=(len(offsets) - 1, len(songs)),
    )
    require(np.all(matrix.sum(axis=0) > 0), "Missing prefix song")
    blocked, old = set(), []
    if validation:
        expected = json.loads(
            Path("experiments/results/cohort_design_v1/diagnostics.json").read_text()
        )["cohort_hashes"]
        panels = select_panels(records, seen.copy(), index)[:3]
        for name, rows in zip(
            ("original_head", "additional_head", "additional_broad"),
            panels,
            strict=True,
        ):
            require(
                digest([q for _, q in rows]) == expected[name], "Panel replay failed"
            )
            blocked.update(mix for mix, _ in rows)
        old = [q for _, q in panels[0]]
    chosen, eligible = sample(
        records, seen, index, blocked, 1000 if validation else None
    )
    require(
        len(set(m for m, _ in chosen) - blocked) == len(chosen) > 0,
        "Overlapping sources",
    )
    cases = [q for _, q in chosen]
    info = dict(
        start=start,
        stop=stop,
        membership_playlists=matrix.shape[0],
        eligible=eligible,
        excluded=len(blocked),
        cases=len(cases),
        sha256=digest(cases),
    )
    return matrix, cases, old, info
