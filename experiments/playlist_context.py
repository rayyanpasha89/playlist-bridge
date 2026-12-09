"""T16e: playlist context versus short-range Item2Vec-style neural retrieval."""
import argparse
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,playlists,file_hash
from retrieval.playlist_context import context_samples,matrix_from_rows,Structural
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import rank_scores
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table
from experiments.compute_backend import add_device_args,configure,sync,device_metadata

def training_data(archive,c,seed):
    idx={s:i for i,s in enumerate(c.songs)};rows=[];cols=[];local=[];broad=[];m=0
    rng=np.random.default_rng(seed)
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["validation_start"]:continue
        # Preserve missing/unknown boundaries, even if source contract changes.
        segments=[]
        for raw in p["filtered_lists"]:
            seg=[]
            for s in raw:
                if s in idx:seg.append(idx[s])
                else:
                    if seg:segments.append(seg);seg=[]
            if seg:segments.append(seg)
        members,l,b=context_samples(segments,rng)
        if members:
            rows.extend([m]*len(members));cols.extend(members);m+=1
        local.extend(l);broad.extend(b)
    return matrix_from_rows(rows,cols,m,len(idx)),np.asarray(local,dtype=np.int64).reshape(-1,2),np.asarray(broad,dtype=np.int64).reshape(-1,2)

def fit_sgns(pairs,n,epochs,seed,device='cpu',opt_mode='sparse',batch_size=1024):
    import torch
    from torch import nn
    import torch.nn.functional as F
    device=torch.device(device);torch.manual_seed(seed);rng=np.random.default_rng(seed)
    dim=64;negatives=16
    src=nn.Embedding(n,dim,sparse=(opt_mode=="sparse")).to(device);dst=nn.Embedding(n,dim,sparse=(opt_mode=="sparse")).to(device)
    nn.init.normal_(src.weight,std=.05);nn.init.normal_(dst.weight,std=.05)
    opt=(torch.optim.SparseAdam if opt_mode=="sparse" else torch.optim.Adam)(list(src.parameters())+list(dst.parameters()),lr=.01)
    counts=np.bincount(pairs[:,1],minlength=n).astype(float);dist=counts**.75;dist/=dist.sum()
    support=np.bincount(pairs.ravel(),minlength=n)>0
    losses=[]
    for ep in range(epochs):
        total=torch.zeros((),device=device);seen=0;sync(device,torch);start=perf_counter()
        order=rng.permutation(len(pairs))
        for i in range(0,len(order),batch_size):
            batch=pairs[order[i:i+batch_size]];a,b=torch.from_numpy(batch).to(device).T
            neg=torch.from_numpy(rng.choice(n,size=(len(batch),negatives),p=dist)).to(device)
            h=src(a);positive=(h*dst(b)).sum(-1);negative=(h[:,None,:]*dst(neg)).sum(-1)
            mask=(neg!=a[:,None])&(neg!=b[:,None])
            loss=(-F.logsigmoid(positive)-(F.logsigmoid(-negative)*mask).sum(-1)).mean()
            opt.zero_grad();loss.backward();opt.step()
            total+=loss.detach()*len(batch);seen+=len(batch)
        sync(device,torch)
        losses.append({"epoch":ep+1,"sampled_sgns_loss":float(total.item())/seen,"seconds":perf_counter()-start,"pairs_per_second":seen/max(perf_counter()-start,1e-9)})
        print(losses[-1],flush=True)
    with torch.no_grad():
        # Do not include untrained source or context vectors in representation.
        a_seen=torch.from_numpy(np.bincount(pairs[:,0],minlength=n)>0).to(device)[:,None]
        b_seen=torch.from_numpy(counts>0).to(device)[:,None]
        mat=F.normalize(src.weight*a_seen+dst.weight*b_seen,dim=-1).detach()
    return mat,support,losses,2*n*dim

def main():
    import torch
    ap=argparse.ArgumentParser();ap.add_argument("--epochs",type=int,default=5);ap.add_argument("--seed",type=int,default=83);add_device_args(ap,1024);args=ap.parse_args()
    if args.epochs<1:ap.error("epochs must be positive")
    device,opt_mode=configure(args,torch)
    print(f"Training device: {device}, embedding optimizer: {opt_mode}, batch: {args.batch_size}",flush=True)
    out=Path(f"experiments/results/playlist_context_full_q450_e{args.epochs}_s{args.seed}_{device.type}_{opt_mode}_b{args.batch_size}");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs);panel=c.validation
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    print("Build playlist membership and matched context pairs",flush=True)
    B,local,broad=training_data(archive,c,args.seed)
    if len(local)!=len(broad) or not len(local) or not np.array_equal(local[:,0],broad[:,0]):raise ValueError("Context matching failed")
    diag={"playlist_rows":B.shape[0],"playlist_track_nnz":B.nnz,"curator_track_nnz":c.interactions.nnz,
          "matched_positive_pairs_per_model":len(local),"local_distinct_pairs":len(np.unique(local,axis=0)),"broad_distinct_pairs":len(np.unique(broad,axis=0)),
          "identical_context_draw_fraction":float((local[:,1]==broad[:,1]).mean()),"epochs":args.epochs,"seed":args.seed,"torch_version":str(torch.__version__),**device_metadata(args,device,opt_mode,torch)}
    embeddings={};losses=[]
    for name,pairs in (("item2vec_local",local),("item2vec_playlist",broad)):
        print("Train",name,flush=True)
        mat,support,rows,params=fit_sgns(pairs,n,args.epochs,args.seed,device,opt_mode,args.batch_size)
        embeddings[name]=(mat,support);diag[name+"_supported_tracks"]=int(support.sum());diag[name+"_parameters"]=params
        losses.extend({"model":name,**r} for r in rows)
    hit=defaultdict(list);joint=defaultdict(list);ranks=defaultdict(list);time=defaultdict(list);fill=defaultdict(list);coverage=defaultdict(set)
    targets=np.asarray([[b,t] for _,b,t,_ in panel])
    with threadpool_limits(limits=1):
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        curator=Structural(c.interactions);playlist=Structural(B)
        prior=c.popularity/c.popularity.sum()
        for qi,(a,b,t,d) in enumerate(panel):
            pools=defaultdict(list);tim=defaultdict(float)
            for slot in (0,1):
                near,far=(a,d) if slot==0 else (d,a);ex=(a,d)
                st=perf_counter();pop=topk(prior,1000,ex);pc=(perf_counter()-st)*1000
                st=perf_counter();tag=positive_topk((tags@(2*tags[near]+tags[far]).T).toarray().ravel(),1000,ex);tc=(perf_counter()-st)*1000
                channels={"popularity":(pop,pc),"tags_df3":(tag,tc)}
                for name,model,weighted in (("curator_aa",curator,True),("playlist_aa",playlist,True),("playlist_common",playlist,False)):
                    st=perf_counter();r=positive_topk(model.score(near,far,weighted),1000,ex);channels[name]=(r,(perf_counter()-st)*1000)
                for name,(mat,support) in embeddings.items():
                    st=perf_counter();score=(mat@(2*mat[near]+mat[far])).cpu().numpy();r=topk(np.where(support,score,-np.inf),1000,ex)
                    channels[name]=(r,(perf_counter()-st)*1000)
                for k in (100,500):
                    definitions={name:(r[:k],ms) for name,(r,ms) in channels.items()}
                    for name in ("popularity","curator_aa","playlist_aa","item2vec_local","item2vec_playlist"):
                        r,ms=channels[name];st=perf_counter();f=fuse([r[:2*k],tag[:2*k]],n,k,ex)
                        definitions[name+"_tags"]=(f,ms+tc+(perf_counter()-st)*1000)
                    for name,(pool,ms) in definitions.items():
                        pools[name,k].append(pool);tim[name,k]+=ms
            for (name,k),(left,right) in pools.items():
                key=name,k;h=[b>=0 and b in left,t>=0 and t in right];hit[key].append(h);joint[key].append(all(h));fill[key].append((len(left)+len(right))/(2*k));coverage[key].update(left);coverage[key].update(right)
                st=perf_counter();l=left[:100];r=right[:100];bb=np.repeat(l,len(r));tt=np.tile(r,len(l))
                s=-np.log1p(np.repeat(np.arange(len(l)),len(r)))-np.log1p(np.tile(np.arange(len(r)),len(l)))
                pairs=rank_scores(np.where(bb!=tt,s,-np.inf),bb,tt,10)
                x=np.flatnonzero((pairs[:,0]==b)&(pairs[:,1]==t));ranks[key].append(int(x[0]+1) if len(x) else 0);time[key].append(tim[key]+(perf_counter()-st)*1000)
            if (qi+1)%50==0:print(f"Validation {qi+1}/{len(panel)}",flush=True)
    rows=[];effects=[];groups=[]
    masks={"known":targets>=0,"tail":targets>=10000,"isolated":(targets>=0)&(frame.transition_degree.to_numpy()[np.maximum(targets,0)]==0)}
    for name,(_,s) in embeddings.items():masks[name+"_unsupported_known"]=(targets>=0)&~s[np.maximum(targets,0)]
    for (name,k),values in hit.items():
        h=np.asarray(values,dtype=bool);rr=np.asarray(ranks[name,k])
        rows.append({"method":name,"budget":k,"recall":h.mean(),"joint_count":int(h.all(axis=1).sum()),
                     "exact_top5":int(((rr>0)&(rr<=5)).sum()),"exact_top10":int((rr>0).sum()),"mrr10":np.where(rr>0,1/np.maximum(rr,1),0).mean(),
                     "fill":np.mean(fill[name,k]),"candidate_coverage":len(coverage[name,k])/n,"local_combined_p95_ms":np.percentile(time[name,k],95)})
        for group,mask in masks.items():groups.append({"method":name,"budget":k,"group":group,"positions":int(mask.sum()),"hits":int(h[mask].sum()),"recall":float(h[mask].mean()) if mask.any() else np.nan})
        for baseline in ("curator_aa","popularity_tags","item2vec_local"):
            bh=np.asarray(hit[baseline,k],dtype=bool)
            for metric,delta in (("position",h.mean(axis=1)-bh.mean(axis=1)),("joint",h.all(axis=1).astype(float)-bh.all(axis=1).astype(float))):
                lo,hi=paired_ci(delta);effects.append({"method":name,"budget":k,"baseline":baseline,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(rows);g=pd.DataFrame(groups);e=pd.DataFrame(effects);loss=pd.DataFrame(losses)
    m.to_csv(out/"metrics.csv",index=False);g.to_csv(out/"subgroups.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False);loss.to_csv(out/"training_loss.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    d=m[m.budget==500].sort_values("recall")
    fig,ax=plt.subplots(figsize=(9,6));ax.barh(d.method,d.recall*100);ax.set(xlabel="Hidden-position recall (%)",title="Playlist context retrieval — K500");fig.tight_layout();fig.savefig(out/"recall.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    for name,v in loss.groupby("model"):ax.plot(v.epoch,v.sampled_sgns_loss,marker="o",label=name)
    ax.set(xlabel="Epoch",ylabel="Sampled SGNS loss",title="Training objectives (not validation loss)");ax.legend();fig.tight_layout();fig.savefig(out/"loss.png",dpi=160);plt.close(fig)
    lines=["# T16e — Playlist context and Item2Vec-style retrieval","Rayyan Pasha · reused validation only",
           "## Training support",table(pd.DataFrame(diag.items(),columns=["check","value"])),
           "Playlist membership is unordered; never join sequence edges across gaps. Matched local/broad positives share the same anchor occurrence and sample count. Broad context may include the adjacent track. Singleton anchors and unsupported items cannot learn ID embeddings from this objective. SGNS uses 16 sampled alternatives, context frequency^.75 distribution separately per representation, so comparison changes both context and induced negative distribution. Colliding anchor/positive negatives masked. Not calibrated probabilities or dislikes.",
           "## Retrieval results",table(m),"![Recall](recall.png)","## Learning curves",table(loss),"![Training loss](loss.png)",
           "Playlist AA uses playlist degree; curator AA uses curator degree. Embeddings normalized input+context vectors; exact cosine dot product, fixed endpoint weighting, equal candidate budgets and fixed rank-product decoder depth100. GPU runs default to dense Adam instead of SparseAdam (different optimizer semantics); neural score scan runs on selected device with CPU transfer and stable sorting. Local timing includes shared channel work and max-depth sorting, no deployed latency. Subgroups and paired intervals in CSV; candidate coverage not displayed-slate coverage. Single seed and reused validation; no independent confirmation. No true catalog-unseen retrieval yet, no AWS.",
           "## Gate","Compare broad/local context, AA+tags and simple controls before selecting further neural work. Do not adopt a model on training loss or small exploratory differences alone."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive),"panel_sha256":ph,"scope":"training playlist context; reused validation only","device":str(device),"embedding_optimizer":opt_mode,"batch_size":args.batch_size},indent=2)+"\n")
    print(m.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
