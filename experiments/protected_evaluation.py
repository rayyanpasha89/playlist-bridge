"""Score frozen panel only after separate explicit invocation; no parameter selection."""
import argparse
import json
from collections import Counter,defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import file_hash
from mlops.bundle import load_bundle,require
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from evaluation.charter_metrics import query_metrics,exposure_summary
from experiments.modality_ablation import paired_ci
from experiments.report import table
from experiments.release_freeze import OUT as FREEZE,PRIVATE,BUNDLE,digest,read

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps")
    ap.add_argument("--confirm-frozen",action="store_true");args=ap.parse_args()
    require(args.confirm_frozen,"Explicit frozen evaluation confirmation required")
    out=Path("experiments/results/protected_evaluation_v1_"+args.device)
    require(not out.exists(),"Preserve prior run; no repeated scoring")
    f=read(FREEZE/"run_metadata.json");panel=read(PRIVATE/"panel.json")
    require(digest(panel)==f["panel_sha256"] and len(panel)==f["queries"],"Panel integrity mismatch")
    for p,h in f["code_hashes"].items():require(file_hash(Path(p))==h,"Frozen code changed: "+p)
    svc,_=load_bundle(BUNDLE,f["bundle_manifest_sha256"],args.device)
    spec=f["policy"];artists=[str(a).strip().casefold() or "unknown" for a in svc.c.artists]
    rows=defaultdict(list);exposure=defaultdict(Counter);sub=defaultdict(list)
    # Create marker before first scoring, to prevent silently rerunning a partial evaluation.
    out.mkdir(parents=True);(out/"STARTED.json").write_text(json.dumps({"freeze_sha256":file_hash(FREEZE/"run_metadata.json"),"panel_sha256":f["panel_sha256"]})+"\n")
    with threadpool_limits(limits=1):
        for i,record in enumerate(panel):
            a,b,c,d=record["window"];head=max(a,d)<2500
            for k in (spec["candidate_budget"],spec["diagnostic_budget"]):
                for method in ("popularity","opener","aa_tags","mlp_aa_tags"):
                    start=perf_counter();p=pools_for(svc,a,d,k,method);pairs=order_pairs(p,spec["decoder_depth"]);ms=(perf_counter()-start)*1000
                    variants=[(method,pairs,ms)]
                    if method=="mlp_aa_tags":
                        start=perf_counter();r=artist_mmr(pairs,artists,spec["artist_mmr"]);variants.append(("release",r,ms+(perf_counter()-start)*1000))
                    for name,r,t in variants:
                        v,ids=query_metrics((b,c),p,r,artists,svc.c.popularity);v["local_ms"]=t
                        key=(name,k);rows[key].append(v);exposure[key].update(ids)
                        sub[name,k,"head" if head else "broad"].append(v)
                        for target,pool in zip((b,c),p):
                            group="unseen" if target<0 else ("tail" if target>=10000 else "known_head_mid")
                            sub[name,k,group].append({"recall":float(target>=0 and target in pool)})
            if (i+1)%100==0:print("Frozen panel",i+1,len(panel),flush=True)
    metrics=[];effects=[]
    for (name,k),v in rows.items():
        df=pd.DataFrame(v);row={"method":name,"budget":k,"queries":len(v)}
        for m in ("recall","joint","ndcg10","mrr10","slot_hit10","exact1","exact5","exact10","artist_ild5","novelty_bits10","displayed_pairs"):row[m]=df[m].mean()
        row["conditional_recall"]=df.known_hits.sum()/max(1,df.known_positions.sum())
        row.update(exposure_summary(exposure[name,k],artists));row["local_p95_ms"]=df.local_ms.quantile(.95);metrics.append(row)
        for base in ("opener","popularity","aa_tags","mlp_aa_tags"):
            other=pd.DataFrame(rows[base,k])
            for metric in ("recall","joint","ndcg10","exact5","artist_ild5"):
                delta=(df[metric]-other[metric]).to_numpy();lo,hi=paired_ci(delta)
                effects.append({"method":name,"budget":k,"baseline":base,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(metrics);e=pd.DataFrame(effects);groups=pd.DataFrame([{"method":name,"budget":k,"group":g,"units":len(v),"recall":np.mean([x["recall"] for x in v])} for (name,k,g),v in sub.items()])
    k=100;z=m[(m.method=="release")&(m.budget==k)].iloc[0];base=m[(m.method=="mlp_aa_tags")&(m.budget==k)].iloc[0]
    simple=m[(m.method.isin(["opener","popularity"]))&(m.budget==k)];best=simple.sort_values("ndcg10",ascending=False).iloc[0]
    opener=simple[simple.method=="opener"].iloc[0];t=spec["thresholds"]
    ledger=[("recall gain vs opener",z.recall-opener.recall,t["recall_gain_vs_opener"],">="),
            ("NDCG gain vs stronger simple",z.ndcg10-best.ndcg10,t["ndcg_gain_vs_stronger_simple"],">="),
            ("coverage",z.coverage10,t["coverage10"],">="),("artist Gini reduction",base.artist_gini10-z.artist_gini10,t["gini_reduction"],">="),
            ("artist ILD gain",z.artist_ild5-base.artist_ild5,t["ild_gain"],">="),("NDCG loss",base.ndcg10-z.ndcg10,t["max_ndcg_loss"],"<=")]
    l=pd.DataFrame([{"metric":n,"observed":v,"target":target,"direction":direction,"status":("insufficient query count" if n=="coverage" and len(panel)<t["coverage_required_queries"] else "met" if (v>=target if direction==">=" else v<=target) else "missed")} for n,v,target,direction in ledger])
    l.loc[len(l)]={"metric":"deployed warm p95 ms","observed":np.nan,"target":150,"direction":"<","status":"not measured"}
    for name,df in (("metrics",m),("paired_effects",e),("subgroups",groups),("kpi_ledger",l)):df.to_csv(out/(name+".csv"),index=False)
    (out/"REPORT.md").write_text("\n".join(["# P8 — Frozen later-period evaluation",f["limitations"],table(m),"## Charter KPI accountability",table(l),"## Subgroups",table(groups),
        "Fixed reference and release, no tuning. Unknown targets are misses. Head/broad rows use query units; target-support rows use position units. Coverage over selected later-panel queries, not whole music population. Simple comparator chosen by observed aggregate NDCG; paired effects vs both shown. Local timing excludes UI/network/cloud. No coherence or causal fairness claim. No repeated tuning on these outcomes."])+ "\n")
    (out/"run_metadata.json").write_text(json.dumps({"freeze_sha256":file_hash(FREEZE/"run_metadata.json"),"panel_sha256":f["panel_sha256"],"queries":len(panel),"device":args.device,"scope":f["scope"],"scored":True},indent=2)+"\n")
    print(l.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
