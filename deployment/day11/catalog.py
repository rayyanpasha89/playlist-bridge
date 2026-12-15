"""Private document streams for OpenSearch. Only warm rows have model vectors."""

import csv
import json
import math
import sqlite3
import unicodedata
from contextlib import closing

import numpy as np

from data_pipeline.aotm import playlists
from mlops.bundle import require

from .audit import ARCHIVE, CATALOG, COLD, SOURCES

DIM = 128
MODEL = "warm-v1-mlp-seed86-1d1519ca0953"
VERSION = "msd-aotm-v1-d462174cd4d6"
MODES = ("synthetic", "sample", "warm", "expanded")


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text or "").split())


def checked_vector(x):
    v = np.asarray(x)
    require(
        v.dtype.kind == "f" and v.shape[-1:] == (DIM,) and np.isfinite(v).all(),
        "Invalid vector",
    )
    # F.normalize uses a denominator floor. Tiny learned rows must keep their magnitude.
    norms = np.linalg.norm(v, axis=-1)
    require(
        ((norms > 0) & (norms <= 1.00001)).all(),
        "Zero vector or norm beyond frozen bound",
    )
    return v


def projections(service):
    result = checked_vector(service.snapshot.items.detach().cpu().numpy())
    require(
        result.shape == (service.n, DIM) and service.snapshot.support.all(),
        "Item coverage",
    )
    require(
        int((np.linalg.norm(result, axis=1) < 0.99999).sum()) == 260,
        "Projection norm profile drift",
    )
    return result


def queries(service, a, d):
    snap = service.snapshot
    torch = snap.torch
    with torch.no_grad():
        q = snap.model.queries(
            torch.tensor([a], device=snap.device), torch.tensor([d], device=snap.device)
        )
        return checked_vector(q[0].detach().cpu().numpy())


def sample(cutoff):
    indices = set(np.random.default_rng(42).choice(70940, 5000, replace=False))
    songs = set()
    i = 0
    for p in playlists(ARCHIVE):
        if p["timestamp"] < cutoff:
            if i in indices:
                songs.update(s for segment in p["filtered_lists"] for s in segment if s)
            i += 1
    require(i == 70940, "Sample training frame")
    return songs


def document(row, tags, vector=None):
    cold = vector is None
    result = {
        "song_id": row["song_id"],
        "metadata_available": bool(row["track_id"]),
        "cold_start": cold,
        "embedding_available": not cold,
        "catalog_version": VERSION,
        "representation_version": "metadata-only" if cold else MODEL,
        "tags": sorted({normalize(t) for t in tags if normalize(t)}),
    }
    for key in ("artist_id", "track_id", "artist_name", "title", "release"):
        if value := normalize(row[key]):
            result[key] = value
    if not cold:
        result["training_popularity"] = int(row["playlist_count"])
        result["embedding"] = vector.tolist()
        if not result["metadata_available"]:
            artist = normalize(row["fallback_artist"])
            text = normalize(row["fallback_text"])
            if artist and artist != "unknown":
                result["artist_name"] = artist
            if text and text != "unknown":
                result["title"] = text.removeprefix(artist + " ")
    if row["year"] and float(row["year"]) > 0:
        result["year"] = int(float(row["year"]))
    return result


def expanded():
    # Stream approved strict identities through primary-key lookups, without a catalog-sized Python join.
    with (
        closing(
            sqlite3.connect("file:" + SOURCES["msd_metadata"] + "?mode=ro", uri=True)
        ) as db,
        COLD.open(newline="") as f,
    ):
        db.row_factory = sqlite3.Row
        db.execute(
            "ATTACH DATABASE ? AS lf", ("file:" + SOURCES["lastfm"] + "?mode=ro",)
        )
        db.execute("PRAGMA query_only=ON")
        for pair in csv.DictReader(f):
            track = pair["track_id"]
            row = db.execute(
                "SELECT song_id,track_id,title,artist_id,artist_name,release,year FROM songs WHERE track_id=?",
                (track,),
            ).fetchone()
            require(
                row and row["song_id"] == pair["song_id"] and row["artist_id"],
                "Cold metadata identity",
            )
            associations = db.execute(
                """SELECT g.tag,x.val FROM lf.tids t JOIN lf.tid_tag x ON x.tid=t.rowid
                                       JOIN lf.tags g ON g.rowid=x.tag WHERE t.tid=?""",
                (track,),
            )
            tags = {
                t.casefold()
                for t, w in associations
                if t and w and math.isfinite(w) and w > 0
            }
            yield document(row, tags)


def documents(mode, service=None, selection=None):
    require(mode in MODES, "Catalog mode")
    if mode == "synthetic":
        for i in range(4):
            row = {
                "song_id": f"demo{i}",
                "track_id": f"track{i}",
                "artist_id": f"artist{i}",
                "artist_name": "Fixture",
                "title": ["Orchid", "Copper", "Violet", "Forest"][i],
                "release": "Demo",
                "year": 2000,
                "playlist_count": 1,
            }
            doc = document(
                row, ["instrumental"], np.eye(1, DIM, i)[0] if i < 3 else None
            )
            doc.update(
                catalog_version="synthetic",
                representation_version="unit-fixture" if i < 3 else "metadata-only",
            )
            yield doc
        return
    vectors = projections(service)
    if mode == "sample" and selection is None:
        selection = sample(service.c.summary["training_cutoff"])
    with CATALOG.open(newline="") as handle:
        for i, row in enumerate(csv.DictReader(handle)):
            require(row["song_id"] == service.c.songs[i], "Song-vector alignment")
            if selection is None or row["song_id"] in selection:
                yield document(row, json.loads(row["tags_json"]), vectors[i])
    if mode == "expanded":
        yield from expanded()
