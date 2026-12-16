"""Ordered bridges with one or two endpoints absent from the behavior catalog."""

import csv
import itertools
import json
from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer

from deployment.day11.audit import CATALOG
from deployment.quality.candidates import best
from deployment.sprint.fusion import compact_fuse
from experiments.cold_retrieval import train_index
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs

POLICIES = ("popular", "known", "text", "full")


def clean(value):
    return " ".join(value.casefold().split())


@dataclass(frozen=True)
class Endpoint:
    warm: int | None = None
    text: str = ""
    tags: tuple[str, ...] = ()


def metadata():
    """Only external descriptions and positive tag labels for strict identities."""
    with CATALOG.open(newline="") as f:
        for r in csv.DictReader(f):
            text = (
                (r["artist_name"] + " " + r["title"]).strip() if r["track_id"] else ""
            )
            raw = (r["tags_json"] or "{}") if r["track_id"] else "{}"
            yield r["song_id"], (text, raw)


class ColdBridges:
    def __init__(self, service, descriptions):
        self.service = service
        self.n = service.n
        self.artists = [
            str(a).strip().casefold() or "unknown" for a in service.c.artists
        ]
        docs, tags = zip(*(descriptions[sid] for sid in service.c.songs), strict=True)
        self.names = {}
        for i, text in enumerate(docs):
            if text:
                self.names.setdefault(clean(text), []).append(i)
        self.text = TfidfVectorizer(ngram_range=(1, 2), dtype=np.float32)
        self.terms = self.text.fit_transform(docs).T.tocsr()
        matrix, self.vocab, self.transform = train_index(tags)
        # Both schemas must have the same row order and training vocabulary.
        require(
            matrix.shape == service.tags.shape
            and (matrix != service.tags).nnz == 0
            and len(self.artists) == self.n,
            "Training tag index drift",
        )
        self.tags = matrix.T.tocsr()
        self.popular = np.argsort(-service.c.popularity, kind="stable")
        require(
            len(self.popular) == self.n and np.all(service.c.popularity > 0),
            "Invalid prior",
        )

    def tag_query(self, tags):
        # Binary cold labels give all supplied tags equal weight before training IDF.
        cols = sorted({self.vocab[clean(k)] for k in tags if clean(k) in self.vocab})
        x = csr_matrix(
            (np.ones(len(cols), np.float32), cols, [0, len(cols)]),
            shape=(1, len(self.vocab)),
        )
        return self.transform.transform(x)

    def signals(self, endpoint, policy):
        warm = endpoint.warm
        if warm is not None:
            require(
                type(warm) is int
                and 0 <= warm < self.n
                and not endpoint.text
                and not endpoint.tags,
                "Invalid warm identity",
            )
            if policy == "popular":
                return {}
            s = self.service
            return {
                "Curators": (s.aa.T[warm].multiply(s.aa.aa) @ s.aa.B).toarray().ravel(),
                "Tags": (s.tags[warm] @ self.tags).toarray().ravel(),
            }
        signals = {}
        if policy in ("text", "full") and endpoint.text.strip():
            signals["Artist and title"] = (
                (self.text.transform([endpoint.text]) @ self.terms).toarray().ravel()
            )
        if policy == "full" and endpoint.tags:
            signals["Tags"] = (
                (self.tag_query(endpoint.tags) @ self.tags).toarray().ravel()
            )
        return signals

    def retrieve(
        self, opening, destination, policy="full", *, exclude_text_matches=False
    ):
        require(
            policy in POLICIES and (opening.warm is None or destination.warm is None),
            "Cold endpoint required",
        )
        endpoints = (opening, destination)
        exclude = {p.warm for p in endpoints if p.warm is not None}
        if exclude_text_matches:
            for p in endpoints:
                if p.warm is None:
                    matches = self.names.get(clean(p.text), ())
                    require(
                        not exclude.intersection(matches),
                        "Endpoint text matches the selected track",
                    )
                    exclude.update(matches)
        signals = [self.signals(p, policy) for p in endpoints]
        pools, evidence = [], []
        for near, far in (signals, signals[::-1]):
            channels = {}
            for name in sorted(near.keys() | far.keys()):
                score = 2 * near.get(name, 0) + far.get(name, 0)
                require(np.isfinite(score).all(), "Nonfinite cold evidence")
                ids = best(score, exclude, k=200)
                if ids.size:
                    channels[name] = ids
            pool = (
                compact_fuse(channels.values()) if channels else np.empty(0, dtype=int)
            )
            if len(pool) < 100:
                blocked = exclude.union(pool)
                fill = [
                    i for i in self.popular[: 100 + len(exclude)] if i not in blocked
                ][: 100 - len(pool)]
                channels["Popularity"] = np.asarray(fill, dtype=int)
                pool = np.concatenate([pool, channels["Popularity"]])
            require(
                len(pool) == len(set(pool)) == 100 and not exclude.intersection(pool),
                "Incomplete cold bridge",
            )
            pools.append(pool)
            evidence.append(channels)
        return pools, evidence

    def recommend(self, opening, destination):
        pools, evidence = self.retrieve(opening, destination, exclude_text_matches=True)
        pairs = artist_mmr(order_pairs(pools), self.artists, 0.25)
        slate = []
        for b, c in pairs[:5]:
            require(b != c, "Repeated middle track")
            reasons = []
            for i, track in enumerate((b, c)):
                reasons.append(
                    {
                        k: int(np.flatnonzero(ids == track)[0]) + 1
                        for k, ids in evidence[i].items()
                        if track in ids
                    }
                )
            path = [opening.warm, int(b), int(c), destination.warm]
            counts = [
                None if x is None or y is None else int(self.service.c.edges[x, y])
                for x, y in itertools.pairwise(path)
            ]
            slate.append(
                {"middle": [int(b), int(c)], "evidence": reasons, "counts": counts}
            )
        require(
            len(slate) == 5 and all(all(row["evidence"]) for row in slate),
            "Missing bridge evidence",
        )
        return slate


def from_document(row):
    return Endpoint(
        text=(row.get("artist_name", "") + " " + row.get("title", "")).strip(),
        tags=tuple(row.get("tags", ())),
    )


def unseen(song, descriptions):
    text, raw = descriptions[song]
    return Endpoint(text=text, tags=tuple(json.loads(raw)))
