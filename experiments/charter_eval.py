"""P1: charter evaluator + matched destination substitution diagnostic. Development only."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs,artist_mmr,matched_destination
from evaluation.charter_metrics import query_metrics,exposure_summary

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    import torch
    torch.set_num_threads(8)
    if args.device=="mps" and not torch.backends.mps.is_available():ap.error("MPS unavailable")
    out=Path("experiments/results/charter_eval_v1_"+args.device)
    if (out/"run_metadata.json").exists():raise FileExistsError("Preserve completed run")
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog hash changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    ph=hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:raise ValueError("Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    snap=Path("data/processed/serving_v1/e10_s86_mps_b512")
    prior=json.loads(Path("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json").read_text())
    if file_hash(snap/"manifest.json")!=prior["snapshot_manifest_sha256"]:raise ValueError("Snapshot changed")
    snapshot=HybridSnapshot(snap,expected,args.device)
    artists=[str(a).strip().casefold() or "unknown" for a in c.artists]
    with threadpool_limits(limits=1):
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        service=ServingRetrieval(c,tags,snapshot)
        support=np.diff(tags.indptr)>0
        rows=defaultdict(list);exposure=defaultdict(Counter)
        controls=defaultdict(list);counter_diag=Counter()
        policies=("popularity","opener","tags","aa_tags_opener","aa_tags","mlp_aa_tags")
        for qi,(a,b,t,d) in enumerate(c.validation):
            for k in (100,500):
                for name in policies:
                    start=perf_counter();p=pools_for(service,a,d,k,name);retrieval_ms=(perf_counter()-start)*1000
                    start=perf_counter();pairs=order_pairs(p,100);rank_ms=(perf_counter()-start)*1000
                    variants=[(name,pairs,0.)]
                    if name=="mlp_aa_tags":
                        for penalty in (.25,.5):
                            st=perf_counter();r=artist_mmr(pairs,artists,penalty);variants.append((name+f"_mmr_{penalty}",r,(perf_counter()-st)*1000))
                    for label,r,extra in variants:
                        v,ids=query_metrics((b,t),p,r,artists,c.popularity)
                        key=(label,k);v.update({"retrieval_ms":retrieval_ms,"rank_ms":rank_ms+extra,"local_ms":retrieval_ms+rank_ms+extra})
                        rows[key].append(v);exposure[key].update(ids)
            # Diagnostic: both policies exclude A, D and D' (identical exclusions).
            # No labels used to pick D'; count incidental target exclusions transparently.
            decoy=matched_destination(a,d,support,90,qi)
            if decoy is None:counter_diag["unmatched_queries"]+=1
            else:
                counter_diag["matched_queries"]+=1
                counter_diag["incidental_target_exclusion"]+=int(decoy in (b,t))
                for name in ("aa_tags","mlp_aa_tags"):
                    for label,qd in (("correct",d),("substituted",decoy)):
                        p=pools_for(service,a,d,100,name,query_destination=qd,extra_excluded=(decoy,))
                        r=order_pairs(p,100);v,_=query_metrics((b,t),p,r,artists,c.popularity)
                        controls[name,label].append(v)
            if (qi+1)%50==0:print("Development",qi+1,len(c.validation),flush=True)
    summary=[];effects=[]
    for (name,k),vals in rows.items():
        z=pd.DataFrame(vals);base=pd.DataFrame(rows["opener",k])
        ref=pd.DataFrame(rows["mlp_aa_tags",k])
        row={"method":name,"budget":k,"queries":len(z)}
        for metric in ("recall","joint","ndcg10","mrr10","slot_hit10","exact1","exact5","exact10","artist_ild5","novelty_bits10","displayed_distinct_tracks","displayed_pairs"):
            row[metric]=z[metric].mean()
        row["conditional_recall"]=z.known_hits.sum()/z.known_positions.sum()
        row["unknown_artist_slots"]=int(z.unknown_artist_slots.sum());row["ranked_slots"]=int(z.ranked_slots.sum())
        row.update(exposure_summary(exposure[name,k],artists))
        for col in ("retrieval_ms","rank_ms","local_ms"):
            for q in (50,95,99):row[col+f"_p{q}"]=np.percentile(z[col],q)
        summary.append(row)
        for label,df in (("opener",base),("popularity",pd.DataFrame(rows["popularity",k])),("mlp_aa_tags",ref),("aa_tags",pd.DataFrame(rows["aa_tags",k]))):
            for metric in ("recall","joint","ndcg10","exact5","artist_ild5","novelty_bits10"):
                delta=(z[metric]-df[metric]).to_numpy();lo,hi=paired_ci(delta)
                effects.append({"method":name,"budget":k,"baseline":label,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(summary)
    old=pd.read_csv("experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/metrics.csv")
    for name,oldname in (("aa_tags","curator_aa_tags"),("mlp_aa_tags","mlp_aa_tags")):
        for k in (100,500):
            x=m[(m.method==name)&(m.budget==k)].iloc[0];y=old[(old.method==oldname)&(old.budget==k)].iloc[0]
            if not np.isclose(x.recall,y.recall) or round(x.joint*len(c.validation))!=y.joint_count:raise ValueError("Baseline replay mismatch: "+name)
    contrasts=[]
    for name in ("aa_tags","mlp_aa_tags"):
        if not controls[name,"correct"]:continue
        a=pd.DataFrame(controls[name,"correct"]);b=pd.DataFrame(controls[name,"substituted"])
        for metric in ("recall","joint","ndcg10","exact5"):
            delta=(a[metric]-b[metric]).to_numpy();lo,hi=paired_ci(delta)
            contrasts.append({"method":name,"budget":100,"metric":metric,"matched_queries":len(a),"correct":a[metric].mean(),"substituted":b[metric].mean(),"delta":delta.mean(),"lo":lo,"hi":hi})
    contrast=pd.DataFrame(contrasts);e=pd.DataFrame(effects)
    # KPI comparisons on dev only; no official pass/fail claims.
    ledger=[]
    for name in ("aa_tags","mlp_aa_tags","mlp_aa_tags_mmr_0.25","mlp_aa_tags_mmr_0.5"):
        r=m[(m.method==name)&(m.budget==100)].iloc[0]
        o=m[(m.method=="opener")&(m.budget==100)].iloc[0];p=m[(m.method=="popularity")&(m.budget==100)].iloc[0]
        ref=m[(m.method=="mlp_aa_tags")&(m.budget==100)].iloc[0]
        ledger.append({"method":name,"recall_gain_vs_opener":r.recall-o.recall,"ndcg_gain_vs_stronger_simple":r.ndcg10-max(o.ndcg10,p.ndcg10),"coverage10":r.coverage10,
                       "artist_gini_reduction_vs_mlp":ref.artist_gini10-r.artist_gini10,"artist_ild_gain_vs_mlp":r.artist_ild5-ref.artist_ild5,"ndcg_loss_vs_mlp":ref.ndcg10-r.ndcg10})
    ledger=pd.DataFrame(ledger);out.mkdir(parents=True,exist_ok=True)
    m.to_csv(out/"metrics.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False);contrast.to_csv(out/"destination_contrasts.csv",index=False);ledger.to_csv(out/"kpi_development.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(dict(counter_diag),indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"panel_sha256":ph,"snapshot_manifest_sha256":prior["snapshot_manifest_sha256"],"device":args.device,"scope":"original development only; charter-aligned metrics and matched destination diagnostic"},indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# P1 — Charter quality and destination awareness","Original development cohort only. Not final evaluation.",table(m), "## Correct versus substituted destination",table(contrast), "## Development KPI comparison",table(ledger),
      "Distinct top10 songs per position from complete depth100 ordered-pair ranking, five displayed bridges. Artist labels are normalized training fallback names, unknown shared bucket; Gini over full training artist universe, novelty from training playlist frequency normalized across songs. Empty ranking gets zero per-query novelty/ILD. Coverage on 450 queries not charter1000. MMR rank-based relevance with fixed penalties .25/.5; no final selection. Latency excludes initial load, UI/network and evaluation metric calculation.",
      "Destination substitute sampled without target labels from same 250-rank band and tag-presence flag. Correct and substituted models share exclusions A,D,D-prime; incidental target exclusions reported. Not randomized listener intervention or causal effect, alternative destination may be musically valid, no audio evaluation. Paired differences exploratory; zero-hit bootstrap degeneracy not proof of equivalence. No additional cohort or test scores. Warm-only. No cloud."])+ "\n")
    print(m[["method","budget","recall","joint","ndcg10","exact5","artist_ild5","novelty_bits10","coverage10","artist_gini10"]].to_string(index=False));print(contrast.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
