"""Post hoc loss accounting from saved output only. No scoring or model selection."""

import itertools
import json
from collections import Counter

from scipy.stats import binomtest

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE, frozen_service
from deployment.quality.cohorts import digest, partition
from deployment.quality.exposure import build
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from mlops.bundle import require


def events(q, row, first, edges):
    a, b, c, d = q
    record = row["boost"]["mmr"] if first else row["boost"]
    both = b >= 0 and c >= 0
    joint = bool(record["joint"])
    exact = bool(record["exact5"])
    require(
        record["known_positions"] == int(b >= 0) + int(c >= 0)
        and joint == (record["known_hits"] == 2)
        and exact <= joint <= both,
        "Nested events",
    )
    result = {
        "queries": 1,
        "warm_pair": int(both),
        "joint100": int(joint),
        "exact5": int(exact),
        "exact10": int(record["exact10"]),
        "hits10": int(2 * record["slot_hit10"]),
        "hits100": record["known_hits"],
    }
    if both:
        adjacent = [edges[a, b] > 0, edges[b, c] > 0, edges[c, d] > 0]
        result.update(
            seen_middle=int(adjacent[1]),
            all_links_seen=int(all(adjacent)),
            no_link_seen=int(not any(adjacent)),
            joint_seen_middle=int(joint and adjacent[1]),
            exact_seen_middle=int(exact and adjacent[1]),
        )
    if first:
        union = all(row["channels"])
        require(joint <= union <= both, "Union mismatch")
        result["joint_union"] = int(union)
        ranks = record["ids"]
        require(len(ranks) == 20, "Distinct ranks")
        hits = [b in ranks[:10], c in ranks[10:]]
        require(sum(hits) == result["hits10"], "Ranking mismatch")
        result["both_top10"] = int(all(hits))
        result["any_top10"] = int(any(hits))
    else:
        shown = record["display"]
        left, right = shown[::2], shown[1::2]
        require(
            len(shown) == 10 and exact == ((b, c) in zip(left, right, strict=True)),
            "Display mismatch",
        )
        result.update(
            display_both_separate=int(b in left and c in right and not exact),
            display_any=int(b in left or c in right),
        )
    return result


def losses(counts):
    gates = ["queries", "warm_pair"]
    if "joint_union" in counts:
        gates.append("joint_union")
    gates.extend(["joint100", "exact5"])
    missing = {}
    for before, after in itertools.pairwise(gates):
        missing[before + "_to_" + after] = counts[before] - counts[after]
    require(
        min(missing.values()) >= 0
        and sum(missing.values()) + counts["exact5"] == counts["queries"],
        "Bad funnel",
    )
    return missing


def summarize(qs, path, first, edges, expected):
    counts = Counter()
    with path.open() as f:
        head = json.loads(next(f))
        require(
            digest(qs) == (head["panel"]["sha256"] if first else head["panel"]),
            "Panel hash",
        )
        for q, line in zip(qs, f, strict=True):
            r = json.loads(line)
            require(digest(q) == r["key"], "Misaligned query")
            counts.update(events(q, r, first, edges))
    n = counts["queries"]
    require(
        n == 1000
        and counts["hits10"] == expected["hits10"]
        and counts["hits100"] == expected["hits"]
        and counts["joint100"] == round(n * expected["joint"])
        and counts["exact5"] == round(n * expected["exact5"]),
        "Prior evidence drift",
    )
    ci = binomtest(counts["exact5"], n).proportion_ci(method="exact")
    return {
        "counts": dict(counts),
        "lost_pairs": losses(counts),
        "exact5_binomial95": [ci.low, ci.high],
    }


def main():
    first = json.loads((OUT / "evidence.json").read_text())
    second = json.loads((OUT / "exposure.json").read_text())
    one, two = ROOT / "residual.private", ROOT / "exp85.private"
    require(
        file_hash(one) == first["run"]["residual_hash"]
        and file_hash(two) == second["ledger"]
        and first["run"]["model"] == second["model"],
        "Private ledger drift",
    )
    service = frozen_service()
    _, qs, _, panel = partition(
        service.c.songs,
        service.c.summary["training_cutoff"],
        json.loads(FREEZE.read_text())["test_start"],
        True,
    )
    require(panel == first["run"]["panel"], "First panel changed")
    _, later = build(service)
    require(digest(later) == second["panel"], "Second panel changed")
    report = {
        "first": summarize(
            qs,
            one,
            True,
            service.c.edges,
            first["panels"]["residual"]["routes"]["boost_mmr"],
        ),
        "second": summarize(later, two, False, service.c.edges, second["boost"]),
    }
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
