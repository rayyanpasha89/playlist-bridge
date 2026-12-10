"""Local application boundary using the evaluated release policy, not a second recommender."""
from dataclasses import dataclass
import json
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.retrieval_controls import tag_indexes
from retrieval.serving import ServingRetrieval,HybridSnapshot
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from evaluation.charter_metrics import artist_ild

POLICIES={"mlp_aa_tags":"Neural + collaborative + semantic","aa_tags":"Collaborative + semantic","tags":"Semantic tags","opener":"Opening track only","popularity":"Popularity"}
SNAPSHOT=Path("data/processed/serving_v1/e10_s86_mps_b512")

@dataclass
class Application:
    service: ServingRetrieval
    labels: list
    artists: list
    catalog_sha256: str
    snapshot_sha256: str|None
    device: str
    snapshot_status: str

    def search(self,text,limit=30):
        words=text.casefold().split()
        if len(text.strip())<2 or not words:return []
        return [i for i,label in enumerate(self.labels) if all(w in label.casefold() for w in words)][:limit]

    def recommend(self,a,d,policy="mlp_aa_tags",budget=100,diversity=0.):
        if policy not in POLICIES or budget not in (100,500) or diversity not in (0.,.25,.5):
            raise ValueError("Unsupported policy, budget or diversity")
        if diversity and policy!="mlp_aa_tags":raise ValueError("Artist MMR was evaluated only for the neural hybrid")
        if policy=="mlp_aa_tags" and self.service.snapshot is None:raise ValueError("Neural snapshot unavailable; select classical mode")
        start=perf_counter()
        with threadpool_limits(limits=1):
            t=perf_counter();pools,trace=pools_for(self.service,a,d,budget,policy,return_trace=True)
            retrieval_ms=(perf_counter()-t)*1000
            t=perf_counter();pairs=order_pairs(pools,100)
            if diversity:pairs=artist_mmr(pairs,self.artists,diversity)
            displayed=pairs[:5];ranking_ms=(perf_counter()-t)*1000
            t=perf_counter()
            maps=[{name:{int(track):rank+1 for rank,track in enumerate(ids)} for name,ids in channels.items()} for channels in trace]
            fused=[{int(track):rank+1 for rank,track in enumerate(pool)} for pool in pools]
            bridges=[]
            for b,c in displayed:
                path=[int(a),int(b),int(c),int(d)]
                if len(set(path))!=4:raise RuntimeError("Invalid repeated track")
                evidence=[]
                for slot,track in enumerate(path[1:3]):
                    ranks={name:m[track] for name,m in maps[slot].items() if track in m}
                    evidence.append({"track":track,"candidate_rank":fused[slot][track],"channel_ranks":ranks,
                                     "rrf_contributions":{name:1/(60+rank) for name,rank in ranks.items()} if policy in ("aa_tags","mlp_aa_tags") else {}})
                edges=[int(self.service.c.edges[x,y]) for x,y in zip(path,path[1:])]
                bridges.append({"tracks":path,"observed_transition_counts":edges,"evidence":evidence})
            explanation_ms=(perf_counter()-t)*1000
        return {"policy":policy,"budget":budget,"diversity":diversity,"candidate_counts":[len(p) for p in pools],
                "candidate_ids":[p.tolist() for p in pools],"bridges":bridges,
                "artist_ild5":artist_ild(displayed,self.artists),"distinct_middle_tracks":len(set(displayed.ravel().tolist())),
                "timing":{"retrieval_ms":retrieval_ms,"ranking_ms":ranking_ms,"explanation_ms":explanation_ms,"total_ms":(perf_counter()-start)*1000}}

def load_application(device="auto",allow_classical_fallback=True):
    import torch
    if device=="auto":device="mps" if torch.backends.mps.is_available() else "cpu"
    if device not in ("cpu","mps"):raise ValueError("Expected auto, cpu or mps")
    if device=="mps" and not torch.backends.mps.is_available():raise ValueError("MPS unavailable")
    torch.set_num_threads(8)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    meta=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    expected=meta["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog checksum mismatch")
    c=load_corpus(get_archive(),1000000,450,endpoint_catalog_size=2500)
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order mismatch")
    with threadpool_limits(limits=1):
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
    snapshot=None;snapshot_sha=None;status="Neural snapshot verified"
    try:
        prior=json.loads(Path("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json").read_text())
        snapshot_sha=file_hash(SNAPSHOT/"manifest.json")
        if snapshot_sha!=prior["snapshot_manifest_sha256"]:raise ValueError("Snapshot manifest mismatch")
        snapshot=HybridSnapshot(SNAPSHOT,expected,device)
    except (FileNotFoundError,ValueError,RuntimeError) as exc:
        if not allow_classical_fallback:raise
        snapshot_sha=None
        status=f"Classical-only mode: neural snapshot missing or invalid ({type(exc).__name__}). No unverified weights loaded."
    labels=[]
    for i,row in enumerate(frame.itertuples(index=False)):
        title=getattr(row,"title",None);artist=getattr(row,"artist_name",None)
        labels.append(f"{title} — {artist}" if pd.notna(title) and pd.notna(artist) else c.documents[i])
    return Application(ServingRetrieval(c,tags,snapshot),labels,[str(a).strip().casefold() or "unknown" for a in c.artists],expected,snapshot_sha,device,status)
