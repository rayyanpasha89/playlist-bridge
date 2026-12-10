import numpy as np
from types import SimpleNamespace
from scipy.sparse import csr_matrix
from retrieval.serving import ServingRetrieval
from retrieval.candidate_ranker import PairFeatures,candidate_context,grades,sample_pairs,FEATURES
from retrieval.release_policy import pools_for

class Snapshot:
    def __init__(self,n):
        self.features=np.eye(n,dtype=np.float32);self.support=np.ones(n,bool)
    def scores(self,a,d):return np.stack((np.arange(len(self.support)), -np.arange(len(self.support)))).astype(float)

def test_pair_feature_contract():
    n=8;B=csr_matrix(np.ones((3,n)));E=csr_matrix(np.ones((n,n)))
    c=SimpleNamespace(songs=list(range(n)),artists=[str(i) for i in range(n)],interactions=B,
                      edges=E,skips=E,popularity=np.arange(1,n+1,dtype=float))
    s=ServingRetrieval(c,B.T.tocsr(),Snapshot(n));p,ns,ts=candidate_context(s,0,7,4)
    assert all(np.array_equal(a,b) for a,b in zip(p,pools_for(s,0,7,4,"mlp_aa_tags")))
    pp,x=PairFeatures(s).arrays(0,7,p,ns,ts,2,inject=(1,6))
    assert x.shape==(len(pp),len(FEATURES)) and np.isfinite(x).all()
    assert all(len({0,7,int(b),int(c)})==4 for b,c in pp)
    assert any(np.array_equal(r,[1,6]) for r in pp)

def test_grading_and_sample():
    p=np.array([[1,2],[1,3],[4,2],[4,3]])
    x=np.zeros((4,len(FEATURES)),np.float32)
    assert grades(p,(1,2)).tolist()==[3,1,1,0]
    assert grades(p,(-1,2)).tolist()==[1,0,1,0]
    xx,y,w=sample_pairs(p,x,(1,2),np.random.default_rng(3))
    assert sorted(y.tolist())==[0,1,1,3] and np.isclose(w.sum(),1)
    assert sample_pairs(p,x,(6,7),np.random.default_rng(3)) is None
