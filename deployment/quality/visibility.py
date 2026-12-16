"""EXP-106. Read archived alternatives, without loading a model or generating songs."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.quality import cohorts, curator_audit
from deployment.quality.curator_audit import OUT, SECOND
from mlops.bundle import require

PROTOCOL = Path("docs/visible_recovery_protocol.md")
REPORT = OUT / "visibility.json"
EXPOSURE = OUT / "exposure.json"
ROUTES = ("reference", "boost", "reserve")


def visible(q, shown):
    """Repeated songs earn one hit. Missing targets never match each other."""
    a, b, c, d = q
    require(
        len(shown) == 10
        and all(type(i) is int and 0 <= i < 85051 and i not in (a, d) for i in shown),
        "Invalid displayed song",
    )
    pairs = list(zip(shown[::2], shown[1::2], strict=True))
    require(len(set(pairs)) == 5 and all(x != y for x, y in pairs), "Invalid pair")
    left, right = b in shown[::2], c in shown[1::2]
    exact = (b, c) in pairs
    return {
        **{
            f"by_{k}": int(b in shown[: 2 * k : 2] or c in shown[1 : 2 * k : 2])
            for k in range(1, 6)
        },
        "positions": left + right,
        "tail_positions": (left and b >= 10000) + (right and c >= 10000),
        "wrong_side_only": (b in shown and not left) + (c in shown and not right),
        "both_anywhere": int(b in shown and c in shown),
        "both_columns": int(left and right),
        "reversed_only": int((c, b) in pairs and not exact),
        "exact": int(exact),
        "tail_slates": int(any(i >= 10000 for i in shown)),
    }


def contrast(keys, changes):
    """Paired playlist success differences, sampling whole names."""
    ids = {}
    index = [ids.setdefault(k, len(ids)) for k in keys]
    m = len(ids)
    x = np.asarray(changes)
    require(
        m >= 10 and x.shape == (len(keys),) and np.isin(x, [-1, 0, 1]).all(),
        "Bad paired sample",
    )
    counts = np.bincount(index)
    total = np.bincount(index, weights=x)
    draw = np.random.default_rng(42).integers(m, size=(2000, m))
    samples = total[draw].sum(axis=1) / counts[draw].sum(axis=1)
    return {
        "wins": int(sum(x > 0)),
        "losses": int(sum(x < 0)),
        "ties": int(sum(x == 0)),
        "delta": float(x.mean()),
        "ci95": np.percentile(samples, [2.5, 97.5]).tolist(),
    }


def summarize(records):
    keys = [key for key, _ in records]
    result = {"playlists": len(keys), "clusters": len(set(keys))}
    for route in ROUTES:
        totals = Counter()
        for _, row in records:
            totals.update(row[route])
        result[route] = dict(totals)
    for model, base in (("boost", "reference"), ("reserve", "boost")):
        result[f"{model}_minus_{base}"] = contrast(
            keys, [r[model]["by_5"] - r[base]["by_5"] for _, r in records]
        )
    return result


def observe(q, row):
    require(row["key"] == cohorts.digest(q), "Query drift")
    before, after = row["boost"]["display"], row["reserve"]["display"]
    pos = row["position"]
    require(
        (pos in (-1, 0) or 6 <= pos <= 100)
        and before[:8] == after[:8]
        and (before != after) == (pos > 0)
        and (max(before) >= 10000) == (pos == 0)
        and (max(after) >= 10000) == (pos != -1),
        "Discovery drift",
    )
    observed = {}
    for name in ROUTES:
        old = row[name]
        curator_audit.verify_metrics(q, old)
        entry = visible(q, old["display"])
        require(
            entry["exact"] == old["exact5"]
            and entry["positions"] <= 2 * old["slot_hit10"]
            and entry["tail_slates"] == old["any_tail"]
            and len(set(old["display"])) == old["displayed_distinct_tracks"],
            "Display metrics disagree",
        )
        observed[name] = entry
    return observed


def audit():
    first = json.loads((OUT / "evidence.json").read_text())
    saved = json.loads(EXPOSURE.read_text())
    authors = json.loads(curator_audit.REPORT.read_text())
    require(
        file_hash(SECOND) == saved["ledger"] == authors["ledger_hashes"][1]
        and file_hash(cohorts.__file__) == first["fit"]["binding"]["cohorts.py"]
        and file_hash(curator_audit.__file__) == authors["source"]
        and file_hash(Path(__file__).with_name("exposure.py")) == saved["source"]
        and first["run"]["model"] == saved["model"],
        "Archive drift",
    )
    panel = list(curator_audit.recover(first["run"]["panel"], saved["panel"]))[1000:]
    all_rows, cross = [], []
    with SECOND.open() as f:
        require(
            json.loads(next(f)) == {k: saved[k] for k in ("model", "source", "panel")},
            "Header drift",
        )
        rows = [json.loads(line) for line in f]
    for (q, key, different), row in zip(panel, rows, strict=True):
        record = (key, observe(q, row))
        all_rows.append(record)
        if different:
            cross.append(record)
    groups = {"all": summarize(all_rows), "both_different": summarize(cross)}
    for label, prior in (("all", "second"), ("both_different", "second_different")):
        require(
            all(
                groups[label][k] == authors["groups"][prior][k]
                for k in ("playlists", "clusters")
            ),
            "Stratum drift",
        )
    require(
        len(rows) == saved["n"] == 1000
        and sum(r["boost"]["known_positions"] for r in rows) == saved["known"]
        and sum(r["position"] > 0 for r in rows) == saved["changed"],
        "Wrong cohort",
    )
    for name in ROUTES:
        base = saved[name]
        require(
            sum(r[name]["known_hits"] for r in rows) == base["hits"]
            and 2 * sum(r[name]["slot_hit10"] for r in rows) == base["hits10"]
            and groups["all"][name]["exact"] / len(rows) == base["exact5"]
            and groups["all"][name]["tail_slates"] / len(rows) == base["any_tail"],
            "Aggregate drift",
        )
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "archive": file_hash(EXPOSURE),
        "curator_check": file_hash(curator_audit.REPORT),
        "ledger": saved["ledger"],
        "draws": 2000,
        "seed": 42,
        "groups": groups,
    }


if __name__ == "__main__":
    result = audit()
    if REPORT.exists():
        require(result == json.loads(REPORT.read_text()), "Saved aggregate changed")
    else:
        with REPORT.open("x") as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(REPORT)
