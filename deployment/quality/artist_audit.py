"""EXP-100. Read the two saved validation ledgers without a model or a new cohort."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

OUT = Path("experiments/results/quality_v1")
REPORT = OUT / "artist_audit.json"
REPLAY = OUT / "artist_audit_verification.json"
PROTOCOL = Path("docs/artist_audit_protocol.md")
SCORES = Path("artifacts/quality/exp84/residual.private")
RANKS = Path("artifacts/quality/funnel/ranks.private")
METRICS = ("recall", "joint", "precision10", "ndcg10", "exact5")


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def paired(rows):
    """One row per playlist. Both positions and all metrics travel together."""
    n = len(rows)
    x = np.array(
        [
            [
                [row[method]["mmr"][metric] for metric in METRICS]
                for method in ("reference", "boost")
            ]
            for row in rows
        ],
        dtype=float,
    )
    if not n or not np.isfinite(x).all() or np.any((x < 0) | (x > 1)):
        raise ValueError("Invalid subgroup")
    output: dict[str, object] = {"queries": n}
    for name, values in zip(("reference", "boost"), x.transpose(1, 0, 2), strict=True):
        output[name] = {
            "positions": round(values[:, 0].sum() * 2),
            "joint": round(values[:, 1].sum()),
            "hits10": round(values[:, 2].sum() * 20),
            "ndcg10": float(values[:, 3].mean()),
            "exact5": round(values[:, 4].sum()),
        }
    diff = x[:, 1] - x[:, 0]
    draws = np.random.default_rng(42).integers(n, size=(2000, n))
    ci = np.percentile(diff[draws].mean(axis=1), [2.5, 97.5], axis=0)
    output["delta"] = {
        name: {
            "mean": float(values.mean()),
            "ci95": ci[:, j].tolist(),
            "wins": int((values > 0).sum()),
            "losses": int((values < 0).sum()),
            "ties": int((values == 0).sum()),
        }
        for j, (name, values) in enumerate(zip(METRICS, diff.T, strict=True))
    }
    return output


def opportunities(left, right):
    """Removing a route deletes a joint opportunity only if a slot depended on it."""
    if not left or not right:
        return set(), set()
    return left & right, {next(iter(s)) for s in (left, right) if len(s) == 1}


def reduce_rows(records, channels):
    cohorts, support = defaultdict(list), defaultdict(Counter)
    supply = {
        k: dict.fromkeys(
            (
                "any",
                "only",
                "only_kept",
                "only_top10",
                "only_visible",
                "covers_both",
                "pairs_lost_without_refill",
            ),
            0,
        )
        for k in channels
    }
    pairs = Counter()
    count = 0
    for score, ranks in records:
        if score["key"] != ranks["key"] or len(ranks["slots"]) != 2:
            raise ValueError("Unmatched rows")
        slots = ranks["slots"]
        artists = {s["artist"] for s in slots}
        group = (
            "both_different"
            if artists == {"different"}
            else "both_matching"
            if artists == {"same"}
            else "other"
        )
        cohorts[group].append(score)
        count += 1
        routes = []
        for slot, names in zip(slots, score["channels"], strict=True):
            sources = set(names)
            routes.append(sources)
            if (
                not sources.issubset(supply)
                or len(sources) != len(names)
                or bool(sources) != bool(slot["rank"])
            ):
                raise ValueError("Inconsistent target sources")
            kept = 0 < slot["rank"] <= 100
            top, visible = bool(slot["mmr"]), bool(slot["mmr_display"])
            if not visible <= top <= kept:
                raise ValueError("Impossible target order")
            support[slot["artist"] + "_" + slot["support"]].update(
                n=1,
                retrieved=int(bool(sources)),
                kept=int(kept),
                top10=int(top),
                visible=int(visible),
            )
            if slot["artist"] == "different":
                for k in sources:
                    ch = supply[k]
                    ch["any"] += 1
                    if len(sources) == 1:
                        ch["only"] += 1
                        ch["only_kept"] += int(kept)
                        ch["only_top10"] += int(top)
                        ch["only_visible"] += int(visible)
        if group == "both_different" and all(routes):
            shared, indispensable = opportunities(*routes)
            pairs.update(
                reachable=1,
                common_route=int(bool(shared)),
                depends_on_unique=int(bool(indispensable)),
            )
            for k in shared:
                supply[k]["covers_both"] += 1
            for k in indispensable:
                supply[k]["pairs_lost_without_refill"] += 1
    return {
        "queries": count,
        "groups": {k: paired(v) for k, v in cohorts.items()},
        "by_support": support,
        "different_artist_routes": supply,
        "both_different_pairs": pairs,
    }


def audit():
    evidence = json.loads((OUT / "evidence.json").read_text())
    run = evidence["run"]
    panel = evidence["panels"]["residual"]
    stages = json.loads((OUT / "stage_losses.json").read_text())
    if not (
        sha(SCORES) == stages["reference"] == run["residual_hash"]
        and sha(RANKS) == stages["derived"]
        and stages["model"] == run["model"]
    ):
        raise ValueError("Ledger drift")
    with SCORES.open() as scores, RANKS.open() as ranks:
        for stream, expected in ((scores, run), (ranks, stages)):
            header = json.loads(next(stream))
            if not header or any(v != expected[k] for k, v in header.items()):
                raise ValueError("Header drift")
        records = zip(map(json.loads, scores), map(json.loads, ranks), strict=True)
        result = reduce_rows(records, panel["channels"])
    groups = result["groups"]
    if not (
        result["queries"] == panel["queries"] == 1000
        and groups["both_different"]["queries"] == 588
        and groups["both_matching"]["queries"] == 52
    ):
        raise ValueError("Unexpected cohort")
    for method in ("reference", "boost"):
        expected = panel["routes"][method + "_mmr"]
        for key, total in (
            ("positions", expected["hits"]),
            ("hits10", expected["hits10"]),
            ("joint", round(1000 * expected["joint"])),
            ("exact5", round(1000 * expected["exact5"])),
        ):
            if sum(g[method][key] for g in groups.values()) != total:
                raise ValueError("Changed totals")
    return {
        "protocol": sha(PROTOCOL),
        "source": sha(__file__),
        "scores": stages["reference"],
        "ranks": stages["derived"],
        "bootstrap": {"draws": 2000, "seed": 42, "unit": "query"},
        **result,
    }


def verify_sources():
    """Bind the immutable result and the typed replay separately."""
    receipt = json.loads(REPLAY.read_text())
    if receipt["report"] != sha(REPORT) or receipt["verifier"] != sha(__file__):
        raise ValueError("Unrecognized report or verifier")
    saved = json.loads(REPORT.read_text())
    if saved["source"] != receipt["as_run"] or saved["protocol"] != sha(PROTOCOL):
        raise ValueError("Analysis provenance mismatch")
    return saved


def verify():
    saved = verify_sources()
    if audit() != {**saved, "source": sha(__file__)}:
        raise ValueError("Archived analysis did not reproduce")


if __name__ == "__main__":
    verify()
    print(REPORT)
