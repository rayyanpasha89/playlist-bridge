"""Development policies on a fixed candidate set. No relevance labels in serving."""

from time import perf_counter

import numpy as np

from mlops.bundle import require
from retrieval.candidate_ranker import PairFeatures, rank
from retrieval.release_policy import artist_mmr, order_pairs


def scale(values):
    values = np.asarray(values, float)
    valid = np.isfinite(values)
    result = np.full(values.shape, np.nan)
    if valid.any():
        x = values[valid]
        result[valid] = (x - x.min()) / max(np.ptp(x), 1e-12)
    return result


def blend(channels, weights):
    x = np.stack([scale(row) for row in channels])
    w = np.asarray(weights, float)[:, None]
    den = (np.isfinite(x) * w).sum(axis=0)
    require(np.all(den > 0) and (w >= 0).all(), "No usable scores")
    parts = np.nan_to_num(x) * w / den
    return parts.sum(axis=0), parts


def clipped_prior(pop):
    pop = np.asarray(pop, float)
    require(np.all(np.isfinite(pop)) and np.all(pop > 0), "Invalid training support")
    return np.maximum(pop / pop.sum(), 0.0005)


def cap(pairs, artists, maximum=2):
    """Promote up to five pairs respecting exposure caps and unique middle songs."""
    selected = []
    counts = {}
    used = set()
    for i, row in enumerate(pairs[:100]):
        if used.intersection(row):
            continue
        names = [artists[x] for x in row if artists[x] != "unknown"]
        if any(counts.get(x, 0) + names.count(x) > maximum for x in names):
            continue
        for x in names:
            counts[x] = counts.get(x, 0) + 1
        used.update(row)
        selected.append(i)
        if len(selected) == 5:
            break
    # Fill remaining positions from the original order when a strict slate is infeasible.
    return pairs[
        selected + [i for i in range(len(pairs)) if i not in selected]
    ], 5 - len(selected)


def sort_pool(pool, scores):
    scores = np.asarray(scores, dtype=float)
    require(len(pool) == len(scores) and np.isfinite(scores).all(), "Invalid score")
    return np.asarray(pool)[np.argsort(-scores, kind="stable")]


class Cascade:
    def __init__(self, service, bpr, hgb=None):
        self.s = service
        self.features = PairFeatures(service)
        self.artists = self.features.artists
        self.factors = bpr
        self.hgb = hgb
        self.prior = clipped_prior(service.c.popularity)

    def signals(self, a, d, pools, *, compact=False, neural=None):
        s = self.s
        if neural is None:
            neural = s.snapshot.scores(a, d)
        tags = []
        signals = []
        for j, (near, far) in enumerate(((a, d), (d, a))):
            ids = pools[j]
            query = (2 * s.tags[near] + s.tags[far]).T
            if compact:
                # Serving only needs the same 100 rows of both sparse products.
                selected = (s.tags[ids] @ query).toarray().ravel()
                x = 2 * s.aa.T[near].toarray().ravel() + s.aa.T[far].toarray().ravel()
                aa = s.aa.T[ids] @ (s.aa.aa * x)
            else:
                tag = (s.tags @ query).toarray().ravel()
                tags.append(tag)
                selected = tag[ids]
                aa = s.aa.score(near, far, True)[ids]
            cf = self.factors[ids] @ (2 * self.factors[near] + self.factors[far])
            mlp = np.where(s.snapshot.support[ids], neural[j, ids], np.nan)
            tag_valid = (s.tags[near].nnz + s.tags[far].nnz > 0) & (
                np.diff(s.tags.indptr)[ids] > 0
            )
            content = np.where(tag_valid, selected, np.nan)
            prior = 1 / (60 + np.arange(1, len(ids) + 1))
            mixed, parts = blend(
                [mlp, aa, content, cf, prior], [0.35, 0.30, 0.15, 0.10, 0.10]
            )
            supported = (
                s.c.popularity[near] >= 10
                and s.c.popularity[far] >= 10
                and np.isfinite(cf).any()
            )
            fallback, _ = blend([content, prior], [0.7, 0.3])
            signals.append(
                (
                    {
                        "cornac_bpr": np.where(np.isfinite(cf), cf, -2.0),
                        "neural": np.where(np.isfinite(mlp), mlp, -2.0),
                        "blend": mixed,
                        "switch": mixed if supported else fallback,
                        "debias": mixed - 0.1 * scale(np.log(self.prior[ids])),
                    },
                    parts,
                    supported,
                )
            )
        return signals, neural, None if compact else np.asarray(tags)

    def run(self, a, d, pools):
        start = perf_counter()
        require(
            a != d and 0 <= a < self.s.n and 0 <= d < self.s.n and len(pools) == 2,
            "Endpoints",
        )
        for row in pools:
            require(
                len(row) == len(set(row)) == 100
                and not {a, d}.intersection(row)
                and min(row) >= 0
                and max(row) < self.s.n,
                "Pool integrity",
            )
        signals, neural, tags = self.signals(a, d, pools)
        feature_ms = (perf_counter() - start) * 1000
        policies = {}
        times = {}

        def timed(key, fn, base):
            t = perf_counter()
            policies[key] = fn()
            times[key] = base + 1000 * (perf_counter() - t)

        timed("stage1", lambda: order_pairs(pools), 0)
        for key in signals[0][0]:
            timed(
                key,
                lambda key=key: order_pairs(
                    [sort_pool(p, x[0][key]) for p, x in zip(pools, signals)]
                ),
                feature_ms,
            )
        if self.hgb is not None:

            def learned():
                pairs, x = self.features.arrays(a, d, pools, neural, tags)
                scores = self.hgb.predict(x)
                require(np.isfinite(scores).all(), "Ranker scores")
                return rank(pairs, scores)

            timed("hgb_transfer", learned, feature_ms)
        timed(
            "mmr",
            lambda: artist_mmr(policies["blend"], self.artists, 0.25),
            times["blend"],
        )
        timed(
            "debias_mmr",
            lambda: artist_mmr(policies["debias"], self.artists, 0.25),
            times["debias"],
        )
        t = perf_counter()
        policies["capped"], relaxed = cap(policies["mmr"], self.artists)
        times["capped"] = times["mmr"] + 1000 * (perf_counter() - t)
        times["feature_lookup"] = feature_ms
        return policies, times, signals, relaxed
