"""Metadata audit: train-derived AOTM IDs, independent MSD source checks.

Writes aggregate evidence to experiments/results and a local-only strict catalog.
No name-based recovery is applied to playlists. Metadata is retrospective.
"""
import argparse
import json
import math
import subprocess
from collections import Counter
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,playlists,file_hash
from data_pipeline.msd_metadata import name_key,read_mapping,read_catalog,resolve
from experiments.report import table

def present(field,value):
    if value is None:return False
    if isinstance(value,str):return bool(value.strip())
    if isinstance(value,(float,int)):
        if not math.isfinite(value):return False
        if field in ("year","duration"):return value>0
        if field in ("artist_familiarity","artist_hotttnesss"):return 0<=value<=1
    return True

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--metadata",type=Path,default=Path("data/raw/msd/track_metadata.db"))
    p.add_argument("--mapping",type=Path,default=Path("data/raw/msd/unique_tracks.txt"))
    args=p.parse_args()
    for f in (args.metadata,args.mapping):
        if not f.is_file():raise FileNotFoundError(f)
    archive=get_archive()
    out=Path("experiments/results/metadata_join_training");out.mkdir(parents=True,exist_ok=True)
    local=Path("data/processed");local.mkdir(parents=True,exist_ok=True)
    dates=sorted(p["timestamp"] for p in playlists(archive) if p.get("timestamp"))
    cutoff=dates[int(.7*len(dates))]
    frequency=Counter();matched=Counter();unmatched=Counter();positions=Counter()
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=cutoff:continue
        seen=set()
        for (artist,title),song in p["playlist"]:
            key=name_key(artist,title)
            if song:
                positions[song]+=1;seen.add(song)
                if all(key):matched[(song,key)]+=1
            elif all(key):unmatched[key]+=1
            else:unmatched[("", "")]+=1
        frequency.update(seen)
    wanted=set(positions);keys={key for _,key in matched}|{k for k in unmatched if all(k)}
    print("Training IDs",len(wanted),"scanning mapping",flush=True)
    mapping,mcounts=read_mapping(args.mapping,wanted)
    print("Scanning metadata database",flush=True)
    rows,names,dbcounts=read_catalog(args.metadata,wanted,keys)
    statuses=Counter();weighted=Counter();catalog=[]
    for song in sorted(wanted):
        status,row=resolve(song,rows.get(song,[]),mapping.get(song,set()))
        statuses[status]+=1;weighted[status]+=positions[song]
        if row is not None:catalog.append({**row,"training_playlist_count":frequency[song],"training_position_count":positions[song],"join_status":status})
    frame=pd.DataFrame(catalog)
    if frame.empty:raise RuntimeError("No exact ID agreements: inspect source files")
    frame.to_csv(local/"msd_exact_catalog.csv",index=False)
    fields=[{"field":col,"present":sum(present(col,v) for v in frame[col]),"rows":len(frame)} for col in frame.columns if col not in ("training_playlist_count","training_position_count","join_status")]
    quality=pd.DataFrame(fields);quality["coverage"]=quality.present/quality.rows
    quality.to_csv(out/"field_coverage.csv",index=False)
    join=pd.DataFrame([{"status":status,"distinct_song_ids":count,"training_positions":weighted[status]} for status,count in sorted(statuses.items())])
    join.to_csv(out/"join_coverage.csv",index=False)
    # Exact name probe: mask known IDs only as a diagnostic; not independent ground truth.
    probe=Counter();recovery=Counter()
    for (song,key),count in matched.items():
        options=names.get(key,set())
        probe["known_name_positions"]+=count
        if len(options)==1:
            probe["unique_name_match"]+=count
            if song in options:probe["agrees_with_existing_id"]+=count
        elif options:probe["ambiguous"]+=count
        else:probe["no_match"]+=count
    for key,count in unmatched.items():
        options=names.get(key,set())
        recovery["unmatched_positions"]+=count
        recovery["unique_candidate" if len(options)==1 else "ambiguous" if options else "no_match"]+=count
    summary={"training_cutoff":cutoff,"training_song_ids":len(wanted),"training_matched_positions":sum(positions.values()),"mapping_scan":dict(mcounts),"metadata_scan":dict(dbcounts),"exact_name_probe":dict(probe),"unmatched_name_candidates":dict(recovery),"note":"Name agreement is a diagnostic, not proof of recording identity. No unmatched track was repaired."}
    (out/"audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));bars=ax.barh(join.status,join.distinct_song_ids);ax.bar_label(bars,fmt="%d",padding=3);ax.margins(x=.2);ax.set(xlabel="Distinct training song IDs",title="MSD exact identity join audit");fig.tight_layout();fig.savefig(out/"join_coverage.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5));bars=ax.barh(quality.field,quality.coverage*100);ax.bar_label(bars,fmt="%.1f",padding=2,fontsize=8);ax.set(xlim=(0,115),xlabel="Present / valid fields (%)",title="Exact-joined catalog metadata coverage");fig.tight_layout();fig.savefig(out/"feature_coverage.png",dpi=160);plt.close(fig)
    precision=probe["agrees_with_existing_id"]/max(1,probe["unique_name_match"])
    lines=["# Metadata integration — exact ID audit","Rayyan Pasha · training identifiers; retrospective MSD metadata","",
           "## Research question","How much reliable metadata can we add without guessing track identities?",
           f"Training IDs: {len(wanted):,}; exact agreements: {len(frame):,}.",
           table(join),"![Join coverage](join_coverage.png)","",
           "## Metadata feature quality",table(quality),"![Field coverage](feature_coverage.png)",
           "Year zero and nonpositive duration treated as unavailable; familiarity/hotttnesss checked against [0,1]. Valid range does not guarantee measurement quality. The SQLite source does not contain tempo or other acoustic features besides duration.","",
           "## Name matching diagnostic",table(pd.DataFrame(probe.items(),columns=["check","positions"])),
           f"Unique-name matches agree with existing IDs on {precision:.2%} of the uniquely matched known positions (if any). Existing AOTM IDs are not independently verified ground truth.",
           table(pd.DataFrame(recovery.items(),columns=["check","positions"])),
           "Do not adopt unmatched candidates automatically: same-title recordings, covers, remasters and alias collisions are possible. No sequences were modified.","",
           "## Next decision","Join Last.fm and HDF5 via verified track IDs, inspect coverage, then compare metadata-enhanced retrieval against unchanged baseline using identical cohorts. Source metadata was collected retrospectively; strict historical availability is not established. Exclude popularity/familiarity features from temporal causal claims."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"aotm_sha256":file_hash(archive),"msd_metadata_sha256":file_hash(args.metadata),"msd_mapping_sha256":file_hash(args.mapping),"scope":"aggregate audit; training IDs only; no name rescue"},indent=2)+"\n")
    print(join.to_string(index=False));print(quality.to_string(index=False));print(json.dumps(summary,indent=2));print("SUCCESS:",out,flush=True)

if __name__=="__main__":main()
