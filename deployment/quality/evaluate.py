"""One pass over residual validation. Descriptive original comparison reuses saved baseline."""

import json
import pickle
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE, frozen_service
from deployment.quality.candidates import CHANNELS, FEATURES, Union, metadata
from deployment.quality.cohorts import digest, partition
from deployment.quality.fit import ROOT, binding
from evaluation.charter_metrics import query_metrics
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs, pools_for


def model_and_info():
    info = json.loads((ROOT / "fit.json").read_text())
    path = ROOT / "model.private"
    require(
        info["binding"] == binding() and file_hash(path) == info["sha256_model"],
        "Fit drift",
    )
    # Only the locally fitted object under the owner-only experiment directory.
    with path.open("rb") as stream:
        return pickle.load(stream), info


def rank(slots, model):
    x = np.concatenate([row[2] for row in slots])
    scores = model.decision_function(x)
    require(np.isfinite(scores).all(), "Nonfinite predictions")
    return [
        row[0][np.argsort(-part, kind="stable")[:100]]
        for row, part in zip(slots, np.split(scores, [len(slots[0][0])]), strict=True)
    ]


def assess(s, artists, query, pools, timing):
    a, b, c, d = query
    require(
        len(pools) == 2
        and all(
            len(ids) == len(set(ids)) == 100
            and not {a, d}.intersection(ids)
            and min(ids) >= 0
            and max(ids) < s.n
            for ids in pools
        ),
        "Bad pool",
    )
    start = perf_counter()
    ordered = order_pairs(pools, 100)
    raw_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    displayed = artist_mmr(ordered, artists, 0.25)
    display_ms = raw_ms + (perf_counter() - start) * 1000
    results = {}
    for name, pairs, ms in (("raw", ordered, raw_ms), ("mmr", displayed, display_ms)):
        metrics, ids = query_metrics((b, c), pools, pairs, artists, s.c.popularity)
        require(len(ids) == 20 and all(x != y for x, y in pairs[:5]), "Invalid display")
        results[name] = {
            **metrics,
            "ids": ids,
            "precision10": metrics["slot_hit10"] / 10,
            "tail10": sum(i >= 10000 for i in ids) / 20,
            "local_ms": timing + ms,
        }
    return results


def observe(union, model, artists, q, reference):
    a, b, c, d = q
    s = union.s
    row = {"head": max(a, d) < 2500, "known": int(b >= 0) + int(c >= 0)}
    if reference:
        start = perf_counter()
        pools = pools_for(s, a, d, 100, "mlp_aa_tags")
        row["reference"] = assess(s, artists, q, pools, (perf_counter() - start) * 1000)
    start = perf_counter()
    slots = list(union.generate(a, d))
    generation = (perf_counter() - start) * 1000
    start = perf_counter()
    pools = rank(slots, model)
    row["boost"] = assess(
        s, artists, q, pools, generation + (perf_counter() - start) * 1000
    )
    start = perf_counter()
    pools = [ids[np.argsort(-score, kind="stable")[:100]] for ids, score, _ in slots]
    row["rrf"] = assess(
        s, artists, q, pools, generation + (perf_counter() - start) * 1000
    )
    row["sizes"] = [len(x[0]) for x in slots]
    row["channels"] = []
    for target, (ids, _, features) in zip((b, c), slots, strict=True):
        found = np.flatnonzero(ids == target)
        row["channels"].append(
            []
            if not len(found)
            else [
                name
                for name in CHANNELS
                if features[found[0], FEATURES.index("rr_" + name)] > 0
            ]
        )
    return row


def evaluate():
    require(not (ROOT / "complete.json").exists(), "Preserve completed scoring")
    model, info = model_and_info()
    s = frozen_service("mps")
    matrix, cases, old, panel = partition(
        s.c.songs,
        s.c.summary["training_cutoff"],
        json.loads(FREEZE.read_text())["test_start"],
        True,
    )
    union = Union(s, matrix, metadata(s.c.songs))
    artists = [str(a).strip().casefold() or "unknown" for a in s.c.artists]
    run = {
        "model": info["sha256_model"],
        "panel": panel,
        "old": digest(old),
        "source": file_hash(__file__),
    }
    print(panel, flush=True)
    for label, queries in (("residual", cases), ("original", old)):
        path = ROOT / (label + ".private")
        if not path.exists():
            with path.open("x") as f:
                print(json.dumps(run), file=f)
        with path.open() as f:
            require(json.loads(next(f)) == run, "Incompatible ledger")
            done = 0
            for i, line in enumerate(f):
                require(
                    i < len(queries) and json.loads(line)["key"] == digest(queries[i]),
                    "Ledger drift",
                )
                done += 1
        with path.open("a") as f:
            for i in range(done, len(queries)):
                q = queries[i]
                row = observe(union, model, artists, q, label == "residual")
                print(
                    json.dumps({"key": digest(q), **row}, allow_nan=False),
                    file=f,
                    flush=True,
                )
                if i % 100 == 0:
                    print(label, i, flush=True)
        run[label + "_hash"] = file_hash(path)
    with (ROOT / "complete.json").open("x") as f:
        json.dump(run, f, indent=2)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        evaluate()
