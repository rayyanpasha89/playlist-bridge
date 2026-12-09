"""T16g: frozen existing retrieval policies across three validation cohorts."""
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from retrieval.playlist_context import Structural,matrix_from_rows
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import rank_scores
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table

METHODS=("popularity","tags_df3","popularity_tags","curator_aa","curator_aa_tags","playlist_common","playlist_aa_tags")
def memberships(archive,c):
    idx={s:i for i,s in enumerate(c.songs)};rows=[];cols=[];m=0;support=set()
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["validation_start"]:continue
        members=sorted({idx[s] for seg in p["filtered_lists"] for s in seg if s in idx})
        if members:rows.extend([m]*len(members));cols.extend(members);m+=1
        for seg in p["filtered_lists"]:
            for w in windows(seg):support.update(idx[s] for s in w if s in idx)
    return matrix_from_rows(rows,cols,m,len(idx)),support

def pair_rank(left,right,b,t):
    l=left[:100];r=right[:100];bb=np.repeat(l,len(r));tt=np.tile(r,len(l))
    s=-np.log1p(np.repeat(np.arange(len(l)),len(r)))-np.log1p(np.tile(np.arange(len(r)),len(l)))
    ranked=rank_scores(np.where(bb!=tt,s,-np.inf),bb,tt,10)
    matches=np.flatnonzero((ranked[:,0]==b)&(ranked[:,1]==t))
    return int(matches[0]+1) if len(matches) else 0

def main():
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    meta=json.loads(Path("experiments/results/cohort_design_v1/diagnostics.json").read_text())
    panels={"original_head":c.validation}
    for label in ("additional_head","additional_broad"):
        panels[label]=json.loads((Path("data/processed/validation_cohorts_v1")/(label+".json")).read_text())
    for label,qs in panels.items():
        if hashlib.sha256(json.dumps(qs).encode()).hexdigest()!=meta["cohort_hashes"][label]:raise ValueError("Panel changed: "+label)
    out=Path("experiments/results/cross_cohort_v1");out.mkdir(parents=True,exist_ok=True)
    rows=[];groups=[];effects=[]
    with threadpool_limits(limits=1):
        print("Build training-only playlist and tag indexes",flush=True)
        B,support=memberships(archive,c);curator=Structural(c.interactions);playlist=Structural(B)
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"];prior=c.popularity/c.popularity.sum()
        degree=frame.transition_degree.to_numpy()
        supported=np.array([i in support for i in range(n)])
        for cohort,panel in panels.items():
            print("Score frozen cohort:",cohort,flush=True)
            hit=defaultdict(list);rr=defaultdict(list);lat=defaultdict(list);fill=defaultdict(list);coverage=defaultdict(set)
            target=np.asarray([[b,t] for _,b,t,_ in panel])
            for qi,(a,b,t,d) in enumerate(panel):
                pools=defaultdict(list);tim=defaultdict(float)
                for slot in (0,1):
                    near,far=(a,d) if slot==0 else (d,a);ex=(a,d)
                    channels={}
                    for name,scorer in (("popularity",lambda:prior),("tags_df3",lambda:(tags@(2*tags[near]+tags[far]).T).toarray().ravel()),("curator_aa",lambda:curator.score(near,far,True)),("playlist_common",lambda:playlist.score(near,far,False)),("playlist_aa",lambda:playlist.score(near,far,True))):
                        start=perf_counter();s=scorer();r=topk(s,1000,ex) if name=="popularity" else positive_topk(s,1000,ex)
                        channels[name]=(r,(perf_counter()-start)*1000)
                    for k in (100,500):
                        definitions={name:(r[:k],ms) for name,(r,ms) in channels.items() if name!="playlist_aa"}
                        tag,tc=channels["tags_df3"]
                        for name in ("popularity","curator_aa","playlist_aa"):
                            r,ms=channels[name];start=perf_counter();pool=fuse([r[:2*k],tag[:2*k]],n,k,ex)
                            definitions[name+"_tags"]=(pool,ms+tc+(perf_counter()-start)*1000)
                        for name,(pool,ms) in definitions.items():
                            pools[name,k].append(pool);tim[name,k]+=ms
                for key,(left,right) in pools.items():
                    k=key[1];hit[key].append([b>=0 and b in left,t>=0 and t in right])
                    fill[key].append((len(left)+len(right))/(2*k));coverage[key].update(left);coverage[key].update(right)
                    start=perf_counter();rr[key].append(pair_rank(left,right,b,t));lat[key].append(tim[key]+(perf_counter()-start)*1000)
                if (qi+1)%100==0:print(cohort,qi+1,len(panel),flush=True)
            known=target>=0;safe=np.maximum(target,0)
            masks={"known":known,"tail":target>=10000,"isolated":known&(degree[safe]==0),"window_unsupported_known":known&~supported[safe],"unseen":~known}
            for (name,k),vals in hit.items():
                h=np.asarray(vals,dtype=bool);joint=h.all(axis=1);r=np.asarray(rr[name,k])
                rows.append({"cohort":cohort,"method":name,"budget":k,"queries":len(panel),"recall":h.mean(),"conditional_recall":h[known].mean(),"joint_count":int(joint.sum()),"joint_recall":joint.mean(),"conditional_joint_recall":joint[known.all(axis=1)].mean(),"exact_top5":int(((r>0)&(r<=5)).sum()),"exact_top10":int((r>0).sum()),"mrr10":np.where(r>0,1/np.maximum(r,1),0).mean(),"fill":np.mean(fill[name,k]),"candidate_coverage":len(coverage[name,k])/n,"local_combined_p95_ms":np.percentile(lat[name,k],95)})
                for group,mask in masks.items():groups.append({"cohort":cohort,"method":name,"budget":k,"group":group,"positions":int(mask.sum()),"hits":int(h[mask].sum()),"recall":float(h[mask].mean()) if mask.any() else np.nan})
                base=np.asarray(hit["popularity_tags",k],dtype=bool)
                for metric,delta in (("position",h.mean(axis=1)-base.mean(axis=1)),("joint",joint.astype(float)-base.all(axis=1).astype(float))):
                    lo,hi=paired_ci(delta);effects.append({"cohort":cohort,"method":name,"budget":k,"metric":metric,"baseline":"popularity_tags","delta":delta.mean(),"lo":lo,"hi":hi})
            if cohort=="original_head":
                old=pd.read_csv("experiments/results/playlist_context_full_q450_e5_s83/metrics.csv")
                for row in rows:
                    if row["cohort"]!=cohort:continue
                    match=old[(old.method==row["method"])&(old.budget==row["budget"])].iloc[0]
                    if not np.isclose(row["recall"],match.recall) or row["joint_count"]!=match.joint_count or row["exact_top5"]!=match.exact_top5 or row["exact_top10"]!=match.exact_top10:raise ValueError("Original baseline replay mismatch: "+str(row["method"]))
    m=pd.DataFrame(rows);g=pd.DataFrame(groups);e=pd.DataFrame(effects)
    primary=e[(e.cohort=="additional_broad")&(e.method=="curator_aa_tags")&(e.budget==500)&(e.metric=="joint")]
    m.to_csv(out/"metrics.csv",index=False);g.to_csv(out/"subgroups.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False)
    d=m[m.budget==500].pivot(index="method",columns="cohort",values="joint_recall")
    fig,ax=plt.subplots(figsize=(9,5));(d*100).plot.barh(ax=ax);ax.set(xlabel="Both tracks retrieved (%)",title="Fixed retrieval policies across validation cohorts");fig.tight_layout();fig.savefig(out/"joint_recall.png",dpi=160);plt.close(fig)
    lines=["# T16g — Frozen cross-cohort benchmark","Original panel replay verified against T16e; additional cohorts not final test.",
           "## Primary comparison: broad-cohort joint recall@500",table(primary),
           "## Full results",table(m),"![Joint recall across cohorts](joint_recall.png)",
           "## K500 subgroup support",table(g[g.budget==500]),
           "Primary contrast fixed before scoring: curator AA+DF3 vs popularity+DF3 tags on broad joint recall@500. All secondary intervals exploratory, no multiplicity adjustment. Same validation period, not an independent population sample. Unknown tracks remain misses. Fixed rank-product decoder depth100; no trained reranking. Timing includes top1000 channel sorting, no cloud. No model tuning on additional cohorts."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"aotm_sha256":file_hash(archive),"catalog_sha256":expected,"cohort_hashes":meta["cohort_hashes"],"scope":"frozen supplementary validation; no test"},indent=2)+"\n")
    print(primary.to_string(index=False));print(m[["cohort","method","budget","recall","joint_count","exact_top5"]].to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
