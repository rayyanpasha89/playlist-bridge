"""Fit two private training-only controls for EXP-88. No full-training model is read."""

import json
import pickle
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.quality import context
from deployment.quality.candidates import FEATURES
from deployment.quality.cohorts import digest
from deployment.quality.fit import PARAMS, binding
from deployment.quality.report import OUT
from mlops.bundle import require
from models.sprint_calibration import prefix

ROOT = Path("artifacts/quality/exp88")


def inputs():
    stop = frozen_service("mps").c.summary["training_cutoff"]
    service, _, cut = prefix(stop)
    matrix, dates, train, check, boundary = context.history(service, cut, stop)
    prior = json.loads((OUT / "evidence.json").read_text())["fit"]
    require(
        prior["binding"] == binding() and prior["params"] == PARAMS, "Baseline drift"
    )
    info = {
        "prefix_end": cut,
        "holdout_start": boundary,
        "stop": stop,
        "rows": len(dates),
        "train": len(train),
        "check": len(check),
        "catalog": service.n,
        "train_digest": digest(train),
        "check_digest": digest(check),
        "protocol": file_hash("docs/context_protocol.md"),
        "features": list(FEATURES + context.EXTRA),
        "params": PARAMS,
        "sources": {
            **binding(),
            "context.py": file_hash(context.__file__),
            "context_fit.py": file_hash(__file__),
        },
    }
    return context.Context.from_catalog(service, matrix, dates, cut), train, check, info


def sampled(ctx, train):
    rng = np.random.default_rng(42)
    features, labels = [], []
    total = [0, 0]
    for i, (a, b, c, d) in enumerate(train):
        slots = list(ctx.u.generate(a, d))
        for (ids, original, x), target in zip(
            ctx.expand(a, d, slots), (b, c), strict=True
        ):
            y = ids == target
            keep = y | (rng.random(len(ids)) < 0.125)
            features.append(x[keep])
            labels.append(y[keep])
            total[0] += int(original.sum())
            total[1] += len(ids)
        if i % 500 == 0:
            print("prepared", i, flush=True)
    return np.concatenate(features), np.concatenate(labels), total


def fit():
    started = perf_counter()
    ROOT.mkdir(parents=True, exist_ok=False, mode=0o700)
    ctx, train, _, info = inputs()
    print(info["train"], info["check"], info["holdout_start"], flush=True)
    x, y, total = sampled(ctx, train)
    original = x[:, len(FEATURES)].astype(bool)
    report = {"config": info, "prepare_s": perf_counter() - started}
    for name, features, labels, count in (
        ("control", x[original, : len(FEATURES)], y[original], total[0]),
        ("expanded", x, y, total[1]),
    ):
        start = perf_counter()
        with threadpool_limits(limits=6, user_api="openmp"):
            model = HistGradientBoostingClassifier(**PARAMS).fit(features, labels)
        path = ROOT / (name + ".private")
        with path.open("xb") as f:
            pickle.dump(model, f)
        report[name] = {
            "candidates": count,
            "sampled": len(labels),
            "hits": int(labels.sum()),
            "seconds": perf_counter() - start,
            "sha256": file_hash(path),
        }
        print(name, report[name]["hits"], flush=True)
    report["total_s"] = perf_counter() - started
    with (ROOT / "fit.json").open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
