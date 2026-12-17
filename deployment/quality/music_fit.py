"""Fit the three new predictors on identical EXP-88 supervision rows only."""

import hashlib
import json
import pickle
import resource
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality import context_fit
from deployment.quality import music_encoder as encoder
from deployment.quality.candidates import FEATURES
from deployment.quality.fit import PARAMS
from deployment.quality.report import OUT
from mlops.bundle import require

ROOT = Path("artifacts/quality/music_v1")
PROTOCOL = Path("docs/encoder_protocol.md")
BASE = OUT / "context.json"
TREATMENTS = ("lyrics", "walks", "combined")


def sources():
    return {
        p.name: file_hash(p)
        for p in (PROTOCOL, BASE, Path(__file__), Path(encoder.__file__))
    }


def inputs():
    ctx, train, held, split = context_fit.inputs()
    prior = json.loads(BASE.read_text())
    require(
        split == prior["fit"]["config"]
        and len(train) == 3963
        and len(held) == 1322
        and split["prefix_end"] < split["holdout_start"] < split["stop"],
        "Unexpected chronology",
    )
    return ctx, train, held, prior


def select(x, arm):
    n = len(FEATURES)
    require(
        x.shape[1] == n + len(encoder.LYRICS) + len(encoder.WALKS)
        and arm in TREATMENTS,
        "Unexpected features",
    )
    if arm == "lyrics":
        return x[:, : n + len(encoder.LYRICS)]
    if arm == "walks":
        return np.column_stack((x[:, :n], x[:, n + len(encoder.LYRICS) :]))
    return x


def sampling(ctx, train, vectors, expected):
    rng = np.random.default_rng(42)
    graph = encoder.Walks(ctx.u.play)
    features, labels = [], []
    draw = hashlib.sha256()
    count = 0
    for i, (a, b, c, d) in enumerate(train, 1):
        slots = list(ctx.u.generate(a, d))
        steps = graph.steps(a, d)
        for j, (idx, old, x) in enumerate(ctx.expand(a, d, slots)):
            positive = idx == (b, c)[j]
            # Draw in the original EXP-88 expanded order, then keep its control rows.
            mask = (positive | (rng.random(len(idx)) < 0.125)) & old
            count += int(old.sum())
            ids = idx[mask]
            draw.update(np.asarray([i, j, len(ids), *ids], dtype="<i4").tobytes())
            lyrics = encoder.semantic(vectors, (a, d)[j], (d, a)[j], ids)
            features.append(
                np.column_stack(
                    (x[mask, : len(FEATURES)], lyrics, graph.features(steps, j, ids))
                )
            )
            labels.append(positive[mask])
        if i % 500 == 0:
            print(i, "training groups", flush=True)
    y = np.concatenate(labels)
    require(
        (count, len(y), int(y.sum()))
        == tuple(expected[k] for k in ("candidates", "sampled", "hits")),
        "Training draw drift",
    )
    return np.concatenate(features), y, draw.hexdigest()


def fit():
    require(not ROOT.exists() and not (OUT / "music.json").exists(), "Preserve fit")
    start = perf_counter()
    info: dict = {
        "start": datetime.now(UTC).isoformat(),
        "binding": sources(),
        "params": PARAMS,
    }
    ctx, train, _, prior = inputs()
    info["split"] = prior["fit"]["config"]["train_digest"]
    t = perf_counter()
    with threadpool_limits(limits=4, user_api="blas"):
        vectors, info["lyrics"] = encoder.lyrics(ctx.u.s.c.songs)
    info["encode_s"] = perf_counter() - t
    print("joined", info["lyrics"]["joined"], flush=True)
    X, y, info["sample_sha256"] = sampling(ctx, train, vectors, prior["fit"]["control"])
    info.update(
        samples=len(y), positives=int(y.sum()), prepare_s=perf_counter() - start
    )
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (ROOT / "vectors.npy").open("xb") as f:
        np.save(f, vectors, allow_pickle=False)
    info["vectors"] = file_hash(ROOT / "vectors.npy")
    info["models"] = {}
    for arm in TREATMENTS:
        t = perf_counter()
        with threadpool_limits(limits=6, user_api="openmp"):
            model = HistGradientBoostingClassifier(**PARAMS).fit(select(X, arm), y)
        path = ROOT / (arm + ".private")
        with path.open("xb") as f:
            pickle.dump(model, f)
        info["models"][arm] = {
            "sha256": file_hash(path),
            "features": int(model.n_features_in_),
            "seconds": perf_counter() - t,
        }
        print(arm, "fitted", flush=True)
    require(sources() == info["binding"], "Changed source")
    info.update(
        total_s=perf_counter() - start,
        peak_mac_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (ROOT / "fit.json").open("x") as f:
        print(json.dumps(info, allow_nan=False, indent=2), file=f)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
