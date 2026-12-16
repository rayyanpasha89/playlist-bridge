"""Projector-safe reads of classroom evidence. No credential or network access."""

import hashlib
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from deployment.day11.search import encode, mapping
from deployment.sprint.interim import RESULTS
from mlops.bundle import require


def classroom_open(now=None):
    local = (now or datetime.now(ZoneInfo("Asia/Kolkata"))).astimezone(
        ZoneInfo("Asia/Kolkata")
    )
    return (
        date(2026, 12, 14) <= local.date() <= date(2026, 12, 18)
        and local.weekday() < 5
        and 9 <= local.hour < 19
    )


def search_proof():
    record = json.loads((RESULTS / "evidence.json").read_text())["search"]["warm"]
    spec = mapping()
    summary = record["cloud_search"]
    require(
        record["mapping_sha256"] == hashlib.sha256(encode(spec)).hexdigest()
        and summary["count"] == summary["vector_flags"] == 85051,
        "Warm index evidence changed",
    )
    props = spec["mappings"]["properties"]
    fields = {
        "similarity": spec["settings"]["index"]["similarity"]["pb_bm25"],
        "title": props["title"],
        "embedding": props["embedding"],
    }
    timing = {
        key: summary["queries"][key]["warm"]["client_ms"]["p95"]
        for key in ("A", "vector")
    }
    return fields, timing


def graph_schema(edges):
    """Counts label the edge types in this schema, never individual track links."""
    connections = [
        ("Curator", "SELECTED", "Track"),
        ("Track", "PERFORMED_BY", "Artist"),
        ("Track", "HAS_TAG", "Tag"),
        ("Track", "NEXT_TRACK", "Track"),
        ("Track", "SKIP_TRACK", "Track"),
    ]
    statements = [
        f'{source} -> {target} [label="{key}    {int(edges[key]):,}"];'
        for source, key, target in connections
    ]
    return (
        'digraph { rankdir=LR; bgcolor="#F4FAF8"; pad=".25"; '
        'node [shape=box, style="rounded,filled", fillcolor="#DBF0EB", '
        'color="#388077", fontcolor="#123C42"]; '
        'edge [color="#317366", fontcolor="#29485A"]; ' + " ".join(statements) + "}"
    )
