"""Label-free paired CPU comparison. No remote requests, logs or study sessions."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.sprint import serve
from deployment.sprint.host import application
from mlops.bundle import require
from reranking import sprint
from retrieval.offline import topk

OUT = Path("experiments/results/sprint6_v1/compact_cpu.json")


def batch(snapshot, pairs):
    torch = snapshot.torch
    with torch.no_grad():
        a, d = torch.tensor(pairs, device=snapshot.device).T
        q = snapshot.model.queries(a, d)
        return (
            (q.reshape(-1, 128) @ snapshot.items.T)
            .reshape(len(pairs), 2, -1)
            .cpu()
            .numpy()
        )


def compare(demo, pairs):
    trials = {"base": [], "compact": []}
    for i, (a, d) in enumerate(pairs):
        slates = []
        for compact in (True, False) if i % 2 else (False, True):
            start = perf_counter()
            result = demo.request(a, d, compact=compact)
            trial = {
                "caller_ms": (perf_counter() - start) * 1000,
                "feature_ms": result["feature_ms"],
            }
            trials["compact" if compact else "base"].append(trial)
            slates.append(result["slate"])
        require(slates[0] == slates[1], "Slate or explanation drift")
    return {
        name: {k: percentiles([r[k] for r in rows]) for k in rows[0]}
        for name, rows in trials.items()
    }


def study(snapshot, pairs):
    times = {"single": [], "batch8": []}
    same = overlap = 0
    error = 0.0
    for i in range(0, len(pairs), 8):
        group = pairs[i : i + 8]
        outputs = {}
        for name in ("single", "batch8") if i % 16 else ("batch8", "single"):
            start = perf_counter()
            outputs[name] = (
                batch(snapshot, group)
                if name == "batch8"
                else np.stack([snapshot.scores(a, d) for a, d in group])
            )
            times[name].append(1000 * (perf_counter() - start))
        error = max(error, float(np.max(abs(outputs["single"] - outputs["batch8"]))))
        for j, endpoints in enumerate(group):
            for slot in (0, 1):
                a, b = [
                    topk(scores[j, slot], 1000, endpoints)
                    for scores in outputs.values()
                ]
                same += int(np.array_equal(a, b))
                overlap += len(set(a) & set(b))
    return {
        "batch_wall_ms": {k: percentiles(v) for k, v in times.items()},
        "pairs_per_second": {k: len(pairs) * 1000 / sum(v) for k, v in times.items()},
        "max_score_error": error,
        "ordered_matches": same,
        "slots": 2 * len(pairs),
        "overlap1000": overlap / (2000 * len(pairs)),
    }


def run():
    require(not OUT.exists(), "Preserve CPU evidence")
    app = application()
    demo = serve.Demo(app.service)
    rng = np.random.default_rng(9017)
    pairs = [tuple(map(int, rng.choice(2500, 2, replace=False))) for _ in range(128)]
    for compact in (False, True):
        demo.request(0, 1, compact=compact)
    stats = compare(demo, pairs)
    results = {
        "seed": 9017,
        "matched_slates": len(pairs),
        "warm": stats,
        "scoring": study(app.service.snapshot, pairs),
        "hashes": {
            Path(p).name: file_hash(p)
            for p in (__file__, serve.__file__, sprint.__file__)
        },
    }
    with OUT.open("x") as f:
        print(json.dumps(results, indent=2, allow_nan=False), file=f)
    print(results)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
