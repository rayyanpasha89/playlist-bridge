"""Recover missing stage ranks on EXP-84 validation only. No fit or policy search."""

import itertools
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE, frozen_service
from deployment.quality.candidates import Union, metadata
from deployment.quality.cohorts import digest, partition
from deployment.quality.evaluate import model_and_info
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from deployment.sprint.scorecard import paired
from evaluation.charter_metrics import query_metrics
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs

PRIVATE = Path("artifacts/quality/funnel")
REPORT = OUT / "stage_losses.json"


def position(values, target):
    loc = np.flatnonzero(values == target)
    return int(loc[0]) + 1 if len(loc) else 0


def classify(u, a, d, t):
    if t < 0:
        return "outside_catalog"
    if not all(u.known[i] for i in (a, d, t)):
        return "missing_artist"
    return "same" if u.artist[t] in (u.artist[a], u.artist[d]) else "different"


def recover(union, model, artists, q, row):
    a, b, c, d = q
    require(row["key"] == digest(q), "Query order")
    slots = list(union.generate(a, d))
    scores = model.decision_function(np.concatenate([x[2] for x in slots]))
    require(np.isfinite(scores).all(), "Invalid score")
    ranked = []
    signals = []
    for j, ((ids, rrf, _), part, t) in enumerate(
        zip(slots, np.split(scores, [len(slots[0][0])]), (b, c), strict=True)
    ):
        order = ids[np.argsort(-part, kind="stable")]
        require(
            len(order) == row["sizes"][j] and (t in order) == bool(row["channels"][j]),
            "Union mismatch",
        )
        ranked.append(order[:100])
        signals.append(
            {
                "artist": classify(union, a, d, t),
                "support": "unknown" if t < 0 else ("tail" if t >= 10000 else "head"),
                "rank": position(order, t),
                "rrf": position(ids[np.argsort(-rrf, kind="stable")], t),
            }
        )
    raw = order_pairs(ranked, 100)
    mmr = artist_mmr(raw, artists, 0.25)
    result = {"key": row["key"], "slots": signals}
    for label, pairs in (("raw", raw), ("mmr", mmr)):
        metrics, ids = query_metrics(
            (b, c), ranked, pairs, artists, union.s.c.popularity
        )
        prior = row["boost"][label]
        require(
            ids == prior["ids"] and all(v == prior[k] for k, v in metrics.items()),
            "Original results changed",
        )
        result[label] = position(np.all(pairs == np.array([b, c]), axis=1), True)
        for j, t in enumerate((b, c)):
            signals[j][label] = position(np.asarray(ids[10 * j : 10 * j + 10]), t)
            signals[j][label + "_display"] = position(pairs[:5, j], t)
    require(
        sum(0 < s["rrf"] <= 100 for s in signals) == row["rrf"]["raw"]["known_hits"],
        "RRF mismatch",
    )
    return result


def summarize(rows):
    counts = Counter()
    groups = {}
    contrasts = []
    for row in rows:
        slots = row["slots"]
        joints = []
        for s in slots:
            rank = s["rank"]
            rrf = 0 < s["rrf"] <= 100
            keep = 0 < rank <= 100
            require(
                bool(rank) == bool(s["rrf"]) and (not s["mmr"] or keep),
                "Unreachable target",
            )
            for name in ("all", s["artist"], "support_" + s["support"]):
                group = groups.setdefault(name, Counter())
                group.update(
                    n=1,
                    known=int(s["artist"] != "outside_catalog"),
                    union=int(rank > 0),
                    rrf100=int(rrf),
                    boost100=int(keep),
                    gain=int(keep and not rrf),
                    loss=int(rrf and not keep),
                    rank101_200=int(100 < rank <= 200),
                    rank_over200=int(rank > 200),
                    independent10=int(0 < rank <= 10),
                    raw10=int(bool(s["raw"])),
                    mmr10=int(bool(s["mmr"])),
                    raw_display=int(bool(s["raw_display"])),
                    display=int(bool(s["mmr_display"])),
                )
        for key in ("rrf", "rank"):
            joints.append(int(all(0 < s[key] <= 100 for s in slots)))
        contrasts.append(joints[1] - joints[0])
        require(
            bool(row["raw"]) == bool(row["mmr"]) == bool(joints[1]),
            "Pair construction mismatch",
        )
        top = 0 < row["raw"] <= 100
        raw = 0 < row["raw"] <= 5
        show = 0 < row["mmr"] <= 5
        require(not show or top, "MMR exceeded shortlist")
        counts.update(
            n=1,
            known=int(all(s["artist"] != "outside_catalog" for s in slots)),
            union=int(all(s["rank"] for s in slots)),
            rrf100=joints[0],
            boost100=joints[1],
            either100=int(any(0 < s["rank"] <= 100 for s in slots)),
            both_independent10=int(all(0 < s["rank"] <= 10 for s in slots)),
            constructed=int(row["raw"] > 0),
            shortlist100=int(top),
            raw5=int(raw),
            mmr5=int(show),
            rescued=int(show and not raw),
            displaced=int(raw and not show),
            both_displayed=int(all(s["mmr_display"] for s in slots)),
            either_displayed=int(any(s["mmr_display"] for s in slots)),
        )
    funnel = ["n", "known", "union", "boost100", "constructed", "shortlist100", "mmr5"]
    lost = {y: counts[x] - counts[y] for x, y in itertools.pairwise(funnel)}
    require(
        min(lost.values()) >= 0 and sum(lost.values()) + counts["mmr5"] == len(rows),
        "Failure accounting",
    )
    return {
        "pairs": counts,
        "pair_losses_at": lost,
        "positions": groups,
        "boost_minus_rrf_joint": {
            **paired(contrasts),
            "wins": contrasts.count(1),
            "losses": contrasts.count(-1),
        },
    }


def main():
    require(not REPORT.exists(), "Preserve completed audit")
    started = perf_counter()
    evidence = json.loads((OUT / "evidence.json").read_text())["run"]
    ledger = ROOT / "residual.private"
    require(
        file_hash(ledger) == evidence["residual_hash"]
        and file_hash(ROOT / "model.private") == evidence["model"],
        "Artifact drift",
    )
    s = frozen_service("mps")
    model, _ = model_and_info()
    matrix, cases, _, panel = partition(
        s.c.songs,
        s.c.summary["training_cutoff"],
        json.loads(FREEZE.read_text())["test_start"],
        True,
    )
    require(panel == evidence["panel"], "Unmatched validation")
    union = Union(s, matrix, metadata(s.c.songs))
    artists = [str(a).strip().casefold() or "unknown" for a in s.c.artists]
    with ledger.open() as f:
        next(f)
        originals = [json.loads(line) for line in f]
    require(len(originals) == len(cases) == 1000, "Input size")
    PRIVATE.mkdir(mode=0o700, exist_ok=True, parents=True)
    path = PRIVATE / "ranks.private"
    binding = {
        "source": file_hash(__file__),
        "reference": file_hash(ledger),
        "model": evidence["model"],
    }
    if not path.exists():
        with path.open("x") as f:
            print(json.dumps(binding), file=f)
    with path.open() as f:
        require(json.loads(next(f)) == binding, "Input mismatch")
        rows = [json.loads(line) for line in f]
    require(
        len(rows) <= len(cases)
        and all(r["key"] == digest(cases[i]) for i, r in enumerate(rows)),
        "Checkpoint drift",
    )
    with path.open("a") as f:
        for i in range(len(rows), len(cases)):
            row = recover(union, model, artists, cases[i], originals[i])
            print(json.dumps(row), file=f, flush=True)
            rows.append(row)
    result = summarize(rows)
    with REPORT.open("x") as f:
        json.dump(
            {
                **binding,
                **result,
                "derived": file_hash(path),
                "wall_seconds": perf_counter() - started,
            },
            f,
            indent=2,
            allow_nan=False,
        )
        f.write("\n")
    print(result["pairs"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
