"""Day 12 implicit membership and curator-count controls on the sealed development cohort."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import cornac
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import ARCHIVE, COLD, frozen_service
from deployment.day11.tournament import summarize
from deployment.sprint.collect import development, texts
from experiments.cross_cohort import memberships
from mlops.bundle import contract, require
from retrieval.modalities import positive_topk
from retrieval.offline import topk


def dataset(mat, ids):
    row = mat.tocoo()
    return cornac.data.Dataset.build(
        (
            (int(u), ids[i], float(w))
            for u, i, w in zip(row.row, row.col, row.data, strict=True)
        ),
        seed=42,
    )


def backmap(ds, ids):
    idx = {key: i for i, key in enumerate(ids)}
    result = np.full(len(ds.iid_map), -1, dtype=int)
    for key, i in ds.iid_map.items():
        result[i] = idx[key]
    require(
        len(set(result)) == len(result) and (result >= 0).all(),
        "Invalid Cornac catalog",
    )
    return result


def main():
    out = Path("artifacts/day11") / datetime.now(UTC).strftime(
        "baselines-%Y%m%dT%H%M%S%fZ"
    )
    out.mkdir(mode=0o700)
    service = frozen_service()
    cohort = development(service)
    labels = np.array(cohort)[:, 1:3]
    c = service.c
    ref = json.loads(
        Path("experiments/results/day11_stage1_v1/report.json").read_text()
    )["data"]
    require(
        file_hash(COLD) == ref["hashes"]["cold_identity_catalog"],
        "Unverified cold universe",
    )
    B, _ = memberships(
        ARCHIVE,
        SimpleNamespace(
            songs=c.songs, summary={"validation_start": c.summary["training_cutoff"]}
        ),
    )
    require(
        contract(B) == ref["svd_input"]
        and contract(c.interactions) == ref["training_matrices"]["interactions"],
        "Training data drift",
    )
    start = perf_counter()
    train = dataset(B, c.songs)
    pop = cornac.models.MostPop().fit(train)
    counts = np.zeros(service.n)
    counts[backmap(train, c.songs)] = pop.score(0)
    require(np.array_equal(counts, c.popularity), "MostPop drift")
    fit = {"cornac_mostpop": perf_counter() - start}
    start = perf_counter()
    users = dataset(c.interactions, c.songs)
    cf = cornac.models.SVD(k=32, max_iter=20, seed=42, num_threads=1).fit(users)
    factors = np.full((service.n, 32), np.nan, dtype=np.float32)
    factors[backmap(users, c.songs)] = normalize(cf.i_factors)
    valid = np.isfinite(factors).all(axis=1)
    require(valid.sum() == len(users.iid_map), "CF feature drift")
    fit["cornac_svd"] = perf_counter() - start
    with COLD.open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["song_id"]
            require(
                key not in train.iid_map and key not in users.iid_map,
                "Cold entry in train map",
            )
    start = perf_counter()
    text = TfidfVectorizer(dtype=np.float32, ngram_range=(1, 2)).fit_transform(texts())
    fit["metadata_tfidf"] = perf_counter() - start
    results = {}
    with threadpool_limits(limits=1):
        for method, fit_seconds in fit.items():
            times = []
            pools = []
            fallback = 0
            for a, _, _, d in cohort:
                begin = perf_counter()
                rows = []
                for near, far in ((a, d), (d, a)):
                    if method == "metadata_tfidf":
                        scores = (
                            (text @ (2 * text[near] + text[far]).T).toarray().ravel()
                        )
                        ids = positive_topk(scores, 100, (a, d))
                        if not len(ids):
                            fallback += 1
                            ids = topk(counts, 100, (a, d))
                    elif method == "cornac_svd" and valid[near] and valid[far]:
                        scores = factors @ (2 * factors[near] + factors[far])
                        ids = topk(np.where(valid, scores, -np.inf), 100, (a, d))
                    else:
                        fallback += int(method == "cornac_svd")
                        ids = topk(counts, 100, (a, d))
                    require(
                        len(ids) > 0 and not {a, d}.intersection(ids),
                        "Endpoint inclusion",
                    )
                    rows.append(ids)
                times.append(1000 * (perf_counter() - begin))
                pools.append(rows)
            results[method] = summarize(pools, labels, service.n, times, budget=100)
            results[method].update(fit_s=fit_seconds, fallback_slots=fallback)
    report = {
        "started": out.name,
        "cohort": ref["development_sha256"],
        "source": file_hash(Path(__file__)),
        "cornac": cornac.__version__,
        "seed": 42,
        "train_playlist_memberships": int(B.nnz),
        "curator_items": int(valid.sum()),
        "cold_overlap": 0,
        "routes": results,
    }
    (out / "baselines.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(out, [(k, v["100"]["hits"]) for k, v in results.items()])


if __name__ == "__main__":
    main()
