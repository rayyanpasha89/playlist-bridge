"""Local, private validation-only presentation material. No listener data."""

import hashlib
import json
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.quality.cohorts import digest
from deployment.quality.report import OUT
from mlops.bundle import require

ROOT = Path("artifacts/listening")
DECK = ROOT / "deck.private"
GROUPS = ("reference", "opener", "history")


def prepare():
    from deployment.quality.exposure import ROOT as FIT
    from deployment.quality.exposure import build
    from deployment.sprint.host import application
    from retrieval.release_policy import order_pairs, pools_for

    require(not DECK.exists(), "Preserve the existing study")
    proof = json.loads((OUT / "exposure.json").read_text())
    path = FIT / "exp85.private"
    require(file_hash(path) == proof["ledger"], "Study source changed")
    app = application()
    _, queries = build(app.service)
    require(digest(queries) == proof["panel"], "Wrong validation cohort")
    with path.open() as f:
        next(f)
        rows = [json.loads(line) for line in f]
    require(
        len(rows) == len(queries) == 1000
        and all(digest(q) == r["key"] for q, r in zip(queries, rows, strict=True)),
        "Unmatched queries",
    )
    rng = np.random.default_rng(42)
    packs = []
    labels = {}
    rejected = 0
    for i in rng.permutation(len(rows)):
        a, b, c, d = queries[i]
        if min(a, b, c, d) < 0:
            continue
        options = {
            "history": [b, c],
            "opener": order_pairs(pools_for(app.service, a, d, 100, "opener"))[
                0
            ].tolist(),
            **{name: rows[i][name]["display"][:2] for name in ("boost", "reference")},
        }
        require(
            all(
                len({a, *pair, d}) == 4 and all(0 <= x < app.service.n for x in pair)
                for pair in options.values()
            ),
            "Invalid presentation",
        )
        if len(
            {tuple(app.labels[x] for x in v) for v in options.values()}
        ) < 4 or not all(
            app.labels[x].strip() for v in options.values() for x in (a, *v, d)
        ):
            rejected += 1
            continue
        if not packs or len(packs[-1]) == 10:
            packs.append([])
            groups = rng.permutation(
                ["reference"] * 4 + ["opener"] * 3 + ["history"] * 3
            )
            sides = rng.permutation([0, 1] * 5)
        j = len(packs[-1])
        group = str(groups[j])
        arms = [group, "boost"] if sides[j] else ["boost", group]
        paths = [[a, *options[arm], d] for arm in arms]
        labels.update({str(x): app.labels[x] for route in paths for x in route})
        packs[-1].append({"arms": arms, "paths": paths})
        if len(packs) == 20 and j == 9:
            break
    require(len(packs) == 20 and all(len(p) == 10 for p in packs), "Insufficient cases")
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with DECK.open("x") as f:
        json.dump(
            {
                "ledger": proof["ledger"],
                "panel": proof["panel"],
                "source": file_hash(__file__),
                "labels": labels,
                "packs": packs,
            },
            f,
        )
    print(
        "Prepared 20 packs of 10 comparisons. Exclusions for identical labels or missing text",
        rejected,
    )


def load(path):
    data = path.read_bytes()
    deck = json.loads(data)
    require(
        len(deck["packs"]) == 20 and all(len(p) == 10 for p in deck["packs"]),
        "Incomplete deck",
    )
    return deck, hashlib.sha256(data).hexdigest()


def audio(folder, task):
    """Provide both complete routes or no audio. No URLs or caller-supplied paths."""
    allow = folder / "rights.private"
    if not allow.exists():
        return {}
    rights = json.loads(allow.read_text())
    clips = {}
    for i in {x for seq in task["paths"] for x in seq}:
        require(type(i) is int and i >= 0, "Invalid track")
        item = rights.get(str(i), {})
        path = folder / f"{i}.mp3"
        if (
            item.get("permitted") is not True
            or not item.get("transcript")
            or path.is_symlink()
            or not path.is_file()
        ):
            return {}
        require(0 < path.stat().st_size <= 3_000_000, "Preview size")
        blob = path.read_bytes()
        require(hashlib.sha256(blob).hexdigest() == item["sha256"], "Preview changed")
        clips[i] = (blob, item["transcript"])
    return clips


if __name__ == "__main__":
    prepare()
