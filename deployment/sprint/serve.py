"""Read-only experimental retrieval, scoring, and explanation service for the demo."""

import itertools
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.catalog import queries
from deployment.day11.search import Search, lexical, vector
from deployment.day11.tournament import transitions
from deployment.day11.workbench import benchmark_scope, gremlin, neighbours
from deployment.sprint.collect import DEPTH, texts
from deployment.sprint.fusion import compact_fuse
from deployment.sprint.host import EVIDENCE
from deployment.sprint.scorecard import load_cascade
from mlops.bundle import require
from retrieval.modalities import fuse, positive_topk
from retrieval.offline import topk
from retrieval.release_policy import artist_mmr, order_pairs


def rescue(pop, text_scores=None, exclude=(), k=10):
    """Missing content and missing IDs use the explicit non-personalized prior."""
    popular = topk(np.asarray(pop, float), k, exclude)
    content = (
        []
        if text_scores is None
        else positive_topk(
            np.where(np.isfinite(text_scores), text_scores, 0.0), k, exclude
        )
    )
    hits = list(dict.fromkeys([*content, *popular]))[:k]
    require(len(hits) > 0, "No eligible catalog")
    return [
        (
            int(i),
            "metadata" if i in content else "popularity",
            float(
                text_scores[i] if text_scores is not None and i in content else pop[i]
            ),
        )
        for i in hits
    ]


class ColdRouter:
    def __init__(self, service):
        self.pop = service.c.popularity
        self.vectorizer = TfidfVectorizer(dtype=np.float32, ngram_range=(1, 2))
        self.index = self.vectorizer.fit_transform(texts()).tocsc()

    def route(self, description="", exclude=()):
        q = self.vectorizer.transform([description or ""])
        scores = (q @ self.index.T).toarray().ravel() if q.nnz else None
        return rescue(self.pop, scores, exclude)


class Demo:
    def __init__(self, service, live=False, graph_root=None):
        self.s = service
        self.cascade = load_cascade(service, include_tree=False)
        self.logistic = None
        self.documents = texts()
        require(len(self.documents) == service.n, "Catalog size")
        self.index = {song: i for i, song in enumerate(service.c.songs)}
        self.backward = service.c.edges.T.tocsr()
        self.lock = threading.Lock()
        self.scope = None
        if graph_root:
            self.scope = benchmark_scope(Path(graph_root))
        self.clients = []
        self.last_search = None
        if live:
            kwargs = {}
            if graph_root and "PB_SEARCH_RUN" in os.environ:
                kwargs["search_run"] = os.environ["PB_SEARCH_RUN"]
            self.clients = [Search("warm", cloud=True, **kwargs) for _ in range(2)]
            for client in self.clients:
                require(
                    client.index == os.getenv("PB_SEARCH_BENCHMARK"),
                    "Expected warm read scope",
                )
                client.version()
                client.inspect(service.n)

    def graph(self, a, d):
        if self.scope:
            channels = []
            for i, reverse, matrix in (
                (a, False, self.s.c.edges),
                (d, True, self.backward),
            ):
                remote = neighbours(gremlin, self.scope, f"pb1:t:{i:06d}", reverse)
                row = matrix.getrow(i)
                expected = sorted(
                    zip(row.indices, row.data, strict=True),
                    key=lambda x: (-x[1], x[0]),
                )
                require(
                    remote == expected
                    and all(type(w) in (int, float) for _, w in remote),
                    "Neptune snapshot mismatch",
                )
                channels.append([x for x, _ in remote if x not in (a, d)])
            return channels
        return [
            transitions(m, x, (a, d))
            for m, x in ((self.s.c.edges, a), (self.backward, d))
        ]

    def remote(self, a, d, *, reuse, parallel):
        """Called under the demo lock. Cache only validated search IDs, never slates."""
        key = (self.clients[0].index, a, d)
        if reuse and self.last_search:
            previous, expires, rows = self.last_search
            if previous == key and perf_counter() < expires:
                return rows, []
        self.last_search = None
        excluded = [self.s.c.songs[i] for i in (a, d)]
        q = queries(self.s, a, d)

        def fetch(j):
            x, y = ((a, d), (d, a))[j]
            results = []
            for body in (
                lexical(
                    [(self.documents[x], 2), (self.documents[y], 1)],
                    "A",
                    DEPTH,
                    excluded,
                ),
                vector(q[j], DEPTH, excluded),
            ):
                keys, timing = self.clients[j].search(body)
                results.append(([self.index[k] for k in keys], timing))
            return results

        if parallel:
            with ThreadPoolExecutor(2) as workers:
                responses = list(workers.map(fetch, (0, 1)))
        else:
            responses = [fetch(0), fetch(1)]
        rows = [[ids for ids, _ in group] for group in responses]
        timings = [[t for _, t in group] for group in responses]
        require(
            all(not {a, d}.intersection(ids) for pair in rows for ids in pair),
            "Unexpected endpoint in search",
        )
        if reuse and all(len(pair[1]) == DEPTH for pair in rows):
            self.last_search = (key, perf_counter() + 30, rows)
        return rows, timings

    def request(self, a, d, policy="mmr", *, reuse=False, parallel=True, compact=True):
        start = perf_counter()
        require(
            policy in ("mmr", "capped", "debias_mmr", "blend", "switch", "logistic_mmr")
            and 0 <= a < self.s.n
            and 0 <= d < self.s.n
            and a != d,
            "Invalid request",
        )
        with self.lock, threadpool_limits(limits=1):
            graph_start = perf_counter()
            graph = self.graph(a, d)
            graph_end = perf_counter()
            traces = []
            prior_scores = None
            if self.clients:
                rows, traces = self.remote(a, d, reuse=reuse, parallel=parallel)
                channels = [[*pair, graph[j]] for j, pair in enumerate(rows)]
                names = ("BM25", "HNSW", "NEXT_TRACK")
            else:
                prior_scores = self.s.snapshot.scores(a, d)
                channels = [
                    [topk(score, DEPTH, (a, d)), graph[j]]
                    for j, score in enumerate(prior_scores)
                ]
                names = ("Exact MLP", "NEXT_TRACK")
            fusion_start = perf_counter()
            if self.clients:
                # The remote queries filter both endpoints. Check that contract
                # before using candidate-only RRF so a bad response fails closed.
                require(
                    all(
                        not {a, d}.intersection(row)
                        for group in channels
                        for row in group
                    ),
                    "Unexpected endpoint in channel",
                )
                pools = [compact_fuse(group) for group in channels]
            else:
                pools = [fuse(c, self.s.n, 100, (a, d)) for c in channels]
            require(all(len(p) == 100 for p in pools), "Candidates underfilled")
            retrieval = perf_counter()
            sig, neural, _ = self.cascade.signals(
                a, d, pools, compact=compact, neural=prior_scores if compact else None
            )
            features_done = perf_counter()
            choice = {"debias_mmr": "debias", "switch": "switch"}.get(policy, "blend")
            if policy == "logistic_mmr":
                from models.sprint_calibration import TARGET, features, predict

                if self.logistic is None:
                    proof = json.loads(EVIDENCE.read_text())["calibrated"]
                    require(
                        file_hash(TARGET / "model.json") == proof["model_hash"],
                        "Ranker digest",
                    )
                    self.logistic = json.loads((TARGET / "model.json").read_text())
                x = features(self.s, self.cascade.factors, a, d, pools, neural)
                logits = predict(self.logistic, x)
                require(np.isfinite(logits).all(), "Logistic scores")
                choice = "logistic"
                for slot in (0, 1):
                    sig[slot][0][choice] = logits[slot]
            ordered = [
                p[np.argsort(-row[0][choice], kind="stable")]
                for row, p in zip(sig, pools)
            ]
            pairs = order_pairs(ordered)
            scored = perf_counter()
            if policy in ("mmr", "capped", "debias_mmr", "logistic_mmr"):
                pairs = artist_mmr(pairs, self.cascade.artists, 0.25)
            relaxed = 0
            if policy == "capped":
                from reranking.sprint import cap

                pairs, relaxed = cap(pairs, self.cascade.artists)
            require(len(pairs) >= 5, "No full slate")
            slate = []
            for b, c in pairs[:5]:
                path = [a, int(b), int(c), d]
                require(len(set(path)) == 4, "Repeated song")
                details = []
                for j, i in enumerate(path[1:3]):
                    idx = list(pools[j]).index(i)
                    evidence = {
                        name: list(row).index(i) + 1
                        for name, row in zip(names, channels[j])
                        if i in row
                    }
                    details.append(
                        {
                            "rank": idx + 1,
                            "routes": evidence,
                            "score": float(sig[j][0][choice][idx]),
                            "parts": sig[j][1][:, idx].tolist()
                            if choice == "blend"
                            else None,
                        }
                    )
                counts = [
                    int(self.s.c.edges[x, y]) for x, y in itertools.pairwise(path)
                ]
                slate.append({"path": path, "counts": counts, "evidence": details})
            end = perf_counter()
            return {
                "slate": slate,
                "policy": policy,
                "backfills": relaxed,
                "switch_fallbacks": sum(not row[2] for row in sig)
                if choice == "switch"
                else 0,
                "search": "OpenSearch" if self.clients else "local exact",
                "graph": "Neptune" if self.scope else "training snapshot",
                "queue_and_setup_ms": (graph_start - start) * 1000,
                "graph_ms": (graph_end - graph_start) * 1000,
                "search_and_encoding_ms": (fusion_start - graph_end) * 1000,
                "fusion_ms": (retrieval - fusion_start) * 1000,
                "retrieval_ms": (retrieval - start) * 1000,
                "cache_hit": bool(self.clients and not traces),
                "search_trace": traces,
                "feature_ms": (features_done - retrieval) * 1000,
                "ranking_ms": (scored - features_done) * 1000,
                "scoring_ms": (scored - retrieval) * 1000,
                "display_ms": (end - scored) * 1000,
                "total_ms": (end - start) * 1000,
            }
