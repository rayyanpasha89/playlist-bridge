import numpy as np
import pytest
from data_pipeline.sequence_audit import contiguous_runs,raw_window_reasons,window_weights,effective_size,edge_auxiliary

def test_no_gap_bridging():
    assert list(contiguous_runs(["a","b",None,"c","d","e","f"]))==[("a","b"),("c","d","e","f")]
    assert raw_window_reasons(["a","b",None,"c","d","e","f"])=={"missing_id":3,"valid":1}
    assert raw_window_reasons(["a","b","a","d"])=={"repeated_id":1}

def test_weight_mass():
    w=window_weights([1,4,2],[.5,.2,1.])
    assert all(np.isclose(x.sum(),3) for x in w.values())
    assert effective_size(w["unique"])==3 and effective_size(w["frequency"])<3

def test_aux_masks_and_gradients():
    torch=pytest.importorskip("torch")
    from retrieval.masked_bridge import Bridge
    m=Bridge(torch.randn(8,128),"mlp")
    q=edge_auxiliary(m,torch.tensor([[0,1],[2,3]]),torch.arange(8))
    assert q.shape==(2,2,8) and q[0,0,0]<-1e8 and q[0,1,1]<-1e8
    assert q[0,0,1]>-1e8 and q[0,1,0]>-1e8
    q[:,0,4].sum().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in m.parameters())
