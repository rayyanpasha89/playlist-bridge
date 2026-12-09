import numpy as np
from data_pipeline.aotm import make_panel
from experiments.catalog_fusion import weighted_fusion

def test_common_endpoints_and_recoverable_hidden_ids():
    records=[("2005","1",[["a","b","c","d"]]),("2006","2",[["c","b","a","d"]])]
    index={"a":0,"d":1,"b":2,"c":3}
    panel,total=make_panel(records,set(),index,20,42,{"a":0,"d":1})
    assert panel==[(0,2,3,1)] and total==1

def test_weighted_fusion_excludes_unretrieved_and_endpoints():
    lists=[np.array([0,2]),np.array([3,2]),np.array([4])]
    assert weighted_fusion(lists,(1,1,0),6,5,(0,1)).tolist()==[2,3]
    assert weighted_fusion(lists,(0,0,1),6,5,(0,1)).tolist()==[4]
