"""Opt-in AppTest with actual private catalog and checksum-verified neural weights."""
import os
from pathlib import Path
import pytest

pytestmark=pytest.mark.skipif(os.environ.get("PLAYLIST_BRIDGE_UI_REAL")!="1",reason="Private dataset/snapshot: explicit opt-in")
st=pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest
from retrieval import application
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from threadpoolctl import threadpool_limits

APP=Path(__file__).resolve().parents[1]/"app"/"app.py"

def test_real_catalog_and_neural_ui(monkeypatch):
    device=os.environ.get("PLAYLIST_BRIDGE_UI_DEVICE","mps")
    # Actual checksum-verified loader, fail rather than silently downgrade.
    model=application.load_application(device=device,allow_classical_fallback=False)
    assert model.service.snapshot is not None
    assert model.snapshot_sha256
    # Avoid rebuilding sparse indexes on every script rerun.
    monkeypatch.setattr(application,"load_application",lambda:model)
    st.cache_resource.clear()
    try:
        at=AppTest.from_file(str(APP),default_timeout=180).run()
        assert not at.exception and not at.error
        assert at.button(key="generate_bridges").disabled
        # Pick deterministic searchable known endpoints; no validation target labels.
        a=0
        aq=model.labels[a]
        assert a in model.search(aq)
        d=next(i for i in range(1,min(100,model.service.n))
               if model.labels[i]!=aq and i in model.search(model.labels[i]))
        at.text_input(key="a_query").set_value(aq)
        at.text_input(key="d_query").set_value(model.labels[d])
        at.run()
        assert not at.exception
        at.selectbox(key="a_select").set_value(a)
        at.selectbox(key="d_select").set_value(d)
        at.run()
        assert not at.exception
        for policy,budget,penalty in (("mlp_aa_tags",100,0.),("mlp_aa_tags",100,.25),
                                     ("mlp_aa_tags",500,.5),("aa_tags",100,0.),
                                     ("tags",100,0.),("opener",100,0.),("popularity",100,0.)):
            at.selectbox(key="recommendation_policy").set_value(policy)
            at.radio(key="candidate_budget").set_value(budget)
            at.run()
            if policy=="mlp_aa_tags":
                at.select_slider(key="diversity_penalty").set_value(penalty).run()
            at.checkbox(key="compare_opener").set_value(True).run()
            assert not at.exception
            at.button(key="generate_bridges").click().run()
            assert not at.exception and not at.error
            signature,result,baseline=at.session_state["bridge_result"]
            assert signature==(a,d,policy,budget,penalty,True)
            with threadpool_limits(limits=1):
                pools=pools_for(model.service,a,d,budget,policy)
                expected=order_pairs(pools)
                if penalty:expected=artist_mmr(expected,model.artists,penalty)
            assert result["candidate_ids"]==[p.tolist() for p in pools]
            assert [r["tracks"][1:3] for r in result["bridges"]]==expected[:5].tolist()
            assert baseline["policy"]=="opener"
            assert len(at.metric)==4
            assert len(at.dataframe)==len(result["bridges"])
            for r in result["bridges"]:
                assert len(set(r["tracks"]))==4
                assert r["tracks"][0]==a and r["tracks"][-1]==d
            if policy=="mlp_aa_tags":assert len(result["bridges"])==5
        at.text_input(key="d_query").set_value("nonexistent zzzzzzzzzz").run()
        assert not at.exception
        assert at.button(key="generate_bridges").disabled
        assert len(at.metric)==0
    finally:st.cache_resource.clear()
