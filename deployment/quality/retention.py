"""EXP-89. Partner support before K100, on the EXP-88 internal training check."""

import json
import pickle
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import context_check
from deployment.quality.cohorts import digest
from deployment.quality.context_fit import ROOT, inputs
from deployment.quality.evaluate import assess
from deployment.quality.report import METRICS, OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import exposure_summary
from mlops.bundle import require

PROTOCOL = Path("docs/pair_retention_protocol.md")
PRIVATE = ROOT.parent / "exp89"
REPORT = OUT / "retention.json"


def select(u, ordered, opposite):
    """Use only prefix membership and the original orders. Never feed back new ranks."""
    for listing in (ordered, opposite):
        require(
            len(listing) >= 100
            and min(listing) >= 0
            and max(listing) < u.s.n
            and len(set(listing)) == len(listing),
            "Invalid input order",
        )
    ids, partners = ordered[50:200], opposite[:20]
    counts = (u.t[ids] @ u.t[partners].T).toarray().astype(float)
    counts[ids[:, None] == partners] = 0
    denom = (u.pop[ids, None] + 3) * (u.pop[partners] + 3) * np.arange(1, 21)
    support = (counts / np.sqrt(denom)).sum(axis=1)
    support[np.count_nonzero(counts, axis=1) < 2] = 0
    require(np.isfinite(support).all() and np.all(support >= 0), "Invalid support")
    adjusted = np.arange(51, 51 + len(ids)) - 60 * support / (0.1 + support)
    return np.concatenate([ordered[:50], ids[np.argsort(adjusted, kind="stable")[:50]]])


def orders(ctx, model, a, d):
    slots = list(ctx.u.generate(a, d))
    ids, features = zip(
        *((i[old], x[old]) for i, old, x in ctx.expand(a, d, slots)), strict=True
    )
    scores = model.decision_function(np.concatenate(features))
    require(np.isfinite(scores).all(), "Invalid logits")
    return [
        i[np.argsort(-s, kind="stable")]
        for i, s in zip(ids, np.split(scores, [len(ids[0])]), strict=True)
    ]


def record(ctx, artists, q, full, pools, elapsed):
    a, b, c, d = q
    row = assess(ctx.u.s, artists, q, pools, elapsed)["mmr"]
    targets = b, c
    cross = [context_check.different(ctx.u, a, d, t) for t in targets]
    hits = sum(t in ids for t, ids in zip(targets, full, strict=True))
    row.update(
        candidates=sum(map(len, full)),
        union_hits=hits,
        union_joint=int(hits == 2),
        cross_hits=sum(
            ok and t in ids for ok, t, ids in zip(cross, targets, pools, strict=True)
        ),
        cross_top10=sum(
            ok and t in row["ids"][j * 10 : j * 10 + 10]
            for j, (ok, t) in enumerate(zip(cross, targets, strict=True))
        ),
    )
    return row


def verify(row, old):
    require(
        row.keys() == old.keys()
        and all(row[k] == old[k] for k in old if k != "local_ms"),
        "EXP-88 control mismatch",
    )


def observe(ctx, model, artists, q, old):
    a, b, c, d = q
    started = perf_counter()
    full = orders(ctx, model, a, d)
    base = [ids[:100] for ids in full]
    generation = (perf_counter() - started) * 1000
    verify(record(ctx, artists, q, full, base, generation), old)
    started = perf_counter()
    pools = [select(ctx.u, full[j], full[1 - j]) for j in (0, 1)]
    extra = (perf_counter() - started) * 1000
    new = record(ctx, artists, q, full, pools, generation + extra)
    ranks, replacements = [], []
    for t, ids, pool in zip((b, c), full, pools, strict=True):
        require(
            np.array_equal(pool[:50], ids[:50]) and set(pool) <= set(ids[:200]),
            "Budget drift",
        )
        rank = int(np.flatnonzero(ids == t)[0]) + 1 if t in ids else 0
        ranks.append([rank, t in pool])
        replacements.append(len(set(pool) - set(ids[:100])))
    return {
        "key": digest(q),
        "new": new,
        "ranks": ranks,
        "replacements": replacements,
        "extra_ms": extra,
    }


def summarize(rows, control, artists):
    require(len(rows) == len(control) > 0, "Incomplete retention check")
    new = [r["new"] for r in rows]
    exposure = Counter(i for row in new for i in row["ids"])
    report = {
        "queries": len(rows),
        **{k: float(np.mean([r[k] for r in new])) for k in METRICS},
        **{
            k: sum(r[k] for r in new)
            for k in ("known_hits", "union_joint", "cross_hits", "cross_top10")
        },
        **exposure_summary(exposure, artists),
        "joint_count": round(sum(r["joint"] for r in new)),
        "exact5_count": round(sum(r["exact5"] for r in new)),
        "hits10": round(sum(2 * r["slot_hit10"] for r in new)),
        "extra_ms": percentiles([r["extra_ms"] for r in rows]),
        "local_ms": percentiles([r["local_ms"] for r in new]),
        "positions_replaced": sum(sum(r["replacements"]) for r in rows),
        "changed_top10_lists": sum(
            r["ids"] != c["ids"] for r, c in zip(new, control, strict=True)
        ),
    }
    changes = Counter()
    flow = Counter()
    for row, c in zip(rows, control, strict=True):
        require(
            sum(0 < rank <= 100 for rank, _ in row["ranks"]) == c["known_hits"]
            and sum(hit for _, hit in row["ranks"]) == row["new"]["known_hits"],
            "Position drift",
        )
        if c["union_joint"]:
            flow[f"{c['known_hits']}_to_{row['new']['known_hits']}"] += 1
        for rank, hit in row["ranks"]:
            if hit != (0 < rank <= 100):
                require(51 <= rank <= 200, "Out of bounds change")
                changes[str(rank)] += 1
    report.update(
        changed_target_original_ranks=dict(changes), reachable_flow=dict(flow)
    )
    for key in ("joint", "recall", "precision10", "ndcg10", "exact5"):
        delta = [r[key] - c[key] for r, c in zip(new, control, strict=True)]
        report[key + "_change"] = {
            **paired(delta),
            "wins": sum(x > 0 for x in delta),
            "losses": sum(x < 0 for x in delta),
            "ties": delta.count(0),
        }
    report["criterion_met"] = bool(
        report["joint_change"]["ci95"][0] > 0
        and report["recall_change"]["mean"] >= 0
        and report["ndcg10_change"]["mean"] >= 0
    )
    return report


def run():
    require(not REPORT.exists(), "Preserve completed evidence")
    proof = json.loads((OUT / "context.json").read_text())
    archive = ROOT / "check.private"
    model_path = ROOT / "expanded.private"
    require(
        file_hash(archive) == proof["ledger"]
        and file_hash(model_path) == proof["fit"]["expanded"]["sha256"]
        and file_hash(context_check.__file__) == proof["source"],
        "Reference drift",
    )
    ctx, _, queries, info = inputs()
    require(info == proof["fit"]["config"], "Feature drift")
    with archive.open() as f:
        header = json.loads(next(f))
        saved = [json.loads(line) for line in f]
    require(
        header == {"fit": file_hash(ROOT / "fit.json"), "check": proof["source"]}
        and len(queries) == len(saved) == proof["queries"]
        and all(digest(q) == r["key"] for q, r in zip(queries, saved, strict=True)),
        "Query drift",
    )
    with model_path.open("rb") as f:
        model = pickle.load(f)
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    binding = {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "reference": file_hash(OUT / "context.json"),
    }
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    ledger = PRIVATE / "retention.private"
    if not ledger.exists():
        with ledger.open("x") as f:
            print(json.dumps(binding), file=f)
    with ledger.open() as f:
        require(json.loads(next(f)) == binding, "Unmatched run")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(saved)
        and all(r["key"] == saved[i]["key"] for i, r in enumerate(rows)),
        "Checkpoint drift",
    )
    control = [r["restricted"] for r in saved]
    with ledger.open("a") as f:
        for i in range(len(rows), len(queries)):
            row = observe(ctx, model, artists, queries[i], control[i])
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            rows.append(row)
            if i % 250 == 0:
                print("matched", i + 1, flush=True)
    report = summarize(rows, control, artists)
    with REPORT.open("x") as f:
        json.dump(
            {**binding, "ledger": file_hash(ledger), **report},
            f,
            indent=2,
            allow_nan=False,
        )
        f.write("\n")
    print(report["joint_change"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
