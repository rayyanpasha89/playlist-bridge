"""Aggregate EXP-105 from committed digests and private rows. No model execution."""

import json
from collections import Counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import conditional_check, conditional_fit, conditional_report
from deployment.quality import unresolved_check as check
from deployment.quality import unresolved_fit as fit
from deployment.quality.report import METRICS
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require


def summary(rows, artists, name):
    records = [r[name] for r in rows]
    metrics = {k: float(np.mean([r[k] for r in records])) for k in METRICS}
    counts = {
        k: int(sum(r[k] for r in records))
        for k in (
            "candidates",
            "union_hits",
            "union_joint",
            "known_hits",
            "cross_hits",
            "cross_top10",
            "known_positions",
            "joint",
            "exact5",
        )
    }
    counts["joint_count"] = counts.pop("joint")
    counts["exact5_count"] = counts.pop("exact5")
    kept = np.array([r["kept"] for r in records], bool)
    added = np.array([r["added"] for r in rows], bool)
    return {
        **metrics,
        **counts,
        "hits10": round(20 * len(rows) * metrics["precision10"]),
        "new_targets_kept": int((kept & added).sum()),
        "new_pairs_kept": int((kept.all(axis=1) & added.any(axis=1)).sum()),
        **exposure_summary(Counter(i for r in records for i in r["ids"]), artists),
        "local_ms": percentiles([r["local_ms"] for r in records]),
    }


def validate(row, base, n):
    require(
        len(row["added"]) == len(row["cross"]) == 2
        and sum(row["added"]) <= row["channel_hits"] <= min(2, row["channel_size"])
        and row["channel_size"] <= 400
        and all(
            not new or cross
            for new, cross in zip(row["added"], row["cross"], strict=True)
        ),
        "Invalid channel counts",
    )
    for name in ("archive", *check.ROUTES):
        r = row[name]
        expanded = name in ("ablation", "full")
        require(
            len(r["ids"]) == 20
            and min(r["ids"]) >= 0
            and max(r["ids"]) < n
            and all(len(set(r["ids"][j : j + 10])) == 10 for j in (0, 10))
            and r["known_positions"] == base["known_positions"]
            and len(r["kept"]) == 2
            and set(r["kept"]) <= {0, 1}
            and sum(r["kept"]) == r["known_hits"] == 2 * r["recall"]
            and r["joint"] == all(r["kept"])
            and r["exact5"] <= r["joint"] <= r["union_joint"] == (r["union_hits"] == 2)
            and np.dot(row["cross"], r["kept"]) == r["cross_hits"]
            and r["cross_top10"]
            <= r["cross_hits"]
            <= r["known_hits"]
            <= r["union_hits"]
            <= r["known_positions"]
            and r["union_hits"] == base["union_hits"] + expanded * sum(row["added"])
            and base["candidates"]
            <= r["candidates"]
            <= base["candidates"] + expanded * row["channel_size"]
            and (expanded or not np.dot(r["kept"], row["added"]))
            and r["displayed_pairs"] == 5
            and 0 < r["local_ms"] < np.inf,
            "Inconsistent cohort outcome",
        )
    require(
        row["ablation"]["candidates"] == row["full"]["candidates"], "Ablation drift"
    )


def reduce():
    meta = check.verify_fit()
    proof = json.loads(conditional_fit.REFERENCE.read_text())
    saved = conditional_check.controls(proof)
    rows = check.read(saved)
    with check.CODES.open("rb") as f:
        artists = np.load(f, allow_pickle=False)
    require(
        len(artists) == proof["fit"]["config"]["catalog"]
        and len(rows) == len(saved) == 1322,
        "Incomplete evaluation",
    )
    for row, (key, n, base) in zip(rows, saved, strict=True):
        require(row["key"] == key and n == sum(row["cross"]), "Unmatched comparison")
        row["archive"] = base
        validate(row, base, len(artists))
    results = {
        name: summary(rows, artists, name) for name in ("archive", *check.ROUTES)
    }
    require(
        all(
            results["archive"][k] == v
            for k, v in proof["restricted"].items()
            if k != "mean_candidates"
        )
        and sum(sum(r["cross"]) for r in rows) == proof["cross"] == 1968,
        "Reference drift",
    )
    draws = np.random.default_rng(42).integers(len(rows), size=(2000, len(rows)))
    effects = {
        name + "_minus_" + ref: conditional_report.contrast(rows, name, ref, draws)
        for name, ref in (
            ("full", "archive"),
            ("full", "ablation"),
            ("full", "restricted"),
            ("restricted", "archive"),
        )
    }
    return {
        "fit": meta,
        "binding": check.header(),
        "reducer": file_hash(__file__),
        "contrast": file_hash(conditional_report.__file__),
        "ledger": file_hash(check.LEDGER),
        "queries": len(rows),
        "cross_positions": proof["cross"],
        "bootstrap": {"unit": "playlist", "draws": 2000, "seed": 42},
        "channel": {
            "candidates": sum(r["channel_size"] for r in rows),
            "hits": sum(r["channel_hits"] for r in rows),
            "incremental": sum(sum(r["added"]) for r in rows),
            "additional_reachable_pairs": results["full"]["union_joint"]
            - results["archive"]["union_joint"],
        },
        "policies": results,
        "contrasts": effects,
        "passed": conditional_report.passed(effects["full_minus_archive"]),
    }


if __name__ == "__main__":
    result = reduce()
    if fit.REPORT.exists():
        require(json.loads(fit.REPORT.read_text()) == result, "Saved aggregate changed")
    else:
        with fit.REPORT.open("x") as f:
            print(json.dumps(result, indent=2, allow_nan=False), file=f)
    print(fit.REPORT, "follow-up", result["passed"])
