"""Exact CPU selection for Studio's Balanced mode only (EXP-122)."""

from itertools import pairwise
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from deployment.sprint.collect import DEPTH
from deployment.sprint.fusion import compact_fuse
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs


def partial_topk(scores, k, exclude=()):
    """Same order as stable descending sort on finite, eligible scores.

    Partition gives a value, not a choice among ties. Resolve the latter in
    catalog order before sorting the selected records. Keep the model's score
    matrix intact for the blend.
    """
    values = np.array(scores, dtype=float, copy=True)
    if values.ndim != 1 or k < 0:
        raise ValueError("Expected a score vector and nonnegative depth")
    if k == 0:
        return np.empty(0, dtype=np.intp)
    values[list(exclude)] = -np.inf
    finite = np.isfinite(values)
    if np.count_nonzero(finite) <= k:
        ids = np.flatnonzero(finite)
    else:
        values[~finite] = -np.inf
        cutoff = np.partition(values, -k)[-k]
        higher = np.flatnonzero(values > cutoff)
        equal = np.flatnonzero(values == cutoff)[: k - len(higher)]
        ids = np.concatenate((higher, equal))
    return ids[np.argsort(-values[ids], kind="stable")]


class Balanced:
    """Reuse the loaded Demo, lock, graph, features and pair policy."""

    def __init__(self, demo):
        require(not demo.clients and demo.scope is None, "Local CPU only")
        self.demo = demo

    def retrieve(self, a, d):
        graph = self.demo.graph(a, d)
        neural = self.demo.s.snapshot.scores(a, d)
        channels = [
            (partial_topk(row, DEPTH, (a, d)), neighbors)
            for row, neighbors in zip(neural, graph, strict=True)
        ]
        pools = [compact_fuse(group) for group in channels]
        require(len(pools) == 2 and all(len(p) == 100 for p in pools), "Short pool")
        return neural, channels, pools

    def request(self, a, d, policy="mmr"):
        start = perf_counter()
        demo = self.demo
        require(
            policy == "mmr" and 0 <= a < demo.s.n and 0 <= d < demo.s.n and a != d,
            "Invalid Balanced request",
        )
        with demo.lock, threadpool_limits(limits=1):
            neural, channels, pools = self.retrieve(a, d)
            retrieved = perf_counter()
            signals, _, _ = demo.cascade.signals(
                a, d, pools, compact=True, neural=neural
            )
            featured = perf_counter()
            ordered = [
                pool[np.argsort(-signal[0]["blend"], kind="stable")]
                for pool, signal in zip(pools, signals, strict=True)
            ]
            pairs = order_pairs(ordered)
            ranked = perf_counter()
            choices = artist_mmr(pairs, demo.cascade.artists, 0.25)[:5]
            require(len(choices) == 5, "Short slate")
            slate = []
            for b, c in choices:
                path = [a, int(b), int(c), d]
                require(len(set(path)) == 4, "Repeated song")
                evidence = []
                for j, track in enumerate(path[1:3]):
                    (idx,) = np.flatnonzero(pools[j] == track)
                    routes = {}
                    for name, row in zip(
                        ("Exact MLP", "NEXT_TRACK"), channels[j], strict=True
                    ):
                        hits = np.flatnonzero(row == track)
                        if hits.size:
                            routes[name] = int(hits[0]) + 1
                    evidence.append(
                        {
                            "rank": int(idx) + 1,
                            "routes": routes,
                            "score": float(signals[j][0]["blend"][idx]),
                            "parts": signals[j][1][:, idx].tolist(),
                        }
                    )
                counts = [int(demo.s.c.edges[x, y]) for x, y in pairwise(path)]
                slate.append({"path": path, "counts": counts, "evidence": evidence})
            end = perf_counter()
            return {
                "slate": slate,
                "retrieval_ms": (retrieved - start) * 1000,
                "feature_ms": (featured - retrieved) * 1000,
                "ranking_ms": (ranked - featured) * 1000,
                "display_ms": (end - ranked) * 1000,
                "total_ms": (end - start) * 1000,
            }
