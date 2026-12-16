"""Cornac BPR rank feature. No user identity or synthetic rating at inference."""

import json
from pathlib import Path
from time import perf_counter

import cornac
import numpy as np
from sklearn.preprocessing import normalize

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from mlops.bundle import contract, require
from models.sprint_baselines import backmap, dataset

ROOT = Path("artifacts/day11/sprint/bpr")


def fit():
    c = frozen_service().c
    ref = json.loads(
        Path("experiments/results/day11_stage1_v1/report.json").read_text()
    )["data"]
    require(
        contract(c.interactions) == ref["training_matrices"]["interactions"],
        "Training drift",
    )
    ROOT.mkdir(mode=0o700)
    ds = dataset(c.interactions, c.songs)
    start = perf_counter()
    model = cornac.models.BPR(
        k=32, max_iter=25, num_threads=1, seed=42, verbose=False
    ).fit(ds)
    items = np.full((len(c.songs), 32), np.nan, np.float32)
    items[backmap(ds, c.songs)] = normalize(model.i_factors)
    seconds = perf_counter() - start
    np.save(ROOT / "items.npy", items)
    record = {
        "fit_s": seconds,
        "seed": 42,
        "iterations": 25,
        "dimension": 32,
        "version": cornac.__version__,
        "hash": file_hash(ROOT / "items.npy"),
        "catalog": ref["hashes"]["multimodal_catalog"],
        "supported": int(np.isfinite(items).all(axis=1).sum()),
        "bytes": items.nbytes,
    }
    (ROOT / "meta.json").write_text(json.dumps(record))
    print(record)


if __name__ == "__main__":
    fit()
