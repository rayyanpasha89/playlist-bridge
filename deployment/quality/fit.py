"""EXP-84. Only later training windows supply labels. Keep all files private."""

import json
import pickle
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.quality.candidates import FEATURES, Union, metadata
from deployment.quality.cohorts import partition
from mlops.bundle import require
from models.sprint_calibration import prefix

ROOT = Path("artifacts/quality/exp84")
PARAMS = {
    "max_iter": 80,
    "learning_rate": 0.08,
    "max_leaf_nodes": 15,
    "min_samples_leaf": 100,
    "l2_regularization": 2,
    "early_stopping": False,
    "random_state": 42,
}


def binding():
    return {
        p.name: file_hash(p)
        for p in (
            Path(__file__).with_name(n + ".py")
            for n in ("fit", "cohorts", "candidates")
        )
    }


def fit():
    start = perf_counter()
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    require(not (ROOT / "model.private").exists(), "Preserve model")
    stop = frozen_service("mps").c.summary["training_cutoff"]
    service, _, cut = prefix(stop)
    matrix, cases, _, info = partition(service.c.songs, cut, stop, False)
    union = Union(service, matrix, metadata(service.c.songs))
    info.update(
        binding=binding(),
        params=PARAMS,
        features=FEATURES,
        negative_probability=0.125,
        positive_probability=1,
        fit_weight=1,
        known=sum(t >= 0 for q in cases for t in q[1:3]),
    )
    print("fit groups", len(cases), flush=True)
    chunks = []
    candidates = 0
    for i in range(0, len(cases), 250):
        path = ROOT / f"batch-{i}.npz"
        if not path.exists():
            rng = np.random.default_rng([42, i])
            features, labels, count = [], [], 0
            for a, b, c, d in cases[i : i + 250]:
                for (ids, _, x), target in zip(
                    union.generate(a, d), (b, c), strict=True
                ):
                    y = ids == target
                    keep = y | (rng.random(len(y)) < 0.125)
                    features.append(x[keep])
                    labels.append(y[keep])
                    count += len(ids)
            with path.open("xb") as stream:
                np.savez(
                    stream,
                    x=np.concatenate(features),
                    y=np.concatenate(labels),
                    count=count,
                    binding=json.dumps(info, sort_keys=True),
                )
        with np.load(path, allow_pickle=False) as batch:
            require(
                batch["binding"].item() == json.dumps(info, sort_keys=True),
                "Stale batch",
            )
            chunks.append((batch["x"], batch["y"]))
            candidates += int(batch["count"])
        print(i, round(perf_counter() - start, 2), flush=True)
    x, y = (np.concatenate(col) for col in zip(*chunks, strict=True))
    info.update(
        candidates=candidates,
        sampled=len(y),
        hits=int(y.sum()),
        prepare_s=perf_counter() - start,
    )
    with threadpool_limits(limits=6, user_api="openmp"):
        model = HistGradientBoostingClassifier(**PARAMS).fit(x, y)
    with (ROOT / "model.private").open("xb") as stream:
        pickle.dump(model, stream)
    info.update(
        sha256_model=file_hash(ROOT / "model.private"), total_s=perf_counter() - start
    )
    with (ROOT / "fit.json").open("x") as f:
        json.dump(info, f, indent=2)
    print(info["hits"], info["total_s"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
