"""T15a: historical ordered bridge recovery, fixed development cohort."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from retrieval.offline import OfflineRetrieval,topk
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import MarkovBridge,augment
from experiments.retrieval_controls import tag_indexes
from experiments.foundation_audit import candidate_pair
from experiments.modality_ablation import paired_ci
from experiments.report import table

def rank_of(pairs,b,c):
    match=np.flatnonzero((pairs[:,0]==b)&(pairs[:,1]==c))
    return int(match[0]+1) if len(match) else 0

def main():
    out=Path("experiments/results/joint_bridge_full_q450");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    source=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    if file_hash(cp)!=source["local_catalog_sha256"]:raise ValueError("Catalog hash changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    n=len(c.songs);panel=c.validation
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel hash changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order mismatch")
    print("Build frozen retrieval baselines and transition model",flush=True)
    matrices,_=tag_indexes(frame.tags_json.fillna("{}"))
    model=MarkovBridge(c.edges,c.popularity.copy())
    pool_hits=defaultdict(list);pool_times=defaultdict(list);pair_ranks=defaultdict(list);pair_times=defaultdict(list)
    depth_hits=defaultdict(list);path_counts=[];path_target=[];observed_ranks=[]
    with threadpool_limits(limits=1):
        old=OfflineRetrieval(c)
        for qi,(a,b,t,d) in enumerate(panel):
            start=perf_counter();paths=model.observed_paths(a,d);path_ms=(perf_counter()-start)*1000
            path_counts.append(len(paths));path_target.append(bool(b>=0 and t>=0 and rank_of(paths,b,t)))
            observed_ranks.append(rank_of(paths[:10],b,t))
            pools=defaultdict(list);cost=defaultdict(float)
            for slot in (0,1):
                near,far=(a,d) if slot==0 else (d,a);ex=(a,d)
                start=perf_counter();pop=topk(old.prior,1000,ex);pc=(perf_counter()-start)*1000
                start=perf_counter();graph=topk(old.graph(a,d,slot),1000,ex);gc=(perf_counter()-start)*1000
                ranks={};tc={}
                for label in ("tags","tags_df3"):
                    mat=matrices[label];start=perf_counter()
                    s=(mat@(2*mat[near]+mat[far]).T).toarray().ravel()
                    ranks[label]=positive_topk(s,1000,ex);tc[label]=(perf_counter()-start)*1000
                start=perf_counter();pt=fuse([pop,ranks["tags"]],n,500,ex);ptc=pc+tc["tags"]+(perf_counter()-start)*1000
                start=perf_counter();gt=fuse([graph,ranks["tags_df3"]],n,500,ex);gtc=gc+tc["tags_df3"]+(perf_counter()-start)*1000
                start=perf_counter();joint=augment(gt,paths,slot,500,100);jc=gtc+(perf_counter()-start)*1000
                for name,pool,ms in (("tags",ranks["tags"][:500],tc["tags"]),("pop_tags",pt,ptc),("graph_tags_df3",gt,gtc),("path_augmented",joint,jc)):
                    pools[name].append(pool);cost[name]+=ms
            cost["path_augmented"]+=path_ms
            for name,(left,right) in pools.items():
                pool_hits[name].append([b>=0 and b in left,t>=0 and t in right]);pool_times[name].append(cost[name])
                # Old top-20 decoder explicitly separate from shared depth comparisons.
                start=perf_counter();pairs=candidate_pair(left,right,c.edges,20)[:10]
                key=(name,20,"legacy");pair_ranks[key].append(rank_of(pairs,b,t))
                pair_times[key].append((perf_counter()-start)*1000)
                depth_hits[key].append(b>=0 and t>=0 and b in left[:20] and t in right[:20])
                for depth in (100,500):
                    l,r=left[:depth],right[:depth];available=b>=0 and t>=0 and b in l and t in r
                    for method in ("independent","markov","middle_lift"):
                        key=(name,depth,method);start=perf_counter();pairs=model.rank(a,d,l,r,method)
                        pair_times[key].append((perf_counter()-start)*1000);pair_ranks[key].append(rank_of(pairs,b,t));depth_hits[key].append(available)
            if (qi+1)%50==0:print(f"{qi+1}/{len(panel)}",flush=True)
    pr=[];rows=[];effects=[]
    for name,values in pool_hits.items():
        h=np.asarray(values,dtype=bool)
        pr.append({"pool":name,"recall500":h.mean(),"both_retrieved":int(h.all(axis=1).sum()),"joint_recall":h.all(axis=1).mean(),"retrieval_p95_ms":np.percentile(pool_times[name],95)})
    for (name,depth,method),vals in pair_ranks.items():
        r=np.asarray(vals);hit5=(r>0)&(r<=5);hit10=r>0
        rows.append({"pool":name,"depth":depth,"decoder":method,"both_in_depth":int(sum(depth_hits[name,depth,method])),
                     "exact_hit5_count":int(hit5.sum()),"exact_hit5":hit5.mean(),"exact_hit10_count":int(hit10.sum()),
                     "mrr10":np.where(hit10,1/np.maximum(r,1),0).mean(),"decode_p95_ms":np.percentile(pair_times[name,depth,method],95),
                     "local_combined_p95_ms":np.percentile(np.asarray(pair_times[name,depth,method])+np.asarray(pool_times[name]),95)})
        if method!="legacy":
            base=np.asarray(pair_ranks[name,depth,"independent"]);delta=hit5.astype(float)-((base>0)&(base<=5)).astype(float)
            lo,hi=paired_ci(delta);effects.append({"pool":name,"depth":depth,"decoder":method,"hit5_delta_vs_independent":delta.mean(),"lo":lo,"hi":hi})
    p=pd.DataFrame(pr);m=pd.DataFrame(rows);e=pd.DataFrame(effects)
    p.to_csv(out/"pool_metrics.csv",index=False);m.to_csv(out/"decoder_metrics.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False)
    rr=np.asarray(observed_ranks)
    diag={"queries":len(panel),"queries_with_observed_path":sum(x>0 for x in path_counts),"median_observed_paths":float(np.median(path_counts)),
          "max_observed_paths":max(path_counts),"true_pair_among_observed_paths":sum(path_target),"observed_path_exact_hit5":int(((rr>0)&(rr<=5)).sum()),
          "observed_path_exact_hit10":int((rr>0).sum())}
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    d=m[m.depth==500].copy();d["label"]=d.pool+" / "+d.decoder
    fig,ax=plt.subplots(figsize=(9,7));ax.barh(d.label,d.exact_hit5_count,label="Exact top 5");ax.scatter(d.exact_hit10_count,d.label,marker="D",label="Exact top 10")
    ax.set(xlabel="Queries recovered exactly (of 450)",title="Joint bridge comparison — depth 500");ax.legend();fig.tight_layout();fig.savefig(out/"exact_recovery.png",dpi=160);plt.close(fig)
    lines=["# T15a — Joint bridge retrieval and decoding","Rayyan Pasha · reused validation; ordered historical reconstruction","",
           "## Observed path support",table(pd.DataFrame(diag.items(),columns=["check","count"])),
           "Enumerate training-only observed A→B→C→D paths. If a path is absent, it is not necessarily musically invalid. Path augmentation reserves at most 100 unique candidates per slot and fills the remainder from graph+filtered tags; may displace useful candidates. No hidden labels enter retrieval.",
           "## Candidate pools",table(p),"## Decoder comparison",table(m),"![Exact recovery](exact_recovery.png)",
           "Independent score is product of reciprocal slot ranks. Markov score is the smoothed three-transition probability product with alpha=5 and training popularity prior. Middle-lift score adds log P(C|B)/P(C) to log rank product. Compare within shared pool/depth; legacy depth20 is a separate historical control. Distinct tracks only.",
           "## Paired differences vs independent decoder",table(e),
           "All intervals exploratory; local combined timing sums shared channel work and decoder time per query, not deployed wall-clock. Historical exact recovery does not measure coherence or listener satisfaction. No final test, no AWS.",
           "## Gate","If exact hit counts remain negligible, investigate supervised sequential ranking with training-only generated query examples rather than more hand-tuned weights. Preserve strongest simple baseline and freeze evaluation before independent confirmation."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":source["local_catalog_sha256"],"aotm_sha256":file_hash(archive),"panel_sha256":ph,"scope":"reused validation only; sparse observed paths and joint decoding"},indent=2)+"\n")
    print(p.to_string(index=False));print(m.to_string(index=False));print(json.dumps(diag,indent=2));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
