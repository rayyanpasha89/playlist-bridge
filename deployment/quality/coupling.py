"""EXP-98. Estimate pair dependence and preserve masked rank-product marginals."""

import json
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_fit, retention
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.report import OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary, query_metrics
from mlops.bundle import require
from retrieval.pair_policy import pair_scores
from retrieval.release_policy import artist_mmr

PROTOCOL = Path("docs/coupling_protocol.md")
PRIVATE = context_fit.ROOT.parent / "exp98"
REPORT = OUT / "coupling.json"
NAMES = (
    "playlist",
    "tags",
    "playlist_latent",
    "tag_latent",
    "artist",
    "release",
    "year_gap",
    "year_missing",
    "forward",
    "backward",
    "tags_known",
    "artists_known",
)
ROUTES = ("rank", "tilted", "balanced")


def balance(base, tilted):
    """IPF on the same support. Self-pair structural zeros remain zero."""
    require(
        base.ndim == 2
        and base.shape == tilted.shape
        and np.isfinite(base).all()
        and np.isfinite(tilted).all()
        and (base >= 0).all()
        and (tilted >= 0).all()
        and np.array_equal(base > 0, tilted > 0),
        "Invalid joint support",
    )
    row, col = base.sum(axis=1), base.sum(axis=0)
    require(min(row.min(), col.min()) > 0, "Empty margin")
    q = tilted.astype(float, copy=True)
    for iteration in range(1, 101):
        q *= (row / q.sum(axis=1))[:, None]
        q *= col / q.sum(axis=0)
        error = max(abs(q.sum(axis=1) - row).max(), abs(q.sum(axis=0) - col).max())
        if error <= 1e-8:
            return q, iteration, float(error)
    raise ValueError("Unmatched marginals")


def examples(queries, pop):
    known = np.array([q for q in queries if min(q) >= 0], dtype=int)
    bands = np.floor(np.log2(pop)).astype(int)
    middle = known[:, 2]
    rng = [np.random.default_rng(seed) for seed in (42, 43, 44)]
    for q in known:
        eligible = middle[(bands[middle] == bands[q[2]]) & ~np.isin(middle, q)]
        if len(eligible):
            yield q[1], q[2], *(int(g.choice(eligible)) for g in rng)


def features(ctx, left, right, *, grid=False):
    u = ctx.u
    z = u.s.snapshot.features
    require(z.shape == (u.s.n, 128), "Expected playlist then tag factors")
    if grid:
        b, c = np.repeat(left, len(right)), np.tile(right, len(left))

        def sim(m):
            return (m[left] @ m[right].T).toarray().ravel()

        def dot(m):
            return (m[left] @ m[right].T).ravel()
    else:
        b, c = left, right

        def sim(m):
            return m[left].multiply(m[right]).sum(axis=1).A1

        def dot(m):
            return np.einsum("ij,ij->i", m[left], m[right])

    known = u.known[b] & u.known[c]
    same = known & (u.artist[b] == u.artist[c])
    years = (u.year[b] > 0) & (u.year[c] > 0)
    x = np.column_stack(
        (
            sim(u.t) / np.sqrt(u.pop[b] * u.pop[c]),
            sim(u.s.tags),
            dot(z[:, :64]),
            dot(z[:, 64:]),
            same,
            same & (ctx.album[b] != "") & (ctx.album[b] == ctx.album[c]),
            np.where(years, abs(u.year[b] - u.year[c]), 0),
            ~years,
            *(np.log1p(np.asarray(m[b, c]).ravel()) for m in u.edges),
            u.tagged[b] & u.tagged[c],
            known,
        )
    )
    require(
        x.shape == (len(b), len(NAMES)) and np.isfinite(x).all(),
        "Invalid pair features",
    )
    return x


def fit(ctx, train):
    start = perf_counter()
    draws = np.array(list(examples(train, ctx.u.pop)))
    x = features(ctx, np.repeat(draws[:, 0], 4), draws[:, 1:].ravel())
    y = np.tile([1, 0, 0, 0], len(draws))
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=1, class_weight="balanced", max_iter=1000),
    )
    model.fit(x, y)
    info = {
        "supervision": len(train),
        "fully_known": sum(min(q) >= 0 for q in train),
        "matched": len(draws),
        "examples": len(y),
        "fit_seconds": perf_counter() - start,
        "standardized_coefficients": dict(
            zip(NAMES, model[-1].coef_[0].tolist(), strict=True)
        ),
    }
    return model, info


def solve(ctx, model, pools):
    start = perf_counter()
    left, right = pools
    b, c, s = pair_scores(left, right, 100)
    valid = np.flatnonzero(np.isfinite(s))
    base = np.exp(s).reshape(len(left), len(right))
    base /= base.sum()
    logits = model.decision_function(features(ctx, left, right, grid=True)).reshape(
        base.shape
    )
    tilted = base * np.exp(np.clip(logits, -2.5, 2.5))
    tilted /= tilted.sum()
    split = perf_counter()
    balanced, n, err = balance(base, tilted)
    finish = perf_counter()
    return (
        b,
        c,
        valid,
        (s, tilted.ravel(), balanced.ravel()),
        {
            "tilt_ms": (split - start) * 1000,
            "balance_ms": (finish - split) * 1000,
            "iterations": n,
            "max_error": err,
        },
    )


def observe(ctx, tree, model, artists, q, old):
    a, b, c, d = q
    u = ctx.u
    pools = [ids[:100] for ids in retention.orders(ctx, tree, a, d)]
    require(
        all(len(set(p)) == 100 and not {a, d}.intersection(p) for p in pools),
        "Invalid candidates",
    )
    x, y, valid, scores, info = solve(ctx, model, pools)
    cross = [different(u, a, d, t) for t in (b, c)]
    result = {"key": digest(q), "both_different": int(all(cross)), "timing": info}
    for name, score in zip(ROUTES, scores, strict=True):
        idx = valid[np.argsort(-score[valid], kind="stable")]
        raw = np.column_stack((x[idx], y[idx]))
        shown = artist_mmr(raw, artists, 0.25)
        metrics, ids = query_metrics((b, c), pools, shown, artists, u.s.c.popularity)
        if name == "rank":
            require(
                ids == old["ids"] and all(v == old[k] for k, v in metrics.items()),
                "Control mismatch",
            )
        match = np.flatnonzero(np.all(raw == [b, c], axis=1))
        require(len(match) == metrics["joint"] and len(ids) == 20, "Pair support drift")
        rank = int(match[0]) + 1 if len(match) else 0
        hits = [int(t in shown[:5, j]) for j, t in enumerate((b, c))]
        result[name] = {
            **metrics,
            "ids": ids,
            "precision10": metrics["slot_hit10"] / 10,
            "shortlist": int(0 < rank <= 100),
            "pair_rank": rank,
            "visible": sum(hits),
            "cross_visible": sum(h for h, ok in zip(hits, cross, strict=True) if ok),
            "tail_slots": int((shown[:5] >= 10000).sum()),
        }
    return result


def summarize(rows, artists):
    cross = [r for r in rows if r["both_different"]]
    result = {
        "queries": len(rows),
        "both_different": len(cross),
        "max_margin_error": max(r["timing"]["max_error"] for r in rows),
        "max_iterations": max(r["timing"]["iterations"] for r in rows),
        "matrix_ms": percentiles(
            [r["timing"]["tilt_ms"] + r["timing"]["balance_ms"] for r in rows]
        ),
    }
    for name in ROUTES:
        data = [r[name] for r in rows]
        retained = [r["pair_rank"] for r in data if r["pair_rank"]]
        metrics = {
            k: int(sum(r[k] for r in data))
            for k in (
                "known_hits",
                "joint",
                "shortlist",
                "exact5",
                "visible",
                "cross_visible",
                "tail_slots",
            )
        }
        metrics.update(
            {
                k: float(np.mean([r[k] for r in data]))
                for k in ("precision10", "ndcg10", "artist_ild5")
            }
        )
        metrics.update(
            exposure_summary(Counter(i for r in data for i in r["ids"]), artists)
        )
        metrics.update(
            cross_joint=int(sum(r[name]["joint"] for r in cross)),
            cross_shortlist=sum(r[name]["shortlist"] for r in cross),
            median_reachable_rank=float(np.median(retained)),
        )
        result[name] = metrics
        if name == "rank":
            continue
        change = {}
        for key in (
            "shortlist",
            "exact5",
            "visible",
            "cross_visible",
            "ndcg10",
            "precision10",
            "artist_ild5",
        ):
            delta = [r[name][key] - r["rank"][key] for r in rows]
            change[key] = {
                **paired(delta),
                "wins": sum(v > 0 for v in delta),
                "losses": sum(v < 0 for v in delta),
            }
        result[name + "_minus_rank"] = change
    diff = result["balanced_minus_rank"]
    result["passed"] = bool(
        diff["shortlist"]["ci95"][0] > 0
        and min(diff[k]["mean"] for k in ("exact5", "ndcg10")) >= 0
        and result["balanced"]["cross_shortlist"] > result["rank"]["cross_shortlist"]
    )
    return result


def run():
    require(not REPORT.exists(), "Preserve EXP-98")
    proof = json.loads((OUT / "context.json").read_text())
    weights = context_fit.ROOT / "expanded.private"
    ledger = context_fit.ROOT / "check.private"
    require(
        file_hash(weights) == proof["fit"]["expanded"]["sha256"]
        and file_hash(ledger) == proof["ledger"],
        "Control drift",
    )
    ctx, train, cases, split = context_fit.inputs()
    require(split == proof["fit"]["config"], "Training cutoff changed")
    with ledger.open() as f:
        next(f)
        saved = [json.loads(line) for line in f]
    require(
        len(saved) == len(cases) == 1322
        and all(digest(q) == r["key"] for q, r in zip(cases, saved, strict=True)),
        "Cohort drift",
    )
    with weights.open("rb") as f:
        tree = pickle.load(f)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    binding = {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "control": file_hash(OUT / "context.json"),
        "orders": file_hash(retention.__file__),
    }
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    meta = PRIVATE / "fit.json"
    path = PRIVATE / "model.private"
    if not path.exists():
        model, stats = fit(ctx, train)
        with path.open("xb") as f:
            pickle.dump(model, f)
        with meta.open("x") as f:
            json.dump({**binding, **stats, "sha": file_hash(path)}, f, allow_nan=False)
    header = json.loads(meta.read_text())
    require(
        all(header[k] == v for k, v in binding.items())
        and file_hash(path) == header["sha"],
        "Fit mismatch",
    )
    with path.open("rb") as f:
        model = pickle.load(f)
    target = PRIVATE / "orders.private"
    if not target.exists():
        with target.open("x") as f:
            print(json.dumps(header), file=f)
    with target.open() as f:
        require(json.loads(next(f)) == header, "Model mismatch")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(cases)
        and all(r["key"] == saved[i]["key"] for i, r in enumerate(rows)),
        "Checkpoint drift",
    )
    with target.open("a") as f:
        for i in range(len(rows), len(cases)):
            row = observe(ctx, tree, model, artists, cases[i], saved[i]["restricted"])
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if i % 250 == 0:
                print("checked", i + 1, flush=True)
    summary = summarize(rows, artists)
    with REPORT.open("x") as f:
        print(
            json.dumps(
                {"fit": header, "ledger": file_hash(target), **summary},
                indent=2,
                allow_nan=False,
            ),
            file=f,
        )
    print(summary["balanced_minus_rank"]["shortlist"], summary["passed"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
