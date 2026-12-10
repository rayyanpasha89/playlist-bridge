"""P5a: compare uniform/hard sampled negatives and swapped-pair auxiliary objective.
Fixed architecture, features, seeds and training budget; original development only.
"""
import hashlib
import json
import subprocess
from pathlib import Path
from collections import defaultdict,Counter
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.neural_bridge import unique_windows
from experiments.masked_bridge import candidate_batch
from experiments.retrieval_controls import tag_indexes
from experiments.compute_backend import sync
from experiments.modality_ablation import paired_ci
from experiments.report import table
from retrieval.masked_bridge import Bridge
from retrieval.training_objectives import observed_targets,negative_mask,select_negatives,slot_loss,swap_margin
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from evaluation.charter_metrics import query_metrics,exposure_summary
from mlops.bundle import require,contract

SEED=86;EPOCHS=10;BATCH=512;NEG=256;POOL=2048
VARIANTS=(("uniform256",False,0.),("hard256",True,0.),("hard256_swap",True,.1))

def train_variant(raw,features,known,pairs,name,hard,swap_weight,device):
    torch.manual_seed(SEED)
    # Separate RNG for sample order/pool and selection priorities: identical inputs across variants.
    rng=np.random.default_rng(SEED);priority_rng=np.random.default_rng(SEED+991)
    model=Bridge(features,"mlp").to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.0001)
    rows=[]
    for epoch in range(EPOCHS):
        model.train();order=rng.permutation(len(raw));totals=np.zeros(4);seen=0
        sync(device,torch);start=perf_counter()
        for i in range(0,len(order),BATCH):
            w=raw[order[i:i+BATCH]]
            ids,labels=candidate_batch(w,len(features),rng,POOL)
            mask=negative_mask(w,ids,known)
            require((~mask).sum(axis=-1).min()>=NEG,"Insufficient valid sampled negatives")
            require(mask[np.arange(len(w))[:,None],np.arange(2)[None,:],labels].all(),"Positive admitted as negative")
            eligible=np.array([(a,c,b,d) not in pairs and c not in known[a,d][0] and b not in known[a,d][1] for a,b,c,d in w],dtype=np.float32)
            priority=priority_rng.random(len(ids)).astype(np.float32)
            a,b,c,d=torch.from_numpy(w).to(device).T
            labels=torch.from_numpy(labels).to(device)
            logits=model(a,d,torch.from_numpy(ids).to(device))
            mask_t=torch.from_numpy(mask).to(device)
            neg=select_negatives(logits,mask_t,torch.from_numpy(priority).to(device),NEG,hard)
            ce=slot_loss(logits,labels,neg)
            sw=swap_margin(logits,labels,torch.from_numpy(eligible).to(device))
            loss=ce+swap_weight*sw
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
            with torch.no_grad():
                values=torch.stack((loss,ce,sw,logits.gather(-1,neg).mean())).detach().cpu().numpy()
            totals+=values*len(w);seen+=len(w)
        sync(device,torch)
        require(np.isfinite(totals).all(),"Nonfinite training objective")
        seconds=perf_counter()-start
        row={"model":name,"epoch":epoch+1,"loss":totals[0]/seen,"slot_ce":totals[1]/seen,
             "swap_softplus":totals[2]/seen,"mean_negative_logit":totals[3]/seen,
             "seconds":seconds,"windows_per_second":seen/seconds}
        rows.append(row);print(row,flush=True)
    return model.eval(),rows

def save_snapshot(model,features,root,name,catalog_sha):
    dest=root/name;dest.mkdir(parents=True)
    np.save(dest/"features.npy",features,allow_pickle=False)
    torch.save({k:v.detach().cpu() for k,v in model.state_dict().items()},dest/"mlp.pt")
    meta={"schema_version":1,"catalog_sha256":catalog_sha,"catalog_rows":len(features),
          "seed":SEED,"epochs":EPOCHS,"batch_size":BATCH,"optimizer":"AdamW",
          "objective":name,"files":{p:file_hash(dest/p) for p in ("features.npy","mlp.pt")}}
    (dest/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    return dest,file_hash(dest/"manifest.json")

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    device=torch.device(args.device);torch.set_num_threads(8)
    require(args.device!="mps" or torch.backends.mps.is_available(),"MPS unavailable")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    out=Path("experiments/results/objective_tournament_v1_"+args.device)
    root=Path("data/processed/objective_tournament_v1_"+args.device)
    require(not out.exists() and not root.exists(),"Run exists; preserve artifacts")
    prior=json.loads(Path("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json").read_text())
    lineage=json.loads(Path("experiments/results/pipeline_bundle_v1_772dbdc9_mps/lineage.json").read_text())
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    require(file_hash(cp)==prior["catalog_sha256"],"Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    require(hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()==prior["panel_sha256"],"Panel changed")
    frame=pd.read_csv(cp,dtype={"song_id":str})
    require(frame.song_id.tolist()==c.songs,"Item order mismatch")
    raw=unique_windows(archive,{s:i for i,s in enumerate(c.songs)},c.summary["validation_start"])
    require(len(raw)==80161,"Training windows changed")
    source=Path("data/processed/serving_v1/e10_s86_mps_b512")
    require(file_hash(source/"manifest.json")==prior["snapshot_manifest_sha256"],"Reference snapshot changed")
    baseline=HybridSnapshot(source,prior["catalog_sha256"],args.device)
    latent=baseline.features
    require((np.linalg.norm(latent,axis=1)[raw]>0).all(),"Training latent support missing")
    features=torch.from_numpy(latent).to(device)
    with threadpool_limits(limits=1):tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
    require(contract(tags)==lineage["matrices"]["tags"],"Tag feature mismatch")
    known,pairs=observed_targets(raw)
    eligible=sum((a,c,b,d) not in pairs and c not in known[a,d][0] and b not in known[a,d][1] for a,b,c,d in raw)
    root.mkdir(parents=True);out.mkdir(parents=True)
    snapshots={"reference_full":baseline};loss=[];hashes={}
    for name,hard,weight in VARIANTS:
        model,rows=train_variant(raw,features,known,pairs,name,hard,weight,device)
        loss.extend(rows)
        dest,digest=save_snapshot(model,latent,root,name,prior["catalog_sha256"])
        loaded=HybridSnapshot(dest,prior["catalog_sha256"],args.device)
        with torch.no_grad():
            score=(model.queries(torch.tensor([0],device=device),torch.tensor([1],device=device))[0]@model.items(torch.arange(len(latent),device=device)).T).cpu().numpy()
        require(np.allclose(score,loaded.scores(0,1),rtol=1e-4,atol=1e-5),"Snapshot parity failure")
        snapshots[name]=loaded;hashes[name]=digest
        del model
    service=ServingRetrieval(c,tags,baseline)
    artists=[str(a).strip().casefold() or "unknown" for a in c.artists]
    records=defaultdict(list);exposures=defaultdict(Counter);groups=defaultdict(lambda:[0,0])
    with torch.no_grad(),threadpool_limits(limits=1):
        for i,(a,b,t,d) in enumerate(c.validation):
            for k in (100,500):
                for name in ("aa_tags",*snapshots):
                    if name!="aa_tags":service.snapshot=snapshots[name]
                    start=perf_counter()
                    pools=pools_for(service,a,d,k,"aa_tags" if name=="aa_tags" else "mlp_aa_tags")
                    pairs=order_pairs(pools,100)
                    ms=(perf_counter()-start)*1000
                    v,ids=query_metrics((b,t),pools,pairs,artists,c.popularity)
                    v["local_ms"]=ms;records[name,k].append(v);exposures[name,k].update(ids)
                    for target,pool in zip((b,t),pools):
                        for group,include in (("known",target>=0),("tail",target>=10000),
                            ("isolated",target>=0 and frame.transition_degree.iloc[target]==0)):
                            if include:
                                g=groups[name,k,group];g[0]+=int(target in pool);g[1]+=1
            if (i+1)%50==0:print("Development",i+1,len(c.validation),flush=True)
    rows=[];effects=[]
    for (name,k),r in records.items():
        df=pd.DataFrame(r);row={"method":name,"budget":k,"queries":len(df)}
        for col in ("recall","joint","ndcg10","mrr10","slot_hit10","exact1","exact5","exact10","artist_ild5","novelty_bits10"):
            row[col]=df[col].mean()
        row.update(exposure_summary(exposures[name,k],artists));row["p95_ms"]=df.local_ms.quantile(.95);rows.append(row)
        for base in ("reference_full","uniform256","hard256"):
            other=pd.DataFrame(records[base,k])
            for metric in ("recall","joint","ndcg10","exact10"):
                delta=(df[metric]-other[metric]).to_numpy();lo,hi=paired_ci(delta)
                effects.append({"method":name,"baseline":base,"budget":k,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    metrics=pd.DataFrame(rows);ef=pd.DataFrame(effects);loss=pd.DataFrame(loss)
    old=pd.read_csv("experiments/results/charter_eval_v1_mps/metrics.csv")
    for k in (100,500):
        for method,original in (("reference_full","mlp_aa_tags"),("aa_tags","aa_tags")):
            x=metrics[(metrics.method==method)&(metrics.budget==k)].iloc[0];y=old[(old.method==original)&(old.budget==k)].iloc[0]
            require(all(np.isclose(x[m],y[m]) for m in ("recall","joint","ndcg10")),"Reference metric replay mismatch")
    primary=ef[(ef.method=="hard256")&(ef.baseline=="uniform256")&(ef.budget==100)&(ef.metric=="recall")]
    secondary=ef[(ef.method=="hard256_swap")&(ef.baseline=="hard256")&(ef.budget==100)&(ef.metric=="ndcg10")]
    diag={"training_windows":len(raw),"swap_eligible_windows":eligible,"observed_endpoint_pairs":len(known),
          "epochs":EPOCHS,"seed":SEED,"batch":BATCH,"shared_uniform_pool":POOL,"selected_negatives_per_slot":NEG,
          "swap_weight":.1,"catalog_rows":len(latent),"device":args.device,"reference_replay":True}
    metrics.to_csv(out/"metrics.csv",index=False);ef.to_csv(out/"paired_effects.csv",index=False);loss.to_csv(out/"training_loss.csv",index=False)
    pd.DataFrame([{"method":n,"budget":k,"group":g,"hits":h,"positions":total,"recall":h/max(1,total)} for (n,k,g),(h,total) in groups.items()]).to_csv(out/"subgroups.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));v=metrics[metrics.budget==100].sort_values("recall")
    ax.barh(v.method,v.recall*100);ax.set(xlabel="Recall@100 (%)",title="Matched objective comparison");fig.tight_layout();fig.savefig(out/"recall.png",dpi=160);plt.close(fig)
    lines=["# P5a — Hard-negative mining and order-sensitive learning","Original development only; architecture and frozen feature basis held fixed.",
           table(pd.DataFrame(diag.items(),columns=["check","value"])),"## Primary contrast: hard vs uniform 256",table(primary),
           "## Auxiliary swap contrast",table(secondary),"## Retrieval and ranking",table(metrics),"![Recall](recall.png)",
           "Reference is the existing 2048 shared uniform + batch-positive full CE snapshot, not newly retrained here. New variants share architecture, initialization seed, batch order, candidate pool, mask, optimizer and number of selected negatives. For each slot mask endpoints, both actual hidden tracks, and known same-endpoint same-slot positives from training. Uniform priority chooses a random shared ordering, hard selects highest current detached logits from the sampled pool, not full-catalog hard negatives. Auxiliary softplus margin compares correct versus swapped slot scores, skips known ambiguous alternatives. Unobserved alternatives may still be valid; no claim of true dislikes. Losses across different objectives or sample sizes are not directly comparable. Pair decoder remains independent rank product, depth100. Compare candidate and signed charter metrics; no final test, no new cohorts, no human coherence claim. Single-seed exploratory; require primary interval and quality trade-off review before multi-seed confirmation. Private candidate snapshots are not promoted."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":commit,"catalog_sha256":prior["catalog_sha256"],
        "panel_sha256":prior["panel_sha256"],"reference_snapshot_manifest_sha256":prior["snapshot_manifest_sha256"],
        "candidate_manifest_hashes":hashes,"scope":"original development only; frozen seed86 features"},indent=2)+"\n")
    print(primary.to_string(index=False));print(secondary.to_string(index=False));print(metrics.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
