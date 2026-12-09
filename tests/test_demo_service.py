import numpy as np
from scipy.sparse import csr_matrix
from types import SimpleNamespace
from retrieval.demo_service import DemoService

def test_demo_distinct():
    B=csr_matrix(np.ones((2,5)))
    c=SimpleNamespace(songs=list(range(5)),interactions=B,edges=csr_matrix(np.ones((5,5))),popularity=np.ones(5))
    result=DemoService(c,B.T.tocsr()).recommend(0,4,k=3,limit=5)
    assert result["bridges"]
    for r in result["bridges"]:
        assert len(set(r["tracks"]))==4 and r["tracks"][0]==0 and r["tracks"][-1]==4
