"""Test the presenter route on loopback. No shared services or participant log."""

import json
import os
import threading
from time import perf_counter

import pytest
import requests
from streamlit.testing.v1 import AppTest

from deployment.day14 import api, client, contract
from deployment.day14.engine import Engine, item, response, why

PAIR = {"mode": "warm", "opening": "One", "destination": "Two"}
REQUEST = dict(PAIR, version=contract.VERSION)


def sample(route="blend"):
    rows = [
        {
            "songs": [
                item(f"Choice {j} {k}", 0.5, "A training match.") for k in range(2)
            ],
            "transitions": [1, 0, 2] if route == "blend" else [None, None, None],
        }
        for j in range(5)
    ]
    return response(route, "Example", rows, perf_counter())


def test_contract_rejects_drift_and_nonfinite_scores(monkeypatch):
    for change in (
        {"version": "future"},
        {"opening": "  "},
        {"destination": " ONE "},
        {"history": []},
        {"mode": "holdout"},
    ):
        with pytest.raises(ValueError):
            contract.check("request", REQUEST | change)
    for value in (-0.2, float("inf"), float("nan")):
        result = sample()
        result["bridges"][0]["songs"][0]["score"] = value
        with pytest.raises(ValueError):
            contract.check("response", result)
    result = sample()
    for change in (
        {"bridges": result["bridges"][:4]},
        {"route": "empty"},
        {"timing_ms": {}},
        {"leak": True},
    ):
        with pytest.raises(ValueError):
            contract.check("response", result | change)
    with pytest.raises(ValueError):
        api.decode(b'{"version":0,"version":1}')
    for dest in (
        "https://example.org",
        "http://localhost:8888",
        "http://127.0.0.1:8020/escape",
    ):
        monkeypatch.setenv("PB_DAY14_API", dest)
        with pytest.raises(ValueError):
            contract.address()


def test_reason_tracks_largest_term_and_direction():
    ev = {
        "routes": {"NEXT_TRACK": 3, "Exact MLP": 7},
        "parts": [0.1, 0.2, 0, 0, 0],
        "score": 0.3,
    }
    assert "followed the opening" in why(ev, 0, 4)
    text = why(ev, 1, 1)
    assert "before the destination" in text and "shared playlist creators" in text
    assert "#7" in text and "transition" not in why(ev, 1, 0)
    with pytest.raises(ValueError, match="drift"):
        why(ev | {"score": 0.05}, 1, 1)
    with pytest.raises(ValueError, match="Missing retrieval"):
        why(ev | {"routes": {}}, 0, 0)


def test_timeout_and_busy_use_cached_songs_without_collecting(tmp_path):
    release = threading.Event()

    class Slow:
        defaults = Engine.defaults
        popular = tuple((i, item(f"Track {i}", 5, "Popular")) for i in range(16))

        def __call__(self, q):
            release.wait(timeout=3)
            return sample()

    service = api.Service(Slow(), timeout=0.02, events=tmp_path / "fake.jsonl")
    try:
        for _ in range(2):
            reply = service.recommend(
                REQUEST | {"opening": "Track 0", "destination": "Track 4"}
            )
            assert reply["route"] == "popular" and not service.issued
            names = [s["song"] for pair in reply["bridges"] for s in pair["songs"]]
            assert len(set(names)) == 10 and not {"Track 0", "Track 4"}.intersection(
                names
            )
        assert not service.events.exists()
    finally:
        release.set()
        service.worker.shutdown()


def test_loopback_contract_origin_and_disposable_receipt(tmp_path, monkeypatch):
    path = tmp_path / "test_only.jsonl"
    origin = "http://127.0.0.1:8765"
    with (
        api.server(lambda q: sample(), 0, events=path, origin=origin) as server,
        client.connect() as c,
    ):
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://{server.host}"
        monkeypatch.setenv("PB_DAY14_API", base)
        try:
            assert c.get(base + "/v1/health", timeout=2).json()["ready"]
            assert (
                c.get(base + "/v1/schema", timeout=2).json()["response"]
                == contract.OUTPUT
            )
            for header in ({"Origin": "https://example.org"}, {"Host": "example.org"}):
                assert (
                    c.get(base + "/v1/schema", headers=header, timeout=2).status_code
                    == 403
                )
            opts = c.options(
                base + "/v1/bridges", headers={"Origin": origin}, timeout=2
            )
            assert opts.headers["Access-Control-Allow-Origin"] == origin
            assert (
                c.post(
                    base + "/v1/bridges", json={"x": "invalid"}, timeout=2
                ).status_code
                == 400
            )
            msg = client.post(c, "bridges", PAIR)
            assert not path.exists()
            with pytest.raises(ValueError, match="Wrong mode"):
                client.post(c, "bridges", PAIR | {"mode": "cold"})
            event = {"request_id": msg["request_id"], "position": 2}
            assert client.post(c, "click", event)["recorded"]
            with pytest.raises(ValueError):
                client.post(c, "click", event)
            saved = json.loads(path.read_text())
            assert set(saved) == {"route", "position", "at"} and saved["position"] == 2
            assert path.stat().st_mode & 0o077 == 0
        finally:
            server.shutdown()
            worker.join(timeout=2)
            server.service.worker.shutdown()


def test_frontend_clears_on_mode_change_empty_and_failure(monkeypatch):
    def post(session, route, payload):
        assert route == "bridges"
        if payload["opening"] == "bad":
            raise requests.ConnectionError("private endpoint")
        if payload["opening"] == "missing":
            return response("empty", "No match", [], perf_counter())
        return sample("blend" if payload["mode"] == "warm" else "tags")

    monkeypatch.setattr(client, "post", post)
    page = AppTest.from_file("../app/day14.py", default_timeout=10).run()
    assert not page.exception and not page.subheader
    page.button(key="build").click().run()
    assert (
        not page.exception
        and len(page.subheader) == 5
        and not page.toggle(key="record").value
    )
    assert all("request_id" not in e.value for e in page.json)
    page.radio(key="mode").set_value("Cold start").run()
    assert not page.exception and not page.subheader and not page.toggle
    page.button(key="build").click().run()
    assert not page.exception and len(page.subheader) == 5
    for term in ("missing", "bad"):
        page.text_input(key="left_True").set_value(term)
        page.button(key="build").click().run()
        assert not page.exception and not page.subheader and not page.json
        if term == "missing":
            assert page.info[0].value == "No match"
        else:
            assert page.error and "private endpoint" not in page.error[0].value


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Needs private CPU assets"
)
def test_two_real_presenter_presets_and_invalid_inputs():
    engine = Engine()
    for mode, a, d, route, counts, term in [
        (
            "warm",
            "Fake Plastic Trees Radiohead",
            "The Scientist Coldplay",
            "blend",
            [4, 0, 2],
            "shared playlist creators",
        ),
        (
            "cold",
            "ambient, piano",
            "indie, rock",
            "tags",
            [None, 0, None],
            "catalog tags match",
        ),
    ]:
        q = {"version": contract.VERSION, "mode": mode, "opening": a, "destination": d}
        r = contract.check("response", engine(q))
        assert r["route"] == route and r["bridges"][0]["transitions"] == counts
        assert term in r["bridges"][0]["songs"][0]["reason"]
        assert all(s["reason"].strip() for b in r["bridges"] for s in b["songs"])
        assert engine(q | {"opening": "unmatchedzz999"})["route"] == "empty"
