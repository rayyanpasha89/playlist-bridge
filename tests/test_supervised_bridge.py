import numpy as np
from scipy.sparse import csr_matrix
from experiments.supervised_bridge import sample_rows,decode

def test_training_samples_no_injection():
    p=np.array([2,3,4]);x=np.arange(6).reshape(3,2)
    assert sample_rows(p,x,99,np.random.default_rng(73)) is None
    xx,y=sample_rows(p,x,3,np.random.default_rng(73))
    assert y.tolist()==[1,0,0] and xx[0].tolist()==x[1].tolist()

def test_decoder_distinct_pair():
    p=decode(np.array([1,2]),np.array([1,3]),np.array([0.,-1.]),np.array([0.,-2.]))
    assert p[0].tolist()==[2,1] and all(a!=b for a,b in p)
