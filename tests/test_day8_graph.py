import numpy as np
from scipy.sparse import csr_matrix
from experiments.day8_graph import transition,ppr,positive_top

def test_ppr_mass_and_direction():
    P,d=transition(csr_matrix([[0.,1.,0.],[0.,0.,1.],[0.,0.,0.]]))
    v=ppr(P,d,0,.4,iterations=200)
    assert np.isclose(v.sum(),1)
    assert v[0]>v[1]>v[2]>0
    assert positive_top(v,2,[0]).tolist()==[1,2]

def test_dangling_and_no_backfill():
    P,d=transition(csr_matrix((3,3)))
    assert np.allclose(ppr(P,d,1,.2),[0,1,0])
    assert positive_top([0,1,0],2,[]).tolist()==[1]
