"""Local, label-free replay of a Studio build. No persistence or model changes.

Rows are in descending reciprocal-rank consensus order, with catalog ties.
To avoid repeating keys thousands of times, each row is [id, channel ranks,
inner product, adjacent count, model rank, score, contributions, missing,
best pair rank]. Zero channel rank means absent. The tail is omitted when
a stage was never reached. Deep modes use consensus as a feature, not a cut.
Only titles, artists and projected points leave the worker, never vectors.
"""

from itertools import pairwise
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from deployment.quality.candidates import CHANNELS, FEATURES
from deployment.quality.distinct import ten_tracks
from deployment.quality.exposure import fifth
from deployment.studio.model import ROUTES
from evaluation.charter_metrics import distinct_top
from mlops.bundle import require
from reranking.sprint import sort_pool
from retrieval.release_policy import artist_mmr, order_pairs

BALANCED = ("Exact MLP", "NEXT_TRACK")
DEEP = tuple(ROUTES[key] for key in CHANNELS)


def _positions(ids):
    return {int(song): rank for rank, song in enumerate(ids, 1)}


def _balanced(engine, ends):
    """Keep all channel hits, even those that compact_fuse drops."""
    demo = engine.demo
    a, d = ends
    neural, channels, pools = engine.retrieve(a, d)
    signals, _, _ = demo.cascade.signals(a, d, pools, compact=True, neural=neural)
    slots, ordered = [], []
    tags = np.diff(demo.s.tags.indptr)
    for j, (group, pool, signal) in enumerate(
        zip(channels, pools, signals, strict=True)
    ):
        ranks = [_positions(channel) for channel in group]
        edges = (demo.s.c.edges, demo.backward)[j].getrow(ends[j])
        counts = dict(zip(edges.indices.tolist(), edges.data.tolist(), strict=True))
        graph = sorted(
            (i for i in counts if i not in ends), key=lambda i: (-counts[i], i)
        )
        require(graph == list(ranks[1]), "Different transition list")
        union = set().union(*ranks)
        consensus = {i: sum(1 / (60 + r[i]) for r in ranks if i in r) for i in union}
        ids = sorted(union, key=lambda i: (-consensus[i], i))
        require(ids[:100] == pool.tolist(), "Different fused pool")
        scores, parts = signal[0]["blend"], signal[1]
        ordered.append(sort_pool(pool, scores))
        positions = _positions(ordered[-1])
        near, far = ends[j], ends[1 - j]
        factors = demo.cascade.factors
        cf = factors[pool] @ (2 * factors[near] + factors[far])
        valid = np.column_stack(
            (
                demo.s.snapshot.support[pool],
                np.ones(len(pool), bool),
                (tags[pool] > 0) & (tags[a] + tags[d] > 0),
                np.isfinite(cf),
                np.ones(len(pool), bool),
            )
        )
        rows = []
        for k, i in enumerate(ids):
            row = [
                i,
                [r.get(i, 0) for r in ranks],
                float(neural[j, i]),
                int(counts.get(i, 0)),
            ]
            if k < len(pool):
                missing = np.flatnonzero(~valid[k]).tolist()
                row.extend(
                    [positions[i], float(scores[k]), parts[:, k].tolist(), missing]
                )
            rows.append(row)
        slots.append({"rows": rows, "sizes": list(map(len, ranks))})
    return slots, ordered


def _deep(extra, ends):
    # As in quality.evaluate.rank, retain the full stable sort of the very
    # same decision_function call so candidates below 100 can be inspected.
    generated = list(extra.union.generate(*ends))
    values = extra.model.decision_function(np.concatenate([s[2] for s in generated]))
    require(np.isfinite(values).all(), "Invalid tree score")
    parts = np.split(values, [len(generated[0][0])])
    slots, ordered = [], []
    for (ids, consensus, x), scores in zip(generated, parts, strict=True):
        order = np.argsort(-scores, kind="stable")
        ordered.append(ids[order[:100]])
        ranks = np.empty(len(ids), int)
        ranks[order] = np.arange(1, len(ids) + 1)
        # Union.generate records reciprocal ranks as float32. Channel depth
        # is at most 200, so they invert unambiguously. Check each permutation.
        rr = x[:, [FEATURES.index("rr_" + name) for name in CHANNELS]]
        channels = np.rint(
            np.divide(1, rr, out=np.zeros_like(rr), where=rr > 0)
        ).astype(int)
        sizes = np.count_nonzero(channels, axis=0).tolist()
        for col, n in zip(channels.T, sizes, strict=True):
            require(
                np.array_equal(np.sort(col[col > 0]), np.arange(1, n + 1)), "Rank drift"
            )
        rows = [
            [
                int(ids[k]),
                channels[k].tolist(),
                float(x[k, FEATURES.index("ip")]),
                int(x[k, FEATURES.index("direct")]),
                int(ranks[k]),
                float(scores[k]),
            ]
            for k in np.argsort(-consensus, kind="stable")
        ]
        slots.append({"rows": rows, "sizes": sizes})
    return slots, ordered


def _diversity(pairs, artists, reordered):
    """Reconstruct each greedy comparison and check the actual MMR winners."""
    shortlist = pairs[:100].tolist()
    sets = [{artists[b], artists[c]} for b, c in shortlist]
    relevance = 1 - np.arange(len(sets)) / max(1, len(sets) - 1)
    overlap = np.zeros(len(sets))
    remaining = np.ones(len(sets), bool)
    rounds = []
    for choice in reordered[:5].tolist():
        adjusted = np.where(remaining, relevance - 0.25 * overlap, -np.inf)
        winner = int(np.argmax(adjusted))
        require(shortlist[winner] == choice, "Different artist selection")
        rounds.append({"before": winner + 1, "overlap": overlap.tolist()})
        remaining[winner] = False
        picked = sets[winner]
        overlap = np.maximum(overlap, [len(picked & s) / len(picked | s) for s in sets])
    return {"shortlist": shortlist, "rounds": rounds, "relevance": relevance.tolist()}


def _pairing(mode, ordered, artists):
    pairs = order_pairs(ordered)
    mmr = artist_mmr(pairs, artists, 0.25)
    summary = _diversity(pairs, artists, mmr)
    reserve, columns = None, None
    if mode == "discover":
        promoted, reserve = fifth(mmr)
        choices = promoted[:5].tolist()
    elif mode == "distinct":
        columns = [distinct_top(col) for col in mmr.T]
        choices = [list(row) for row in ten_tracks(columns)]
    else:
        choices = mmr[:5].tolist()
    ranks = [_positions(pool) for pool in ordered]
    best = []
    for col in pairs.T:
        ids, first = np.unique(col, return_index=True)
        best.append(dict(zip(ids.tolist(), (first + 1).tolist(), strict=True)))
    final = []
    for b, c in choices:
        left, right = ranks[0][b], ranks[1][c]
        (before,) = np.flatnonzero((pairs == (b, c)).all(axis=1))
        (after,) = np.flatnonzero((mmr == (b, c)).all(axis=1))
        final.append(
            {
                "ids": [b, c],
                "product": left * right,
                "score": float(-np.log1p(left - 1) - np.log1p(right - 1)),
                "before": int(before + 1),
                "mmr": int(after + 1),
            }
        )
    summary.update(
        possible=len(ordered[0]) * len(ordered[1]),
        valid=len(pairs),
        reserve=reserve,
        columns=columns,
        final=final,
    )
    return summary, best


def _verify(slots, pairing, result, ends, edges):
    """Fail closed on differences, including counts and per-song evidence."""
    blend = result["route"] == "blend"
    if not blend:
        require(result["sizes"] == [len(s["rows"]) for s in slots], "Different unions")
        require(result["reserve"] == pairing["reserve"], "Different discovery rule")
    rows = [{r[0]: r for r in s["rows"]} for s in slots]
    require(len(pairing["final"]) == len(result["pairs"]) == 5, "Incomplete replay")
    for choice, pair in zip(pairing["final"], result["pairs"], strict=True):
        ids = choice["ids"]
        require(ids == [s["id"] for s in pair["songs"]], "Different displayed pair")
        path = [ends[0], *ids, ends[1]]
        counts = [int(edges[a, b]) for a, b in pairwise(path)]
        require(counts == pair["counts"], "Different transition counts")
        for j, (i, fact) in enumerate(zip(ids, pair["facts"], strict=True)):
            row = rows[j][i]
            channels = dict(zip(BALANCED if blend else DEEP, row[1], strict=True))
            found = {k: v for k, v in channels.items() if v}
            require(row[3] == counts[2 * j], "Different graph evidence")
            if blend:
                require(
                    found == fact["ranks"]
                    and row[5] == fact["score"]
                    and row[6] == fact["parts"],
                    "Different blend evidence",
                )
            else:
                require(
                    list(found) == fact["sources"]
                    and row[4] == fact["rank"]
                    and (i >= 10000) == fact["tail"],
                    "Different tree evidence",
                )


def _pca(matrix):
    """Center actual item projections, diagonalize covariance, fix axis signs."""
    x = np.array(matrix, dtype=float, copy=True)
    x -= x.mean(axis=0)
    values, vectors = np.linalg.eigh(x.T @ x)
    basis = vectors[:, :-3:-1]
    basis *= np.sign(basis[np.abs(basis).argmax(axis=0), np.arange(2)])
    require(values.sum() > 0, "No variance in local item vectors")
    variance = np.maximum(0, values[:-3:-1]) / values.sum()
    return np.round(x @ basis, 6).tolist(), variance.tolist()


def trace(studio, mode, ends, result):
    """Replay a validated, local Studio response in its bounded worker."""
    require(
        mode in ("blend", "boost", "distinct", "discover") and result["route"] == mode,
        "No song replay for this route",
    )
    start = perf_counter()
    blend = mode == "blend"
    engine = studio.base.warm if blend else studio.extra
    owner = engine.demo if blend else engine
    service = owner.s if blend else owner.union.s
    artists = owner.cascade.artists if blend else owner.artists
    with owner.lock, threadpool_limits(limits=1):
        slots, ordered = _balanced(engine, ends) if blend else _deep(engine, ends)
        pairing, best = _pairing(mode, ordered, artists)
        _verify(slots, pairing, result, ends, service.c.edges)
        ids = set(ends)
        for slot, positions in zip(slots, best, strict=True):
            for row in slot["rows"]:
                ids.add(row[0])
                if row[0] in positions:
                    if not blend:
                        row.extend([None, None])
                    row.append(positions[row[0]])
        # Fit once on the union across BOTH gaps plus both anchors. Count a
        # song once even if it appeared in several channels, slots or pairs.
        unique = sorted(ids)
        items = service.snapshot.items.detach().cpu().numpy()[unique]
        points, variance = _pca(items)
        songs = {
            str(i): [studio.songs[i]["title"], studio.songs[i]["artist"], *xy]
            for i, xy in zip(unique, points, strict=True)
        }
    return {
        "version": 1,
        "mode": mode,
        "replay": True,
        "verified": True,
        "catalog": service.n,
        "ends": list(ends),
        "songs": songs,
        "channels": list(BALANCED if blend else DEEP),
        "slots": slots,
        "pairing": pairing,
        "pca": {"dimensions": items.shape[1], "variance": variance},
        "replay_ms": round(1000 * (perf_counter() - start), 3),
    }
