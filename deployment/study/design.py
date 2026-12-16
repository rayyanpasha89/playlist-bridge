"""Validate the preassigned EXP-97 comparisons without opening a response database."""

import json
from collections import Counter
from pathlib import Path

from data_pipeline.aotm import file_hash
from deployment.study import deck
from mlops.bundle import require

OUTPUT = Path("experiments/results/quality_v1")
DESIGN = OUTPUT / "study_design.json"


def verified(path):
    """Reject a different first deck as well as changes during a session."""
    require(not path.is_symlink(), "Unexpected study file")
    data, stamp = deck.load(path)
    require(stamp == json.loads(DESIGN.read_text())["deck_sha256"], "Deck mismatch")
    return data, stamp


def audit():
    data, stamp = verified(deck.DECK)
    proof = json.loads((OUTPUT / "exposure.json").read_text())
    require(
        data["source"] == file_hash(deck.__file__)
        and all(data[k] == proof[k] for k in ("ledger", "panel")),
        "Validation source mismatch",
    )
    sides = {group: Counter() for group in deck.GROUPS}
    endpoints = set()
    for pack in data["packs"]:
        counts = Counter()
        left = 0
        for item in pack:
            a, b = item["arms"]
            group = b if a == "boost" else a
            require(group in sides and "boost" in (a, b), "Invalid comparison")
            counts[group] += 1
            left += int(a == "boost")
            sides[group]["A" if a == "boost" else "B"] += 1
            x, y = item["paths"]
            labels = [
                tuple(data["labels"][str(i)].strip() for i in path) for path in (x, y)
            ]
            require(
                x[::3] == y[::3]
                and labels[0] != labels[1]
                and all(len(p) == len(set(p)) == 4 for p in (x, y, *labels))
                and all(all(seq) for seq in labels),
                "Invalid blinded paths",
            )
            endpoints.add(tuple(x[::3]))
        require(
            counts == {"reference": 4, "opener": 3, "history": 3} and left == 5,
            "Allocation mismatch",
        )
    require(len(endpoints) == 200, "Repeated endpoints")
    return {
        "deck_sha256": stamp,
        "packs": len(data["packs"]),
        "unique_endpoint_pairs": len(endpoints),
        "assigned_challenger_side": sides,
    }


if __name__ == "__main__":
    result = audit()
    require(result == json.loads(DESIGN.read_text()), "Study changed")
    print(json.dumps(result, indent=2))
