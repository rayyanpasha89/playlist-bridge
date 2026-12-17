"""In-memory contracts, local HTTP recovery and optional private CPU parity."""

import json
import os
from copy import deepcopy
from http.client import HTTPConnection
from threading import Event, Thread

import numpy as np
import pytest

from deployment.studio import contract, evidence, model, server


def catalog():
    return model.Catalog(
        [
            {
                "song_id": i,
                "title": "Test" if i else "Café au lait",
                "artist_name": "Björk" if not i else "Band",
                "release": "Example",
                "year": "",
            }
            for i in range(14)
        ],
        range(14),
    )


def test_search_normalizes_accents_and_preserves_ambiguous_identities():
    c = catalog()
    assert c.search("bJoRk caf") == [c.songs[0]]
    assert len(c.search("band")) == 8
    assert c.search("caf band") == [] and c.search("t") == [] and c.search("??") == []
    with pytest.raises(ValueError):
        model.Catalog([{"song_id": 1}], [0])


def test_modes_and_rejected_data():
    assert model.request({"mode": "tags", "ends": [" POP, pop,rock ", "JAZZ"]}, 20) == (
        "tags",
        (("pop", "rock"), ("jazz",)),
    )
    for ends in (
        [True, 1],
        [2, 2],
        [2, 20],
        [-1, 10],
        [0, 1.0],
        [0],
        ["name", "name2"],
    ):
        with pytest.raises(ValueError):
            model.request({"mode": "blend", "ends": ends}, 20)
    for ends in (
        ["rock , jazz", " JAZZ,rock"],
        ["a,b,c,d,e,f,g", "x"],
        ["", "ok"],
        ["a\n", "x"],
        ["a" * 161, "b"],
        [", ,", "rock"],
        ["\ud800", "folk"],
    ):
        with pytest.raises(ValueError):
            model.request({"mode": "tags", "ends": ends}, 20)
    for request in (
        {"mode": "popular", "ends": [0, 1]},
        {"mode": "other", "ends": []},
        {"mode": "blend", "ends": [1, 2], "history": []},
        [],
    ):
        with pytest.raises(ValueError):
            model.request(request, 20)


class Stub:
    def __init__(self):
        self.catalog = catalog()
        self.songs = self.catalog.songs
        self.wait = Event()
        self.wait.set()
        self.calls = 0

    def popular(self, exclude=(), fallback=False):
        ids = [i for i in range(len(self.songs)) if i not in exclude]
        outer = 0 if exclude else None
        return {
            "route": "popular",
            "fallback": fallback,
            "pairs": [
                {
                    "songs": [self.songs[x] for x in ids[i : i + 2]],
                    "counts": [outer, 1, outer],
                    "facts": [{"reason": "Example", "playlists": 1} for _ in range(2)],
                }
                for i in range(0, 10, 2)
            ],
        }

    def recommend(self, mode, ends):
        self.calls += 1
        self.wait.wait(2)
        if mode == "tags":
            return {"route": "empty", "pairs": [], "cached": False, "compute_ms": 0}
        return {**self.popular(), "cached": False, "compute_ms": 0}


def test_checked_output_fails_closed():
    stub = Stub()
    valid = stub.recommend("popular", ())
    contract.validate(valid, "popular", (), stub.songs)
    for change in (
        {"raw": 1},
        {"compute_ms": float("nan")},
        {"pairs": valid["pairs"][:4]},
        {"cached": True},
        {"route": "empty"},
    ):
        with pytest.raises(ValueError):
            contract.validate(valid | change, "popular", (), stub.songs)
    for field, value in (
        ("facts", []),
        ("songs", [stub.songs[0]] * 2),
        ("counts", [0, 0, 0]),
        ("songs", [stub.songs[1] | {"title": "Corrupt"}, stub.songs[0]]),
    ):
        bad = deepcopy(valid)
        bad["pairs"][0][field] = value
        with pytest.raises(ValueError):
            contract.validate(bad, "popular", (), stub.songs)


def test_busy_worker_deadline_exclusions_and_recovery():
    stub = Stub()
    stub.wait.clear()
    with server.Server(stub, 0, timeout=0.03) as app:
        try:
            for ends in ((0, 1), (2, 3)):
                reply = app.build("blend", ends)
                assert reply["fallback"] and reply["route"] == "popular"
                assert all(
                    s["id"] not in ends for p in reply["pairs"] for s in p["songs"]
                )
            assert app.build("tags", (("pop",), ("folk",)))["fallback"]
            assert stub.calls == 1
        finally:
            stub.wait.set()
        assert app.gate.acquire(timeout=2)
        app.gate.release()
        assert not app.build("popular", ())["fallback"]
        assert app.build("tags", (("pop",), ("folk",)))["route"] == "empty"


def test_local_only_http_and_fallback_does_not_hide_an_invalid_response(monkeypatch):
    with server.Server(Stub(), 0) as app:
        thread = Thread(
            target=app.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        thread.start()

        def send(path, payload=None, **headers):
            conn = HTTPConnection("127.0.0.1", app.server_port, timeout=3)
            try:
                conn.request(
                    "GET" if payload is None else "POST",
                    path,
                    payload,
                    headers={"Content-Type": "application/json", **headers},
                )
                response = conn.getresponse()
                assert response.getheader("Cache-Control") == "no-store"
                assert "frame-ancestors 'none'" in response.getheader(
                    "Content-Security-Policy"
                )
                return response.status, response.read()
            finally:
                conn.close()

        try:
            assert send("/v1/health")[0] == 200
            assert send("/", Host="example.invalid")[0] == 403
            assert send("/", Origin="https://example.invalid")[0] == 403
            outside = {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"}
            assert send("/", **outside)[0] == 200
            assert send("/results.json", **outside)[0] == 403
            assert send("/../server.py")[0] == 404
            assert send("/v1/search", b'{"q":"cafe","q":"xyz"}')[0] == 400
            assert send("/v1/search", b"x" * 2049)[0] == 413
            assert (
                send("/v1/search", b'{"q":"band"}', **{"Content-Type": "text/plain"})[0]
                == 400
            )
            status, body = send("/v1/search", b'{"q":"cafe"}')
            assert status == 200 and json.loads(body)["matches"][0]["id"] == 0
            assert send("/v1/build", b'{"mode":"blend","ends":[0,0]}')[0] == 400
            # An invalid model reply must never turn into an apparent valid result.
            assert send("/v1/build", b'{"mode":"blend","ends":[0,1]}')[0] == 503
            assert send("/v1/build", b'{"mode":"popular","ends":[]}')[0] == 200
            monkeypatch.setattr(
                server, "cards", lambda: (_ for _ in ()).throw(ValueError("private"))
            )
            status, body = send("/results.json")
            assert status == 503 and b"private" not in body
        finally:
            app.shutdown()
            thread.join(2)


def test_evidence_denominators_and_provenance(monkeypatch):
    cards = evidence.cards()
    assert len(cards) == 10 and {c["group"] for c in cards} == {
        "Models",
        "Outcomes",
        "Pipeline",
    }
    assert [b[1] for b in cards[1]["bars"]] == [112, 107]
    assert [b[1] for b in cards[3]["bars"]] == [17, 19, 18]
    assert [b[1] for b in cards[8]["bars"]] == [40, 55]
    assert cards[9]["bars"][-1][2] == "9.95%"
    original = evidence.read

    def changed(name):
        d = original(name)
        if name == "quality_v1/transfer":
            d["pool"] = "changed"
        return d

    monkeypatch.setattr(evidence, "read", changed)
    with pytest.raises(ValueError):
        evidence.cards()


@pytest.fixture(scope="module")
def studio():
    if os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1":
        pytest.skip("Private CPU assets required")
    return model.Studio()


def test_balanced_feature_parity_for_all_candidates(studio, monkeypatch):
    """Day 13. Compare the serving shortcut with full offline feature computation."""
    cascade = studio.base.warm.cascade
    signals = cascade.signals
    checked = []

    def compare(a, d, pools, *, compact, neural):
        assert compact and neural is not None and [len(p) for p in pools] == [100, 100]
        live = signals(a, d, pools, compact=compact, neural=neural)
        offline = signals(a, d, pools)
        for online, reference in zip(live[0], offline[0], strict=True):
            scores, contributions, supported = online
            expected, parts, support = reference
            assert scores.keys() == expected.keys() and supported == support
            assert contributions.shape == (5, 100)
            for name in scores:
                np.testing.assert_array_equal(scores[name], expected[name])
            np.testing.assert_array_equal(contributions, parts)
            np.testing.assert_array_equal(contributions.sum(axis=0), scores["blend"])
            checked.append(bool(supported))
        return live

    monkeypatch.setattr(cascade, "signals", compare)
    # Choose two low-support, tagless songs from the training catalog only.
    sparse = np.flatnonzero(
        (np.diff(cascade.s.tags.indptr) == 0) & (cascade.s.c.popularity < 10)
    )
    a, d = studio.preset
    x, y = map(int, sparse[:2])
    for opening, closing in ((a, d), (d, a), (a, x), (x, y)):
        result = studio.warm("blend", opening, closing)
        assert len(result["pairs"]) == 5
    assert checked == [True] * 4 + [False] * 4


def test_real_routes_parity_support_scores_caching_and_distinct_contract(studio):
    app = studio
    a, d = app.preset
    assert len(app.songs) == 85051
    rows = {}
    for mode in model.MODES:
        ends = (
            (("ambient", "piano"), ("indie", "rock"))
            if mode == "tags"
            else ()
            if mode == "popular"
            else (a, d)
        )
        result = app.recommend(mode, ends)
        contract.validate(result, mode, ends, app.songs)
        assert result["route"] == mode and not result["cached"]
        rows[mode] = result["pairs"]
        if mode in contract.WARM:
            repeated = app.recommend(mode, ends)
            assert repeated["cached"] and repeated["pairs"] == rows[mode]
            assert result["shared_playlists"] == int(
                (app.extra.union.t[a] @ app.extra.union.t[d].T)[0, 0]
            )
    assert rows["distinct"][0] == rows["boost"][0]
    for mode in ("boost", "discover"):
        prior = app.extra.recommend(a, d, reserve=mode == "discover")
        for old, new in zip(prior["bridges"], rows[mode], strict=True):
            assert old["path"] == [a, *(s["id"] for s in new["songs"]), d]
            assert old["counts"] == new["counts"]
            for x, y in zip(old["facts"], new["facts"], strict=True):
                assert x["rank"] == y["rank"] and x["tail"] == y["tail"]
                assert [model.ROUTES[k] for k in x["channels"]] == y["sources"]
    assert not app.recommend("blend", (d, a))["cached"]
    assert app.recommend("tags", (("neveratagxyz",), ("jazz",)))["route"] == "empty"
    assert (
        app.recommend("tags", (("jazz", "neveratagxyz"), ("jazz",)))["route"] == "empty"
    )
    sample = deepcopy(app.recommend("blend", (a, d)))
    sample["pairs"][0]["facts"][0]["score"] += 1
    with pytest.raises(ValueError, match="Contribution mismatch"):
        contract.validate(sample, "blend", (a, d), app.songs)
