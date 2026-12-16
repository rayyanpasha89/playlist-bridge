"""EXP-111. One offline observation of compact serving with archived classroom lists."""

import argparse
import hashlib
import json
import os
import resource
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.sprint import evidence, graph_probe, host, scorecard, serve
from mlops.bundle import require

PRIVATE = Path("artifacts/quality/exp111/requests.private")
REPORT = host.EVIDENCE.with_name("classroom_display.json")
PROTOCOL = Path("docs/classroom_display_protocol.md")
POLICIES = ("blend", "mmr", "capped", "logistic_mmr")


def bindings():
    return {
        str(p): file_hash(p)
        for p in (
            PROTOCOL,
            host.EVIDENCE,
            host.FREEZE,
            Path("deployment/sprint/archive_trace.py"),
            Path("deployment/sprint/serve.py"),
            Path("deployment/sprint/scorecard.py"),
            Path("deployment/sprint/fusion.py"),
            Path("deployment/sprint/host.py"),
            Path("deployment/sprint/graph_probe.py"),
            Path("models/sprint_calibration.py"),
            Path("reranking/sprint.py"),
            Path("retrieval/release_policy.py"),
        )
    }


def inputs(edges):
    """The Workbench plan has only anchors and hashes. Never read targets here."""
    from types import SimpleNamespace

    history = scorecard.read(host.EVIDENCE)
    prior = history["replay"]
    graph = history["neptune"]["development"]
    plan = scorecard.read(host.SPRINT / "anchors.private")
    endpoints = [
        (x[0], None, None, y[0]) for x, y in zip(plan[::2], plan[1::2], strict=True)
    ]
    snapshot = SimpleNamespace(c=SimpleNamespace(edges=edges))
    require(
        len(plan) == graph["matched"] == 900
        and graph_probe.digest_plan(plan) == prior["graph_plan"] == graph["plan"]
        and plan == list(graph_probe.local_plan(snapshot, endpoints)),
        "Directed graph changed",
    )
    root = evidence.only(host.SPRINT.parent, "search-*/search.private").parent
    items, _, proof = scorecard.ledger(root, endpoints, edges.shape[0])
    require(proof == prior["search"] and proof["requests"] == 4500, "Search changed")
    return endpoints, items, history


def pool_hash(rows):
    fingerprint = hashlib.sha256()
    for row in rows:
        for pool in row["pools"]:
            fingerprint.update(np.asarray(pool, dtype="<i4").tobytes())
    return fingerprint.hexdigest()


def verify_pools(rows, history):
    require(
        len(rows) == 450
        and pool_hash(rows)
        == history["replay"]["pools_sha256"]
        == history["calibrated"]["pool_hash"],
        "Day 12 pool or order drift",
    )


class ArchivedDemo(serve.Demo):
    """Replace the network boundary only. Never initialize a live client."""

    def __init__(self, service, endpoints, items):
        super().__init__(service, live=False)
        self.endpoints = endpoints
        self.items = items
        # Demo selects its three-channel branch by the presence of clients.
        # A sentinel intentionally has no network methods or credentials.
        self.clients = [object()]
        self.position = -1

    def remote(self, a, d, *, reuse, parallel):
        i = self.position
        require(
            not reuse
            and 0 <= i < len(self.endpoints)
            and self.endpoints[i] == (a, None, None, d),
            "Unbound archive request",
        )
        rows = [[self.items[i, j, k].tolist() for k in ("A", "ann")] for j in (0, 1)]
        return rows, []


def observe(demo, i):
    """Single-process audit observers return the original functions' exact outputs."""
    demo.position = i
    a, _, _, d = demo.endpoints[i]
    pools, orders = [], []
    fuse = serve.compact_fuse
    order_pairs = serve.order_pairs

    def fusion(group):
        result = fuse(group)
        pools.append(result.tolist())
        return result

    def decode(ordered):
        orders.append([row.tolist() for row in ordered])
        return order_pairs(ordered)

    record: dict = {"endpoints": [a, d]}
    with (
        patch.object(serve, "compact_fuse", fusion),
        patch.object(serve, "order_pairs", decode),
    ):
        for policy in POLICIES:
            pools.clear()
            orders.clear()
            response = demo.request(a, d, policy, reuse=False, parallel=False)
            require(
                len(orders) == 1
                and len(pools) == 2
                and all(
                    len(p) == len(set(p)) == 100 and sorted(p) == sorted(r)
                    for p, r in zip(pools, orders[0], strict=True)
                ),
                "Malformed serving order",
            )
            if policy == "blend":
                record["pools"] = pools.copy()
            require(record["pools"] == pools, "Policy changed pool")
            if policy in ("mmr", "capped"):
                require(orders[0] == record["blend"]["ordered"], "Blend drift")
            record[policy] = {
                "ordered": orders[0],
                "slate": response["slate"],
                "backfills": response["backfills"],
            }
    return record


def capture():
    require(sys.platform == "darwin", "Expected Mac RSS units")
    require(not PRIVATE.exists() and not REPORT.exists(), "Preserve previous audit")
    started = perf_counter()
    hashes = bindings()
    service = host.application().service
    endpoints, items, history = inputs(service.c.edges)
    demo = ArchivedDemo(service, endpoints, items)
    rows = [observe(demo, i) for i in range(len(endpoints))]
    verify_pools(rows, history)
    require(hashes == bindings(), "Code changed during capture")
    result = {
        "bindings": hashes,
        "rows": rows,
        "finished": datetime.now(UTC).isoformat(),
        "seconds": perf_counter() - started,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    payload = json.dumps(result, allow_nan=False, separators=(",", ":"))
    PRIVATE.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    with PRIVATE.open("x") as f:
        os.fchmod(f.fileno(), 0o600)
        print(payload, file=f)
    print("Sealed offline archive", len(rows), "requests", file_hash(PRIVATE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", required=True)
    parser.parse_args()
    with threadpool_limits(limits=1):
        capture()
