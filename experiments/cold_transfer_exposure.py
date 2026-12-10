"""P5c/d: cold latent transfer and exposure trade-offs on original development only.
Fixed policies, no target-conditioned catalog admission, no final test or cloud.
"""
import argparse
import hashlib
import json
import subprocess
from collections import Counter,defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
import torch
from sklearn.decomposition import TruncatedSVD
from sklearn.linear_model import Ridge
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.cold_retrieval import train_index,cold_index,merge_scores
from experiments.cold_quota import quota_merge
from experiments.unseen_catalog import original_raw_panel
from experiments.modality_ablation import paired_ci
from experiments.report import table,scatter
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from retrieval.cold_transfer import exact_top,penalized_pool,artist_counts,cold_fusion
from evaluation.charter_metrics import query_metrics,exposure_summary,gini
from mlops.bundle import require,contract

SEED=86
ALPHAS=(0.,.15,.35,.7)
QUOTAS=(.05,.10)

def read(p):return json.loads(Path(p).read_text())

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    device=torch.device(args.device);torch.set_num_threads(8)
    require(device.type!="mps" or torch.backends.mps.is_available(),"MPS unavailable")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    out=Path("experiments/results/cold_transfer_exposure_v1_"+args.device)
    private=Path("data/processed/cold_transfer_exposure_v1_"+args.device)
    require(not out.exists() and not private.exists(),"Preserve existing run")
    prior=read("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json")
    audit=read("experiments/results/unseen_catalog_v1/run_metadata.json")
    lineage=read("experiments/results/pipeline_bundle_v1_772dbdc9_mps/lineage.json")
    cp=Path("data/processed/multimodal_catalog_v1.csv");ep=Path("data/processed/unseen_catalog_v1/metadata_only_ids.csv")
    db=Path("data/raw/lastfm/lastfm_tags.db")
    for p,digest in ((cp,prior["catalog_sha256"]),(ep,audit["metadata_only_catalog_sha256"]),(db,audit["lastfm_sha256"])):
        require(file_hash(p)==digest,"Input checksum mismatch")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs)
    require(hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()==prior["panel_sha256"],"Panel mismatch")
    frame=pd.read_csv(cp,dtype={"song_id":str});extra=pd.read_csv(ep,dtype=str)
    require(frame.song_id.tolist()==c.songs and extra.song_id.is_unique and extra.track_id.is_unique and not set(c.songs)&set(extra.song_id),"Catalog mismatch")
    snap=Path("data/processed/serving_v1/e10_s86_mps_b512")
    require(file_hash(snap/"manifest.json")==prior["snapshot_manifest_sha256"],"Model checksum mismatch")
    model=HybridSnapshot(snap,prior["catalog_sha256"],args.device)
    print("Build independent cold semantic index and reconstruct seed86 tag basis",flush=True)
    start=perf_counter()
    with threadpool_limits(limits=8):
        warm,vocab,tfidf=train_index(frame.tags_json.fillna("{}"))
        require(contract(warm)==lineage["matrices"]["tags"],"Warm tag fingerprint mismatch")
        cold=cold_index(db,extra.track_id.tolist(),vocab,tfidf)
        # Use only supported cold rows, preserve original independent catalog indices.
        ci=np.flatnonzero(np.diff(cold.indptr)>0)
        cold_inv=cold.T.tocsr()
        svd=TruncatedSVD(n_components=64,random_state=SEED)
        wt=normalize(svd.fit_transform(warm)).astype(np.float32)
        # Basis alignment is essential before feeding cold features into the frozen MLP.
        original_tag=normalize(model.features[:,64:]).astype(np.float32)
        supported=(np.linalg.norm(wt,axis=1)>0)&(np.linalg.norm(original_tag,axis=1)>0)
        align=np.sum(wt[supported]*original_tag[supported],axis=1)
        require(len(align)>0 and np.quantile(align,.01)>.999,"Tag SVD basis did not reproduce frozen model")
        wc=normalize(model.features[:,:64]).astype(np.float32)
        both=supported&(np.linalg.norm(wc,axis=1)>0)
        ids=np.flatnonzero(both);rng=np.random.default_rng(91);ids=rng.permutation(ids)
        hold=ids[:len(ids)//5];fit=ids[len(ids)//5:]
        mapping=Ridge(alpha=10.,fit_intercept=False)
        mapping.fit(wt[fit],wc[fit])
        predicted=normalize(mapping.predict(wt[hold])).astype(np.float32)
        # Representation holdout only: SVD bases themselves are fitted on warm catalog.
        cos=np.sum(predicted*wc[hold],axis=1)
        mean_cos=np.sum(normalize(wc[fit].mean(axis=0,keepdims=True))*wc[hold],axis=1)
        mapping.fit(wt[ids],wc[ids])
        ct=normalize(svd.transform(cold[ci])).astype(np.float32)
        proj=normalize(mapping.predict(ct)).astype(np.float32)
        ft_tag=normalize(np.concatenate((np.zeros_like(ct),ct),axis=1)).astype(np.float32)
        ft_proj=normalize(np.concatenate((proj,ct),axis=1)).astype(np.float32)
    # Cache normalized item projections in compact support universe, no catalog-square matrix.
    with torch.no_grad():
        def project(x):
            chunks=[]
            for i in range(0,len(x),16384):
                t=torch.from_numpy(x[i:i+16384]).to(device)
                chunks.append(torch.nn.functional.normalize(model.model.item(t),dim=-1))
            return torch.cat(chunks)
        it_tag=project(ft_tag);it_proj=project(ft_proj)
    del ft_tag,ft_proj,ct,proj
    prep=perf_counter()-start
    private.mkdir(parents=True);out.mkdir(parents=True)
    np.savez_compressed(private/"projection.npz",tag_components=svd.components_,mapping=mapping.coef_,
                       cold_supported_rows=ci)
    diag={"warm_catalog":n,"cold_catalog":len(extra),"expanded_catalog":n+len(extra),
          "cold_tag_supported":len(ci),"tag_basis_cosine_p01":float(np.quantile(align,.01)),
          "mapping_fit_items":len(fit),"mapping_holdout_items":len(hold),
          "holdout_cosine_mean":float(cos.mean()),"holdout_mean_vector_cosine":float(mean_cos.mean()),
          "preparation_seconds":prep}
    idx={s:i for i,s in enumerate(c.songs)};idx.update({s:n+i for i,s in enumerate(extra.song_id)})
    panel=[tuple(idx.get(s,-1) for s in w) for w in original_raw_panel(archive,c)]
    require(all(a==x[0] and d==x[3] for (a,b,t,d),x in zip(panel,c.validation)),"Endpoint replay mismatch")
    target=np.asarray([[b,t] for _,b,t,_ in panel]);oldtarget=np.asarray([[b,t] for _,b,t,_ in c.validation])
    masks={"all":np.ones_like(target,dtype=bool),"warm":oldtarget>=0,"genuine_unseen":oldtarget<0,
           "eligible_unseen":target>=n,"warm_tail":oldtarget>=10000}
    service=ServingRetrieval(c,warm,model)
    artists=[str(a).strip().casefold() or "unknown" for a in c.artists];universe=set(artists)
    coldhits=defaultdict(list);coldfill=defaultdict(list);coldtime=defaultdict(list)
    coldexact=defaultdict(list);coldcov=defaultdict(set)
    exposure=defaultdict(Counter);shown=defaultdict(Counter);metrics=defaultdict(list)
    with torch.no_grad(),threadpool_limits(limits=1):
        for qi,((a,b,t,d),(_,ob,ot,_)) in enumerate(zip(panel,c.validation)):
            start=perf_counter()
            q=model.model.queries(torch.tensor([a],device=device),torch.tensor([d],device=device))[0]
            # Exact dense scan over independently eligible supported cold rows.
            raw_tag=(q@it_tag.T).cpu().numpy();raw_proj=(q@it_proj.T).cpu().numpy()
            tags=[];neural=[];projected=[]
            for slot,(near,far) in enumerate(((a,d),(d,a))):
                wq=2*warm[near]+warm[far]
                z=(wq@cold_inv).tocsr();z.sum_duplicates()
                good=np.isfinite(z.data)&(z.data>0)
                cid=z.indices[good]+n;value=z.data[good]
                tags.append(cid[np.lexsort((cid,-value))[:1000]])
                neural.append(n+ci[exact_top(raw_tag[slot],1000)])
                projected.append(n+ci[exact_top(raw_proj[slot],1000)])
            shared_ms=(perf_counter()-start)*1000
            for k in (100,500):
                start=perf_counter();base=pools_for(service,a,d,k,"mlp_aa_tags");warm_ms=(perf_counter()-start)*1000
                policies={"warm_reference":base}
                for quota in QUOTAS:
                    for name,coldrank in (("tag",tags),("neural_tag",neural),("projected",projected),
                        ("tag_projected_fusion",[cold_fusion(x,y,1000) for x,y in zip(tags,projected)])):
                        policies[f"{name}_q{int(quota*100)}"]=[quota_merge(x,y,k,quota) for x,y in zip(base,coldrank)]
                for name,p in policies.items():
                    require(all(len(x)<=k and len(np.unique(x))==len(x) and a not in x and d not in x for x in p),"Invalid candidate pool")
                    key=name,k;st=perf_counter();pairs=order_pairs(p,100)
                    h=[b>=0 and b in p[0],t>=0 and t in p[1]]
                    coldhits[key].append(h)
                    coldexact[key].append(int(any(x==b and y==t for x,y in pairs[:10])))
                    coldfill[key].append(sum(int((x>=n).sum()) for x in p)/(2*k))
                    coldtime[key].append(warm_ms+(0 if name=="warm_reference" else shared_ms)+(perf_counter()-st)*1000)
                    coldcov[key].update(p[0]);coldcov[key].update(p[1])
                # Separate warm-only exposure tournament; preserve retrieval membership.
                for alpha in ALPHAS:
                    st=perf_counter()
                    p=[penalized_pool(x,c.popularity,alpha) for x in base];pair=order_pairs(p,100)
                    for penalty in (0.,.25):
                        st2=perf_counter()
                        r=artist_mmr(pair,artists,penalty) if penalty else pair
                        ms=warm_ms+(st2-st)*1000+(perf_counter()-st2)*1000
                        v,ids=query_metrics((ob,ot),base,r,artists,c.popularity)
                        v["local_ms"]=ms
                        key=k,alpha,penalty;metrics[key].append(v);exposure[key].update(ids);shown[key].update(r[:5].ravel().tolist())
            if (qi+1)%50==0:print("Development",qi+1,len(panel),flush=True)
    cr=[];groups=[];effects=[]
    for (name,k),v in coldhits.items():
        h=np.asarray(v,dtype=bool);key=name,k
        cr.append({"method":name,"budget":k,"recall":h.mean(),"joint":h.all(axis=1).mean(),
            "exact10":np.mean(coldexact[key]),"cold_budget_fraction":np.mean(coldfill[key]),
            "distinct_cold_candidates":sum(i>=n for i in coldcov[key]),"shared_scan_p95_ms":np.percentile(coldtime[key],95)})
        for group,mask in masks.items():
            groups.append({"method":name,"budget":k,"group":group,"positions":int(mask.sum()),"hits":int(h[mask].sum()),"recall":h[mask].mean() if mask.any() else np.nan})
        for baseline in ("warm_reference","tag_q5","tag_q10"):
            bh=np.asarray(coldhits[baseline,k],dtype=bool)
            for label,mask in (("all",masks["all"]),("warm",masks["warm"]),("genuine_unseen",masks["genuine_unseen"])):
                denom=int(mask.sum())
                # Query-cluster bootstrap with fixed cohort denominator: normalize query sums by average support.
                if denom:
                    delta=((h.astype(float)-bh.astype(float))*mask).sum(axis=1)*len(h)/denom
                    lo,hi=paired_ci(delta)
                    effects.append({"method":name,"budget":k,"baseline":baseline,"group":label,"delta":delta.mean(),"lo":lo,"hi":hi})
    er=[];ee=[]
    for key,rows in metrics.items():
        k,alpha,penalty=key;df=pd.DataFrame(rows);base=pd.DataFrame(metrics[k,0.,0.])
        v={"budget":k,"alpha":alpha,"mmr":penalty}
        for m in ("recall","joint","ndcg10","exact10","artist_ild5","novelty_bits10"):v[m]=df[m].mean()
        v.update(exposure_summary(exposure[key],artists))
        ac=artist_counts(shown[key],artists)
        v.update({"display_coverage5":len(shown[key])/n,"display_artist_gini5":gini([ac[a] for a in universe]),
                  "display_artist_count":len(ac),"display_head_share":sum(v for i,v in shown[key].items() if i<2500)/max(1,sum(shown[key].values())),
                  "p95_ms":df.local_ms.quantile(.95)})
        er.append(v)
        for m in ("ndcg10","artist_ild5","exact10"):
            delta=(df[m]-base[m]).to_numpy();lo,hi=paired_ci(delta)
            ee.append({"budget":k,"alpha":alpha,"mmr":penalty,"metric":m,"delta":delta.mean(),"lo":lo,"hi":hi})
    coldmetrics=pd.DataFrame(cr);g=pd.DataFrame(groups);ef=pd.DataFrame(effects);warmmetrics=pd.DataFrame(er);we=pd.DataFrame(ee)
    old=pd.read_csv("experiments/results/charter_eval_v1_mps/metrics.csv")
    for k in (100,500):
        x=warmmetrics[(warmmetrics.budget==k)&(warmmetrics.alpha==0)&(warmmetrics.mmr==0)].iloc[0]
        y=old[(old.budget==k)&(old.method=="mlp_aa_tags")].iloc[0]
        require(all(np.isclose(x[m],y[m]) for m in ("recall","joint","ndcg10","artist_gini10")),"Warm reference replay mismatch")
    primary=ef[(ef.method=="tag_projected_fusion_q5")&(ef.budget==500)&(ef.baseline=="tag_q5")&(ef.group=="genuine_unseen")]
    for name,df in (("cold_metrics",coldmetrics),("cold_subgroups",g),("cold_effects",ef),("exposure_metrics",warmmetrics),("exposure_effects",we)):
        df.to_csv(out/(name+".csv"),index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    v=warmmetrics[warmmetrics.budget==100].copy();v["policy"]=v.apply(lambda r:f"a={r.alpha:g}, MMR={r.mmr:g}",axis=1)
    scatter(v,"display_artist_gini5","ndcg10","policy",out/"exposure_tradeoff.png","Displayed exposure versus position relevance")
    (out/"REPORT.md").write_text("\n".join(["# P5c/d — Cold transfer and exposure trade-offs",table(pd.DataFrame(diag.items(),columns=["check","value"])),
       "## Primary cold contrast: fused projected vs tag-only, fixed 5% quota K500",table(primary),
       "## Cold retrieval",table(coldmetrics),"## Cold target support",table(g[g.group.isin(["warm","genuine_unseen","warm_tail"])]),
       "## Warm exposure control",table(warmmetrics),"![Exposure trade-off](exposure_tradeoff.png)",
       "Fit warm tag SVD and verify frozen basis alignment; learn ridge projection from normalized content to collaborative features. Item holdout only for mapping diagnostic, not independent factors; refit on all warm supported items for genuine catalog-unseen inference. Tags retrospective. No admission based on held-out labels. Exact scan over supported cold rows, fixed quotas and same warm reference. Neural tag-only uses zero collaborative half, projected uses learned half. Cold metrics keep all 64 genuinely unseen positions in denominator; no novelty defined for zero-history cold tracks. Intervals for masked subgroups use query-cluster differences with fixed observed support, not a ratio bootstrap. Shared cold timing includes all three scans and is not isolated per-policy latency.",
       "Warm penalties reorder within fixed candidate pools; decoder depth100 means decoder support can change at K500. Alpha and MMR fixed before scoring. Record charter rank-slot exposure and actual top-five displayed artist Gini separately; not IPS or fairness guarantees. No final test, no deployment or promotion. Retain reference unless primary and guardrails support a change."])+ "\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":commit,"catalog_sha256":prior["catalog_sha256"],"panel_sha256":prior["panel_sha256"],
        "cold_catalog_sha256":audit["metadata_only_catalog_sha256"],"projection_sha256":file_hash(private/"projection.npz"),
        "reference_manifest_sha256":prior["snapshot_manifest_sha256"],"scope":"original development only","device":args.device},indent=2)+"\n")
    print(primary.to_string(index=False));print(warmmetrics.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
