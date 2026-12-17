"""EXP-123/124. Endpoints only at inference. All behavior predates a block."""

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash, playlists, windows
from data_pipeline.sequence_audit import contiguous_runs
from deployment.day11.audit import ARCHIVE, CATALOG, FREEZE
from deployment.quality import context, music_encoder
from deployment.quality.candidates import FEATURES, best
from deployment.quality.cohorts import digest, sample
from mlops.bundle import require
from models.sprint_calibration import prefix

PRIVATE = Path("artifacts/v2_123")
PROTOCOL = Path("docs/v2_protocol.md")
BASE = Path("experiments/results/quality_v1")
ARMS = ("context", "sequence", "multimodal")
SEQUENCE = (
    "recent90",
    "recent28",
    "updated_pop",
    "recording_share",
    "direction_score",
    "cross_score",
    "near_track",
    "near_artist_track",
    "near_track_artist",
    "near_artist_artist",
    "far_track",
    "far_artist_track",
    "far_track_artist",
    "far_artist_artist",
    "two_sided",
    *music_encoder.WALKS,
)
GAPS = ("tempo", "loudness", "duration", "key", "mode")
MUSIC = (
    *music_encoder.LYRICS,
    *(f"{side}_{g}" for side in ("near", "far") for g in GAPS),
)
WIDTH = len(FEATURES) + len(context.EXTRA)
WIDTHS = dict(
    zip(
        ARMS,
        (WIDTH, WIDTH + len(SEQUENCE), WIDTH + len(SEQUENCE) + len(MUSIC)),
        strict=True,
    )
)


def binding():
    lock = json.loads((PRIVATE / "protocol.json").read_text())
    require(file_hash(PROTOCOL) == lock["sha256"], "Protocol changed")
    freeze = json.loads(FREEZE.read_text())
    require(
        all(file_hash(k) == v for k, v in freeze["code_hashes"].items()),
        "Frozen source drift",
    )
    return {
        "protocol": lock,
        "frozen_sources": len(freeze["code_hashes"]),
        "files": {
            str(p): file_hash(p)
            for p in (
                Path(__file__),
                BASE / "context.json",
                BASE / "music.json",
                Path(context.__file__),
                Path(music_encoder.__file__),
                Path("deployment/quality/candidates.py"),
                Path("models/sprint_calibration.py"),
                Path("deployment/quality/cohorts.py"),
                Path("deployment/quality/fit.py"),
                FREEZE,
            )
        },
    }


def split_records(records, index, cfg):
    """Ignore all fields other than the cutoff timestamp outside internal training."""
    past, later, seen, authors, sources = [], [], set(), {}, set()
    prefix_end, check_start, stop = (
        cfg[k] for k in ("prefix_end", "holdout_start", "stop")
    )
    for p in records:
        ts = p.get("timestamp")
        if not ts or ts >= stop:
            continue
        source = p["mix_id"]
        require(source not in sources, "Duplicate training source")
        sources.add(source)
        if ts < check_start:
            seq = [song for _, song in p["playlist"]]
            require(
                list(contiguous_runs(seq))
                == [tuple(x) for x in p["filtered_lists"] if x],
                "Sequence mismatch",
            )
            runs = [
                tuple(index[s] for s in run)
                for run in contiguous_runs(s if s in index else None for s in seq)
            ]
            past.append((ts, runs))
        if ts < prefix_end:
            for seg in p["filtered_lists"]:
                seen.update(windows(seg))
        else:
            later.append((ts, source, p["filtered_lists"]))
            if ts >= check_start:
                name = (p.get("user") or {}).get("name")
                authors[source] = name if name else ("missing", source)
    times = {s: t for t, s, _ in later}
    chosen, _ = sample(later, seen, index, set(), None)
    train, check, cut = context.temporal_split(chosen, times)
    require(
        cut == check_start
        and digest(train) == cfg["train_digest"]
        and digest(check) == cfg["check_digest"]
        and len(sources) == 70940,
        "Training split drift",
    )
    ordered = sorted((times[s], q) for s, q in chosen if times[s] < cut)
    boundaries = (
        [prefix_end] + [ordered[i * len(train) // 4][0] for i in (1, 2, 3)] + [cut]
    )
    blocks = [
        (lo, [q for t, q in ordered if lo <= t < hi])
        for lo, hi in zip(boundaries, boundaries[1:])
    ]
    require(
        all(q for _, q in blocks) and sum(len(q) for _, q in blocks) == len(train),
        "Empty or overlapping block",
    )
    mapping = {}
    groups = [
        mapping.setdefault(authors[s], len(mapping))
        for s, _ in chosen
        if times[s] >= cut
    ]
    return past, blocks, check, groups


def membership(past, cut, n):
    cols, ptr, dates = [], [0], []
    for t, runs in past:
        if t < cut:
            dates.append(t)
            cols.extend(sorted({i for seg in runs for i in seg}))
            ptr.append(len(cols))
    require(dates and max(dates) < cut, "History leakage")
    return csr_matrix(
        (np.ones(len(cols), np.float32), cols, ptr), shape=(len(dates), n)
    ), dates


def directed(past, cut, n, distance):
    left, right = [], []
    for t, runs in past:
        if t < cut:
            for seg in runs:
                left.extend(seg[:-distance])
                right.extend(seg[distance:])
    return csr_matrix((np.ones(len(left), np.float32), (left, right)), shape=(n, n))


def audio(songs):
    with CATALOG.open(newline="") as stream:
        table = {row["song_id"]: row for row in csv.DictReader(stream)}
    values = np.full((len(songs), len(GAPS)), np.nan, np.float32)
    for i, song in enumerate(songs):
        row = table[song]
        if row["hdf5_matched"] == row["strict_metadata"] == "True" and row["track_id"]:
            values[i] = [float(row["msd_" + name] or "nan") for name in GAPS]
    for col in (0, 2):
        good = values[:, col] > 0
        values[~good, col] = np.nan
        values[good, col] = np.log2(values[good, col])
    return values


def gaps(values, endpoint, ids):
    delta = np.abs(values[ids] - values[endpoint])
    delta[:, 0] = np.abs(delta[:, 0] - np.rint(delta[:, 0]))
    delta[:, 3] = np.minimum(delta[:, 3], 12 - delta[:, 3])
    return delta


def inputs():
    cfg = json.loads((BASE / "context.json").read_text())["fit"]["config"]
    require(
        (cfg["prefix_end"], cfg["holdout_start"], cfg["stop"])
        == ("2004-02-05T23:28:00", "2004-08-28T00:48:00", "2004-12-13T14:34:00"),
        "Unexpected cutoffs",
    )
    service, _, cut = prefix(cfg["stop"])
    require(service.n == 74520 and cut == cfg["prefix_end"], "Catalog drift")
    index = {song: i for i, song in enumerate(service.c.songs)}
    past, blocks, check, groups = split_records(playlists(ARCHIVE), index, cfg)
    mat, dates = membership(past, cut, service.n)
    require(len(dates) == 56752 and len(check) == len(groups) == 1322, "Split changed")
    ctx = context.Context.from_catalog(service, mat, dates, cut)
    vectors = Path("artifacts/quality/music_v1/vectors.npy")
    proof = json.loads((BASE / "music.json").read_text())["training"]
    require(
        file_hash(vectors) == proof["vectors"]
        and proof["split"] == cfg["train_digest"],
        "Lyric embedding mismatch",
    )
    lyric = np.load(vectors, allow_pickle=False)
    require(lyric.shape == (service.n, 64) and np.isfinite(lyric).all(), "Bad vectors")
    return ctx, past, blocks, check, groups, lyric, audio(service.c.songs)


class Snapshot:
    def __init__(self, ctx, past, cut, lyric, acoustic):
        self.ctx, self.lyric, self.audio = ctx, lyric, acoustic
        u = ctx.u
        n = u.s.n
        mat, dates = membership(past, cut, n)
        self.history = {"cut": cut, "latest": max(dates), "playlists": len(dates)}
        self.walk = music_encoder.Walks(mat)
        self.items = mat.T.tocsr()
        self.pop = np.diff(self.items.indptr).astype(np.float32)
        self.scale = np.sqrt(self.pop + 3)

        def active(span):
            start = (datetime.fromisoformat(cut) - timedelta(days=span)).isoformat()
            return self.items @ np.array([t >= start for t in dates], np.float32)

        self.p90, self.p28 = active(90), active(28)
        assign = csr_matrix(
            (u.known.astype(np.float32), (np.arange(n), u.artist)),
            shape=(n, u.by_artist.shape[0]),
        )
        self.artist_play = (mat @ assign).sign().T.tocsr()
        self.artist_play.eliminate_zeros()
        self.ap = np.diff(self.artist_play.indptr).astype(np.float32)[u.artist]
        self.share = np.sqrt((self.pop + 3 * self.p90 + 6 * self.p28) / (self.ap + 3))
        self.links = []
        for dist in (1, 2):
            edges = directed(past, cut, n, dist)
            if cut == "2004-02-05T23:28:00":
                require(
                    (edges != (u.edges if dist == 1 else u.skips)[0]).nnz == 0,
                    "Unexpected prefix sequence",
                )
            self.history[f"edges_{dist}"] = int(edges.sum())
            directions = []
            for g in (edges, edges.T.tocsr()):
                at = (assign.T @ g).tocsr()
                directions.append((g, at, g @ assign, at @ assign))
            self.links.append(directions)

    def paths(self, endpoint, distance, reverse):
        u = self.ctx.u
        artist = u.artist[endpoint]
        g, at, ta, aa = self.links[distance - 1][reverse]
        raw = (
            g[endpoint].toarray().ravel(),
            at[artist].toarray().ravel(),
            ta[endpoint].toarray().ravel()[u.artist],
            aa[artist].toarray().ravel()[u.artist],
        )
        norm = np.sqrt(self.ap[endpoint] + 3)
        value = (raw[0] + raw[1] / norm) / self.scale + (
            raw[2] + raw[3] / norm
        ) * self.share
        return raw, value

    def proposals(self, a, d, steps):
        u = self.ctx.u
        cross = (
            u.known
            & u.known[a]
            & u.known[d]
            & (u.artist != u.artist[a])
            & (u.artist != u.artist[d])
        )
        common = [
            (self.artist_play[u.artist[x]] @ self.artist_play.T)
            .toarray()
            .ravel()[u.artist]
            / np.sqrt((self.ap[x] + 3) * (self.ap + 3))
            for x in (a, d)
        ]
        one, two = steps
        diffusion = (one + two * 4) / self.scale
        for j, (x, y) in enumerate(((a, d), (d, a))):
            near, p = self.paths(x, 1, j)
            far, q = self.paths(y, 2, 1 - j)
            path = 2 * p + q + np.sqrt(p * q)
            mix = (
                2 * diffusion[j]
                + diffusion[1 - j]
                + (2 * common[j] + common[1 - j]) * self.share
            )
            channels = (
                best(path, (a, d), 2500),
                best(np.where(cross, mix, 0), (a, d), 2500),
            )
            yield (
                channels,
                (
                    self.p90,
                    self.p28,
                    self.pop,
                    self.share,
                    path,
                    mix,
                    *near,
                    *far,
                    np.sqrt(p * q),
                ),
            )

    def build(self, a, d, rng=None):
        """No labels here. Sampling for training happens downstream of retrieval."""
        u = self.ctx.u
        original = list(u.generate(a, d))
        steps = self.walk.steps(a, d)
        proposed = list(self.proposals(a, d, steps))
        padded = []
        for (prior, _, x), (channels, _) in zip(original, proposed, strict=True):
            ids = np.unique(np.concatenate((prior, *channels)))
            z = np.zeros((len(ids), len(FEATURES)), np.float32)
            z[np.searchsorted(ids, prior)] = x
            padded.append((ids, None, z))
        for j, (ids, _, base) in enumerate(self.ctx.expand(a, d, padded)):
            old = np.isin(ids, original[j][0], assume_unique=True)
            base[:, len(FEATURES)] = old
            expanded = old | (base[:, -2] > 0) | (base[:, -1] > 0)
            channels, path = proposed[j]
            stage = expanded | np.isin(ids, channels[0], assume_unique=True)
            require(
                np.array_equal(ids[old], original[j][0])
                and np.all(np.diff(ids) > 0)
                and a not in ids
                and d not in ids
                and len(ids) >= 100,
                "Bad shared candidates",
            )
            yield ids, (old, expanded, stage), base, path, steps

    def matrix(self, a, d, j, ids, base, path, steps):
        x, y = ((a, d), (d, a))[j]
        matrix = np.column_stack(
            (
                base,
                *(v[ids] for v in path),
                self.walk.features(steps, j, ids),
                music_encoder.semantic(self.lyric, x, y, ids),
                gaps(self.audio, x, ids),
                gaps(self.audio, y, ids),
            )
        ).astype(np.float32, copy=False)
        require(
            matrix.shape == (len(ids), WIDTHS["multimodal"])
            and np.isfinite(matrix[:, : WIDTHS["sequence"]]).all()
            and not np.isinf(matrix).any(),
            "Invalid predictors",
        )
        return matrix
