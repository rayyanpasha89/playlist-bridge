"""Focused EDA: identity missingness strata, catalog truncation and graph topology.
Aggregate outputs only; validation cohort used for diagnostics, no final test.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from data_pipeline.aotm import get_archive,load_corpus,playlists,file_hash
from data_pipeline.msd_metadata import canonical_name
from experiments.report import table

def band(value,bounds):
    low=0
    for high in bounds:
        if value<=high:return f"{low}-{high}"
        low=high+1
    return f"{low}+"

def graph_summary(matrix):
    n=matrix.shape[0]
    out=np.diff(matrix.indptr)
    incoming=np.diff(matrix.tocsc().indptr)
    degree=out+incoming
    count,labels=connected_components(matrix,directed=True,connection="weak")
    sizes=np.bincount(labels,minlength=count)
    strong,strong_labels=connected_components(matrix,directed=True,connection="strong")
    strong_sizes=np.bincount(strong_labels,minlength=strong)
    return {"catalog":n,"edges":int(matrix.nnz),"isolated":int((degree==0).sum()),
            "zero_outdegree":int((out==0).sum()),"zero_indegree":int((incoming==0).sum()),
            "weak_components":int(count),"largest_weak_fraction":float(sizes.max()/n),
            "strong_components":int(strong),"largest_strong_fraction":float(strong_sizes.max()/n),
            "degree_p50":float(np.percentile(degree,50)),"degree_p95":float(np.percentile(degree,95)),
            "degree_p99":float(np.percentile(degree,99)),"max_degree":int(degree.max()),
            "top_1pct_degree_share":float(np.sort(degree)[-max(1,int(np.ceil(n*.01))):].sum()/max(1,degree.sum()))}

def catalog_availability(panel,k):
    flags=np.array([[0<=b<k,0<=c<k] for _,b,c,_ in panel],dtype=bool)
    return {"catalog":k,"queries":len(panel),"position_availability":float(flags.mean()),
            "both_available":int(flags.all(axis=1).sum()),"one_available":int((flags.sum(axis=1)==1).sum()),
            "neither_available":int((flags.sum(axis=1)==0).sum())}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--queries",type=int,default=450)
    args=ap.parse_args()
    if args.queries<1:ap.error("queries must be positive")
    archive=get_archive()
    local=Path("data/processed/msd_exact_catalog.csv")
    if not local.is_file():raise FileNotFoundError("Run experiments.metadata_join first")
    strict=pd.read_csv(local,dtype={"song_id":str,"track_id":str},usecols=["song_id","track_id","year","duration"])
    if strict.song_id.duplicated().any():raise ValueError("Duplicate strict catalog song IDs")
    strict_ids=set(strict.song_id)
    out=Path(f"experiments/results/data_quality_q{args.queries}");out.mkdir(parents=True,exist_ok=True)
    print("Build full training song catalog and fixed endpoint validation panel",flush=True)
    c=load_corpus(archive,1000000,args.queries,endpoint_catalog_size=2500)
    n=len(c.songs)
    if not c.validation:raise RuntimeError("Empty panel")
    cut=c.summary["validation_start"]
    print("Stratify missingness using training records only",flush=True)
    artist_counts=defaultdict(Counter);length_counts=defaultdict(Counter);windows_counts=Counter()
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=cut:continue
        raw=p["playlist"];length=band(len(raw),(5,10,20,50,100))
        usable=sum(sum(1 for w in zip(seg,seg[1:],seg[2:],seg[3:]) if None not in w and len(set(w))==4) for seg in p["filtered_lists"])
        windows_counts["playlists"]+=1
        windows_counts["playlists_with_valid_window"]+=usable>0
        windows_counts["valid_windows"]+=usable
        length_counts[length]["playlists"]+=1
        length_counts[length]["playlists_with_valid_window"]+=usable>0
        for (artist,title),sid in raw:
            key=canonical_name(artist)
            a=artist_counts[key];l=length_counts[length]
            for rec in (a,l):
                rec["positions"]+=1
                rec["unmatched"]+=not bool(sid)
                rec["strict_metadata"]+=bool(sid) and sid in strict_ids
    artist_bins=defaultdict(Counter)
    for artist,counts in artist_counts.items():
        bucket=band(counts["positions"],(1,5,20,100,1000)) if artist else "missing_artist"
        artist_bins[bucket].update(counts);artist_bins[bucket]["artist_name_groups"]+=1
    def strata(records,label):
        rows=[]
        for key,count in records.items():
            pos=count["positions"]
            rows.append({label:key,**count,"unmatched_rate":count["unmatched"]/pos if pos else np.nan,
                         "strict_metadata_rate":count["strict_metadata"]/pos if pos else np.nan})
        return pd.DataFrame(rows).fillna(0)
    artist=strata(artist_bins,"artist_frequency_band")
    lengths=strata(length_counts,"playlist_length_band")
    artist.to_csv(out/"artist_missingness.csv",index=False)
    lengths.to_csv(out/"length_missingness.csv",index=False)
    print("Measure catalog availability and graph structure",flush=True)
    sizes=sorted(set([min(k,n) for k in (2500,5000,10000,25000,50000,n)]))
    avail=pd.DataFrame([catalog_availability(c.validation,k) for k in sizes])
    avail.to_csv(out/"catalog_availability.csv",index=False)
    # Full-catalog hidden labels -1 are absent from training, not just truncated.
    target_counts=Counter()
    for _,b,t,_ in c.validation:
        for idx in (b,t):
            if idx<0:target_counts["unseen_in_training"]+=1
            elif idx>=10000:target_counts["training_tail_outside_10k"]+=1
            else:target_counts["within_10k"]+=1
            if idx>=0 and c.songs[idx] in strict_ids:target_counts["strict_metadata_available"]+=1
    graphs=pd.DataFrame([graph_summary(c.edges[:k,:k].tocsr()) for k in sizes])
    graphs.to_csv(out/"graph_topology.csv",index=False)
    # Cross-source identity availability by TRAINING popularity, not raw name counts.
    rows=[]
    for lo,hi in zip([0]+sizes[:-1],sizes):
        songs=c.songs[lo:hi];hits=sum(s in strict_ids for s in songs)
        rows.append({"rank_range":f"{lo+1}-{hi}","songs":len(songs),"strict_metadata":hits,"coverage":hits/len(songs),
                     "min_playlist_frequency":int(c.popularity[hi-1]),"max_playlist_frequency":int(c.popularity[lo])})
    coverage=pd.DataFrame(rows);coverage.to_csv(out/"metadata_by_popularity.csv",index=False)
    # Inventory records only basename, bytes and observed file presence, no paths or secrets.
    inventory=[]
    for path in (Path("data/raw/msd/msd_summary_file.h5"),Path("data/raw/lastfm/lastfm_tags.db")):
        inventory.append({"file":path.name,"present":path.is_file(),"bytes":path.stat().st_size if path.is_file() else 0})
    (out/"audit.json").write_text(json.dumps({"full_training_catalog":n,"window_counts":dict(windows_counts),
        "target_positions":dict(target_counts),"optional_source_inventory":inventory},indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));ax.plot(avail.catalog,avail.position_availability*100,marker="o",label="Single hidden positions")
    ax.plot(avail.catalog,avail.both_available/avail.queries*100,marker="o",label="Both hidden songs")
    ax.set(xlabel="Training catalog size",ylabel="Available (%)",title="Catalog-only recovery ceiling");ax.legend();fig.tight_layout();fig.savefig(out/"availability.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));a=artist.sort_values("artist_frequency_band");ax.bar(a.artist_frequency_band,a.unmatched_rate*100)
    ax.set(xlabel="Raw artist-name frequency band",ylabel="Unmatched (%)",title="Mapping missingness by artist-name frequency");ax.tick_params(axis="x",rotation=25);fig.tight_layout();fig.savefig(out/"artist_missingness.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));ax.plot(graphs.catalog,graphs.largest_weak_fraction*100,marker="o",label="Weakly connected")
    ax.plot(graphs.catalog,graphs.largest_strong_fraction*100,marker="o",label="Strongly connected")
    ax.set(xlabel="Catalog size",ylabel="Largest component (%)",title="Directed transition graph connectivity");ax.legend();fig.tight_layout();fig.savefig(out/"connectivity.png",dpi=160);plt.close(fig)
    lines=["# Data-quality gate — coverage and topology","Rayyan Pasha · training-only EDA and fixed validation cohort","",
           "## Catalog exclusion versus unseen tracks",table(avail),"![Availability ceiling](availability.png)",
           f"Hidden positions: {dict(target_counts)}. Unseen refers to absence from all training matched segments; it does not mean new to the global music catalog.",
           "## Identity missingness strata",table(artist),"![Artist-name missingness](artist_missingness.png)",table(lengths),
           f"Usable-window playlist counts: {dict(windows_counts)}. Raw normalized artist names are imperfect groups, not verified artist IDs.",
           "## Metadata coverage by training popularity",table(coverage),
           "## Graph topology",table(graphs),"![Graph connectivity](connectivity.png)",
           "A weak component ignores direction; a strong component requires directed reachability in both directions. Top-degree share is a structural concentration measure, not recommendation exposure.",
           "## Data readiness",table(pd.DataFrame(inventory)),
           "- File presence is not integrity or schema validation. Last.fm and HDF5 remain unverified until separately inspected.",
           "- No repaired identities, retrained models, final test results or AWS operations. Use coverage ceilings and topology to decide whether to expand the candidate universe and add metadata-only candidates."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"aotm_sha256":file_hash(archive),"strict_catalog_sha256":file_hash(local),"panel_sha256":hashlib.sha256(json.dumps(c.validation).encode()).hexdigest(),"scope":"training EDA; fixed endpoint validation availability only"},indent=2)+"\n")
    print(avail.to_string(index=False));print(graphs.to_string(index=False));print(json.dumps(dict(target_counts),indent=2));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
