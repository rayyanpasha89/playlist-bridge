"""Local research UI stays separate and explains unsupported cases."""

import os
from pathlib import Path

import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

from deployment.quality import cold_discovery, demo
from deployment.sprint import host

APP = Path(__file__).resolve().parents[1] / "app/discovery.py"


@pytest.fixture(autouse=True)
def clean_cache():
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


def test_missing_assets_are_redacted(monkeypatch):
    def fail():
        raise ValueError("Private detail")

    monkeypatch.setattr(host, "application", fail)
    view = AppTest.from_file(str(APP)).run()
    assert view.error and "Private detail" not in view.error[0].value
    assert not view.exception and not view.text


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private CPU assets"
)
def test_discovery_and_fallback_do_not_read_playlist_labels(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Playlist history opened during inference")

    monkeypatch.setattr(demo, "playlists", forbidden)
    view = AppTest.from_file(str(APP), default_timeout=90).run()
    assert not view.exception and not view.error
    assert view.selectbox(key="example").value == 2
    initial = [x.value for x in view.text]
    assert len(initial) == 6
    view.toggle(key="discover").set_value(True).run()
    assert not view.exception and not view.warning
    assert [x.value for x in view.text][:6] == initial
    assert len(view.text) == 8 and view.text[6].value != initial[0]
    assert any(x.value.count("unavailable") == 2 for x in view.caption)
    view.selectbox(key="example").set_value(0).run()
    assert view.info and "artist ID" in view.info[0].value and len(view.text) == 6
    view.selectbox(key="example").set_value(2).run()
    assert len(view.text) == 8 and not view.exception
    view.text_input(key="opening").set_value("zzznosuchsongfixture").run()
    assert not view.text and view.info
    view.text_input(key="opening").set_value("jazz")
    view.text_input(key="destination").set_value("jazz").run()
    assert not view.text and view.warning and not view.exception
    view.text_input(key="opening").set_value("")
    view.text_input(key="destination").set_value("").run()

    def corrupt(*args):
        raise ValueError("Private path")

    monkeypatch.setattr(cold_discovery.Discovery, "describe", corrupt)
    view.toggle(key="discover").set_value(True).run()
    assert view.warning and "Private path" not in view.warning[0].value
    assert [x.value for x in view.text] == initial and not view.exception
