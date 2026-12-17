"""Paired, predeclared EXP-114/115 check. Never sample validation or test."""

import json
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_fit
from deployment.quality import music_encoder as enc
from deployment.quality import music_fit as fit
from deployment.quality.candidates import best
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.evaluate import assess, rank
from deployment.quality.report import METRICS, OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

REPORT = OUT / "music.json"
LEDGER = fit.ROOT / "check.private"
ROUTES = ("control", *fit.TREATMENTS)


def lyric_probe(vectors, a, d):
    """Positive similarities only. No padding missing views with popular items."""
    scores = vectors @ vectors[[a, d]].T
    return [best(2 * scores[:, j] + scores[:, 1 - j], (a, d), 100) for j in (0, 1)]


def delta(values):
    return {
        **paired(values),
        "wins": sum(x > 0 for x in values),
        "losses": sum(x < 0 for x in values),
        "ties": sum(x == 0 for x in values),
    }


def decision(d):
    return bool(
        d["recall"]["mean"] >= 0.01
        and d["recall"]["ci95"][0] > 0
        and all(d[k]["mean"] >= 0 for k in ("joint", "ndcg10", "cross_hits"))
    )


def observe(ctx, graph, vectors, models, artists, q, ref):
    a, b, c, d = q
    targets = (b, c)
    start = perf_counter()
    slots = list(ctx.u.generate(a, d))
    generated = perf_counter() - start
    cross = [different(ctx.u, a, d, t) for t in targets]
    union = [t in slot[0] for t, slot in zip(targets, slots, strict=True)]
    old = ref["control"]
    require(
        ref["key"] == digest(q)
        and sum(cross) == ref["cross"]
        and sum(union) == old["union_hits"]
        and sum(len(s[0]) for s in slots) == old["candidates"],
        "Control alignment drift",
    )
    start = perf_counter()
    semantics = [
        enc.semantic(vectors, (a, d)[j], (d, a)[j], slot[0])
        for j, slot in enumerate(slots)
    ]
    semantic_s = perf_counter() - start
    start = perf_counter()
    steps = graph.steps(a, d)
    walks = [graph.features(steps, j, slot[0]) for j, slot in enumerate(slots)]
    walks_s = perf_counter() - start
    start = perf_counter()
    probe = lyric_probe(vectors, a, d)
    probe_ms = 1000 * (perf_counter() - start)
    covered = [bool(np.any(vectors[e])) for e in (a, d)]
    hits = [t in candidates for t, candidates in zip(targets, probe, strict=True)]
    out = {
        "key": ref["key"],
        "control": old,
        "cross": sum(cross),
        "endpoint_coverage": sum(covered),
        "probe_ms": probe_ms,
        "probe": {
            "hits": sum(hits),
            "joint": int(all(hits)),
            "outside": sum(h and not u for h, u in zip(hits, union, strict=True)),
            "cross": sum(h and x for h, x in zip(hits, cross, strict=True)),
            "full_slots": sum(len(p) == 100 for p in probe),
            "known_covered": sum(t >= 0 and bool(np.any(vectors[t])) for t in targets),
            "reachable": sum(
                any(covered) and t >= 0 and bool(np.any(vectors[t])) for t in targets
            ),
        },
    }
    for arm, model in models.items():
        start = perf_counter()
        augmented = []
        for j, (ids, _, base) in enumerate(slots):
            columns = [base]
            if arm != "walks":
                columns.append(semantics[j])
            if arm != "lyrics":
                columns.append(walks[j])
            augmented.append((ids, None, np.column_stack(columns)))
        pools = rank(augmented, model)
        seconds = (
            perf_counter()
            - start
            + generated
            + (semantic_s if arm != "walks" else 0)
            + (walks_s if arm != "lyrics" else 0)
        )
        r = assess(ctx.u.s, artists, q, pools, 1000 * seconds)["mmr"]
        require(
            r["known_hits"] <= sum(union) <= r["known_positions"], "Impossible recovery"
        )
        r["cross_hits"] = sum(
            x and t in p for x, t, p in zip(cross, targets, pools, strict=True)
        )
        r["cross_top10"] = sum(
            x and t in r["ids"][j * 10 : j * 10 + 10]
            for j, (x, t) in enumerate(zip(cross, targets, strict=True))
        )
        out[arm] = r
    return out


def summary(rows, artists):
    probe = Counter()
    for row in rows:
        probe.update(row["probe"])
    result: dict = {
        "queries": len(rows),
        "known": sum(r["control"]["known_positions"] for r in rows),
        "cross": sum(r["cross"] for r in rows),
        "union_hits": sum(r["control"]["union_hits"] for r in rows),
        "union_joint": sum(r["control"]["union_joint"] for r in rows),
        "lyrics_only": {
            **probe,
            "local_ms": percentiles([r["probe_ms"] for r in rows]),
        },
    }
    for name in ROUTES:
        records = [r[name] for r in rows]
        result[name] = {
            **{k: float(np.mean([r[k] for r in records])) for k in METRICS},
            **{
                k: sum(r[k] for r in records)
                for k in ("known_hits", "cross_hits", "cross_top10")
            },
            **{
                key: round(sum(r[k] for r in records) * scale)
                for key, k, scale in (
                    ("joint_count", "joint", 1),
                    ("hits10", "slot_hit10", 2),
                    ("exact5_count", "exact5", 1),
                )
            },
            **exposure_summary(Counter(i for r in records for i in r["ids"]), artists),
            "local_ms": percentiles([r["local_ms"] for r in records]),
        }
    for arm, base in [(a, "control") for a in fit.TREATMENTS] + [
        ("combined", "walks"),
        ("combined", "lyrics"),
    ]:
        result[arm + "_minus_" + base] = {
            k: delta([r[arm][k] - r[base][k] for r in rows])
            for k in (*METRICS, "cross_hits", "cross_top10")
        }
    result["by_covered_endpoints"] = {}
    for n in range(3):
        subset = [r for r in rows if r["endpoint_coverage"] == n]
        result["by_covered_endpoints"][n] = {
            "playlists": len(subset),
            **{a: sum(r[a]["known_hits"] for r in subset) for a in ROUTES},
        }
    result["advance_to_proposal"] = decision(result["combined_minus_control"])
    return result


def assets(info, prior):
    require(
        info["binding"] == fit.sources()
        and info["split"] == prior["fit"]["config"]["train_digest"]
        and info["params"] == fit.PARAMS
        and set(info["models"]) == set(fit.TREATMENTS),
        "Fit drift",
    )
    v = fit.ROOT / "vectors.npy"
    require(file_hash(v) == info["vectors"], "Changed vectors")
    vectors = np.load(v, allow_pickle=False)
    require(
        vectors.shape == (prior["fit"]["config"]["catalog"], 64)
        and np.isfinite(vectors).all()
        and np.count_nonzero(vectors.any(axis=1)) == info["lyrics"]["joined"],
        "Invalid vector support",
    )
    models = {}
    for name in fit.TREATMENTS:
        path = fit.ROOT / (name + ".private")
        require(file_hash(path) == info["models"][name]["sha256"], "Model drift")
        with path.open("rb") as f:
            models[name] = pickle.load(f)
    return vectors, models


def check():
    require(not REPORT.exists(), "Preserve completed result")
    ctx, _, queries, prior = fit.inputs()
    spec = fit.ROOT / "fit.json"
    info = json.loads(spec.read_text())
    vectors, models = assets(info, prior)
    ref = context_fit.ROOT / "check.private"
    require(file_hash(ref) == prior["ledger"], "Changed reference")
    with ref.open() as f:
        next(f)
        baseline = [json.loads(line) for line in f]
    require(len(baseline) == len(queries) == 1322, "Incomplete control")
    graph = enc.Walks(ctx.u.play)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    header = {
        "fit": file_hash(spec),
        "source": file_hash(Path(__file__)),
        "control_ledger": prior["ledger"],
    }
    if not LEDGER.exists():
        with LEDGER.open("x") as f:
            print(json.dumps(header), file=f)
    with LEDGER.open() as f:
        require(json.loads(next(f)) == header, "Wrong ledger")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(queries)
        and all(
            r["key"] == digest(queries[i]) and r["control"] == baseline[i]["control"]
            for i, r in enumerate(rows)
        ),
        "Incomplete ledger binding",
    )
    with LEDGER.open("a") as f:
        for i in range(len(rows), len(queries)):
            row = observe(ctx, graph, vectors, models, artists, queries[i], baseline[i])
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if (i + 1) % 250 == 0:
                print(i + 1, "checks", flush=True)
    report = summary(rows, artists)
    require(
        all(report["control"][k] == prior["control"][k] for k in METRICS)
        and file_hash(__file__) == header["source"],
        "Result drift",
    )
    data = json.dumps(
        {**header, "training": info, "ledger": file_hash(LEDGER), **report},
        indent=2,
        allow_nan=False,
    )
    with REPORT.open("x") as f:
        print(data, file=f)
    print(report["combined_minus_control"]["recall"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        check()
