import json
from types import SimpleNamespace
import numpy as np
import pytest
from scipy.sparse import csr_matrix
from retrieval.serving import ServingRetrieval
from deployment.service import Runtime
from deployment.registry import activate,rollback,read_pointer,rehearsal
from deployment.rehearse import running,request,body

class Snapshot:
    def __init__(self,n):
        self.features=np.ones((n,128),np.float32);self.support=np.ones(n,bool)
    def scores(self,a,d):
        return np.stack((np.arange(len(self.support)), -np.arange(len(self.support)))).astype(float)

def fixture():
    n=12;b=csr_matrix(np.ones((3,n)));e=csr_matrix(np.ones((n,n)))
    c=SimpleNamespace(songs=list(range(n)),artists=[str(i//2) for i in range(n)],interactions=b,edges=e,skips=e,popularity=np.ones(n))
    return Runtime(ServingRetrieval(c,b.T.tocsr(),Snapshot(n)),
        {"release_id":"fixture","policy":"mlp_aa_tags","candidate_budget":100,"decoder_depth":100,"artist_mmr":.25},"cpu")

def test_http_contract_and_counters():
    rt=fixture()
    with running(rt) as port:
        s,r,_=request(port,body(0,11));assert s==200 and len(r["bridges"])==5
        assert all(x[0]==0 and x[-1]==11 and len(set(x))==4 for x in r["bridges"])
        for raw,expected in ((b'{"a":true,"d":1}',400),(body(1,1),400),(b"x"*1025,413),(b"not-json",400)):
            assert request(port,raw)[0]==expected
        assert request(port,path="/missing")[0]==404
        h=request(port,path="/health")[1]
        assert h["counters"]["success"]==1 and h["counters"]["rejected"]==5

def test_sanitized_failure(monkeypatch):
    rt=fixture()
    def fail(*args):raise RuntimeError("private details")
    monkeypatch.setattr(rt,"recommend",fail)
    with running(rt) as port:
        s,r,_=request(port,body(0,11))
        assert s==500 and r=={"error":"Inference failed"}
        assert request(port,path="/health")[1]["counters"]["internal_errors"]==1

def test_pointer_rehearsal(tmp_path):
    assert all(rehearsal(tmp_path).values())
    p=tmp_path/"active.json"
    before=read_pointer(p)
    with pytest.raises(ValueError):rollback(p,"stale",lambda x:None)
    assert read_pointer(p)==before

def test_failed_verifier_preserves_current(tmp_path):
    p=tmp_path/"active.json"
    activate(p,"v1",None,lambda x:None)
    def fail(x):raise ValueError("bad")
    with pytest.raises(ValueError):activate(p,"v2","v1",fail)
    assert read_pointer(p)=={"current":"v1","previous":None}
