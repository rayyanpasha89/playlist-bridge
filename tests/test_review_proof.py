"""Guard the walkthrough, including offline access during a classroom outage."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from streamlit.testing.v1 import AppTest

from deployment.sprint import review_proof as proof


@pytest.mark.parametrize(
    "stamp,expected",
    [
        ("2026-12-17T08:59:59", False),
        ("2026-12-17T09:00:00", True),
        ("2026-12-18T18:59:59", True),
        ("2026-12-18T19:00:00", False),
        ("2026-12-19T11:00:00", False),
        ("2026-12-21T11:00:00", False),
    ],
)
def test_window_in_mumbai(stamp, expected):
    t = datetime.fromisoformat(stamp).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
    assert proof.classroom_open(t.astimezone(ZoneInfo("UTC"))) is expected


def test_saved_mapping_rejects_drift(monkeypatch):
    fields, timings = proof.search_proof()
    assert fields["embedding"]["dimension"] == 128
    assert fields["similarity"]["type"] == "BM25"
    assert min(timings.values()) > 20
    monkeypatch.setattr(proof, "mapping", dict)
    with pytest.raises(ValueError, match="evidence changed"):
        proof.search_proof()


def test_linked_screens_have_archive_even_when_live_window_closed(monkeypatch):
    monkeypatch.setattr(proof, "classroom_open", lambda: False)
    monkeypatch.setenv("PB_REVIEW_LIVE", "yes")
    page = AppTest.from_file("../app/interim.py", default_timeout=30)
    page.query_params["section"] = "OpenSearch"
    page.run()
    assert not page.exception and not page.button and page.json
    assert any("No live query" in box.value for box in page.info)
    page.radio(key="section").set_value("Neptune").run()
    assert not page.exception and not page.code
    assert [m.value for m in page.metric] == ["175,722", "2,868,316"]
    page.radio(key="section").set_value("Stage 2").run()
    assert not page.exception and any("18 of 450" in m.value for m in page.markdown)
    assert len(page.dataframe) == 1
    assert all("private" not in code.value for code in page.code)
