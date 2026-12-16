"""Archived artist audit is independent of model inference and external services."""

import json

import pytest

from deployment.quality import artist_audit as audit


def test_pair_loss_counts_once_and_excludes_unreachable():
    assert audit.opportunities({"a"}, {"b"}) == (set(), {"a", "b"})
    assert audit.opportunities({"a"}, {"a"}) == ({"a"}, {"a"})
    assert audit.opportunities({"a", "b"}, {"b", "c"}) == ({"b"}, set())
    assert audit.opportunities({"a"}, set()) == (set(), set())
    with pytest.raises(ValueError, match="Unmatched"):
        audit.reduce_rows([({"key": "first"}, {"key": "second"})], [])


def test_public_artist_audit():
    report = audit.verify_sources()
    stages = json.loads((audit.OUT / "stage_losses.json").read_text())
    assert report["protocol"] == audit.sha(audit.PROTOCOL)
    assert (
        report["scores"] == stages["reference"] and report["ranks"] == stages["derived"]
    )
    routes = report["different_artist_routes"]
    assert sum(v["only"] for v in routes.values()) == 202
    assert sum(v["only_kept"] for v in routes.values()) == 33
    assert all(v["only_top10"] == v["only_visible"] == 0 for v in routes.values())
    for kind in ("same", "different", "missing_artist", "outside_catalog"):
        totals = stages["positions"][kind]
        buckets = [
            r for k, r in report["by_support"].items() if k.startswith(kind + "_")
        ]
        for key, expected in [
            ("n", "n"),
            ("retrieved", "union"),
            ("kept", "boost100"),
            ("top10", "mmr10"),
            ("visible", "display"),
        ]:
            assert sum(r[key] for r in buckets) == totals[expected]
    for group in report["groups"].values():
        for metric in group["delta"].values():
            assert (
                sum(metric[k] for k in ("wins", "losses", "ties")) == group["queries"]
            )
        for metric, total, scale in [
            ("recall", "positions", 2),
            ("joint", "joint", 1),
            ("precision10", "hits10", 20),
            ("exact5", "exact5", 1),
        ]:
            assert group["delta"][metric]["mean"] == pytest.approx(
                (group["boost"][total] - group["reference"][total])
                / (group["queries"] * scale)
            )
    both = report["groups"]["both_different"]
    assert both["queries"] == 588
    assert both["reference"]["positions"] == 106 and both["boost"]["positions"] == 148
    assert both["reference"]["exact5"] == both["boost"]["exact5"] == 0


def test_reject_changed_aggregate_and_wrong_replay(tmp_path, monkeypatch):
    other = tmp_path / "changed.json"
    other.write_text(audit.REPORT.read_text() + " ")
    with monkeypatch.context() as patch:
        patch.setattr(audit, "REPORT", other)
        with pytest.raises(ValueError, match="Unrecognized"):
            audit.verify_sources()
    monkeypatch.setattr(audit, "audit", lambda: {"queries": 999})
    with pytest.raises(ValueError, match="did not reproduce"):
        audit.verify()


@pytest.mark.skipif(
    not audit.SCORES.exists(), reason="Optional private validation ledgers"
)
def test_reconcile_private_ledgers():
    audit.verify()
