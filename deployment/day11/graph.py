"""Stream the immutable pb1 snapshot into a new, private loader directory."""

import csv
import json
import math
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from data_pipeline.aotm import file_hash
from data_pipeline.graph_export import (
    artist_id,
    curator_id,
    parity_fixtures,
    tag_id,
    track_id,
    validate,
    write_csv,
    write_edges,
)
from mlops.bundle import require

from .audit import CATALOG, GRAPH, GRAPH_RECORD
from .workbench import graph_id, scope_name

RELATIONS = {
    "NEXT_TRACK": ("Track", "Track"),
    "SKIP_TRACK": ("Track", "Track"),
    "SELECTED": ("Curator", "Track"),
    "PERFORMED_BY": ("Track", "Artist"),
    "HAS_TAG": ("Track", "Tag"),
}
TYPES = {"Track": "t", "Artist": "a", "Curator": "u", "Tag": "g"}


def synthetic(root):
    root.mkdir(parents=True)
    for label, keys in {
        "Track": [track_id(i) for i in range(4)],
        "Curator": [curator_id(0)],
        "Artist": [artist_id("demo")],
        "Tag": [tag_id("demo")],
    }.items():
        header = ["~id", "~label"]
        if label == "Track":
            header.append("playlist_count:Int(single)")
        write_csv(
            root / f"v_{label}.csv",
            header,
            ([key, label] + ([1] if label == "Track" else []) for key in keys),
        )
    edges = {
        "NEXT_TRACK": [(track_id(i), track_id(i + 1), 1) for i in range(3)],
        "SKIP_TRACK": [(track_id(0), track_id(2), 1)],
        "HAS_TAG": [(track_id(0), tag_id("demo"), 0.5)],
        "PERFORMED_BY": [(track_id(0), artist_id("demo"), 1)],
        "SELECTED": [(curator_id(0), track_id(i), 1) for i in (0, 1)],
    }
    for label, rows in edges.items():
        write_edges(
            root / f"e_{label}.csv",
            label,
            rows,
            "Double" if label == "HAS_TAG" else "Int",
        )
    return [
        {
            "anchor": track_id(0),
            "next_top20": [[track_id(1), 1]],
            "aa_top20": [[track_id(1), 1 / math.log(2)]],
        }
    ]


def metadata_edges(label):
    with CATALOG.open(newline="") as f:
        if label == "PERFORMED_BY":
            for i, r in enumerate(csv.DictReader(f)):
                if r["artist_id"]:
                    yield track_id(i), artist_id(r["artist_id"]), 1
            return
        df = Counter()
        for r in csv.DictReader(f):
            df.update(json.loads(r["tags_json"]).keys())
        ids = {t: tag_id(t) for t, count in df.items() if count >= 3}
        f.seek(0)
        for i, r in enumerate(csv.DictReader(f)):
            for tag, weight in sorted(json.loads(r["tags_json"]).items()):
                if tag in ids:
                    yield track_id(i), ids[tag], weight


def expected_edges(service, label):
    matrices = {
        "SELECTED": service.c.interactions,
        "NEXT_TRACK": service.c.edges,
        "SKIP_TRACK": service.c.skips,
    }
    if label not in matrices:
        yield from metadata_edges(label)
        return
    src = curator_id if label == "SELECTED" else track_id
    matrix = matrices[label].tocoo()
    for a, b, value in zip(matrix.row, matrix.col, matrix.data):
        yield src(a), track_id(b), int(value)


def check_snapshot(service):
    manifest = json.loads(GRAPH_RECORD.read_text())
    require(
        file_hash(GRAPH / "manifest.json") == file_hash(GRAPH_RECORD),
        "Graph manifest mismatch",
    )
    require(
        manifest["catalog_sha256"] == file_hash(CATALOG)
        and manifest["training_cutoff"] == service.c.summary["training_cutoff"],
        "Graph origin",
    )
    root = GRAPH / "csv"
    require(
        {p.name for p in root.iterdir()}
        == {entry["file"] for entry in manifest["files"]},
        "Snapshot inventory",
    )
    for entry in manifest["files"]:
        path = root / entry["file"]
        require(
            path.stat().st_size == entry["bytes"]
            and file_hash(path) == entry["sha256"],
            "Graph checksum " + path.name,
        )
    fixtures = json.loads((GRAPH / "parity_fixtures.json").read_text())
    require(
        json.loads(json.dumps(parity_fixtures(service.c))) == fixtures
        and len(fixtures) == 6,
        "Local fixture parity",
    )
    for label in RELATIONS:
        with (root / f"e_{label}.csv").open(newline="") as f:
            reader = csv.reader(f)
            next(reader)
            for actual, expected in zip_longest(reader, expected_edges(service, label)):
                require(
                    actual
                    and expected
                    and (actual[1], actual[2], float(actual[4])) == expected,
                    "Graph provenance " + label,
                )
    return fixtures, manifest


def convert(source, dest, scope, popularity=None):
    """Each label has a distinct ID domain. Requiring its ordinal proves edge uniqueness in O(V) memory."""
    dest.mkdir(parents=True)
    vertices = {}
    counts = Counter()
    files = []
    for label in [*TYPES, *RELATIONS]:
        edge = label in RELATIONS
        name = ("e_" if edge else "v_") + label + ".csv"
        path = dest / name
        header = ["~id", "~label"]
        if label == "Track":
            header.append("playlist_count:Int(single)")
        if edge:
            weight = "weight:Double" if label == "HAS_TAG" else "weight:Int"
            header = ["~id", "~from", "~to", "~label", weight]
        with (
            (source / name).open(newline="") as src,
            path.open("x", newline="") as target,
        ):
            reader = csv.reader(src)
            require(next(reader) == header, "Graph header " + label)
            writer = csv.writer(target)
            writer.writerow(
                header + ["pb_scope:String" if edge else "pb_scope:String(single)"]
            )
            for i, row in enumerate(reader):
                require(
                    len(row) == len(header) and row[header.index("~label")] == label,
                    "CSV shape or label",
                )
                key = row[0]
                if edge:
                    require(key == f"pb1:e:{label}:{i}", "Duplicate or invalid edge ID")
                    require(
                        (vertices.get(row[1]), vertices.get(row[2]))
                        == RELATIONS[label],
                        "Missing or mistyped endpoint",
                    )
                    val = float(row[4])
                    require(
                        math.isfinite(val)
                        and val > 0
                        and (
                            weight == "weight:Double"
                            or (row[4].isdigit() and val < 2**31)
                        ),
                        "Edge weight",
                    )
                    row[1:3] = [graph_id(scope, x) for x in row[1:3]]
                else:
                    require(
                        key.startswith("pb1:" + TYPES[label] + ":")
                        and key not in vertices,
                        "Duplicate or invalid vertex",
                    )
                    vertices[key] = label
                    if label == "Track":
                        require(
                            key == track_id(i) and 0 < int(row[2]) < 2**31,
                            "Track identity or count",
                        )
                        if popularity is not None:
                            require(
                                int(row[2]) == popularity[i], "Playlist count drift"
                            )
                row[0] = graph_id(scope, key)
                writer.writerow([*row, scope])
                counts[label] += 1
        files.append(
            {
                "name": name,
                "bytes": path.stat().st_size,
                "sha256": file_hash(path),
                "rows": counts[label],
            }
        )
    return {
        "files": files,
        "scope": scope,
        "vertices": {k: counts[k] for k in TYPES},
        "edges": {k: counts[k] for k in RELATIONS},
    }


def stage(root: Path, prefix, run, service=None):
    scope = scope_name(prefix, run)
    root.mkdir(parents=True, exist_ok=False)
    if service is None:
        source = root / "synthetic"
        fixtures = synthetic(source)
        counts = validate(source)
        pop = None
    else:
        source = GRAPH / "csv"
        fixtures, record = check_snapshot(service)
        counts = record["vertices"], record["edges"]
        pop = service.c.popularity
    manifest = convert(source, root / "csv", scope, pop)
    require((manifest["vertices"], manifest["edges"]) == counts, "Conversion totals")
    manifest.update(fixtures=fixtures, mode="warm" if service else "synthetic")
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest
