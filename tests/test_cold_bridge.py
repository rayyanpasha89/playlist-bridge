import json
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from deployment.quality import cold_endpoint
from deployment.sprint.cold_bridge import ColdBridges, Endpoint, train_index
from retrieval.playlist_context import Structural


def fixture():
    n = 150
    songs = [str(i) for i in range(n)]
    docs = {
        s: (f"band{s} music", json.dumps({("pop" if i % 2 else "folk"): 10}))
        for i, s in enumerate(songs)
    }
    tags, _, _ = train_index([raw for _, raw in docs.values()])
    corpus = SimpleNamespace(
        songs=songs,
        artists=songs,
        popularity=np.arange(n, 0, -1),
        edges=csr_matrix((n, n)),
    )
    return ColdBridges(
        SimpleNamespace(n=n, tags=tags, c=corpus, aa=Structural(csr_matrix(np.eye(n)))),
        docs,
    )


def test_chronology_unknown_gaps_exclusions_and_duplicate_windows():
    records = [
        ("01", 1, [[0, 1, 2, 3]]),
        ("03", 2, [[0, 1, 2, 3], [0, 1], [2, 4]]),
        ("03", 3, [[3, 2, 1, 4]]),
        ("03", 4, [[3, 2, 1, 4], [0, 1, 2, 4]]),
        ("02", 5, [[4, None, 1, 3]]),
    ]
    assert cold_endpoint.choose(records, set(), {0: 0, 1: 1}, {3}, "02", "04") == [
        (4, (0, 1, 2, 4))
    ]
    with pytest.raises(ValueError, match="Outside training"):
        cold_endpoint.choose(records, set(), {}, set(), "01", "03")


def test_both_cold_no_history_no_fabricated_links():
    engine = fixture()
    missing = Endpoint()
    rows = engine.recommend(missing, missing)
    assert len(rows) == 5
    for row in rows:
        assert len(set(row["middle"])) == 2 and row["counts"] == [None, 0, None]
        assert all(list(ev) == ["Popularity"] for ev in row["evidence"])
    assert engine.tag_query(["folk", "FOLK ", "missing"]).nnz == 1
    x, y = Endpoint(tags=("folk",)), Endpoint(tags=("pop",))
    forward, channels = engine.retrieve(x, y)
    backward, _ = engine.retrieve(y, x)
    assert np.array_equal(forward[0], backward[1]) and np.array_equal(
        forward[1], backward[0]
    )
    assert forward[0][0] % 2 == 0 and forward[1][0] % 2 == 1
    assert all(set(c) == {"Tags"} for c in channels)
    assert all(len(set(slot)) == 100 for slot in forward)


def test_warm_identity_and_unknown_label_safety():
    engine = fixture()
    anchor = Endpoint(warm=1)
    for row in engine.recommend(Endpoint(text="band2 music"), anchor):
        assert not set(row["middle"]).intersection((1, 2))
        assert row["counts"] == [None, 0, 0]
    for x in (
        Endpoint(warm=-1),
        Endpoint(warm=3, text="fake"),
        Endpoint(warm=0),
        Endpoint(text="BAND1 MUSIC"),
    ):
        with pytest.raises(ValueError):
            engine.recommend(x, anchor)
    assert not engine.tag_query(["unrecognized"]).nnz
    with pytest.raises(ValueError):
        engine.retrieve(Endpoint(), Endpoint(), "undeclared")


def test_integrity_replay_and_new_endpoint_support():
    from data_pipeline.aotm import file_hash
    from deployment.sprint import cold_bridge

    result = json.loads(cold_endpoint.REPORT.read_text())
    assert result["hashes"]["source"] == file_hash(cold_endpoint.__file__)
    assert result["hashes"]["bridge"] == file_hash(cold_bridge.__file__)
    assert result["hashes"]["protocol"] == file_hash(cold_endpoint.PROTOCOL)
    main = result["overall"]
    assert (
        main["playlists"]
        == result["one"]["playlists"] + result["both"]["playlists"]
        == 252
    )
    assert main["positions"] == 504 and main["available"] == 287
    for group in ("one", "both", "overall"):
        p = result[group]
        for policy in cold_bridge.POLICIES:
            row = p[policy]
            assert row["complete_slates"] == p["playlists"]
            assert row["near_cold"] + row["near_warm"] == row["hits"] <= p["available"]
            assert row["exact"] <= row["joint_hits"] <= p["available_joint"]
        effect = p["full_minus_known"]
        assert (
            effect["gained"] - effect["displaced"]
            == p["full"]["hits"] - p["known"]["hits"]
        )
    assert result["both"]["known"]["hits"] == result["both"]["popular"]["hits"]
    assert not result["follow_up"] and main["full_minus_known"]["recall"]["ci95"][0] < 0


def test_real_cpu_fallback_and_archived_replay(tmp_path, monkeypatch):
    import os

    if os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1":
        pytest.skip("Verified bundle required")
    from streamlit.testing.v1 import AppTest

    from deployment.sprint import cold_ui, telemetry

    monkeypatch.setenv("PB_BUNDLE_ONLY", "yes")
    monkeypatch.delenv("PB_STUDY", raising=False)
    monkeypatch.setattr(telemetry, "LOG", tmp_path / "events.jsonl")
    monkeypatch.setattr(
        cold_ui, "examples", lambda: pytest.fail("Must not use extra catalog")
    )
    monkeypatch.setattr(cold_endpoint, "score", lambda: pytest.fail("Must not rescore"))
    assert cold_endpoint.reduce() == json.loads(cold_endpoint.REPORT.read_text())
    at = AppTest.from_file("../app/app.py", default_timeout=90).run()
    at.selectbox(key="demo_mode").set_value("Cold start").run()
    at.toggle(key="cold_bridge").set_value(True).run()
    assert not at.exception and at.button(key="cold_build").disabled
    at.radio(key="cold_side").set_value("Both").run()
    at.text_input(key="cold_name_0").set_value("zzfixtureaaa")
    at.text_input(key="cold_name_1").set_value("zzfixtureaaa").run()
    assert at.warning and at.button(key="cold_build").disabled
    at.text_input(key="cold_name_1").set_value("zzfixturebbb").run()
    at.button(key="cold_build").click().run()
    assert not at.exception and at.info and len(at.expander) == 5
    assert all(
        r["counts"][0] is None and r["counts"][2] is None
        for r in at.session_state["cold_bridge_result"][1]
    )
    at.text_input(key="cold_tags_0").set_value("rock, folk").run()
    assert "cold_bridge_result" not in at.session_state and not at.expander
    at.button(key="cold_build").click().run()
    assert not at.error and len(at.expander) == 5
    at.selectbox(key="demo_mode").set_value("Reference").run()
    assert "cold_bridge_result" not in at.session_state and not telemetry.LOG.exists()
