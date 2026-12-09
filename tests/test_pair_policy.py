import numpy as np
from retrieval.pair_policy import pair_scores,rerank_pairs
from retrieval.joint_bridge import rank_scores

def test_pair_scores_distinct():
    b,c,s=pair_scores([1,2],[1,3],2)
    assert np.isneginf(s[(b==c)]).all()
    pairs=rank_scores(s,b,c,10)
    assert len(pairs)==3 and all(x!=y for x,y in pairs)

def test_middle_and_diversity():
    b,c,s=pair_scores([0,1],[2,3],2,lambda b,c: np.asarray((b==1)&(c==3),float),10)
    assert rank_scores(s,b,c,1).tolist()==[[1,3]]
    pairs=rerank_pairs(b,c,s,np.eye(4),limit=3)
    assert len(pairs)==3 and len(set(map(tuple,pairs)))==3
