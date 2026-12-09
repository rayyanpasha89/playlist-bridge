import numpy as np
from evaluation.charter_metrics import distinct_top,slot_metrics,artist_ild,gini,query_metrics,exposure_summary
from retrieval.release_policy import order_pairs,artist_mmr,matched_destination

def test_distinct_slot():
    assert distinct_top([1,1,2,3],2)==[1,2]
    assert slot_metrics(2,[1,2])["ndcg"]==1/np.log2(3)
    assert slot_metrics(-1,[])["hit"]==0

def test_artist_and_gini():
    assert artist_ild([(0,1),(2,3)],["a","b","c","d"])==1.
    assert gini([1,1,1])==0.
    assert np.isclose(gini([0,0,3]),2/3)
    assert exposure_summary({0:2},["a","b"])["coverage10"]==.5

def test_pairs_and_metrics():
    p=[[1,2,3],[2,3,1]];r=order_pairs(p)
    assert len(r)==6 and all(x!=y for x,y in r)
    v,ids=query_metrics((1,2),p,r,["x","a","b","c"],np.ones(4))
    assert v["exact1"]==v["ndcg10"]==1.
    assert v["novelty_bits10"]==2.
    assert query_metrics((-1,2),p,r,["x","a","b","c"],np.ones(4))[0]["recall"]==.5
    assert len(ids)==6
    assert np.array_equal(artist_mmr(r,["x","a","b","c"],0),r)
    diverse=artist_mmr(r,["x","a","b","c"],.5)
    assert set(map(tuple,diverse))==set(map(tuple,r))

def test_matched_destination():
    flags=np.ones(500,dtype=bool);flags[10]=False;flags[11]=False
    assert matched_destination(0,10,flags,90,1,500)==11
    assert matched_destination(11,10,flags,90,1,500) is None
