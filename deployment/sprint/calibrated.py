"""Independent, exploratory second pass. Verify the first pass pool digest before reporting."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles, transitions
from deployment.sprint.collect import development
from deployment.sprint.scorecard import BASE, ledger, load_cascade, read, summary
from evaluation.charter_metrics import query_metrics, slot_metrics
from mlops.bundle import require
from models.sprint_calibration import TARGET, features, predict
from reranking.sprint import cap, sort_pool
from retrieval.modalities import fuse
from retrieval.release_policy import artist_mmr, order_pairs


def assess(search, source):
    s = frozen_service()
    cohort = development(s)
    items, _, proof = ledger(search, cohort, s.n)
    first = read(source)
    require(first["search"] == proof, "Search changed")
    cascade = load_cascade(s)
    model = read(TARGET / "model.json")
    require(
        model["source"] == file_hash(Path("models/sprint_calibration.py"))
        and model["stop"] == s.c.summary["training_cutoff"],
        "Challenger drift",
    )
    backward = s.c.edges.T.tocsr()
    fingerprint = hashlib.sha256()
    records = defaultdict(list)
    exposure = defaultdict(Counter)
    times = defaultdict(list)
    errors = []
    truth = []
    forecast = []
    relaxed = 0
    prior = cascade.prior
    for i, (a, b, c, d) in enumerate(cohort):
        pools = []
        for j, (m, x) in enumerate(((s.c.edges, a), (backward, d))):
            row = fuse(
                [items[i, j, "A"], items[i, j, "ann"], transitions(m, x, (a, d))],
                s.n,
                100,
                (a, d),
            )
            fingerprint.update(row.astype("<i4").tobytes())
            pools.append(row)
        raw = [slot_metrics(y, row[:10].tolist()) for y, row in zip((b, c), pools)]
        start = perf_counter()
        scores = s.snapshot.scores(a, d)
        inputs = features(s, cascade.factors, a, d, pools, scores)
        pred = predict(model, inputs)
        require(np.isfinite(pred).all(), "Non-finite prediction")
        ordered = order_pairs([sort_pool(p, v) for p, v in zip(pools, pred)])
        base = 1000 * (perf_counter() - start)
        start = perf_counter()
        diverse = artist_mmr(ordered, cascade.artists, 0.25)
        mmr = base + 1000 * (perf_counter() - start)
        start = perf_counter()
        capped, backfills = cap(diverse, cascade.artists)
        relaxed += backfills
        cap_ms = mmr + 1000 * (perf_counter() - start)
        start = perf_counter()
        ips = order_pairs([sort_pool(p, v / prior[p]) for p, v in zip(pools, pred)])
        ips_ms = base + 1000 * (perf_counter() - start)
        actual = (np.asarray(pools) == np.array([[b], [c]])).astype(int)
        truth.extend(actual.ravel())
        forecast.extend(pred.ravel())
        errors.append(float(np.mean((pred - actual) ** 2)))
        for name, pairs, ms in (
            ("stage1", order_pairs(pools), 0.0),
            ("logistic", ordered, base),
            ("logistic_mmr", diverse, mmr),
            ("logistic_cap", capped, cap_ms),
            ("logistic_ips_proxy", ips, ips_ms),
        ):
            require(
                not np.any(pairs[:, 0] == pairs[:, 1])
                and all(set(pairs[:, j]) == set(pools[j]) for j in (0, 1)),
                "Candidate changed",
            )
            m, ids = query_metrics(
                (b, c), pools, pairs, cascade.artists, s.c.popularity
            )
            m.update(
                precision10=m["slot_hit10"] / 10,
                map10=m["mrr10"],
                raw_precision_delta=m["slot_hit10"] / 10
                - sum(x["hit"] for x in raw) / 20,
                raw_ndcg_delta=m["ndcg10"] - sum(x["ndcg"] for x in raw) / 2,
            )
            records[name].append(m)
            exposure[name].update(ids)
            times[name].append(ms)
    require(
        fingerprint.hexdigest() == first["pools_sha256"], "Identical pools required"
    )
    result = summary(records, exposure, cascade.artists, times)
    reference = result.pop("stage1")
    require(
        reference["ndcg10"] == first["ranking"]["stage1"]["ndcg10"], "Control parity"
    )
    prob = np.array(forecast)
    y = np.array(truth)
    bins = np.array_split(np.argsort(prob), 10)
    calibration = [
        {
            "predicted": float(prob[ix].mean()),
            "observed": float(y[ix].mean()),
            "count": len(ix),
        }
        for ix in bins
    ]
    return {
        "created": datetime.now(UTC).isoformat(),
        "ranking": result,
        "model": {k: v for k, v in model.items() if k not in ("coef", "bias")},
        "model_hash": file_hash(TARGET / "model.json"),
        "pool_hash": fingerprint.hexdigest(),
        "cap_backfills": relaxed,
        "brier": float(np.mean(errors)),
        "constant_train_rate_brier": float(
            np.mean((y - model["hits"] / model["candidates"]) ** 2)
        ),
        "calibration_deciles": calibration,
        "clipped": int((prior == 0.0005).sum()),
        "proxy_quantiles": percentiles(prior),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("search", type=Path)
    p.add_argument("source", type=Path)
    args = p.parse_args()
    with threadpool_limits(limits=1):
        report = assess(args.search, args.source)
    with (BASE / "calibrated.json").open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    print("completed", report["brier"])
