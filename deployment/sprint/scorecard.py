"""Matched-pool development replay of measured live channels. Labels stay local."""

import hashlib
import json
import resource
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG, REPLAY, frozen_service
from deployment.day11.tournament import (
    compare,
    fidelity,
    percentiles,
    summarize,
    transitions,
)
from deployment.sprint.collect import DEPTH, ROUTES, development
from deployment.sprint.graph_probe import digest_plan, local_plan
from evaluation.charter_metrics import (
    exposure_summary,
    gini,
    query_metrics,
    slot_metrics,
)
from mlops.bundle import require
from models.sprint_bpr import ROOT
from reranking.sprint import Cascade
from retrieval.modalities import fuse
from retrieval.offline import topk

BASE = Path("artifacts/day11/sprint")
COMBOS = (("A", "ann"), ("A", "graph"), ("ann", "graph"), ("A", "ann", "graph"))


def read(p):
    return json.loads(p.read_text())


def ledger(root, cohort, n):
    data = root / "search.private"
    proof = read(root / "done.json")
    require(
        file_hash(data) == proof["hash"]
        and proof["cohort"] == read(REPLAY)["panel_sha256"],
        "Search provenance",
    )
    items = {}
    times = defaultdict(lambda: defaultdict(list))
    with data.open() as f:
        for line in f:
            r = json.loads(line)
            i, j, k = r["i"], r["slot"], r["key"]
            require(
                0 <= i < len(cohort)
                and j in (0, 1)
                and k in ROUTES
                and (i, j, k) not in items,
                "Request key",
            )
            a, _, _, d = cohort[i]
            row = r["items"]
            require(
                len(row) == len(set(row)) <= DEPTH
                and not {a, d}.intersection(row)
                and all(type(x) == int and 0 <= x < n for x in row),
                "Invalid candidates",
            )
            items[i, j, k] = np.asarray(row, dtype=int)
            for field in ("client_ms", "server_ms", "client_minus_server_ms"):
                require(
                    np.isfinite(r[field])
                    and (r[field] >= 0 or field == "client_minus_server_ms"),
                    "Timing",
                )
                times[k][field].append(r[field])
    require(
        len(items) == proof["requests"] == len(cohort) * 2 * len(ROUTES),
        "Incomplete ledger",
    )
    return items, times, proof


def load_cascade(service, *, include_tree=True):
    bpr = read(ROOT / "meta.json")
    require(
        bpr["catalog"] == file_hash(CATALOG)
        and bpr["hash"] == file_hash(ROOT / "items.npy"),
        "BPR inputs",
    )
    factors = np.load(ROOT / "items.npy", allow_pickle=False)
    require(
        factors.shape == (service.n, 32)
        and int(np.isfinite(factors).all(axis=1).sum()) == bpr["supported"],
        "BPR alignment",
    )
    if not include_tree:
        return Cascade(service, factors)
    model = Path("data/processed/pair_ranker_robustness_v1_mps/hgb_natural.joblib")
    origin = read(
        Path("experiments/results/pair_ranker_robustness_v1_mps/run_metadata.json")
    )
    require(
        file_hash(model) == origin["artifact_hashes"]["hgb_natural"]
        and origin["panel_sha256"] == read(REPLAY)["panel_sha256"]
        and origin["catalog_sha256"] == file_hash(CATALOG),
        "Ranker provenance",
    )
    return Cascade(service, factors, joblib.load(model))


def paired(values):
    rng = np.random.default_rng(42)
    arr = np.asarray(values)
    dist = arr[rng.integers(len(arr), size=(2000, len(arr)))].mean(axis=1)
    return {
        "mean": float(arr.mean()),
        "ci95": np.percentile(dist, [2.5, 97.5]).tolist(),
    }


def summary(records, exposure, artists, times):
    out = {}
    for name, rows in records.items():
        r = {k: float(np.mean([x[k] for x in rows])) for k in rows[0]}
        for key in ("precision10", "ndcg10", "artist_ild5"):
            r[key + "_interval"] = paired([x[key] for x in rows])
            r[key + "_difference"] = paired(
                [
                    x[key] - ref[key]
                    for x, ref in zip(rows, records["stage1"], strict=True)
                ]
            )
        for key in ("raw_precision_delta", "raw_ndcg_delta"):
            r[key + "_paired"] = paired([x[key] for x in rows])
        r.update(exposure_summary(exposure[name], artists))
        r.update(
            first_ms=times[name][0],
            warm_ms=percentiles(times[name][1:]),
            track_gini=gini([exposure[name][i] for i in range(len(artists))]),
            tail10=sum(x for i, x in exposure[name].items() if i >= 10000)
            / sum(exposure[name].values()),
        )
        out[name] = r
    return out


def replay(search, graph):
    start = perf_counter()
    s = frozen_service()
    cohort = development(s)
    labels = np.array(cohort)[:, 1:3]
    items, remote, proof = ledger(search, cohort, s.n)
    cascade = load_cascade(s)
    matrices = (s.c.edges, s.c.edges.T.tocsr())
    plan = digest_plan(list(local_plan(s, cohort)))
    if graph:
        g = read(graph)
        require(
            g["matched"] == len(g["request_ms"]) == 900 and g["plan"] == plan,
            "Graph alignment",
        )
        remote["graph"]["client_ms"] = g["request_ms"]
    ranks = defaultdict(list)
    times = defaultdict(list)
    pools = defaultdict(list)
    exposure = defaultdict(Counter)
    score_ms = defaultdict(list)
    records = defaultdict(list)
    fingerprint = hashlib.sha256()
    switches = relaxed = 0
    for i, (a, b, c, d) in enumerate(cohort):
        ex = (a, d)
        channels = {k: [items[i, j, k] for j in (0, 1)] for k in ROUTES}
        t = perf_counter()
        channels["graph"] = [transitions(m, x, ex) for m, x in zip(matrices, ex)]
        graph_ms = 1000 * (perf_counter() - t)
        ranks["exact"].append([topk(row, 500, ex) for row in s.snapshot.scores(a, d)])
        for key, rows in channels.items():
            pools[key].append([r[:500] for r in rows])
            times[key].append(
                graph_ms
                if key == "graph" and not graph
                else sum(remote[key]["client_ms"][2 * i : 2 * i + 2])
            )
        for group in COMBOS:
            key = "+".join(group)
            t = perf_counter()
            rows = [
                fuse([channels[ch][j] for ch in group], s.n, 500, ex) for j in (0, 1)
            ]
            times[key].append(1000 * (perf_counter() - t))
            pools[key].append(rows)
        selected = [row[:100] for row in rows]
        raw = [slot_metrics(y, row[:10].tolist()) for y, row in zip((b, c), selected)]
        for row in selected:
            fingerprint.update(row.astype("<i4").tobytes())
        order, latencies, signals, relax = cascade.run(a, d, selected)
        switches += sum(not x[2] for x in signals)
        relaxed += relax
        for k, v in latencies.items():
            score_ms[k].append(v)
        for name, pairs in order.items():
            m, ids = query_metrics(
                (b, c), selected, pairs, cascade.artists, s.c.popularity
            )
            require(
                len(ids) == 20
                and np.all(pairs[:, 0] != pairs[:, 1])
                and all(set(pairs[:, j]) == set(selected[j]) for j in (0, 1)),
                "Pool changed",
            )
            m.update(
                raw_precision_delta=m["slot_hit10"] / 10
                - sum(x["hit"] for x in raw) / 20,
                raw_ndcg_delta=m["ndcg10"] - sum(x["ndcg"] for x in raw) / 2,
            )
            m.update(precision10=m["slot_hit10"] / 10, map10=m["mrr10"])
            records[name].append(m)
            exposure[name].update(ids)
    retrieval = {k: summarize(v, labels, s.n, times[k]) for k, v in pools.items()}
    comparison = compare({k: pools[k] for k in ("A", "ann", "graph")}, labels)
    detail = {
        k: {
            f: {
                "first": v[0],
                "warm": percentiles(v[1:]),
                "under20": sum(t < 20 for t in v),
            }
            for f, v in fields.items()
        }
        for k, fields in remote.items()
    }
    return {
        "created": datetime.now(UTC).isoformat(),
        "code": {
            p.name: file_hash(p)
            for p in [
                Path(__file__),
                Path("reranking/sprint.py"),
                Path("models/sprint_bpr.py"),
            ]
        },
        "search": proof,
        "graph_plan": plan,
        "graph_parity": bool(graph),
        "pools_sha256": fingerprint.hexdigest(),
        "bpr": read(ROOT / "meta.json"),
        "channels": detail,
        "retrieval": retrieval,
        "overlap": comparison,
        "ann_fidelity": fidelity(ranks["exact"], pools["ann"]),
        "ranking": summary(records, exposure, cascade.artists, score_ms),
        "feature_ms": percentiles(score_ms["feature_lookup"][1:]),
        "switch_fallbacks": switches,
        "cap_backfills": relaxed,
        "elapsed_s": perf_counter() - start,
        "peak_rss_mac_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("search", type=Path)
    parser.add_argument("--graph", type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        report = replay(args.search, args.graph)
    path = BASE / datetime.now(UTC).strftime("cascade-%Y%m%dT%H%M%S%fZ.json")
    with path.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    print(path)
