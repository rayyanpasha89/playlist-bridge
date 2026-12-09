"""T16i: fixed latent feature cosine and matched MLP/transformer retrieval."""
import argparse
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.neural_bridge import unique_windows
from experiments.cross_cohort import memberships,pair_rank
from experiments.compute_backend import add_device_args,configure,sync,device_metadata
from experiments.retrieval_controls import tag_indexes
from retrieval.playlist_context import Structural
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse
from experiments.modality_ablation import paired_ci
from experiments.report import table

def candidate_batch(w,n,rng,negatives=2048):
    # Include all batch positives and shared uniform alternatives, de-duplicate.
    # Explicitly mask both endpoints and the other slot's positive.
    candidates=np.unique(np.concatenate((w[:,1:3].ravel(),rng.choice(n,min(n,negatives),replace=False))))
    labels=np.searchsorted(candidates,w[:,1:3])
    return candidates,labels

def main():
    import torch
    import torch.nn.functional as F
    from retrieval.masked_bridge import Bridge
    ap=argparse.ArgumentParser()
    ap.add_argument("--epochs",type=int,default=10);ap.add_argument("--seed",type=int,default=86)
    add_device_args(ap,512);args=ap.parse_args()
    if args.epochs<1:ap.error("epochs must be positive")
    if args.embedding_optimizer=="sparse":ap.error("This architecture uses dense parameters")
    args.embedding_optimizer="dense";device,mode=configure(args,torch)
    print("Training device:",device,flush=True)
    out=Path(f"experiments/results/masked_bridge_full_q450_e{args.epochs}_s{args.seed}_{device.type}_b{args.batch_size}");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs);panel=c.validation
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    train=unique_windows(archive,{s:i for i,s in enumerate(c.songs)},c.summary["validation_start"])
    if not len(train):raise ValueError("No valid training windows")
    print("Fit training-only collaborative and tag latent factors",flush=True)
    start=perf_counter()
    with threadpool_limits(limits=args.cpu_threads):
        B,support=memberships(archive,c);tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        pl=normalize(TruncatedSVD(n_components=64,random_state=args.seed).fit_transform(B.T.tocsr())).astype(np.float32)
        tg=normalize(TruncatedSVD(n_components=64,random_state=args.seed).fit_transform(tags)).astype(np.float32)
        latent=normalize(np.concatenate((pl,tg),axis=1)).astype(np.float32)
    prep_seconds=perf_counter()-start
    mask=np.linalg.norm(latent,axis=1)>0
    if not mask[train].all():raise ValueError("Missing latent support for training window")
    features=torch.from_numpy(latent).to(device)
    models={};lossrows=[];params={}
    for name in ("mlp","transformer"):
        torch.manual_seed(args.seed);rng=np.random.default_rng(args.seed)
        m=Bridge(features,name).to(device);params[name]=sum(p.numel() for p in m.parameters())
        opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=.0001)
        print("Train",name,params[name],"parameters",flush=True)
        for epoch in range(args.epochs):
            m.train();total=torch.zeros((),device=device);seen=0;sync(device,torch);start=perf_counter()
            order=rng.permutation(len(train))
            for i in range(0,len(order),args.batch_size):
                raw=train[order[i:i+args.batch_size]]
                cand,labels=candidate_batch(raw,n,rng)
                w=torch.from_numpy(raw).to(device);ids=torch.from_numpy(cand).to(device)
                y=torch.from_numpy(labels).to(device);a,b,t,d=w.T
                logits=m(a,d,ids)
                invalid=(ids[None,:]==a[:,None])|(ids[None,:]==d[:,None])
                wrong=torch.stack((ids[None,:]==t[:,None],ids[None,:]==b[:,None]),dim=1)
                logits=logits.masked_fill(invalid[:,None,:]|wrong,-1e9)
                loss=F.cross_entropy(logits.reshape(-1,len(cand)),y.reshape(-1))
                opt.zero_grad(set_to_none=True);loss.backward();opt.step()
                total+=loss.detach()*len(raw);seen+=len(raw)
            sync(device,torch);seconds=perf_counter()-start
            row={"model":name,"epoch":epoch+1,"sampled_train_loss":float(total.item())/seen,"seconds":seconds,"windows_per_second":seen/max(seconds,1e-9)}
            if not np.isfinite(row["sampled_train_loss"]):raise RuntimeError("Nonfinite training loss")
            lossrows.append(row);print(row,flush=True)
        models[name]=m.eval()
    curator=Structural(c.interactions);playlist=Structural(B);prior=c.popularity/c.popularity.sum()
    h=defaultdict(list);rr=defaultdict(list);lat=defaultdict(list);fill=defaultdict(list);cov=defaultdict(set)
    target=np.asarray([[b,t] for _,b,t,_ in panel]);known=target>=0;safe=np.maximum(target,0)
    with torch.no_grad(),threadpool_limits(limits=1):
        cached={name:m.items(torch.arange(n,device=device)) for name,m in models.items()}
        for qi,(a,b,t,d) in enumerate(panel):
            pools=defaultdict(list);tim=defaultdict(float)
            # Both slot scores computed in one device call per architecture.
            model_scores={};model_times={}
            for name,m in models.items():
                sync(device,torch);start=perf_counter()
                q=m.queries(torch.tensor([a],device=device),torch.tensor([d],device=device))
                scores=(q[0]@cached[name].T).cpu().numpy()
                model_scores[name]=scores;model_times[name]=(perf_counter()-start)*1000
            for slot in (0,1):
                near,far=(a,d) if slot==0 else (d,a);ex=(a,d);channels={}
                for name,scorefn in (("popularity",lambda:prior),("tags_df3",lambda:(tags@(2*tags[near]+tags[far]).T).toarray().ravel()),("curator_aa",lambda:curator.score(near,far,True)),("playlist_common",lambda:playlist.score(near,far,False)),("playlist_aa",lambda:playlist.score(near,far,True))):
                    start=perf_counter();scores=scorefn();r=topk(scores,1000,ex) if name=="popularity" else positive_topk(scores,1000,ex)
                    channels[name]=(r,(perf_counter()-start)*1000)
                sync(device,torch);start=perf_counter()
                score=(features@(2*features[near]+features[far])).cpu().numpy()
                channels["latent_cosine"]=(topk(np.where(mask,score,-np.inf),1000,ex),(perf_counter()-start)*1000)
                for name,score in model_scores.items():
                    start=perf_counter();r=topk(np.where(mask,score[slot],-np.inf),1000,ex)
                    channels[name]=(r,model_times[name]/2+(perf_counter()-start)*1000)
                for k in (100,500):
                    defs={name:(r[:k],ms) for name,(r,ms) in channels.items() if name!="playlist_aa"}
                    tag,tc=channels["tags_df3"];aa,ac=channels["curator_aa"]
                    for name in ("popularity","curator_aa","playlist_aa"):
                        r,ms=channels[name];start=perf_counter();p=fuse([r[:2*k],tag[:2*k]],n,k,ex)
                        defs[name+"_tags"]=(p,ms+tc+(perf_counter()-start)*1000)
                    for name in ("latent_cosine","mlp","transformer"):
                        r,ms=channels[name];start=perf_counter();p=fuse([aa[:2*k],tag[:2*k],r[:2*k]],n,k,ex)
                        defs[name+"_aa_tags"]=(p,ms+ac+tc+(perf_counter()-start)*1000)
                    for name,(p,ms) in defs.items():pools[name,k].append(p);tim[name,k]+=ms
            for key,(left,right) in pools.items():
                k=key[1];h[key].append([b>=0 and b in left,t>=0 and t in right])
                fill[key].append((len(left)+len(right))/(2*k));cov[key].update(left);cov[key].update(right)
                start=perf_counter();rr[key].append(pair_rank(left,right,b,t));lat[key].append(tim[key]+(perf_counter()-start)*1000)
            if (qi+1)%50==0:print("Validation",qi+1,len(panel),flush=True)
    masks={"known":known,"tail":target>=10000,"isolated":known&(frame.transition_degree.to_numpy()[safe]==0),
           "window_unsupported_known":known&~np.array([i in support for i in range(n)])[safe]}
    rows=[];groups=[];effects=[]
    for (name,k),v in h.items():
        hits=np.asarray(v,dtype=bool);r=np.asarray(rr[name,k]);joint=hits.all(axis=1)
        rows.append({"method":name,"budget":k,"recall":hits.mean(),"conditional_recall":hits[known].mean(),
                     "joint_count":int(joint.sum()),"exact_top5":int(((r>0)&(r<=5)).sum()),"exact_top10":int((r>0).sum()),
                     "mrr10":np.where(r>0,1/np.maximum(r,1),0).mean(),"fill":np.mean(fill[name,k]),"candidate_coverage":len(cov[name,k])/n,"local_combined_p95_ms":np.percentile(lat[name,k],95)})
        for group,m in masks.items():groups.append({"method":name,"budget":k,"group":group,"positions":int(m.sum()),"hits":int(hits[m].sum()),"recall":float(hits[m].mean()) if m.any() else np.nan})
        for base in ("curator_aa_tags","playlist_common","latent_cosine","mlp"):
            bh=np.asarray(h[base,k],dtype=bool)
            for metric,delta in (("position",hits.mean(axis=1)-bh.mean(axis=1)),("joint",joint.astype(float)-bh.all(axis=1).astype(float))):
                lo,hi=paired_ci(delta);effects.append({"method":name,"budget":k,"baseline":base,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    metrics=pd.DataFrame(rows);loss=pd.DataFrame(lossrows)
    old=pd.read_csv("experiments/results/playlist_context_full_q450_e5_s83/metrics.csv")
    for name in ("curator_aa_tags","playlist_common","playlist_aa_tags","popularity_tags"):
        for k in (100,500):
            a=metrics[(metrics.method==name)&(metrics.budget==k)].iloc[0];b=old[(old.method==name)&(old.budget==k)].iloc[0]
            if not np.isclose(a.recall,b.recall) or a.joint_count!=b.joint_count:raise ValueError("Control replay mismatch: "+name)
    diag={"training_windows":len(train),"latent_supported_tracks":int(mask.sum()),"playlist_dimensions":64,"tag_dimensions":64,
          "latent_preparation_seconds":prep_seconds,"parameters":params,"epochs":args.epochs,"seed":args.seed,"torch_version":str(torch.__version__),**device_metadata(args,device,mode,torch)}
    metrics.to_csv(out/"metrics.csv",index=False);loss.to_csv(out/"training_loss.csv",index=False)
    pd.DataFrame(groups).to_csv(out/"subgroups.csv",index=False);pd.DataFrame(effects).to_csv(out/"paired_effects.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,5))
    for name,v in loss.groupby("model"):ax.plot(v.epoch,v.sampled_train_loss,marker="o",label=name)
    ax.set(xlabel="Epoch",ylabel="Sampled classification loss");ax.legend();fig.tight_layout();fig.savefig(out/"loss.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,7));v=metrics[metrics.budget==500].sort_values("recall");ax.barh(v.method,v.recall*100);ax.set(xlabel="Recall@500 (%)");fig.tight_layout();fig.savefig(out/"recall.png",dpi=160);plt.close(fig)
    lines=["# T16i — Latent features and masked transformer","Original development cohort only; supplementary cohorts not scored.",
           "## Setup",table(pd.DataFrame(diag.items(),columns=["check","value"])),
           "Frozen normalized 64D playlist-membership SVD and 64D weighted tag SVD, concatenated and normalized. Both architectures share data, features, sampled objective, optimizer and fixed schedule; parameter counts differ. Bidirectional two-block four-head encoder with two learned mask tokens and learned positions; no full playlist transformer or joint probability model. In-batch positives plus 2048 shared uniform alternatives, deduplicated; other true slot and endpoints masked. Unobserved alternatives are not dislikes.",
           "## Results",table(metrics),"![Retrieval](recall.png)","## Training",table(loss),"![Training curves](loss.png)",
           "Exact full-catalog scoring on chosen device, CPU stable sorting and independent rank-product decoder. Three-channel fixed fusion with AA and tags tested against original two-channel controls. Local timing includes transfers and max-depth scoring/sorting; amortizes the two-slot neural score call equally across slots. SVD fit uses training catalog, retrospective metadata. No true unseen catalog support, no final test, no AWS. Single seed exploratory; do not select on training loss."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive),"panel_sha256":ph,"scope":"original development panel only","device":str(device),"batch_size":args.batch_size},indent=2)+"\n")
    print(metrics.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
