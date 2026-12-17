"""Run the registered training-only comparison once. Verify from the private ledger thereafter."""

import json
import os
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.v2.features import ARMS, PRIVATE, WIDTHS, Snapshot, inputs
from deployment.v2.fit import recipe
from evaluation.charter_metrics import exposure_summary, query_metrics
from mlops.bundle import require
from retrieval.joint_bridge import rank_scores
from retrieval.pair_policy import pair_scores
from retrieval.release_policy import artist_mmr, order_pairs

RESULT = Path("experiments/results/v2_123/metrics.json")
LEDGER = PRIVATE / "check.private"
METHODS = (*ARMS, "joint_decoder")
GATES = ("original", "expanded", "directed", "union")
METRICS = (
    "recall",
    "joint",
    "ndcg10",
    "mrr10",
    "slot_hit10",
    "exact5",
    "visible",
    "artist_ild5",
    "novelty_bits10",
    "shortlist",
    "before_mmr",
)
CHECK_START = "2004-08-28T00:48:00"


def decode(snapshot, pools, joint):
    if not joint:
        return order_pairs(pools)
    left, right = pools
    b, c, score = pair_scores(left, right, 100)
    edges = snapshot.links[0][0][0][left][:, right].toarray()
    common = (snapshot.items[left] @ snapshot.items[right].T).toarray()
    score += np.log1p(edges.ravel()) + 0.5 * np.log1p(common.ravel())
    return rank_scores(score, b, c, len(score))


def observe(snap, models, artists, q):
    a, b, c, d = q
    t = perf_counter()
    union = list(snap.build(a, d))
    arrays = [
        snap.matrix(a, d, j, ids, base, path, steps)
        for j, (ids, _, base, path, steps) in enumerate(union)
    ]
    matrix = np.concatenate(arrays)
    prep_ms = 1000 * (perf_counter() - t)
    targets = (b, c)
    cross = [different(snap.ctx.u, a, d, i) for i in targets]
    entry = {
        "key": digest(q),
        "cross": sum(cross),
        "prep_ms": prep_ms,
        "size": len(matrix),
    }
    for k, gate in enumerate(GATES):
        entry[gate] = sum(
            target in (ids if k == 3 else ids[masks[k]])
            for target, (ids, masks, *_) in zip(targets, union, strict=True)
        )
    for method in METHODS:
        if method != "joint_decoder":
            t = perf_counter()
            scores = models[method].decision_function(matrix[:, : WIDTHS[method]])
            require(np.isfinite(scores).all(), "Invalid score")
            pools = [
                slot[0][np.argsort(-s, kind="stable")[:100]]
                for slot, s in zip(
                    union, np.split(scores, [len(arrays[0])]), strict=True
                )
            ]
            score_ms = 1000 * (perf_counter() - t)
        t = perf_counter()
        pairs = decode(snap, pools, method == "joint_decoder")
        shown = artist_mmr(pairs, artists, 0.25)
        decode_ms = 1000 * (perf_counter() - t)
        stats, ids = query_metrics(
            targets, pools, shown, artists, snap.ctx.u.s.c.popularity
        )
        require(
            len(ids) == 20
            and stats["known_hits"] <= entry["union"] <= stats["known_positions"],
            "Invalid recall",
        )
        stats.update(
            ids=ids,
            visible=int((shown[:5] == targets).any()),
            cross_hits=sum(
                int(x and t in p) for x, t, p in zip(cross, targets, pools, strict=True)
            ),
            cross_pair=int(all(cross)),
            cross_exact=int(all(cross) and stats["exact5"]),
            shortlist=int((pairs[:100] == targets).all(axis=1).any()),
            before_mmr=int((pairs[:5] == targets).all(axis=1).any()),
            score_ms=score_ms,
            decode_ms=decode_ms,
            total_ms=prep_ms + score_ms + decode_ms,
        )
        entry[method] = stats
    return entry


def paired(groups, differences):
    """Paired percentile interval over creators, ratio with playlist weighting."""
    g = np.asarray(groups)
    sizes = np.bincount(g)
    sums = np.zeros((len(sizes), differences.shape[1]))
    np.add.at(sums, g, differences)
    rng = np.random.default_rng(42)
    draws = []
    for _ in range(20):
        idx = rng.integers(len(sizes), size=(100, len(sizes)))
        draws.append(sums[idx].sum(axis=1) / sizes[idx].sum(axis=1)[:, None])
    return np.percentile(np.concatenate(draws), [2.5, 97.5], axis=0).T


def summarize(rows, groups, artists):
    n = len(rows)
    require(n == len(groups) == 1322, "Wrong denominator")
    out = {
        "queries": n,
        "positions": 2 * n,
        "clusters": len(set(groups)),
        "cross": sum(r["cross"] for r in rows),
        "known": sum(r["context"]["known_positions"] for r in rows),
        "average_candidates": sum(r["size"] for r in rows) / (2 * n),
        "gates": {
            k: {"hits": sum(r[k] for r in rows), "joint": sum(r[k] == 2 for r in rows)}
            for k in GATES
        },
    }
    require(
        (out["known"], out["cross"], out["gates"]["original"]["hits"])
        == (2262, 1968, 806),
        "Different sample",
    )
    scores = {}
    for name in METHODS:
        sets = [r[name] for r in rows]
        x = np.array([[s[m] for m in METRICS] for s in sets])
        scores[name] = x
        stats = {k: float(v) for k, v in zip(METRICS, x.mean(axis=0), strict=True)}
        stats.update(
            {
                k: sum(s[k] for s in sets)
                for k in (
                    "cross_pair",
                    "cross_exact",
                    "cross_hits",
                    "known_hits",
                    "visible",
                    "shortlist",
                    "before_mmr",
                )
            }
        )
        stats.update(
            joint_count=round(n * stats["joint"]),
            exact_count=round(n * stats["exact5"]),
            hits10=round(2 * n * stats["slot_hit10"]),
            precision10=stats["slot_hit10"] / 10,
            **exposure_summary(Counter(i for s in sets for i in s["ids"]), artists),
        )
        for key in ("total_ms", "score_ms", "decode_ms"):
            stats[key] = np.percentile([r[key] for r in sets], [50, 95]).tolist()
        out[name] = stats
    for new, old in (
        ("sequence", "context"),
        ("multimodal", "sequence"),
        ("multimodal", "context"),
        ("joint_decoder", "multimodal"),
    ):
        diff = scores[new] - scores[old]
        out[new + "_minus_" + old] = {
            key: {"delta": float(v), "ci95": ci.tolist()}
            for key, v, ci in zip(
                METRICS, diff.mean(axis=0), paired(groups, diff), strict=True
            )
        }
    out["prep_ms"] = np.percentile([r["prep_ms"] for r in rows], [50, 95]).tolist()
    m = out["multimodal_minus_context"]
    out["advance"] = bool(
        m["recall"]["delta"] >= 0.01
        and m["recall"]["ci95"][0] > 0
        and all(m[k]["delta"] >= 0 for k in ("joint", "ndcg10", "exact5", "visible"))
        and out["multimodal"]["cross_hits"] >= out["context"]["cross_hits"]
    )
    j = out["joint_decoder_minus_multimodal"]
    out["advance_decoder"] = bool(
        j["visible"]["ci95"][0] > 0
        and j["exact5"]["delta"] >= 0
        and j["artist_ild5"]["delta"] >= 0
    )
    return out


def main():
    spec = PRIVATE / "fit.json"
    fit = json.loads(spec.read_text())
    require(all(fit[k] == v for k, v in recipe().items()), "Training drift")
    header = {"check": file_hash(Path(__file__)), "fit_sha256": file_hash(spec)}
    if RESULT.exists():
        published = json.loads(RESULT.read_text())
        require(
            published["binding"] == header and published["ledger"] == file_hash(LEDGER),
            "Receipt mismatch",
        )
        print("Completed ledger verified. No inference.")
        return
    ctx, past, _, cases, groups, lyric, audio = inputs()
    snap = Snapshot(ctx, past, CHECK_START, lyric, audio)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    models = {}
    for name in ARMS:
        path = PRIVATE / (name + ".private")
        require(file_hash(path) == fit["models"][name]["sha256"], "Fit mismatch")
        with path.open("rb") as f:
            models[name] = pickle.load(f)
    if not LEDGER.exists():
        with LEDGER.open("x") as f:
            print(json.dumps(header), file=f)
    with LEDGER.open() as f:
        require(json.loads(next(f)) == header, "Different run")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(cases)
        and all(row["key"] == digest(cases[i]) for i, row in enumerate(rows)),
        "Row order changed",
    )
    with LEDGER.open("a") as out:
        for q in cases[len(rows) :]:
            row = observe(snap, models, artists, q)
            print(json.dumps(row, allow_nan=False), file=out, flush=True)
            rows.append(row)
            if len(rows) % 100 == 0:
                print(len(rows), flush=True)
    result = summarize(rows, groups, artists)
    result.update(
        binding=header,
        ledger=file_hash(LEDGER),
        history=snap.history,
        training={k: v for k, v in fit.items() if k not in {"files", "models"}},
        fit_seconds={k: v["s"] for k, v in fit["models"].items()},
    )
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    with RESULT.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)


if __name__ == "__main__":
    os.umask(0o077)
    with threadpool_limits(limits=1):
        main()
