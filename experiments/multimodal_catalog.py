"""Validate supplementary sources, create full local behavioral catalog with optional metadata.
Outputs aggregate reports only; local CSV contains track-level records and is gitignored.
"""
import argparse
import hashlib
import json
from collections import Counter
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from data_pipeline.multimodal import read_summary,read_tags
from experiments.report import table

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--summary",type=Path,default=Path("data/raw/msd/msd_summary_file.h5"))
    p.add_argument("--tags",type=Path,default=Path("data/raw/lastfm/lastfm_tags.db"))
    args=p.parse_args()
    strict_path=Path("data/processed/msd_exact_catalog.csv")
    for path in (strict_path,args.summary,args.tags):
        if not path.is_file():raise FileNotFoundError(path)
    out=Path("experiments/results/multimodal_training");out.mkdir(parents=True,exist_ok=True)
    strict=pd.read_csv(strict_path,dtype={"song_id":str,"track_id":str,"artist_id":str})
    if strict.song_id.duplicated().any() or strict.track_id.duplicated().any():
        raise ValueError("Strict catalog must have unique song and track IDs")
    if strict[["song_id","track_id"]].isna().any().any():raise ValueError("Missing strict IDs")
    tracks=dict(zip(strict.track_id,strict.song_id))
    print("Inspect HDF5 descriptors and identity agreement",flush=True)
    audio,fields,audit_h5,schema_h5=read_summary(args.summary,tracks)
    print("Inspect Last.fm schema, links and coverage",flush=True)
    tags,audit_tags,schema_tags=read_tags(args.tags,set(tracks))
    print("Construct full behavioral catalog; preserve unjoined identities",flush=True)
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    n=len(c.songs)
    if set(strict.song_id)-set(c.songs):raise ValueError("Strict catalog contains IDs outside the training catalog")
    graph=c.edges
    degree=np.diff(graph.indptr)+np.diff(graph.tocsc().indptr)
    catalog=pd.DataFrame({"song_id":c.songs,"behavior_rank":np.arange(1,n+1),
                          "playlist_count":c.popularity.astype(int),"fallback_artist":c.artists,
                          "fallback_text":c.documents,"transition_degree":degree})
    catalog=catalog.merge(strict.drop(columns=["training_playlist_count","training_position_count"],errors="ignore"),
                          on="song_id",how="left",validate="one_to_one")
    catalog["strict_metadata"]=catalog.track_id.notna()
    catalog["hdf5_matched"]=catalog.track_id.isin(audio)
    for f in fields:catalog["msd_"+f]=catalog.track_id.map({t:v.get(f) for t,v in audio.items()})
    catalog["tag_count"]=catalog.track_id.map({t:len(v) for t,v in tags.items()}).fillna(0).astype(int)
    catalog["tags_json"]=catalog.track_id.map({t:json.dumps(v,ensure_ascii=False,sort_keys=True) for t,v in tags.items()}).fillna("{}")
    catalog["has_tags"]=catalog.tag_count>0
    catalog["has_tempo"]=catalog["msd_tempo"].notna() if "msd_tempo" in catalog else False
    catalog["has_key_mode"]=catalog["msd_key"].notna()&catalog["msd_mode"].notna() if {"msd_key","msd_mode"}.issubset(catalog.columns) else False
    catalog["has_core_acoustic"]=catalog.has_tempo&catalog.has_key_mode
    # Independent duration source consistency, not proof of sound quality.
    if "msd_duration" in catalog:
        dif=(catalog["duration"]-catalog["msd_duration"]).abs().dropna()
        audit_h5["duration_pairs"]=len(dif)
        audit_h5["duration_difference_gt_1s"]=int((dif>1).sum())
    catalog.to_csv("data/processed/multimodal_catalog_v1.csv",index=False)
    stats=[]
    for f in fields:
        series=catalog["msd_"+f].dropna()
        stats.append({"field":f,"valid":len(series),"coverage_full":len(series)/n,
                      "coverage_strict":len(series)/max(1,len(strict)),
                      "distinct_values":series.nunique(),"min":series.min(),"p01":series.quantile(.01),
                      "median":series.median(),"p99":series.quantile(.99),"max":series.max()})
    feature=pd.DataFrame(stats);feature.to_csv(out/"audio_coverage.csv",index=False)
    def group_row(label,g):
        return {"group":label,"songs":len(g),"strict_metadata":g.strict_metadata.mean(),
                "hdf5_match":g.hdf5_matched.mean(),"tag_coverage":g.has_tags.mean(),
                "tempo_coverage":g.has_tempo.mean(),"core_acoustic_coverage":g.has_core_acoustic.mean(),
                "median_tags_if_present":g.loc[g.has_tags,"tag_count"].median()}
    groups=[group_row("all",catalog),group_row("graph_isolated",catalog[catalog.transition_degree==0]),
            group_row("graph_connected",catalog[catalog.transition_degree>0])]
    for lo,hi in zip([0,2500,10000,25000,50000],[2500,10000,25000,50000,n]):
        if hi>lo:groups.append(group_row(f"rank_{lo+1}-{hi}",catalog.iloc[lo:hi]))
    coverage=pd.DataFrame(groups);coverage.to_csv(out/"coverage_by_group.csv",index=False)
    target_counts=Counter()
    for _,b,t,_ in c.validation:
        for idx in (b,t):
            target_counts["positions"]+=1
            if idx<0:continue
            row=catalog.iloc[idx]
            for k in ("strict_metadata","has_tags","has_tempo","has_core_acoustic"):
                target_counts[k]+=bool(row[k])
    (out/"audit.json").write_text(json.dumps({"hdf5":audit_h5,"lastfm":audit_tags,
       "validation_hidden_positions":dict(target_counts),"full_behavior_catalog":n,
       "strict_metadata_count":len(strict),"hdf5_schema":schema_h5,"lastfm_schema":schema_tags},indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(9,5));d=feature.sort_values("coverage_full")
    bars=ax.barh(d.field,d.coverage_full*100);ax.bar_label(bars,fmt="%.1f",padding=3,fontsize=8)
    ax.set(xlim=(0,115),xlabel="Valid / full catalog (%)",title="Audio descriptor coverage");fig.tight_layout();fig.savefig(out/"audio_coverage.png",dpi=160);plt.close(fig)
    d=coverage[coverage.group.str.startswith("rank_")]
    fig,ax=plt.subplots(figsize=(9,5))
    for name in ("strict_metadata","tag_coverage","core_acoustic_coverage"):
        ax.plot(d.group,d[name]*100,marker="o",label=name)
    ax.set(ylabel="Coverage (%)",title="Feature availability across training popularity ranks");ax.tick_params(axis="x",rotation=25);ax.legend();fig.tight_layout();fig.savefig(out/"coverage_by_rank.png",dpi=160);plt.close(fig)
    lines=["# Multi-modal catalog — source and feature audit","Rayyan Pasha · retrospective metadata, training behavior catalog","",
           f"All {n:,} training songs retained; {len(strict):,} have strict MSD metadata. Missing features remain null or explicit empty tag sets.",
           "## Source validation",table(pd.DataFrame(audit_h5.items(),columns=["HDF5 check","count"])),
           table(pd.DataFrame(audit_tags.items(),columns=["Last.fm check","count"])),
           "## Acoustic feature coverage",table(feature),"![Audio coverage](audio_coverage.png)",
           "Range checks are sanity checks, not proof of valid acoustic measurements. Zero energy/danceability is conservatively unavailable pending provenance. No imputation, no inferred genre or tempo. Tempo, key and mode are descriptors, not audio embeddings.",
           "## Metadata coverage by graph connectivity and popularity",table(coverage),"![Coverage across ranks](coverage_by_rank.png)",
           f"Hidden validation position support: {dict(target_counts)}. Unseen songs remain outside training catalog.",
           "## Decision gate","Compare actual coverage before choosing retrieval features. Treat tags as noisy user-generated retrospective text; do not use current popularity as historical ground truth. Validate unusual durations/tempo and confidence distributions before adopting features. No models trained and no cloud resources created."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "aotm_sha256":file_hash(archive),"strict_catalog_sha256":file_hash(strict_path),
        "hdf5_sha256":file_hash(args.summary),"lastfm_sha256":file_hash(args.tags),
        "local_catalog_sha256":file_hash(Path("data/processed/multimodal_catalog_v1.csv")),
        "scope":"training behavioral catalog, retrospective supplementary sources; validation support diagnostic"},indent=2)+"\n")
    print(coverage.to_string(index=False));print(feature.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
