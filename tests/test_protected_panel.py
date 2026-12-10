import numpy as np
from evaluation.protected_panel import pilot_panel,protected_panel

def test_replay_and_source_exclusion():
    records=[("1","a",[["x","p","q","y"]]),("2","b",[["x","r","s","y"]]),("3","c",[["x","p","q","y"]]),("4","d",[["x","t","u","y"]])]
    index={"x":0,"y":1}
    p,n=pilot_panel(records,set(),index,1,43)
    assert n==3 and len(p)==1
    q,d=protected_panel(records,set(),index,{p[0][0]},{p[0][1]},1000,104)
    assert len(q)==2 and not {m for m,w in q}&{p[0][0]} and p[0][1] not in [w for m,w in q]

def test_blocked_earliest_consumes_duplicates():
    w=["a","b","c","d"];records=[("1",1,[w]),("2",2,[w])]
    q,d=protected_panel(records,set(),{"a":0,"d":1},{1},set())
    assert q==[]
