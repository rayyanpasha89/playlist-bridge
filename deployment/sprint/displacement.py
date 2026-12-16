"""EXP-112. Attribute changes at the fixed Day 12 cutoff using archived ranks only."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.sprint import archive_trace as trace
from deployment.sprint import classroom_display as display
from deployment.sprint.scorecard import read
from mlops.bundle import require

PROTOCOL = Path("docs/fusion_displacement_protocol.md")
REPORT = trace.REPORT.with_name("displacement.json")
ROUTES = ("ann", "A+ann", "ann+graph", "A+ann+graph")
CATEGORIES = ("text_alone", "graph_alone", "either", "both_required")


def rank(target, lists):
    """Missing returns zero. Equal score goes to the lower catalog ordinal."""
    if not any(target in row for row in lists):
        return 0
    score = Counter()
    for row in lists:
        for song, order in row.items():
            score[song] += 1 / (60 + order)
    value = score[target]
    return 1 + sum(
        v > value or (v == value and song < target) for song, v in score.items()
    )


def slot(target, ranks, pool, counts):
    text, ann, graph = (ranks[key] for key in display.CHANNELS)
    source = ann.get(target, 0)
    full = rank(target, [text, ann, graph])
    require(
        (full if full <= 100 else 0)
        == (pool.index(target) + 1 if target in pool else 0),
        "Unexpected full fusion rank",
    )
    hits = [
        int(1 <= pos <= 100)
        for pos in (source, rank(target, [text, ann]), rank(target, [ann, graph]), full)
    ]
    before, lexical, directed, after = hits
    if before != after:
        case = {
            (True, False): "text_alone",
            (False, True): "graph_alone",
            (True, True): "either",
            (False, False): "both_required",
        }[lexical == after, directed == after]
        counts["lost" if before else "gained"][case] += 1
        if before:
            counts["lost_ann_band"][
                next(k for k in ("10", "25", "50", "75", "100") if source <= int(k))
            ] += 1
            counts["lost_support"][
                {
                    (False, False): "neither",
                    (True, False): "text",
                    (False, True): "graph",
                    (True, True): "both",
                }[target in text, target in graph]
            ] += 1
    return hits


def shares(outcomes, keys):
    """Symmetric incremental contributions. Each row is one playlist."""
    base, text, graph, full = outcomes.T
    net = full - base
    lexical = ((text - base) + (full - graph)) / 2
    directed = ((graph - base) + (full - text)) / 2
    require(np.array_equal(lexical + directed, net), "Incomplete attribution")
    values = np.stack((net, lexical, directed, lexical - directed), axis=1)
    ids = {}
    index = [ids.setdefault(key, len(ids)) for key in keys]
    m = len(ids)
    require(m >= 10 and len(keys) == len(outcomes), "Insufficient paired data")
    sums = np.zeros((m, 4))
    np.add.at(sums, index, values)
    sizes = np.bincount(index)
    draws = np.random.default_rng(42).integers(m, size=(2000, m))
    resampled = sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)[:, None]
    return {
        name: {
            "delta": float(values[:, j].mean()),
            "ci95": np.percentile(resampled[:, j], [2.5, 97.5]).tolist(),
        }
        for j, name in enumerate(("combined", "bm25", "graph", "bm25_minus_graph"))
    }


def summarize(keys, matrix, counts):
    hits = np.asarray(matrix)
    require(
        hits.shape == (len(keys), 2, 4) and np.isin(hits, [0, 1]).all(),
        "Expected paired slot hits",
    )
    positions = hits.sum(axis=(0, 1))
    joint = hits.min(axis=1)
    require(
        counts["lost"].total()
        == counts["lost_support"].total()
        == counts["lost_ann_band"].total()
        and positions[-1] - positions[0]
        == counts["gained"].total() - counts["lost"].total(),
        "Incomplete loss accounting",
    )
    return {
        "playlists": len(keys),
        "clusters": len(set(keys)),
        "positions": dict(zip(ROUTES, positions.tolist(), strict=True)),
        "joint": dict(zip(ROUTES, joint.sum(axis=0).tolist(), strict=True)),
        "position_effects": shares(hits.mean(axis=1), keys),
        "joint_effects": shares(joint, keys),
        **{k: dict(v) for k, v in counts.items()},
    }


def audit():
    prior = read(trace.REPORT)
    require(
        prior["source"] == file_hash(display.__file__)
        and prior["trace"] == display.SEALED,
        "Display audit changed",
    )
    sealed = display.archive()
    cases, _, edges = display.panel()
    endpoints, items, history = trace.inputs(edges)
    trace.verify_pools(sealed["rows"], history)
    matrices = edges, edges.T.tocsr()
    groups = {
        name: (
            [],
            [],
            {
                k: Counter(dict.fromkeys(v, 0))
                for k, v in (
                    ("lost", CATEGORIES),
                    ("gained", CATEGORIES),
                    ("lost_ann_band", ("10", "25", "50", "75", "100")),
                    ("lost_support", ("text", "graph", "both", "neither")),
                )
            },
        )
        for name in ("both_different", "remainder")
    }
    for i, ((q, key, cross), row, endpoint) in enumerate(
        zip(cases, sealed["rows"], endpoints, strict=True)
    ):
        a, b, c, d = q
        require(
            row["endpoints"] == [a, d] and endpoint == (a, None, None, d),
            "Request changed",
        )
        keys, observations, counts = groups["both_different" if cross else "remainder"]
        sources = display.channels(items, matrices, i, a, d)
        keys.append(key)
        observations.append(
            [
                slot(y, s, p, counts)
                for y, s, p in zip((b, c), sources, row["pools"], strict=True)
            ]
        )
    (x, u, first), (y, v, second) = groups.values()
    groups["all"] = (
        x + y,
        u + v,
        {
            k: Counter({name: first[k][name] + second[k][name] for name in first[k]})
            for k in first
        },
    )
    result = {label: summarize(*inputs) for label, inputs in groups.items()}
    for label in ("all", "both_different"):
        retrieved = prior[label]["retrieval"]
        require(
            result[label]["playlists"] == prior[label]["playlists"]
            and result[label]["clusters"] == prior[label]["clusters"]
            and sum(result[label]["lost"].values()) == retrieved["lost_ann"]
            and sum(result[label]["gained"].values()) == retrieved["gained_ann"],
            "Stratum drift",
        )
    for route in ROUTES:
        reference = history["replay"]["retrieval"][route]["100"]
        require(
            reference["hits"] == result["all"]["positions"][route]
            and reference["joint_hits"] == result["all"]["joint"][route],
            "Day 12 result drift",
        )
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "display": file_hash(trace.REPORT),
        "draws": 2000,
        "seed": 42,
        **result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not REPORT.exists(), "Existing evidence")
        payload = json.dumps(audit(), indent=2, allow_nan=False)
        with REPORT.open("x") as f:
            print(payload, file=f)
    else:
        require(read(REPORT) == audit(), "Displacement evidence changed")
    print("Verified all four Day 12 routes using the existing ledger.")
