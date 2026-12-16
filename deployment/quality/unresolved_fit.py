"""Fit matched controls for EXP-105 once. Keep projections and trees private."""

import json
import pickle
import resource
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality import conditional_fit, unresolved
from deployment.quality.fit import PARAMS
from deployment.quality.report import OUT
from mlops.bundle import require

ROOT = Path("artifacts/quality/exp105")
WEIGHTS = ROOT / "models.private"
FIT = ROOT / "fit.json"
PROTOCOL = Path("docs/unresolved_context_protocol.md")
REPORT = OUT / "unresolved.json"


def binding():
    return {
        p.name: file_hash(p)
        for p in (
            PROTOCOL,
            Path(__file__),
            Path(unresolved.__file__),
            Path(conditional_fit.__file__),
            conditional_fit.REFERENCE,
        )
    }


def fit():
    require(not ROOT.exists() and not REPORT.exists(), "Preserve EXP-105")
    locked = binding()
    started = datetime.now(UTC).isoformat()
    ctx, train, _, proof = conditional_fit.inputs()
    start = perf_counter()
    song, artist, totals = unresolved.basis(ctx.u, proof["fit"]["config"]["prefix_end"])
    evidence = unresolved.TextContext(ctx, song, artist)
    setup = perf_counter() - start
    print("context setup", round(setup, 2), totals, flush=True)
    rng = np.random.default_rng(42)
    features, labels = [], []
    original = candidates = 0
    for i, (a, b, c, d) in enumerate(train, 1):
        for (ids, old, x), target in zip(evidence.build(a, d), (b, c), strict=True):
            positive = ids == target
            keep = positive | (rng.random(len(ids)) < 0.125)
            features.append(x[keep])
            labels.append(positive[keep])
            original += int(old.sum())
            candidates += len(ids)
        if i % 500 == 0:
            print("supervision", i, flush=True)
    require(
        original == proof["fit"]["control"]["candidates"], "Original candidate drift"
    )
    x, y = np.concatenate(features), np.concatenate(labels)
    del features, labels
    require(len(x) == len(y) and np.isfinite(x).all(), "Training inputs")
    print("matched", len(y), int(y.sum()), flush=True)
    times, models = {}, {}
    for name, width in (("ablation", unresolved.CONTROL), ("full", x.shape[1])):
        tick = perf_counter()
        with threadpool_limits(limits=6, user_api="openmp"):
            models[name] = HistGradientBoostingClassifier(**PARAMS).fit(x[:, :width], y)
        times[name] = perf_counter() - tick
    require(binding() == locked, "Source drift")
    ROOT.mkdir(mode=0o700)
    with WEIGHTS.open("xb") as f:
        pickle.dump((song, artist, models), f)
    meta = {
        "started_utc": started,
        "inputs": locked,
        "prefix_context": totals,
        "setup_s": setup,
        "fit_s": times,
        "elapsed_after_inputs_s": perf_counter() - start,
        "training": len(train),
        "original": original,
        "candidates": candidates,
        "sampled": len(y),
        "positive": int(y.sum()),
        "features": list(unresolved.COLUMNS),
        "artifact": file_hash(WEIGHTS),
        "bytes": WEIGHTS.stat().st_size,
        "rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
    }
    with FIT.open("x") as f:
        print(json.dumps(meta, indent=2, allow_nan=False), file=f)
    print("Completed both locked fits", times)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
