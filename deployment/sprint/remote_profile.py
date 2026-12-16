"""Bounded read-only search trial on label-free endpoint pairs. No Neptune calls."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles
from deployment.sprint import serve
from mlops.bundle import require

OUT = Path("artifacts/host-check/remote.json")
IST = ZoneInfo("Asia/Kolkata")


def allowed(now):
    return (
        now.weekday() < 5
        and now.date().isoformat() <= "2026-12-18"
        and 9 <= now.hour < 19
        and not (now.hour == 18 and now.minute >= 58)
    )


def sample(demo, a, d, mode):
    require(allowed(datetime.now(IST)), "Window closed")
    if mode == "fresh":
        for client in demo.clients:
            client.session.close()
    start = perf_counter()
    result = demo.request(
        a, d, parallel=mode != "serial", reuse=mode in ("parallel", "cached")
    )
    elapsed = (perf_counter() - start) * 1000
    require(result["cache_hit"] == (mode == "cached"), "Unexpected cache behavior")
    trace = result["search_trace"]
    row = {k: v for k, v in result.items() if k.endswith("_ms")}
    row["caller_ms"] = elapsed
    if trace:
        require(
            len(trace) == 2 and all(len(pair) == 2 for pair in trace), "Request count"
        )
        for j, route in enumerate(("bm25", "ann")):
            for k in trace[0][j]:
                row[route + "_" + k] = [pair[j][k] for pair in trace]
            row[route + "_transport_residual_ms"] = [
                pair[j]["http_ms"] - pair[j]["server_ms"] for pair in trace
            ]
    return row, result["slate"]


def run():
    require(
        allowed(datetime.now(IST))
        and not OUT.exists()
        and os.getenv("PB_DEMO_GRAPH_ROOT") is None,
        "Scope",
    )
    OUT.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    start = datetime.now(IST)
    demo = serve.Demo(frozen_service("mps"), True)
    rng = np.random.default_rng(9016)
    timings = {k: [] for k in ("fresh", "serial", "parallel", "cached")}
    same = 0
    for i in range(6):
        a, d = map(int, rng.choice(2500, 2, replace=False))
        order = [("fresh",), ("serial",), ("parallel", "cached")]
        rotation = i % 3
        order = order[rotation:] + order[:rotation]
        observed = {}
        for group in order:
            for mode in group:
                row, slate = sample(demo, a, d, mode)
                timings[mode].append(row)
                observed[mode] = slate
        require(observed["parallel"] == observed["cached"], "Cached output drift")
        same += int(all(r == observed["parallel"] for r in observed.values()))
        print("pairs", i + 1, flush=True)
    summary = {
        mode: {
            k: percentiles(np.asarray([r[k] for r in rows]).ravel()) for k in rows[0]
        }
        for mode, rows in timings.items()
    }
    evidence = {
        "started": start.isoformat(),
        "finished": datetime.now(IST).isoformat(),
        "source": file_hash(__file__),
        "service": file_hash(serve.__file__),
        "search": file_hash("deployment/day11/search.py"),
        "pairs": 6,
        "search_requests": 72,
        "matched_slates": same,
        "cache_matches": 6,
        "seed": 9016,
        "summaries": summary,
        "timings": timings,
    }
    with OUT.open("x") as f:
        json.dump(evidence, f, allow_nan=False, indent=2)
    print("same", same, {k: v["caller_ms"] for k, v in summary.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live-search", action="store_true", required=True)
    p.parse_args()
    run()
