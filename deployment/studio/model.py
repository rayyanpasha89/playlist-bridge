"""Small local product adapter for the existing Day 14 engine and EXP-84/85."""

import csv
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from itertools import pairwise
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from deployment.day11.audit import CATALOG
from deployment.day14.engine import Engine, key, why
from deployment.quality.candidates import CHANNELS, FEATURES
from deployment.quality.demo import Challenger
from deployment.quality.distinct import ten_tracks
from deployment.quality.evaluate import rank
from deployment.quality.exposure import fifth
from deployment.sprint.cold_bridge import Endpoint
from evaluation.charter_metrics import distinct_top
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs

MODES = ("blend", "boost", "discover", "distinct", "tags", "popular")
ROUTES = {
    "neural": "neural similarity",
    "curator": "shared playlist creators",
    "tags": "descriptive tags",
    "playlist": "playlist overlap",
    "artist": "artist patterns",
    "direct": "observed transitions",
    "skip": "one-song gaps",
    "pop": "training popularity",
}


def durations(names, marks):
    return {
        name: round((b - a) * 1000, 3)
        for name, (a, b) in zip(names, pairwise(marks), strict=True)
    }


def normalize(s):
    return key(
        "".join(
            c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
        )
    )


def clean(s):
    return " ".join(s.split())[:256]


def text(value):
    if (
        type(value) is not str
        or not 1 <= len(value) <= 160
        or not value.strip()
        or re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", value)
    ):
        raise ValueError("Invalid input")
    return value.strip()


def request(payload, n):
    if (
        not isinstance(payload, dict)
        or set(payload) != {"mode", "ends"}
        or payload["mode"] not in MODES
        or type(payload["ends"]) is not list
    ):
        raise ValueError("Unknown request")
    mode, ends = payload["mode"], payload["ends"]
    if mode == "popular" and not ends:
        return mode, ()
    if len(ends) != 2:
        raise ValueError("Two inputs required")
    if mode == "tags":
        tags = tuple(
            tuple(
                dict.fromkeys(
                    k.strip().casefold() for k in text(s).split(",") if k.strip()
                )
            )
            for s in ends
        )
        if not all(0 < len(e) <= 6 for e in tags) or set(tags[0]) == set(tags[1]):
            raise ValueError("Choose different tags")
        return mode, tags
    if (
        mode == "popular"
        or not all(type(i) is int and 0 <= i < n for i in ends)
        or ends[0] == ends[1]
    ):
        raise ValueError("Choose different songs")
    return mode, tuple(ends)


class Catalog:
    def __init__(self, rows, expected_ids):
        self.songs = []
        self.tokens = []
        self.index = defaultdict(list)
        for i, (r, expected) in enumerate(zip(rows, expected_ids, strict=True)):
            require(r["song_id"] == expected, "Catalog order changed")
            title = clean(r["title"] or r["fallback_text"]) or "Untitled"
            artist = clean(r["artist_name"] or r["fallback_artist"]) or "Unknown artist"
            self.songs.append(
                {
                    "id": i,
                    "title": title,
                    "artist": artist,
                    "year": int(float(r["year"] or 0)) or None,
                    "album": clean(r["release"]),
                }
            )
            left, right = normalize(title), normalize(artist)
            words = tuple((left + " " + right).split())
            self.tokens.append((left, right, words))
            for prefix in {w[:2] for w in words}:
                self.index[prefix].append(i)

    def search(self, q):
        term = normalize(text(q))
        pieces = term.split()
        if len(term) < 2 or len(pieces) > 15:
            return []
        buckets = [self.index.get(p[:2], ()) for p in pieces if len(p) >= 2]
        if not buckets:
            # Some artists have only initials separated by punctuation.
            buckets = [range(len(self.songs))]
        hits = []
        for i in min(buckets, key=len):
            left, right, words = self.tokens[i]
            if all(any(w.startswith(p) for w in words) for p in pieces):
                hits.append(
                    (
                        0
                        if term in (left, right)
                        else 1
                        if left.startswith(term) or right.startswith(term)
                        else 2,
                        i,
                    )
                )
        return [self.songs[i] for _, i in sorted(hits)[:8]]


class Studio:
    def __init__(self):
        self.base = Engine()
        self.extra = Challenger(self.base.app, bundled=True)
        with CATALOG.open(newline="") as f:
            self.catalog = Catalog(csv.DictReader(f), self.base.app.service.c.songs)
        self.songs = self.catalog.songs
        require(len(self.songs) == self.base.app.service.n, "Catalog changed")
        self.cached = lru_cache(maxsize=128)(self.warm)
        self.preset = [
            self.base.names[key(s)]
            for s in ("Fake Plastic Trees Radiohead", "The Scientist Coldplay")
        ]
        require(all(type(i) is int for i in self.preset), "Unavailable preset")

    def initial(self):
        return {
            "songs": len(self.songs),
            "preset": [self.songs[i] for i in self.preset if i is not None],
        }

    def pair(self, ids, counts, reasons):
        require(
            len(ids) == len(set(ids)) == len(reasons) == 2
            and len(counts) == 3
            and all(type(i) is int and 0 <= i < len(self.songs) for i in ids)
            and all(c is None or (type(c) is int and c >= 0) for c in counts),
            "Bad bridge",
        )
        return {
            "songs": [self.songs[i] for i in ids],
            "counts": counts,
            "facts": reasons,
        }

    def popular(self, exclude=(), fallback=False):
        picks = [(i, v) for i, v in self.base.popular if i not in exclude][:10]
        edges = self.base.app.service.c.edges
        pairs = []
        for j in range(0, 10, 2):
            ids = [p[0] for p in picks[j : j + 2]]
            counts = [None, int(edges[ids[0], ids[1]]), None]
            if exclude:
                counts[0] = int(edges[exclude[0], ids[0]])
                counts[2] = int(edges[ids[1], exclude[1]])
            pairs.append(
                self.pair(
                    ids,
                    counts,
                    [
                        {"reason": v["reason"], "playlists": int(v["score"])}
                        for _, v in picks[j : j + 2]
                    ],
                )
            )
        return {"route": "popular", "fallback": fallback, "pairs": pairs}

    def warm(self, mode, a, d):
        pairs = []
        if mode == "blend":
            result = self.base.warm.request(a, d, policy="mmr")
            for row in result["slate"]:
                facts = [
                    {
                        "reason": why(ev, j, row["counts"][2 * j]),
                        "parts": ev["parts"],
                        "score": ev["score"],
                        "ranks": ev["routes"],
                    }
                    for j, ev in enumerate(row["evidence"])
                ]
                pairs.append(self.pair(row["path"][1:3], row["counts"], facts))
            return {
                "route": mode,
                "pairs": pairs,
                "stages": {
                    k: round(result[k], 3)
                    for k in ("retrieval_ms", "feature_ms", "ranking_ms", "display_ms")
                },
            }
        return self.deep(mode, a, d)

    def deep(self, mode, a, d):
        # Expose the existing EXP-84 pools so the optional constraint can use
        # the first ten *distinct* ranks in each slot, beyond the five rows.
        extra = self.extra
        started = perf_counter()
        with extra.lock, threadpool_limits(limits=1):
            slots = list(extra.union.generate(a, d))
            retrieved = perf_counter()
            pools = rank(slots, extra.model)
            ranked = perf_counter()
            ordered = artist_mmr(order_pairs(pools), extra.artists, 0.25)
            reserve = None
            if mode == "discover":
                ordered, reserve = fifth(ordered)
            if mode == "distinct":
                choices = ten_tracks([distinct_top(col) for col in ordered.T])
            else:
                choices = ordered[:5].tolist()
            arranged = perf_counter()
        pairs = []
        edges = extra.union.s.c.edges
        for b, c in choices:
            counts = [int(edges[x, y]) for x, y in pairwise((a, b, c, d))]
            facts = []
            for j, track in enumerate((b, c)):
                ids, _, features = slots[j]
                row = features[np.searchsorted(ids, track)]
                position = int(np.flatnonzero(pools[j] == track)[0]) + 1
                side = "opening" if j == 0 else "closing"
                n = int(row[FEATURES.index("near_common")])
                detail = (
                    f"It shares {n} training playlist{'s' if n != 1 else ''} with the {side} song."
                    if n
                    else f"It shares no training playlist with the {side} song."
                )
                facts.append(
                    {
                        "reason": f"Ranked #{position} for this gap. {detail}",
                        "rank": position,
                        "sources": [
                            ROUTES[ch]
                            for ch in CHANNELS
                            if row[FEATURES.index("rr_" + ch)] > 0
                        ],
                        "tail": track >= 10000,
                    }
                )
            pairs.append(self.pair((b, c), counts, facts))
        return {
            "route": mode,
            "pairs": pairs,
            "reserve": reserve,
            "sizes": [len(x[0]) for x in slots],
            "stages": durations(
                ("search_and_features", "ranking", "pairing", "explanation"),
                (started, retrieved, ranked, arranged, perf_counter()),
            ),
        }

    def tags(self, ends):
        started = perf_counter()
        cold = self.base.cold
        matched = [tuple(k for k in side if k in cold.vocab) for side in ends]
        if not all(matched) or set(matched[0]) == set(matched[1]):
            return {"route": "empty", "pairs": []}
        inputs = tuple(Endpoint(tags=t) for t in matched)
        rows = cold.recommend(*inputs)
        found = perf_counter()
        pairs = []
        for row in rows:
            facts = []
            for i, ev in zip(row["middle"], row["evidence"], strict=True):
                hits = list(
                    dict.fromkeys(
                        t
                        for group in matched
                        for t in group
                        if self.base.app.service.tags[i, cold.vocab[t]] > 0
                    )
                )
                require(("Tags" in ev) == bool(hits), "Invalid tag match")
                reason = (
                    "Matches " + ", ".join(hits) + " in its catalog tags."
                    if hits
                    else "Popular in training playlists. Few songs matched the tags."
                )
                facts.append({"reason": reason, "ranks": ev})
            pairs.append(self.pair(row["middle"], row["counts"], facts))
        return {
            "route": "tags",
            "pairs": pairs,
            "matched": matched,
            "stages": durations(
                ("tag_search_and_pairing", "explanation"),
                (started, found, perf_counter()),
            ),
        }

    def recommend(self, mode, ends):
        start = perf_counter()
        prior = self.cached.cache_info().hits
        if mode == "popular":
            result = self.popular()
        elif mode == "tags":
            result = self.tags(ends)
        else:
            # Shared membership ignores track order. It is never a transition.
            t = self.extra.union.t
            shared = int(t[ends[0]].multiply(t[ends[1]]).nnz)
            result = {**self.cached(mode, *ends), "shared_playlists": shared}
            require(
                not set(ends).intersection(
                    s["id"] for p in result["pairs"] for s in p["songs"]
                ),
                "Endpoint in bridge",
            )
        return {
            **result,
            "cached": self.cached.cache_info().hits > prior,
            "compute_ms": round(1000 * (perf_counter() - start), 3),
        }
