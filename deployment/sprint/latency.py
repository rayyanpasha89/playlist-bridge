"""Label-free application profile. Opt in explicitly to the read-only classroom route."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np

from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles
from deployment.sprint.serve import ColdRouter, Demo


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live-search", action="store_true")
    p.add_argument("--graph-root", type=Path)
    args = p.parse_args()
    start = perf_counter()
    s = frozen_service("mps")
    demo = Demo(s, args.live_search, args.graph_root)
    ready = perf_counter()
    cold = ColdRouter(s)
    setup = perf_counter()
    record = {
        "device": "mps",
        "startup_s": ready - start,
        "content_setup_s": setup - ready,
        "live_search": args.live_search,
        "live_graph": bool(args.graph_root),
    }
    samples = []
    errors = []
    rescues = []
    rng = np.random.default_rng(42)
    for _ in range(201):
        a, d = map(int, rng.choice(2500, 2, replace=False))
        try:
            r = demo.request(a, d)
            samples.append({k: v for k, v in r.items() if k.endswith("_ms")})
        except Exception as exc:  # noqa: BLE001 - record all request failures without private messages
            errors.append(type(exc).__name__)
            if len(errors) >= 3:
                break
        t = perf_counter()
        rows = cold.route(demo.documents[a], (a, d))
        assert len(rows) == 10 and all(np.isfinite(x[2]) for x in rows)
        rescues.append(1000 * (perf_counter() - t))
    record.update(
        errors=errors,
        successes=len(samples),
        first=samples[0] if samples else {},
        warm={k: percentiles([v[k] for v in samples[1:]]) for k in samples[0]}
        if samples
        else {},
        metadata_route_ms=percentiles(rescues),
    )
    path = Path("artifacts/day11/sprint") / datetime.now(UTC).strftime(
        "profile-%Y%m%dT%H%M%S%fZ.json"
    )
    with path.open("x") as f:
        json.dump(record, f, indent=2)
    print(record)


if __name__ == "__main__":
    main()
