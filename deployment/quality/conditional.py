"""EXP-101. Prefix-only EASE on strict artists, with marginal ridge as a control."""

import numpy as np
from scipy.linalg import solve
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from deployment.quality.candidates import FEATURES, best
from deployment.quality.fit import PARAMS
from mlops.bundle import require

ROUTES = ("fixed", "marginal", "conditional")
COLUMNS = ("near_coef", "far_coef", "near_supported", "far_supported", "activity_score")


def association(by_artist, floor=10, penalty=100.0):
    """Rows predict columns. Solve in float64, then store both lookups in float32."""
    require(
        by_artist.has_canonical_format
        and np.all(by_artist.data == 1)
        and floor > 0
        and np.isfinite(penalty)
        and penalty > 0,
        "Expected binary artist membership and positive regularization",
    )
    support = np.diff(by_artist.indptr)
    active = np.flatnonzero(support >= floor)
    require(1 < len(active) <= 5000, "Artist count outside memory budget")
    x = by_artist[active].astype(np.float64)
    gram = (x @ x.T).toarray()
    require(np.array_equal(gram.diagonal(), support[active]), "Membership drift")
    gram.flat[:: len(active) + 1] += penalty
    precision = solve(gram, np.eye(len(active)), assume_a="pos")
    require(np.all(precision.diagonal() > 0), "Invalid ridge inverse")
    marginal = gram / gram.diagonal()[:, None]
    conditional = -precision / precision.diagonal()[None, :]
    # A final all-zero sentinel prevents unsupported artists aliasing an active ID.
    mapping = np.full(len(support), len(active), dtype=int)
    mapping[active] = np.arange(len(active))
    tables = {}
    for key, table in (("conditional", conditional), ("marginal", marginal)):
        np.fill_diagonal(table, 0)
        require(np.isfinite(table).all(), "Nonfinite artist association")
        tables[key] = np.pad(table.astype(np.float32), (0, 1))
    return mapping, tables


class Evidence:
    def __init__(self, ctx, stored=None):
        self.ctx = ctx
        u = ctx.u
        if stored is None:
            by_artist = u.by_artist.sorted_indices()
            by_artist.eliminate_zeros()
            mapping, self.tables = association(by_artist)
        else:
            mapping, self.tables = stored
        self.mapping = mapping
        self.index = mapping[u.artist]
        self.supported = self.index < self.tables["conditional"].shape[0] - 1
        require(not np.any(self.supported & ~u.known), "Unknown artist got evidence")

    def coefficients(self, route, x, ids):
        return self.tables[route][self.index[x], self.index[ids]]

    def features(self, x, y, ids, base):
        near = self.coefficients("conditional", x, ids)
        far = self.coefficients("conditional", y, ids)
        result = np.column_stack(
            (
                base,
                near,
                far,
                self.supported[x] & self.supported[ids],
                self.supported[y] & self.supported[ids],
                (2 * near + far) * self.ctx.scale[ids],
            )
        ).astype(np.float32, copy=False)
        require(np.isfinite(result).all(), "Invalid conditional features")
        return result

    def other_artists(self, a, d):
        u = self.ctx.u
        return (
            u.known[a]
            & u.known[d]
            & u.known
            & (u.artist != u.artist[a])
            & (u.artist != u.artist[d])
        )

    def channel(self, route, x, y):
        if route == "fixed":
            return np.empty(0, dtype=int)
        score = (
            2 * self.coefficients(route, x, slice(None))
            + self.coefficients(route, y, slice(None))
        ) * self.ctx.scale
        return best(np.where(self.other_artists(x, y), score, 0), (x, y), k=200)

    def candidates(self, route, a, d, original):
        """Supply only the requested extension to the scorer, no title-list leakage."""
        extra, padded = [], []
        for (x, y), (prior, _, base) in zip(((a, d), (d, a)), original, strict=True):
            add = self.channel(route, x, y)
            ids = np.union1d(prior, add)
            x0 = np.zeros((len(ids), len(FEATURES)), np.float32)
            x0[np.searchsorted(ids, prior)] = base
            padded.append((ids, None, x0))
            extra.append(add)
        slots = []
        for j, (all_ids, keep, matrix) in enumerate(self.ctx.expand(a, d, padded)):
            ids, base = all_ids[keep], matrix[keep]
            prior = original[j][0]
            old = np.isin(ids, prior, assume_unique=True)
            require(
                np.array_equal(ids, padded[j][0])
                and np.array_equal(ids[old], prior)
                and np.array_equal(base[old, : len(FEATURES)], original[j][2])
                and not np.any(base[~old, : len(FEATURES)])
                and not {a, d}.intersection(ids),
                "Candidate or feature alignment changed",
            )
            # Context sees the padded input as original. Restore EXP-88's missingness.
            base[:, len(FEATURES)] = old
            x, y = (a, d) if j == 0 else (d, a)
            slots.append((ids, None, self.features(x, y, ids, base)))
        return slots, extra


def fit(evidence, train, expected):
    rng = np.random.default_rng(42)
    features, labels = [], []
    count = 0
    ctx = evidence.ctx
    for i, (a, b, c, d) in enumerate(train, 1):
        slots = list(ctx.u.generate(a, d))
        for (ids, _, base), (x, y, target) in zip(
            ctx.expand(a, d, slots), ((a, d, b), (d, a, c)), strict=True
        ):
            positive = ids == target
            keep = positive | (rng.random(len(ids)) < 0.125)
            features.append(evidence.features(x, y, ids[keep], base[keep]))
            labels.append(positive[keep])
            count += len(ids)
        if i % 500 == 0:
            print("supervision playlists", i, flush=True)
    y = np.concatenate(labels)
    require(
        (count, len(y), int(y.sum()))
        == tuple(expected[k] for k in ("candidates", "sampled", "hits")),
        "Supervision drift",
    )
    with threadpool_limits(limits=6, user_api="openmp"):
        model = HistGradientBoostingClassifier(**PARAMS).fit(
            np.concatenate(features), y
        )
    return model
