"""EXP-105. Playlist context from artist strings on positions without song IDs."""

import unicodedata

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from data_pipeline.aotm import playlists
from deployment.day11.audit import ARCHIVE
from deployment.quality.candidates import FEATURES, best
from deployment.quality.context import EXTRA, reciprocal
from mlops.bundle import require

ORIGINAL = len(FEATURES)
CONTROL = ORIGINAL + len(EXTRA)
COLUMNS = (
    "near_track",
    "far_track",
    "near_artist",
    "far_artist",
    "near_track_valid",
    "far_track_valid",
    "near_artist_valid",
    "far_artist_valid",
    "other_artist_activity",
    "other_artist_rr",
)


def terms(playlist):
    unresolved = used = 0
    names = set()
    for (artist, _), song in playlist:
        if song is not None:
            continue
        unresolved += 1
        value = unicodedata.normalize("NFKC", artist or "").casefold()
        key = " ".join(value.split())
        if len(key) >= 2 and any(c.isalnum() for c in key):
            used += 1
            names.add(key)
    return sorted(names), unresolved, used


def documents(records, cutoff, membership, index, totals):
    row = 0
    for record in records:
        if not record.get("timestamp") or record["timestamp"] >= cutoff:
            continue
        raw = record["playlist"]
        matched = sorted({index[s] for _, s in raw if s is not None})
        require(
            row < membership.shape[0]
            and matched
            == membership.indices[
                membership.indptr[row] : membership.indptr[row + 1]
            ].tolist(),
            "Raw row alignment",
        )
        words, missing, used = terms(raw)
        totals["unresolved"] += missing
        totals["usable"] += used
        row += 1
        yield words
    require(row == membership.shape[0], "Incomplete prefix")


def unit_rows(values, totals, label):
    """Do not amplify directions below the float32 normalization floor."""
    norm = np.linalg.norm(values.astype(np.float64), axis=1)
    require(np.isfinite(norm).all(), "Nonfinite context")
    tiny = (norm > 0) & (norm < 10 * np.finfo(values.dtype).eps)
    totals[label + "_tiny"] = int(tiny.sum())
    if tiny.any():
        totals[label + "_tiny_range"] = [
            float(norm[tiny].min()),
            float(norm[tiny].max()),
        ]
    result = normalize(values)
    result[tiny] = 0
    return result


def basis(u, cutoff):
    totals = {"unresolved": 0, "usable": 0}
    index = {s: i for i, s in enumerate(u.s.c.songs)}
    docs = documents(playlists(ARCHIVE), cutoff, u.play, index, totals)
    # Each complete name is a term. No tokenization into common word fragments.
    tfidf = TfidfVectorizer(
        analyzer=lambda names: names, binary=True, min_df=3, dtype=np.float32
    )
    words = tfidf.fit_transform(docs)
    require(
        words.shape == (56752, 20625)
        and words.nnz == 445084
        and totals == {"unresolved": 624721, "usable": 605728},
        "Text drift",
    )
    svd = TruncatedSVD(n_components=128, n_iter=5, random_state=42)
    latent = unit_rows(svd.fit_transform(words), totals, "playlist")
    song = unit_rows(u.t @ latent, totals, "song")
    artist = unit_rows(u.by_artist @ latent, totals, "artist")
    totals.update(
        playlists=len(latent),
        terms=words.shape[1],
        term_memberships=words.nnz,
        explained_variance=float(svd.explained_variance_ratio_.sum()),
        supported_playlists=int(np.any(latent, axis=1).sum()),
        supported_songs=int(np.any(song, axis=1).sum()),
        supported_artists=int(np.any(artist, axis=1).sum()),
        bytes=song.nbytes + artist.nbytes,
    )
    return song, artist, totals


class TextContext:
    def __init__(self, ctx, song, artist):
        self.ctx = ctx
        self.song, self.artist = song, artist
        u = ctx.u
        for data, n in ((song, u.s.n), (artist, u.by_artist.shape[0])):
            norm = np.linalg.norm(data, axis=1)
            require(
                data.shape == (n, 128) and np.all((norm == 0) | np.isclose(norm, 1)),
                "Invalid projection",
            )
        self.has_song = np.any(song, axis=1)
        self.has_artist = np.any(artist, axis=1)[u.artist]
        require(
            not np.any(self.has_artist & ~u.known), "Unresolved artist got an identity"
        )

    def build(self, a, d):
        """Include every original ID. Mark outside candidates before scoring."""
        u = self.ctx.u
        base = list(u.generate(a, d))
        track = self.song @ self.song[[a, d]].T
        artist = (self.artist @ self.artist[u.artist[[a, d]]].T)[u.artist]
        eligible = (
            u.known[a]
            & u.known[d]
            & u.known
            & (u.artist != u.artist[a])
            & (u.artist != u.artist[d])
        )
        padded, signals = [], []
        for j, (prior, _, x) in enumerate(base):
            score = (
                2 * (track[:, j] + artist[:, j]) + track[:, 1 - j] + artist[:, 1 - j]
            ) * self.ctx.scale
            score[~eligible] = 0
            require(np.isfinite(score).all(), "Activity score")
            channel = best(score, (a, d))
            ids = np.union1d(prior, channel)
            features = np.zeros((len(ids), ORIGINAL), np.float32)
            features[np.searchsorted(ids, prior)] = x
            padded.append((ids, None, features))
            signals.append((channel, score[ids]))
        slots = []
        for j, (all_ids, keep, x) in enumerate(self.ctx.expand(a, d, padded)):
            ids, x = all_ids[keep], x[keep]
            prior = base[j][0]
            old = np.isin(ids, prior, assume_unique=True)
            require(
                np.array_equal(ids, padded[j][0])
                and np.array_equal(ids[old], prior)
                and np.array_equal(x[old, :ORIGINAL], base[j][2])
                and not np.any(x[~old, :ORIGINAL])
                and not {a, d}.intersection(ids),
                "Changed union or features",
            )
            x[:, ORIGINAL] = old
            near, far = (a, d) if j == 0 else (d, a)
            channel, score = signals[j]
            cols = np.column_stack(
                (
                    x,
                    track[ids, j],
                    track[ids, 1 - j],
                    artist[ids, j],
                    artist[ids, 1 - j],
                    self.has_song[ids] & self.has_song[near],
                    self.has_song[ids] & self.has_song[far],
                    self.has_artist[ids] & self.has_artist[near],
                    self.has_artist[ids] & self.has_artist[far],
                    score,
                    reciprocal(ids, channel),
                )
            ).astype(np.float32, copy=False)
            require(
                cols.shape == (len(ids), CONTROL + len(COLUMNS))
                and np.isfinite(cols).all(),
                "Invalid rows",
            )
            slots.append((ids, old, cols))
        return slots
