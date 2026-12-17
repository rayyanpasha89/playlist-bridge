"""Measure the saved EXP-84 display alternatives. No inference or label export."""

import csv
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG, FREEZE, FREEZE_SHA
from deployment.day11.tournament import percentiles
from deployment.quality import distinct, funnel
from deployment.quality.fit import ROOT
from deployment.quality.music_check import delta
from deployment.quality.report import OUT
from evaluation.charter_metrics import artist_ild, exposure_summary, slot_metrics
from mlops.bundle import require

PROTOCOL = Path("docs/distinct_protocol.md")
REPORT = OUT / "distinct.json"


def observe(old, slots, artists):
    cols = [old["ids"][:10], old["ids"][10:]]
    require(
        len(slots) == 2
        and all(0 <= t["mmr"] <= 10 and 0 <= t["mmr_display"] <= 5 for t in slots)
        and all(not t["mmr_display"] or t["mmr"] for t in slots),
        "Invalid ranks",
    )
    targets = [
        col[t["mmr"] - 1] if t["mmr"] else -1
        for t, col in zip(slots, cols, strict=True)
    ]
    start = perf_counter()
    pairs = distinct.ten_tracks(cols)
    elapsed = 1000 * (perf_counter() - start)
    shown = [i for pair in pairs for i in pair]
    require(
        len(set(shown)) == 10 and pairs[0] == (cols[0][0], cols[1][0]),
        "Constraint violation",
    )
    cross = [t["artist"] == "different" for t in slots]
    previous = [bool(t["mmr_display"]) for t in slots]
    hits = [target in shown[j::2] for j, target in enumerate(targets)]
    before, after = [], []
    for j, col in enumerate(cols):
        selected = shown[j::2]
        ordered = selected + [x for x in col if x not in selected]
        require(len(ordered) == 10 and set(ordered) == set(col), "Top ten changed")
        before.append(slot_metrics(targets[j], col))
        after.append(slot_metrics(targets[j], ordered))
    require(
        np.mean([m["ndcg"] for m in before]) == old["ndcg10"]
        and sum(m["hit"] for m in before) == sum(m["hit"] for m in after)
        and sum(m["hit"] for m in before) == old["slot_hit10"] * 2,
        "Ranking drift",
    )

    def measures(found, exact, ild, count, ndcg):
        return {
            "any": int(any(found)),
            "visible": sum(found),
            "cross": sum(a and b for a, b in zip(cross, found, strict=True)),
            "exact": int(exact),
            "ild": ild,
            "distinct": count,
            "ndcg": ndcg,
        }

    return {
        "archive": measures(
            previous,
            old["exact5"],
            old["artist_ild5"],
            old["displayed_distinct_tracks"],
            old["ndcg10"],
        ),
        "distinct": measures(
            hits,
            tuple(targets) in pairs,
            artist_ild(pairs, artists),
            len(set(shown)),
            float(np.mean([m["ndcg"] for m in after])),
        ),
        "eligible": sum(cross),
        "shown": shown,
        "ms": elapsed,
    }


def summarize(rows, artists):
    out = {"requests": len(rows), "cross_positions": sum(r["eligible"] for r in rows)}
    contrasts = {}
    for name in ("archive", "distinct"):
        out[name] = {}
        for metric in rows[0][name]:
            values = [r[name][metric] for r in rows]
            if metric in ("any", "exact", "visible", "cross"):
                out[name][metric] = sum(values)
            else:
                out[name][metric] = float(np.mean(values))
    for metric in rows[0]["archive"]:
        changes = [r["distinct"][metric] - r["archive"][metric] for r in rows]
        contrasts[metric] = delta(changes)
    counts = Counter(track for row in rows for track in row["shown"])
    exposure = exposure_summary(counts, artists)
    out.update(
        changes_per_playlist=contrasts,
        display_ms=percentiles([row["ms"] for row in rows]),
        catalog_exposed=len(counts),
        display_artist_gini=exposure["artist_gini10"],
        tail_share=sum(n for i, n in counts.items() if i >= 10000)
        / sum(counts.values()),
        propose_test=bool(
            contrasts["any"]["ci95"][0] > 0
            and contrasts["exact"]["losses"] == 0
            and contrasts["ndcg"]["mean"] >= -0.001
        ),
    )
    return out


def read_archive():
    proof = json.loads(funnel.REPORT.read_text())
    stage = funnel.PRIVATE / "ranks.private"
    ledger = ROOT / "residual.private"
    require(
        file_hash(FREEZE) == FREEZE_SHA
        and file_hash(CATALOG) == json.loads(FREEZE.read_text())["catalog_sha256"]
        and file_hash(stage) == proof["derived"]
        and file_hash(ledger) == proof["reference"],
        "Source mismatch",
    )
    with CATALOG.open(newline="") as stream:
        artists = [
            r["fallback_artist"].strip().casefold() or "unknown"
            for r in csv.DictReader(stream)
        ]
    rows = []
    with stage.open() as ranks, ledger.open() as scores:
        next(ranks)
        next(scores)
        for line, entry in zip(ranks, scores, strict=True):
            row, prior = json.loads(line), json.loads(entry)
            require(row["key"] == prior["key"], "Query order")
            old = prior["boost"]["mmr"]
            require(old["exact5"] == (0 < row["mmr"] <= 5), "Wrong pair rank")
            rows.append(observe(old, row["slots"], artists))
    return summarize(rows, artists)


def run():
    require(not REPORT.exists(), "Preserve EXP-119")
    data = read_archive()
    reference = json.loads((OUT / "assignment.json").read_text())["archive"]
    require(
        data["requests"] == 1000
        and data["cross_positions"] == 1433
        and all(data["archive"][k] == value for k, value in reference.items()),
        "Archive totals",
    )
    data.update(
        source=file_hash(__file__),
        policy=file_hash(distinct.__file__),
        protocol=file_hash(PROTOCOL),
        inputs=file_hash(funnel.REPORT),
        seed=42,
        draws=2000,
    )
    with REPORT.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


if __name__ == "__main__":
    run()
