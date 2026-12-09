from types import SimpleNamespace
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from data_pipeline.graph_export import export,validate,parity_fixtures

def test_snapshot(tmp_path):
    c=SimpleNamespace(songs=["s1","s2","s3"],popularity=np.array([4,3,2]),
      edges=csr_matrix([[0,2,0],[0,0,1],[0,0,0]]),
      skips=csr_matrix([[0,0,1],[0,0,0],[0,0,0]]),
      interactions=csr_matrix([[1,1,0],[1,0,1]]))
    f=pd.DataFrame({"song_id":c.songs,"artist_id":["a","a",""],"tags_json":['{"rock":2}','{"rock":1}','{"rock":3}']})
    v,e=export(tmp_path,c,f)
    assert v=={"Track":3,"Curator":2,"Artist":1,"Tag":1}
    assert e=={"NEXT_TRACK":2,"SKIP_TRACK":1,"SELECTED":4,"PERFORMED_BY":2,"HAS_TAG":3}
    assert validate(tmp_path)==(v,e)
    assert parity_fixtures(c)[0]["next_top20"]==[("pb1:t:000001",2)]
