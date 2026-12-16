"""Show one checked classroom replay. No song identities, answers or live clients."""

import argparse
import math

from data_pipeline.aotm import file_hash
from deployment.sprint import classroom_display as audit
from deployment.sprint.archive_trace import POLICIES, REPORT, bindings
from deployment.sprint.scorecard import read
from mlops.bundle import require
from retrieval.release_policy import order_pairs


def render(row, policy, number):
    policy_row = row[policy]
    aliases = {}
    for method in ("mmr", "blend", "capped", "logistic_mmr"):
        for path in row[method]["slate"]:
            for item in path["path"][1:3]:
                aliases.setdefault(item, f"S{len(aliases) + 1}")
    lines = [
        "Playlist Bridge  |  Archived classroom inputs  |  Offline CPU",
        f"Example {number} of 450  |  {policy}  |  100 candidates per column",
        "A and D are fixed. Song aliases stay fixed across policies for this example.",
        "Directed counts use training data. Zero means no observed transition.",
        "BM25 and HNSW use saved ranks. Graph ranks use verified local neighbours.",
        "",
        "Row   Bridge             A-B / B-C / C-D      Original pair rank",
    ]
    orders = order_pairs(policy_row["ordered"])[:100].tolist()
    for j, item in enumerate(policy_row["slate"], 1):
        middle = item["path"][1:3]
        b, c = [aliases[x] for x in middle]
        counts = " / ".join(str(int(x)) for x in item["counts"])
        lines.append(
            f" {j}    A → {b} → {c} → D      {counts:<22} {orders.index(middle) + 1}"
        )
    lines.extend(["", "First alternative  |  Smaller ranks are better"])
    first = policy_row["slate"][0]
    for slot, ev in enumerate(first["evidence"]):
        item = first["path"][slot + 1]
        routes = "   ".join(
            f"{key} {int(ev['routes'][key]) if key in ev['routes'] else '—'}"
            for key in audit.CHANNELS
        )
        rank = policy_row["ordered"][slot].index(item) + 1
        lines.append(
            f"{aliases[item]}   {routes}   →   RRF {int(ev['rank'])}   →   heavy rank {rank}  ({ev['score']:.4f})"
        )
        if ev["parts"] is not None:
            require(
                math.isclose(sum(ev["parts"]), ev["score"], abs_tol=1e-12),
                "Invalid explanation",
            )
            parts = zip(
                ("MLP", "Curators", "Tags", "Cornac", "RRF"), ev["parts"], strict=True
            )
            lines.append("     " + "  ".join(f"{k} {v:.4f}" for k, v in parts))
    lines.append(
        "A dash means absent from that list. The score does not predict listener preference."
    )
    return "\n".join(lines)


def example(number, policy):
    require(1 <= number <= 450 and policy in POLICIES, "Unknown example or policy")
    saved = audit.archive()
    proof = read(REPORT)
    require(
        proof["trace"] == audit.SEALED
        and proof["bindings"] == bindings()
        and proof["source"] == file_hash(audit.__file__)
        and len(saved["rows"]) == 450,
        "Unverified trace",
    )
    return render(saved["rows"][number - 1], policy, number)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", type=int, default=1)
    parser.add_argument("--policy", choices=POLICIES, default="mmr")
    args = parser.parse_args()
    try:
        print(example(args.example, args.policy))
    except (OSError, TypeError, ValueError, LookupError, RuntimeError):
        print("Archived example unavailable. Use the checked Day 13 table.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
