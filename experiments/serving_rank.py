"""T17b: reproducible MLP snapshot, ordered pair scoring and beyond-accuracy evaluation.
Original development cohort only; no final test or cloud writes.
"""
import argparse
from collections import defaultdict,Counter
import hashlib
import json
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.neural_bridge import unique_windows
from experiments.cross_cohort import memberships
from experiments.compute_backend import add_device_args,configure,sync
from experiments.masked_bridge import candidate_batch
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.pair_policy import pair_scores,rerank_pairs
from retrieval.joint_bridge import rank_scores

def train_model(train,features,args,device,torch):
    from retrieval.masked_bridge import Bridge
    import torch.nn.functional as F
    torch.manual_seed(args.seed);rng=np.random.default_rng(args.seed)
    m=Bridge(features,"mlp").to(device)
    opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=.0001)
    rows=[];n=len(features)
    for epoch in range(args.epochs):
        m.train();total=torch.zeros((),device=device);seen=0
        sync(device,torch);start=perf_counter();order=rng.permutation(len(train))
        for i in range(0,len(order),args.batch_size):
            raw=train[order[i:i+args.batch_size]];cand,labels=candidate_batch(raw,n,rng)
            w=torch.from_numpy(raw).to(device);ids=torch.from_numpy(cand).to(device);y=torch.from_numpy(labels).to(device)
            a,b,c,d=w.T;logits=m(a,d,ids)
            invalid=(ids[None,:]==a[:,None])|(ids[None,:]==d[:,None])
            wrong=torch.stack((ids[None,:]==c[:,None],ids[None,:]==b[:,None]),dim=1)
            logits=logits.masked_fill(invalid[:,None,:]|wrong,-1e9)
            loss=F.cross_entropy(logits.reshape(-1,len(cand)),y.reshape(-1))
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
            total+=loss.detach()*len(raw);seen+=len(raw)
        sync(device,torch);seconds=perf_counter()-start
        row={"epoch":epoch+1,"loss":float(total.item())/seen,"seconds":seconds}
        if not np.isfinite(row["loss"]):raise RuntimeError("Nonfinite loss")
        rows.append(row);print(row,flush=True)
    return m.eval(),rows

def train_middle(train,features,args,device,torch):
    # Directed projected middle-edge similarity: all windows, not candidate-conditioned.
    # Shared negative samples + in-batch targets, fixed temperature. No validation fitting.
    import torch.nn.functional as F
    from torch import nn
    torch.manual_seed(args.seed+1);rng=np.random.default_rng(args.seed+1)
    src=nn.Linear(128,64,bias=False).to(device);dst=nn.Linear(128,64,bias=False).to(device)
    opt=torch.optim.AdamW(list(src.parameters())+list(dst.parameters()),lr=.001,weight_decay=.0001)
    rows=[];n=len(features)
    for epoch in range(args.epochs):
        total=torch.zeros((),device=device);seen=0;sync(device,torch);start=perf_counter()
        order=rng.permutation(len(train))
        for i in range(0,len(order),args.batch_size):
            raw=train[order[i:i+args.batch_size]]
            cand=np.unique(np.r_[raw[:,2],rng.choice(n,min(n,2048),replace=False)])
            w=torch.from_numpy(raw).to(device);ids=torch.from_numpy(cand).to(device)
            y=torch.from_numpy(np.searchsorted(cand,raw[:,2])).to(device)
            a,b,c,d=w.T
            p=F.normalize(src(features[b]),dim=-1);q=F.normalize(dst(features[ids]),dim=-1)
            logits=(p@q.T)/.07
            invalid=(ids[None,:]==a[:,None])|(ids[None,:]==b[:,None])|(ids[None,:]==d[:,None])
            loss=F.cross_entropy(logits.masked_fill(invalid,-1e9),y)
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
            total+=loss.detach()*len(raw);seen+=len(raw)
        sync(device,torch);row={"epoch":epoch+1,"loss":float(total.item())/seen,"seconds":perf_counter()-start}
        if not np.isfinite(row["loss"]):raise RuntimeError("Nonfinite loss")
        rows.append(row);print("middle",row,flush=True)
    with torch.no_grad():
        return F.normalize(src(features),dim=-1).cpu().numpy(),F.normalize(dst(features),dim=-1).cpu().numpy(),rows

def gini(exposure):
    x=np.sort(np.asarray(exposure,dtype=float));n=len(x)
    return float((2*np.dot(np.arange(1,n+1),x)/(n*x.sum())-(n+1)/n)) if x.sum() else 0.

def main():
    import torch
    ap=argparse.ArgumentParser();ap.add_argument("--epochs",type=int,default=10);ap.add_argument("--seed",type=int,default=86)
    add_device_args(ap,512);args=ap.parse_args()
    if args.epochs<1:ap.error("epochs must be positive")
    args.embedding_optimizer="dense";device,_=configure(args,torch)
    root=Path("data/processed/serving_v1")
    snap=root/f"e{args.epochs}_s{args.seed}_{device.type}_b{args.batch_size}"
    out=Path(f"experiments/results/serving_rank_e{args.epochs}_s{args.seed}_{device.type}_b{args.batch_size}")
    if (snap/"manifest.json").exists() or (out/"run_metadata.json").exists():raise FileExistsError("Run exists; preserve evidence and choose a different seed")
    snap.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv");meta=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    expected=meta["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs)
    ph=hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order mismatch")
    train=unique_windows(archive,{s:i for i,s in enumerate(c.songs)},c.summary["validation_start"])
    with threadpool_limits(limits=args.cpu_threads):
        B,_=memberships(archive,c);tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        pl=normalize(TruncatedSVD(n_components=64,random_state=args.seed).fit_transform(B.T.tocsr())).astype(np.float32)
        tg=normalize(TruncatedSVD(n_components=64,random_state=args.seed).fit_transform(tags)).astype(np.float32)
        latent=normalize(np.concatenate((pl,tg),axis=1)).astype(np.float32)
    features=torch.from_numpy(latent).to(device)
    if not (np.linalg.norm(latent,axis=1)[train]>0).all():raise ValueError("Missing support")
    m,loss=train_model(train,features,args,device,torch)
    # Save private artifact; feature buffer already stored separately, preserve complete state for strict load.
    np.save(snap/"features.npy",latent,allow_pickle=False)
    torch.save({k:v.detach().cpu() for k,v in m.state_dict().items()},snap/"mlp.pt")
    manifest={"schema_version":1,"catalog_sha256":expected,"catalog_rows":n,"seed":args.seed,
              "epochs":args.epochs,"optimizer":"AdamW","batch_size":args.batch_size,
              "files":{p:file_hash(snap/p) for p in ("features.npy","mlp.pt")}}
    (snap/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    loaded=HybridSnapshot(snap,expected,str(device));retriever=ServingRetrieval(c,tags,loaded)
    # Numerical round-trip on fixed synthetic endpoint indices, not selected target labels.
    with torch.no_grad():
        ids=torch.arange(n,device=device);scores=(m.queries(torch.tensor([0],device=device),torch.tensor([1],device=device))[0]@m.items(ids).T).cpu().numpy()
    if not np.allclose(scores,loaded.scores(0,1),atol=1e-5,rtol=1e-4):raise ValueError("Snapshot round-trip mismatch")
    src,dst,midloss=train_middle(train,features,args,device,torch)
    # No dense catalog square. Pair score is computed only for bounded candidate pairs.
    def middle(b,c):
        return np.einsum("ij,ij->i",src[b],dst[c])
    results=defaultdict(list);exposure=defaultdict(Counter);joint=[];poshits=[]
    for qi,(a,b,t,d) in enumerate(c.validation):
        with threadpool_limits(limits=1):
            start=perf_counter();left,right=retriever.pools(a,d,500,True);retrieval_ms=(perf_counter()-start)*1000
            joint.append(b in left and t in right);poshits.append([b in left,t in right])
            for name,depth,weight,div in (("independent100",100,0.,False),("independent500",500,0.,False),("middle100",100,2.,False),("middle500",500,2.,False),("middle100_mmr",100,2.,True)):
                start=perf_counter();bb,cc,s=pair_scores(left,right,depth,middle if weight else None,weight)
                pairs=rerank_pairs(bb,cc,s,latent) if div else rank_scores(s,bb,cc,10)
                rank=next((i+1 for i,(x,y) in enumerate(pairs) if x==b and y==t),0)
                # Position-aware NDCG, 20 positions across top 10 pairs, one relevance bit per slot.
                relevance=np.asarray([(x==b,y==t) for x,y in pairs],dtype=float).reshape(-1,2)
                discounts=1/np.log2(np.arange(len(pairs))+2)
                ndcg=float((relevance.sum(axis=1)*discounts).sum()/(2*discounts.sum())) if len(pairs) else 0.
                # NDCG name avoided: this is normalized discounted slot-match rate (duplicates possible).
                shown=pairs.ravel();exposure[name].update(shown.tolist())
                if len(pairs)>1:
                    v=normalize(np.concatenate((latent[pairs[:,0]],latent[pairs[:,1]]),axis=1));sim=v@v.T
                    ild=float((1-sim[np.triu_indices(len(v),1)]).mean())
                else:ild=0.
                novelty=float((-np.log2(c.popularity[shown]/c.popularity.sum())).mean()) if len(shown) else 0.
                results[name].append((rank,ndcg,ild,novelty,retrieval_ms+(perf_counter()-start)*1000,int(b in left[:depth] and t in right[:depth])))
        if (qi+1)%50==0:print("Development",qi+1,len(c.validation),flush=True)
    rows=[];effects=[]
    for name,v in results.items():
        z=np.asarray(v);r=z[:,0];counts=np.zeros(n)
        for i,count in exposure[name].items():counts[i]=count
        rows.append({"method":name,"queries":len(z),"both_in_decoder_pool":int(z[:,5].sum()),"exact_top5":int(((r>0)&(r<=5)).sum()),"exact_top10":int((r>0).sum()),
            "pair_mrr10":np.where(r>0,1/np.maximum(r,1),0).mean(),"discounted_slot_match_rate":z[:,1].mean(),"pair_latent_ild":z[:,2].mean(),"novelty_bits":z[:,3].mean(),"displayed_catalog_coverage":float((counts>0).mean()),"exposure_gini_all_catalog":gini(counts),"local_combined_p95_ms":np.percentile(z[:,4],95)})
        base=np.asarray(results["independent100"])
        for label,delta in (("exact_top10",(r>0).astype(float)-(base[:,0]>0).astype(float)),("discounted_slot_match_rate",z[:,1]-base[:,1])):
            lo,hi=paired_ci(delta);effects.append({"method":name,"metric":label,"delta":delta.mean(),"lo":lo,"hi":hi})
    metrics=pd.DataFrame(rows)
    # Record smoke test without exporting any individual tracks or query IDs.
    smoke=[]
    for a,d in ((0,1),(0,100),(100,2500),(2500,10000)):
        with threadpool_limits(limits=1):
            left,right=retriever.pools(a,d,500,True);bb,cc,s=pair_scores(left,right,100);pairs=rank_scores(s,bb,cc,5)
        assert len(pairs)>0 and all(len({a,int(x),int(y),d})==4 for x,y in pairs)
        smoke.append({"case":len(smoke)+1,"left_candidates":len(left),"right_candidates":len(right),"valid_bridges":len(pairs)})
    metrics.to_csv(out/"ranking_metrics.csv",index=False);pd.DataFrame(effects).to_csv(out/"paired_effects.csv",index=False)
    pd.DataFrame(loss).to_csv(out/"mlp_loss.csv",index=False);pd.DataFrame(midloss).to_csv(out/"middle_loss.csv",index=False);pd.DataFrame(smoke).to_csv(out/"smoke.csv",index=False)
    diag={"catalog_rows":n,"training_windows":len(train),"retrieval_recall500":float(np.mean(poshits)),"joint500":int(sum(joint)),"snapshot_roundtrip":True,"synthetic_endpoint_smoke_passed":len(smoke),"device":str(device),"seed":args.seed,"optimizer":"AdamW"}
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"panel_sha256":ph,"aotm_sha256":file_hash(archive),"snapshot_manifest_sha256":file_hash(snap/"manifest.json"),"scope":"original development only"},indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# T17b — Serving snapshot and ordered-pair ranking","Local development only; no final test or deployment.",table(pd.DataFrame(diag.items(),columns=["check","value"])),table(metrics),table(pd.DataFrame(smoke)),
       "Rebuilt MLP+AA+tags, private checksum-verified serving snapshot. Independent rank product vs directed learned middle similarity (weight2), depth100/500, fixed MMR penalty .25 on top100 pair shortlist. Directed middle training uses all valid windows and sampled alternatives; no validation fitting. Pair recovery, normalized discounted slot matches (not NDCG), latent pair ILD, catalog-wide exposure Gini, novelty and local combined timings. Gini includes zero-exposure tracks. No listener coherence claims. Smoke cases are deterministic catalog-index endpoints, not UI/browser testing. No new cohort or test scores. Snapshot remains private."])+ "\n")
    print(metrics.to_string(index=False));print(diag);print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
