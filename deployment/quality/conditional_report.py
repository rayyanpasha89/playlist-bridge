"""EXP-101. Reproduce paired aggregates without model inference or service calls."""

import json
from collections import Counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import conditional_check as check
from deployment.quality import conditional_fit as fit
from deployment.quality.conditional import ROUTES
from deployment.quality.report import METRICS
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require


def ratio(numerator, denominator, draws):
    """Playlist bootstrap with both slots and both policies sampled together."""
    x, y = np.asarray(numerator, float), np.asarray(denominator, float)
    require(
        x.shape == y.shape
        and np.isfinite(x).all()
        and np.isfinite(y).all()
        and (y >= 0).all()
        and y.sum() > 0,
        "Invalid ratio",
    )
    denom = y[draws].sum(axis=1)
    require((denom > 0).all(), "Empty bootstrap sample")
    sample = x[draws].sum(axis=1) / denom
    return {
        "mean": float(x.sum() / y.sum()),
        "ci95": np.percentile(sample, [2.5, 97.5]).tolist(),
        "wins": int((x > 0).sum()),
        "losses": int((x < 0).sum()),
        "ties": int((x == 0).sum()),
    }


def standardize(rows, draws):
    a = {k: np.array([r["audit"][k] for r in rows]) for k in rows[0]["audit"]}
    totals = {k: int(x.sum()) for k, x in a.items() if k != "weighted_multi_hits"}
    result: dict[str, object] = {**totals}
    for name in ("single", "multi"):
        result[name + "_per_1000"] = 1000 * totals[name + "_hits"] / totals[name]
    weights = a["single_overlap"]
    raw = a["single_matched_hits"]
    adjusted = a["weighted_multi_hits"]
    result["single_matched_per_1000"] = 1000 * float(raw.sum() / weights.sum())
    result["multi_matched_per_1000"] = 1000 * float(adjusted.sum() / weights.sum())
    result["matched_difference_per_1000"] = ratio(
        1000 * (adjusted - raw), weights, draws
    )
    return result


def summary(rows, artists, name):
    records = [r[name] for r in rows]
    metrics = {k: float(np.mean([r[k] for r in records])) for k in METRICS}
    out: dict[str, object] = {**metrics}
    keys = (
        "candidates",
        "known_positions",
        "union_hits",
        "union_joint",
        "known_hits",
        "cross_hits",
        "cross_top10",
        "channel_hits",
        "channel_size",
        "channel_underfill",
        "incremental_hits",
        "incremental_kept",
    )
    out.update({k: int(sum(r[k] for r in records)) for k in keys if k in records[0]})
    out.update(
        joint_count=round(metrics["joint"] * len(rows)),
        exact5_count=round(metrics["exact5"] * len(rows)),
        hits10=round(metrics["precision10"] * 20 * len(rows)),
        exposure_scope="distinct top ten per slot",
        **exposure_summary(Counter(i for r in records for i in r["ids"]), artists),
        local_ms=percentiles([r["local_ms"] for r in records]),
        single_kept=int(sum(np.dot(r["single"], r[name]["kept"]) for r in rows)),
        single_top10=int(
            sum(
                r["audit"]["single_top10"]
                if name == "archive"
                else r[name]["single_top10"]
                for r in rows
            )
        ),
    )
    return out


def contrast(rows, new, ref, draws):
    changes = {}
    for key in (
        "cross_hits",
        "recall",
        "joint",
        "precision10",
        "ndcg10",
        "exact5",
        "artist_ild5",
        "tail10",
    ):
        delta = [r[new][key] - r[ref][key] for r in rows]
        denom = (
            [sum(r["cross"]) for r in rows]
            if key == "cross_hits"
            else np.ones(len(rows))
        )
        changes[key] = ratio(delta, denom, draws)
    diffs = np.array([r[new]["kept"] for r in rows]) - np.array(
        [r[ref]["kept"] for r in rows]
    )
    cross = np.array([r["cross"] for r in rows])
    for name, d in (("all", diffs), ("cross", diffs[cross])):
        changes[name + "_positions"] = {
            "rescued": int((d > 0).sum()),
            "displaced": int((d < 0).sum()),
        }
    return changes


def passed(primary):
    cross = primary["cross_hits"]
    return bool(
        cross["mean"] >= 0.005
        and cross["ci95"][0] > 0
        and all(
            primary[k]["mean"] >= 0 for k in ("recall", "joint", "ndcg10", "exact5")
        )
    )


def reduce():
    proof = json.loads(fit.REFERENCE.read_text())
    meta = json.loads(fit.FIT.read_text())
    require(
        all(meta[k] == v for k, v in fit.binding().items())
        and file_hash(fit.WEIGHTS) == meta["weights"],
        "Model drift",
    )
    saved = check.controls(proof)
    rows = check.read(saved)
    with check.ARTISTS.open("rb") as f:
        artists = np.load(f, allow_pickle=False)
    require(
        len(artists) == proof["fit"]["config"]["catalog"] and len(rows) == len(saved),
        "Incomplete ledger",
    )
    for row, (key, n, base) in zip(rows, saved, strict=True):
        require(
            key == row["key"]
            and n == sum(row["cross"])
            and len(row["cross"]) == len(row["single"]) == 2,
            "Cross denominator drift",
        )
        row["archive"] = base
        for name in ("archive", *ROUTES):
            r = row[name]
            require(
                len(r["ids"]) == 20
                and all(len(set(r["ids"][i : i + 10])) == 10 for i in (0, 10))
                and 0 <= min(r["ids"]) <= max(r["ids"]) < len(artists)
                and len(r["kept"]) == 2
                and set(r["kept"]) <= {0, 1}
                and sum(r["kept"]) == r["known_hits"] == 2 * r["recall"]
                and int(all(r["kept"])) == r["joint"]
                and np.dot(r["kept"], row["cross"]) == r["cross_hits"]
                and r["cross_top10"]
                <= r["cross_hits"]
                <= r["known_hits"]
                <= r["union_hits"]
                <= r["known_positions"]
                and r["exact5"] <= r["joint"] <= r["union_joint"]
                and 0 < r["local_ms"] < np.inf,
                "Invalid result row",
            )
            if name != "archive":
                require(
                    r["union_hits"] == base["union_hits"] + r["incremental_hits"]
                    and r["incremental_kept"]
                    <= r["incremental_hits"]
                    <= r["channel_hits"]
                    and base["candidates"]
                    <= r["candidates"]
                    <= base["candidates"] + r["channel_size"],
                    "Invalid incremental support",
                )
    draws = np.random.default_rng(42).integers(len(rows), size=(2000, len(rows)))
    policies = {name: summary(rows, artists, name) for name in ("archive", *ROUTES)}
    require(
        all(
            v == policies["archive"][k]
            for k, v in proof["restricted"].items()
            if k != "mean_candidates"
        )
        and sum(sum(r["cross"]) for r in rows) == proof["cross"] == 1968,
        "Archived totals changed",
    )
    effects = {
        name + "_minus_" + base: contrast(rows, name, base, draws)
        for name, base in (
            ("fixed", "archive"),
            ("marginal", "fixed"),
            ("conditional", "fixed"),
            ("conditional", "marginal"),
        )
    }
    return {
        "fit": meta,
        "binding": check.header(),
        "ledger": file_hash(check.LEDGER),
        "reducer": file_hash(__file__),
        "queries": len(rows),
        "cross_positions": proof["cross"],
        "bootstrap": {"unit": "playlist", "draws": len(draws), "seed": 42},
        "policies": policies,
        "contrasts": effects,
        "agreement": standardize(rows, draws),
        "passed": passed(effects["fixed_minus_archive"]),
    }


def main():
    report = reduce()
    if fit.REPORT.exists():
        require(json.loads(fit.REPORT.read_text()) == report, "EXP-101 replay drift")
        print("Reproduced immutable aggregate")
    else:
        with fit.REPORT.open("x") as f:
            print(json.dumps(report, indent=2, allow_nan=False), file=f)
    for name, entry in report["policies"].items():
        print(
            name,
            entry["cross_hits"],
            entry["known_hits"],
            entry["joint_count"],
            entry["ndcg10"],
        )
    print(report["contrasts"]["fixed_minus_archive"]["cross_hits"], report["passed"])


if __name__ == "__main__":
    main()
