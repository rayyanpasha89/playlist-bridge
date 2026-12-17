"""Read aggregate evidence by default. A live check covers one assigned service."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from deployment.day11.audit import frozen_service
from deployment.day11.search import Search
from deployment.day11.workbench import (
    approved_manifest,
    benchmark_scope,
    graph_id,
    gremlin,
)
from deployment.sprint.interim import RESULTS, probe
from deployment.sprint.review_proof import classroom_open, search_proof
from mlops.bundle import require

LIMITS = {"NEXT_TRACK": 3, "PERFORMED_BY": 1, "HAS_TAG": 3}
FILTER = {
    "query": {
        "bool": {
            "filter": [
                {"exists": {"field": "embedding"}},
                {"term": {"embedding_available": True}},
                {"term": {"cold_start": False}},
            ]
        }
    }
}


def saved():
    search_proof()
    graph = json.loads((RESULTS / "evidence.json").read_text())["neptune"]
    check = graph["warm"]["verify"]
    vertices, edges = sum(check["vertices"].values()), sum(check["edges"].values())
    require(
        (vertices, edges) == (175722, 2868316)
        and check["vertices"]["Track"] == 85051
        and check["loader"]["status"] == "LOAD_COMPLETED"
        and check["direct_and_aa_matches"] == 6
        and graph["development"]["matched"] == 900,
        "Saved graph check failed",
    )
    return {
        "source": "saved",
        "documents_with_vectors": 85051,
        "vertices": vertices,
        "edges": edges,
        "matched_neighborhoods": 900,
    }


def within_window():
    require(classroom_open(), "Outside the classroom window")


class WindowedSearch(Search):
    """Enforce the window at each network boundary, including after model load."""

    def version(self):
        within_window()
        return super().version()

    def call(self, method, path="", body=None):
        within_window()
        require(
            not self.write
            and (method, path)
            in {
                ("GET", ""),
                ("GET", "/_count"),
                ("POST", "/_count"),
                ("POST", "/_search"),
            },
            "Read-only classroom route",
        )
        return super().call(method, path, body)


def search_check():
    within_window()
    client = WindowedSearch("warm", cloud=True)
    try:
        result = probe(client, frozen_service("cpu"), "Radiohead", "Coldplay")
        count = client.checked("POST", "/_count", FILTER)
        require(
            count["_shards"]["failed"] == 0
            and count["count"] == result["count"] == 85051
            and len(result["lexical"]) == len(result["neural"]) == 5,
            "Warm count or query drift",
        )
        return {
            "source": "live OpenSearch",
            "documents": 85051,
            "vectors": 85051,
            "bm25_hits": 5,
            "vector_hits": 5,
        }
    finally:
        client.session.close()


def bounded_counts(scope, key):
    """Only the known one-hop fixture. Return counts by relation, never node IDs."""
    anchor = graph_id(scope, key)
    scoped = f".has('pb_scope','{scope}')"
    branches = ",".join(
        f"__.outE('{relation}'){scoped}.limit({n})" for relation, n in LIMITS.items()
    )
    return (
        f"g.V('{anchor}'){scoped}.union({branches})"
        f".filter(__.inV(){scoped}).groupCount().by(label())"
    )


def graph_check(root):
    within_window()
    scope = benchmark_scope(root)
    require(
        os.getenv("PB_APPROVE") == "graph-read/" + scope,
        "Private graph approval required",
    )
    manifest, _ = approved_manifest(root)
    require(manifest["scope"] == scope and manifest["mode"] == "warm", "Wrong graph")
    query = bounded_counts(scope, manifest["fixtures"][0]["anchor"])
    within_window()
    counts = gremlin(query)
    require(
        counts == [LIMITS] and all(type(n) is int for n in counts[0].values()),
        "Unexpected bounded path",
    )
    return {
        "source": "live Neptune",
        "bounded_links": sum(LIMITS.values()),
        "by_label": LIMITS,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--window", action="store_true")
    mode.add_argument("--search", action="store_true")
    mode.add_argument("--graph", type=Path, metavar="PRIVATE_RECEIPT_DIRECTORY")
    args = parser.parse_args(argv)
    if args.window:
        return 0 if classroom_open() else 2
    if (args.search or args.graph) and not classroom_open():
        print("Classroom closed. No live check. Use the saved evidence.")
        return 2
    try:
        result = (
            search_check()
            if args.search
            else graph_check(args.graph)
            if args.graph
            else saved()
        )
        if args.search or args.graph:
            result["completed_ist"] = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(
                timespec="seconds"
            )
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:  # noqa: BLE001 - redact all transport errors at the CLI boundary.
        print(
            "Check unavailable. No fresh service evidence. Keep the saved review separate."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
