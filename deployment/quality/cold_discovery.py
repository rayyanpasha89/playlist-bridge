"""Optional fifth-row tag retrieval. No playlist labels or learned cold vectors."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG, COLD, REPLAY, SOURCES
from experiments.cold_retrieval import cold_index, train_index
from mlops.bundle import require

WARM = 85_051
SIZE = 913_402
ARMS = ("endpoint", "balanced")


def catalogs():
    hashes = json.loads(REPLAY.read_text())["source_and_catalog_sha256"]
    for name, path in (
        ("multimodal_catalog", CATALOG),
        ("cold_identity_catalog", COLD),
        ("msd_metadata", SOURCES["msd_metadata"]),
    ):
        require(file_hash(path) == hashes[name], "Catalog digest changed")
    warm = pd.read_csv(
        CATALOG,
        dtype=str,
        keep_default_na=False,
        usecols=[
            "song_id",
            "track_id",
            "artist_id",
            "artist_name",
            "fallback_artist",
            "tags_json",
        ],
    )
    cold = pd.read_csv(COLD, dtype=str, keep_default_na=False)
    require(
        len(warm) == WARM
        and len(cold) == SIZE
        and warm.song_id.is_unique
        and cold.song_id.is_unique
        and cold.track_id.is_unique
        and cold.song_id.ne("").all()
        and cold.track_id.ne("").all()
        and not warm.song_id.isin(cold.song_id).any()
        and not warm.track_id.isin(cold.track_id).any(),
        "Catalog overlap",
    )
    return warm, cold


def replaceable(a, d, shown):
    require(
        len(shown) == 10
        and a != d
        and all(type(x) is int and 0 <= x < WARM for x in (a, d, *shown))
        and not {a, d}.intersection(shown),
        "Invalid warm slate",
    )
    pairs = set(zip(shown[::2], shown[1::2], strict=True))
    require(len(pairs) == 5 and all(i != j for i, j in pairs), "Invalid warm pairs")
    return next((s for s in (0, 1) if shown[8 + s] in shown[s:8:2]), None)


def neighbors(a, d, shown, side):
    """Endpoint first, remaining middle song second, on either side."""
    return (a, shown[9]) if side == 0 else (d, shown[8])


def substitute(a, d, shown, side, item):
    require(
        side in (0, 1)
        and side == replaceable(a, d, shown)
        and type(item) is int
        and WARM <= item < WARM + SIZE,
        "Forbidden replacement",
    )
    result = list(shown)
    result[8 + side] = item
    require(
        all(set(shown[s::2]) <= set(result[s::2]) for s in (0, 1)), "Lost warm display"
    )
    return result


def lookup(db, song, track):
    row = db.execute(
        "SELECT song_id,artist_id,artist_name,title FROM songs WHERE track_id=?",
        (track,),
    ).fetchone()
    require(row is not None and row[0] == song, "Unverified track identity")
    return tuple((v or "").strip() for v in row[1:])


def connection():
    return closing(
        sqlite3.connect(
            Path(SOURCES["msd_metadata"]).resolve().as_uri() + "?mode=ro", uri=True
        )
    )


def select(scores, metadata, excluded, arms):
    """Choose exactly over shared eligible songs. Equal scores keep CSV order."""
    require(
        scores.ndim == 2
        and len(scores) == 2
        and np.isfinite(scores).all()
        and np.all((scores >= 0) & (scores <= 1.00001)),
        "Invalid tag cosine",
    )
    indices = np.flatnonzero((scores[0] > 0) & (scores[1] > 0))
    if not len(indices):
        return {}
    x, y = scores[:, indices].astype(float)
    results = {}
    for arm in arms:
        values = x.copy() if arm == "endpoint" else 2 * x * y / (x + y)
        while values.size:
            pos = int(values.argmax())
            if values[pos] <= 0:
                return {}
            idx = int(indices[pos])
            artist, name, title = metadata(idx)
            if artist and artist not in excluded and name and title:
                results[arm] = {
                    "item": WARM + idx,
                    "endpoint": float(x[pos]),
                    "partner": float(y[pos]),
                }
                break
            values[pos] = -1.0
    return results


class Discovery:
    def __init__(self):
        hashes = json.loads(REPLAY.read_text())["source_and_catalog_sha256"]
        db = Path(SOURCES["lastfm"])
        require(file_hash(db) == hashes["lastfm"], "Tag source changed")
        warm, cold = catalogs()
        self.songs = warm.song_id.tolist()
        self.artists = warm.artist_id.tolist()
        self.cold = cold.song_id.tolist()
        self.tracks = cold.track_id.tolist()
        self.tags, vocab, transform = train_index(warm.tags_json.replace("", "{}"))
        extra = cold_index(db, self.tracks, vocab, transform)
        require(
            extra.shape == (SIZE, 65629)
            and extra.nnz == 4673940
            and np.count_nonzero(np.diff(extra.indptr)) == 416252,
            "Tag alignment",
        )
        self.postings = extra.T.tocsr()
        self.index_bytes = sum(
            matrix.data.nbytes + matrix.indptr.nbytes + matrix.indices.nbytes
            for matrix in (self.tags, self.postings)
        )

    def describe(self, item):
        require(type(item) is int and WARM <= item < WARM + SIZE, "Invalid new item")
        j = item - WARM
        with connection() as db:
            return lookup(db, self.cold[j], self.tracks[j])

    def choose(self, a, d, shown, *, compare=False):
        side = replaceable(a, d, shown)
        if side is None:
            return {"reason": "no_repeat"}
        near, other = neighbors(a, d, shown, side)
        excluded = {self.artists[i] for i in (a, d, other)}
        if "" in excluded:
            return {"reason": "unknown_artist"}
        if not all(self.tags[i].nnz for i in (near, other)):
            return {"reason": "missing_tags"}
        scores = (self.tags[[near, other]] @ self.postings).toarray()
        with connection() as db:

            def metadata(j):
                return lookup(db, self.cold[j], self.tracks[j])

            choices = select(
                scores, metadata, excluded, ARMS if compare else ("balanced",)
            )
        if not choices:
            return {"reason": "no_match"}
        return {"reason": "selected", "side": side, **choices}
