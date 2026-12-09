"""T16d endpoint-conditioned neural retrieval, device-aware, training-only positives."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from time import perf_counter
from collections import defaultdict
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from experiments.retrieval_controls import tag_indexes
from retrieval.offline import OfflineRetrieval,topk
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import rank_scores
from experiments.modality_ablation import paired_ci
from experiments.report import table
from experiments.compute_backend import add_device_args,configure,sync,device_metadata

def unique_windows(path,index,cutoff):
    seen=set()
    for p in playlists(path):
        if not p.get("timestamp") or p["timestamp"]>=cutoff:continue
        for seg in p["filtered_lists"]:
            for w in windows(seg):
                if all(s in index for s in w):seen.add(tuple(index[s] for s in w))
    return np.array(sorted(seen),dtype=np.int64).reshape(-1,4)

def main():
    import torch
    from torch import nn
    import torch.nn.functional as F
    ap=argparse.ArgumentParser();ap.add_argument("--epochs",type=int,default=5);ap.add_argument("--seed",type=int,default=82);add_device_args(ap,256);args=ap.parse_args()
    if args.epochs<1:ap.error("epochs must be positive")
    device,opt_mode=configure(args,torch);torch.manual_seed(args.seed)
    print(f"Training device: {device}, embedding optimizer: {opt_mode}, batch: {args.batch_size}",flush=True)
    out=Path(f"experiments/results/neural_bridge_full_q450_e{args.epochs}_s{args.seed}_{device.type}_{opt_mode}_b{args.batch_size}");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs);panel=c.validation
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Validation panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    train=unique_windows(archive,{s:i for i,s in enumerate(c.songs)},c.summary["validation_start"])
    if not len(train):raise RuntimeError("No training windows")
    support=np.bincount(train.ravel(),minlength=n)>0
    print(f"{len(train):,} distinct training windows; {support.sum():,} supported IDs",flush=True)
    with threadpool_limits(limits=1):
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        content=normalize(TruncatedSVD(n_components=64,random_state=args.seed).fit_transform(tags)).astype(np.float32)
    tag_support=np.diff(tags.indptr)>0
    # Project fixed content into the same embedding dimension; missing content is explicit zero.
    class Model(nn.Module):
        def __init__(self,hybrid):
            super().__init__();self.hybrid=hybrid
            self.emb=nn.Embedding(n,64,sparse=(opt_mode=="sparse"));nn.init.normal_(self.emb.weight,std=.05)
            self.register_buffer("support",torch.from_numpy(support))
            self.register_buffer("content",torch.from_numpy(content))
            self.content_proj=nn.Linear(64,64,bias=False) if hybrid else None
            self.query=nn.Sequential(nn.Linear(128,128),nn.ReLU(),nn.Linear(128,128))
        def items(self,i):
            e=self.emb(i)*self.support[i].unsqueeze(-1)
            if self.hybrid:e=e+self.content_proj(self.content[i])
            return e
        def forward(self,a,d):
            return self.query(torch.cat((self.items(a),self.items(d)),dim=-1)).reshape(-1,2,64)
    models={};loss_rows=[]
    for name,hybrid in (("neural_id",False),("neural_hybrid",True)):
        torch.manual_seed(args.seed)
        m=Model(hybrid).to(device)
        sparse=(torch.optim.SparseAdam if opt_mode=="sparse" else torch.optim.Adam)(m.emb.parameters(),lr=.01)
        dense=torch.optim.Adam([p for name,p in m.named_parameters() if name!="emb.weight"],lr=.002)
        rng=np.random.default_rng(args.seed)
        for ep in range(args.epochs):
            sync(device,torch);start=perf_counter();total=torch.zeros((),device=device);seen=0
            for ids in np.array_split(rng.permutation(len(train)),max(1,int(np.ceil(len(train)/args.batch_size)))):
                w=torch.from_numpy(train[ids]).to(device);a,b,t,d=w.T
                q=m(a,d);targets=torch.stack((b,t),dim=1)
                # Shared uniform sampled alternatives, with true/endpoint/other positive masked.
                neg=torch.from_numpy(rng.choice(n,size=min(256,n),replace=False)).to(device)
                pos=(q*m.items(targets)).sum(-1,keepdim=True)
                ns=q@m.items(neg).T
                invalid=(neg[None,:]==w[:,:,None]).any(dim=1)
                ns=ns.masked_fill(invalid[:,None,:],-1e9)
                logits=torch.cat((pos,ns),dim=-1).reshape(-1,1+len(neg))
                loss=F.cross_entropy(logits,torch.zeros(logits.shape[0],dtype=torch.long,device=device))
                sparse.zero_grad();dense.zero_grad();loss.backward();sparse.step();dense.step()
                total+=loss.detach()*len(ids);seen+=len(ids)
            sync(device,torch)
            row={"model":name,"epoch":ep+1,"sampled_train_loss":float(total.item())/seen,"seconds":perf_counter()-start,"windows_per_second":seen/max(perf_counter()-start,1e-9)}
            loss_rows.append(row);print(row,flush=True)
        m.eval();models[name]=m
    hits=defaultdict(list);pairs=defaultdict(list);lat=defaultdict(list);fills=defaultdict(list)
    target=np.array([[b,t] for _,b,t,_ in panel])
    B=c.interactions.copy().astype(float);B.data[:]=1;BT=B.T.tocsr()
    degree=np.asarray(B.sum(axis=1)).ravel();aa=np.divide(1,np.log(np.maximum(degree,2)),out=np.zeros_like(degree),where=degree>1)
    old=OfflineRetrieval(c,500)
    with torch.no_grad(),threadpool_limits(limits=1):
        itemmat={name:m.items(torch.arange(n,device=device)) for name,m in models.items()}
        for qi,(a,b,t,d) in enumerate(panel):
            pools=defaultdict(list);times=defaultdict(float)
            start=perf_counter()
            for name,m in models.items():
                st=perf_counter();scores=(m(torch.tensor([a],device=device),torch.tensor([d],device=device))[0]@itemmat[name].T).cpu().numpy()
                ok=support|(tag_support if name=="neural_hybrid" else False)
                for slot in (0,1):
                    pools[name].append(topk(np.where(ok,scores[slot],-np.inf),500,(a,d)))
                times[name]=(perf_counter()-st)*1000
            for slot in (0,1):
                near,far=(a,d) if slot==0 else (d,a);ex=(a,d)
                st=perf_counter();pop=topk(old.prior,1000,ex);pc=(perf_counter()-st)*1000
                st=perf_counter();tagrank=positive_topk((tags@(2*tags[near]+tags[far]).T).toarray().ravel(),1000,ex);tc=(perf_counter()-st)*1000
                st=perf_counter();g=topk(old.graph(a,d,slot),1000,ex);gc=(perf_counter()-st)*1000
                st=perf_counter();sim=BT@(aa*(2*B[:,near].toarray().ravel()+B[:,far].toarray().ravel()));ar=positive_topk(sim,500,ex);ac=(perf_counter()-st)*1000
                st=perf_counter();gt=fuse([g,tagrank],n,500,ex);gtt=gc+tc+(perf_counter()-st)*1000
                st=perf_counter();pt=fuse([pop,tagrank],n,500,ex);ptt=pc+tc+(perf_counter()-st)*1000
                for name,pool,ms in (("popularity",pop[:500],pc),("tags_df3",tagrank[:500],tc),("adamic_adar",ar,ac),("graph_tags_df3",gt,gtt),("pop_tags_df3",pt,ptt)):
                    pools[name].append(pool);times[name]+=ms
            for name,(left,right) in pools.items():
                for k in (100,500):
                    key=(name,k);l=left[:k];r=right[:k]
                    hits[key].append([b>=0 and b in l,t>=0 and t in r]);fills[key].append((len(l)+len(r))/(2*k))
                    # Equal independent rank-product decoder across methods; top100 depth.
                    ll=l[:100];rr=r[:100];bb=np.repeat(ll,len(rr));tt=np.tile(rr,len(ll))
                    s=-np.log1p(np.repeat(np.arange(len(ll)),len(rr)))-np.log1p(np.tile(np.arange(len(rr)),len(ll)))
                    start=perf_counter();ranked=rank_scores(np.where(bb!=tt,s,-np.inf),bb,tt,10)
                    m=np.flatnonzero((ranked[:,0]==b)&(ranked[:,1]==t))
                    pairs[key].append(int(m[0]+1) if len(m) else 0);lat[key].append(times[name]+(perf_counter()-start)*1000)
            if (qi+1)%50==0:print(f"Validation {qi+1}/{len(panel)}",flush=True)
    masks={"all":np.ones_like(target,dtype=bool),"known":target>=0,"tail":target>=10000,
           "window_unseen_known":(target>=0)&~support[np.maximum(target,0)],
           "isolated":(target>=0)&(frame.transition_degree.to_numpy()[np.maximum(target,0)]==0)}
    rows=[];groups=[];effects=[]
    for (name,k),values in hits.items():
        h=np.array(values);r=np.array(pairs[name,k]);base=np.array(hits["adamic_adar",k]);delta=h.mean(axis=1)-base.mean(axis=1)
        lo,hi=paired_ci(delta)
        rows.append({"method":name,"budget":k,"recall":h.mean(),"joint_count":int(h.all(axis=1).sum()),"exact_top5":int(((r>0)&(r<=5)).sum()),"exact_top10":int((r>0).sum()),
                     "mrr10":np.where(r>0,1/np.maximum(r,1),0).mean(),"fill":np.mean(fills[name,k]),"local_retrieval_plus_decode_p95_ms":np.percentile(lat[name,k],95),"delta_vs_aa":delta.mean(),"lo":lo,"hi":hi})
        for group,mask in masks.items():
            groups.append({"method":name,"budget":k,"group":group,"positions":int(mask.sum()),"hits":int(h[mask].sum()),"recall":float(h[mask].mean()) if mask.any() else np.nan})
        for baseline in ("adamic_adar","graph_tags_df3","pop_tags_df3"):
            bh=np.array(hits[baseline,k])
            for metric,diff in (("position",h.mean(axis=1)-bh.mean(axis=1)),("joint",h.all(axis=1).astype(float)-bh.all(axis=1).astype(float))):
                lo,hi=paired_ci(diff);effects.append({"method":name,"budget":k,"baseline":baseline,"metric":metric,"delta":diff.mean(),"lo":lo,"hi":hi})
    df=pd.DataFrame(rows);df.to_csv(out/"metrics.csv",index=False);pd.DataFrame(groups).to_csv(out/"subgroups.csv",index=False)
    pd.DataFrame(effects).to_csv(out/"paired_effects.csv",index=False);pd.DataFrame(loss_rows).to_csv(out/"training_loss.csv",index=False)
    diag={"unique_windows":len(train),"window_supported_tracks":int(support.sum()),"tag_supported_tracks":int(tag_support.sum()),"epochs":args.epochs,"seed":args.seed,"torch_version":str(torch.__version__),"parameters":{name:sum(p.numel() for p in model.parameters()) for name,model in models.items()},**device_metadata(args,device,opt_mode,torch)}
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    lines=["# T16d — Neural endpoint retrieval","Fixed full catalog; reused validation; exploratory single seed",
           "## Training support",table(pd.DataFrame(diag.items(),columns=["check","value"])),
           "## Model comparison",table(df),"## Training objective",table(pd.DataFrame(loss_rows)),
           "All distinct valid chronological training windows; endpoints condition two separate query embeddings. Sampled softmax over one positive and up to 256 uniform alternatives, masking all four known window IDs. Sampled classification loss not full-catalog likelihood. ID-only restricts to window-supported IDs; hybrid includes tag-supported items using fixed 64D truncated-SVD tags. Not a transformer or fully joint likelihood. All methods use same full universe and max K, except evidence-only methods may underfill; report fill. Equal rank-product decoder depth100. GPU runs use dense Adam by default rather than CPU SparseAdam; changes optimizer update semantics and is not a pure hardware comparison. Dense scoring is on the selected device; host transfer and CPU sorting included. Timing includes exact score scan and top500 sorting even at K100; no AWS/ANN claims. Unseen catalog targets remain misses; window-unseen is not true cold start. Paired effects and subgroup support in CSV. No final test."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive),"panel_sha256":ph,"scope":"training windows; reused validation; exact local neural retrieval","device":str(device),"embedding_optimizer":opt_mode,"batch_size":args.batch_size},indent=2)+"\n")
    print(df.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
