import numpy as np
from experiments.cold_quota import quota_merge

def test_quota():
    a=np.arange(100);b=np.arange(100,200)
    r=quota_merge(a,b,20,.1)
    assert len(r)==20 and len(set(r))==20
    assert np.array_equal(r[r<100],a[:18])
    assert np.array_equal(r[r>=100],b[:2])
    assert r[9]==100 and r[19]==101

def test_shortfall():
    a=np.arange(100);b=np.array([100])
    assert len(quota_merge(a,b,20,.2))==20
    assert len(quota_merge([],b,20,.2))==1
    assert len(quota_merge([],[],20,.2))==0
