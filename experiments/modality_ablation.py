"""Fixed-cohort full-catalog retrieval ablation, aggregate reports only."""
import argparse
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
from retrieval.modalities import MetadataBM25,TagSimilarity,AcousticSimilarity,positive_topk,fuse
from experiments.report import table

METHODS={
 "popularity":("popularity",),
 "graph":("graph",),
 "legacy_bm25":("legacy_bm25",),
 "legacy_graph_bm25":("graph","legacy_bm25"),
 "positive_graph":("positive_graph",),
 "positive_lexical":("positive_lexical",),
 "positive_graph_lexical":("positive_graph","positive_lexical"),
 "metadata_bm25":("metadata",),
 "tags":("tags",),
 "audio":("audio",),
 "audio_harmony":("audio_harmony",),
 "graph_metadata":("graph","metadata"),
 "graph_tags":("graph","tags"),
 "graph_audio":("graph","audio"),
 "graph_metadata_tags":("graph","metadata","tags"),
 "graph_metadata_audio":("graph","metadata","audio"),
 "graph_metadata_tags_audio":("graph","metadata","tags","audio"),
 "content_only":("metadata","tags","audio"),
}
BUDGETS=(100,500)

def paired_ci(delta,seed=42):
    rng=np.random.default_rng(seed);n=len(delta)
    means=delta[rng.integers(0,n,(2000,n))].mean(axis=1)
    return float(np.quantile(means,.025)),float(np.quantile(means,.975))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--queries",type=int,default=450)
    args=ap.parse_args()
    if args.queries<1:ap.error("queries must be positive")
    catalog_path=Path("data/processed/multimodal_catalog_v1.csv")
    source_report=Path("experiments/results/multimodal_training/run_metadata.json")
    expected=json.loads(source_report.read_text())["local_catalog_sha256"]
    if file_hash(catalog_path)!=expected:raise ValueError("Catalog differs from measured multimodal artifact; rerun its audit first")
    archive=get_archive()
    out=Path(f"experiments/results/modality_ablation_full_q{args.queries}");out.mkdir(parents=True,exist_ok=True)
    print("Load full behavioral catalog",flush=True)
    c=load_corpus(archive,1000000,args.queries,endpoint_catalog_size=2500)
    n=len(c.songs);panel=c.validation
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if args.queries==450:
        expected_panel=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]
        if ph!=expected_panel:raise ValueError("Full-catalog validation cohort changed")
    f=pd.read_csv(catalog_path,dtype={"song_id":str})
    if f.song_id.tolist()!=c.songs:raise ValueError("Catalog row order differs from behavior index")
    with threadpool_limits(limits=1):
        t=perf_counter();old=OfflineRetrieval(c,100);build={"legacy_indexes_s":perf_counter()-t}
        # Clean metadata artist/title only: test source quality independently of album or tags.
        docs=(f.artist_name.fillna("")+" "+f.title.fillna("")).str.strip()
        docs=docs.where(docs!="",f.fallback_text.fillna("unknown"))
        t=perf_counter();meta=MetadataBM25(docs);build["metadata_index_s"]=perf_counter()-t
        t=perf_counter();tags=TagSimilarity(f.tags_json.fillna("{}"));build["tag_index_s"]=perf_counter()-t
        t=perf_counter();audio=AcousticSimilarity(f);build["audio_index_s"]=perf_counter()-t
        # Score vectors once per query/slot and measure each channel separately.
        # Ranking at max 2K is cached across budgets. Timing includes that conservative overhead.
        kmax=2*max(BUDGETS)
        hits=defaultdict(list);times=defaultdict(list);fills=defaultdict(list);overlap=defaultdict(list)
        target=np.asarray([[b,t] for _,b,t,_ in panel])
        for qi,(a,b,t,d) in enumerate(panel):
            per=defaultdict(list);qt=defaultdict(float);qfill=defaultdict(list)
            for slot,truth in enumerate((b,t)):
                near,far=(a,d) if slot==0 else (d,a)
                exclude=(a,d);ranks={};cost={}
                scorers={
                    "popularity":lambda:old.prior,
                    "graph":lambda:old.graph(a,d,slot),
                    "legacy_bm25":lambda:old.text(a,d,slot,"bm25"),
                    "metadata":lambda:meta.score(near,far),
                    "tags":lambda:tags.score(near,far),
                    "audio":lambda:audio.score(near,far),
                    "audio_harmony":lambda:audio.score(near,far,True),
                }
                for name,fn in scorers.items():
                    start=perf_counter();s=fn()
                    if name in ("graph","legacy_bm25","popularity"):
                        ranks[name]=topk(s,kmax,exclude)
                    else:ranks[name]=positive_topk(s,kmax,exclude)
                    cost[name]=(perf_counter()-start)*1000
                    if name=="legacy_bm25":
                        start=perf_counter();ranks["positive_lexical"]=positive_topk(s,kmax,exclude)
                        cost["positive_lexical"]=cost[name]+(perf_counter()-start)*1000
                # Positive graph uses same graph score restricted to evidence-bearing rows;
                # replace raw counts ordering with the existing smoothed score for fair ablation.
                start=perf_counter()
                mask=np.zeros(n,dtype=bool)
                # Reconstruct mask without dense transpose conversion for each query.
                left=old.forward[slot].getrow(a);right=old.backward[slot].getrow(d)
                mask[left.indices]=True;mask[right.indices]=True
                ranks["positive_graph"]=positive_topk(np.where(mask,old.graph(a,d,slot),0.),kmax,exclude)
                cost["positive_graph"]=(perf_counter()-start)*1000
                for k in BUDGETS:
                    pools={}
                    for name,channels in METHODS.items():
                        start=perf_counter()
                        if len(channels)==1:pool=ranks[channels[0]][:k]
                        else:pool=fuse([ranks[ch][:2*k] for ch in channels],n,k,exclude,positive=name!="legacy_graph_bm25")
                        elapsed=(perf_counter()-start)*1000+sum(cost[ch] for ch in channels)
                        key=(k,name);pools[name]=pool
                        per[key].append(truth>=0 and truth in pool)
                        qt[key]+=elapsed;qfill[key].append(len(pool)/k)
                    base=set(pools["legacy_graph_bm25"])
                    for name,pool in pools.items():
                        s=set(pool);union=base|s
                        overlap[k,name].append(len(base&s)/len(union) if union else 0.)
            for key,h in per.items():
                hits[key].append(h);times[key].append(qt[key]);fills[key].extend(qfill[key])
            if (qi+1)%50==0:print(f"{qi+1}/{len(panel)} queries",flush=True)
    masks={"all":np.ones_like(target,dtype=bool),"known":target>=0,"head_10k":(target>=0)&(target<10000),
           "tail_10k":target>=10000,"unseen":target<0}
    degrees=f.transition_degree.to_numpy()
    masks["isolated"]=(target>=0)&(degrees[np.maximum(target,0)]==0)
    masks["connected"]=(target>=0)&(degrees[np.maximum(target,0)]>0)
    rows=[];sub=[];pair=[]
    for (k,name),values in hits.items():
        h=np.asarray(values,dtype=bool);base=np.asarray(hits[k,"legacy_graph_bm25"],dtype=bool)
        delta=h.mean(axis=1)-base.mean(axis=1);lo,hi=paired_ci(delta)
        rows.append({"budget":k,"method":name,"recall":h.mean(),"conditional_recall":h[masks["known"]].mean(),
                     "both_retrieved":int(h.all(axis=1).sum()),"pair_recall":h.all(axis=1).mean(),
                     "unique_hits_vs_legacy":int((h&~base).sum()),"lost_hits_vs_legacy":int((~h&base).sum()),
                     "mean_fill":np.mean(fills[k,name]),"mean_jaccard_vs_legacy":np.mean(overlap[k,name]),
                     "local_two_slot_p95_ms":np.percentile(times[k,name],95)})
        pair.append({"budget":k,"method":name,"recall_delta_vs_legacy":delta.mean(),"ci_low":lo,"ci_high":hi})
        for label,mask in masks.items():
            sub.append({"budget":k,"method":name,"group":label,"positions":int(mask.sum()),"hits":int(h[mask].sum()),
                        "recall":float(h[mask].mean()) if mask.any() else np.nan})
    m=pd.DataFrame(rows);s=pd.DataFrame(sub);p=pd.DataFrame(pair)
    m.to_csv(out/"metrics.csv",index=False);s.to_csv(out/"subgroups.csv",index=False);p.to_csv(out/"paired_intervals.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps({"index_build_seconds":build,"tag_vocabulary_size":len(tags.prevalence),
        "tag_document_frequency_quantiles":np.percentile(list(tags.prevalence.values()),[0,25,50,75,99,100]).tolist(),
        "audio_log_tempo_iqr":audio.ts,"audio_loudness_iqr":audio.ls,
        "group_denominators":{k:int(v.sum()) for k,v in masks.items()}},indent=2)+"\n")
    for k in BUDGETS:
        d=m[m.budget==k].sort_values("recall")
        fig,ax=plt.subplots(figsize=(9,8));ax.barh(d.method,d.recall*100);ax.set(xlabel="Hidden positions recovered (%)",title=f"Full catalog retrieval — K={k} per slot");fig.tight_layout();fig.savefig(out/f"recall_k{k}.png",dpi=160);plt.close(fig)
    d=s[(s.budget==100)&s.group.isin(["head_10k","tail_10k","isolated"])].pivot(index="method",columns="group",values="recall")
    fig,ax=plt.subplots(figsize=(10,8));(d*100).plot.barh(ax=ax);ax.set(xlabel="Within-group recall (%)",title="Head, tail and isolated targets — K=100");fig.tight_layout();fig.savefig(out/"subgroup_recall.png",dpi=160);plt.close(fig)
    lines=["# Full-catalog modality ablation","Rayyan Pasha · reused validation cohort; no final test","",
           f"Catalog {n:,}, {len(panel)} queries. All channels use the same candidate universe, max K per slot and endpoint exclusion.",
           "Legacy graph/BM25 reproduces prior scoring including zero-match lexical backfill. Positive lexical and graph variants admit only evidence-bearing candidates. New content channels do not pad with arbitrary tracks; mean fill is reported. Metadata BM25 uses artist/title with original text fallback. Tags use log-weighted TF-IDF cosine; acoustic similarity uses robust log-tempo/loudness distances, with a separate exploratory confidence-weighted pitch/mode challenger. These descriptors do not establish listener-perceived coherence.",
           "## Retrieval metrics",table(m),"![Recall at 100](recall_k100.png)","![Recall at 500](recall_k500.png)",
           "## Subgroup performance",table(s[s.group.isin(["head_10k","tail_10k","isolated"])]),"![Subgroups](subgroup_recall.png)",
           "## Paired query bootstrap versus legacy hybrid",table(p),
           "Intervals are descriptive on repeatedly reused validation queries, not adjusted for multiple comparisons. Conditional recall denominator is all known training targets, not only targets with a given modality. Isolated overlaps with head/tail; report denominators.",
           "## Timing scope","Local p95 of summed per-query channel scoring and maximum-depth sort plus fusion work, measured on shared cached runs; not standalone wall-clock service latency. Build times separate. No AWS or ANN.",
           "## Decision gate","Inspect actual incremental gains, losses, fill and subgroup denominators. Do not select a new channel merely for coverage or complexity. Investigate raw Last.fm rejected-weight reasons and tag noise before freezing final feature policy. All metadata is retrospective; do not claim historically available features."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "catalog_sha256":expected,"aotm_sha256":file_hash(archive),"panel_sha256":ph,
        "queries":len(panel),"scope":"reused validation only; full catalog; exact offline retrieval"},indent=2)+"\n")
    print(m[["budget","method","recall","pair_recall","mean_fill"]].to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
