"""Pointwise retrieval features computed only from a prefix and two endpoints."""

import csv

import numpy as np
from scipy.sparse import csr_matrix

from deployment.day11.audit import CATALOG
from mlops.bundle import require
from retrieval.offline import rrf

CHANNELS = ("neural", "curator", "tags", "playlist", "artist", "direct", "skip", "pop")
FEATURES = (
    "ip",
    "other_ip",
    "near_aa",
    "far_aa",
    "near_tag",
    "far_tag",
    "near_common",
    "far_common",
    "near_artist",
    "far_artist",
    "same_near",
    "same_far",
    "direct",
    "skip",
    "reverse_direct",
    "reverse_skip",
    "pop",
    "near_pop",
    "far_pop",
    "artist_pop",
    "artist_share",
    "near_lift",
    "far_lift",
    "near_artist_lift",
    "far_artist_lift",
    "has_artist",
    "has_tags",
    "has_neural",
    "rrf",
    "votes",
    "near_year_gap",
    "far_year_gap",
    "year",
    "curators",
    "near_artist_tracks",
    "far_artist_tracks",
    "directional_sum",
    "neural_gap",
    *("rr_" + name for name in CHANNELS),
)


def best(values, exclude, k=200, positive=True):
    """Partial selection including boundary ties, then lower catalog rank first."""
    mask = np.isfinite(values)
    if positive:
        mask &= values > 0
    mask[list(exclude)] = False
    ids = np.flatnonzero(mask)
    if len(ids) > k:
        scores = values[ids]
        ids = ids[scores >= np.partition(scores, -k)[-k]]
    return ids[np.argsort(-values[ids], kind="stable")[:k]]


def metadata(songs):
    with CATALOG.open(newline="") as f:
        table = {
            r["song_id"]: (r["artist_id"], int(float(r["year"] or 0)))
            for r in csv.DictReader(f)
        }
    artists, years = zip(*(table[s] for s in songs), strict=True)
    return np.asarray(artists), np.asarray(years)


class Union:
    def __init__(self, service, membership, static):
        self.s = service
        self.pop = service.c.popularity.astype(np.float32)
        require(
            np.array_equal(self.pop, membership.sum(axis=0).A1),
            "Playlist count mismatch",
        )
        self.play = membership
        self.t = membership.T.tocsr()
        self.tags = service.tags.T.tocsr()
        self.weighted = service.aa.T.multiply(service.aa.aa).tocsr()
        self.curators = np.diff(service.aa.T.indptr)
        artists, self.year = static
        names, ids = np.unique(artists, return_inverse=True)
        self.artist = ids
        self.known = artists != ""
        assignment = csr_matrix(
            (self.known.astype(np.float32), (np.arange(service.n), ids)),
            shape=(service.n, len(names)),
        )
        self.by_artist = (membership @ assignment).sign().T.tocsr()
        self.artist_pop = self.by_artist.sum(axis=1).A1[ids]
        self.edges = (service.c.edges, service.c.edges.T.tocsr())
        self.skips = (service.c.skips, service.c.skips.T.tocsr())
        self.tagged = np.diff(service.tags.indptr) > 0

    def signals(self, endpoint):
        i = self.artist[endpoint]
        common = (self.t[endpoint] @ self.play).toarray().ravel()
        artist = (self.by_artist[i] @ self.play).toarray().ravel()
        aa = (self.weighted[endpoint] @ self.s.aa.B).toarray().ravel()
        tags = (self.s.tags[endpoint] @ self.tags).toarray().ravel()
        return aa, tags, common, artist

    def generate(self, a, d):
        require(0 <= a < self.s.n and 0 <= d < self.s.n and a != d, "Invalid endpoints")
        scores = self.s.snapshot.scores(a, d)
        signals = self.signals(a), self.signals(d)
        for j, (x, y) in enumerate(((a, d), (d, a))):
            g, t, p, h = signals[j]
            f, u, q, l = signals[1 - j]
            direct = self.edges[j][x].toarray().ravel()
            skip = self.skips[1 - j][y].toarray().ravel()
            reverse = self.edges[1 - j][x].toarray().ravel()
            back = self.skips[j][y].toarray().ravel()
            neural = np.where(self.s.snapshot.support, scores[j], -np.inf)
            lists = [best(neural, (a, d), positive=False)]
            for evidence in (
                2 * g + f,
                2 * t + u,
                (2 * p + q) / np.sqrt(self.pop + 3),
                (2 * h + l) / np.sqrt(self.pop + 3),
                direct,
                skip,
                self.pop,
            ):
                lists.append(best(evidence, (a, d)))
            ids = np.unique(np.concatenate(lists))
            require(len(ids) >= 100, "Underfilled union")
            consensus = rrf(lists, self.s.n)[ids]
            ranks = np.zeros((len(ids), len(lists)), np.float32)
            for col, channel in enumerate(lists):
                ranks[np.searchsorted(ids, channel), col] = 1 / (
                    1 + np.arange(len(channel))
                )
            pop, ap = self.pop[ids], self.artist_pop[ids]

            def gap(endpoint, items=ids):
                years = self.year[items]
                other = self.year[endpoint]
                return np.where((years > 0) & (other > 0), abs(years - other), -1)

            ip = scores[j, ids]
            features = np.column_stack(
                (
                    ip,
                    scores[1 - j, ids],
                    g[ids],
                    f[ids],
                    t[ids],
                    u[ids],
                    p[ids],
                    q[ids],
                    h[ids],
                    l[ids],
                    self.known[ids] & (self.artist[ids] == self.artist[x]),
                    self.known[ids] & (self.artist[ids] == self.artist[y]),
                    direct[ids],
                    skip[ids],
                    reverse[ids],
                    back[ids],
                    pop,
                    np.full(len(ids), self.pop[x]),
                    np.full(len(ids), self.pop[y]),
                    ap,
                    pop / (ap + 1),
                    p[ids] / np.sqrt((pop + 3) * (self.pop[x] + 3)),
                    q[ids] / np.sqrt((pop + 3) * (self.pop[y] + 3)),
                    h[ids] / np.sqrt((pop + 3) * (self.artist_pop[x] + 3)),
                    l[ids] / np.sqrt((pop + 3) * (self.artist_pop[y] + 3)),
                    self.known[ids],
                    self.tagged[ids],
                    self.s.snapshot.support[ids],
                    consensus,
                    np.count_nonzero(ranks, axis=1),
                    gap(x),
                    gap(y),
                    self.year[ids],
                    self.curators[ids],
                    np.full(len(ids), self.artist_pop[x]),
                    np.full(len(ids), self.artist_pop[y]),
                    direct[ids] + skip[ids],
                    neural[lists[0][0]] - ip,
                    ranks,
                )
            ).astype(np.float32)
            require(
                features.shape == (len(ids), len(FEATURES))
                and np.isfinite(features).all(),
                "Bad features",
            )
            yield ids, consensus, features
