from scipy.sparse import csr_matrix
from experiments.data_quality import band,catalog_availability,graph_summary

def test_catalog_availability():
    p=[(0,1,2,3),(0,-1,3,2),(0,4,5,1)]
    a=catalog_availability(p,4)
    assert a["both_available"]==1 and a["one_available"]==1 and a["neither_available"]==1
    assert a["position_availability"]==.5

def test_graph_topology_and_bands():
    m=csr_matrix([[0,1,0],[0,0,0],[0,0,0]])
    g=graph_summary(m)
    assert g["isolated"]==1 and g["weak_components"]==2 and g["strong_components"]==3
    assert band(1,(1,5,20))=="0-1" and band(21,(1,5,20))=="21+"
