"""Fixed second validation slice. Alter at most one of five displayed options."""

import json
from collections import Counter
from time import perf_counter

import numpy as np
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import EXPECTED_SHA, file_hash, playlists, windows
from deployment.day11.audit import ARCHIVE, FREEZE, frozen_service
from deployment.day11.tournament import percentiles
from deployment.quality.candidates import Union, metadata
from deployment.quality.cohorts import digest, sample
from deployment.quality.evaluate import model_and_info, rank
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary, query_metrics
from experiments.cohort_design import select_panels
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs, pools_for

OUTFILE = OUT / "exposure.json"
KEYS = (
    "any_tail",
    "tail_share",
    "artist_ild5",
    "precision10",
    "ndcg10",
    "exact5",
    "recall",
    "joint",
)


def fifth(pairs):
    if np.any(pairs[:5] >= 10000):
        return pairs, 0
    eligible = np.flatnonzero((pairs[5:100] >= 10000).any(axis=1))
    if not len(eligible):
        return pairs, -1
    i = int(eligible[0]) + 5
    out = pairs.copy()
    out[5 : i + 1] = pairs[4:i]
    out[4] = pairs[i]
    return out, i + 1


def build(s):
    require(file_hash(ARCHIVE) == EXPECTED_SHA, "Archive drift")
    index = {song: i for i, song in enumerate(s.c.songs)}
    stop = json.loads(FREEZE.read_text())["test_start"]
    start = s.c.summary["training_cutoff"]
    seen, records, cols, offsets = set(), [], [], [0]
    for p in playlists(ARCHIVE):
        ts = p.get("timestamp")
        if not ts or ts >= stop:
            continue
        segments = p["filtered_lists"]
        if ts >= start:
            records.append((ts, p["mix_id"], segments))
            continue
        cols.extend(sorted({index[x] for seg in segments for x in seg if x in index}))
        offsets.append(len(cols))
        for seg in segments:
            seen.update(windows(seg))
    matrix = csr_matrix(
        (np.ones(len(cols), np.float32), cols, offsets), shape=(len(offsets) - 1, s.n)
    )
    old = select_panels(records, seen.copy(), index)[:3]
    expected = json.loads(
        (OUT.parent / "cohort_design_v1/diagnostics.json").read_text()
    )["cohort_hashes"]
    for name, group in zip(
        ("original_head", "additional_head", "additional_broad"), old, strict=True
    ):
        require(digest([q for _, q in group]) == expected[name], "Old panel mismatch")
    blocked = {source for group in old for source, _ in group}
    chosen, n = sample(records, seen, index, blocked, 2000)
    previous = json.loads((OUT / "evidence.json").read_text())["run"]["panel"]
    require(
        n == previous["eligible"]
        and len({m for m, _ in chosen} - blocked) == 2000
        and digest([q for _, q in chosen[:1000]]) == previous["sha256"],
        "Source replay failed",
    )
    return Union(s, matrix, metadata(s.c.songs)), [q for _, q in chosen[1000:]]


def measure(s, artists, targets, pools, pairs, ms):
    metrics, _ = query_metrics(targets, pools, pairs, artists, s.c.popularity)
    shown = pairs[:5].ravel()
    return {
        **metrics,
        "precision10": metrics["slot_hit10"] / 10,
        "any_tail": int(np.any(shown >= 10000)),
        "tail_share": float(np.mean(shown >= 10000)),
        "display": shown.tolist(),
        "ms": ms,
    }


def observe(union, model, artists, q):
    a, b, c, d = q
    s = union.s
    row = {"key": digest(q)}
    for route in ("reference", "boost"):
        start = perf_counter()
        pools = (
            pools_for(s, a, d, 100, "mlp_aa_tags")
            if route == "reference"
            else rank(list(union.generate(a, d)), model)
        )
        pairs = artist_mmr(order_pairs(pools), artists, 0.25)
        ms = (perf_counter() - start) * 1000
        require(
            all(
                len(set(p)) == len(p) == 100 and not {a, d}.intersection(p)
                for p in pools
            ),
            "Candidate violation",
        )
        row[route] = measure(s, artists, (b, c), pools, pairs, ms)
        if route == "boost":
            start = perf_counter()
            new, pos = fifth(pairs)
            delta = (perf_counter() - start) * 1000
            require(np.array_equal(new[:4], pairs[:4]), "Changed top four")
            row["reserve"] = measure(s, artists, (b, c), pools, new, ms + delta)
            row.update(position=pos, overhead_ms=delta)
    return row


def reduce_rows(rows, artists):
    result = {
        "n": len(rows),
        "known": sum(row["boost"]["known_positions"] for row in rows),
        "changed": sum(r["position"] > 0 for r in rows),
        "unavailable": sum(r["position"] < 0 for r in rows),
        "source_rank": percentiles([r["position"] for r in rows if r["position"] > 0]),
        "extra_ms": percentiles([r["overhead_ms"] for r in rows]),
    }
    for route in ("reference", "boost", "reserve"):
        records = [row[route] for row in rows]
        exposure = Counter(i for r in records for i in r["display"])
        counts = exposure_summary(exposure, artists)
        result[route] = {
            **{key: float(np.mean([r[key] for r in records])) for key in KEYS},
            "display_coverage": counts["coverage10"],
            "display_artist_gini": counts["artist_gini10"],
            "hits": sum(r["known_hits"] for r in records),
            "hits10": round(2 * sum(r["slot_hit10"] for r in records)),
            "local_ms": percentiles([r["ms"] for r in records]),
        }
    for treatment, control in (("reserve", "boost"), ("boost", "reference")):
        result[treatment + "_minus_" + control] = {
            key: paired([r[treatment][key] - r[control][key] for r in rows])
            for key in KEYS
        }
    return result


def main():
    require(not OUTFILE.exists(), "Preserve EXP-85")
    model, info = model_and_info()
    require(
        info["sha256_model"]
        == json.loads((OUT / "evidence.json").read_text())["run"]["model"],
        "Changed model",
    )
    s = frozen_service("mps")
    union, queries = build(s)
    artists = [str(a).strip().casefold() or "unknown" for a in s.c.artists]
    path = ROOT / "exp85.private"
    header = {
        "panel": digest(queries),
        "source": file_hash(__file__),
        "model": info["sha256_model"],
    }
    if not path.exists():
        with path.open("x") as f:
            print(json.dumps(header), file=f)
    with path.open() as f:
        require(json.loads(next(f)) == header, "Run mismatch")
        rows = [json.loads(line) for line in f]
        require(
            [r["key"] for r in rows] == [digest(q) for q in queries[: len(rows)]],
            "Ledger mismatch",
        )
    with path.open("a") as f:
        for q in queries[len(rows) :]:
            row = observe(union, model, artists, q)
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if len(rows) % 200 == 0:
                print(len(rows), flush=True)
    summary = reduce_rows(rows, artists)
    with OUTFILE.open("x") as f:
        json.dump(
            {**header, **summary, "ledger": file_hash(path)},
            f,
            allow_nan=False,
            indent=2,
        )
        f.write("\n")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
