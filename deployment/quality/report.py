"""Reconcile private EXP-84 ledgers into aggregate-only validation evidence."""

import csv
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles
from deployment.quality import evaluate
from deployment.quality.candidates import CHANNELS
from deployment.quality.fit import ROOT, binding
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

OUT = (
    ROOT / "reproduction"
    if os.getenv("PB_QUALITY_REPLAY") == "1"
    else Path("experiments/results/quality_v1")
)
METRICS = (
    "recall",
    "joint",
    "precision10",
    "ndcg10",
    "mrr10",
    "exact5",
    "exact10",
    "artist_ild5",
    "tail10",
)


def summarize(rows, artists, methods):
    count = 2 * len(rows)
    known = sum(r["known"] for r in rows)
    hits = [ch for row in rows for ch in row["channels"] if ch]
    summary = {
        "queries": len(rows),
        "known": known,
        "cold_misses": count - known,
        "union_hits": len(hits),
        "union_recall": len(hits) / count,
        "union_mean_size": float(np.mean([r["sizes"] for r in rows])),
        "channels": {
            ch: {"hits": sum(ch in pos for pos in hits), "unique": hits.count([ch])}
            for ch in CHANNELS
        },
        "routes": {},
        "contrasts": {},
    }
    for method in methods:
        for order in ("raw", "mmr"):
            records = [row[method][order] for row in rows]
            exposure = Counter(i for item in records for i in item["ids"])
            total = sum(r["known_hits"] for r in records)
            require(
                total <= known and (method == "reference" or total <= len(hits)),
                "Impossible hits",
            )
            summary["routes"][method + "_" + order] = {
                **{key: float(np.mean([r[key] for r in records])) for key in METRICS},
                **exposure_summary(exposure, artists),
                "hits": total,
                "hits10": round(sum(r["slot_hit10"] * 2 for r in records)),
                "known_recall": total / known if known else None,
                "local_ms": percentiles([r["local_ms"] for r in records]),
            }
    for control in methods[1:]:
        effects = {}
        for key in METRICS:
            delta = [r["boost"]["mmr"][key] - r[control]["mmr"][key] for r in rows]
            effects[key] = paired(delta)
            if key == "recall":
                effects[key].update(
                    wins=sum(x > 0 for x in delta), losses=sum(x < 0 for x in delta)
                )
        summary["contrasts"]["boost_minus_" + control] = effects
    return summary


def report():
    run = json.loads((ROOT / "complete.json").read_text())
    fit = json.loads((ROOT / "fit.json").read_text())
    require(
        fit["binding"] == binding()
        and fit["sha256_model"] == run["model"]
        and run["source"] == file_hash(evaluate.__file__),
        "Source drift",
    )
    artists = [
        str(a).strip().casefold() or "unknown" for a in frozen_service().c.artists
    ]
    panels = {}
    for name, n in (("residual", run["panel"]["cases"]), ("original", 450)):
        path = ROOT / (name + ".private")
        require(file_hash(path) == run[name + "_hash"], "Ledger mismatch")
        with path.open() as stream:
            header = json.loads(next(stream))
            require(all(run[k] == v for k, v in header.items()), "Unmatched run")
            rows = [json.loads(line) for line in stream]
        require(len(rows) == n, "Incomplete ledger")
        methods = ["boost", "rrf"]
        if name == "residual":
            methods.append("reference")
            for label, head in (("head", True), ("broad", False)):
                panels[label] = summarize(
                    [r for r in rows if r["head"] == head], artists, methods
                )
        panels[name] = summarize(rows, artists, methods)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "evidence.json").open("x") as f:
        json.dump(
            {"fit": fit, "run": run, "panels": panels}, f, allow_nan=False, indent=2
        )
        f.write("\n")
    with (OUT / "scores.csv").open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "cohort",
                "route",
                "n",
                "hits100",
                "hits10",
                *METRICS,
                "coverage10",
                "artist_gini10",
                "p95_ms",
            ]
        )
        for label, panel in panels.items():
            for route, r in panel["routes"].items():
                writer.writerow(
                    [
                        label,
                        route,
                        panel["queries"],
                        r["hits"],
                        r["hits10"],
                        *(r[k] for k in METRICS),
                        r["coverage10"],
                        r["artist_gini10"],
                        r["local_ms"]["p95"],
                    ]
                )
    print(panels["residual"]["contrasts"]["boost_minus_reference"])


if __name__ == "__main__":
    report()
