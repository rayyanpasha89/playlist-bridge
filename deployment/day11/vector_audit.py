"""Explain epsilon-clamped item norms and quantify the cost of cosine substitution."""

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from scipy.sparse import bmat
from scipy.sparse.csgraph import connected_components
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash, load_corpus
from experiments.cross_cohort import memberships
from mlops.bundle import require

from .audit import ARCHIVE, CATALOG, REPLAY, frozen_service
from .catalog import MODEL, projections, queries
from .tournament import KS


def distribution(values):
    return dict(
        zip(
            ("min", "p01", "p10", "p25", "p50", "p75", "p90", "p99", "max"),
            np.percentile(values, [0, 1, 10, 25, 50, 75, 90, 99, 100]).tolist(),
        )
    )


def row_norms(x):
    return np.linalg.norm(x, axis=1)


def profile(service, corpus):
    snap = service.snapshot
    items = projections(service)
    features = snap.features
    with torch.no_grad():
        raw = snap.model.item(snap.model.features)
        norms = raw.norm(dim=1, keepdim=True)
        reconstructed = raw / norms.clamp_min(1e-12)
        require(torch.equal(reconstructed, snap.items), "Epsilon reconstruction")
    before = norms.numpy().ravel()
    after = row_norms(items)
    tiny = after < 0.99999
    require(np.array_equal(tiny, before < 1e-12), "Unexpected normalization source")
    B, windows = memberships(ARCHIVE, corpus)
    # Sparse connected components avoid materializing the item-by-item co-occurrence matrix.
    _, labels = connected_components(
        bmat([[None, B], [B.T, None]], format="csr"), directed=False
    )
    labels = labels[B.shape[0] :]
    sizes = np.bincount(labels)[labels]
    with CATALOG.open(newline="") as f:
        metadata = np.array(
            [
                [
                    r[k] == "True"
                    for k in ("strict_metadata", "has_core_acoustic", "has_tags")
                ]
                for r in csv.DictReader(f)
            ]
        )
    summary = {}
    for name, mask in (("clamped", tiny), ("other", ~tiny)):
        pop = corpus.popularity[mask]
        segment = features[mask]
        summary[name] = {
            "count": int(mask.sum()),
            "popularity": distribution(pop),
            "singletons": int((pop == 1).sum()),
            "component_songs": distribution(sizes[mask]),
            "isolated_membership": int((sizes[mask] == 1).sum()),
            "training_window_tracks": len(windows.intersection(np.flatnonzero(mask))),
            "transition_isolates": int(
                (
                    (
                        corpus.edges[mask].getnnz(axis=1)
                        + corpus.edges[:, mask].getnnz(axis=0)
                    )
                    == 0
                ).sum()
            ),
            "metadata_acoustic_positive_tags": metadata[mask].sum(axis=0).tolist(),
            "df3_tracks": int(np.count_nonzero(service.tags[mask].getnnz(axis=1))),
            "collaborative_norm": distribution(row_norms(segment[:, :64])),
            "tag_norm": distribution(row_norms(segment[:, 64:])),
            "input_norm": distribution(row_norms(segment)),
            "pre_normalization": distribution(before[mask]),
            "stored_norm": distribution(after[mask]),
            "cosine_multiplier": distribution(1 / after[mask]),
        }
    return tiny, summary


def compare_scores(service, cohort, tiny):
    items = projections(service)
    cosine_items = items / row_norms(items)[:, None]
    stats = {k: Counter() for k in KS}
    errors = Counter()
    shifts = []
    for a, b, c, d in cohort:
        q = queries(service, a, d)
        frozen = service.snapshot.scores(a, d)
        inner = q @ items.T
        cosine = (q / row_norms(q)[:, None]) @ cosine_items.T
        errors["inner_max_abs"] = max(
            errors["inner_max_abs"], float(np.abs(inner - frozen).max())
        )
        errors["inner_unequal_scores"] += int(np.count_nonzero(inner != frozen))
        delta = np.abs(cosine - frozen)
        errors["cosine_max_abs"] = max(errors["cosine_max_abs"], float(delta.max()))
        errors["cosine_sum_abs"] += float(delta.sum(dtype=np.float64))
        errors["cosine_clamped_sum_abs"] += float(delta[:, tiny].sum(dtype=np.float64))
        errors["cosine_other_max_abs"] = max(
            errors["cosine_other_max_abs"], float(delta[:, ~tiny].max())
        )
        for slot, truth in enumerate((b, c)):
            errors["clamped_targets"] += int(truth >= 0 and tiny[truth])
            orders = []
            for scores in (frozen, inner, cosine):
                values = scores[slot].copy()
                values[[a, d]] = -np.inf
                orders.append(np.argsort(-values, kind="stable")[:-2])
            ref, ip, cos = orders
            errors["inner_changed_lists"] += int(not np.array_equal(ref, ip))
            errors["cosine_changed_lists"] += int(not np.array_equal(ref, cos))
            rank = np.empty((2, len(items)), dtype=int)
            for i, order in enumerate((ref, cos)):
                rank[i, order] = np.arange(len(order))
            shifts.extend(np.abs(rank[0, tiny] - rank[1, tiny]).tolist())
            for k, s in stats.items():
                left, right = ref[:k], cos[:k]
                missing = len(set(left) - set(right))
                s["set_changes"] += int(missing > 0)
                s["displaced"] += missing
                s["order_changes"] += int(not np.array_equal(left, right))
                s["positions_changed"] += int(np.count_nonzero(left != right))
                for name, ranking in (
                    ("frozen", left),
                    ("inner", ip[:k]),
                    ("cosine", right),
                ):
                    s[name + "_clamped"] += int(tiny[ranking].sum())
                    s[name + "_hits"] += int(truth in ranking)
    slots = len(cohort) * 2
    for k, s in stats.items():
        s["cosine_overlap"] = 1 - s["displaced"] / (k * slots)
    errors["cosine_mae"] = errors.pop("cosine_sum_abs") / (len(items) * slots)
    errors["cosine_clamped_mae"] = errors.pop("cosine_clamped_sum_abs") / int(
        tiny.sum() * slots
    )
    return {
        "slots": slots,
        "score_values": slots * len(items),
        "score_deltas": dict(errors),
        "clamped_absolute_rank_shift": distribution(shifts),
        "at_k": stats,
    }


def main():
    time = datetime.now(timezone.utc)
    out = Path("artifacts/day11") / time.strftime("norms-%Y%m%dT%H%M%S%fZ")
    out.mkdir(parents=True)
    start = perf_counter()
    service = frozen_service()
    prior = json.loads(REPLAY.read_text())
    require(
        file_hash(ARCHIVE) == prior["source_and_catalog_sha256"]["aotm"],
        "Archive drift",
    )
    corpus = load_corpus(ARCHIVE, 1000000, 450, endpoint_catalog_size=2500)
    digest = hashlib.sha256(json.dumps(corpus.validation).encode()).hexdigest()
    require(
        corpus.songs == service.c.songs and digest == prior["panel_sha256"],
        "Development alignment",
    )
    with threadpool_limits(limits=1):
        tiny, profile_rows = profile(service, corpus)
        require(
            not tiny[np.asarray(corpus.validation)[:, [0, 3]]].any(),
            "Endpoint population changed",
        )
        result = compare_scores(service, corpus.validation, tiny)
    result.update(
        groups=profile_rows,
        source_sha256=file_hash(__file__),
        model=MODEL,
        cohort_sha256=digest,
        started=time.isoformat(),
        seconds=perf_counter() - start,
        command=".venv/bin/python -m deployment.day11.vector_audit",
    )
    (out / "norms.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(out)


if __name__ == "__main__":
    main()
