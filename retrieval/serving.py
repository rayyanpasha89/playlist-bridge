"""Validated local snapshot loading and classical/neural candidate retrieval."""
import json
from pathlib import Path
import numpy as np
from retrieval.playlist_context import Structural
from retrieval.modalities import positive_topk,fuse
from retrieval.offline import topk
from retrieval.joint_bridge import rank_scores
from retrieval.pair_policy import pair_scores
from data_pipeline.aotm import file_hash

class HybridSnapshot:
    def __init__(self,path,expected_catalog_hash,device="cpu"):
        import torch
        from retrieval.masked_bridge import Bridge
        path=Path(path);meta=json.loads((path/"manifest.json").read_text())
        if meta["catalog_sha256"]!=expected_catalog_hash:raise ValueError("Snapshot catalog mismatch")
        if meta["schema_version"]!=1:raise ValueError("Unsupported snapshot schema")
        for name in ("features.npy","mlp.pt"):
            if file_hash(path/name)!=meta["files"][name]:raise ValueError("Snapshot hash mismatch: "+name)
        self.features=np.load(path/"features.npy",allow_pickle=False)
        if self.features.shape!=(meta["catalog_rows"],128) or not np.isfinite(self.features).all():raise ValueError("Invalid features")
        self.device=torch.device(device);self.torch=torch
        model=Bridge(torch.from_numpy(self.features),"mlp")
        model.load_state_dict(torch.load(path/"mlp.pt",map_location="cpu",weights_only=True),strict=True)
        self.model=model.to(self.device).eval()
        with torch.no_grad():self.items=self.model.items(torch.arange(len(self.features),device=self.device))
        self.support=np.linalg.norm(self.features,axis=1)>0
    def scores(self,a,d):
        t=self.torch
        with t.no_grad():
            q=self.model.queries(t.tensor([a],device=self.device),t.tensor([d],device=self.device))
            return (q[0]@self.items.T).cpu().numpy()

class ServingRetrieval:
    def __init__(self,c,tags,snapshot=None):
        self.c=c;self.tags=tags;self.aa=Structural(c.interactions);self.n=len(c.songs);self.snapshot=snapshot
        if snapshot is not None and len(snapshot.features)!=self.n:raise ValueError("Snapshot size mismatch")
    def pools(self,a,d,k=500,neural=False):
        if not (0<=a<self.n and 0<=d<self.n) or a==d:raise ValueError("Distinct known endpoints required")
        if neural and self.snapshot is None:raise ValueError("Neural snapshot missing")
        scores=self.snapshot.scores(a,d) if neural else None
        out=[]
        for slot,(near,far) in enumerate(((a,d),(d,a))):
            g=positive_topk(self.aa.score(near,far,True),2*k,(a,d))
            t=positive_topk((self.tags@(2*self.tags[near]+self.tags[far]).T).toarray().ravel(),2*k,(a,d))
            ranks=[g,t]
            if neural:ranks.append(topk(np.where(self.snapshot.support,scores[slot],-np.inf),2*k,(a,d)))
            out.append(fuse(ranks,self.n,k,(a,d)))
        return out
