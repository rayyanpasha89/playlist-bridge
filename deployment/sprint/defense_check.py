"""Read existing results only. No experiment entry points, writes or service starts."""

import argparse
import json
import sqlite3
import subprocess
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from data_pipeline.aotm import file_hash
from deployment.quality import (
    artist_audit,
    artist_ceiling,
    cold_endpoint,
    conditional_report,
    curator_audit,
    discovery_check,
    discovery_report,
    storage,
    unresolved_report,
    visibility,
)
from deployment.sprint import (
    archive_trace,
    classroom_display,
    defense,
    displacement,
    evidence,
    host,
    install_check,
    resource_cache,
    schedule_audit,
)
from deployment.sprint.install_probe import capacity
from deployment.study import design
from mlops.bundle import require

BRIEF = Path("output/pdf/Playlist-Bridge-Defense-Brief.pdf")
BRIEF_SHA256 = "96c655c157fe7e10e82b2887daac7d98d860df144babcac8147c03d063c88449"
INSTALL_SHA256 = "1e12542c27b744543e18c19929bae82f071466818a54ed87f7e3515ef66629ef"


def check_receipt(path, reducer):
    saved = json.loads(path.read_text())
    require(reducer() == saved, "Aggregate drift")


def check_public():
    for path, content in defense.documents().items():
        require(path.read_bytes() == content.encode(), "Tournament changed")
    html = (defense.QUALITY / "visible.html").read_text()
    data = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
    source = defense.read(visibility.EXPOSURE)
    require(
        data["groups"] == defense.read(visibility.REPORT)["groups"]
        and data["retrieval"]
        == {m: [source[m]["hits"], source[m]["hits10"]] for m in visibility.ROUTES},
        "Chart changed",
    )
    check_discovery_view(defense.QUALITY / "discovery.html")
    require(Path("docs/technical_report.md").stat().st_size > 0, "Missing report")
    require(file_hash(BRIEF) == BRIEF_SHA256, "Defense brief changed")
    require(
        file_hash(BRIEF.with_name("Playlist-Bridge-Walkthrough.pdf"))
        == "902e087e5df44ae92d0f380859faabdb98f0a060b49558c0d9d3b8ae8d748a00",
        "Walkthrough changed",
    )


def check_discovery_view(path):
    payload = json.loads(path.read_text().split("const data=", 1)[1].split(";\n", 1)[0])
    trial = defense.read(discovery_check.OUT)
    fields = (
        "reasons",
        "routes",
        "acoustics",
        "cold_available",
        "unavailable",
        "playlists",
    )
    require(
        payload
        == {
            "artist_ceiling": defense.read(artist_ceiling.REPORT)["groups"]["second"],
            "cold_discovery": {k: trial[k] for k in fields},
        },
        "Discovery figures changed",
    )


def check_assets():
    app = host.application()
    require(app.service.snapshot is not None and app.service.n == 85051, "CPU release")
    require(
        capacity(app.service.c.edges)
        == defense.read(install_check.REPORT)["directions"],
        "Directional graph capacity changed",
    )
    membership = storage.load()
    require(membership.shape == (68312, 85051), "Challenger shape")
    run = defense.read(defense.QUALITY / "evidence.json")["run"]
    require(
        file_hash(visibility.SECOND.with_name("model.private")) == run["model"],
        "Challenger drift",
    )


def healthy(port):
    require(port in (8501, 8502), "Unknown demo")
    client = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        client.request("GET", "/_stcore/health")
        response = client.getresponse()
        require(response.status == 200 and response.read(16).strip() == b"ok", "Health")
    finally:
        client.close()


def checks(servers):
    yield "Dashboard, tournament, visible counts and handouts", check_public
    yield "CPU release, source guard and private challenger assets", check_assets
    yield (
        "Archived classroom receipts and Day 12/13 tables",
        lambda: evidence.check_archive(host.EVIDENCE.parent),
    )
    yield "EXP-108 isolated CPU installation receipt", check_install
    yield "EXP-100 artist estimates", artist_audit.verify
    yield (
        "EXP-101 conditional",
        lambda: check_receipt(conditional_report.fit.REPORT, conditional_report.reduce),
    )
    yield (
        "EXP-102 cold endpoints",
        lambda: check_receipt(cold_endpoint.REPORT, cold_endpoint.reduce),
    )
    yield (
        "EXP-103 curator sensitivity",
        lambda: check_receipt(curator_audit.REPORT, curator_audit.audit),
    )
    yield (
        "EXP-104 scheduling",
        lambda: check_receipt(schedule_audit.REPORT, schedule_audit.audit),
    )
    yield (
        "EXP-105 text context",
        lambda: check_receipt(unresolved_report.fit.REPORT, unresolved_report.reduce),
    )
    yield (
        "EXP-106 visible outcomes",
        lambda: check_receipt(visibility.REPORT, visibility.audit),
    )
    yield (
        "EXP-107 CPU rerun timings",
        lambda: resource_cache.verify(defense.read(resource_cache.REPORT)),
    )
    yield (
        "EXP-109 artist and song ceilings",
        lambda: check_receipt(artist_ceiling.REPORT, artist_ceiling.audit),
    )
    yield (
        "EXP-110 cold discovery and acoustic comparison",
        lambda: check_receipt(discovery_check.OUT, discovery_report.reduce),
    )
    yield (
        "EXP-111 classroom ranks, explanations and visible results",
        lambda: check_receipt(archive_trace.REPORT, classroom_display.reduce),
    )
    yield (
        "EXP-112 classroom fusion displacement",
        lambda: check_receipt(displacement.REPORT, displacement.audit),
    )
    yield "Study assignments only", lambda: check_receipt(design.DESIGN, design.audit)
    if servers:
        yield "Recommendation server 8501", lambda: healthy(8501)
        yield "Walkthrough server 8502", lambda: healthy(8502)


def check_install():
    require(
        file_hash(install_check.REPORT) == INSTALL_SHA256,
        "Installation receipt changed",
    )
    install_check.verify(defense.read(install_check.REPORT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--servers", action="store_true", help="Also check fixed loopback ports"
    )
    args = parser.parse_args()
    failed = 0
    for label, check in checks(args.servers):
        try:
            check()
        except (
            OSError,
            ValueError,
            TypeError,
            LookupError,
            AssertionError,
            RuntimeError,
            EOFError,
            HTTPException,
            sqlite3.Error,
            subprocess.CalledProcessError,
        ) as exc:
            # Keep private paths, assertion data and response text off the projector.
            print(f"FAIL  {label} ({type(exc).__name__})", flush=True)
            failed += 1
        else:
            print(f"OK    {label}", flush=True)
    print("No live classroom check or response collection.")
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
