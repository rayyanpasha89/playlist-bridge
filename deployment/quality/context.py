"""EXP-88. Expand from artists and titles using only prefix playlist history."""

import csv
import json
from datetime import datetime, timedelta

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer

from data_pipeline.aotm import playlists, windows
from deployment.day11.audit import ARCHIVE, CATALOG
from deployment.quality.candidates import FEATURES, Union, best, metadata
from deployment.quality.cohorts import digest, sample
from deployment.quality.report import OUT
from mlops.bundle import require

EXTRA = (
    "original",
    "playlist_count",
    "artist_count",
    "recording_share",
    "track90",
    "track365",
    "artist90",
    "artist365",
    "fraction90",
    "fraction365",
    "artist_fraction90",
    "artist_fraction365",
    "age_days",
    "affinity",
    "near_artist_pair",
    "far_artist_pair",
    "near_track_artist",
    "far_track_artist",
    "near_artist_cos",
    "far_artist_cos",
    "near_track_cos",
    "far_track_cos",
    "near_title",
    "far_title",
    "near_album",
    "far_album",
    "near_recent",
    "far_recent",
    "near_age_gap",
    "far_age_gap",
    "same_artist_near",
    "same_artist_far",
    "artist_rank",
    "title_rank",
)


def temporal_split(chosen, times):
    require(len({m for m, _ in chosen}) == len(chosen) > 1, "Duplicate sources")
    boundary = sorted(times[m] for m, _ in chosen)[3 * len(chosen) // 4]
    train = [q for m, q in chosen if times[m] < boundary]
    check = [q for m, q in chosen if times[m] >= boundary]
    require(train and check, "No chronological separation")
    return train, check, boundary


def history(service, cut, stop):
    expected = json.loads((OUT / "evidence.json").read_text())["fit"]
    require(
        (cut, stop) == (expected["start"], expected["stop"]), "Wrong training period"
    )
    index = {song: i for i, song in enumerate(service.c.songs)}
    dates, later, columns, offsets = [], [], [], [0]
    seen, times, sources = set(), {}, set()
    for p in playlists(ARCHIVE):
        ts = p.get("timestamp")
        if not ts or ts >= stop:
            continue
        source, segments = p["mix_id"], p["filtered_lists"]
        if ts >= cut:
            require(source not in times, "Duplicate source")
            times[source] = ts
            later.append((ts, source, segments))
            continue
        sources.add(source)
        dates.append(ts)
        for seg in segments:
            seen.update(windows(seg))
        columns.extend(
            sorted({index[x] for seg in segments for x in seg if x in index})
        )
        offsets.append(len(columns))
    chosen, n = sample(later, seen, index, set(), None)
    require(
        not sources.intersection(times)
        and max(dates) < min(times.values())
        and max(times.values()) < stop
        and n == expected["cases"]
        and len(dates) == expected["membership_playlists"]
        and digest([q for _, q in chosen]) == expected["sha256"],
        "Prefix replay drift",
    )
    train, check, boundary = temporal_split(chosen, times)
    matrix = csr_matrix(
        (np.ones(len(columns), np.float32), columns, offsets),
        shape=(len(dates), service.n),
    )
    return matrix, dates, train, check, boundary


def activity(union, dates, cut):
    end = datetime.fromisoformat(cut)
    require(len(dates) == union.play.shape[0] and max(dates) < cut, "Activity leakage")
    days = np.array(
        [(end - datetime.fromisoformat(t)) / timedelta(days=1) for t in dates]
    )
    require(np.all(days > 0), "Nonpositive age")
    age = np.full(union.s.n, np.inf)
    np.minimum.at(age, union.play.indices, np.repeat(days, np.diff(union.play.indptr)))
    require(np.isfinite(age).all(), "Unsupported prefix item")
    counts = []
    for span in (90, 365):
        recent = (days <= span).astype(np.float32)
        counts.append((union.t @ recent, (union.by_artist @ recent)[union.artist]))
    return age, counts


def reciprocal(ids, channel):
    values = np.zeros(len(ids), np.float32)
    values[np.searchsorted(ids, channel)] = 1 / np.arange(1, len(channel) + 1)
    return values


class Context:
    def __init__(self, union, dates, cut, titles, releases):
        self.u = union
        self.age, ((self.p90, self.a90), (self.p365, self.a365)) = activity(
            union, dates, cut
        )
        self.by_playlist = union.by_artist.T.tocsr()
        self.titles = TfidfVectorizer(
            strip_accents="unicode", dtype=np.float32
        ).fit_transform(titles)
        self.words = self.titles.T.tocsr()
        self.album = np.asarray([x.strip().casefold() for x in releases])
        self.scale = np.sqrt(
            (union.pop + 2 * self.p365 + 5 * self.p90) / (union.artist_pop + 3)
        )

    @classmethod
    def from_catalog(cls, service, matrix, dates, cut):
        songs = service.c.songs
        union = Union(service, matrix, metadata(songs))
        with CATALOG.open(newline="") as f:
            table = {
                r["song_id"]: (r["title"], r["release"]) for r in csv.DictReader(f)
            }
        titles, releases = zip(*(table[s] for s in songs), strict=True)
        return cls(union, dates, cut, titles, releases)

    def signals(self, endpoint):
        u = self.u

        def common(row):
            return (row @ self.by_playlist).toarray().ravel()[u.artist]

        artist = common(u.by_artist[u.artist[endpoint]])
        track = common(u.t[endpoint])
        title = (self.titles[endpoint] @ self.words).toarray().ravel()
        return (
            artist,
            track,
            artist / np.sqrt((u.artist_pop[endpoint] + 3) * (u.artist_pop + 3)),
            track / np.sqrt((u.pop[endpoint] + 3) * (u.artist_pop + 3)),
            title,
        )

    def expand(self, a, d, slots):
        u = self.u
        signals = self.signals(a), self.signals(d)
        for j, (x, y) in enumerate(((a, d), (d, a))):
            old, _, base = slots[j]
            h, p, r, t, w = signals[j]
            k, q, s, v, z = signals[1 - j]
            affinity = (2 * (r + t) + s + v) * self.scale
            by_artist = best(affinity, (a, d), 200)
            by_title = best(2 * w + z, (a, d), 100)
            ids = np.unique(np.concatenate((old, by_artist, by_title)))
            original = np.zeros(len(ids), bool)
            original[np.searchsorted(ids, old)] = True
            require(
                not {a, d}.intersection(ids) and np.array_equal(ids[original], old),
                "Candidate alignment",
            )

            def same(e, ids=ids):
                return u.known[ids] & (u.artist[ids] == u.artist[e])

            def release(e, ids=ids, same=same):
                return (
                    same(e) & (self.album[e] != "") & (self.album[ids] == self.album[e])
                )

            pop, ap = u.pop[ids], u.artist_pop[ids]
            side = np.column_stack(
                (
                    original,
                    pop,
                    ap,
                    pop / (ap + 1),
                    self.p90[ids],
                    self.p365[ids],
                    self.a90[ids],
                    self.a365[ids],
                    self.p90[ids] / pop,
                    self.p365[ids] / pop,
                    self.a90[ids] / (ap + 1),
                    self.a365[ids] / (ap + 1),
                    self.age[ids],
                    affinity[ids],
                    h[ids],
                    k[ids],
                    p[ids],
                    q[ids],
                    r[ids],
                    s[ids],
                    t[ids],
                    v[ids],
                    w[ids],
                    z[ids],
                    release(x),
                    release(y),
                    np.full(len(ids), self.p90[x]),
                    np.full(len(ids), self.p90[y]),
                    abs(self.age[ids] - self.age[x]),
                    abs(self.age[ids] - self.age[y]),
                    same(x),
                    same(y),
                    reciprocal(ids, by_artist),
                    reciprocal(ids, by_title),
                )
            )
            features = np.zeros((len(ids), len(FEATURES) + len(EXTRA)), np.float32)
            features[original, : len(FEATURES)] = base
            features[:, len(FEATURES) :] = side
            require(np.isfinite(features).all(), "Invalid signal")
            yield ids, original, features
