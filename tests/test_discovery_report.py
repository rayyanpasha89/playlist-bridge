"""Acceptance conditions for the optional cold fifth bridge."""

import os

import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import cold_discovery as cold
from deployment.quality import discovery_check as trial
from deployment.quality import discovery_report as report


def test_no_position_loss_does_not_imply_exact_parity():
    before = [2, 3, 4, 5, 6, 7, 8, 9, 2, 10]
    after = cold.substitute(0, 1, before, 0, cold.WARM)
    names = {i: str(i) for i in [*before, cold.WARM]}
    prior = report.metrics(before, (2, 10), names)
    new = report.metrics(after, (2, 10), names)
    assert prior["visible"] == new["visible"] == 2
    assert prior["exact"] == 1 and new["exact"] == 0
    assert report.metrics(after, (cold.WARM, 10), names)["cold_hits"] == 1
    assert report.metrics(after, (-1, -1), names)["visible"] == 0


def test_decibels_and_folded_tempo():
    assert report.jump(-10, -13, -9, "loudness") == 4
    assert report.jump(120, 60, 240, "tempo") == 0
    assert report.jump(120, 120 * 2**0.25, 120, "tempo") == pytest.approx(0.25)
    assert report.jump(0, None, 10, "loudness") is None
    with pytest.raises(ValueError):
        report.jump(120, 0, 100, "tempo")


def test_complete_case_comparison_keeps_repeated_curators():
    cases = [(i, [1, 2, 3]) for i in range(10)] + [(0, [2, 3, 2]), (1, [1, 2, None])]
    res = report.compare(cases)
    assert res["complete"] == 11 and res["clusters"] == 10 and res["missing"] == 1
    assert res["balanced_minus_endpoint"] == pytest.approx(9 / 11)
    assert res["lower"] == 1 and res["higher"] == 10 and res["ci95"][1] == 1
    assert report.compare(cases[:5])["suppressed"]


def test_public_receipt_and_unchanged_originals():
    result = trial.read(trial.OUT)
    assert result["source"] == file_hash(report.__file__)
    assert result["binding"] == trial.bindings()
    assert sum(result["reasons"].values()) == result["playlists"] == 1000
    assert result["cold_available"] + result["unavailable"] == 335
    prior = result["routes"]["original"]
    assert prior["exact"] == 2 and prior["visible"] == 38
    for arm in cold.ARMS:
        row = result["routes"][arm]
        assert row["warm_hits"] == prior["visible"]
        assert row["visible"] == row["warm_hits"] + row["cold_hits"]
        assert row["exact"] == prior["exact"] + row["exact_gain"] - row["exact_loss"]
        assert 0 < row["unique_cold"] <= result["reasons"]["selected"]
    for metric in ("tempo", "loudness"):
        x = result["acoustics"][metric]
        assert x["complete"] + x["missing"] == result["reasons"]["selected"]
        assert x["lower"] + x["higher"] + x["same"] == x["complete"]
        assert x["means"]["balanced"] - x["means"]["endpoint"] == pytest.approx(
            x["balanced_minus_endpoint"]
        )
    assert not result["acoustics"]["meets_threshold"]


def test_recorded_selections_are_immutable(monkeypatch, tmp_path):
    sealed = tmp_path / "previous.private"
    sealed.write_text("keep")
    monkeypatch.setattr(trial, "PRIVATE", sealed)
    monkeypatch.setattr(trial.sys, "platform", "darwin")
    with pytest.raises(ValueError, match="Preserve"):
        trial.select()
    assert sealed.read_text() == "keep"


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private development archive"
)
def test_reconcile_without_running_selector(monkeypatch):
    def forbidden(*args):
        pytest.fail("New retrieval")

    monkeypatch.setattr(cold, "Discovery", forbidden)
    assert report.reduce() == trial.read(trial.OUT)
