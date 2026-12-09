"""Day 8 sparse graph experiments: no AWS access needed. Validation only."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from scipy import sparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive, load_corpus, file_hash
from retrieval.offline import OfflineRetrieval, topk
from experiments.report import table
from experiments.retrieval_controls import tag_indexes, explicit_fill

def transition(matrix):
    """Column-oriented transition operator, plus dangling mask."""
    degree=np.asarray(matrix.sum(axis=1)).ravel()
    inv=np.divide(1.,degree,out=np.zeros_like(degree,dtype=float),where=degree>0)
    return (sparse.diags(inv)@matrix).T.tocsr(),degree==0

def ppr(P,dangling,seed,alpha,iterations=30,tol=1e-8):
    restart=np.zeros(P.shape[0]);restart[seed]=1.
    v=restart.copy()
    for _ in range(iterations):
        nxt=alpha*restart+(1-alpha)*(P@v+v[dangling].sum()*restart)
        if np.abs(nxt-v).sum()<tol:return nxt
        v=nxt
    return v

def positive_top(scores,k,excluded):
    s=np.asarray(scores,dtype=float).copy()
    s[s<=0]=-np.inf
    return topk(s,k,excluded)

def fuse(lists,n,k,excluded):
    s=np.zeros(n)
    for ids in lists:s[ids]+=1/(61+np.arange(len(ids)))
    return positive_top(s,k,excluded)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--catalog",type=int,default=10000)
    ap.add_argument("--queries",type=int,default=450)
    ap.add_argument("--budget",type=int,default=100)
    ap.add_argument("--multimodal",action="store_true",help="Full catalog with frozen filtered-tag controls")
    args=ap.parse_args()
    if args.catalog<2500 or args.queries<1 or not 1<=args.budget<=args.catalog-2:ap.error("Invalid settings")
    out=Path(f"experiments/results/day8_graph_c{args.catalog}_q{args.queries}_k{args.budget}"+("_multimodal" if args.multimodal else ""))
    out.mkdir(parents=True,exist_ok=True)
    archive=get_archive();c=load_corpus(archive,args.catalog,args.queries,endpoint_catalog_size=2500)
    panel=c.validation;n=len(c.songs);k=args.budget
    if not panel or n!=args.catalog:raise RuntimeError("Insufficient data")
    retr=OfflineRetrieval(c,k)
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    tags=None;catalog_sha=None
    if args.multimodal:
        if args.catalog!=c.summary["full_training_catalog"] or args.queries!=450:raise ValueError("Use full catalog and 450 queries for multimodal controls")
        cp=Path("data/processed/multimodal_catalog_v1.csv")
        catalog_sha=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
        if file_hash(cp)!=catalog_sha:raise ValueError("Catalog hash changed")
        expected=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]
        if ph!=expected:raise ValueError("Validation panel changed")
        frame=pd.read_csv(cp,dtype={"song_id":str})
        if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
    B=c.interactions.copy().astype(float);B.data[:]=1
    BT=B.T.tocsr()
    item_degree=np.asarray(B.sum(axis=0)).ravel()
    user_degree=np.asarray(B.sum(axis=1)).ravel()
    aa=np.divide(1,np.log(np.maximum(user_degree,2)),out=np.zeros_like(user_degree),where=user_degree>1)
    E=c.edges.astype(float);back=E.T.tocsr()
    Pf,df=transition(E);Pr,dr=transition(back)
    rawf=E.T.tocsr();rawr=back.T.tocsr()
    prior=c.popularity/c.popularity.sum()
    methods=["opener","direct_skip","direct_bm25","common_neighbors","jaccard","adamic_adar",
             "raw_walk","normalized_walk"]+[f"ppr_{a:g}" for a in (.1,.2,.4,.6)]+[f"ppr_bm25_{a:g}" for a in (.1,.2,.4,.6)]
    if args.multimodal:methods+=["popularity","pop_tags_df3","direct_tags_df3","ppr_tags_df3_0.2","ppr_fill_0.2"]
    stats={m:{"hits":[],"joint":[],"tail_hits":[],"isolated_hits":[],"times":[],"pop":[],"covered":set(),"count":[]} for m in methods}
    degree=np.diff(E.indptr)+np.diff(back.indptr)
    tail_count=sum(x>=10000 for _,b,t,_ in panel for x in (b,t))
    iso_count=sum(x>=0 and degree[x]==0 for _,b,t,_ in panel for x in (b,t))
    def structural(anchor,method):
        x=B[:,anchor].toarray().ravel()
        common=BT@x
        if method=="common_neighbors":return common
        if method=="adamic_adar":return BT@(aa*x)
        denom=item_degree+item_degree[anchor]-common
        return np.divide(common,denom,out=np.zeros_like(common),where=denom>0)
    def walk(M,seed,hops):
        v=np.zeros(n);v[seed]=1.
        for _ in range(hops):v=M@v
        return v
    def unit(v):
        return v/v.sum() if v.sum()>0 else v
    with threadpool_limits(limits=1):
        for i,(a,b,t,d) in enumerate(panel):
            for method in methods:
                start=perf_counter();hit=[];picks=[]
                for slot,target in enumerate((b,t)):
                    ex=(a,d)
                    if method=="opener":ids=topk(retr.graph(a,d,slot,False),k,ex)
                    elif method=="direct_skip":ids=topk(retr.graph(a,d,slot),k,ex)
                    elif method=="direct_bm25":ids=retr.retrieve(a,d,slot,"graph+bm25")
                    elif method=="popularity":ids=topk(prior,k,ex)
                    elif method in ("pop_tags_df3","direct_tags_df3","ppr_tags_df3_0.2"):
                        near,far=(a,d) if slot==0 else (d,a)
                        tagscore=(tags@(2*tags[near]+tags[far]).T).toarray().ravel()
                        if method=="pop_tags_df3":left_ids=topk(prior,2*k,ex)
                        elif method=="direct_tags_df3":left_ids=topk(retr.graph(a,d,slot),2*k,ex)
                        else:
                            l=ppr(Pf,df,a,.2);r=ppr(Pr,dr,d,.2)
                            left_ids=positive_top(2*l+r if slot==0 else l+2*r,2*k,ex)
                        ids=fuse([left_ids,positive_top(tagscore,2*k,ex)],n,k,ex)
                    elif method=="ppr_fill_0.2":
                        l=ppr(Pf,df,a,.2);r=ppr(Pr,dr,d,.2)
                        ids=explicit_fill(positive_top(2*l+r if slot==0 else l+2*r,k,ex),topk(prior,k,ex),k)
                    elif method in ("common_neighbors","jaccard","adamic_adar"):
                        near,far=(a,d) if slot==0 else (d,a)
                        ids=positive_top(2*structural(near,method)+structural(far,method),k,ex)
                    elif method in ("raw_walk","normalized_walk"):
                        F,R=(rawf,rawr) if method=="raw_walk" else (Pf,Pr)
                        # include exact directional distance and one extra hop;
                        # compare raw vs normalized path propagation.
                        l=unit(walk(F,a,slot+1))+.3*unit(walk(F,a,slot+2))
                        r=unit(walk(R,d,2-slot))+.3*unit(walk(R,d,3-slot))
                        ids=positive_top(l+r,k,ex)
                    else:
                        alpha=float(method.rsplit("_",1)[1])
                        left=ppr(Pf,df,a,alpha);right=ppr(Pr,dr,d,alpha)
                        score=(2*left+right) if slot==0 else (left+2*right)
                        if method.startswith("ppr_bm25"):
                            ids=fuse([positive_top(score,2*k,ex),positive_top(retr.text(a,d,slot,"bm25"),2*k,ex)],n,k,ex)
                        else:ids=positive_top(score,k,ex)
                    hit.append(target in ids);picks.extend(ids.tolist())
                rec=stats[method];rec["hits"].append(np.mean(hit));rec["joint"].append(all(hit));rec["tail_hits"].append(sum(bool(h) and x>=10000 for h,x in zip(hit,(b,t))));rec["isolated_hits"].append(sum(bool(h) and x>=0 and degree[x]==0 for h,x in zip(hit,(b,t))));rec["times"].append((perf_counter()-start)*1000)
                rec["covered"].update(picks);rec["count"].append(len(picks)/2)
                rec["pop"].extend((-np.log2(prior[picks])).tolist() if picks else [])
            if (i+1)%50==0:print("Queries",i+1,"/",len(panel),flush=True)
    avail=np.mean([x>=0 for _,b,t,_ in panel for x in (b,t)])
    boot=np.random.default_rng(42).integers(len(panel),size=(1500,len(panel)))
    rows=[]
    for m,v in stats.items():
        hits=np.array(v["hits"]);delta=hits-np.array(stats["direct_bm25"]["hits"]);lo,hi=np.quantile(delta[boot].mean(axis=1),[.025,.975])
        rows.append({"method":m,"recall":hits.mean(),"recall_given_available":hits.mean()/avail if avail else np.nan,
                     "both_retrieved":int(sum(v["joint"])),"pair_recall":float(np.mean(v["joint"])),
                     "tail_hits":int(sum(v["tail_hits"])),"tail_positions":tail_count,"isolated_hits":int(sum(v["isolated_hits"])),"isolated_positions":iso_count,
                     "coverage":len(v["covered"])/n,"mean_candidates_per_position":np.mean(v["count"]),
                     "candidate_novelty_bits":np.mean(v["pop"]) if v["pop"] else np.nan,
                     "p95_ms":np.percentile(v["times"],95),"delta_vs_direct_bm25":delta.mean(),"ci_low":lo,"ci_high":hi})
    result=pd.DataFrame(rows);result.to_csv(out/"metrics.csv",index=False)
    if args.multimodal:
        effects=[]
        for name,v in stats.items():
            for baseline in ("pop_tags_df3","direct_tags_df3"):
                for metric in ("hits","joint"):
                    diff=np.asarray(v[metric],dtype=float)-np.asarray(stats[baseline][metric],dtype=float)
                    lo,hi=np.quantile(diff[boot].mean(axis=1),[.025,.975])
                    effects.append({"method":name,"baseline":baseline,"metric":metric,"delta":diff.mean(),"lo":lo,"hi":hi})
        pd.DataFrame(effects).to_csv(out/"control_effects.csv",index=False)
    fig,ax=plt.subplots(figsize=(9,7));d=result.sort_values("recall");bars=ax.barh(d.method,d.recall*100,color="#317d87");ax.bar_label(bars,fmt="%.2f",padding=3,fontsize=8);ax.margins(x=.2);ax.set(xlabel="Candidate recall (%)",title="Day 8 graph retrieval tournament");fig.tight_layout();fig.savefig(out/"recall.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5))
    for prefix in ("ppr_","ppr_bm25_"):
        d=result[result.method.str.match("^"+prefix+r"[0-9]")].copy();d["restart"]=d.method.str.rsplit("_",n=1).str[-1].astype(float);d=d.sort_values("restart");ax.plot(d.restart,d.recall,marker="o",label=prefix.rstrip("_"))
    ax.set(xlabel="Restart probability",ylabel="Recall",title="PPR restart sweep");ax.legend();fig.tight_layout();fig.savefig(out/"restart.png",dpi=160);plt.close(fig)
    best=result.loc[result.recall.idxmax()]
    lines=["# Day 8 — Multi-hop graph retrieval","Rayyan Pasha · local sparse validation benchmark","",
           "## Hypothesis","Multi-hop and hub-dampened graph signals may recover tracks missed by direct transitions. PPR restart may trade local relevance against discovery.",
           f"Catalog {n:,}; queries {len(panel)}; hidden catalog availability {avail:.2%}; up to {k} candidates per position.","",
           "## Results",table(result),"![Graph tournament](recall.png)","![Restart sweep](restart.png)",
           f"Highest observed validation recall: {best.method} ({best.recall:.2%}). This is descriptive, not held-out confirmation.",
           "## Limitations","- Structural methods and walks return only positive-score candidates and may underfill K. Report mean fill before interpreting comparisons; direct baselines can backfill.",
           "- Bipartite graph CF does not encode playlist direction; directed transition walks do.",
           "- Raw and normalized walks use the same hop schedule; PPR uses 30 iterations maximum with dangling mass returned to the seed.",
           "- Candidate novelty is not displayed-slate novelty. Latency is local and includes per-query scoring of both positions; no AWS measurements.",
           "- Reused validation panel, individual paired intervals, no multiple-comparison correction.",
           "- Neptune ingestion, path explanations, semantic cold start and temporal models remain separate work."]
    if args.multimodal:lines.extend(["## Full-catalog controls", "Weighted DF>=3 tags; fixed PPR restart .2 for fusion and explicit-fill control. Compare against popularity+filtered tags and direct graph+filtered tags at identical K. Paired effects for individual and joint recovery are in control_effects.csv.",table(pd.DataFrame(effects)[lambda x:x.method.isin(["ppr_tags_df3_0.2","ppr_fill_0.2","direct_tags_df3"])]) ,"Tail means training rank >10k; isolated means zero incident direct transition edges. Subgroups overlap. No model selection from tiny isolated denominators."])
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"data_sha256":file_hash(archive),"panel_sha256":hashlib.sha256(json.dumps(panel).encode()).hexdigest(),"catalog":n,"queries":len(panel),"budget":k,"seed":42,"catalog_sha256":catalog_sha,"scope":"validation; local sparse graph"},indent=2)+"\n")
    print(result.to_string(index=False));print("SUCCESS:",out,flush=True)

if __name__=="__main__":main()
