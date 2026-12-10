import numpy as np
from retrieval.cold_transfer import exact_top,penalized_pool,cold_fusion
from retrieval.offline import topk

def test_exact_selection_ties():
    s=np.array([3.,2.,2.,2.,-np.inf,1.])
    for k in range(1,8):assert np.array_equal(exact_top(s,k),topk(s,k))
    assert not len(exact_top(s,0))

def test_penalty_membership_and_order():
    p=np.array([0,1,2]);pop=np.array([1000.,1.,2.])
    assert np.array_equal(penalized_pool(p,pop,0),p)
    q=penalized_pool(p,pop,.7)
    assert set(q)==set(p) and q[0]==1

def test_cold_fusion():
    assert cold_fusion([5,6],[7,6],3).tolist()==[6,5,7]
