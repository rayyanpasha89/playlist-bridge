"""EXP-117. Score the original training check, accounting for all seeds and misses."""

import json
from collections import Counter
from time import perf_counter

import numpy as np
import torch
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_fit, music_encoder, music_fit
from deployment.quality import listwise_fit as fit
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.evaluate import assess
from deployment.quality.music_check import delta
from deployment.quality.report import METRICS
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

SEEDS = tuple(str(seed) for seed in fit.SEEDS)
KEYS = (*METRICS, "cross_hits")


def models(info, prior):
    require(
        info["binding"] == fit.binding()
        and info["train"] == prior["fit"]["config"]["train_digest"]
        and info["slots"] == prior["fit"]["control"]["hits"]
        and file_hash(fit.ROOT / "scale.npz") == info["scale"],
        "Changed fit",
    )
    with np.load(fit.ROOT / "scale.npz", allow_pickle=False) as f:
        mean, std = f["mean"], f["std"]
    loaded = {}
    for seed in SEEDS:
        path = fit.ROOT / f"model-{seed}.pt"
        require(file_hash(path) == info["models"][seed]["hash"], "Changed weights")
        model = fit.network()
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        loaded[seed] = model.eval()
    return loaded, mean, std


@torch.inference_mode()
def observe(ctx, graph, assets, artists, q, old):
    a, b, c, d = q
    nets, mean, std = assets
    start = perf_counter()
    slots = list(fit.candidates(ctx, graph, a, d))
    ids = [p[0] for p in slots]
    x = torch.from_numpy(fit.scale(np.concatenate([p[1] for p in slots]), mean, std))
    shared = perf_counter() - start
    cross = [different(ctx.u, a, d, t) for t in (b, c)]
    ref = old["restricted"]
    require(
        old["key"] == digest(q)
        and old["cross"] == sum(cross)
        and ref["candidates"] == len(x)
        and ref["union_hits"]
        == sum(t in pool for pool, t in zip(ids, (b, c), strict=True)),
        "Check drift",
    )
    result = {"key": old["key"], "restricted": ref, "cross": sum(cross)}
    times = []
    logits = []
    for name in (*SEEDS, "ensemble"):
        start = perf_counter()
        if name == "ensemble":
            scores = np.mean(logits, axis=0)
        else:
            scores = nets[name](x).squeeze(-1).numpy()
            logits.append(scores)
        times.append(perf_counter() - start)
        start = perf_counter()
        require(np.isfinite(scores).all(), "Invalid listwise scores")
        pools = [
            pool[np.argsort(-part, kind="stable")[:100]]
            for pool, part in zip(ids, np.split(scores, [len(ids[0])]), strict=True)
        ]
        ms = (
            shared
            + (sum(times) if name == "ensemble" else times[-1])
            + (perf_counter() - start)
        ) * 1000
        r = assess(ctx.u.s, artists, q, pools, ms)["mmr"]
        r["cross_hits"] = sum(
            ok and t in p for ok, t, p in zip(cross, (b, c), pools, strict=True)
        )
        r["cross_top10"] = sum(
            ok and t in r["ids"][j * 10 : j * 10 + 10]
            for j, (ok, t) in enumerate(zip(cross, (b, c), strict=True))
        )
        result[name] = r
    return result


def summarize(rows, artists):
    result: dict = {
        "playlists": len(rows),
        "cross": sum(r["cross"] for r in rows),
        "known": sum(r["restricted"]["known_positions"] for r in rows),
    }
    for name in ("restricted", *SEEDS, "ensemble"):
        vals = [r[name] for r in rows]
        result[name] = {
            **{k: float(np.mean([v[k] for v in vals])) for k in METRICS},
            **{
                k: sum(v[k] for v in vals)
                for k in ("known_hits", "cross_hits", "cross_top10")
            },
            "hits10": round(2 * sum(v["slot_hit10"] for v in vals)),
            "exact5_count": round(sum(v["exact5"] for v in vals)),
            "joint_count": round(sum(v["joint"] for v in vals)),
            **exposure_summary(Counter(i for v in vals for i in v["ids"]), artists),
            "local_ms": percentiles([v["local_ms"] for v in vals]),
        }
        if name != "restricted":
            result[name + "_minus_restricted"] = {
                k: delta([r[name][k] - r["restricted"][k] for r in rows]) for k in KEYS
            }
    d = result["ensemble_minus_restricted"]
    result["advance_to_proposal"] = (
        d["ndcg10"]["mean"] >= 0.002
        and d["ndcg10"]["ci95"][0] > 0
        and all(d[k]["mean"] >= 0 for k in ("recall", "joint", "cross_hits", "exact5"))
    )
    return result


def check():
    require(not fit.RESULT.exists(), "Preserve completed evaluation")
    ctx, _, held, prior = music_fit.inputs()
    info = json.loads((fit.ROOT / "fit.json").read_text())
    assets = models(info, prior)
    control = context_fit.ROOT / "check.private"
    require(file_hash(control) == prior["ledger"], "Unverified control")
    with control.open() as f:
        next(f)
        old = [json.loads(line) for line in f]
    require(len(old) == len(held) == 1322, "Incomplete reference")
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    graph = music_encoder.Walks(ctx.u.play)
    path = fit.ROOT / "ledger.private"
    header = {
        "source": file_hash(__file__),
        "control": prior["ledger"],
        "fit": file_hash(fit.ROOT / "fit.json"),
    }
    if not path.exists():
        with path.open("x") as f:
            print(json.dumps(header), file=f)
    with path.open() as f:
        require(json.loads(next(f)) == header, "Changed ledger bindings")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(held)
        and all(
            r["key"] == digest(held[i]) and r["restricted"] == old[i]["restricted"]
            for i, r in enumerate(rows)
        ),
        "Mismatched rows",
    )
    with path.open("a") as f:
        for i in range(len(rows), len(held)):
            row = observe(ctx, graph, assets, artists, held[i], old[i])
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if (i + 1) % 250 == 0:
                print(i + 1, "checks", flush=True)
    report = summarize(rows, artists)
    require(
        all(prior["restricted"][k] == report["restricted"][k] for k in METRICS)
        and file_hash(__file__) == header["source"],
        "Control mismatch",
    )
    payload = json.dumps(
        {**header, "training": info, "ledger": file_hash(path), **report},
        indent=2,
        allow_nan=False,
    )
    with fit.RESULT.open("x") as f:
        print(payload, file=f)
    print(report["ensemble_minus_restricted"]["ndcg10"])


if __name__ == "__main__":
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        check()
