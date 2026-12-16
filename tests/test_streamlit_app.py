"""AppTest exercises app/app.py with real retrieval on a small synthetic catalog.
Only the application loader is replaced. No private data or network is needed.
"""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

st=pytest.importorskip("streamlit")
from scipy.sparse import csr_matrix
from streamlit.testing.v1 import AppTest

from retrieval import application
from retrieval.application import Application
from retrieval.release_policy import artist_mmr, order_pairs, pools_for
from retrieval.serving import ServingRetrieval

APP=Path(__file__).resolve().parents[1]/"app"/"app.py"

class FixtureSnapshot:
    """Deterministic stand-in for the model scores, NOT a trained neural network."""
    def __init__(self,n):
        self.features=np.ones((n,128),dtype=np.float32)
        self.support=np.ones(n,dtype=bool)
    def scores(self,a,d):
        x=np.arange(len(self.support),dtype=float)
        return np.stack((-abs(x-(a+1)),-abs(x-(d-1))))

def fixture_application(neural=True,empty_tags=False):
    n=12
    b=csr_matrix(np.ones((4,n),dtype=float))
    edges=csr_matrix(np.ones((n,n),dtype=float))
    c=SimpleNamespace(songs=list(range(n)),interactions=b,edges=edges,
                      skips=edges,popularity=np.arange(n,0,-1,dtype=float))
    tags=csr_matrix((n,4)) if empty_tags else b.T.tocsr()
    snapshot=FixtureSnapshot(n) if neural else None
    return Application(ServingRetrieval(c,tags,snapshot),
        [f"Fixture song {i:02d}" for i in range(n)],
        [f"artist-{i//2}" for i in range(n)],"fixture-catalog",
        "fixture-snapshot" if neural else None,"cpu",
        "Synthetic neural scores" if neural else "Classical-only mode: test fixture")

@pytest.fixture(autouse=True)
def clear_app_cache():
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()

def start(monkeypatch,app):
    monkeypatch.setattr(application,"load_application",lambda:app)
    at=AppTest.from_file(str(APP),default_timeout=30).run()
    assert not at.exception
    assert not at.error
    return at

def choose(at,a="Fixture song 00",d="Fixture song 11"):
    at.text_input(key="a_query").set_value(a)
    at.text_input(key="d_query").set_value(d)
    at.run()
    assert not at.exception
    return at

def generate(at):
    assert not at.button(key="generate_bridges").disabled
    at.button(key="generate_bridges").click().run()
    assert not at.exception
    assert not at.error
    return at.session_state["bridge_result"][1]

def assert_rendered(at,result):
    assert len(at.metric)==4
    assert len(result["bridges"])==5
    assert len(at.dataframe)==5
    assert sum(s.value.startswith("Bridge ") for s in at.subheader)==5
    for bridge in result["bridges"]:
        assert len(set(bridge["tracks"]))==4
        assert len(bridge["evidence"])==2
    for table in at.dataframe:
        df=table.value
        assert len(df)>0
        assert {"Track","Candidate rank","Evidence channel","Channel rank"}<=set(df.columns)

def test_startup_and_empty_search(monkeypatch):
    at=start(monkeypatch,fixture_application())
    assert at.title[0].value=="Playlist Bridge"
    assert at.button(key="generate_bridges").disabled
    assert len(at.metric)==0
    at.text_input(key="a_query").set_value("no matching song zzz").run()
    assert not at.exception
    assert any("No matching" in c.value for c in at.caption)
    assert at.button(key="generate_bridges").disabled

def test_same_endpoints_blocked(monkeypatch):
    at=choose(start(monkeypatch,fixture_application()),"Fixture song 03","Fixture song 03")
    assert at.button(key="generate_bridges").disabled
    assert any("distinct" in w.value for w in at.warning)

def test_generate_neural_and_evidence(monkeypatch):
    app=fixture_application();at=choose(start(monkeypatch,app))
    assert at.selectbox(key="recommendation_policy").value=="mlp_aa_tags"
    at.select_slider(key="diversity_penalty").set_value(0.).run()
    result=generate(at);assert_rendered(at,result)
    assert result["policy"]=="mlp_aa_tags"
    p=pools_for(app.service,0,11,100,"mlp_aa_tags")
    assert result["candidate_ids"]==[x.tolist() for x in p]
    assert [r["tracks"][1:3] for r in result["bridges"]]==order_pairs(p)[:5].tolist()
    for bridge in result["bridges"]:
        assert bridge["tracks"][0]==0 and bridge["tracks"][-1]==11
        for ev in bridge["evidence"]:
            assert set(ev["channel_ranks"])=={"collaborative","semantic","neural"}
            for name,rank in ev["channel_ranks"].items():
                assert np.isclose(ev["rrf_contributions"][name],1/(60+rank))

def test_switch_model_and_clear_stale_result(monkeypatch):
    at=choose(start(monkeypatch,fixture_application()))
    generate(at)
    at.selectbox(key="recommendation_policy").set_value("aa_tags").run()
    assert not at.exception
    assert len(at.metric)==0
    assert "bridge_result" not in at.session_state
    assert at.select_slider(key="diversity_penalty").disabled
    at.selectbox(key="recommendation_policy").set_value("mlp_aa_tags").run()
    assert len(at.metric)==0
    at.selectbox(key="recommendation_policy").set_value("aa_tags").run()
    at.radio(key="candidate_budget").set_value(500).run()
    result=generate(at);assert_rendered(at,result)
    assert result["policy"]=="aa_tags" and result["budget"]==500 and result["diversity"]==0

def test_mmr_and_opener_comparison(monkeypatch):
    app=fixture_application();at=choose(start(monkeypatch,app))
    at.select_slider(key="diversity_penalty").set_value(.5)
    at.checkbox(key="compare_opener").set_value(True)
    at.run()
    result=generate(at);assert_rendered(at,result)
    expected=artist_mmr(order_pairs(pools_for(app.service,0,11,100,"mlp_aa_tags")),app.artists,.5)
    assert [r["tracks"][1:3] for r in result["bridges"]]==expected[:5].tolist()
    assert result["diversity"]==.5
    assert at.session_state["bridge_result"][2]["policy"]=="opener"
    assert any(s.value=="Opening-only comparison" for s in at.subheader)

def test_classical_fallback_controls(monkeypatch):
    at=choose(start(monkeypatch,fixture_application(neural=False)))
    assert at.selectbox(key="recommendation_policy").value=="aa_tags"
    assert "Neural + collaborative + semantic" not in at.selectbox(key="recommendation_policy").options
    assert at.select_slider(key="diversity_penalty").disabled
    result=generate(at);assert_rendered(at,result)
    assert result["policy"]=="aa_tags"

@pytest.mark.parametrize("live", ["no", "yes"])
def test_cascade_without_snapshot_returns_to_classical(monkeypatch, live):
    from deployment.sprint import ui

    def unexpected_client(*args, **kwargs):
        pytest.fail("No cascade client should start without a neural snapshot")

    monkeypatch.setenv("PB_DEMO_LIVE", live)
    monkeypatch.setattr(ui, "demo_resource", unexpected_client)
    at = start(monkeypatch, fixture_application(neural=False))
    at.selectbox(key="demo_mode").set_value("Sprint cascade").run()
    at.session_state["sprint_result"] = ("stale", {})
    at.session_state["impression"] = ("stale", "mmr", True)
    choose(at)
    assert any("Select Reference" in w.value for w in at.warning)
    assert "sprint_result" not in at.session_state
    assert "impression" not in at.session_state
    assert not any(b.key == "sprint_generate" for b in at.button)
    at.selectbox(key="demo_mode").set_value("Reference").run()
    result = generate(choose(at))
    assert result["policy"] == "aa_tags"
    assert_rendered(at, result)

def test_no_positive_evidence(monkeypatch):
    at=choose(start(monkeypatch,fixture_application(neural=False,empty_tags=True)))
    at.selectbox(key="recommendation_policy").set_value("tags").run()
    result=generate(at)
    assert result["bridges"]==[]
    assert any("Insufficient candidate evidence" in w.value for w in at.warning)

def test_loading_failure(monkeypatch):
    def fail():raise ValueError("fixture checksum mismatch")
    monkeypatch.setattr(application,"load_application",fail)
    at=AppTest.from_file(str(APP),default_timeout=30).run()
    assert not at.exception
    assert any("fixture checksum mismatch" in e.value for e in at.error)

def test_request_failure_clears_previous_result(monkeypatch):
    app=fixture_application();at=choose(start(monkeypatch,app))
    generate(at)
    def fail(*args,**kwargs):raise RuntimeError("fixture request failure")
    monkeypatch.setattr(app,"recommend",fail)
    at.button(key="generate_bridges").click().run()
    assert not at.exception
    assert any("fixture request failure" in e.value for e in at.error)
    assert "bridge_result" not in at.session_state
    assert len(at.metric)==0


def test_popularity_override_and_session_reset(monkeypatch):
    from deployment.sprint import telemetry, ui

    app = fixture_application()
    at = choose(start(monkeypatch, app))
    generate(at)
    at.selectbox(key="demo_mode").set_value("Sprint cascade").run()

    def unexpected(*args, **kwargs):
        pytest.fail("No neural or remote scoring for the popularity override")

    monkeypatch.setattr(app.service.snapshot, "scores", unexpected)
    monkeypatch.setattr(ui, "demo_resource", unexpected)
    at.toggle(key="popularity_only").set_value(True).run()
    assert "sprint_result" not in at.session_state and not at.exception
    result = generate(choose(at))
    assert result["policy"] == "popularity"
    assert all(
        set(ev["channel_ranks"]) == {"popularity"}
        for r in result["bridges"]
        for ev in r["evidence"]
    )
    saved = telemetry.LOG.read_bytes()
    at.button(key="clear_session").click().run()
    assert not at.exception and not at.error
    assert not at.toggle(key="popularity_only").value
    assert at.selectbox(key="demo_mode").value == "Reference"
    assert not any(at.text_input(key=k).value for k in ("a_query", "d_query"))
    assert "impression" not in at.session_state and "bridge_result" not in at.session_state
    assert not at.metric and at.button(key="generate_bridges").disabled
    assert telemetry.LOG.read_bytes() == saved
