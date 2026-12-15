"""Day 11 verification. Defaults to offline. No implicit service creation or upload."""

import argparse
import csv
import hashlib
import importlib.metadata as packages
import json
import os
import platform
import resource
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
import requests

from data_pipeline.aotm import file_hash
from deployment.day11 import workbench
from deployment.day11.audit import GRAPH_RECORD, audit, frozen_service
from deployment.day11.catalog import (
    MODEL,
    MODES,
    VERSION,
    documents,
    projections,
    queries,
    sample,
)
from deployment.day11.graph import stage
from deployment.day11.search import (
    FIELDS,
    BulkFailure,
    Search,
    dry_run,
    encode,
    lexical,
    mapping,
    validate_mapping,
    vector,
)
from deployment.day11.tournament import percentiles, tournament
from deployment.service import DEFAULT_BUNDLE, FREEZE_SHA
from mlops.bundle import require

COUNTS = {"synthetic": 4, "sample": 21409, "warm": 85051, "expanded": 998453}


def verify_search(client, mode, service, selection):
    count = client.inspect(COUNTS[mode])
    vector_count = client.checked(
        "POST", "/_count", {"query": {"term": {"embedding_available": True}}}
    )["count"]
    require(
        vector_count == min(count, 85051 if mode != "synthetic" else 3),
        "Vector flag count drift",
    )
    catalog = "synthetic" if mode == "synthetic" else VERSION
    model = "unit-fixture" if mode == "synthetic" else MODEL
    for cold, expected_count in ((False, vector_count), (True, count - vector_count)):
        fields = {
            "catalog_version": catalog,
            "representation_version": "metadata-only" if cold else model,
            "cold_start": cold,
            "embedding_available": not cold,
        }
        filters = [{"term": {k: v}} for k, v in fields.items()]
        actual = client.checked(
            "POST", "/_count", {"query": {"bool": {"filter": filters}}}
        )
        require(actual["count"] == expected_count, "Indexed representation drift")
    if mode == "synthetic":
        text = "Orchid"
        expected = "demo0"
        q = np.eye(1, 128)[0]
        exact = {"demo0", "demo1", "demo2"}
    else:
        songs = service.c.songs
        indices = [
            i for i, key in enumerate(songs) if selection is None or key in selection
        ]
        doc = next(d for d in documents(mode, service, selection) if d.get("title"))
        text = doc["title"]
        q = queries(service, *indices[:2])[0]
        top = np.argsort(-(projections(service)[indices] @ q), kind="stable")[:10]
        exact = {songs[indices[i]] for i in top}
    metrics = {}
    for variant in [*FIELDS, "vector"]:
        body = (
            vector(q, min(10, count - 1))
            if variant == "vector"
            else lexical(text, variant)
        )
        samples = []
        for _ in range(11):
            ids, elapsed = client.search(body)
            require(ids, "Empty search")
            if mode == "synthetic":
                require(ids[0] == expected, "Unexpected synthetic top hit")
                if variant == "vector":
                    require(set(ids) == exact, "Synthetic vector coverage")
            samples.append(elapsed)
        metrics[variant] = {
            "first": samples[0],
            "warm": {k: percentiles([s[k] for s in samples[1:]]) for k in samples[0]},
            "first_client_below_20ms": samples[0]["client_ms"] < 20,
            "warm_client_below_20ms": sum(s["client_ms"] < 20 for s in samples[1:]),
        }
        if variant == "vector":
            metrics[variant]["ann_recall"] = len(exact.intersection(ids)) / len(exact)
    if mode == "synthetic":
        filtered, _ = client.search(vector(q, 2, excluded=["demo0"]))
        require(set(filtered) == exact - {"demo0"}, "ANN exclusion drift")
        cold, _ = client.search(lexical("Forest"))
        require(cold == ["demo3"], "Metadata-only search drift")
    status, stats = client.call("GET", "/_stats/store")
    size = (
        stats["indices"][client.index]["primaries"]["store"]["size_in_bytes"]
        if status == 200
        else "BLOCKED"
    )
    return {
        "count": count,
        "vector_flags": vector_count,
        "catalog_version": catalog,
        "representation_version": model,
        "primary_store_bytes": size,
        "queries": metrics,
    }


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    for name in ("offline", "synthetic", "local-integration", "cloud-verification"):
        group.add_argument("--" + name, action="store_const", const=name, dest="mode")
    parser.set_defaults(mode="offline")
    parser.add_argument("--catalog", choices=MODES)
    parser.add_argument("--target", choices=("search", "neptune"), default="search")
    parser.add_argument("--manifest-dir", type=Path)
    parser.add_argument(
        "--version-only",
        action="store_true",
        help="Check distribution and version with GET / only",
    )
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Explicit new index creation and bulk write",
    )
    parser.add_argument(
        "--prepare-graph",
        action="store_true",
        help="Local files with confirmed environment prefixes",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Also run 450-query benchmark against verified warm service",
    )
    parser.add_argument(
        "--with-neptune",
        type=Path,
        help="Approved Workbench warm manifest for combined tournament",
    )
    args = parser.parse_args(argv)
    cloud = args.mode == "cloud-verification"
    if args.version_only and (
        args.mode not in ("local-integration", "cloud-verification")
        or args.target != "search"
        or args.ingest
        or args.benchmark
    ):
        parser.error("Version check requires read-only search integration")
    args.catalog = args.catalog or ("warm" if args.mode == "offline" else "synthetic")
    if args.ingest and (
        args.mode in {"offline", "synthetic"} or args.target != "search"
    ):
        parser.error("Ingestion requires explicit integration mode and search target")
    if args.target == "neptune" and (
        not cloud or not args.manifest_dir or args.benchmark
    ):
        parser.error("Use cloud verification with the private manifest directory")
    if args.prepare_graph and (
        args.mode not in {"synthetic", "offline"}
        or args.catalog not in {"synthetic", "warm"}
    ):
        parser.error("Prepare graph offline or synthetic only")
    if args.mode == "synthetic" and args.catalog != "synthetic":
        parser.error("Synthetic mode requires fixtures")
    if args.mode == "offline" and args.catalog != "warm":
        parser.error(
            "Offline runs all catalog streams. Use --synthetic for fixture-only verification."
        )
    if args.benchmark and (
        args.catalog != "warm"
        or args.mode not in {"cloud-verification", "local-integration"}
    ):
        parser.error("Remote benchmark requires a warm integration")
    if args.with_neptune and not (cloud and args.benchmark):
        parser.error("Combined tournament requires approved cloud benchmark")
    return args


def now():
    return datetime.now(UTC).isoformat()


def save(out, report):
    (out / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    lines = [
        "# Day 11 verification",
        report["started"],
        "",
        "| Check | Status |",
        "|---|---|",
    ]
    with (out / "checks.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["check", "status"])
        for key, status in report["checks"].items():
            writer.writerow([key, status])
            lines.append(f"| {key} | {status} |")
    if "failure" in report:
        lines.append(
            "\nFailure in "
            + report["failure"]["step"]
            + " ("
            + report["failure"]["type"]
            + ")"
        )
    if "tournament" in report:
        lines.extend(
            [
                "",
                "| Route | K | Hits / 900 | Both / 450 | Warm p95 ms |",
                "|---|---|---|---|---|",
            ]
        )
        with (out / "retrieval.csv").open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(
                ["route", "k", "hits", "recall", "joint_hits", "ndcg10", "warm_p95_ms"]
            )
            for name, row in report["tournament"]["routes"].items():
                for k in report["tournament"]["k"]:
                    if str(k) in row:
                        data = row[str(k)]
                        writer.writerow(
                            [
                                name,
                                k,
                                data["hits"],
                                data["recall"],
                                data["joint_hits"],
                                row["ndcg10"],
                                row["warm_ms"]["p95"],
                            ]
                        )
                        if k in (100, 500):
                            lines.append(
                                f"| {name} | {k} | {data['hits']} | {data['joint_hits']} | {row['warm_ms']['p95']:.3f} |"
                            )
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")


def run(args, out, report):
    checks = report["checks"]

    def step(name, fn):
        print(name, flush=True)
        checks[name] = "RUNNING"
        report[name] = fn()
        checks[name] = "PASSED"
        save(out, report)
        return report[name]

    if args.target == "neptune":
        manifest = json.loads((args.manifest_dir / "manifest.json").read_text())
        require(manifest["mode"] == args.catalog, "Graph catalog mismatch")
        step("cloud_neptune", lambda: workbench.execute("verify", args.manifest_dir))
        return
    spec = mapping()
    validate_mapping(spec)
    (out / "mapping.json").write_text(json.dumps(spec, indent=2) + "\n")
    report["mapping_sha256"] = hashlib.sha256(encode(spec)).hexdigest()
    report["field_profiles"] = FIELDS
    checks["mapping_contract"] = "PASSED"
    service = None
    mode = args.catalog
    graph = None
    if args.with_neptune:
        graph = (workbench.gremlin, workbench.benchmark_scope(args.with_neptune))
    if args.mode in ("local-integration", "cloud-verification"):
        cloud = args.mode == "cloud-verification"
        label = "cloud_search" if cloud else "local_search"
        checks[label + "_version"] = "RUNNING"
        client = Search(mode, cloud, args.ingest, version_only=args.version_only)
        step(label + "_version", client.version)
        if args.version_only:
            return
    if mode != "synthetic":
        checks["data"] = "RUNNING"
        service = frozen_service()
        data, cohort = audit(service)
        norms = np.linalg.norm(projections(service), axis=1)
        data.update(
            projected_min_norm=float(norms.min()),
            projected_max_norm=float(norms.max()),
            projected_subunit=int((norms < 0.99999).sum()),
            bundle=file_hash(DEFAULT_BUNDLE / "manifest.json"),
            model=MODEL,
        )
        step("data", lambda: data)

    if args.mode in ("synthetic", "offline"):

        def graph_check():
            prefix, run = (
                (os.environ["PB_GRAPH_PREFIX"], os.environ["PB_RUN"])
                if args.prepare_graph
                else ("LOCAL", "check")
            )
            m = stage(out / "graph", prefix, run, service)
            return {
                "source_sha256": file_hash(GRAPH_RECORD) if service else None,
                "vertices": m["vertices"],
                "edges": m["edges"],
                "converted_bytes": sum(x["bytes"] for x in m["files"]),
                "files": len(m["files"]),
                "fixtures": len(m["fixtures"]),
            }

        step("graph" if service else "synthetic_graph", graph_check)
        if args.prepare_graph:
            return
        for catalog in MODES if service else ["synthetic"]:

            def stream(catalog=catalog):
                result = dry_run(documents(catalog, service))
                require(
                    result["documents"] == COUNTS[catalog]
                    and result["vectors"]
                    == min(COUNTS[catalog], 85051 if catalog != "synthetic" else 3),
                    "Bulk coverage",
                )
                return result

            step("bulk_" + catalog, stream)
        if service:
            step("tournament", lambda: tournament(service, cohort))
        return

    if cloud and args.benchmark:
        require(
            os.getenv("PB_SEARCH_BENCHMARK") == client.index,
            "Search tournament disabled",
        )
    selection = (
        sample(service.c.summary["training_cutoff"]) if mode == "sample" else None
    )
    if args.ingest:
        step(
            "index",
            lambda: client.ingest(documents(mode, service, selection), COUNTS[mode]),
        )
    step(label, lambda: verify_search(client, mode, service, selection))
    if args.benchmark:
        step("tournament", lambda: tournament(service, cohort, client, graph))


def main(argv=None):
    args = parse(argv)
    out = Path("artifacts/day11") / (
        args.mode + "-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    out.mkdir(mode=0o700, parents=True)
    checks = dict.fromkeys(
        [
            "data",
            "graph",
            "local_search",
            "cloud_search",
            "cloud_neptune",
            "tournament",
        ],
        "PENDING",
    )
    report = {
        "started": now(),
        "mode": args.mode,
        "catalog": args.catalog,
        "checks": checks,
        "command": ".venv/bin/python verify_day11.py "
        + " ".join(
            "--"
            + key.replace("_", "-")
            + (" " + str(value) if type(value) == str else "")
            for key, value in vars(args).items()
            if value and key not in ("mode", "manifest_dir", "with_neptune")
        )
        + " --"
        + args.mode
        + (" --manifest-dir <private-directory>" if args.manifest_dir else "")
        + (" --with-neptune <private-directory>" if args.with_neptune else ""),
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "freeze_sha256": FREEZE_SHA,
        "code": {
            str(p): file_hash(p)
            for p in sorted(Path("deployment/day11").glob("*.py"))
            + [Path("verify_day11.py")]
        },
        "python": platform.python_version(),
        "platform": platform.system(),
        "architecture": platform.machine(),
        "packages": {
            k: packages.version(k)
            for k in (
                "torch",
                "scipy",
                "numpy",
                "scikit-learn",
                "pandas",
                "ijson",
                "requests",
                "h5py",
                "threadpoolctl",
            )
        },
    }
    start = perf_counter()
    code = 0
    try:
        run(args, out, report)
    except Exception as exc:  # noqa: BLE001 - sanitize the CLI failure report and return a nonzero exit
        blocked = isinstance(exc, requests.ConnectionError) or (
            args.mode == "cloud-verification" and not os.getenv("PB_APPROVE")
        )
        step = next((k for k, v in checks.items() if v == "RUNNING"), "preflight")
        checks[step] = "BLOCKED" if blocked else "FAILED"
        report["failure"] = {"step": step, "type": type(exc).__name__}
        if isinstance(exc, BulkFailure):
            (out / "failed.private").write_text(json.dumps(exc.failed))
            report["failure"]["statuses"] = str(exc)
        if type(exc) == ValueError and exc.__traceback__:
            trace = exc.__traceback__
            while trace.tb_next:
                trace = trace.tb_next
            if trace.tb_frame.f_code in (require.__code__, workbench.check.__code__):
                report["failure"]["reason"] = str(exc)[:120]
        print(report["failure"])
        code = 2 if blocked else 1
    finally:
        report.update(
            finished=now(),
            wall_seconds=perf_counter() - start,
            process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * (1 if sys.platform == "darwin" else 1024),
        )
        save(out, report)
        print(out, checks)
    return code


if __name__ == "__main__":
    sys.exit(main())
