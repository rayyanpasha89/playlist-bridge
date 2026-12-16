"""EXP-96. Constrained display over archived distinct top tens. No new ranking."""

import itertools
import json
from collections import Counter
from time import perf_counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles
from deployment.quality import funnel
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import artist_ild, slot_metrics
from mlops.bundle import require

PERMS = np.array([(0, *p) for p in itertools.permutations(range(1, 5))])
SHIFT = abs(PERMS - np.arange(5)).sum(axis=1)
REPORT = OUT / "assignment.json"


def assign(left, right, affinity):
    require(
        len(set(left)) == len(set(right)) == len(left) == len(right) == 5
        and left[0] != right[0],
        "Bad inputs",
    )
    valid = np.all(left != right[PERMS], axis=1)
    weights = affinity[np.arange(5), PERMS].sum(axis=1)
    require(valid.any() and np.isfinite(weights).all(), "Invalid matching")
    best = np.where(valid, weights, -np.inf).max()
    idx = int(np.argmin(np.where(valid & (weights == best), SHIFT, 100)))
    return np.column_stack((left, right[PERMS[idx]]))


def measure(s, artists, row, archive):
    old = archive["boost"]["mmr"]
    x = np.asarray(old["ids"]).reshape(2, 10)
    targets = [
        x[j, v["mmr"] - 1] if v["mmr"] else -1 for j, v in enumerate(row["slots"])
    ]
    cross = [v["artist"] == "different" for v in row["slots"]]
    require(all(not v["mmr_display"] or v["mmr"] for v in row["slots"]), "Unreachable")
    visible = [bool(v["mmr_display"]) for v in row["slots"]]

    def record(hits, exact, ild, unique, ndcg):
        return {
            "visible": sum(hits),
            "cross": sum(ok and hit for ok, hit in zip(cross, hits, strict=True)),
            "exact": int(exact),
            "ild": ild,
            "distinct": unique,
            "ndcg": ndcg,
        }

    output = {
        "n": sum(cross),
        "archive": record(
            visible,
            old["exact5"],
            old["artist_ild5"],
            old["displayed_distinct_tracks"],
            old["ndcg10"],
        ),
    }
    for name in ("rank", "music"):
        start = perf_counter()
        left, right = x[:, :5]
        affinity = np.zeros((5, 5))
        if name == "music":
            affinity = (s.tags[left] @ s.tags[right].T).toarray().astype(float)
            affinity += s.c.edges[left][:, right].toarray() > 0
        pairs = assign(left, right, affinity)
        ms = (perf_counter() - start) * 1000
        lists = np.vstack([pairs, x[:, 5:].T]).T
        hits = [t in pairs[:, j] for j, t in enumerate(targets)]
        require(
            all(not h or hits[j] for j, h in enumerate(visible)),
            "Display lost a position",
        )
        ndcg = float(
            np.mean(
                [slot_metrics(t, list(lists[j]))["ndcg"] for j, t in enumerate(targets)]
            )
        )
        output[name] = record(
            hits,
            np.any(np.all(pairs == targets, axis=1)),
            artist_ild(pairs, artists),
            len(set(pairs.ravel())),
            ndcg,
        )
        output[name].update(ids=pairs.ravel().tolist(), ms=ms)
    return output


def summarize(rows):
    result = {"queries": len(rows), "cross_positions": sum(r["n"] for r in rows)}
    for name in ("archive", "rank", "music"):
        data = [r[name] for r in rows]
        metrics = {k: sum(r[k] for r in data) for k in ("visible", "cross", "exact")}
        metrics.update(
            {
                k: float(np.mean([r[k] for r in data]))
                for k in ("ild", "distinct", "ndcg")
            }
        )
        if name != "archive":
            ids = np.array([r["ids"] for r in data])
            metrics.update(
                unique_catalog=len(np.unique(ids)),
                tail_share=float(np.mean(ids >= 10000)),
                display_ms=percentiles([r["ms"] for r in data]),
            )
        result[name] = metrics
    idx = np.random.default_rng(42).integers(len(rows), size=(2000, len(rows)))
    for base in ("archive", "rank"):
        contrast = {}
        for k in ("visible", "cross", "exact", "ild", "distinct", "ndcg"):
            delta = np.array([r["music"][k] - r[base][k] for r in rows])
            d = {
                **paired(delta),
                "wins": int((delta > 0).sum()),
                "losses": int((delta < 0).sum()),
            }
            if k in ("visible", "cross"):
                n = np.array([r["n"] if k == "cross" else 2 for r in rows])
                rates = delta[idx].sum(axis=1) / n[idx].sum(axis=1)
                d.update(
                    rate=float(delta.sum() / n.sum()),
                    rate_ci95=np.percentile(rates, [2.5, 97.5]).tolist(),
                )
            contrast[k] = d
        result["music_minus_" + base] = contrast
    delta = result["music_minus_archive"]
    result["criterion"] = (
        delta["cross"]["rate_ci95"][0] > 0
        and delta["exact"]["mean"] >= 0
        and delta["ndcg"]["mean"] >= 0
    )
    return result


def run():
    require(not REPORT.exists(), "Preserve result")
    proof = json.loads(funnel.REPORT.read_text())
    stage = funnel.PRIVATE / "ranks.private"
    ledger = ROOT / "residual.private"
    require(
        file_hash(stage) == proof["derived"]
        and file_hash(ledger) == proof["reference"],
        "Evidence drift",
    )
    s = frozen_service("cpu")
    artists = [str(a).strip().casefold() or "unknown" for a in s.c.artists]
    rows = []
    groups = {}
    with stage.open() as a, ledger.open() as b:
        next(a)
        next(b)
        for line, prior in zip(a, b, strict=True):
            row, archive = json.loads(line), json.loads(prior)
            require(row["key"] == archive["key"], "Query order")
            rows.append(measure(s, artists, row, archive))
            group = "_".join(sorted(v["artist"] for v in row["slots"]))
            groups.setdefault(group, Counter()).update(
                n=1,
                union=int(all(v["rank"] for v in row["slots"])),
                joint=int(bool(row["raw"])),
                shortlist=int(0 < row["raw"] <= 100),
                exact=int(0 < row["mmr"] <= 5),
            )
    report = summarize(rows)
    require(
        len(rows) == 1000
        and report["cross_positions"] == 1433
        and report["archive"]["visible"] == 42,
        "Ledger drift",
    )
    with REPORT.open("x") as f:
        print(
            json.dumps(
                {
                    "source": file_hash(__file__),
                    "protocol": file_hash("docs/display_protocol.md"),
                    "input": file_hash(funnel.REPORT),
                    "pair_subgroups": groups,
                    **report,
                },
                indent=2,
                allow_nan=False,
            ),
            file=f,
        )
    print(report["archive"], report["music"], report["criterion"])


if __name__ == "__main__":
    run()
