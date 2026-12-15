"""Fixed original development cohort. Retrieval metrics precede pair decoding."""

import csv
from collections import Counter, defaultdict
from itertools import combinations
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from mlops.bundle import require
from retrieval.modalities import MetadataBM25, fuse, positive_topk
from retrieval.offline import topk
from retrieval.release_policy import pools_for

from .catalog import CATALOG, DIM, projections, queries
from .search import FIELDS, lexical, vector
from .workbench import neighbours

KS = (10, 50, 100, 200, 500)
DEPTH = 1000
TAIL = 10000


def percentiles(values):
    if not len(values):
        return {}
    return {f"p{k}": float(np.percentile(values, k)) for k in (50, 90, 95, 99)}


def positions(pools, labels):
    return np.array(
        [
            [
                next((i + 1 for i, s in enumerate(slot) if s == truth), 0)
                for slot, truth in zip(pair, target)
            ]
            for pair, target in zip(pools, labels, strict=True)
        ]
    )


def summarize(pools, labels, n, latencies, budget=500):
    ranks = positions(pools, labels)
    reciprocal = 1 / np.maximum(1, ranks)
    cold = labels < 0
    result = {
        "queries": len(labels),
        "slots": int(labels.size),
        "cold_positions": int(cold.sum()),
        "ndcg10": float(
            np.mean(((ranks > 0) & (ranks <= 10)) / np.log2(1 + np.maximum(1, ranks)))
        ),
        "mrr": float(np.mean(reciprocal * (ranks > 0))),
        "first_ms": latencies[0],
        "warm_ms": percentiles(latencies[1:]),
        "throughput_qps": 1000 * len(latencies) / sum(latencies),
    }
    draws = np.random.default_rng(42).integers(0, len(labels), (2000, len(labels)))
    for k in KS:
        if k > budget:
            continue
        hit = (ranks > 0) & (ranks <= k)
        candidates = [int(x) for pair in pools for slot in pair for x in slot[:k]]
        counts = [len(slot) for pair in pools for slot in pair]
        recall = float(hit.mean())
        ci = np.percentile(hit.mean(axis=1)[draws].mean(axis=1), [2.5, 97.5])
        result[str(k)] = {
            "hits": int(hit.sum()),
            "recall": recall,
            "recall_ci95": ci.tolist(),
            "precision": recall / k,
            "query_hit_rate": float(hit.any(axis=1).mean()),
            "joint_hits": int(hit.all(axis=1).sum()),
            "joint_recall": float(hit.all(axis=1).mean()),
            "underfilled_slots": sum(size < k for size in counts),
            "fill": len(candidates) / (labels.size * k),
            "catalog_coverage": len(set(candidates)) / n,
            "long_tail_exposure": sum(x >= TAIL for x in candidates)
            / max(1, len(candidates)),
            "cold_hits": int(hit[cold].sum()),
        }
    return result


def compare(pairs, labels):
    names = list(pairs)
    stats = defaultdict(list)
    unique = Counter()
    for i, target in enumerate(labels):
        for slot, truth in enumerate(target):
            sets = {route: set(pairs[route][i][slot][:500]) for route in names}
            for a, b in combinations(names, 2):
                stats[a + " & " + b].append(
                    len(sets[a] & sets[b]) / max(1, len(sets[a] | sets[b]))
                )
            hits = [key for key in names if truth in sets[key]]
            if len(hits) == 1:
                unique[hits[0]] += 1
    return {
        "mean_jaccard500": {k: float(np.mean(v)) for k, v in stats.items()},
        "exclusive_hits500": {k: unique[k] for k in names},
    }


def fidelity(exact, approx):
    return {
        str(k): float(
            np.mean(
                [
                    len(set(ref[:k]) & set(got[:k])) / k
                    for refs, results in zip(exact, approx, strict=True)
                    for ref, got in zip(refs, results, strict=True)
                ]
            )
        )
        for k in KS
    }


def local_hnsw(items):
    import faiss

    faiss.omp_set_num_threads(1)
    start = perf_counter()
    index = faiss.IndexHNSWFlat(DIM, 16, faiss.METRIC_INNER_PRODUCT)
    index.hnsw.efConstruction = 128
    index.hnsw.efSearch = 1024
    index.add(items)
    seconds = perf_counter() - start
    return index, {
        "faiss_version": faiss.__version__,
        "build_s": seconds,
        "docs_per_s": len(items) / seconds,
        "serialized_bytes": int(faiss.serialize_index(index).nbytes),
        "threads": 1,
        "m": 16,
        "efConstruction": 128,
        "efSearch": 1024,
    }


def endpoints(a, d):
    return ((a, d), (d, a))


def transitions(matrix, anchor, exclude):
    row = matrix.getrow(anchor)
    return np.array(
        [
            i
            for i, _ in sorted(zip(row.indices, row.data), key=lambda x: (-x[1], x[0]))
            if i not in exclude
        ],
        dtype=int,
    )


def tournament(service, cohort, search=None, graph=None):
    require(len(cohort) == 450 and service.n == 85051, "Tournament universe")
    labels = np.asarray(cohort)[:, 1:3]
    n = service.n
    ids = service.c.songs
    index = {key: i for i, key in enumerate(ids)}
    with CATALOG.open(newline="") as f:
        docs = [
            (r["artist_name"] + " " + r["title"]).strip()
            or r["fallback_text"]
            or "unknown"
            for r in csv.DictReader(f)
        ]
    bm = MetadataBM25(docs)
    items = projections(service)
    ann, build = local_hnsw(items)
    cos_items = items / np.linalg.norm(items, axis=1, keepdims=True)
    backward = service.c.edges.T.tocsr()
    results = defaultdict(list)
    times = defaultdict(list)
    remote_times = defaultdict(lambda: defaultdict(list))
    fusion_times = defaultdict(list)
    errors = Counter()
    score_errors = []
    with threadpool_limits(limits=1):

        def process_query(a, d):
            exclude = (a, d)
            sides = endpoints(a, d)

            def run(name, fn, channels=(), budget=500):
                start = perf_counter()
                try:
                    rows = fn()
                    require(len(rows) == 2, "Two slots")
                    for row in rows:
                        require(
                            len(set(row)) == len(row)
                            and not set(row).intersection(exclude)
                            and all(0 <= x < n for x in row),
                            "Candidate integrity",
                        )
                except Exception:
                    errors[name] += 1
                    raise
                elapsed = (perf_counter() - start) * 1000
                if channels:
                    fusion_times[name].append(elapsed)
                    elapsed += sum(times[ch][-1] for ch in channels)
                times[name].append(elapsed)
                results[name].append([np.asarray(r[:budget], dtype=int) for r in rows])
                return rows

            ranks = {}
            run("MostPop", lambda: pools_for(service, a, d, 500, "popularity"))
            run("tag_tfidf", lambda: pools_for(service, a, d, 500, "tags"))
            ranks["offline_bm25"] = run(
                "offline_bm25",
                lambda: [
                    positive_topk(bm.score(x, y), DEPTH, exclude) for x, y in sides
                ],
            )
            ranks["local_graph"] = run(
                "local_graph",
                lambda: [
                    transitions(m, x, exclude)
                    for m, x in ((service.c.edges, a), (backward, d))
                ],
            )
            if len(score_errors) < 24:
                score_errors.append(
                    float(
                        np.abs(
                            queries(service, a, d) @ items.T
                            - service.snapshot.scores(a, d)
                        ).max()
                    )
                )

            def exact():
                scores = queries(service, a, d) @ items.T
                return [topk(s, DEPTH, exclude) for s in scores]

            ranks["exact"] = run("exact", exact)
            run(
                "cosine_diagnostic",
                lambda: [
                    topk(s, DEPTH, exclude)
                    for s in queries(service, a, d) @ cos_items.T
                ],
            )

            def approximate():
                _, indices = ann.search(queries(service, a, d), DEPTH + 2)
                return [
                    [int(i) for i in row if i not in exclude and i >= 0][:DEPTH]
                    for row in indices
                ]

            run("faiss_hnsw", approximate)
            run(
                "frozen_diagnostic",
                lambda: pools_for(service, a, d, 500, "mlp_aa_tags"),
            )
            run(
                "frozen_k100",
                lambda: pools_for(service, a, d, 100, "mlp_aa_tags"),
                budget=100,
            )
            groups = [("offline_bm25", "exact", "local_graph")]
            if search is not None:
                excluded = [ids[a], ids[d]]

                def remote(name, bodies):
                    rows = []
                    for body in bodies:
                        found, metrics = search.search(body)
                        for key, value in metrics.items():
                            remote_times[name][key].append(value)
                        rows.append([index[s] for s in found])
                    return rows

                for variant in FIELDS:
                    route = "os_" + variant
                    ranks[route] = run(
                        route,
                        lambda route=route, variant=variant: remote(
                            route,
                            [
                                lexical(
                                    [(docs[x], 2), (docs[y], 1)],
                                    variant,
                                    DEPTH,
                                    excluded,
                                )
                                for x, y in sides
                            ],
                        ),
                    )
                ranks["os_ann"] = run(
                    "os_ann",
                    lambda: remote(
                        "os_ann",
                        [vector(q, DEPTH, excluded) for q in queries(service, a, d)],
                    ),
                )
                groups.append(("os_A", "os_ann", "local_graph"))
            if graph is not None:
                query, scope = graph

                def directed():
                    return [
                        [
                            i
                            for i, _ in neighbours(query, scope, f"pb1:t:{x:06d}", rev)
                            if i not in exclude
                        ]
                        for x, rev in ((a, False), (d, True))
                    ]

                ranks["neptune"] = run("neptune", directed)
                require(
                    all(
                        np.array_equal(x, y)
                        for x, y in zip(ranks["local_graph"], ranks["neptune"])
                    ),
                    "Graph candidate drift",
                )
                groups.append(
                    ("os_A", "os_ann", "neptune")
                    if search
                    else ("offline_bm25", "exact", "neptune")
                )
            done = set()
            for group in groups:
                for length in (2, 3):
                    for combo in combinations(group, length):
                        if combo in done:
                            continue
                        done.add(combo)
                        run(
                            "+".join(combo),
                            lambda combo=combo: [
                                fuse([ranks[ch][slot] for ch in combo], n, 500, exclude)
                                for slot in (0, 1)
                            ],
                            combo,
                        )
            return groups

        for a, _, _, d in cohort:
            groups = process_query(a, d)
    require(max(score_errors) < 1e-5, "Projection parity")
    routes = {
        key: summarize(
            rows, labels, n, times[key], 100 if key == "frozen_k100" else 500
        )
        for key, rows in results.items()
    }
    for key, metrics in routes.items():
        metrics["failure_rate"] = errors[key] / len(cohort)
    require(
        routes["frozen_diagnostic"]["500"]["hits"] == 302
        and routes["frozen_k100"]["100"]["hits"] == 158,
        "Frozen development control",
    )
    return {
        "queries": len(cohort),
        "hnsw": build,
        "k": list(KS),
        "rrf_constant": 60,
        "channel_depth": DEPTH,
        "max_score_error_24": max(score_errors),
        "routes": routes,
        "remote_requests": {
            k: {metric: percentiles(values) for metric, values in ms.items()}
            for k, ms in remote_times.items()
        },
        "fusion_ms": {k: percentiles(v) for k, v in fusion_times.items()},
        "channel_overlap": [
            compare({k: results[k] for k in group}, labels) for group in groups
        ],
        "against_exact": {
            key: fidelity(results["exact"], results[key])
            for key in ("faiss_hnsw", "cosine_diagnostic", "os_ann")
            if key in results
        },
    }
