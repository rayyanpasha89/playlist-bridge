import numpy as np
from data_pipeline.aotm import windows, make_panel
from retrieval.offline import topk, rrf

def test_contiguous_segments():
    assert list(windows(["a","b","c","d","e"])) == [("a","b","c","d"),("b","c","d","e")]
    assert list(windows(["a","b","a","d"])) == []
    assert list(windows(["a","b",None,"d"])) == []

def test_panel_dedup_and_catalog_misses():
    records=[("2005","1",[["a","b","missing","d"]]),("2006","2",[["a","b","missing","d"]])]
    panel,total=make_panel(records,set(),{"a":0,"b":1,"d":2},20,42)
    assert total==1 and panel==[(0,1,-1,2)]

def test_rank_fusion_and_exclusions():
    scores=rrf([[0,1],[1,2]],4)
    assert scores[1]>scores[0]>scores[2]>scores[3]
    assert topk(scores,2,[1]).tolist()==[0,2]
    assert topk(np.ones(3),2).tolist()==[0,1]
