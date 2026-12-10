"""Private immutable warm-model bundle, with verified standalone reload."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import load_npz
from data_pipeline.aotm import Corpus,file_hash
from retrieval.serving import HybridSnapshot,ServingRetrieval

MATRICES=("interactions","edges","skips","tags")
FILES=("catalog.csv","popularity.npy","interactions.npz","edges.npz","skips.npz","tags.npz",
       "model/manifest.json","model/features.npy","model/mlp.pt","environment.json")

def require(ok,message):
    if not ok:raise ValueError(message)

def contract(matrix):
    x=matrix.tocsr(copy=True);x.check_format(full_check=True)
    x.sum_duplicates();x.eliminate_zeros();x.sort_indices()
    require(np.isfinite(x.data).all() and (x.data>0).all(),"Invalid sparse values")
    h=hashlib.sha256()
    for arr,dtype in ((x.shape,"<i8"),(x.indptr,"<i8"),(x.indices,"<i8"),(x.data,"<f8")):
        h.update(np.ascontiguousarray(arr,dtype=dtype).tobytes())
    return {"shape":list(x.shape),"nnz":int(x.nnz),"semantic_sha256":h.hexdigest()}

def write_manifest(root,metadata):
    root=Path(root)
    require(not (root/"manifest.json").exists(),"Manifest already exists")
    m={**metadata,"schema_version":1,"files":{name:{"sha256":file_hash(root/name),
        "bytes":(root/name).stat().st_size} for name in FILES}}
    (root/"manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    return m

def verify(root,expected_sha):
    root=Path(root)
    require(file_hash(root/"manifest.json")==expected_sha,"Manifest hash mismatch")
    m=json.loads((root/"manifest.json").read_text())
    require(m.get("schema_version")==1 and set(m.get("files",{}))==set(FILES),"Invalid bundle schema")
    for name,record in m["files"].items():
        path=root/name
        require(path.is_file() and path.resolve().is_relative_to(root.resolve()),"Missing or external bundle file: "+name)
        require(path.stat().st_size==record["bytes"] and file_hash(path)==record["sha256"],"File hash mismatch: "+name)
    return m

def load_bundle(root,expected_sha,device="cpu"):
    root=Path(root);m=verify(root,expected_sha);n=m["catalog_rows"]
    frame=pd.read_csv(root/"catalog.csv",dtype={"song_id":str},keep_default_na=False)
    require(len(frame)==n and frame.song_id.is_unique,"Catalog identity mismatch")
    require(np.array_equal(frame.behavior_rank.to_numpy(),np.arange(1,n+1)),"Catalog order mismatch")
    pop=np.load(root/"popularity.npy",allow_pickle=False)
    require(pop.shape==(n,) and np.isfinite(pop).all() and (pop>0).all(),"Invalid popularity")
    mats={}
    for name in MATRICES:
        x=load_npz(root/(name+".npz")).tocsr()
        require(contract(x)==m["matrices"][name],"Matrix mismatch: "+name)
        mats[name]=x
    require(mats["interactions"].shape[1]==n and mats["tags"].shape[0]==n,"Item dimension mismatch")
    require(mats["edges"].shape==mats["skips"].shape==(n,n),"Graph dimension mismatch")
    require(file_hash(root/"catalog.csv")==m["catalog_sha256"],"Catalog hash mismatch")
    c=Corpus(frame.song_id.tolist(),frame.fallback_artist.tolist(),frame.fallback_text.tolist(),pop,
             mats["interactions"],mats["edges"],mats["skips"],[],{"training_cutoff":m["training_cutoff"]})
    model=HybridSnapshot(root/"model",m["catalog_sha256"],device)
    require(np.array_equal(model.model.features.detach().cpu().numpy(),model.features),"Model feature buffer mismatch")
    return ServingRetrieval(c,mats["tags"],model),m
