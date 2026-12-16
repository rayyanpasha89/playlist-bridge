"""Post hoc, read-only ledger checks and error slices. Never invoke a scorer."""

import json
from collections import Counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE, frozen_service
from deployment.quality.candidates import metadata
from deployment.quality.cohorts import digest, partition
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from mlops.bundle import require


def check():
    proof = json.loads((OUT / "evidence.json").read_text())
    other = json.loads((OUT / "exposure.json").read_text())
    run = proof["run"]
    s = frozen_service()
    _, cases, old, panel = partition(
        s.c.songs,
        s.c.summary["training_cutoff"],
        json.loads(FREEZE.read_text())["test_start"],
        True,
    )
    require(panel == run["panel"] and digest(old) == run["old"], "Panel identity")
    artists, _ = metadata(s.c.songs)
    counts, artists_counts, votes = {}, {}, Counter()
    totals = Counter()
    for name, qs in (("original", old), ("residual", cases)):
        path = ROOT / (name + ".private")
        require(file_hash(path) == run[name + "_hash"], "Ledger drift")
        with path.open() as stream:
            next(stream)
            for line, q in zip(stream, qs, strict=True):
                row = json.loads(line)
                require(row["key"] == digest(q), "Query order")
                a, b, c, d = q
                for method in (
                    ("boost", "rrf", "reference")
                    if name == "residual"
                    else ("boost", "rrf")
                ):
                    r = row[method]["mmr"]
                    ids = r["ids"]
                    hits, dcg = 0, 0
                    for slot, t in enumerate((b, c)):
                        ranking = ids[slot * 10 : slot * 10 + 10]
                        require(
                            len(set(ranking)) == 10
                            and min(ranking) >= 0
                            and max(ranking) < s.n
                            and not {a, d}.intersection(ranking),
                            "Invalid top ten",
                        )
                        if t in ranking:
                            hits += 1
                            dcg += 1 / np.log2(2 + ranking.index(t))
                    require(
                        hits == 2 * r["slot_hit10"]
                        and np.isclose(dcg / 2, r["ndcg10"]),
                        "Metric drift",
                    )
                if name != "residual":
                    continue
                for slot, target in enumerate((b, c)):
                    support = (
                        "unknown"
                        if target < 0
                        else ("tail" if target >= 10000 else "head")
                    )
                    group = "unresolved"
                    if target >= 0 and artists[a] and artists[d] and artists[target]:
                        group = (
                            "same"
                            if artists[target] in (artists[a], artists[d])
                            else "different"
                        )

                    def hit(method, j=slot, t=target, current=row):
                        return t in current[method]["mmr"]["ids"][10 * j : 10 * j + 10]

                    ref, boost = hit("reference"), hit("boost")
                    bucket = (
                        "shared"
                        if ref and boost
                        else "gain"
                        if boost
                        else "loss"
                        if ref
                        else "neither"
                    )
                    votes[bucket] += 1
                    for record in (
                        counts.setdefault(support, Counter()),
                        artists_counts.setdefault(group, Counter()),
                        totals,
                    ):
                        record.update(
                            positions=1,
                            union=int(bool(row["channels"][slot])),
                            reference=int(ref),
                            boost=int(boost),
                        )
    path = ROOT / "exp85.private"
    require(file_hash(path) == other["ledger"], "Display ledger drift")
    shifts = Counter()
    with path.open() as f:
        next(f)
        for line in f:
            row = json.loads(line)
            before, after = row["boost"], row["reserve"]
            require(
                before["display"][:8] == after["display"][:8]
                and before["recall"] == after["recall"],
                "Display drift",
            )
            delta = after["slot_hit10"] - before["slot_hit10"]
            shifts["gain" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    panel = proof["panels"]["residual"]
    require(
        sum(shifts.values()) == other["n"]
        and totals
        == Counter(
            positions=2 * panel["queries"],
            union=panel["union_hits"],
            reference=panel["routes"]["reference_mmr"]["hits10"],
            boost=panel["routes"]["boost_mmr"]["hits10"],
        ),
        "Reconciliation",
    )
    return {
        "support": counts,
        "artist": artists_counts,
        "first_positions": votes,
        "second_query_top10": shifts,
    }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
