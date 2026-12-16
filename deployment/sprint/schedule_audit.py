"""EXP-104. Arithmetic on historical service durations, never a live benchmark."""

import json
import math
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from mlops.bundle import require

EVIDENCE = Path("experiments/results/sprint6_v1/evidence.json")
REPORT = EVIDENCE.with_name("scheduling.json")
PROTOCOL = Path("docs/archived_checks_protocol.md")
LIMIT = 150
ROUTES = ("A", "B", "C", "D", "ann")


def durations(lines, count):
    """Use the (query, slot, route) key. Check unused routes and resumed rows too."""
    seen = set()
    chosen = np.empty((count, 2, 2, 2))
    for row in lines:
        i, j, route = row["i"], row["slot"], row["key"]
        key = (i, j, route)
        require(
            type(i) is int
            and 0 <= i < count
            and type(j) is int
            and j in (0, 1)
            and route in ROUTES
            and key not in seen,
            "Unexpected request",
        )
        seen.add(key)
        c, s = row["client_ms"], row["server_ms"]
        require(
            all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in (c, s))
            and math.isclose(c - s, row["client_minus_server_ms"], abs_tol=1e-8),
            "Invalid durations",
        )
        if route in ("A", "ann"):
            chosen[i, j, int(route == "ann")] = c, s
    require(len(seen) == count * 2 * len(ROUTES), "Incomplete trace")
    return chosen


def schedules(x):
    """Shape [query, position, channel]. Combine BEFORE computing percentiles."""
    require(
        x.ndim == 3
        and x.shape[1:] == (2, 2)
        and len(x)
        and np.isfinite(x).all()
        and np.all(x >= 0),
        "Invalid trace shape or values",
    )
    return {
        "serial": x.sum(axis=(1, 2)),
        "parallel_positions": x.sum(axis=2).max(axis=1),
        "ideal_overlap": x.max(axis=(1, 2)),
    }


def summarize(x):
    times = schedules(x)
    draws = np.random.default_rng(42).integers(len(x), size=(2000, len(x)))
    result = {}
    for key, values in times.items():
        tails = np.percentile(values[draws], 95, axis=1)
        result[key] = {
            **percentiles(values),
            "below_150": int((values < LIMIT).sum()),
            "p95_interval": np.percentile(tails, [2.5, 97.5]).tolist(),
        }
    hit = x.max(axis=1) >= LIMIT
    result["at_or_above_150_by_channel"] = dict(
        zip(
            ("neither", "lexical_only", "ann_only", "both"),
            np.bincount(hit[:, 0] + 2 * hit[:, 1], minlength=4).tolist(),
            strict=True,
        )
    )
    return result


def audit():
    proof = json.loads(EVIDENCE.read_text())["replay"]["search"]
    paths = [
        p
        for p in Path("artifacts/day11").glob("search-*/search.private")
        if file_hash(p) == proof["hash"]
    ]
    require(
        len(paths) == 1
        and proof["requests"] == 4500
        and json.loads(paths[0].with_name("done.json").read_text()) == proof,
        "Missing or ambiguous verified trace",
    )
    with paths[0].open() as f:
        x = durations(map(json.loads, f), 450)
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "trace": proof["hash"],
        "scope": "Hypothetical schedules with historical durations held fixed. No application timing.",
        "queries": len(x),
        "checked": proof["requests"],
        "included": x.shape[0] * 4,
        "draws": 2000,
        "seed": 42,
        "client_ms": summarize(x[..., 0]),
        "server_ms": summarize(x[..., 1]),
    }


if __name__ == "__main__":
    result = audit()
    if REPORT.exists():
        require(result == json.loads(REPORT.read_text()), "Saved result mismatch")
    else:
        with REPORT.open("x") as f:
            print(json.dumps(result, indent=2, allow_nan=False), file=f)
    print(REPORT)
