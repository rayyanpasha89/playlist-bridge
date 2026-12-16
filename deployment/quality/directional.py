"""EXP-93. Artist transition transfer and a within-window ordering contrast."""

import json
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_fit
from deployment.quality.candidates import FEATURES, best
from deployment.quality.cohorts import digest
from deployment.quality.context_check import different
from deployment.quality.evaluate import rank
from deployment.quality.fit import PARAMS
from deployment.quality.report import METRICS, OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary, query_metrics
from mlops.bundle import require
from retrieval.pair_policy import pair_scores
from retrieval.release_policy import artist_mmr

PRIVATE = context_fit.ROOT.parent / "exp93"
REPORT = OUT / "directional.json"
PROTOCOL = Path("docs/directional_protocol.md")


class Direction:
    def __init__(self, ctx):
        self.ctx = ctx
        u = ctx.u
        link = csr_matrix(
            (u.known.astype(np.float32), (np.arange(u.s.n), u.artist)),
            shape=(u.s.n, u.by_artist.shape[0]),
        )
        self.rows = {}
        for name, matrices in (("next", u.edges), ("skip", u.skips)):
            for j, matrix in enumerate(matrices):
                counts = (link.T @ matrix).tocsr()
                self.rows[name, j] = counts, (counts @ link).tocsr()
        self.scale = ctx.scale / np.sqrt(u.artist_pop + 3)
        self.weight = 1 / np.sqrt(u.pop + 3)

    def signals(self, name, j, x):
        u = self.ctx.u
        counts, artists = self.rows[name, j]
        i = u.artist[x]
        return counts[i].toarray().ravel(), artists[i].toarray().ravel()[u.artist]

    def slots(self, a, d):
        u = self.ctx.u
        base = list(u.generate(a, d))
        both = u.known[a] and u.known[d]
        cross = both & u.known & (u.artist != u.artist[a]) & (u.artist != u.artist[d])
        padded, extras = [], []
        for j, (x, y) in enumerate(((a, d), (d, a))):
            near, na = self.signals("next", j, x)
            far, fa = self.signals("skip", 1 - j, y)
            score = (near + far) * self.weight + (na + fa) * self.scale
            add = best(np.where(cross, score, 0), (a, d))
            prior, _, features = base[j]
            ids = np.union1d(prior, add)
            old = np.isin(ids, prior, assume_unique=True)
            require(
                np.array_equal(ids[old], prior) and cross[ids[~old]].all(),
                "Bad extension",
            )
            buf = np.zeros((len(ids), len(FEATURES)), np.float32)
            buf[old] = features
            padded.append((ids, None, buf))
            extra = np.column_stack(
                [v[ids] for v in (near, na, far, fa, score, u.tagged)]
                + [(u.s.tags[ids] @ u.s.tags[e].T).toarray().ravel() for e in (x, y)]
            )
            extras.append((old, extra))
        for (ids, mask, x), (prior, _, _), (old, extra) in zip(
            self.ctx.expand(a, d, padded), padded, extras, strict=True
        ):
            require(np.array_equal(ids[mask], prior), "Context misalignment")
            result = np.column_stack((x[mask], extra)).astype(np.float32)
            result[:, len(FEATURES)] = old
            require(np.isfinite(result).all(), "Feature drift")
            yield prior, old, result

    def transitions(self, b, c):
        u = self.ctx.u
        known = (u.year[b] > 0) & (u.year[c] > 0)
        valid = u.known[b] & u.known[c]
        data = []
        for j in (0, 1):
            artist = self.rows["next", j][1]
            for m, i, k in ((u.edges[j], b, c), (artist, u.artist[b], u.artist[c])):
                data.append(np.log1p(np.asarray(m[i, k]).ravel()))
        return np.column_stack(
            [
                *data,
                valid & (u.artist[b] == u.artist[c]),
                np.where(known, abs(u.year[b] - u.year[c]), 0),
                ~known,
                u.s.tags[b].multiply(u.s.tags[c]).sum(axis=1).A1,
            ]
        )

    def fit(self, train):
        rng = np.random.default_rng(42)
        features, labels = [], []
        for i, (a, b, c, d) in enumerate(train):
            for (ids, _, x), t in zip(self.slots(a, d), (b, c), strict=True):
                y = ids == t
                keep = y | (rng.random(len(y)) < 0.125)
                features.append(x[keep])
                labels.append(y[keep])
            if i % 500 == 0:
                print("supervision", i, flush=True)
        y = np.concatenate(labels)
        with threadpool_limits(limits=6, user_api="openmp"):
            tree = HistGradientBoostingClassifier(**PARAMS).fit(
                np.concatenate(features), y
            )
        a, b, c, d = np.asarray([q for q in train if min(q) >= 0]).T
        order = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
        order.fit(
            self.transitions(
                np.concatenate([a, b, c, a, b, c]), np.concatenate([b, c, d, c, d, b])
            ),
            np.repeat([1, 0], 3 * len(a)),
        )
        return (
            tree,
            order,
            dict(known_quads=len(a), sampled=len(y), positive=int(y.sum())),
        )


def reorder(pools, direction, model):
    start = perf_counter()
    b, c, s = pair_scores(*pools, 100)
    ids = np.flatnonzero(np.isfinite(s))
    ids = ids[np.argsort(-s[ids], kind="stable")]
    raw = np.column_stack((b[ids], c[ids]))
    base = perf_counter()
    first = ids[:100]
    logits = model.decision_function(direction.transitions(b[first], c[first]))
    require(np.isfinite(logits).all(), "Ordering model failed")
    new = raw.copy()
    new[:100] = raw[np.argsort(-(s[first] + np.clip(logits, -2, 2)), kind="stable")]
    return raw, new, (base - start) * 1000, (perf_counter() - base) * 1000


def observe(direction, tree, order, artists, q):
    u = direction.ctx.u
    a, b, c, d = q
    cross = [different(u, a, d, t) for t in (b, c)]
    start = perf_counter()
    slots = list(direction.slots(a, d))
    generated = (perf_counter() - start) * 1000
    row = {"key": digest(q), "cross": sum(cross)}
    for name in ("restricted", "expanded"):
        started = perf_counter()
        use = (
            slots
            if name == "expanded"
            else [(ids[old], None, x[old]) for ids, old, x in slots]
        )
        pools = rank(use, tree)
        require(
            all(
                len(set(p)) == len(p) == 100 and not {a, d}.intersection(p)
                for p in pools
            ),
            "Budget",
        )
        scoring = (perf_counter() - started) * 1000
        raw, adjusted, decode, extra = reorder(pools, direction, order)
        for route, items in ((name, raw), ("joint", adjusted)):
            if route == "joint" and name != "expanded":
                continue
            started = perf_counter()
            shown = artist_mmr(items, artists, 0.25)
            display = (perf_counter() - started) * 1000
            r, ids = query_metrics((b, c), pools, shown, artists, u.pop)
            union = [t in slot[0] for t, slot in zip((b, c), use, strict=True)]
            row[route] = {
                **r,
                "ids": ids,
                "precision10": r["slot_hit10"] / 10,
                "tail10": sum(i >= 10000 for i in ids) / 20,
                "union_hits": sum(union),
                "union_joint": int(all(union)),
                "cross_union": sum(
                    ok and hit for ok, hit in zip(cross, union, strict=True)
                ),
                "cross_hits": sum(
                    ok and t in p for ok, t, p in zip(cross, (b, c), pools, strict=True)
                ),
                "cross_top10": sum(
                    ok and t in ids[j * 10 : j * 10 + 10]
                    for j, (ok, t) in enumerate(zip(cross, (b, c), strict=True))
                ),
                "pre_mmr5": int(np.any(np.all(items[:5] == [b, c], axis=1))),
                "shortlist": int(np.any(np.all(items[:100] == [b, c], axis=1))),
                "local_ms": generated
                + scoring
                + decode
                + display
                + (extra if route == "joint" else 0),
                "joint_extra_ms": extra if route == "joint" else 0,
                "generate_ms": generated,
                "score_ms": scoring,
                "mmr_ms": display,
            }
    return row


def contrast(rows, new, base, key):
    values = np.array([r[new][key] - r[base][key] for r in rows])
    result = {
        **paired(values),
        "wins": int((values > 0).sum()),
        "losses": int((values < 0).sum()),
        "gained": float(values[values > 0].sum()),
        "lost": float(-values[values < 0].sum()),
    }
    if key in ("cross_hits", "exact5"):
        indices = np.random.default_rng(42).integers(len(rows), size=(2000, len(rows)))
        denom = np.array([r["cross"] if key == "cross_hits" else 1 for r in rows])
        dist = values[indices].sum(axis=1) / denom[indices].sum(axis=1)
        result.update(
            rate=float(values.sum() / denom.sum()),
            rate_ci975=np.percentile(dist, [1.25, 98.75]).tolist(),
        )
    return result


def summarize(rows, artists):
    result = {"queries": len(rows), "cross": sum(r["cross"] for r in rows)}
    for name in ("archive", "restricted", "expanded", "joint"):
        data = [r[name] for r in rows]
        result[name] = {
            **{k: float(np.mean([r[k] for r in data])) for k in METRICS},
            **{
                k + "_count": int(sum(r[k] for r in data))
                for k in (
                    "union_hits",
                    "union_joint",
                    "cross_union",
                    "known_hits",
                    "joint",
                    "cross_hits",
                    "cross_top10",
                    "shortlist",
                    "pre_mmr5",
                    "exact5",
                )
                if k in data[0]
            },
            **exposure_summary(Counter(i for r in data for i in r["ids"]), artists),
            "local_ms": percentiles([r["local_ms"] for r in data]),
        }
    result["joint_extra_ms"] = percentiles([r["joint"]["joint_extra_ms"] for r in rows])
    for new, base in (
        ("expanded", "archive"),
        ("restricted", "archive"),
        ("expanded", "restricted"),
        ("joint", "expanded"),
    ):
        result[new + "_minus_" + base] = {
            k: contrast(rows, new, base, k)
            for k in (
                "cross_hits",
                "joint",
                "precision10",
                "recall",
                "ndcg10",
                "exact5",
                "artist_ild5",
                "tail10",
            )
        }
    a, b = result["expanded_minus_archive"], result["joint_minus_expanded"]
    result["cross_pass"] = (
        a["cross_hits"]["rate_ci975"][0] > 0
        and min(a[k]["mean"] for k in ("joint", "ndcg10")) >= 0
    )
    result["order_pass"] = b["exact5"]["rate_ci975"][0] > 0 and b["ndcg10"]["mean"] >= 0
    return result


def run():
    require(not REPORT.exists(), "Preserve completed evidence")
    info = json.loads((OUT / "context.json").read_text())
    ledger = context_fit.ROOT / "check.private"
    require(file_hash(ledger) == info["ledger"], "Baseline drift")
    ctx, train, cases, split = context_fit.inputs()
    require(split == info["fit"]["config"], "Split drift")
    with ledger.open() as f:
        next(f)
        old = [json.loads(line) for line in f]
    require(
        len(cases) == len(old) == 1322
        and all(digest(q) == r["key"] for q, r in zip(cases, old, strict=True)),
        "Order drift",
    )
    direction = Direction(ctx)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    binding = {
        "source": file_hash(__file__),
        "reference": file_hash(OUT / "context.json"),
        "protocol": file_hash(PROTOCOL),
    }
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    path = PRIVATE / "model.private"
    fit = PRIVATE / "fit.json"
    if not path.exists():
        start = perf_counter()
        tree, order, report = direction.fit(train)
        with path.open("xb") as f:
            pickle.dump((tree, order), f)
        with fit.open("x") as f:
            json.dump(
                {
                    **binding,
                    **report,
                    "fit_seconds": perf_counter() - start,
                    "weights": file_hash(path),
                },
                f,
            )
    meta = json.loads(fit.read_text())
    require(
        all(meta[k] == v for k, v in binding.items())
        and meta["weights"] == file_hash(path),
        "Model drift",
    )
    with path.open("rb") as f:
        tree, order = pickle.load(f)
    path = PRIVATE / "check.private"
    if not path.exists():
        with path.open("x") as f:
            print(json.dumps(meta), file=f)
    with path.open() as f:
        require(json.loads(next(f)) == meta, "Ledger header")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(old)
        and all(r["key"] == old[i]["key"] for i, r in enumerate(rows)),
        "Resume drift",
    )
    with path.open("a") as f:
        for i in range(len(rows), len(cases)):
            row = observe(direction, tree, order, artists, cases[i])
            require(
                row["cross"] == old[i]["cross"]
                and row["restricted"]["union_hits"]
                == old[i]["restricted"]["union_hits"],
                "Control drift",
            )
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if i % 250 == 0:
                print("check", i, flush=True)
    for r, c in zip(rows, old, strict=True):
        r["archive"] = c["restricted"]
    report = summarize(rows, artists)
    require(report["cross"] == 1968, "Invalid denominator")
    with REPORT.open("x") as f:
        json.dump(
            {"fit": meta, "ledger": file_hash(path), **report},
            f,
            allow_nan=False,
            indent=2,
        )
        f.write("\n")
    print(report["cross_pass"], report["order_pass"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
