"""Fixed internal evaluation. Only the aggregate JSON belongs in Git."""

import json
import pickle
from collections import Counter
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality.cohorts import digest
from deployment.quality.context_fit import ROOT, inputs
from deployment.quality.evaluate import assess, rank
from deployment.quality.report import METRICS, OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

ROUTES = ("control", "restricted", "expanded")


def different(u, a, d, target):
    return bool(
        target >= 0
        and u.known[a]
        and u.known[d]
        and u.known[target]
        and u.artist[target] not in {u.artist[a], u.artist[d]}
    )


def observe(ctx, models, artists, query):
    a, b, c, d = query
    start = perf_counter()
    slots = list(ctx.u.generate(a, d))
    generated = perf_counter() - start
    extra = list(ctx.expand(a, d, slots))
    expanded = perf_counter() - start
    cross = [different(ctx.u, a, d, t) for t in (b, c)]
    result = {"cross": sum(cross), "key": digest(query)}
    for name in ROUTES:
        start = perf_counter()
        if name == "control":
            candidates, model, cost = slots, models["control"], generated
        else:
            candidates = (
                [(ids[old], None, x[old]) for ids, old, x in extra]
                if name == "restricted"
                else extra
            )
            model, cost = models["expanded"], expanded
        pools = rank(candidates, model)
        ms = (cost + (perf_counter() - start)) * 1000
        row = assess(ctx.u.s, artists, query, pools, ms)["mmr"]
        union_hits = sum(
            t in slot[0] for t, slot in zip((b, c), candidates, strict=True)
        )
        require(
            row["known_hits"] <= union_hits <= row["known_positions"], "Invalid hits"
        )
        row.update(
            candidates=sum(len(slot[0]) for slot in candidates),
            union_hits=union_hits,
            union_joint=int(union_hits == 2),
            cross_hits=sum(
                ok and t in pool
                for ok, t, pool in zip(cross, (b, c), pools, strict=True)
            ),
            cross_top10=sum(
                ok and t in row["ids"][j * 10 : j * 10 + 10]
                for j, (ok, t) in enumerate(zip(cross, (b, c), strict=True))
            ),
        )
        result[name] = row
    return result


def summarize(rows, artists):
    report = {
        "queries": len(rows),
        "cross": sum(r["cross"] for r in rows),
        "known": sum(r["control"]["known_positions"] for r in rows),
    }
    for name in ROUTES:
        records = [r[name] for r in rows]
        counts = Counter(i for r in records for i in r["ids"])
        report[name] = {
            **{key: float(np.mean([r[key] for r in records])) for key in METRICS},
            **{
                key: sum(r[key] for r in records)
                for key in (
                    "union_hits",
                    "union_joint",
                    "cross_hits",
                    "cross_top10",
                    "known_hits",
                )
            },
            "joint_count": round(sum(r["joint"] for r in records)),
            "hits10": round(sum(r["slot_hit10"] * 2 for r in records)),
            "exact5_count": round(sum(r["exact5"] for r in records)),
            "mean_candidates": sum(r["candidates"] for r in records) / (2 * len(rows)),
            **exposure_summary(counts, artists),
            "local_ms": percentiles([r["local_ms"] for r in records]),
        }
    for route, control in (
        ("expanded", "control"),
        ("restricted", "control"),
        ("expanded", "restricted"),
    ):
        contrasts = {}
        for key in (*METRICS, "union_joint"):
            delta = [r[route][key] - r[control][key] for r in rows]
            contrasts[key] = {
                **paired(delta),
                "wins": sum(x > 0 for x in delta),
                "losses": sum(x < 0 for x in delta),
            }
        report[route + "_minus_" + control] = contrasts
    return report


def check():
    path = OUT / "context.json"
    ledger = ROOT / "check.private"
    require(not path.exists(), "Preserve completed result")
    fit = json.loads((ROOT / "fit.json").read_text())
    ctx, _, queries, info = inputs()
    require(info == fit["config"], "Input drift")
    models = {}
    for name in ("control", "expanded"):
        model_path = ROOT / (name + ".private")
        require(file_hash(model_path) == fit[name]["sha256"], "Model drift")
        with model_path.open("rb") as f:
            models[name] = pickle.load(f)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    header = {"fit": file_hash(ROOT / "fit.json"), "check": file_hash(__file__)}
    if not ledger.exists():
        with ledger.open("x") as f:
            print(json.dumps(header), file=f)
    with ledger.open() as f:
        require(json.loads(next(f)) == header, "Unmatched ledger")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(queries)
        and all(r["key"] == digest(queries[i]) for i, r in enumerate(rows)),
        "Ledger drift",
    )
    with ledger.open("a") as f:
        for i, q in enumerate(queries[len(rows) :], start=len(rows)):
            row = observe(ctx, models, artists, q)
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if i % 250 == 0:
                print("checked", i, flush=True)
    require(len(rows) == info["check"], "Incomplete check")
    report = summarize(rows, artists)
    with path.open("x") as f:
        json.dump(
            {
                "fit": fit,
                "ledger": file_hash(ledger),
                "source": header["check"],
                **report,
            },
            f,
            allow_nan=False,
            indent=2,
        )
        f.write("\n")
    print(report["expanded_minus_control"]["joint"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        check()
