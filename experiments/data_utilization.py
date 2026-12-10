"""P3d: data-centric audit and controlled short-context learning, training-only internal split."""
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
import torch.nn.functional as F
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from data_pipeline.sequence_audit import contiguous_runs,raw_window_reasons,window_weights,effective_size,edge_auxiliary
from experiments.neural_bridge import unique_windows
from experiments.masked_bridge import candidate_batch
from experiments.compute_backend import sync
from experiments.retrieval_controls import tag_indexes
from experiments.modality_ablation import paired_ci
from experiments.report import table,bar
from retrieval.masked_bridge import Bridge
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs
from evaluation.charter_metrics import query_metrics,exposure_summary
from mlops.bundle import require

SEED=86;EPOCHS=10;BATCH=512;CUTOFF="2004-02-05T23:28:00"
VARIANTS=("frequency","curator_playlist_balanced","aux_window_edges","aux_all_edges")

def read(p):return json.loads(Path(p).read_text())

def collect(archive,c,frame,weights=False):
    idx={s:i for i,s in enumerate(c.songs)}
    stats=Counter();strata=defaultdict(Counter);activity=Counter();source_ids=Counter()
    records=[];occ=Counter();balanced=Counter();all_edges=set();window_edges=set()
    supported=set();edge_supported=set();slot_support=[set() for _ in range(4)]
    fully_matched=Counter()
    strict=frame.track_id.fillna("").to_numpy()!=""
    tags=frame.tag_count.to_numpy()>0
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["validation_start"]:continue
        raw=[sid for _,sid in p["playlist"]]
        segments=[tuple(s) for s in p["filtered_lists"] if len(s)]
        literal=list(contiguous_runs(raw))
        member=(p.get("user") or {}).get("name");source_ids[p["mix_id"]]+=1
        bucket=str(np.searchsorted([5,10,20,50,100],len(raw),side="left"))
        rw=raw_window_reasons(raw)
        valid=[tuple(idx[s] for s in w) for seg in segments for w in windows(seg) if all(s in idx for s in w)]
        raww=Counter(w for seg in literal for w in windows(seg))
        filteredw=Counter(w for seg in segments for w in windows(seg))
        obs={"playlists":1,"raw_positions":len(raw),"raw_matched_positions":sum(bool(s) for s in raw),
             "raw_strict_positions":sum(s in idx and strict[idx[s]] for s in raw),
             "raw_tagged_positions":sum(s in idx and tags[idx[s]] for s in raw),
             "provided_segment_positions":sum(len(s) for s in segments),"playlists_with_window":int(bool(valid)),
             "provided_valid_windows":len(valid),"segment_structure_mismatch_playlists":int(literal!=segments),
             "raw_only_valid_window_occurrences":sum((raww-filteredw).values()),
             "filtered_only_valid_window_occurrences":sum((filteredw-raww).values())}
        obs.update({"raw_window_"+k:v for k,v in rw.items()})
        for dest in (stats,strata["length",bucket],strata["year",ts[:4]]):dest.update(obs)
        if len(raw)>=4 and all(raw):fully_matched[tuple(raw)]+=1
        for seg in segments:
            for a,b in zip(seg,seg[1:]):
                if a in idx and b in idx and a!=b:
                    e=(idx[a],idx[b]);all_edges.add(e);edge_supported.update(e)
        for w in valid:
            occ[w]+=1;supported.update(w);window_edges.update(zip(w,w[1:]))
            for i,s in enumerate(w):slot_support[i].add(s)
        if valid and weights:
            key=("named",member) if member else ("anonymous",p["mix_id"],stats["playlists"])
            activity[key]+=1;records.append((key,set(valid)))
    for key,ws in records:
        mass=1/(len(ws)*np.sqrt(activity[key]))
        for w in ws:balanced[w]+=mass
    seq=np.array(sorted(occ),dtype=np.int64).reshape(-1,4)
    stats.update({"unique_windows":len(occ),"duplicate_window_occurrences":sum(occ.values())-len(occ),
        "tracks_with_window":len(supported),"tracks_with_adjacent_edge":len(edge_supported),
        "edge_supported_not_window":len(edge_supported-supported),"distinct_adjacent_edges":len(all_edges),
        "distinct_window_edges":len(window_edges),"additional_adjacent_edges":len(all_edges-window_edges),
        "duplicate_source_id_records":sum(max(0,v-1) for v in source_ids.values()),
        "fully_matched_duplicate_sequence_excess":sum(max(0,v-1) for v in fully_matched.values())})
    for i,s in enumerate(slot_support):stats["slot_"+str(i)+"_distinct_tracks"]=len(s)
    bands=[]
    for lo,hi in ((0,2500),(2500,10000),(10000,25000),(25000,50000),(50000,len(idx))):
        ids=np.arange(lo,min(hi,len(idx)))
        if len(ids):bands.append({"rank_band":f"{lo+1}-{min(hi,len(idx))}","tracks":len(ids),
            "strict_metadata":int(strict[ids].sum()),"tagged":int(tags[ids].sum()),
            "window_supported":sum(i in supported for i in ids),"adjacent_supported":sum(i in edge_supported for i in ids)})
    w=window_weights([occ[tuple(q)] for q in seq],[balanced[tuple(q)] for q in seq]) if weights else None
    return dict(summary=dict(stats),strata=strata,bands=bands,seq=seq,weights=w,
                all_edges=np.array(sorted(all_edges),dtype=np.int64).reshape(-1,2),
                window_edges=np.array(sorted(window_edges),dtype=np.int64).reshape(-1,2))

def train(seq,latent,weight,aux,device,name):
    torch.manual_seed(SEED);rng=np.random.default_rng(SEED);arng=np.random.default_rng(190)
    model=Bridge(torch.from_numpy(latent).to(device),"mlp").to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.0001)
    rows=[]
    for epoch in range(EPOCHS):
        order=rng.permutation(len(seq));total=torch.zeros(3,device=device);seen=0
        sync(device,torch);start=perf_counter()
        for i in range(0,len(order),BATCH):
            ix=order[i:i+BATCH];raw=seq[ix];cand,labels=candidate_batch(raw,len(latent),rng)
            a,b,c,d=torch.from_numpy(raw).to(device).T
            ids=torch.from_numpy(cand).to(device);y=torch.from_numpy(labels).to(device)
            logits=model(a,d,ids)
            invalid=(ids[None,:]==a[:,None])|(ids[None,:]==d[:,None])
            wrong=torch.stack((ids[None,:]==c[:,None],ids[None,:]==b[:,None]),dim=1)
            logits=logits.masked_fill(invalid[:,None,:]|wrong,-1e9)
            per=F.cross_entropy(logits.reshape(-1,len(cand)),y.reshape(-1),reduction="none").reshape(-1,2).mean(dim=1)
            main=(per*torch.from_numpy(weight[ix].astype(np.float32)).to(device)).mean()
            auxiliary=torch.zeros((),device=device)
            if aux is not None:
                ep=aux[arng.integers(0,len(aux),size=len(raw))]
                candidates=np.unique(np.r_[ep.ravel(),arng.choice(len(latent),min(2048,len(latent)),replace=False)])
                lab=np.searchsorted(candidates,ep[:,::-1].copy())
                score=edge_auxiliary(model,torch.from_numpy(ep).to(device),torch.from_numpy(candidates).to(device))
                auxiliary=F.cross_entropy(score.reshape(-1,len(candidates)),torch.from_numpy(lab).to(device).reshape(-1))
            loss=main+.25*auxiliary
            opt.zero_grad(set_to_none=True);loss.backward();opt.step()
            total+=torch.stack((loss.detach(),main.detach(),auxiliary.detach()))*len(raw);seen+=len(raw)
        sync(device,torch);v=total.cpu().numpy()/seen;require(np.isfinite(v).all(),"Nonfinite training loss")
        row={"method":name,"epoch":epoch+1,"loss":float(v[0]),"bridge_loss":float(v[1]),"aux_loss":float(v[2]),"seconds":perf_counter()-start}
        rows.append(row);print(row,flush=True)
    return model.eval(),rows

def save(m,latent,path,identity,name,device):
    path.mkdir()
    np.save(path/"features.npy",latent,allow_pickle=False)
    torch.save({k:v.detach().cpu() for k,v in m.state_dict().items()},path/"mlp.pt")
    meta={"schema_version":1,"catalog_sha256":identity,"catalog_rows":len(latent),"seed":SEED,"epochs":EPOCHS,
          "method":name,"files":{p:file_hash(path/p) for p in ("features.npy","mlp.pt")}}
    (path/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    snap=HybridSnapshot(path,identity,str(device))
    with torch.no_grad():
        q=m.queries(torch.tensor([0],device=device),torch.tensor([1],device=device))[0]
        scores=(q@m.items(torch.arange(len(latent),device=device)).T).cpu().numpy()
    require(np.allclose(scores,snap.scores(0,1),rtol=1e-4,atol=1e-5),"Snapshot mismatch")
    return snap,file_hash(path/"manifest.json")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    device=torch.device(args.device);torch.set_num_threads(8)
    require(device.type!="mps" or torch.backends.mps.is_available(),"MPS unavailable")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    out=Path("experiments/results/data_utilization_v1_"+args.device);root=Path("data/processed/data_utilization_v1_"+args.device)
    require(not out.exists() and not root.exists(),"Preserve existing runs")
    prior=read("experiments/results/pair_ranker_robustness_v1_mps/run_metadata.json")
    cp=Path("data/processed/multimodal_catalog_v1.csv");require(file_hash(cp)==prior["catalog_sha256"],"Catalog mismatch")
    archive=get_archive();full=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    frame=pd.read_csv(cp,dtype={"song_id":str,"track_id":str})
    require(frame.song_id.tolist()==full.songs,"Catalog order mismatch")
    prefix=load_corpus(archive,1000000,1500,seed=91,endpoint_catalog_size=2500,cutoffs=(CUTOFF,full.summary["validation_start"]))
    identity=hashlib.sha256(json.dumps(prefix.songs).encode()).hexdigest()
    require(identity==prior["prefix_catalog_id_hash"] and len(prefix.validation)==1500,"Prefix replay mismatch")
    pf=frame.set_index("song_id").loc[prefix.songs].reset_index()
    print("Audit full original training records",flush=True);fa=collect(archive,full,frame)
    require(fa["summary"]["unique_windows"]==80161 and fa["summary"]["tracks_with_window"]==42901,"Full audit mismatch")
    print("Build chronological prefix training views",flush=True);pa=collect(archive,prefix,pf,True);seq=pa["seq"]
    require(np.array_equal(seq,unique_windows(archive,{s:i for i,s in enumerate(prefix.songs)},CUTOFF)),"Window construction mismatch")
    src=Path("data/processed/pair_ranker_robustness_v1_mps/prefix86")
    require(file_hash(src/"manifest.json")==prior["artifact_hashes"]["prefix86"],"Prefix model mismatch")
    ref=HybridSnapshot(src,identity,args.device);latent=ref.features
    mask=np.linalg.norm(latent,axis=1)>0
    all_edges=pa["all_edges"][mask[pa["all_edges"]].all(axis=1)]
    window_edges=pa["window_edges"][mask[pa["window_edges"]].all(axis=1)]
    require(len(all_edges)>len(window_edges)>0,"No additional supported edges")
    with threadpool_limits(limits=1):tags=tag_indexes(pf.tags_json.fillna("{}"))[0]["tags_df3"]
    root.mkdir(parents=True);out.mkdir(parents=True)
    weights=pa["weights"];models={"unique_reference":ref};hashes={"unique_reference":prior["artifact_hashes"]["prefix86"]};loss=[]
    for name in VARIANTS:
        w=weights[name] if name in weights else weights["unique"]
        aux=window_edges if name=="aux_window_edges" else all_edges if name=="aux_all_edges" else None
        m,rows=train(seq,latent,w,aux,device,name);loss.extend(rows)
        models[name],hashes[name]=save(m,latent,root/name,identity,name,device);del m
    support=np.zeros(len(prefix.songs),bool);support[seq.ravel()]=True
    edge_support=np.zeros(len(prefix.songs),bool);edge_support[all_edges.ravel()]=True
    rows=defaultdict(list);groups=defaultdict(lambda:[0,0]);expo=defaultdict(Counter)
    service=ServingRetrieval(prefix,tags,ref);artists=[str(a).strip().casefold() or "unknown" for a in prefix.artists]
    with torch.no_grad(),threadpool_limits(limits=1):
        for qi,(a,b,t,d) in enumerate(prefix.validation):
            for k in (100,500):
                for name in ("aa_tags",*models):
                    if name!="aa_tags":service.snapshot=models[name]
                    start=perf_counter();p=pools_for(service,a,d,k,"aa_tags" if name=="aa_tags" else "mlp_aa_tags");pairs=order_pairs(p,100)
                    ms=(perf_counter()-start)*1000
                    v,ids=query_metrics((b,t),p,pairs,artists,prefix.popularity);v["local_ms"]=ms
                    rows[name,k].append(v);expo[name,k].update(ids)
                    for target,pool in zip((b,t),p):
                        for group,ok in (("known",target>=0),("tail",target>=10000),("window_supported",target>=0 and support[target]),
                                         ("edge_only",target>=0 and not support[target] and edge_support[target]),
                                         ("neither",target>=0 and not support[target] and not edge_support[target])):
                            if ok:g=groups[name,k,group];g[0]+=int(target in pool);g[1]+=1
            if (qi+1)%150==0:print("Internal training-split evaluation",qi+1,len(prefix.validation),flush=True)
    metrics=[];effects=[]
    for (name,k),r in rows.items():
        df=pd.DataFrame(r);v={"method":name,"budget":k,"queries":len(df)}
        for m in ("recall","joint","ndcg10","exact10","artist_ild5","novelty_bits10"):v[m]=df[m].mean()
        v.update(exposure_summary(expo[name,k],artists));v["p95_ms"]=df.local_ms.quantile(.95);metrics.append(v)
        for base in ("unique_reference","aux_window_edges"):
            other=pd.DataFrame(rows[base,k])
            for m in ("recall","joint","ndcg10"):
                delta=(df[m]-other[m]).to_numpy();lo,hi=paired_ci(delta)
                effects.append({"method":name,"baseline":base,"budget":k,"metric":m,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(metrics);ef=pd.DataFrame(effects)
    require(round(m[(m.method=="unique_reference")&(m.budget==100)].joint.iloc[0]*len(prefix.validation))==117,"Prefix baseline replay mismatch")
    subgroup=pd.DataFrame([{"method":name,"budget":k,"group":g,"hits":v[0],"positions":v[1],"recall":v[0]/v[1]} for (name,k,g),v in groups.items()])
    ws=pd.DataFrame([{"method":name,"unique_windows":len(w),"effective_windows":effective_size(w),"weight_min":w.min(),"weight_max":w.max(),"weight_p99":np.percentile(w,99)} for name,w in weights.items()])
    summary=pd.DataFrame([{"scope":name,**a["summary"]} for name,a in (("full_training",fa),("prefix",pa))])
    bands=pd.DataFrame([{"scope":name,**v} for name,a in (("full_training",fa),("prefix",pa)) for v in a["bands"]])
    strata=pd.DataFrame([{"scope":name,"dimension":dim,"group":key,**v} for name,a in (("full_training",fa),("prefix",pa)) for (dim,key),v in sorted(a["strata"].items())])
    primary=ef[(ef.method=="aux_all_edges")&(ef.baseline=="aux_window_edges")&(ef.budget==100)&(ef.metric=="recall")]
    diag={"prefix_catalog":len(prefix.songs),"prefix_unique_windows":len(seq),"aux_all_supported_edges":len(all_edges),
          "aux_window_supported_edges":len(window_edges),"internal_queries":len(prefix.validation),"prefix_cutoff":CUTOFF,
          "auxiliary_weight":.25,"same_main_updates":True,"original_development_scored":False}
    for n,df in (("sequence_audit",summary),("support_by_rank",bands),("missingness_strata",strata),("weight_audit",ws),
                 ("metrics",m),("paired_effects",ef),("subgroups",subgroup),("training_loss",pd.DataFrame(loss))):
        df.to_csv(out/(n+".csv"),index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    bar(m[m.budget==100],"method","recall",out/"recall.png","Internal Recall@100: data utilization")
    (out/"REPORT.md").write_text("\n".join(["# P3d — Data utilization and sequence supervision",table(summary),"## Catalog support",table(bands),
        "## Training weighting",table(ws),"## Primary matched auxiliary contrast",table(primary),"## Internal retrieval",table(m),"![Recall](recall.png)",
        "Audit raw positions versus supplied segments, without altering the reference or repairing gaps. Weight policies normalize total mass across identical unique windows. Anonymous records separate; balanced weight uses inverse unique-window count per playlist and inverse square-root eligible curator activity. Auxiliary controls use equal example counts/weight and main updates; predict observed neighbor with opposite projected anchor zero. All-edge variant includes short segments outside valid four-window supervision. Auxiliary variants cost extra compute relative to reference. Only early original training fitted, later internal training panel reused from ranker experiment, not independent confirmation. Static tags retrospective. No original development or final-test scoring, cloud or promotion."])+ "\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":commit,"catalog_sha256":prior["catalog_sha256"],"prefix_catalog_id_hash":identity,
        "internal_panel_hash":hashlib.sha256(json.dumps(prefix.validation).encode()).hexdigest(),"artifact_manifest_hashes":hashes,
        "scope":"internal original training only; no original development or protected test scoring","device":args.device},indent=2)+"\n")
    print(primary.to_string(index=False));print(m.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
