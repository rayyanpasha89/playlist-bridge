"""Public, aggregate-only data for the Lab. No model, network or server dependency.

Use explicit field projections. Even an aggregate report can contain build paths,
source digests or timing observations that do not belong in the browser.
"""

import csv
import json
from pathlib import Path

_EXPERIMENTS = Path(__file__).resolve().parents[2] / "experiments"
_LATER = "protected_evaluation_v1_mps"  # Published KPI tables only.
_CUTOFFS = ("10", "50", "100", "500")


def _report(path):
    return json.loads((_EXPERIMENTS / "results" / path).read_text(encoding="utf-8"))


def _rows(path):
    with (_EXPERIMENTS / path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _pick(record, keys):
    return {key: record[key] for key in keys.split()}


def _retrieval(day11, sprint):
    routes = {}
    for source, records in (
        ("classroom", sprint["replay"]["retrieval"]),
        ("controls", sprint["controls"]["routes"]),
        ("local", day11["tournament"]["routes"]),
    ):
        for key, route in records.items():
            if (route["queries"], route["slots"], route["cold_positions"]) != (
                450,
                900,
                64,
            ):
                raise ValueError("Retrieval panels must match")
            routes[key] = {
                "source": source,
                "ndcg10": route["ndcg10"],
                "cutoffs": {
                    k: _pick(
                        route[k],
                        "hits recall recall_ci95 joint_hits underfilled_slots "
                        "catalog_coverage long_tail_exposure precision query_hit_rate",
                    )
                    for k in _CUTOFFS
                    if k in route
                },
            }
    return routes


def _ranking(sprint, display):
    records = sprint["replay"]["ranking"] | sprint["calibrated"]["ranking"]
    policies = {}
    for name, row in records.items():
        policy = _pick(
            row,
            "precision10 map10 mrr10 slot_hit10 exact5 artist_ild5 novelty_bits10 "
            "ndcg10 tail10 coverage10 artist_gini10 displayed_distinct_tracks",
        )
        policy["hits10"] = round(900 * row["slot_hit10"])
        for metric in ("precision10", "ndcg10", "artist_ild5"):
            policy[metric + "_ci95"] = row[metric + "_interval"]["ci95"]
        for metric in ("precision", "ndcg"):
            key = f"raw_{metric}_delta_paired"
            policy[key] = _pick(row[key], "mean ci95")
        if name in display:
            policy["display"] = _pick(
                display[name], "by_1 by_2 by_3 by_4 by_5 positions shortlist exact"
            )
        policies[name] = policy
    return policies


def _classroom(day11, sprint):
    replay = sprint["replay"]
    display = _report("sprint6_v1/classroom_display.json")["all"]
    loss = _report("sprint6_v1/displacement.json")["all"]
    transfer = _report("quality_v1/transfer.json")["all"]
    return {
        "queries": display["playlists"],
        "slots": replay["retrieval"]["ann"]["slots"],
        "cold": replay["retrieval"]["ann"]["cold_positions"],
        "retrieval": _retrieval(day11, sprint),
        "ranking": _ranking(sprint, display),
        "ann_overlap": _pick(replay["ann_fidelity"], "10 50 100 500"),
        "exclusive500": _pick(replay["overlap"]["exclusive_hits500"], "A ann graph"),
        "funnel": _pick(
            display["retrieval"],
            "known known_joint union union_joint kept100 "
            "kept100_joint ann100 lost_ann gained_ann raw10",
        ),
        "loss": {
            "unsupported": loss["lost_support"]["neither"],
            "effect": _pick(loss["position_effects"]["combined"], "delta ci95"),
        },
        "visibility": {
            name: _pick(display["contrasts"][name], "delta ci95 wins losses ties")
            for name in ("mmr_minus_stage1", "mmr_minus_blend")
        },
        "transfer": {
            **_pick(transfer, "supported entries"),
            "effect": _pick(transfer["transfer_minus_blend"]["ndcg10"], "delta ci95"),
            **{
                name: _pick(transfer[name], "hits10 ndcg10 exact5 visible")
                for name in ("transfer", "transfer_mmr")
            },
        },
    }


def _validation():
    sensitivity = _report("quality_v1/curator_sensitivity.json")
    visible = _report("quality_v1/visibility.json")["groups"]["all"]
    result = {"overlap": sensitivity["overlap_clusters"]}
    for name in ("all", "first", "second"):
        group = sensitivity["groups"][name]
        result[name] = {
            **_pick(group, "playlists clusters"),
            "metrics": {
                metric: _pick(group["playlist"][metric], "reference boost delta ci95")
                for metric in ("recall", "joint", "precision10", "ndcg10", "exact5")
            },
        }
    result["second"]["visible"] = {
        key: _pick(visible[key], "by_5 positions exact tail_slates")
        for key in ("reference", "boost", "reserve")
    }
    result["second"]["visible"]["effect"] = _pick(
        visible["boost_minus_reference"], "delta ci95"
    )
    return result


def _later():
    """Only previously released summaries. No records, decisions or new intervals."""
    base = f"results/{_LATER}/"
    metrics = {}
    for row in _rows(base + "metrics.csv"):
        values = _pick(
            row,
            "queries recall joint ndcg10 slot_hit10 mrr10 exact5 exact10 "
            "artist_ild5 novelty_bits10 coverage10 artist_gini10 local_p95_ms",
        )
        metrics.setdefault(row["budget"], {})[row["method"]] = {
            k: float(v) for k, v in values.items()
        }
    effects = {}
    for row in _rows(base + "paired_effects.csv"):
        if row["method"] == "release":
            group = effects.setdefault(row["budget"], {}).setdefault(
                row["baseline"], {}
            )
            group[row["metric"]] = {
                "delta": float(row["delta"]),
                "ci95": [float(row["lo"]), float(row["hi"])],
            }
    return {
        "metrics": metrics,
        "effects": effects,
        "goals": [
            _pick(row, "metric observed target direction status")
            for row in _rows(base + "kpi_ledger.csv")
        ],
    }


def _cold():
    inputs = _report("quality_v1/cold_endpoint.json")["overall"]
    outputs = _report("quality_v1/cold_discovery.json")
    return {
        "inputs": {
            **_pick(inputs, "playlists positions available"),
            **{
                key: _pick(inputs[key], "hits joint_hits precision10 complete_slates")
                for key in ("known", "full")
            },
            "effect": _pick(inputs["full_minus_known"]["recall"], "mean ci95"),
        },
        "outputs": {
            **_pick(outputs, "playlists cold_available unavailable"),
            **_pick(outputs["routes"]["balanced"], "cold_hits unique_cold"),
            "selected": outputs["reasons"]["selected"],
        },
    }


def _runtime(sprint):
    selection = _report("studio_v1/selection.json")["summary_ms"]
    return {
        "cpu": _pick(selection["all"], "original_retrieval partial_retrieval"),
        "web": _pick(selection["web"], "browser retrieval server"),
        "saving": _pick(selection, "median_retrieval_saved paired_ci95"),
        "peak_rss_bytes": sprint["replay"]["peak_rss_mac_bytes"],
        "profiles": {
            name: _pick(sprint["profiles"][name]["warm"]["total_ms"], "p50 p95 p99")
            for name in ("local", "search_and_snapshot")
        },
    }


def _pipeline(day11, sprint):
    history = day11["data"]["history"]
    cloud = sprint["search"]["warm"]["cloud_search"]
    graph = sprint["neptune"]["warm"]["verify"]
    return {
        "history": _pick(
            history, "positions matched valid_windows unique_windows gap_mismatches"
        ),
        "playlists": {
            key: history["chronology"][key][0]
            for key in ("train", "validation", "test")
        },
        "catalog": _pick(
            day11["data"]["catalog"], "warm strict positive_tags metadata_only combined"
        ),
        "search": _pick(cloud, "count vector_flags primary_store_bytes"),
        "graph": {
            "vertices": sum(graph["vertices"].values()),
            "edges": sum(graph["edges"].values()),
            "matched": sprint["neptune"]["development"]["matched"],
        },
    }


def research() -> dict:
    """Assemble the Lab response from fixed public reports and the current registry."""
    day11 = _report("day11_stage1_v1/report.json")
    sprint = _report("sprint6_v1/evidence.json")
    return {
        "registry": [
            _pick(row, "id day experiment status evidence_or_next_step")
            for row in _rows("registry.csv")
            if row.get("id")
        ],
        "internal": _pick(
            _report("v2_123/metrics.json"),
            "queries positions clusters cross known gates context sequence multimodal joint_decoder multimodal_minus_context joint_decoder_minus_multimodal advance advance_decoder",
        ),
        "classroom": _classroom(day11, sprint),
        "validation": _validation(),
        "later": _later(),
        "cold": _cold(),
        "runtime": _runtime(sprint),
        "pipeline": _pipeline(day11, sprint),
    }
