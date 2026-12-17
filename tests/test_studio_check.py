"""Verify only the existing evidence. No browser, model or experiment launch."""

import os
from pathlib import Path

import pytest

from deployment.studio import check


def test_studio_archive_links_and_frozen_manifest():
    check.check_freeze()
    check.check_research()
    check.timings(check.read("studio_v1/browser"))


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private training ledgers"
)
def test_saved_model_summaries_and_intervals_reconcile_without_refitting():
    base = Path("artifacts/quality")
    music = check.read("quality_v1/music")
    neural = check.read("quality_v1/listwise")
    check.check_training(base, music, neural)
    music["walks"]["known_hits"] += 1
    with pytest.raises(ValueError, match="Training summary drift"):
        check.check_training(base, music, neural)
    music["walks"]["known_hits"] -= 1
    neural["ensemble_minus_restricted"]["ndcg10"]["ci95"][0] = 0
    with pytest.raises(ValueError, match="Training interval drift"):
        check.check_training(base, music, neural)


@pytest.mark.parametrize(
    "mutation",
    ["p95", "missing", "unredacted", "wrong_route", "false_cache", "order", "source"],
)
def test_timing_audit_rejects_modified_or_private_data(mutation):
    report = check.read("studio_v1/browser")
    rows = report["rows"]
    if mutation == "missing":
        rows.pop()
    elif mutation == "unredacted":
        rows[5]["song"] = "illustration"
    elif mutation == "wrong_route":
        rows[0]["route"] = "popular"
    elif mutation == "false_cache":
        rows[0]["cached"] = True
    elif mutation == "order":
        rows[0], rows[1] = rows[1], rows[0]
    elif mutation == "source":
        report["sources"].pop("deployment/studio/web/app.js")
    else:
        report["summary"]["blend"]["browser_ms"]["p95"] = 0
    with pytest.raises(ValueError):
        check.timings(report)


def test_local_stages_use_paired_residuals_and_preserve_the_report():
    report = check.read("studio_v1/phases")
    clocks = check.phases(report)
    assert {name: values[2] for name, values in clocks.items()} == {
        "retrieval_ms": 28.9,
        "feature_ms": 1.439,
        "ranking_ms": 0.674,
        "display_ms": 1.504,
        "server_ms": 33.635,
        "browser_ms": 66,
        "other_server_ms": 1.265,
        "outside_ms": 36.011,
    }
    assert clocks["outside_ms"][2] != clocks["browser_ms"][2] - clocks["server_ms"][2]
    # Compare all 32 cells in the reader-facing table to the sanitized rows.
    text = (check.ROOT / "studio_v1/REPORT.md").read_text()
    section = text.split("## EXP-121", 1)[1]
    table = [line.split("|") for line in section.splitlines() if line.startswith("|")]
    assert [cell.strip() for cell in table[0][2:6]] == ["p50", "p90", "p95", "p99"]
    for name, row in zip(
        (
            "retrieval_ms",
            "feature_ms",
            "ranking_ms",
            "display_ms",
            "other_server_ms",
            "server_ms",
            "outside_ms",
            "browser_ms",
        ),
        table[2:],
        strict=True,
    ):
        assert [float(x) for x in row[2:6]] == clocks[name]
    report["rows"][0]["server_ms"] = 1
    with pytest.raises(ValueError, match="Inconsistent clocks"):
        check.phases(report)


@pytest.mark.parametrize(
    "edit",
    [
        {"cached": True},
        {"fallback": True},
        {"route": "popular"},
        {"ready": False},
        {"song": "unexpected"},
        {"ranking_ms": True},
        {"display_ms": 0},
        {"feature_ms": float("nan")},
        {"browser_ms": 1},
    ],
)
def test_stage_check_rejects_wrong_scope_or_invalid_clocks(edit):
    report = check.read("studio_v1/phases")
    report["rows"][0].update(edit)
    with pytest.raises(ValueError):
        check.phases(report)
