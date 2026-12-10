"""P5b/P6a: chronological candidate-aware ranker + three-seed retrieval robustness.
No protected test, cloud, or adaptive cohort scoring. Private models only.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
from collections import defaultdict,Counter
from pathlib import Path
from types import SimpleNamespace
from time import perf_counter
import numpy as np
import pandas as pd
import torch
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize,StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import make_pipeline
import joblib
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,playlists,file_hash
from experiments.neural_bridge import unique_windows
from experiments.cross_cohort import memberships
from experiments.serving_rank import train_model
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table,bar
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from retrieval.candidate_ranker import FEATURES,PairFeatures,candidate_context,sample_pairs,rank,grades
from evaluation.charter_metrics import query_metrics,exposure_summary
from mlops.bundle import require,contract

SEEDS=(86,87,88)
TRAIN_QUERIES=1500
DEPTH=100
EPOCHS=10
BATCH=512

def read(p):return json.loads(Path(p).read_text())

def train_snapshot(archive,c,frame,seed,device,root,name,catalog_sha):
    args=SimpleNamespace(seed=seed,epochs=EPOCHS,batch_size=BATCH,cpu_threads=8)
    raw=unique_windows(archive,{s:i for i,s in enumerate(c.songs)},c.summary["validation_start"])
    with threadpool_limits(limits=8):
        B,_=memberships(archive,c)
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        pl=normalize(TruncatedSVD(n_components=64,random_state=seed).fit_transform(B.T.tocsr())).astype(np.float32)
        tg=normalize(TruncatedSVD(n_components=64,random_state=seed).fit_transform(tags)).astype(np.float32)
        latent=normalize(np.concatenate((pl,tg),axis=1)).astype(np.float32)
    require((np.linalg.norm(latent,axis=1)[raw]>0).all(),"Latent training support mismatch")
    print("Train snapshot",name,len(raw),flush=True)
    m,loss=train_model(raw,torch.from_numpy(latent).to(device),args,device,torch)
    dest=root/name;dest.mkdir()
    np.save(dest/"features.npy",latent,allow_pickle=False)
    torch.save({k:v.detach().cpu() for k,v in m.state_dict().items()},dest/"mlp.pt")
    meta={"schema_version":1,"catalog_sha256":catalog_sha,"catalog_rows":len(c.songs),
          "seed":seed,"epochs":EPOCHS,"batch_size":BATCH,"files":{p:file_hash(dest/p) for p in ("features.npy","mlp.pt")}}
    (dest/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    loaded=HybridSnapshot(dest,catalog_sha,str(device))
    with torch.no_grad():
        s=(m.queries(torch.tensor([0],device=device),torch.tensor([1],device=device))[0]@m.items(torch.arange(len(c.songs),device=device)).T).cpu().numpy()
    require(np.allclose(s,loaded.scores(0,1),rtol=1e-4,atol=1e-5),"Reload parity mismatch")
    return loaded,tags,[{"snapshot":name,**r} for r in loss],file_hash(dest/"manifest.json")

def training_examples(service,cutoff_panel):
    builder=PairFeatures(service);data=defaultdict(list);support=Counter()
    rngs={k:np.random.default_rng(91) for k in ("natural","injected")}
    with threadpool_limits(limits=1):
        for i,(a,b,c,d) in enumerate(cutoff_panel):
            target=(b,c)
            pools,ns,ts=candidate_context(service,a,d,100)
            if i<5:
                require(all(np.array_equal(x,y) for x,y in zip(pools,pools_for(service,a,d,100,"mlp_aa_tags"))),"Prefix candidate parity")
            natural=int(b>=0 and b in pools[0])+int(c>=0 and c in pools[1])
            support["queries"]+=1;support["known_slots"]+=int(b>=0)+int(c>=0)
            support["natural_slots"]+=natural;support["natural_joint"]+=int(natural==2)
            for name in ("natural","injected"):
                if name=="injected" and natural==0 and (b<0 or c<0):continue
                inject=target if name=="injected" else None
                pp,x=builder.arrays(a,d,pools,ns,ts,inject=inject)
                y=grades(pp,target)
                sample=sample_pairs(pp,x,target,rngs[name])
                if sample is not None:
                    data[name].append(sample);support[name+"_groups"]+=1
                    support[name+"_rows"]+=len(sample[1]);support[name+"_exact_rows"]+=int((sample[1]==3).sum())
                    support[name+"_partial_rows"]+=int((sample[1]==1).sum())
                    if name=="injected" and natural<2:support["injected_groups_missing_natural_joint"]+=1
            if (i+1)%250==0:print("Chronological ranker examples",i+1,len(cutoff_panel),flush=True)
    fits={}
    for name,model in (("linear_natural",make_pipeline(StandardScaler(),Ridge(alpha=1.))),
                       ("hgb_natural",HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,min_samples_leaf=30,l2_regularization=1.,random_state=91,early_stopping=False)),
                       ("hgb_injected",HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,min_samples_leaf=30,l2_regularization=1.,random_state=91,early_stopping=False))):
        groups=data["injected" if name.endswith("injected") else "natural"]
        require(len(groups)>=20,"Insufficient ranker support")
        x,y,w=map(np.concatenate,zip(*groups))
        # Scale weights to mean 1 to avoid arbitrary regularization changes with group count.
        w=w/w.mean()
        with threadpool_limits(limits=8):
            if name.startswith("linear"):model.fit(x,y,ridge__sample_weight=w)
            else:model.fit(x,y,sample_weight=w)
        fits[name]=model
    return fits,dict(support)

def evaluate(c,tags,snapshot,models,seed,records,exposure,diagnostics):
    service=ServingRetrieval(c,tags,snapshot);builder=PairFeatures(service)
    with torch.no_grad(),threadpool_limits(limits=1):
        for i,(a,b,t,d) in enumerate(c.validation):
            for k in (100,500):
                start=perf_counter();pools,ns,ts=candidate_context(service,a,d,k);retrieval_ms=(perf_counter()-start)*1000
                if i<6:
                    require(all(np.array_equal(x,y) for x,y in zip(pools,pools_for(service,a,d,k,"mlp_aa_tags"))),"Full candidate parity")
                start=perf_counter();pp,x=builder.arrays(a,d,pools,ns,ts,DEPTH);feature_ms=(perf_counter()-start)*1000
                base_start=perf_counter();baseline=order_pairs(pools,DEPTH);baseline_ms=(perf_counter()-base_start)*1000
                require(len(baseline)==len(pp),"Pair universe size mismatch")
                # Exact baseline uses existing full precision rank product; feature ties may differ.
                require(set(map(tuple,baseline))==set(map(tuple,pp)),"Pair universe mismatch")
                g=grades(pp,(b,t));joint=bool((g==3).any())
                diagnostics[seed,k].append({"warm_both":int(b>=0 and t>=0),"retrieved_both":int(b>=0 and t>=0 and b in pools[0] and t in pools[1]),
                                            "decoder_both":int(joint)})
                for name in ("independent","markov","middle_lift",*models):
                    st=perf_counter()
                    if name=="independent":p=baseline;extra=baseline_ms
                    elif name=="markov":p=rank(pp,x[:,18]);extra=feature_ms
                    elif name=="middle_lift":p=rank(pp,-x[:,0]-x[:,1]+x[:,19]);extra=feature_ms
                    else:p=rank(pp,models[name].predict(x)) if len(x) else pp;extra=feature_ms
                    # Ranking-only time excludes diagnostic feature work for baseline.
                    ms=retrieval_ms+extra+(perf_counter()-st)*1000
                    v,ids=query_metrics((b,t),pools,p,builder.artists,c.popularity)
                    v["local_ms"]=ms;v["decoder_both"]=float(joint);records[seed,k,name].append(v);exposure[seed,k,name].update(ids)
                    if name in ("independent","hgb_natural"):
                        mmr=artist_mmr(p,builder.artists,.25)
                        mv,mids=query_metrics((b,t),pools,mmr,builder.artists,c.popularity)
                        mv["local_ms"]=ms;mv["decoder_both"]=float(joint)
                        records[seed,k,name+"_mmr"].append(mv);exposure[seed,k,name+"_mmr"].update(mids)
            if (i+1)%50==0:print("Development seed",seed,i+1,len(c.validation),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    device=torch.device(args.device);torch.set_num_threads(8)
    require(device.type!="mps" or torch.backends.mps.is_available(),"MPS unavailable")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    out=Path("experiments/results/pair_ranker_robustness_v1_"+args.device)
    root=Path("data/processed/pair_ranker_robustness_v1_"+args.device)
    require(not out.exists() and not root.exists(),"Run exists; preserve evidence")
    prior=read("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json")
    lineage=read("experiments/results/pipeline_bundle_v1_772dbdc9_mps/lineage.json")
    cp=Path("data/processed/multimodal_catalog_v1.csv");require(file_hash(cp)==prior["catalog_sha256"],"Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    require(hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()==prior["panel_sha256"],"Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str});require(frame.song_id.tolist()==c.songs,"Catalog order changed")
    train_dates=sorted(p["timestamp"] for p in playlists(archive) if p.get("timestamp") and p["timestamp"]<c.summary["validation_start"])
    cutoff=train_dates[int(.8*len(train_dates))]
    prefix=load_corpus(archive,1000000,TRAIN_QUERIES,seed=91,endpoint_catalog_size=2500,cutoffs=(cutoff,c.summary["validation_start"]))
    require(prefix.summary["validation_start"]==cutoff and len(prefix.validation)==TRAIN_QUERIES,"Prefix cohort mismatch")
    # Retrospective static tags only; prefix universe and feature fitting contain no later behavioral counts.
    pframe=frame.set_index("song_id").loc[prefix.songs].reset_index()[["song_id","tags_json"]]
    prefix_hash=hashlib.sha256(json.dumps(prefix.songs).encode()).hexdigest()
    root.mkdir(parents=True);out.mkdir(parents=True)
    pre,ptags,loss,ph=train_snapshot(archive,prefix,pframe,86,device,root,"prefix86",prefix_hash)
    models,support=training_examples(ServingRetrieval(prefix,ptags,pre),prefix.validation)
    for name,model in models.items():joblib.dump(model,root/(name+".joblib"))
    hashes={"prefix86":ph,**{n:file_hash(root/(n+".joblib")) for n in models}}
    # Read back trusted locally written sklearn models only; never load remote pickle.
    for name in models:
        reloaded=joblib.load(root/(name+".joblib"))
        sample=np.zeros((2,len(FEATURES)),np.float32)
        require(np.array_equal(models[name].predict(sample),reloaded.predict(sample)),"Ranker reload mismatch")
        models[name]=reloaded
    del pre,ptags,prefix,pframe
    with threadpool_limits(limits=1):tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
    require(contract(tags)==lineage["matrices"]["tags"],"Full semantic feature changed")
    snap=Path("data/processed/serving_v1/e10_s86_mps_b512")
    require(file_hash(snap/"manifest.json")==prior["snapshot_manifest_sha256"],"Seed86 snapshot changed")
    records=defaultdict(list);exposure=defaultdict(Counter);diagnostics=defaultdict(list)
    for seed in SEEDS:
        if seed==86:snapshot=HybridSnapshot(snap,prior["catalog_sha256"],args.device);hashes["full86"]=prior["snapshot_manifest_sha256"]
        else:
            snapshot,t,rows,h=train_snapshot(archive,c,frame,seed,device,root,"full"+str(seed),prior["catalog_sha256"])
            require(contract(t)==lineage["matrices"]["tags"],"Seed tag drift");del t
            loss.extend(rows);hashes["full"+str(seed)]=h
        evaluate(c,tags,snapshot,models,seed,records,exposure,diagnostics)
        del snapshot
    rows=[];effects=[];funnels=[]
    for (seed,k,name),v in records.items():
        df=pd.DataFrame(v);base=pd.DataFrame(records[seed,k,"independent"])
        row={"seed":seed,"budget":k,"method":name,"queries":len(df)}
        for m in ("recall","joint","ndcg10","mrr10","slot_hit10","exact1","exact5","exact10","artist_ild5","novelty_bits10"):
            row[m]=df[m].mean()
        row.update(exposure_summary(exposure[seed,k,name],[str(a).strip().casefold() or "unknown" for a in c.artists]))
        row["p95_ms_excluding_mmr"]=df.local_ms.quantile(.95);rows.append(row)
        for metric in ("ndcg10","exact10","artist_ild5"):
            delta=(df[metric]-base[metric]).to_numpy();lo,hi=paired_ci(delta)
            effects.append({"seed":seed,"budget":k,"method":name,"baseline":"independent","metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    for (seed,k),v in diagnostics.items():
        df=pd.DataFrame(v);funnels.append({"seed":seed,"budget":k,"queries":len(df),"both_warm":int(df.warm_both.sum()),
            "both_retrieved":int(df.retrieved_both.sum()),"both_in_decoder":int(df.decoder_both.sum())})
    metrics=pd.DataFrame(rows);ef=pd.DataFrame(effects);funnel=pd.DataFrame(funnels)
    old=pd.read_csv("experiments/results/charter_eval_v1_mps/metrics.csv")
    for k in (100,500):
        a=metrics[(metrics.seed==86)&(metrics.budget==k)&(metrics.method=="independent")].iloc[0]
        b=old[(old.budget==k)&(old.method=="mlp_aa_tags")].iloc[0]
        require(all(np.isclose(a[m],b[m]) for m in ("recall","joint","ndcg10","exact10")),"Seed86 reference replay mismatch")
    summary=metrics.groupby(["budget","method"])[["recall","joint","ndcg10","exact10","artist_ild5","coverage10","artist_gini10","p95_ms_excluding_mmr"]].agg(["mean","std","min","max"]).reset_index()
    summary.columns=["_".join(str(y) for y in x if y!="") if isinstance(x,tuple) else x for x in summary.columns]
    primary=ef[(ef.budget==100)&(ef.method=="hgb_natural")&(ef.metric=="ndcg10")]
    # Same queries for all seeds: bootstrap per-query seed-mean deltas, not 1350 independent observations.
    delta=np.mean([np.array([r["ndcg10"] for r in records[s,100,"hgb_natural"]])-np.array([r["ndcg10"] for r in records[s,100,"independent"]]) for s in SEEDS],axis=0)
    lo,hi=paired_ci(delta);cross={"primary":"hgb_natural vs independent K100 NDCG10; mean across fixed seeds",
            "delta":float(delta.mean()),"lo":lo,"hi":hi,"positive_seed_count":int((primary.delta>0).sum()),
            "scope":"paired query bootstrap conditional on these seeds; not uncertainty over arbitrary seeds"}
    diag={"prefix_cutoff":cutoff,"original_validation_start":c.summary["validation_start"],"prefix_catalog":int(read(root/"prefix86/manifest.json")["catalog_rows"]),
          "training_example_support":support,"seeds":list(SEEDS),"features":list(FEATURES),"decoder_depth":DEPTH,"seed86_reference_replay":True}
    for n,df in (("metrics",metrics),("paired_effects",ef),("seed_summary",summary),("funnel",funnel),("training_loss",pd.DataFrame(loss))):
        df.to_csv(out/(n+".csv"),index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"primary.json").write_text(json.dumps(cross,indent=2)+"\n")
    bar(summary[summary.budget==100],"method","ndcg10_mean",out/"ndcg.png","Mean position NDCG@10 across three seeds")
    (out/"REPORT.md").write_text("\n".join(["# P5b/P6a — Candidate-aware ranking and seed robustness",
        "Fit prefix retrieval on early original training; ranker on later original training only. Evaluate reused original development, no final test.",
        "## Training support",table(pd.DataFrame(support.items(),columns=["check","count"])),
        "## Primary comparison",table(pd.DataFrame([cross])),"## Retrieval-to-decoder funnel",table(funnel),
        "## Seed summary",table(summary),"![Mean NDCG](ndcg.png)","## Seed-level metrics",table(metrics),
        "Prefix-only catalog, latent factors, curator graph and tag vocabulary; static tags retrospective. Fit rankers from later training candidate groups, grades 0/1/3, query/grade-balanced sampling. Natural versus injected HGB tests whether artificial positive availability helps; injected positives are never admitted during evaluation. Linear, Markov and middle-lift controls share identical candidates and depth. Rankers predict graded utility, not calibrated probabilities. All three seeds use same fixed rankers, seed86 reused, seeds87/88 independently refit latent factors and MLP. Seed summaries descriptive; same dev queries, not independent replications of query data. Timing excludes MMR and is not cloud. No automatic promotion; retain reference unless primary and guardrails justify challenger. No claims of true coherence, no test scoring, no AWS."])+ "\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":commit,"catalog_sha256":prior["catalog_sha256"],"panel_sha256":prior["panel_sha256"],
        "prefix_catalog_id_hash":prefix_hash,"artifact_hashes":hashes,"scope":"training chronological ranker fit; original development only","device":args.device,
        "python":platform.python_version(),"torch":str(torch.__version__)},indent=2)+"\n")
    print(json.dumps(cross,indent=2));print(funnel.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
