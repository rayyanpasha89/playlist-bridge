"""Compile public aggregate receipts only. No model, AWS or private-data dependency."""

import csv
import io
import json
from pathlib import Path

RESULTS = Path("experiments/results")
SPRINT = RESULTS / "sprint6_v1"
QUALITY = RESULTS / "quality_v1"
NEURAL = RESULTS / "masked_bridge_full_q450_e10_s86_mps_b512"
PROTECTED = RESULTS / "protected_evaluation_v1_mps"


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def read(path):
    return json.loads(path.read_text())


def tournament():
    rows = []

    def add(
        panel,
        stage,
        name,
        n,
        recall,
        joint,
        metrics,
        coverage,
        basis,
        p95,
        timing,
        source,
    ):
        rows.append(
            {
                "panel": panel,
                "stage": stage,
                "method": name,
                "queries": n,
                "recall100": recall,
                "joint100": joint,
                **{
                    k: metrics.get(k, "")
                    for k in (
                        "precision10",
                        "ndcg10",
                        "exact5",
                        "artist_ild5",
                        "artist_gini",
                        "tail_share",
                    )
                },
                "exposure_basis": metrics.get("exposure_basis", ""),
                "coverage": coverage,
                "coverage_basis": basis,
                "p95_ms": p95,
                "timing_scope": timing,
                "evidence": str(source.relative_to(RESULTS)),
            }
        )

    retrieval = SPRINT / "retrieval.csv"
    items = table(retrieval)
    for r in items:
        add(
            "Original",
            "Retrieval",
            r["route"],
            450,
            r["recall100"],
            r["joint100"],
            {**r, "tail_share": r["tail100"], "exposure_basis": "candidates 100"},
            r["coverage100"],
            "candidates 100",
            r["p95_ms"],
            r["scope"],
            retrieval,
        )
    raw = next(r for r in items if r["route"] == "A+ann+graph")
    for r in table(SPRINT / "ranking.csv"):
        add(
            "Original",
            "Same pools",
            r["policy"],
            450,
            raw["recall100"],
            raw["joint100"],
            exposure10(r),
            r["coverage10"],
            "distinct 10",
            r["rank_p95_ms"],
            "ranking only",
            SPRINT / "ranking.csv",
        )
    for r in table(NEURAL / "metrics.csv"):
        if r["budget"] == "100":
            add(
                "Original",
                "Historical",
                r["method"],
                450,
                r["recall"],
                int(r["joint_count"]) / 450,
                {"exact5": int(r["exact_top5"]) / 450},
                r["candidate_coverage"],
                "candidates 100",
                r["local_combined_p95_ms"],
                "historical local",
                NEURAL / "metrics.csv",
            )
    for r in table(QUALITY / "scores.csv"):
        if r["cohort"] in ("original", "residual"):
            panel = "Original" if r["cohort"] == "original" else "Validation 1"
            add(
                panel,
                "Wider union",
                r["route"],
                int(r["n"]),
                r["recall"],
                r["joint"],
                exposure10(r),
                r["coverage10"],
                "distinct 10",
                r["p95_ms"],
                "local pipeline",
                QUALITY / "scores.csv",
            )
    second = read(QUALITY / "exposure.json")
    for name in ("reference", "boost", "reserve"):
        r = second[name]
        add(
            "Validation 2",
            "Exposure",
            name,
            second["n"],
            r["recall"],
            r["joint"],
            {
                **r,
                "artist_gini": r["display_artist_gini"],
                "exposure_basis": "display 5 pairs",
            },
            r["display_coverage"],
            "display 5 pairs",
            r["local_ms"]["p95"],
            "local pipeline",
            QUALITY / "exposure.json",
        )
    r = next(
        r
        for r in table(PROTECTED / "metrics.csv")
        if r["budget"] == "100" and r["method"] == "release"
    )
    add(
        "Protected",
        "Frozen",
        "warm-v1",
        int(r["queries"]),
        r["recall"],
        r["joint"],
        {**exposure10(r), "precision10": float(r["slot_hit10"]) / 10},
        r["coverage10"],
        "distinct 10",
        r["local_p95_ms"],
        "frozen local",
        PROTECTED / "metrics.csv",
    )
    return rows


def exposure10(r):
    return {
        **r,
        "artist_gini": r["artist_gini10"],
        "tail_share": r.get("tail10", ""),
        "exposure_basis": "distinct 10",
    }


def resources(evidence):
    warm = evidence["search"]["warm"]
    replay = evidence["replay"]
    reference = read(SPRINT / "cpu_serving.json")["private_bytes"]
    challenger = read(QUALITY / "cpu_portability.json")
    if reference + challenger["additional_bytes"] != challenger["private_bytes"]:
        raise ValueError("Inconsistent private bundle totals")
    return {
        "Warm primary index": warm["cloud_search"]["primary_store_bytes"],
        "Ingestion client peak RSS": warm["process_peak_rss_bytes"],
        "Ranking replay peak RSS": replay["peak_rss_mac_bytes"],
        "Cornac BPR item factors": replay["bpr"]["bytes"],
        "Private CPU assets": reference,
        "With optional challenger": challenger["private_bytes"],
    }


def documents():
    rows = tournament()
    csvfile = io.StringIO(newline="")
    writer = csv.DictWriter(csvfile, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    stages = read(QUALITY / "stage_losses.json")
    groups = read(QUALITY / "assignment.json")["pair_subgroups"]
    evidence = read(SPRINT / "evidence.json")
    remote = evidence["profiles"]["search_and_snapshot"]["warm"]
    cpu = read(SPRINT / "compact_cpu.json")["warm"]
    transport = read(SPRINT / "transport.json")["summaries"]
    payload = {
        "pairs": stages["pairs"],
        "positions": stages["positions"]["all"],
        "resources": resources(evidence),
        "parameters": read(NEURAL / "diagnostics.json")["parameters"],
        "artist": {key: groups[key + "_" + key] for key in ("same", "different")},
        "latency": [
            round(v["p95"], 2)
            for v in (
                cpu["base"]["caller_ms"],
                cpu["compact"]["caller_ms"],
                remote["total_ms"],
                transport["cached"]["caller_ms"],
            )
        ],
        "rows": rows,
    }
    template = Path(__file__).with_name("defense.html").read_text()
    html = template.replace(
        "/*RECEIPTS*/", json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    )
    return {
        QUALITY / "tournament.csv": csvfile.getvalue(),
        QUALITY / "defense.html": html,
    }


if __name__ == "__main__":
    for path, content in documents().items():
        if path.exists():
            if path.read_text() != content:
                raise ValueError(f"Review saved result before rebuilding {path.name}")
        else:
            with path.open("x") as f:
                f.write(content)
        print(path)
