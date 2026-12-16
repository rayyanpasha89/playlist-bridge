"""EXP-94. One matched sampling diagnostic on training data only."""

import json
import pickle
from collections import Counter
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_fit, directional
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.evaluate import assess
from deployment.quality.fit import PARAMS
from deployment.quality.report import METRICS, OUT
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

ROOT = context_fit.ROOT.parent / "exp94"
REPORT = OUT / "sampling.json"
SEEDS = (43, 44, 45)
WIDTH = {"context": 80, "directional": 88}


def matrix(direction, a, d):
    parts = [(ids[mask], x[mask]) for ids, mask, x in direction.slots(a, d)]
    ids, x = zip(*parts, strict=True)
    return ids, np.concatenate(x)


def fit(direction, train):
    rng = [np.random.default_rng(seed) for seed in SEEDS]
    batches = [[] for _ in SEEDS]
    for i, (a, b, c, d) in enumerate(train):
        ids, x = matrix(direction, a, d)
        if not i:
            ctx = direction.ctx
            original = list(ctx.expand(a, d, list(ctx.u.generate(a, d))))
            require(
                np.array_equal(
                    x[:, :80], np.concatenate([f[m] for _, m, f in original])
                )
                and x.shape[1] == 88,
                "Context mismatch",
            )
        y = np.concatenate([ids[0] == b, ids[1] == c])
        for r, batch in zip(rng, batches, strict=True):
            mask = y | (r.random(len(y)) < 0.125)
            batch.append((x[mask], y[mask]))
        if i % 500 == 0:
            print("sample", i, flush=True)
    models = {}
    for seed, batch in zip(SEEDS, batches, strict=True):
        x, y = map(np.concatenate, zip(*batch, strict=True))
        batch.clear()
        for name, width in WIDTH.items():
            with threadpool_limits(limits=6, user_api="openmp"):
                model = HistGradientBoostingClassifier(**PARAMS).fit(x[:, :width], y)
            models[name + str(seed)] = model
            print("fitted", name, seed, len(y), int(y.sum()), flush=True)
    return models


def observe(direction, models, artists, q):
    u = direction.ctx.u
    a, b, c, d = q
    start = perf_counter()
    ids, x = matrix(direction, a, d)
    shared = (perf_counter() - start) * 1000
    cross = [different(u, a, d, t) for t in (b, c)]
    result = {"key": digest(q), "cross": sum(cross)}
    for name, width in WIDTH.items():
        scores = []
        cost = 0
        for seed in (*SEEDS, None):
            label = name + str(seed) if seed else name
            start = perf_counter()
            if seed:
                logits = models[label].decision_function(x[:, :width])
                scores.append(logits)
            else:
                logits = np.mean(scores, axis=0)
            require(np.isfinite(logits).all(), "Invalid predictions")
            ms = (perf_counter() - start) * 1000
            cost += ms
            start = perf_counter()
            pools = [
                p[np.argsort(-s, kind="stable")[:100]]
                for p, s in zip(ids, np.split(logits, [len(ids[0])]), strict=True)
            ]
            timing = shared + (ms if seed else cost) + (perf_counter() - start) * 1000
            row = assess(u.s, artists, q, pools, timing)["mmr"]
            row["cross_hits"] = sum(
                ok and t in p for ok, t, p in zip(cross, (b, c), pools, strict=True)
            )
            result[label] = row
    return result


def summarize(rows, artists):
    out = {"queries": len(rows), "cross": sum(r["cross"] for r in rows)}
    keys = (*METRICS, "cross_hits")
    for name in WIDTH:
        components = [name + str(seed) for seed in SEEDS]
        for label in (*components, name):
            data = [r[label] for r in rows]
            out[label] = {
                **{key: float(np.mean([r[key] for r in data])) for key in METRICS},
                **{
                    key + "_count": int(sum(r[key] for r in data))
                    for key in ("known_hits", "joint", "exact5", "cross_hits")
                },
                **exposure_summary(Counter(i for r in data for i in r["ids"]), artists),
                "local_ms": percentiles([r["local_ms"] for r in data]),
            }
        for r in rows:
            r[name + "_mean"] = {
                key: float(np.mean([r[k][key] for k in components])) for key in keys
            }
    for new, base in [
        ("context", "context_mean"),
        ("directional", "context"),
        *(("directional" + str(seed), "context" + str(seed)) for seed in SEEDS),
    ]:
        delta = {k: directional.contrast(rows, new, base, k) for k in keys}
        if new == "context":
            arr = np.array([r[new]["ndcg10"] - r[base]["ndcg10"] for r in rows])
            idx = np.random.default_rng(42).integers(len(rows), size=(2000, len(rows)))
            interval = np.percentile(arr[idx].mean(axis=1), [1.25, 98.75]).tolist()
            delta["ndcg10"]["ci975"] = interval
        else:
            interval = delta["cross_hits"]["rate_ci975"]
        delta["criterion"] = (
            interval[0] > 0 and min(delta[k]["mean"] for k in ("joint", "recall")) >= 0
        )
        out[new + "_minus_" + base] = delta
    return out


def run():
    require(not REPORT.exists(), "Preserve evidence")
    ctx, train, cases, info = context_fit.inputs()
    require(
        info == json.loads((OUT / "context.json").read_text())["fit"]["config"],
        "Split drift",
    )
    direction = directional.Direction(ctx)
    ROOT.mkdir(exist_ok=True, mode=0o700)
    weights = ROOT / "models.private"
    proof = ROOT / "info.json"
    config = {
        "source": file_hash(__file__),
        "features": file_hash(directional.__file__),
        "protocol": file_hash("docs/sampling_protocol.md"),
        "split": digest(info),
    }
    if not weights.exists():
        start = perf_counter()
        models = fit(direction, train)
        with weights.open("xb") as f:
            pickle.dump(models, f)
        with proof.open("x") as f:
            json.dump(
                {
                    **config,
                    "fit_seconds": perf_counter() - start,
                    "models": file_hash(weights),
                },
                f,
            )
    meta = json.loads(proof.read_text())
    require(
        all(meta[k] == v for k, v in config.items())
        and file_hash(weights) == meta["models"],
        "Fit changed",
    )
    with weights.open("rb") as f:
        models = pickle.load(f)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    ledger = ROOT / "check.private"
    if not ledger.exists():
        with ledger.open("x") as f:
            print(json.dumps(meta), file=f)
    with ledger.open() as f:
        require(json.loads(next(f)) == meta, "Model mismatch")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(cases)
        and all(r["key"] == digest(cases[i]) for i, r in enumerate(rows)),
        "Query mismatch",
    )
    with ledger.open("a") as f:
        for i in range(len(rows), len(cases)):
            row = observe(direction, models, artists, cases[i])
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if i % 250 == 0:
                print("evaluated", i, flush=True)
    report = summarize(rows, artists)
    require(report["cross"] == 1968, "Denominator")
    with REPORT.open("x") as f:
        json.dump(
            {"fit": meta, "ledger": file_hash(ledger), **report},
            f,
            allow_nan=False,
            indent=2,
        )
        f.write("\n")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
