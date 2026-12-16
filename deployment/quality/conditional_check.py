"""EXP-101. Score the new routes once. All control predictions stay archived."""

import json
from collections import defaultdict
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality import conditional_fit as fit
from deployment.quality import context_fit, evaluate, retention
from deployment.quality.candidates import CHANNELS, FEATURES
from deployment.quality.cohorts import digest
from deployment.quality.conditional import ROUTES
from deployment.quality.context_check import different
from mlops.bundle import require

LEDGER = fit.ROOT / "check.private"
ARTISTS = fit.ROOT / "artists.private"
BASE = context_fit.ROOT / "check.private"
RANKS = retention.PRIVATE / "retention.private"


def agreement(ids, features, pop, eligible, target, top):
    """Standardize multi-source target rates to the single-source opportunities."""
    rr = features[:, [FEATURES.index("rr_" + k) for k in CHANNELS]]
    votes = np.count_nonzero(rr, axis=1)
    require(
        np.array_equal(votes, features[:, FEATURES.index("votes")])
        and (votes > 0).all()
        and (pop > 0).all(),
        "Invalid original channels",
    )
    best_rank = np.rint(1.0 / rr.max(axis=1))
    require((best_rank >= 1).all() and (best_rank <= 200).all(), "Channel rank drift")
    band = np.floor(np.log2(pop)).astype(int) * 5 + np.digitize(
        best_rank, [6, 21, 51, 101]
    )
    masks = [eligible & (votes == 1), eligible & (votes > 1)]
    sizes = [np.bincount(band[m], minlength=int(band.max()) + 1) for m in masks]
    common = (sizes[0] > 0) & (sizes[1] > 0)
    out = {}
    for name, mask, counts in zip(("single", "multi"), masks, sizes, strict=True):
        out[name] = int(mask.sum())
        out[name + "_overlap"] = int(counts[common].sum())
        match = mask & (ids == target)
        hit = bool(match.any())
        out[name + "_hits"] = int(hit)
        out[name + "_top10"] = int(hit and target in top)
        matched = bool(hit and common[band[match][0]])
        out[name + "_matched_hits"] = int(matched)
        if name == "multi":
            out["weighted_multi_hits"] = (
                float(sizes[0][band[match][0]] / counts[band[match][0]])
                if matched
                else 0.0
            )
    return out


def controls(proof):
    prior = json.loads(retention.REPORT.read_text())
    require(
        file_hash(BASE) == proof["ledger"]
        and file_hash(RANKS) == prior["ledger"]
        and file_hash(fit.REFERENCE) == prior["reference"],
        "Reference mismatch",
    )
    with BASE.open() as ref, RANKS.open() as ranks:
        next(ref)
        next(ranks)
        saved = []
        for row, order in zip(
            map(json.loads, ref), map(json.loads, ranks), strict=True
        ):
            kept = [int(0 < r <= 100) for r, _ in order["ranks"]]
            old = row["restricted"]
            require(
                row["key"] == order["key"]
                and len(kept) == 2
                and sum(kept) == old["known_hits"]
                and sum(r > 0 for r, _ in order["ranks"]) == old["union_hits"],
                "Original K100 drift",
            )
            saved.append((row["key"], row["cross"], {**old, "kept": kept}))
    require(len(saved) == proof["queries"] == 1322, "Control coverage")
    return saved


def observe(evidence, model, artists, q, saved, index):
    ctx = evidence.ctx
    u = ctx.u
    a, b, c, d = q
    targets = (b, c)
    key, n, old = saved
    cross = [different(u, a, d, t) for t in targets]
    require(
        key == digest(q)
        and n == sum(cross)
        and sum(hit for hit, ok in zip(old["kept"], cross, strict=True) if ok)
        == old["cross_hits"],
        "Wrong control query",
    )
    start = perf_counter()
    base = list(u.generate(a, d))
    shared = (perf_counter() - start) * 1000
    audit = defaultdict(float)
    single = []
    for j, (ids, _, features) in enumerate(base):
        counts = agreement(
            ids,
            features,
            u.pop[ids],
            evidence.other_artists(a, d)[ids],
            targets[j],
            old["ids"][10 * j : 10 * j + 10],
        )
        single.append(bool(counts["single_hits"]))
        for k, v in counts.items():
            audit[k] += v
    require(
        audit["single_top10"] + audit["multi_top10"] == old["cross_top10"]
        and sum(len(s[0]) for s in base) == old["candidates"],
        "Original candidates changed",
    )
    row = {
        "key": key,
        "single": single,
        "cross": cross,
        "audit": dict(audit),
        "shared_ms": shared,
    }
    offset = index % len(ROUTES)
    for name in ROUTES[offset:] + ROUTES[:offset]:
        start = perf_counter()
        slots, channels = evidence.candidates(name, a, d, base)
        pools = evaluate.rank(slots, model)
        ms = shared + (perf_counter() - start) * 1000
        unions = [s[0] for s in slots]
        r = retention.record(ctx, artists, q, unions, pools, ms)
        novel = [
            t in channel and t not in prior[0]
            for t, channel, prior in zip(targets, channels, base, strict=True)
        ]
        r.update(
            single_top10=sum(
                ok and t in r["ids"][10 * j : 10 * j + 10]
                for j, (t, ok) in enumerate(zip(targets, single, strict=True))
            ),
            channel_hits=sum(t in ch for t, ch in zip(targets, channels, strict=True)),
            channel_size=sum(map(len, channels)),
            channel_underfill=sum(len(ch) < 200 for ch in channels)
            if name != "fixed"
            else 0,
            incremental_hits=sum(novel),
            incremental_kept=sum(
                new and t in pool
                for t, pool, new in zip(targets, pools, novel, strict=True)
            ),
            kept=[int(t in p) for t, p in zip(targets, pools, strict=True)],
        )
        require(
            r["union_hits"] == old["union_hits"] + sum(novel)
            and all(not new or ok for new, ok in zip(novel, cross, strict=True))
            and (name != "fixed" or r["candidates"] == old["candidates"]),
            "Candidate reach drift",
        )
        row[name] = r
    return row


def header():
    return {
        **fit.binding(),
        "check_source": file_hash(__file__),
        "fit": file_hash(fit.FIT),
        "control_ledger": file_hash(BASE),
        "ranks_ledger": file_hash(RANKS),
        "artist_codes": file_hash(ARTISTS),
        "decoder": file_hash(evaluate.__file__),
        "metrics": file_hash(retention.__file__),
    }


def read(saved):
    with LEDGER.open() as f:
        require(json.loads(next(f)) == header(), "Experiment binding changed")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(saved)
        and all(r["key"] == saved[i][0] for i, r in enumerate(rows)),
        "Ledger order changed",
    )
    return rows


def main():
    require(not fit.REPORT.exists(), "Preserve completed EXP-101")
    ctx, _, cases, proof = fit.inputs()
    evidence, model, _ = fit.restore(ctx)
    saved = controls(proof)
    require(
        len(saved) == len(cases)
        and all(digest(q) == s[0] for q, s in zip(cases, saved, strict=True)),
        "Case mismatch",
    )
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    codes = np.unique(artists, return_inverse=True)[1]
    if not ARTISTS.exists():
        with ARTISTS.open("xb") as f:
            np.save(f, codes, allow_pickle=False)
    with ARTISTS.open("rb") as f:
        require(np.array_equal(codes, np.load(f, allow_pickle=False)), "Artist drift")
    if not LEDGER.exists():
        with LEDGER.open("x") as f:
            print(json.dumps(header()), file=f)
    count = len(read(saved))
    require(count < len(cases), "Scoring already complete")
    with LEDGER.open("a") as f:
        for i in range(count, len(cases)):
            row = observe(evidence, model, artists, cases[i], saved[i], i)
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            if i % 200 == 0:
                print("paired", i + 1, flush=True)
    print("verified rows", len(read(saved)), flush=True)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
