"""Aggregate raw data audit and validation-only pipeline failure diagnosis.

No raw identifiers or playlist/user records are exported. No AWS access.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive, playlists, load_corpus, file_hash, windows
from retrieval.offline import OfflineRetrieval, topk
from experiments.report import table

def canonical(value):
    return " ".join(str(value or "").casefold().split())

def raw_audit(path, cutoff):
    counts=Counter();lengths=Counter();by_year=defaultdict(Counter)
    id_to_names=defaultdict(set);name_to_ids=defaultdict(set)
    for p in playlists(path):
        timestamp=p.get("timestamp")
        counts["all_playlists"]+=1
        if not timestamp:
            counts["missing_timestamp_playlists"]+=1
            continue
        if timestamp>=cutoff:
            continue
        counts["training_playlists"]+=1
        raw=p.get("playlist",[])
        lengths[len(raw)]+=1
        year=timestamp[:4]
        seq=[]
        for row in raw:
            counts["positions"]+=1;by_year[year]["positions"]+=1
            try:
                (artist,title),song=row
            except (ValueError,TypeError):
                counts["malformed_positions"]+=1;seq.append(None);continue
            artist,title=canonical(artist),canonical(title)
            if not artist:counts["missing_artist"]+=1
            if not title:counts["missing_title"]+=1
            if not song:
                counts["unmatched_positions"]+=1;by_year[year]["unmatched"]+=1
                seq.append(None);continue
            seq.append(song);counts["matched_positions"]+=1
            if not isinstance(song,str) or not re.fullmatch(r"SO[A-Z0-9]{16}",song):
                counts["nonstandard_song_ids"]+=1
            if artist and title:
                id_to_names[song].add((artist,title));name_to_ids[artist,title].add(song)
        segments=[];seg=[]
        for song in seq:
            if song is None:
                if seg:segments.append(seg);seg=[]
            else:seg.append(song)
        if seg:segments.append(seg)
        expected=[list(x) for x in segments]
        actual=[list(x) for x in p.get("filtered_lists",[]) if x]
        counts["raw_reconstructed_windows"]+=sum(sum(1 for _ in windows(x)) for x in expected)
        counts["provided_segment_windows"]+=sum(sum(1 for _ in windows(x)) for x in actual)
        if expected!=actual:counts["segment_mismatch_playlists"]+=1
    counts["unique_ids_with_names"]=len(id_to_names)
    counts["ids_with_multiple_normalized_names"]=sum(len(v)>1 for v in id_to_names.values())
    counts["unique_normalized_name_pairs"]=len(name_to_ids)
    counts["name_pairs_with_multiple_ids"]=sum(len(v)>1 for v in name_to_ids.values())
    return dict(counts),lengths,pd.DataFrame([{"year":y,**v,"unmatched_rate":v["unmatched"]/v["positions"]} for y,v in sorted(by_year.items())])

def candidate_pair(left,right,edges,depth):
    l,r=left[:depth],right[:depth]
    b=np.repeat(l,len(r));c=np.tile(r,len(l))
    if not len(b):return np.empty((0,2),dtype=int)
    s=(np.repeat(11/(11+np.arange(len(l))),len(r))+np.tile(11/(11+np.arange(len(r))),len(l)))/2
    strength=np.asarray(edges[b,c]).ravel();s+=.2*strength/(5+strength)
    s[b==c]=-np.inf
    order=np.argsort(-s,kind="stable");order=order[np.isfinite(s[order])]
    return np.column_stack((b[order],c[order]))

def inject(pool,target,k):
    """Oracle includes target, preserving existing rank order; append at bottom."""
    if target<0 or target in pool:return pool
    return np.r_[pool[:max(0,k-1)],target].astype(int)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--catalog",type=int,default=10000);ap.add_argument("--queries",type=int,default=450);args=ap.parse_args()
    if args.catalog<2500 or args.queries<1:ap.error("catalog >=2500 and queries >0")
    out=Path(f"experiments/results/foundation_audit_c{args.catalog}_q{args.queries}");out.mkdir(parents=True,exist_ok=True)
    archive=get_archive();print("Load chronological corpus",flush=True)
    c=load_corpus(archive,args.catalog,args.queries,endpoint_catalog_size=2500)
    if not c.validation:raise RuntimeError("Empty validation panel")
    print("Audit raw training records and segment consistency",flush=True)
    counts,lengths,year=raw_audit(archive,c.summary["validation_start"])
    year.to_csv(out/"missing_by_year.csv",index=False)
    pd.DataFrame(sorted(lengths.items()),columns=["length","playlists"]).to_csv(out/"playlist_lengths.csv",index=False)
    (out/"raw_audit.json").write_text(json.dumps({"raw_counts":counts,"corpus_summary":c.summary},indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));ax.bar(year.year,year.unmatched_rate*100)
    ax.set(xlabel="Training year",ylabel="Unmatched track positions (%)",title="Identity mapping missingness by year");ax.tick_params(axis="x",rotation=45);fig.tight_layout();fig.savefig(out/"missingness.png",dpi=160);plt.close(fig)
    retr=OfflineRetrieval(c,100);panel=c.validation;rows=[]
    # Retrieval-only rank baseline: same shared graph/BM25 pool.
    # Oracle conditions inject known hidden IDs only for diagnostic upper bounds.
    with threadpool_limits(limits=1):
        for depth in (10,20,50,100):
            n=len(panel);cnt=Counter()
            for a,b,t,d in panel:
                l=retr.retrieve(a,d,0,"graph+bm25");r=retr.retrieve(a,d,1,"graph+bm25")
                available=b>=0 and t>=0
                retrieved=b in l and t in r
                decoded=b in l[:depth] and t in r[:depth]
                actual=candidate_pair(l,r,c.edges,depth)
                exact=any(x==b and y==t for x,y in actual[:5])
                cnt["both_available"]+=available;cnt["both_retrieved"]+=retrieved;cnt["both_in_decoder"]+=decoded;cnt["exact_top5"]+=exact
                if available:
                    # Inject hidden IDs at the last decoder slot; no score advantage.
                    lo=inject(l[:depth],b,depth);ro=inject(r[:depth],t,depth)
                    oracle=candidate_pair(lo,ro,c.edges,depth)
                    cnt["oracle_bottom_exact_top5"]+=any(x==b and y==t for x,y in oracle[:5])
                    # Ideal rank oracle tests decoder when both true positions rank first.
                    lo=np.r_[b,l[l!=b]][:depth];ro=np.r_[t,r[r!=t]][:depth]
                    oracle=candidate_pair(lo,ro,c.edges,depth)
                    cnt["oracle_first_exact_top5"]+=any(x==b and y==t for x,y in oracle[:5])
            rows.append({"depth":depth,"queries":n,**{name:cnt[name] for name in ("both_available","both_retrieved","both_in_decoder","exact_top5","oracle_bottom_exact_top5","oracle_first_exact_top5")}})
            print("decoder",rows[-1],flush=True)
    result=pd.DataFrame(rows);result.to_csv(out/"failure_funnel.csv",index=False)
    d=result[result.depth==20].iloc[0]
    stages=["All queries","Both available","Both retrieved","Both in decoder","Exact top five"]
    vals=[d.queries,d.both_available,d.both_retrieved,d.both_in_decoder,d.exact_top5]
    fig,ax=plt.subplots(figsize=(8,4));bars=ax.barh(stages[::-1],vals[::-1]);ax.bar_label(bars,fmt="%d",padding=3);ax.margins(x=.15);ax.set(xlabel="Queries",title="Bridge recovery failure funnel: depth 20");fig.tight_layout();fig.savefig(out/"failure_funnel.png",dpi=160);plt.close(fig)
    lines=["# Data foundation and evaluation audit","Rayyan Pasha · training-only raw audit; reused validation cohort","",
           "## Raw data identity and sequence checks",table(pd.DataFrame(counts.items(),columns=["check","count"])),
           "![Mapping missingness](missingness.png)",
           "Multiple normalized names per ID and multiple IDs per name are ambiguity flags, not automatic duplicate matches. Segment mismatch is a diagnostic; inspect the original archive semantics before changing segmentation.","",
           "## Retrieval and decoder failure analysis",table(result),"![Bridge failure funnel](failure_funnel.png)",
           "Counts use all queries, with oracle counts restricted to both targets available. Oracle injections use hidden labels only for diagnosis and cannot be deployed. Bottom-injection still ranks targets at the end of the decoder input; first-injection supplies an ideal ranking. Neither is model accuracy. This diagnostic uses retrieval ordering only, not the trained ItemKNN ranker.",
           "## Decision gate","Review identity and segment audit before changing preprocessing. Obtain independently keyed MSD/Last.fm metadata. Use the failure funnel to justify candidate, ranker and joint decoder improvements. Do not use the reused validation panel for final confirmation."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"data_sha256":file_hash(archive),"panel_sha256":hashlib.sha256(json.dumps(panel).encode()).hexdigest(),"scope":"training raw audit; reused validation oracle diagnostics"},indent=2)+"\n")
    print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
