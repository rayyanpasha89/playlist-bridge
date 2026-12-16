"""Fixed logistic stacking protocol. Fit on naturally retrieved training-prefix candidates."""

import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import cornac
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, normalize
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import EXPECTED_SHA, file_hash, load_corpus, playlists
from deployment.day11.audit import ARCHIVE, CATALOG, frozen_service
from deployment.day11.tournament import transitions
from deployment.sprint.collect import DEPTH
from experiments.retrieval_controls import tag_indexes
from mlops.bundle import require
from models.sprint_baselines import backmap, dataset
from retrieval.modalities import MetadataBM25, fuse, positive_topk
from retrieval.offline import topk
from retrieval.serving import HybridSnapshot, ServingRetrieval

TARGET = Path("artifacts/day11/sprint/logistic")
FEATURES = (
    "log_rank",
    "ip",
    "aa",
    "tags",
    "cornac",
    "log_pop",
    "log_direct",
    "log_skip",
    "artist",
    "has_tags",
    "has_cf",
    "has_vector",
    "log_support",
)


def features(s, factors, a, d, pools, scores):
    result = []
    pop = s.c.popularity
    for j, (near, far) in enumerate(((a, d), (d, a))):
        ids = pools[j]
        tag = (s.tags[ids] @ (2 * s.tags[near] + s.tags[far]).T).toarray().ravel()
        aa = s.aa.score(near, far, True)[ids]
        cf = factors[ids] @ (2 * factors[near] + factors[far])
        if j == 0:
            direct = s.c.edges[a, ids].toarray().ravel()
            skip = s.c.skips[ids, d].toarray().ravel()
        else:
            direct = s.c.edges[ids, d].toarray().ravel()
            skip = s.c.skips[a, ids].toarray().ravel()
        same = [
            s.c.artists[near] not in (None, "", "unknown")
            and s.c.artists[i] == s.c.artists[near]
            for i in ids
        ]
        cols = (
            np.log1p(np.arange(len(ids))),
            scores[j, ids],
            np.log1p(aa),
            tag,
            np.nan_to_num(cf),
            np.log1p(pop[ids]),
            np.log1p(direct),
            np.log1p(skip),
            same,
            np.diff(s.tags.indptr)[ids] > 0,
            np.isfinite(cf),
            s.snapshot.support[ids],
            np.full(len(ids), np.log1p(pop[near])),
        )
        row = np.column_stack(cols)
        require(
            row.shape == (100, len(FEATURES)) and np.isfinite(row).all(),
            "Stacking features",
        )
        result.append(row)
    return np.stack(result)


def predict(model, x):
    require(tuple(model["features"]) == FEATURES, "Feature order")
    logits = x @ np.array(model["coef"]) + model["bias"]
    return 1 / (1 + np.exp(-np.clip(logits, -40, 40)))


def prefix(stop):
    origin = json.loads(
        Path(
            "experiments/results/pair_ranker_robustness_v1_mps/run_metadata.json"
        ).read_text()
    )
    root = Path("data/processed/pair_ranker_robustness_v1_mps/prefix86")
    require(
        file_hash(ARCHIVE) == EXPECTED_SHA
        and file_hash(CATALOG) == origin["catalog_sha256"]
        and file_hash(root / "manifest.json") == origin["artifact_hashes"]["prefix86"],
        "Prefix artifact integrity",
    )
    dates = sorted(
        p["timestamp"]
        for p in playlists(ARCHIVE)
        if p.get("timestamp") and p["timestamp"] < stop
    )
    cut = dates[int(0.8 * len(dates))]
    c = load_corpus(
        ARCHIVE, 1000000, 1500, seed=91, endpoint_catalog_size=2500, cutoffs=(cut, stop)
    )
    sha = hashlib.sha256(json.dumps(c.songs).encode()).hexdigest()
    require(
        cut < stop
        and sha == origin["prefix_catalog_id_hash"]
        and len(c.validation) == 1500
        and c.summary["test_start"] == stop,
        "Prefix boundary",
    )
    with CATALOG.open(newline="") as stream:
        table = {row["song_id"]: row for row in csv.DictReader(stream)}
    rows = [table[key] for key in c.songs]
    # No behaviour-derived labels or text from the later part of training.
    docs = [
        (row["artist_name"] + " " + row["title"]).strip() or fallback
        for row, fallback in zip(rows, c.documents)
    ]
    tags = tag_indexes([r["tags_json"] or "{}" for r in rows])[0]["tags_df3"]
    snapshot = HybridSnapshot(root, sha, "mps")
    return ServingRetrieval(c, tags, snapshot), MetadataBM25(docs), cut


def fit():
    require(not (TARGET / "model.json").exists(), "Preserve completed model")
    start = perf_counter()
    stop = frozen_service().c.summary["training_cutoff"]
    s, bm, cut = prefix(stop)
    ds = dataset(s.c.interactions, s.c.songs)
    bpr = cornac.models.BPR(
        k=32, max_iter=25, num_threads=1, seed=42, verbose=False
    ).fit(ds)
    factors = np.full((s.n, 32), np.nan, np.float32)
    factors[backmap(ds, s.c.songs)] = normalize(bpr.i_factors)
    matrices = (s.c.edges, s.c.edges.T.tocsr())
    X = []
    Y = []
    for i, (a, b, c, d) in enumerate(s.c.validation):
        scores = s.snapshot.scores(a, d)
        pools = []
        for j, (x, y) in enumerate(((a, d), (d, a))):
            ex = (a, d)
            channels = (
                positive_topk(bm.score(x, y), DEPTH, ex),
                topk(scores[j], DEPTH, ex),
                transitions(matrices[j], x, ex),
            )
            pools.append(fuse(channels, s.n, 100, ex))
        X.append(features(s, factors, a, d, pools, scores))
        Y.append(np.array(pools) == np.array([[b], [c]]))
        if i % 300 == 0:
            print("prefix groups", i, flush=True)
    x = np.array(X).reshape(-1, len(FEATURES))
    y = np.array(Y).ravel()
    scaler = StandardScaler().fit(x)
    reg = LogisticRegression(C=1, max_iter=500, random_state=42).fit(
        scaler.transform(x), y
    )
    coef = reg.coef_[0] / scaler.scale_
    record = {
        "features": FEATURES,
        "coef": coef.tolist(),
        "bias": float(reg.intercept_[0] - coef @ scaler.mean_),
        "cutoff": cut,
        "stop": stop,
        "groups": len(X),
        "candidates": len(y),
        "hits": int(y.sum()),
        "fit_s": perf_counter() - start,
        "source": file_hash(Path(__file__)),
    }
    require(
        np.allclose(predict(record, x), reg.predict_proba(scaler.transform(x))[:, 1]),
        "Export drift",
    )
    TARGET.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (TARGET / "model.json").open("x") as f:
        json.dump(record, f, allow_nan=False)
    print(record["hits"], record["fit_s"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
