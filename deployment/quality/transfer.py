"""EXP-116. Restrict the trained eight-channel predictor to archived classroom IDs."""

import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality.demo import Challenger
from deployment.quality.report import OUT
from deployment.quality.visibility import visible
from deployment.sprint import archive_trace as trace
from deployment.sprint import classroom_display as display
from deployment.sprint import host
from evaluation.charter_metrics import exposure_summary, query_metrics
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs

PROTOCOL = Path("docs/transfer_protocol.md")
REPORT = OUT / "transfer.json"
METRICS = (
    "ndcg10",
    "precision10",
    "recall",
    "joint",
    "exact5",
    "by_5",
    "artist_ild5",
    "tail10",
)
ARMS = ("blend", "transfer", "mmr", "transfer_mmr")


def supported_order(blend, ids, scores):
    require(
        len(blend) == len(set(blend))
        and len(ids) == len(set(ids)) == len(scores)
        and np.isfinite(scores).all(),
        "Invalid transfer",
    )
    lookup = dict(zip(ids, scores, strict=True))
    positions = [j for j, x in enumerate(blend) if x in lookup]
    ranked = sorted((blend[j] for j in positions), key=lambda x: -lookup[x])
    result = list(blend)
    for j, x in zip(positions, ranked, strict=True):
        result[j] = x
    require(sorted(result) == sorted(blend), "Pool drift")
    return result, len(positions)


def rerank(challenger, a, d, blend):
    slots = list(challenger.union.generate(a, d))
    xs = np.concatenate([row[2] for row in slots])
    predictions = challenger.model.decision_function(xs)
    parts = np.split(predictions, [len(slots[0][0])])
    return zip(
        *(
            supported_order(original, row[0], part)
            for original, row, part in zip(blend, slots, parts, strict=True)
        ),
        strict=True,
    )


def measure(q, pools, pairs, artists, popularity):
    row, ids = query_metrics(q[1:3], pools, pairs, artists, popularity)
    require(len(ids) == 20, "Underfilled metrics")
    return {
        **row,
        **visible(q, pairs[:5].ravel().tolist()),
        "ids": ids,
        "precision10": row["slot_hit10"] / 10,
        "tail10": sum(i >= 10000 for i in ids) / 20,
    }


def contrast(keys, values):
    group = {}
    index = [group.setdefault(k, len(group)) for k in keys]
    m = len(group)
    x = np.asarray(values, dtype=float)
    require(
        m >= 10 and len(keys) == len(x) and np.isfinite(x).all(), "Insufficient groups"
    )
    sizes = np.bincount(index)
    sums = np.bincount(index, weights=x)
    take = np.random.default_rng(42).integers(m, size=(2000, m))
    differences = sums[take].sum(axis=1) / sizes[take].sum(axis=1)
    return {
        "delta": float(x.mean()),
        "ci95": np.percentile(differences, [2.5, 97.5]).tolist(),
        "wins": int((x > 0).sum()),
        "losses": int((x < 0).sum()),
        "ties": int((x == 0).sum()),
    }


def summarize(rows, artists, previous):
    keys = [r["key"] for r in rows]
    n = len(rows)
    result: dict = {
        "playlists": n,
        "creators": len(set(keys)),
        "supported": sum(r["support"] for r in rows),
        "entries": 200 * n,
        "ranker_ms": percentiles([r["ranker_ms"] for r in rows]),
        "decode_mmr_ms": percentiles([r["decode_mmr_ms"] for r in rows]),
    }
    require(
        n == previous["playlists"] and len(set(keys)) == previous["clusters"],
        "Cohort drift",
    )
    for arm in ARMS:
        values = [r[arm] for r in rows]
        row = {k: float(np.mean([v[k] for v in values])) for k in METRICS}
        row.update(
            hits10=round(sum(v["slot_hit10"] * 2 for v in values)),
            positions=sum(v["positions"] for v in values),
            visible=sum(v["by_5"] for v in values),
            hits100=sum(v["known_hits"] for v in values),
            **exposure_summary(Counter(i for v in values for i in v["ids"]), artists),
        )
        require(
            row["hits100"] == previous["retrieval"]["kept100"]
            and round(n * row["joint"]) == previous["retrieval"]["kept100_joint"],
            "Changed recall",
        )
        if arm in ("blend", "mmr"):
            ref = previous[arm]
            require(
                row["hits10"] == ref["hits10"]
                and row["visible"] == ref["by_5"]
                and abs(row["ndcg10"] - ref["ndcg10"]) < 1e-10
                and abs(row["artist_ild5"] - ref["artist_ild"]) < 1e-10,
                "Reference drift",
            )
        result[arm] = row
    for arm, ref in (
        ("transfer", "blend"),
        ("transfer_mmr", "mmr"),
        ("transfer_mmr", "transfer"),
    ):
        result[arm + "_minus_" + ref] = {
            k: contrast(keys, [r[arm][k] - r[ref][k] for r in rows]) for k in METRICS
        }
    return result


def run():
    require(not REPORT.exists(), "Preserve historical comparison")
    archive = display.archive()
    cases, artists, _ = display.panel()
    trace.verify_pools(archive["rows"], display.read(host.EVIDENCE))
    previous = display.read(trace.REPORT)
    require(
        previous["trace"] == display.SEALED
        and previous["pools_sha256"] == trace.pool_hash(archive["rows"]),
        "Trace binding",
    )
    app = host.application()
    challenger = Challenger(app, bundled=True)
    rows = []
    for (q, key, cross), record in zip(cases, archive["rows"], strict=True):
        a, _, _, d = q
        pools = record["pools"]
        blend = record["blend"]["ordered"]
        require(
            record["endpoints"] == [a, d]
            and all(
                len(p) == 100 and sorted(p) == sorted(b)
                for p, b in zip(pools, blend, strict=True)
            ),
            "Invalid inputs",
        )
        start = perf_counter()
        orders, support = rerank(challenger, a, d, blend)
        ranked = perf_counter()
        pairs = order_pairs(orders)
        after = artist_mmr(pairs, artists, 0.25)
        finished = perf_counter()
        ref = order_pairs(blend)
        orderings = {
            "blend": ref,
            "mmr": artist_mmr(ref, artists, 0.25),
            "transfer": pairs,
            "transfer_mmr": after,
        }
        rows.append(
            {
                "key": key,
                "cross": cross,
                "support": sum(support),
                "ranker_ms": (ranked - start) * 1000,
                "decode_mmr_ms": (finished - ranked) * 1000,
                **{
                    arm: measure(q, pools, order, artists, app.service.c.popularity)
                    for arm, order in orderings.items()
                },
            }
        )
    result = summarize(rows, artists, previous["all"])
    cross = summarize(
        [r for r in rows if r["cross"]], artists, previous["both_different"]
    )
    primary = result["transfer_minus_blend"]
    advance = (
        primary["ndcg10"]["ci95"][0] > 0
        and primary["precision10"]["delta"] >= 0
        and primary["by_5"]["delta"] >= 0
    )
    payload = json.dumps(
        {
            "protocol": file_hash(PROTOCOL),
            "source": file_hash(__file__),
            "trace": display.SEALED,
            "pool": previous["pools_sha256"],
            "model": display.read(OUT / "evidence.json")["run"]["model"],
            "all": result,
            "both_different": cross,
            "further_testing": advance,
        },
        allow_nan=False,
        indent=2,
    )
    with REPORT.open("x") as f:
        print(payload, file=f)
    print(primary["ndcg10"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
