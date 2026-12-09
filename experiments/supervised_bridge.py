"""T15b: train-only supervised slot ranking with an internal chronological split."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,make_panel,file_hash
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import rank_scores
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table

FEATURES=("log_rank","log_pop","log_left_count","log_right_count","graph_score",
          "near_tag_cosine","far_tag_cosine","near_artist","far_artist",
          "tag_present","endpoint_tag_present")
K=500
DEPTH=100

def prefix_data(path,songs,val_start):
    idx={s:i for i,s in enumerate(songs)};n=len(songs)
    dates=sorted(p["timestamp"] for p in playlists(path) if p.get("timestamp") and p["timestamp"]<val_start)
    cutoff=dates[int(.8*len(dates))]
    freq=Counter();edges=Counter();skips=Counter();seen=set();late=[];counts=Counter()
    for p in playlists(path):
        ts=p.get("timestamp")
        if not ts or ts>=val_start:continue
        segments=p["filtered_lists"]
        if ts>=cutoff:
            late.append((ts,p["mix_id"],segments));counts["example_period_playlists"]+=1;continue
        counts["prefix_playlists"]+=1
        freq.update({idx[s] for seg in segments for s in seg if s in idx})
        for seg in segments:
            edges.update((idx[a],idx[b]) for a,b in zip(seg,seg[1:]) if a in idx and b in idx)
            skips.update((idx[a],idx[b]) for a,b in zip(seg,seg[2:]) if a in idx and b in idx)
            seen.update(windows(seg))
    def mat(x):
        pairs=list(x)
        return coo_matrix(([x[p] for p in pairs],([a for a,b in pairs],[b for a,b in pairs])),shape=(n,n),dtype=np.float32).tocsr()
    train,eligible=make_panel(late,seen,idx,1500,73,{s:i for i,s in enumerate(songs[:2500])})
    counts["eligible_example_playlists"]=eligible;counts["sampled_examples"]=len(train)
    return mat(edges),mat(skips),np.asarray([freq[i] for i in range(n)],float),train,cutoff,dict(counts)

class SlotFeatures:
    def __init__(self,edges,skips,pop,tags,artists):
        self.edges=edges;self.forward=(edges,skips);self.backward=(skips.T.tocsr(),edges.T.tocsr())
        self.pop=pop;self.prior=(pop+1)/(pop.sum()+len(pop));self.tags=tags;self.artists=artists
        self.tag_present=np.diff(tags.indptr)>0
        self.n=len(pop)
    def pool(self,a,d,slot):
        near,far=(a,d) if slot==0 else (d,a)
        l=self.forward[slot].getrow(a).toarray().ravel()
        r=self.backward[slot].getrow(d).toarray().ravel()
        g=((l+5*self.prior)/(l.sum()+5)+(r+5*self.prior)/(r.sum()+5))/2
        # Two sparse dot products also expose separate endpoint affinities.
        nt=(self.tags@self.tags[near].T).toarray().ravel()
        ft=(self.tags@self.tags[far].T).toarray().ravel()
        ex=(a,d)
        pool=fuse([topk(g,2*K,ex),positive_topk(2*nt+ft,2*K,ex)],self.n,K,ex)
        rank=np.arange(1,len(pool)+1)
        art=self.artists[pool]
        x=np.column_stack((np.log(rank),np.log1p(self.pop[pool]),np.log1p(l[pool]),np.log1p(r[pool]),g[pool],
              nt[pool],ft[pool],(art!="")&(art==self.artists[near]),(art!="")&(art==self.artists[far]),
              self.tag_present[pool],np.full(len(pool),self.tag_present[near] or self.tag_present[far])))
        return pool,x

def sample_rows(pool,x,target,rng):
    """Retain one naturally retrieved positive and up to 50 hard/random negatives."""
    pos=np.flatnonzero(pool==target)
    if target<0 or not len(pos):return None
    p=int(pos[0]);negative=np.flatnonzero(pool!=target)
    hard=negative[:20];rest=negative[20:]
    random=rng.choice(rest,size=min(30,len(rest)),replace=False)
    ids=np.r_[p,hard,random]
    y=np.zeros(len(ids),dtype=int);y[0]=1
    return x[ids],y

def decode(left,right,ls,rs,edges=None):
    b=np.repeat(left[:DEPTH],min(DEPTH,len(right)));c=np.tile(right[:DEPTH],min(DEPTH,len(left)))
    score=np.repeat(ls[:DEPTH],min(DEPTH,len(right)))+np.tile(rs[:DEPTH],min(DEPTH,len(left)))
    if edges is not None:
        score=score+.25*np.log1p(np.asarray(edges[b,c]).ravel())
    return rank_scores(np.where(b!=c,score,-np.inf),b,c,10)

def main():
    out=Path("experiments/results/supervised_bridge_full_q450");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    panel=c.validation;ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    print("Build chronological prefix graph and held-out training examples",flush=True)
    E,S,pop,train,cutoff,diag=prefix_data(archive,c.songs,c.summary["validation_start"])
    diag.update({"prefix_cutoff":cutoff,"validation_start":c.summary["validation_start"],"prefix_known_tracks":int((pop>0).sum()),"prefix_edges":E.nnz})
    rng=np.random.default_rng(73)
    with threadpool_limits(limits=1):
        mats,_=tag_indexes(frame.tags_json.fillna("{}"))
        feature=SlotFeatures(E,S,pop,mats["tags_df3"],frame.artist_id.fillna("").to_numpy())
        X=[];Y=[];eligible_slots=0
        for i,(a,b,t,d) in enumerate(train):
            for slot,truth in enumerate((b,t)):
                pool,x=feature.pool(a,d,slot)
                sample=sample_rows(pool,x,truth,rng)
                if sample is not None:
                    xx,yy=sample;X.append(xx);Y.append(yy);eligible_slots+=1
            if (i+1)%100==0:print(f"Training examples {i+1}/{len(train)}",flush=True)
        if eligible_slots<30:raise RuntimeError("Insufficient retrieved positives to train")
        X=np.vstack(X);Y=np.concatenate(Y);diag.update({"retrieved_training_positive_slots":eligible_slots,"training_rows":len(Y),"training_positives":int(Y.sum()),"training_negatives":int((Y==0).sum())})
        models={"logistic":make_pipeline(StandardScaler(),LogisticRegression(class_weight="balanced",max_iter=300,random_state=73)),
                "hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=1.,random_state=73,early_stopping=False)}
        for name,model in models.items():
            start=perf_counter();model.fit(X,Y);diag[name+"_fit_seconds"]=perf_counter()-start
        rankers=("pool_order","logistic","hist_gradient_boosting")
        position=defaultdict(list);joint=defaultdict(list);exact=defaultdict(list);timing=defaultdict(list);pool_hits=[]
        for i,(a,b,t,d) in enumerate(panel):
            pools=[];features=[];start=perf_counter()
            for slot in (0,1):
                pp,xx=feature.pool(a,d,slot);pools.append(pp);features.append(xx)
            retrieval_ms=(perf_counter()-start)*1000
            pool_hits.append([b>=0 and b in pools[0],t>=0 and t in pools[1]])
            for name in rankers:
                start=perf_counter();ranked=[];scores=[]
                for pp,xx,truth in zip(pools,features,(b,t)):
                    if name=="pool_order":s=-np.log1p(np.arange(len(pp)))
                    else:
                        # Log odds is a ranking score; sampled-negative probabilities are not calibrated.
                        pr=np.clip(models[name].predict_proba(xx)[:,1],1e-9,1-1e-9);s=np.log(pr/(1-pr))
                    order=np.argsort(-s,kind="stable");ranked.append(pp[order]);scores.append(s[order])
                pos=[int(np.flatnonzero(pp==truth)[0]+1) if truth>=0 and truth in pp else 0 for pp,truth in zip(ranked,(b,t))]
                position[name].append(pos);joint[name].append(all(0<r<=DEPTH for r in pos))
                rank_ms=(perf_counter()-start)*1000
                for variant in ("independent","middle_edge"):
                    start=perf_counter();pairs=decode(*ranked,*scores,E if variant=="middle_edge" else None)
                    m=np.flatnonzero((pairs[:,0]==b)&(pairs[:,1]==t))
                    exact[name,variant].append(int(m[0]+1) if len(m) else 0)
                    timing[name,variant].append(retrieval_ms+rank_ms+(perf_counter()-start)*1000)
            if (i+1)%50==0:print(f"Validation {i+1}/{len(panel)}",flush=True)
    h=np.asarray(pool_hits);diag["validation_pool_recall500"]=float(h.mean());diag["validation_pool_both"]=int(h.all(axis=1).sum())
    rows=[];pairs=[];effects=[]
    for name,vals in position.items():
        r=np.asarray(vals);h10=(r>0)&(r<=10)
        rows.append({"ranker":name,"recall10":h10.mean(),"recall100":((r>0)&(r<=100)).mean(),
                     "mrr10":np.where(h10,1/np.maximum(r,1),0).mean(),"both_in_depth100":sum(joint[name])})
        base=np.asarray(position["pool_order"]);delta=h10.mean(axis=1)-((base>0)&(base<=10)).mean(axis=1)
        lo,hi=paired_ci(delta);effects.append({"comparison":name,"metric":"slot_recall10","delta":delta.mean(),"lo":lo,"hi":hi})
    for (name,variant),vals in exact.items():
        r=np.asarray(vals);h5=(r>0)&(r<=5);h10=r>0
        pairs.append({"ranker":name,"decoder":variant,"exact_hit5_count":int(h5.sum()),"exact_hit10_count":int(h10.sum()),
                      "pair_mrr10":np.where(h10,1/np.maximum(r,1),0).mean(),"local_combined_p95_ms":np.percentile(timing[name,variant],95)})
        base=np.asarray(exact["pool_order","independent"]);delta=h5.astype(float)-((base>0)&(base<=5)).astype(float)
        lo,hi=paired_ci(delta);effects.append({"comparison":name+"/"+variant,"metric":"exact_hit5","delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(rows);p=pd.DataFrame(pairs);e=pd.DataFrame(effects)
    m.to_csv(out/"slot_metrics.csv",index=False);p.to_csv(out/"pair_metrics.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));ax.barh(m.ranker,m.recall10*100);ax.set(xlabel="Hidden-position Recall@10 (%)",title="Supervised ranking on shared prefix pools");fig.tight_layout();fig.savefig(out/"slot_recall.png",dpi=160);plt.close(fig)
    lines=["# T15b — Chronological supervised ranking","Rayyan Pasha · fixed reused validation cohort","",
           "## Split and training support",table(pd.DataFrame(diag.items(),columns=["check","value"])),
           "Early 80% of original training playlists form fixed behavioral graph/popularity. Late training examples are deduplicated against prefix windows; one window per eligible playlist. Full training catalog and retrospective tags are transductive, not strict as-of data. No validation labels used to fit features or models. Sample negatives from retrieved non-targets only; absence is not dislike. Fit only slots with natural positives; conditional training selection may bias the model.",
           "## Shared candidate pool ranking",table(m),"![Slot ranking](slot_recall.png)",
           "## Ordered pair recovery",table(p),"## Paired effects",table(e),
           "The independent decoder adds slot ranking scores; learned scores are uncalibrated log odds. Middle-edge challenger adds a fixed .25 log(1+count) from the prefix graph. All pair searches limited to top100 per slot. Compare within this run: earlier full-history pools have more behavioral information. Timing is local and excludes startup. No final test or AWS.",
           "## Decision gate","Require meaningful improvement over same-pool ranker and inspect training support. If retrieval still dominates, prioritize candidate generation using collaborative/sequence signals rather than deeper pair decoding. Freeze before independent confirmation."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive),"panel_sha256":ph,"scope":"prefix behavioral features; late training examples; reused validation only"},indent=2)+"\n")
    print(m.to_string(index=False));print(p.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
