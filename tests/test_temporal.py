import numpy as np
import pytest
from scipy.sparse import csr_matrix
from retrieval.temporal import age_days,recency_weights,js_divergence,top_overlap,TemporalGraph

def test_decay_and_boundaries():
    assert age_days("2000-01-01T00:00:00","2000-01-02T12:00:00")==1.5
    assert recency_weights(365)==(1.,1.,.5)
    assert recency_weights(366)[1]==0.
    assert recency_weights(730)[2]==.25
    with pytest.raises(ValueError):age_days("2001-01-01","2000-01-01")

def test_distribution_drift():
    assert js_divergence({"a":1},{"a":10})==0.
    assert js_divergence({"a":1},{"b":1})==1.
    assert np.isclose(js_divergence({"a":2,"b":1},{"b":3}),js_divergence({"b":3},{"a":2,"b":1}))
    assert top_overlap({"a":2,"b":1},{"b":2,"c":1},2)==1/3

def test_directional_graph():
    E=csr_matrix(np.array([[0,4,0,0],[0,0,2,0],[0,0,0,3],[0,0,0,0]],float))
    S=csr_matrix(np.array([[0,0,2,0],[0,0,0,2],[0,0,0,0],[0,0,0,0]],float))
    g=TemporalGraph(E,S);p=np.ones(4)/4
    l=g.score(0,3,0,p);r=g.score(0,3,1,p)
    assert np.isclose(l.sum(),1) and np.isclose(r.sum(),1)
    assert np.argmax(l)==1 and np.argmax(r)==2
