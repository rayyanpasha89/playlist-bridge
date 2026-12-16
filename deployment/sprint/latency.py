"""Label-free serving profile. Both cloud channels require explicit opt-in."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE_SHA, frozen_service
from deployment.day11.tournament import percentiles
from deployment.sprint import serve
from deployment.sprint.host import application, inventory
from mlops.bundle import require


def measure(demo, cold):
    """Separate first attempt and subsequent requests, even on a cold failure."""
    warm, errors, rescues = [], [], []
    first = None
    rng = np.random.default_rng(42)
    for i in range(201):
        a, d = map(int, rng.choice(2500, 2, replace=False))
        try:
            started = perf_counter()
            result = demo.request(a, d)
            elapsed = 1000 * (perf_counter() - started)
            require(
                len(result["slate"]) == 5
                and all(
                    len(set(row["path"])) == len(row["path"]) == 4
                    and row["path"][0] == a
                    and row["path"][-1] == d
                    for row in result["slate"]
                ),
                "Invalid slate",
            )
            sample = {k: v for k, v in result.items() if k.endswith("_ms")}
            sample["caller_ms"] = elapsed
            require(
                all(np.isfinite(t) and t >= 0 for t in sample.values()), "Timing drift"
            )
            t = perf_counter()
            rows = cold.route(demo.documents[a], (a, d))
            require(
                len(rows) == 10 and all(np.isfinite(x[2]) for x in rows), "Cold route"
            )
            rescues.append(1000 * (perf_counter() - t))
        except Exception as exc:  # noqa: BLE001 - never emit private service messages
            errors.append({"attempt": i + 1, "category": type(exc).__name__})
            if len(errors) >= 3:
                break
            continue
        if i == 0:
            first = sample
        else:
            warm.append(sample)
    attempts = len(warm) + int(first is not None) + len(errors)
    summary = {k: percentiles([v[k] for v in warm]) for k in warm[0]} if warm else {}
    return {
        "attempts": attempts,
        "errors": errors,
        "failure_rate": len(errors) / attempts,
        "successes": attempts - len(errors),
        "first": first,
        "warm_successes": len(warm),
        "warm": summary,
        "metadata_route_ms": percentiles(rescues),
        "caller_p95_under_150ms": summary["caller_ms"]["p95"] < 150
        if len(warm) == 200 and not errors
        else None,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live-search", action="store_true")
    p.add_argument("--graph-root", type=Path)
    p.add_argument("--device", choices=("mps", "cpu"), default="mps")
    args = p.parse_args()
    start = perf_counter()
    record = {
        "started": datetime.now(UTC).isoformat(),
        "device": args.device,
        "live_search": args.live_search,
        "live_graph": bool(args.graph_root),
        "source": file_hash(__file__),
        "service": file_hash(serve.__file__),
        "release": FREEZE_SHA,
        "seed": 42,
    }
    try:
        if args.device == "cpu":
            s = application().service
        else:
            s = frozen_service("mps")
        demo = serve.Demo(s, args.live_search, args.graph_root)
        ready = perf_counter()
        cold = serve.ColdRouter(s)
        record.update(startup_s=ready - start, content_setup_s=perf_counter() - ready)
        if args.device == "cpu":
            record.update(inventory())
        record.update(measure(demo, cold))
    except Exception as exc:  # noqa: BLE001 - record startup failure without endpoint or credentials
        record["setup_failure"] = type(exc).__name__
    record["finished"] = datetime.now(UTC).isoformat()
    directory = Path("artifacts/day11/sprint/serving-profiles")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / datetime.now(UTC).strftime("profile-%Y%m%dT%H%M%S%fZ.json")
    with path.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
    print(path)
    if record.get("successes") != 201:
        raise SystemExit("Incomplete profile. See private diagnostics.")


if __name__ == "__main__":
    main()
