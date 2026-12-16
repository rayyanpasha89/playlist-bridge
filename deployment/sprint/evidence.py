"""Join aggregate evidence without resubmitting queries or importing evaluation labels."""

import argparse
import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.sprint.scorecard import BASE, read
from mlops.bundle import require

HISTORY = Path("experiments/results")
LOCAL = HISTORY / "day11_stage1_v1" / "report.json"


def only(root, pattern):
    matches = list(root.glob(pattern))
    require(len(matches) == 1, "Select one input for " + pattern)
    return matches[0]


def search_summary(root):
    outputs = {}
    for path in sorted(root.glob("cloud-verification-*/report.json")):
        record = read(path)
        if record["checks"].get("cloud_search") != "PASSED" or "index" not in record:
            continue
        mode = record["catalog"]
        require(mode not in outputs, "Multiple live runs require explicit selection")
        count = {"synthetic": 4, "sample": 21409, "warm": 85051}[mode]
        live = record["cloud_search"]
        require(
            live["count"] == record["index"]["documents"] == count
            and live["vector_flags"] == count - int(mode == "synthetic"),
            "Live count drift",
        )
        outputs[mode] = {
            k: record[k]
            for k in (
                "started",
                "finished",
                "cloud_search_version",
                "mapping_sha256",
                "index",
                "cloud_search",
                "process_peak_rss_bytes",
            )
        }
    require(len(outputs) == 3, "Missing live index")
    return outputs


def validate_graph(root, cascade):
    result = {}
    snapshot = read(HISTORY / "graph_export_v1" / "manifest.json")
    for mode in ("synthetic", "warm"):
        stage, load, verify = [
            read(root / f"{mode}-{op}.json") for op in ("stage", "load", "verify")
        ]
        loader = verify["loader"]
        require(
            stage["verified_staged_objects"] == 9
            and load["submitted"]
            and loader["status"] == "LOAD_COMPLETED"
            and all(
                loader[k] == 0
                for k in ("parsingErrors", "insertErrors", "datatypeMismatchErrors")
            ),
            "Loader evidence",
        )
        require(
            verify["path_checks"] == 3
            and verify["direct_and_aa_matches"] == (6 if mode == "warm" else 1),
            "Graph fixtures",
        )
        for key, count in (("vertices", 7), ("edges", 8)):
            if mode == "warm":
                require(verify[key] == snapshot[key], "Snapshot counts")
            else:
                require(sum(verify[key].values()) == count, "Fixture counts")
        result[mode] = {"stage": stage, "load": load, "verify": verify}
    proof = read(root / "warm-benchmark.json")
    values = np.array(proof["request_ms"])
    require(
        proof["matched"] == len(values) == 900
        and proof["plan"] == cascade["graph_plan"]
        and np.isfinite(values).all()
        and (values > 0).all(),
        "No matched graph proof",
    )
    result["development"] = {k: v for k, v in proof.items() if k != "request_ms"}
    result["development"]["two_request_sum_ms"] = percentiles(
        values.reshape(450, 2).sum(axis=1)[1:]
    )
    return result


def table(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def assemble():
    """Reduce the original classroom receipts without writing any files."""
    first = read(only(BASE, "cascade-*.json"))
    second = read(BASE / "calibrated.json")
    prior = read(LOCAL)
    controls = read(only(BASE.parent, "baselines-*/baselines.json"))
    require(
        first["pools_sha256"] == second["pool_hash"]
        and first["search"]["cohort"]
        == controls["cohort"]
        == prior["data"]["development_sha256"],
        "Cohort drift",
    )
    require(
        first["search"]["requests"] == 4500
        and first["search"]["hash"]
        == file_hash(only(BASE.parent, "search-*/search.private")),
        "Search ledger drift",
    )
    graph = validate_graph(BASE, first)
    search = search_summary(BASE.parent)
    profiles = {}
    for path in BASE.glob("profile-*.json"):
        row = read(path)
        key = "search_and_snapshot" if row["live_search"] else "local"
        require(not row["live_graph"] and key not in profiles, "Ambiguous timing")
        profiles[key] = row
    require(len(profiles) == 2, "Missing profile")
    summary = {
        "search": search,
        "neptune": graph,
        "replay": first,
        "calibrated": second,
        "profiles": profiles,
        "cold": read(BASE / "cold.json"),
        "controls": controls,
        "historical_source_sha256": file_hash(LOCAL),
    }
    rows = []
    for origin, routes in (
        ("prior local", prior["tournament"]["routes"]),
        ("controls", controls["routes"]),
        ("classroom", first["retrieval"]),
    ):
        for k, r in routes.items():
            require(
                r["slots"] == 900 and r["cold_positions"] == 64,
                "Wrong evaluation cohort",
            )
            ms = r["warm_ms"]["p95"]
            scope = "local per pair"
            if origin == "classroom":
                scope = "two client times summed"
                if "+" in k:
                    scope = "fusion only"
                if k == "graph":
                    ms = graph["development"]["two_request_sum_ms"]["p95"]
            rows.append(
                {
                    "origin": origin,
                    "route": k,
                    "hits10": r["10"]["hits"],
                    "hits100": r["100"]["hits"],
                    "recall100": r["100"]["recall"],
                    "hits500": r.get("500", {}).get("hits"),
                    "ndcg10": r["ndcg10"],
                    "precision10": r["10"]["precision"],
                    "joint100": r["100"]["joint_recall"],
                    "coverage100": r["100"]["catalog_coverage"],
                    "tail100": r["100"]["long_tail_exposure"],
                    "underfill100": r["100"]["underfilled_slots"],
                    "p95_ms": ms,
                    "scope": scope,
                }
            )
    ranks = []
    for name, row in {**first["ranking"], **second["ranking"]}.items():
        values = {
            k: row[k]
            for k in (
                "precision10",
                "ndcg10",
                "map10",
                "slot_hit10",
                "exact5",
                "artist_ild5",
                "coverage10",
                "artist_gini10",
                "track_gini",
                "tail10",
                "displayed_distinct_tracks",
            )
        }
        for key in ("raw_precision_delta", "raw_ndcg_delta"):
            vals = row[key + "_paired"]
            values.update(
                {
                    key: vals["mean"],
                    key + "_lo": vals["ci95"][0],
                    key + "_hi": vals["ci95"][1],
                }
            )
        ranks.append(
            {
                "policy": name,
                "hits10": round(900 * row["slot_hit10"]),
                **values,
                "rank_p95_ms": row["warm_ms"]["p95"],
            }
        )
    return summary, {"retrieval.csv": table(rows), "ranking.csv": table(ranks)}


def check_archive(root):
    """Compare every archived field except the time the report was first assembled."""
    saved = read(root / "evidence.json")
    require(
        datetime.fromisoformat(saved.pop("assembled")).tzinfo is not None,
        "Missing time zone",
    )
    summary, tables = assemble()
    require(summary == saved, "Classroom evidence drift")
    for name, content in tables.items():
        require((root / name).read_text() == content, "Classroom table drift")


def report(out):
    summary, tables = assemble()
    summary = {"assembled": datetime.now(UTC).isoformat(), **summary}
    out.mkdir(parents=True, exist_ok=False)
    (out / "evidence.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    for name, content in tables.items():
        with (out / name).open("x", newline="") as stream:
            stream.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    report(parser.parse_args().out)
