"""EXP-118. Describe all archived requests by what is known before inference."""

import csv
import json
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.quality import cohorts, storage
from deployment.quality import curator_audit as old
from mlops.bundle import require

PROTOCOL = Path("docs/endpoint_support_protocol.md")
REPORT = old.OUT / "endpoint_support.json"


def interval(keys, positive, recall):
    """Ratio difference. Resample each creator once per draw across both groups."""
    groups = {}
    ids = [groups.setdefault(k, len(groups)) for k in keys]
    n = len(groups)
    mask = np.asarray(positive, dtype=bool)
    values = np.asarray(recall, dtype=float)
    require(
        n >= 10
        and mask.shape == values.shape == (len(keys),)
        and 0 < mask.sum() < len(mask),
        "Missing support",
    )
    sizes = np.column_stack([np.bincount(ids, weights=m) for m in (mask, ~mask)])
    sums = np.column_stack(
        [np.bincount(ids, weights=values * m) for m in (mask, ~mask)]
    )
    take = np.random.default_rng(42).integers(n, size=(2000, n))
    denominators = sizes[take].sum(axis=1)
    require(np.all(denominators > 0), "Empty bootstrap group")
    means = sums[take].sum(axis=1) / denominators
    return {
        "difference": float(values[mask].mean() - values[~mask].mean()),
        "ci95": np.percentile(means[:, 0] - means[:, 1], [2.5, 97.5]).tolist(),
    }


def summarize(rows):
    out: dict = {}
    for name, x in (
        ("all", rows),
        ("shared", [r for r in rows if r[1]]),
        ("unseen_pair", [r for r in rows if not r[1]]),
    ):
        require(len(x) > 0, "Empty cohort")
        entry = {
            "requests": len(x),
            "share": len(x) / len(rows),
            "known_positions": sum(r[2] for r in x),
            "same_known_artist": sum(r[3] for r in x),
            "both_head": sum(r[4] for r in x),
            "mean_endpoint_support": float(np.mean([r[5] for r in x])),
        }
        for i, method in enumerate(("reference", "boost")):
            metrics = np.mean([r[6][i] for r in x], axis=0)
            entry[method] = dict(zip(old.METRICS, metrics.tolist(), strict=True))
        out[name] = entry
    out["boost_recall_difference"] = interval(
        [r[0] for r in rows], [r[1] for r in rows], [r[6][1][0] for r in rows]
    )
    return out


def run():
    require(not REPORT.exists(), "Preserve support audit")
    first = json.loads((old.OUT / "evidence.json").read_text())["run"]
    second = json.loads((old.OUT / "exposure.json").read_text())
    require(
        file_hash(old.SCORES) == first["residual_hash"]
        and file_hash(old.SECOND) == second["ledger"]
        and first["model"] == second["model"]
        and file_hash(old.__file__) == json.loads(old.REPORT.read_text())["source"],
        "Archive drift",
    )
    cases = list(old.recover(first["panel"], second["panel"]))
    with old.CATALOG.open(newline="") as f:
        artists = [r["artist_id"] for r in csv.DictReader(f)]
    mat = storage.load().T.tocsr()
    freq = np.diff(mat.indptr)
    rows = []
    for i, (path, proof) in enumerate(((old.SCORES, first), (old.SECOND, second))):
        with path.open() as f:
            header = json.loads(next(f))
            require(
                all(header[k] == proof[k] for k in ("source", "model", "panel")),
                "Header drift",
            )
            for (q, key, _), line in zip(
                cases[1000 * i : 1000 * (i + 1)], f, strict=True
            ):
                a, _, _, d = q
                shared = bool(mat[a].multiply(mat[d]).nnz)
                same = bool(artists[a] and artists[a] == artists[d])
                row = json.loads(line)
                require(row["key"] == cohorts.digest(q), "Alignment drift")
                paired = [
                    old.verify_metrics(q, row[k] if i else row[k]["mmr"])
                    for k in ("reference", "boost")
                ]
                rows.append(
                    (
                        key,
                        shared,
                        sum(t >= 0 for t in q[1:3]),
                        same,
                        max(a, d) < 2500,
                        (freq[a] + freq[d]) / 2,
                        paired,
                    )
                )
    groups = {
        "first": summarize(rows[:1000]),
        "second": summarize(rows[1000:]),
        "pooled": summarize(rows),
    }
    pop = groups["pooled"]
    require(
        len(rows) == 2000
        and pop["all"]["boost"]["recall"] == 0.1595
        and pop["all"]["reference"]["recall"] == 0.118,
        "Population drift",
    )
    gate = (
        min(pop[k]["requests"] for k in ("shared", "unseen_pair")) >= 100
        and pop["boost_recall_difference"]["ci95"][0] > 0
        and all(g["boost_recall_difference"]["difference"] > 0 for g in groups.values())
    )
    payload = json.dumps(
        {
            "source": file_hash(__file__),
            "protocol": file_hash(PROTOCOL),
            "supports_message": gate,
            "ledgers": [first["residual_hash"], second["ledger"]],
            "membership": file_hash(storage.PATH),
            **groups,
        },
        indent=2,
        allow_nan=False,
    )
    with REPORT.open("x") as f:
        print(payload, file=f)
    print(pop)


if __name__ == "__main__":
    run()
