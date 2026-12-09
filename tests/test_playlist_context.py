import numpy as np
from retrieval.playlist_context import context_samples,matrix_from_rows,Structural

def test_matched_context_and_gaps():
    members,local,broad=context_samples([[0,1],[2],[3,4]],np.random.default_rng(83))
    assert members==[0,1,2,3,4]
    assert local==[(0,1),(1,0),(3,4),(4,3)]
    assert [a for a,b in local]==[a for a,b in broad]
    assert all(a!=b and b in members for a,b in broad)

def test_playlist_structural():
    B=matrix_from_rows([0,0,1,1],[0,1,0,2],2,3)
    scores=Structural(B).score(0,1,True)
    assert scores.shape==(3,) and scores[1]>scores[2]>0
