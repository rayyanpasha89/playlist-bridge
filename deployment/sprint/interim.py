"""Read-only demonstration of the approved warm index and saved graph receipts."""

import json
import os
from datetime import datetime
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from deployment.day11.catalog import queries
from deployment.day11.search import lexical, validate_mapping, vector
from deployment.day11.workbench import graph_id, scope_name
from mlops.bundle import require

RESULTS = Path("experiments/results/sprint6_v1")
PRIVATE = Path("artifacts/day11/sprint")


def lookup(client, body):
    start = perf_counter()
    data = client.checked(
        "POST", "/_search", {**body, "_source": ["artist_name", "title"]}
    )
    elapsed = (perf_counter() - start) * 1000
    hits = data["hits"]["hits"]
    require(
        0 < len(hits) <= body["size"]
        and all(h["_index"] == client.index for h in hits)
        and len({h["_id"] for h in hits}) == len(hits),
        "Check named index and query",
    )
    return hits, {"client": round(elapsed, 2), "server": data["took"]}


def display(hits):
    return [
        {
            "Rank": i,
            "Artist": h["_source"].get("artist_name", "Unavailable"),
            "Song": h["_source"].get("title", "Unavailable"),
            "Score": round(h["_score"], 4),
        }
        for i, h in enumerate(hits, 1)
    ]


def probe(client, service, opening, destination):
    require(
        not client.write and client.index == os.environ["PB_SEARCH_BENCHMARK"],
        "Wrong read scope",
    )
    require(
        all(0 < len(s.strip()) <= 100 for s in (opening, destination)),
        "Two public music terms required",
    )
    version = client.version()
    raw = client.checked("GET")
    require(list(raw) == [client.index], "Unexpected index")
    actual = raw[client.index]
    validate_mapping(actual)
    count = client.checked("GET", "/_count")["count"]
    require(count == service.n == 85051, "Warm catalog size drift")
    props = actual["mappings"]["properties"]
    mapping = {
        "similarity": actual["settings"]["index"]["similarity"]["pb_bm25"],
        "title": props["title"],
        "embedding": props["embedding"],
    }
    body = lexical(opening, "A", 5)
    first, lt = lookup(client, body)
    last, _ = lookup(client, lexical(destination, "A", 5))
    ids = first[0]["_id"], last[0]["_id"]
    require(ids[0] != ids[1], "Select distinct endpoints")
    a, d = (service.c.songs.index(k) for k in ids)
    nearest, vt = lookup(client, vector(queries(service, a, d)[0], 5, ids))
    require(not set(ids).intersection(h["_id"] for h in nearest), "Endpoint leakage")
    return {
        "time": datetime.now(ZoneInfo("Asia/Kolkata")).strftime(
            "%d %b %Y · %H:%M:%S IST"
        ),
        "index": client.index,
        "count": count,
        "version": ".".join(str(version[k]) for k in ("major", "minor", "patch")),
        "mapping": mapping,
        "lexical": display(first),
        "neural": display(nearest),
        "endpoints": [display(h)[0]["Song"] for h in (first, last)],
        "lexical_ms": lt,
        "neural_ms": vt,
        "query": body["query"],
    }


def graph_cells(scope, anchor):
    prefix, run = scope.split("_")
    require(scope_name(prefix, run) == scope, "Invalid scope")
    vertex = graph_id(scope, anchor)
    scoped = f".has('pb_scope','{scope}')"
    base = f"g.V('{vertex}')" + scoped
    # A single limit on all edges can return only tags for a high-degree song.
    branches = ",".join(
        f"__.outE('{label}'){scoped}.limit({limit})"
        for label, limit in (("NEXT_TRACK", 3), ("PERFORMED_BY", 1), ("HAS_TAG", 3))
    )
    return {
        "Bounded graph path": "%%gremlin\n"
        + base
        + f".union({branches}).inV()"
        + scoped
        + ".path()",
        "Directed neighbours": "%%gremlin\n"
        + base
        + ".outE('NEXT_TRACK')"
        + scoped
        + ".limit(5).inV()"
        + scoped
        + ".path().by(id())",
        "Vertices by label": "%%gremlin\ng.V()" + scoped + ".groupCount().by(label())",
        "Edges by label": "%%gremlin\ng.E()" + scoped + ".groupCount().by(label())",
    }


def graph_demo():
    with ZipFile(PRIVATE / "warm.zip") as z:
        m = json.loads(z.read("warm/manifest.json"))
    proof = json.loads((RESULTS / "evidence.json").read_text())["neptune"]["warm"][
        "verify"
    ]
    require(
        m["mode"] == "warm"
        and m["scope"]
        == scope_name(os.environ["PB_GRAPH_PREFIX"], os.environ["PB_RUN"])
        and all(m[k] == proof[k] for k in ("vertices", "edges")),
        "Warm manifest mismatch",
    )
    fixture = m["fixtures"][0]
    cells = graph_cells(m["scope"], fixture["anchor"])
    weights = [int(w) for key, w in fixture["next_top20"] if key != fixture["anchor"]][
        :3
    ]
    require(
        len(weights) == 3
        and min(weights) > 0
        and proof["direct_and_aa_matches"] == len(m["fixtures"]),
        "Fixture mismatch",
    )
    return cells, weights
