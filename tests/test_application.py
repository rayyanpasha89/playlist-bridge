import numpy as np
from types import SimpleNamespace
from scipy.sparse import csr_matrix
from retrieval.application import Application
from retrieval.serving import ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs

def fixture():
    n=8;matrix=csr_matrix(np.ones((3,n)));edges=csr_matrix(np.ones((n,n)))
    c=SimpleNamespace(songs=list(range(n)),interactions=matrix,edges=edges,skips=edges,popularity=np.ones(n))
    return Application(ServingRetrieval(c,matrix.T.tocsr()),[f"Track {i}" for i in range(n)],[str(i) for i in range(n)],"fixture",None,"cpu","fixture")

def test_app_explanations_and_parity():
    a=fixture();result=a.recommend(0,7,"aa_tags",100)
    pools=pools_for(a.service,0,7,100,"aa_tags")
    assert result["candidate_ids"]==[p.tolist() for p in pools]
    assert len(result["bridges"])==5
    assert [r["tracks"][1:3] for r in result["bridges"]]==order_pairs(pools)[:5].tolist()
    for r in result["bridges"]:
        assert len(set(r["tracks"]))==4
        for ev in r["evidence"]:assert set(ev["channel_ranks"])=={"collaborative","semantic"}

def test_app_errors():
    import pytest
    a=fixture()
    assert a.search("track 2")==[2]
    assert a.search("no such track")==[]
    with pytest.raises(ValueError):a.recommend(0,0,"aa_tags")
    with pytest.raises(ValueError):a.recommend(0,7,"mlp_aa_tags")
    with pytest.raises(ValueError):a.recommend(0,7,"aa_tags",100,.25)
