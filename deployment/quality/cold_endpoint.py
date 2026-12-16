"""EXP-102. Development bridge recovery from endpoints unseen at the prefix cutoff."""

import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash, playlists, windows
from deployment.day11.audit import ARCHIVE, CATALOG, DEFAULT_BUNDLE, FREEZE, FREEZE_SHA
from deployment.day11.tournament import percentiles
from deployment.quality import cohorts
from deployment.quality.conditional_report import ratio
from deployment.quality.report import METRICS, OUT
from deployment.sprint import cold_bridge as bridge
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary, query_metrics
from mlops.bundle import require
from models.sprint_calibration import prefix
from retrieval.release_policy import artist_mmr, order_pairs

ROOT = Path("artifacts/quality/exp102")
REPORT = OUT / "cold_endpoint.json"
LEDGER = ROOT / "cold.private"
PROTOCOL = Path("docs/cold_endpoint_protocol.md")
CODES = ROOT / "artists.private"


def choose(records, seen, index, excluded, start, stop):
    rng = np.random.default_rng(42)
    result = []
    for ts, source, segments in sorted(records):
        require(ts < stop, "Outside training")
        eligible = []
        for segment in segments:
            for window in windows(segment):
                if window in seen:
                    continue
                seen.add(window)
                if window[0] not in index or window[3] not in index:
                    eligible.append(window)
        if eligible and ts >= start and source not in excluded:
            result.append((source, eligible[rng.integers(len(eligible))]))
    return result


def panel(service, split):
    before = set()
    later = []
    sources = set()
    prefix_sources = set()
    cut = split["prefix_end"]
    stop = split["stop"]
    require(cut < split["holdout_start"] < stop, "Invalid time limits")
    index = {s: i for i, s in enumerate(service.c.songs)}
    for row in playlists(ARCHIVE):
        ts = row.get("timestamp")
        if not ts or ts >= stop:
            continue
        source = row["mix_id"]
        require(source and source not in sources, "Invalid source")
        sources.add(source)
        if ts < cut:
            prefix_sources.add(source)
            for segment in row["filtered_lists"]:
                before.update(windows(segment))
        else:
            later.append((ts, source, row["filtered_lists"]))
    old, n = cohorts.sample(later, before.copy(), index, set(), None)
    excluded = {m for m, _ in old}
    require(
        len(prefix_sources) == split["rows"]
        and len(excluded) == n == 5285
        and cohorts.digest([q for _, q in old])
        == json.loads((OUT / "evidence.json").read_text())["fit"]["sha256"],
        "Training source drift",
    )
    cases = choose(later, before, index, excluded, split["holdout_start"], stop)
    ids = {s for s, _ in cases}
    require(
        len(cases) == len(ids) > 0 and not ids.intersection(prefix_sources | excluded),
        "Source leakage",
    )
    return index, cases


def observe(engine, index, metadata, query, i):
    a, b, c, d = query

    def anchor(song):
        return (
            bridge.Endpoint(warm=index[song])
            if song in index
            else bridge.unseen(song, metadata)
        )

    endpoints = (anchor(a), anchor(d))
    cold = [p.warm is None for p in endpoints]
    targets = (index.get(b, -1), index.get(c, -1))
    require(len(set(query)) == 4 and any(cold), "Invalid cold case")
    row: dict = {
        "key": cohorts.digest(query),
        "cold": cold,
        "available": [t >= 0 for t in targets],
        "without_text": sum(p.warm is None and not p.text for p in endpoints),
        "with_tags": sum(
            p.warm is None and engine.tag_query(p.tags).nnz > 0 for p in endpoints
        ),
    }
    policies = bridge.POLICIES
    offset = i % len(policies)
    for name in policies[offset:] + policies[:offset]:
        start = perf_counter()
        pools, channels = engine.retrieve(*endpoints, name)
        pairs = artist_mmr(order_pairs(pools), engine.artists, 0.25)
        ms = (perf_counter() - start) * 1000
        stats, ids = query_metrics(
            targets, pools, pairs, engine.artists, engine.service.c.popularity
        )
        require(
            len(ids) == 20
            and len(set(map(tuple, pairs[:5]))) == 5
            and np.all(pairs[:5, 0] != pairs[:5, 1]),
            "Underfilled output",
        )
        row[name] = {
            **stats,
            "ids": ids,
            "precision10": stats["slot_hit10"] / 10,
            "tail10": sum(i >= 10000 for i in ids) / 20,
            "ms": ms,
            "hit": [int(t in p) for t, p in zip(targets, pools, strict=True)],
            "backfill": sum(len(c.get("Popularity", ())) for c in channels),
        }
    if all(cold):
        require(
            row["popular"]["ids"] == row["known"]["ids"],
            "Unknown endpoint contributed history",
        )
    return row


def compare(rows, artists):
    n = len(rows)
    result = {
        "playlists": n,
        "positions": 2 * n,
        "available": sum(sum(r["available"]) for r in rows),
        "available_joint": sum(all(r["available"]) for r in rows),
        "cold_inputs": sum(sum(r["cold"]) for r in rows),
        "without_text": sum(r["without_text"] for r in rows),
        "with_tags": sum(r["with_tags"] for r in rows),
    }
    cold = np.array([r["cold"] for r in rows])
    for name in bridge.POLICIES:
        records = [r[name] for r in rows]
        hits = np.array([r["hit"] for r in records])
        require(
            hits.shape == (n, 2)
            and np.all(hits <= np.array([r["available"] for r in rows]))
            and all(
                2 * r["recall"] == sum(r["hit"]) == r["known_hits"]
                and all(r["hit"]) == r["joint"]
                and r["displayed_pairs"] == 5
                and np.isfinite(r["ms"])
                and r["ms"] > 0
                for r in records
            ),
            "Invalid results",
        )
        result[name] = {
            **{k: float(np.mean([r[k] for r in records])) for k in METRICS},
            **exposure_summary(Counter(i for r in records for i in r["ids"]), artists),
            "hits": int(hits.sum()),
            "joint_hits": int(hits.all(axis=1).sum()),
            "near_cold": int(hits[cold].sum()),
            "near_warm": int(hits[~cold].sum()),
            "exact": int(sum(r["exact5"] for r in records)),
            "complete_slates": sum(r["displayed_pairs"] == 5 for r in records),
            "backfilled_slots": sum(r["backfill"] for r in records),
            "ms": percentiles([r["ms"] for r in records]),
        }
    for new, base in (("full", "known"), ("full", "text"), ("text", "known")):
        diffs = np.array([r[new]["hit"] for r in rows]) - np.array(
            [r[base]["hit"] for r in rows]
        )
        effect = {
            k: paired([r[new][k] - r[base][k] for r in rows])
            for k in ("recall", "joint", "precision10", "ndcg10", "exact5")
        }
        effect["gained"] = int((diffs > 0).sum())
        effect["displaced"] = int((diffs < 0).sum())
        if new == "full" and base == "known":
            draws = np.random.default_rng(42).integers(n, size=(2000, n))
            effect["near_cold"] = ratio(
                (diffs * cold).sum(axis=1), cold.sum(axis=1), draws
            )
        result[new + "_minus_" + base] = effect
    return result


def binding():
    return {
        "source": file_hash(__file__),
        "bridge": file_hash(bridge.__file__),
        "protocol": file_hash(PROTOCOL),
        "split": file_hash(OUT / "context.json"),
        "catalog": file_hash(CATALOG),
        "archive": file_hash(ARCHIVE),
        "artist_codes": file_hash(CODES),
        "sampler": file_hash(cohorts.__file__),
        "ratios": file_hash(Path(__file__).with_name("conditional_report.py")),
        "fusion": file_hash("deployment/sprint/fusion.py"),
        "calibration_prefix": file_hash("models/sprint_calibration.py"),
    }


def reduce():
    with LEDGER.open() as f:
        header = json.loads(next(f))
        rows = [json.loads(line) for line in f]
    require(
        header["hashes"] == binding()
        and header["n"] == len(rows)
        and header["queries"] == cohorts.digest([r["key"] for r in rows])
        and len(rows) == len({r["key"] for r in rows}),
        "Ledger drift",
    )
    with CODES.open("rb") as f:
        artists = np.load(f, allow_pickle=False)
    all_rows = compare(rows, artists)
    delta = all_rows["full_minus_known"]
    return {
        **header,
        "ledger": file_hash(LEDGER),
        "overall": all_rows,
        "one": compare([r for r in rows if sum(r["cold"]) == 1], artists),
        "both": compare([r for r in rows if all(r["cold"])], artists),
        "follow_up": delta["recall"]["ci95"][0] > 0
        and delta["recall"]["mean"] >= 0.01
        and min(delta[k]["mean"] for k in ("joint", "ndcg10")) >= 0,
    }


def score():
    split = json.loads((OUT / "context.json").read_text())["fit"]["config"]
    reference = json.loads(FREEZE.read_text())
    require(
        file_hash(FREEZE) == FREEZE_SHA
        and file_hash(ARCHIVE) == reference["source_sha256"]
        and file_hash(CATALOG) == reference["catalog_sha256"]
        and file_hash(DEFAULT_BUNDLE / "manifest.json")
        == reference["bundle_manifest_sha256"]
        and split["stop"]
        == json.loads((DEFAULT_BUNDLE / "manifest.json").read_text())[
            "training_cutoff"
        ],
        "Wrong training inputs",
    )
    service, _, cut = prefix(split["stop"])
    require(
        cut == split["prefix_end"] and service.n == split["catalog"] == 74520,
        "Prefix mismatch",
    )
    index, cases = panel(service, split)
    start = perf_counter()
    descriptions = dict(bridge.metadata())
    engine = bridge.ColdBridges(service, descriptions)
    setup = perf_counter() - start
    keys = [cohorts.digest(q) for _, q in cases]
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if not CODES.exists():
        with CODES.open("xb") as f:
            np.save(
                f, np.unique(engine.artists, return_inverse=True)[1], allow_pickle=False
            )
    with CODES.open("rb") as f:
        require(
            np.array_equal(
                np.unique(engine.artists, return_inverse=True)[1],
                np.load(f, allow_pickle=False),
            ),
            "Artist codes changed",
        )
    header = {
        "hashes": binding(),
        "n": len(keys),
        "queries": cohorts.digest(keys),
        "sources": cohorts.digest([s for s, _ in cases]),
        "training_songs": service.n,
        "tag_terms": len(engine.vocab),
        "text_terms": len(engine.text.vocabulary_),
    }
    if not LEDGER.exists():
        with LEDGER.open("x") as f:
            print(
                json.dumps({**header, "setup_seconds": setup}, allow_nan=False), file=f
            )
    with LEDGER.open() as f:
        prior = json.loads(next(f))
        seen = [json.loads(line)["key"] for line in f]
    require(
        all(prior[k] == v for k, v in header.items()) and seen == keys[: len(seen)],
        "Checkpoint drift",
    )
    print(
        "cold-endpoint training queries",
        len(keys),
        "already recorded",
        len(seen),
        flush=True,
    )
    with LEDGER.open("a") as f:
        for i, (_, q) in enumerate(cases[len(seen) :], len(seen)):
            row = observe(engine, index, descriptions, q, i)
            print(json.dumps(row, allow_nan=False), file=f, flush=True)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        if REPORT.exists():
            require(reduce() == json.loads(REPORT.read_text()), "Saved report mismatch")
            print("Verified EXP-102 from the private ledger")
        else:
            score()
            result = reduce()
            with REPORT.open("x") as f:
                print(json.dumps(result, indent=2, allow_nan=False), file=f)
            print(result["overall"]["full_minus_known"])
