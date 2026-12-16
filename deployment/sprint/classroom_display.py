"""EXP-111. Reconcile archived CPU displays without running inference or live services."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

from scipy.sparse import load_npz

from data_pipeline.aotm import file_hash, playlists, windows
from deployment.day11.audit import ARCHIVE, CATALOG, DEFAULT_BUNDLE, FREEZE, FREEZE_SHA
from deployment.day11.tournament import transitions
from deployment.quality import cohorts, curator_audit, visibility
from deployment.sprint import archive_trace as trace
from deployment.sprint.install_probe import check_paths
from deployment.sprint.scorecard import read
from evaluation.charter_metrics import artist_ild, slot_metrics
from experiments.cohort_design import select_panels
from mlops.bundle import require, verify
from reranking.sprint import cap
from retrieval.release_policy import artist_mmr, order_pairs

SEALED = "f01068dd349e793d9a60ffe20c94697c9ce2f3fdb086bcee265a88ef093c27f2"
METHODS = ("stage1", *trace.POLICIES)
CHANNELS = ("BM25", "HNSW", "NEXT_TRACK")


def archive():
    require(file_hash(trace.PRIVATE) == SEALED, "Private display archive changed")
    result = read(trace.PRIVATE)
    require(result["bindings"] == trace.bindings(), "Capture source drift")
    return result


def panel():
    """Reconstruct only the original head queries. Keep names and source IDs in memory."""
    require(file_hash(FREEZE) == FREEZE_SHA, "Release drift")
    frozen = read(FREEZE)
    manifest = verify(DEFAULT_BUNDLE, frozen["bundle_manifest_sha256"])
    start, stop = manifest["training_cutoff"], frozen["test_start"]
    require(
        file_hash(ARCHIVE) == frozen["source_sha256"]
        and file_hash(CATALOG) == frozen["catalog_sha256"]
        and start < stop,
        "Catalog or source drift",
    )
    with CATALOG.open(newline="") as stream:
        songs, strict, artists = zip(
            *(
                (
                    r["song_id"],
                    r["artist_id"],
                    r["fallback_artist"].strip().casefold() or "unknown",
                )
                for r in csv.DictReader(stream)
            )
        )
    index = {song: i for i, song in enumerate(songs)}
    require(len(index) == len(songs) == 85051, "Invalid catalog")
    seen, records, authors = set(), [], {}
    for row in playlists(ARCHIVE):
        ts = row["timestamp"]
        if not ts or ts >= stop:
            continue
        if ts < start:
            for segment in row["filtered_lists"]:
                seen.update(windows(segment))
            continue
        source = row["mix_id"]
        require(source and source not in authors, "Validation source drift")
        name = (row.get("user") or {}).get("name")
        authors[source] = ("name", name) if name else ("source", source)
        records.append((ts, source, row["filtered_lists"]))
    chosen = select_panels(records, seen, index, limit=0)[0]
    require(
        len(records) == 15201
        and len(chosen) == len({s for s, _ in chosen}) == 450
        and cohorts.digest([q for _, q in chosen])
        == read(trace.host.EVIDENCE)["replay"]["search"]["cohort"],
        "Day 12 development cohort changed",
    )
    cases = [
        (q, authors[s], curator_audit.both_different(q, strict)) for s, q in chosen
    ]
    return cases, artists, load_npz(DEFAULT_BUNDLE / "edges.npz").tocsr()


def channels(items, matrices, i, a, d):
    return [
        {
            name: {int(x): rank for rank, x in enumerate(row, 1)}
            for name, row in zip(
                CHANNELS,
                (
                    items[i, j, "A"],
                    items[i, j, "ann"],
                    transitions(matrices[j], anchor, (a, d)),
                ),
                strict=True,
            )
        }
        for j, anchor in enumerate((a, d))
    ]


def check_explanation(evidence, item, pool, ranks, logistic):
    routes = {name: row[item] for name, row in ranks.items() if item in row}
    score = evidence["score"]
    require(
        routes
        and evidence["routes"] == routes
        and evidence["rank"] == pool.index(item) + 1
        and math.isfinite(score)
        and 0 <= score <= 1 + 1e-12,
        "Invalid source, rank or score",
    )
    parts = evidence["parts"]
    if logistic:
        require(parts is None, "Unexpected logistic decomposition")
    else:
        require(
            len(parts) == 5
            and all(math.isfinite(x) and x >= 0 for x in parts)
            and math.isclose(sum(parts), score, abs_tol=1e-12, rel_tol=0),
            "Invalid blend explanation",
        )


def reconcile(record, q, ranks, artists, edges):
    """Recreate the deterministic decoder, using only sealed orders, never new scores."""
    a, _, _, d = q
    pools = record["pools"]
    require(record["endpoints"] == [a, d], "Endpoint mismatch")
    for pool, sources in zip(pools, ranks, strict=True):
        weights = Counter()
        for channel in sources.values():
            for item, rank in channel.items():
                weights[item] += 1 / (60 + rank)
        expected = sorted(weights, key=lambda x: (-weights[x], x))[:100]
        require(expected == pool and len(pool) == 100, "RRF order mismatch")
    decoded = {"stage1": order_pairs(pools)}
    for name in trace.POLICIES:
        data = record[name]
        ordered = data["ordered"]
        require(
            all(
                sorted(before) == sorted(after)
                for before, after in zip(pools, ordered, strict=True)
            ),
            "Policy input mismatch",
        )
        if name in ("mmr", "capped"):
            require(ordered == record["blend"]["ordered"], "Blend mismatch")
        else:
            decoded[name] = order_pairs(ordered)
    decoded["mmr"] = artist_mmr(decoded["blend"], artists, 0.25)
    decoded["capped"], relaxed = cap(decoded["mmr"], artists)
    decoded["logistic_mmr"] = artist_mmr(decoded["logistic_mmr"], artists, 0.25)
    for name in trace.POLICIES:
        data = record[name]
        paths = data["slate"]
        check_paths(paths, a, d, edges)
        require(
            decoded[name][:5].tolist() == [p["path"][1:3] for p in paths]
            and data["backfills"] == (relaxed if name == "capped" else 0),
            "Serving display mismatch",
        )
        for path in paths:
            for j, ev in enumerate(path["evidence"]):
                check_explanation(
                    ev, path["path"][j + 1], pools[j], ranks[j], name == "logistic_mmr"
                )
    return decoded


def retrieval(q, ranks, pools):
    metrics = Counter()
    for target, sources, pool in zip(q[1:3], ranks, pools, strict=True):
        ann = sources["HNSW"].get(target, 1001) <= 100
        union = any(target in row for row in sources.values())
        kept = target in pool
        metrics.update(
            known=int(target >= 0),
            union=int(union),
            ann100=int(ann),
            kept100=int(kept),
            lost_ann=int(ann and not kept),
            gained_ann=int(kept and not ann),
            raw10=int(target in pool[:10]),
        )
    for field in ("known", "union", "ann100", "kept100", "raw10"):
        metrics[field + "_joint"] = int(metrics[field] == 2)
    return metrics


def distinct(column):
    seen = {}
    for item in column:
        seen[int(item)] = None
        if len(seen) == 10:
            return list(seen)
    raise ValueError("Underfilled slot ranking")


def observe(q, pairs, artists, edges):
    shown = pairs[:5].ravel().tolist()
    counts: dict = dict(
        visibility.visible(q, shown),
        hits10=0,
        ndcg10=0.0,
        middle_observed=0,
        all_observed=0,
        none_observed=0,
    )
    counts["distinct"] = len(set(shown))
    counts["artist_ild"] = artist_ild(pairs[:5], artists)
    counts["shortlist"] = int(list(q[1:3]) in pairs[:100].tolist())
    for j, target in enumerate(q[1:3]):
        metrics = slot_metrics(target, distinct(pairs[:, j]))
        counts["hits10"] += int(metrics["hit"])
        counts["ndcg10"] += float(metrics["ndcg"]) / 2
    require(
        counts["positions"] <= counts["hits10"]
        and counts["exact"] <= counts["shortlist"],
        "Invalid ceiling",
    )
    for b, c in pairs[:5]:
        links = [edges[q[0], b], edges[b, c], edges[c, q[3]]]
        counts["middle_observed"] += int(links[1] > 0)
        counts["all_observed"] += int(all(links))
        counts["none_observed"] += int(not any(links))
    return counts


def total(rows):
    result = Counter()
    for row in rows:
        result.update(row)
    return dict(result)


def summarize(rows):
    keys = [k for k, _ in rows]
    n = len(rows)
    summary: dict = {
        "playlists": n,
        "clusters": len(set(keys)),
        "retrieval": total(r["retrieval"] for _, r in rows),
    }
    for name in METHODS:
        row = total(r[name] for _, r in rows)
        for metric in ("artist_ild", "ndcg10", "distinct"):
            row[metric] /= n
        summary[name] = row
    summary["contrasts"] = {
        name + "_minus_" + baseline: visibility.contrast(
            keys, [r[name]["by_5"] - r[baseline]["by_5"] for _, r in rows]
        )
        for name, baseline in (
            ("mmr", "stage1"),
            ("blend", "stage1"),
            ("mmr", "blend"),
            ("capped", "mmr"),
            ("logistic_mmr", "stage1"),
        )
    }
    return summary


def check_metrics(group, history):
    result = group["retrieval"]
    old = history["replay"]["retrieval"]
    fusion = old["A+ann+graph"]
    require(
        group["playlists"] == 450
        and result["known"] == 900 - fusion["cold_positions"]
        and result["kept100"] == fusion["100"]["hits"]
        and result["kept100_joint"] == fusion["100"]["joint_hits"]
        and result["raw10"] == fusion["10"]["hits"]
        and result["ann100"] == old["ann"]["100"]["hits"]
        and result["ann100_joint"] == old["ann"]["100"]["joint_hits"]
        and result["kept100"]
        == result["ann100"] + result["gained_ann"] - result["lost_ann"],
        "Classroom retrieval mismatch",
    )
    for method in METHODS:
        actual = group[method]
        original = history["calibrated" if method == "logistic_mmr" else "replay"][
            "ranking"
        ][method]
        require(
            actual["hits10"] == round(900 * original["slot_hit10"])
            and actual["exact"] == round(450 * original["exact5"])
            and all(
                math.isclose(actual[new], original[old_key], abs_tol=1e-12, rel_tol=0)
                for new, old_key in (
                    ("ndcg10", "ndcg10"),
                    ("artist_ild", "artist_ild5"),
                    ("distinct", "displayed_distinct_tracks"),
                )
            ),
            "Archived ranking mismatch for " + method,
        )


def reduce():
    saved = archive()
    cases, artists, edges = panel()
    endpoints, items, history = trace.inputs(edges)
    trace.verify_pools(saved["rows"], history)
    matrices = edges, edges.T.tocsr()
    all_cases, different = [], []
    for i, ((q, key, cross), record, endpoint) in enumerate(
        zip(cases, saved["rows"], endpoints, strict=True)
    ):
        a, _, _, d = q
        require(endpoint == (a, None, None, d), "Panel and graph plan mismatch")
        ranks = channels(items, matrices, i, a, d)
        orders = reconcile(record, q, ranks, artists, edges)
        row = {
            name: observe(q, pairs, artists, edges) for name, pairs in orders.items()
        }
        row["retrieval"] = retrieval(q, ranks, record["pools"])
        all_cases.append((key, row))
        if cross:
            different.append((key, row))
    result = summarize(all_cases)
    check_metrics(result, history)
    require(
        sum(r["capped"]["backfills"] for r in saved["rows"])
        == history["replay"]["cap_backfills"],
        "Backfill count changed",
    )
    return {
        "source": file_hash(Path(__file__)),
        "trace": SEALED,
        "bindings": saved["bindings"],
        "pools_sha256": trace.pool_hash(saved["rows"]),
        "audit": {k: saved[k] for k in ("finished", "seconds", "peak_rss_bytes")},
        "requests": len(all_cases) * len(trace.POLICIES),
        "explanations": len(all_cases) * len(trace.POLICIES) * 10,
        "seed": 42,
        "draws": 2000,
        "all": result,
        "both_different": summarize(different),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not trace.REPORT.exists(), "Preserve the saved display report")
        result = reduce()
        payload = json.dumps(result, indent=2, allow_nan=False)
        with trace.REPORT.open("x") as f:
            print(payload, file=f)
    else:
        result = read(trace.REPORT)
        require(result == reduce(), "Display report drift")
    print("Verified 450 development displays per policy. Offline archive only.")
    for label in ("all", "both_different"):
        group = result[label]
        print(label, group["playlists"], "playlists", group["retrieval"])
        for method in METHODS:
            print(method, group[method]["by_5"], "with a visible match")
        print("MMR vs pair decoder", group["contrasts"]["mmr_minus_stage1"])


if __name__ == "__main__":
    main()
