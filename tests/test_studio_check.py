"""Verify only the existing evidence. No browser, model or experiment launch."""

import pytest

from deployment.studio import check


def test_studio_archive_links_and_frozen_manifest():
    check.check_freeze()
    check.check_research()
    check.timings(check.read("studio_v1/browser"))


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
