"""One paired EXP-105 pass. Verify or resume private records in original order."""

import json
import pickle
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality import conditional_check, conditional_fit, evaluate, retention
from deployment.quality import unresolved_fit as fit
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.unresolved import CONTROL, TextContext
from mlops.bundle import require

LEDGER = fit.ROOT / "check.private"
CODES = fit.ROOT / "artists.private"
ROUTES = ("ablation", "restricted", "full")


def policy(slots, route):
    require(route in ROUTES, "Unknown comparison")
    if route == "ablation":
        return [(ids, None, x[:, :CONTROL]) for ids, _, x in slots]
    if route == "restricted":
        return [(ids[old], None, x[old]) for ids, old, x in slots]
    return slots


def observe(engine, models, artists, query, control, i):
    a, b, c, d = query
    ctx = engine.ctx
    targets = (b, c)
    key, n, old = control
    cross = [different(ctx.u, a, d, t) for t in targets]
    require(
        key == digest(query)
        and n == sum(cross)
        and np.dot(cross, old["kept"]) == old["cross_hits"],
        "Wrong query",
    )
    start = perf_counter()
    slots = engine.build(a, d)
    shared_ms = (perf_counter() - start) * 1000
    require(
        sum(int(mask.sum()) for _, mask, _ in slots) == old["candidates"], "Base drift"
    )
    row = {"key": key, "cross": cross, "shared_ms": shared_ms}
    novel = []
    for (ids, mask, x), t in zip(slots, targets, strict=True):
        novel.append(t in ids[~mask])
        require(np.all(x[~mask, -1] > 0), "Missing candidate provenance")
    require(
        all(not ok or eligible for ok, eligible in zip(novel, cross, strict=True)),
        "Invalid retrieval",
    )
    row["added"] = novel
    row["channel_hits"] = sum(
        t in ids[x[:, -1] > 0] for (ids, _, x), t in zip(slots, targets, strict=True)
    )
    row["channel_size"] = sum(int(np.count_nonzero(x[:, -1])) for _, _, x in slots)
    offset = i % len(ROUTES)
    for name in ROUTES[offset:] + ROUTES[:offset]:
        start = perf_counter()
        candidates = policy(slots, name)
        model = models["ablation" if name == "ablation" else "full"]
        pools = evaluate.rank(candidates, model)
        ms = shared_ms + 1000 * (perf_counter() - start)
        record = retention.record(
            ctx, artists, query, [entry[0] for entry in candidates], pools, ms
        )
        record["kept"] = [int(t in p) for t, p in zip(targets, pools, strict=True)]
        require(
            record["union_hits"]
            == old["union_hits"] + (0 if name == "restricted" else sum(novel)),
            "Target reach changed",
        )
        row[name] = record
    return row


def header():
    return {
        p.name: file_hash(p)
        for p in (
            fit.FIT,
            Path(__file__),
            CODES,
            Path(conditional_check.__file__),
            Path(retention.__file__),
            Path(evaluate.__file__),
        )
    }


def read(saved):
    with LEDGER.open() as f:
        require(json.loads(next(f)) == header(), "Checkpoint drift")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(saved)
        and all(row["key"] == saved[i][0] for i, row in enumerate(rows)),
        "Ledger mismatch",
    )
    return rows


def verify_fit():
    meta = json.loads(fit.FIT.read_text())
    require(
        meta["inputs"] == fit.binding() and meta["artifact"] == file_hash(fit.WEIGHTS),
        "Fit drift",
    )
    return meta


def main():
    require(not fit.REPORT.exists(), "Preserve measured report")
    verify_fit()
    ctx, _, cases, proof = conditional_fit.inputs()
    saved = conditional_check.controls(proof)
    require(
        all(digest(q) == s[0] for q, s in zip(cases, saved, strict=True)),
        "Case digest drift",
    )
    with fit.WEIGHTS.open("rb") as f:
        song, artist, models = pickle.load(f)
    engine = TextContext(ctx, song, artist)
    artists = [str(x).strip().casefold() or "unknown" for x in ctx.u.s.c.artists]
    codes = np.unique(artists, return_inverse=True)[1]
    if not CODES.exists():
        with CODES.open("xb") as f:
            np.save(f, codes, allow_pickle=False)
    with CODES.open("rb") as f:
        require(np.array_equal(codes, np.load(f, allow_pickle=False)), "Artist drift")
    if not LEDGER.exists():
        with LEDGER.open("x") as f:
            print(json.dumps(header()), file=f)
    count = len(read(saved))
    require(count < len(cases), "Scoring already complete")
    with LEDGER.open("a") as f:
        for i in range(count, len(cases)):
            row = observe(engine, models, artists, cases[i], saved[i], i)
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            if i % 250 == 0:
                print("checked", i + 1, flush=True)
    print("verified", len(read(saved)))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
