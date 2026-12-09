import numpy as np
import pandas as pd
from retrieval.modalities import positive_topk,fuse,TagSimilarity,AcousticSimilarity

def test_positive_and_fusion_exclusions():
    assert positive_topk([0,1,2,0],3,(2,)).tolist()==[1]
    assert fuse([[1],[2]],4,4,(2,)).tolist()==[1]

def test_tags_and_missing_audio():
    t=TagSimilarity(['{"rock": 10}','{}','{"rock": 1}'])
    assert t.score(0,1)[2]>0 and t.score(0,1)[1]==0
    f=pd.DataFrame({"msd_tempo":[120.,120.,np.nan],"msd_loudness":[-8.,-8.,-8.],
       "msd_key":[0.,1.,np.nan],"msd_mode":[1.,1.,np.nan],"msd_key_confidence":[.5,.5,np.nan],"msd_mode_confidence":[.5,.5,np.nan]})
    a=AcousticSimilarity(f)
    assert np.allclose(a.score(0,2),[1,1,0])
    assert a.score(0,2,True)[1]<1
