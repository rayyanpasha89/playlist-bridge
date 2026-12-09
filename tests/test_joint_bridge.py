import numpy as np
from scipy.sparse import csr_matrix
from retrieval.joint_bridge import MarkovBridge,augment,rank_scores

def test_observed_path_and_markov():
    e=csr_matrix(np.array([[0,5,0,0],[0,0,5,0],[0,0,0,5],[0,0,0,0]],dtype=float))
    m=MarkovBridge(e,np.ones(4))
    assert m.observed_paths(0,3).tolist()==[[1,2]]
    assert m.rank(0,3,[1,2],[2,1],"markov")[0].tolist()==[1,2]
    assert np.isclose(m.prob(0,np.arange(4)).sum(),1)

def test_budget_and_ties():
    assert augment([3,2,1],np.array([[1,2],[2,3]]),0,3,1).tolist()==[1,3,2]
    assert rank_scores([1,1,1],[0,1,2],[3,3,3],2).tolist()==[[0,3],[1,3]]

def test_invalid_scores_and_empty_budget():
    assert rank_scores([np.nan,2,-np.inf,2],[0,1,2,3],[4]*4,3).tolist()==[[1,4],[3,4]]
    assert rank_scores([1],[0],[1],0).shape==(0,2)
    rng=np.random.default_rng(42)
    s=rng.integers(0,10,1000).astype(float);s[::13]=-np.inf
    idx=np.arange(len(s));expected=idx[np.argsort(-s,kind="stable")]
    expected=expected[np.isfinite(s[expected])][:10]
    assert np.array_equal(rank_scores(s,idx,idx,10)[:,0],expected)
