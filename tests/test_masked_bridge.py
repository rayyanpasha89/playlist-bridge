import numpy as np
from experiments.masked_bridge import candidate_batch

def test_candidate_batch():
    w=np.array([[0,1,2,3],[4,2,5,6]])
    ids,y=candidate_batch(w,8,np.random.default_rng(86),4)
    assert len(np.unique(ids))==len(ids)
    assert np.array_equal(ids[y],w[:,1:3])

def test_masked_model_shapes():
    import pytest
    torch=pytest.importorskip("torch")
    from retrieval.masked_bridge import Bridge
    x=torch.randn(12,128)
    for name in ("mlp","transformer"):
        m=Bridge(x,name)
        q=m(torch.tensor([0,1]),torch.tensor([2,3]),torch.arange(12))
        assert q.shape==(2,2,12)
        q.sum().backward()
        assert all(p.grad is not None for p in m.parameters())
