import json
import numpy as np
import pytest
from scipy.sparse import csr_matrix,coo_matrix
from mlops.bundle import contract,write_manifest,verify,FILES
from data_pipeline.aotm import file_hash

def test_semantic_sparse_hash():
    a=csr_matrix([[1.,0.],[0.,2.]])
    b=coo_matrix(([1.,1.,1.],([1,0,1],[1,0,1])),shape=(2,2))
    assert contract(a)==contract(b)
    assert contract(a)!=contract(a*2)
    with pytest.raises(ValueError):contract(csr_matrix([[-1.]]))
    with pytest.raises(ValueError):contract(csr_matrix([[float("nan")]]))

def test_bundle_tamper(tmp_path):
    for name in FILES:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(name)
    write_manifest(tmp_path,{"kind":"fixture"})
    sha=file_hash(tmp_path/"manifest.json")
    assert verify(tmp_path,sha)["kind"]=="fixture"
    (tmp_path/"catalog.csv").write_text("tampered")
    with pytest.raises(ValueError):verify(tmp_path,sha)

def test_bad_inventory(tmp_path):
    p=tmp_path/"manifest.json";p.write_text(json.dumps({"schema_version":1,"files":{"../secret":{}}}))
    with pytest.raises(ValueError):verify(tmp_path,file_hash(p))
