"""Common-cohort catalog scaling and channel overlap study (validation only).

No cloud services or external model downloads beyond the verified AOTM archive.
"""
import argparse
import hashlib
import json
import platform
import subprocess
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive, load_corpus, file_hash
from retrieval.offline import OfflineRetrieval, topk
from experiments.report import table

CHANNELS=("graph","tfidf","bm25")
WEIGHTS={"graph":(1,0,0),"tfidf":(0,1,0),"bm25":(0,0,1),
         "graph+tfidf":(1,1,0),"graph+bm25":(1,0,1),
         "all_equal":(1,1,1),"graph_x2":(2,1,1),"graph_x4":(4,1,1),
         "graph_plus_half_text":(1,.5,.5)}

def weighted_fusion(lists,weights,n,k,exclude):
    scores=np.zeros(n,dtype=float)
    for ids,w in zip(lists,weights):
        if w:
            scores[ids]+=w/(61+np.arange(len(ids)))
    # Do not introduce candidates unsupported by any positive-weight channel.
    scores[scores==0]=-np.inf
    return topk(scores,k,exclude)

def run_catalog(full,n,budget,panel,boot):
    c=replace(full,songs=full.songs[:n],artists=full.artists[:n],
              documents=full.documents[:n],popularity=full.popularity[:n],
              interactions=full.interactions[:,:n],edges=full.edges[:n,:n].tocsr(),
              skips=full.skips[:n,:n].tocsr())
    retr=OfflineRetrieval(c,budget)
    names=["opener",*WEIGHTS]
    hits={name:[] for name in names}
    contributions=[]; overlaps=[]; timings={name:[] for name in CHANNELS}
    fusion_ms={name:[] for name in WEIGHTS}
    avail=np.array([0<=t<n for a,b,c_,d in panel for t in (b,c_)])
    for a,b,c_,d in panel:
        per_query={name:[] for name in names}
        for slot,target in enumerate((b,c_)):
            excluded=(a,d)
            scores=[]
            for channel in CHANNELS:
                start=perf_counter()
                raw=retr.graph(a,d,slot) if channel=="graph" else retr.text(a,d,slot,channel)
                ids=topk(raw,min(2*budget,n-2),excluded)
                timings[channel].append((perf_counter()-start)*1000)
                scores.append(ids)
            sets=[set(x[:budget]) for x in scores]
            flags=[target in s for s in sets]
            contributions.append([*flags,*[flags[j] and sum(flags)==1 for j in range(3)],any(flags)])
            overlaps.append([len(sets[i]&sets[j])/max(1,len(sets[i]|sets[j])) for i,j in ((0,1),(0,2),(1,2))])
            opener=topk(retr.graph(a,d,slot,both=False),budget,excluded)
            per_query["opener"].append(target in opener)
            for name,w in WEIGHTS.items():
                start=perf_counter()
                ids=weighted_fusion(scores,w,n,budget,excluded)
                fusion_ms[name].append((perf_counter()-start)*1000)
                per_query[name].append(target in ids)
        for name,values in per_query.items(): hits[name].append(values)
    arrays={name:np.asarray(values,dtype=float) for name,values in hits.items()}
    rows=[]; deltas=[]
    for name,values in arrays.items():
        flat=values.ravel()
        rows.append({"catalog":n,"method":name,"queries":len(panel),"budget":budget,
                     "availability":avail.mean(),"recall":flat.mean(),
                     "recall_given_available":flat[avail].mean() if avail.any() else np.nan,
                     "fusion_only_p95_ms":np.percentile(fusion_ms[name],95) if name in fusion_ms else np.nan})
        delta=(values-arrays["opener"]).mean(axis=1)
        lo,hi=np.quantile(delta[boot].mean(axis=1),[.025,.975])
        deltas.append({"catalog":n,"method":name,"reference":"opener","delta":delta.mean(),"ci_low":lo,"ci_high":hi})
    overlap=dict(zip(("graph_tfidf","graph_bm25","tfidf_bm25"),np.mean(overlaps,axis=0)))
    contrib=dict(zip(("graph_hit","tfidf_hit","bm25_hit","graph_unique","tfidf_unique","bm25_unique","union_hit"),np.mean(contributions,axis=0)))
    diagnostics={"catalog":n,**overlap,**contrib,**{f"{k}_channel_p95_ms":np.percentile(v,95) for k,v in timings.items()}}
    return rows,deltas,diagnostics,arrays

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--catalogs",type=int,nargs="+",default=[2500,5000,10000])
    p.add_argument("--queries",type=int,default=450)
    p.add_argument("--budget",type=int,default=100)
    args=p.parse_args()
    sizes=sorted(set(args.catalogs))
    if sizes[0]<4 or args.budget<1 or args.budget>sizes[0]-2 or args.queries<1:
        p.error("Invalid catalog, budget or query count.")
    out=Path("experiments/results")/("catalog_fusion_"+"-".join(map(str,sizes))+f"_q{args.queries}_k{args.budget}")
    out.mkdir(parents=True,exist_ok=True)
    archive=get_archive()
    full=load_corpus(archive,sizes[-1],args.queries,endpoint_catalog_size=sizes[0])
    panel=full.validation
    if len(full.songs)<sizes[-1] or not panel: raise ValueError("Insufficient catalog or eligible queries")
    assert all(0<=a<sizes[0] and 0<=d<sizes[0] for a,_,_,d in panel)
    rng=np.random.default_rng(42)
    boot=rng.integers(len(panel),size=(1500,len(panel)))
    rows=[];effects=[];diagnostics=[];all_hits={}
    with threadpool_limits(limits=1):
        for n in sizes:
            print("Catalog",n,"common queries",len(panel),flush=True)
            r,d,diag,h=run_catalog(full,n,args.budget,panel,boot)
            rows+=r;effects+=d;diagnostics.append(diag);all_hits[n]=h
    m=pd.DataFrame(rows);d=pd.DataFrame(effects);diag=pd.DataFrame(diagnostics)
    cross=[]
    for n in sizes[1:]:
        for method in all_hits[n]:
            delta=(all_hits[n][method]-all_hits[sizes[0]][method]).mean(axis=1)
            lo,hi=np.quantile(delta[boot].mean(axis=1),[.025,.975])
            cross.append({"catalog":n,"reference_catalog":sizes[0],"method":method,
                          "delta":delta.mean(),"ci_low":lo,"ci_high":hi})
    cross=pd.DataFrame(cross)
    for frame,name in ((m,"metrics"),(d,"paired_vs_opener"),(diag,"channel_diagnostics"),(cross,"paired_catalog_growth")):
        frame.to_csv(out/(name+".csv"),index=False)
    fig,ax=plt.subplots(figsize=(9,5))
    for name in ("opener","graph","graph+tfidf","graph+bm25","all_equal","graph_x2","graph_x4"):
        x=m[m.method==name]
        ax.plot(x.catalog,x.recall*100,marker="o",label=name)
    x=m[m.method=="opener"];ax.plot(x.catalog,x.availability*100,"k--",label="catalog availability ceiling")
    ax.set(xlabel="Training catalog size",ylabel="Hidden positions recovered / available (%)",title="Same queries, different catalog sizes")
    ax.legend(fontsize=8,ncol=2);fig.tight_layout();fig.savefig(out/"catalog_growth.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    diag.set_index("catalog")[["graph_tfidf","graph_bm25","tfidf_bm25"]].plot.bar(ax=ax)
    ax.set(ylabel="Mean Jaccard overlap @100 (or configured K)",title="Channel overlap");fig.tight_layout()
    fig.savefig(out/"overlap.png",dpi=160);plt.close(fig)
    best=m.loc[m.groupby("catalog").recall.idxmax(),["catalog","method","recall","availability"]]
    lines=["# Catalog growth and weighted fusion","Rayyan Pasha · validation only","",
           "## Hypothesis","Catalog exclusion limits retrieval; redundant lexical channels may overweight text in equal-weight RRF.",
           f"Fixed panel: {len(panel)} playlists with both endpoints inside the smallest catalog. Every hidden target is evaluated, including unavailable targets. Training-derived metadata only. No claim of a new test result.","",
           "## Results",table(best),"![Recall and availability](catalog_growth.png)","",
           table(m),"","## Channel overlap and target contribution",table(diag),"![Channel overlap](overlap.png)","",
           "Unique contributions are fractions of all hidden positions retrieved by exactly one channel at K; union hit uses up to 3K, not a fair K-budget method.",
           "Fusion-only latency uses precomputed channel lists and excludes retrieval. Individual channel latency is per position. Neither is service latency.",
           "## Paired catalog changes",table(cross) if len(cross) else "One catalog only.","",
           "## Paired changes versus opener",table(d),"",
           "## Interpretation","Check whether lexical overlap exceeds graph-text overlap, whether weighting improves recall, and whether catalog availability translates into recall. These are descriptive validation comparisons, not causal proof or independent confirmation.",
           "RRF uses channel lists of depth 2K. All configurations use the same query panel and K. Text rankings can include zero-score backfill tied by catalog order, so investigate positive-match-only variants before attributing all gains to lexical relevance."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    meta={"git_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
          "data_sha256":file_hash(archive),"panel_sha256":hashlib.sha256(json.dumps(panel).encode()).hexdigest(),
          "catalogs":sizes,"queries":len(panel),"budget":args.budget,"weights":WEIGHTS,"seed":42,
          "python":platform.python_version(),"platform":platform.system(),"machine":platform.machine(),
          "scope":"fixed smallest-catalog endpoint validation panel; no held-out confirmation"}
    (out/"run_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
    print(best.to_string(index=False),flush=True)
    print("SUCCESS:",out,flush=True)

if __name__=="__main__":
    main()
