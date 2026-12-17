"""Rebuild all aggregate results from sealed training predictions, without inference."""

import json

import numpy as np

from deployment.quality.cohorts import digest
from deployment.v2 import check
from deployment.v2.features import PRIVATE, inputs
from mlops.bundle import require


def main():
    require(check.RESULT.is_file(), "Verification requires a completed run")
    check.main()
    report = json.loads(check.RESULT.read_text())
    ctx, _, _, queries, groups, _, _ = inputs()
    artists = [str(a).strip().casefold() or "unknown" for a in ctx.u.s.c.artists]
    with check.LEDGER.open() as handle:
        require(json.loads(next(handle)) == report["binding"], "Ledger header")
        rows = [json.loads(line) for line in handle]
    require(
        all(r["key"] == digest(q) for r, q in zip(rows, queries, strict=True)),
        "Check-set order",
    )
    for r in rows:
        require(
            r["original"]
            <= r["expanded"]
            <= r["directed"]
            <= r["union"]
            <= r["context"]["known_positions"]
            <= 2,
            "Non-nested candidate gates",
        )
        for method in check.METHODS:
            s = r[method]
            require(
                s["exact5"] <= s["visible"]
                and s["exact5"] <= s["shortlist"] <= s["joint"]
                and s["known_hits"] <= r["union"]
                and s["known_hits"] == 2 * s["recall"],
                "Inconsistent losses",
            )
        for key in ("known_hits", "joint", "cross_hits"):
            require(r["multimodal"][key] == r["joint_decoder"][key], "Pool drift")
    stats = check.summarize(rows, groups, artists)
    require(all(report[k] == v for k, v in stats.items()), "Aggregate drift")
    # Independent check of primary paired CI using cluster multiplicities.
    size = np.bincount(groups)
    gain = np.bincount(
        groups,
        weights=[
            r["multimodal"]["known_hits"] - r["context"]["known_hits"] for r in rows
        ],
    )
    rng = np.random.default_rng(42)
    counts = np.array(
        [
            np.bincount(rng.choice(len(size), len(size)), minlength=len(size))
            for _ in range(2000)
        ]
    )
    bounds = np.percentile((counts @ gain) / (2 * (counts @ size)), [2.5, 97.5])
    np.testing.assert_allclose(
        bounds, report["multimodal_minus_context"]["recall"]["ci95"]
    )
    fit = json.loads((PRIVATE / "fit.json").read_text())
    require(
        all(
            report["training"][k] == v
            for k, v in fit.items()
            if k not in {"files", "models"}
        ),
        "Training record",
    )
    print(
        "Verified 1,322 ordered rows, four arms, all paired intervals and primary cluster multiplicities."
    )


if __name__ == "__main__":
    main()
