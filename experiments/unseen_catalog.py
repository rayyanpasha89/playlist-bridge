"""T16j: independent full-MSD candidate universe, genuine unseen identity audit only."""
import csv
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from data_pipeline.multimodal import read_tags
from experiments.report import table

def original_raw_panel(archive,c):
    seen=set();records=[];idx={s:i for i,s in enumerate(c.songs)}
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["test_start"]:continue
        if ts<c.summary["validation_start"]:
            for seg in p["filtered_lists"]:seen.update(windows(seg))
        else:records.append((ts,p["mix_id"],p["filtered_lists"]))
    rng=np.random.default_rng(42);cases=[]
    for _,_,segs in sorted(records):
        eligible=[]
        for seg in segs:
            for w in windows(seg):
                if w in seen:continue
                seen.add(w)
                if 0<=idx.get(w[0],-1)<2500 and 0<=idx.get(w[3],-1)<2500:eligible.append(w)
        if eligible:cases.append(eligible[rng.integers(len(eligible))])
    panel=[cases[i] for i in rng.permutation(len(cases))[:450]]
    enc=[tuple(idx.get(s,-1) for s in w) for w in panel]
    if enc!=c.validation:raise ValueError("Original raw panel replay mismatch")
    return panel

def build_catalog(dbpath,mapping,training,out):
    """Disk-backed SQLite intermediate; strict singleton song->track agreement.
    Build universe without reading any validation targets.
    """
    db=sqlite3.connect(str(out/"identity_work.sqlite"))
    counts=Counter()
    try:
        db.execute("DROP TABLE IF EXISTS mapping")
        db.execute("CREATE TABLE mapping(song TEXT NOT NULL,track TEXT NOT NULL)")
        buf=[]
        with mapping.open("rb") as f:
            for line in f:
                counts["mapping_rows"]+=1
                try:parts=line.decode("utf-8").rstrip("\r\n").split("<SEP>",3)
                except UnicodeDecodeError:counts["invalid_utf8"]+=1;continue
                if len(parts)!=4 or not all(parts[:2]):counts["malformed"]+=1;continue
                buf.append((parts[1],parts[0]))
                if len(buf)>=50000:db.executemany("INSERT INTO mapping VALUES (?,?)",buf);buf.clear()
            if buf:db.executemany("INSERT INTO mapping VALUES (?,?)",buf)
        db.commit();db.execute("CREATE INDEX mapping_song ON mapping(song)")
        db.execute("ATTACH DATABASE ? AS source",(dbpath.resolve().as_uri()+"?mode=ro",))
        # Singleton distinct track ID in both sources; same rule as resolve().
        db.execute("DROP TABLE IF EXISTS strict")
        db.execute("""CREATE TABLE strict AS
          WITH m AS (SELECT song, min(track) track FROM mapping GROUP BY song HAVING count(DISTINCT track)=1),
          s AS (SELECT song_id,min(track_id) track FROM source.songs WHERE song_id IS NOT NULL AND song_id!='' AND track_id IS NOT NULL AND track_id!='' GROUP BY song_id HAVING count(DISTINCT track_id)=1)
          SELECT s.song_id,s.track AS track_id FROM s JOIN m ON m.song=s.song_id AND m.track=s.track""")
        db.execute("CREATE UNIQUE INDEX strict_song ON strict(song_id)")
        db.execute("CREATE TEMP TABLE training(song TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO training VALUES (?)",((s,) for s in training))
        counts["strict_metadata_song_ids"]=db.execute("SELECT count(*) FROM strict").fetchone()[0]
        counts["strict_training_song_ids"]=db.execute("SELECT count(*) FROM strict s JOIN training t ON t.song=s.song_id").fetchone()[0]
        counts["metadata_only_song_ids"]=db.execute("SELECT count(*) FROM strict s LEFT JOIN training t ON t.song=s.song_id WHERE t.song IS NULL").fetchone()[0]
        # ID/track-only snapshot for future retrieval; no names or raw playlists.
        path=out/"metadata_only_ids.csv"
        with path.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f);w.writerow(["song_id","track_id"])
            w.writerows(db.execute("SELECT s.song_id,s.track_id FROM strict s LEFT JOIN training t ON t.song=s.song_id WHERE t.song IS NULL ORDER BY s.song_id"))
        db.commit()
        return dict(counts),path
    finally:db.close()

def main():
    out=Path("data/processed/unseen_catalog_v1");out.mkdir(parents=True,exist_ok=True)
    report=Path("experiments/results/unseen_catalog_v1");report.mkdir(parents=True,exist_ok=True)
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    db=Path("data/raw/msd/track_metadata.db");mapping=Path("data/raw/msd/unique_tracks.txt");tagdb=Path("data/raw/lastfm/lastfm_tags.db")
    previous=json.loads(Path("experiments/results/metadata_join_training/run_metadata.json").read_text())
    if file_hash(db)!=previous["msd_metadata_sha256"] or file_hash(mapping)!=previous["msd_mapping_sha256"]:raise ValueError("Metadata source changed")
    mm=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    if file_hash(tagdb)!=mm["lastfm_sha256"]:raise ValueError("Tag source changed")
    print("Build independent full metadata universe",flush=True)
    counts,path=build_catalog(db,mapping,c.songs,out)
    if counts["strict_training_song_ids"]!=84758:raise ValueError("Training strict identity replay mismatch")
    # Only now reconstruct development target identities to audit eligibility.
    panel=original_raw_panel(archive,c);training=set(c.songs)
    unseen=Counter(s for w in panel for s in w[1:3] if s not in training)
    con=sqlite3.connect(str(out/"identity_work.sqlite"))
    try:
        matched={}
        for s in unseen:
            row=con.execute("SELECT track_id FROM strict WHERE song_id=?",(s,)).fetchone()
            if row:matched[s]=row[0]
    finally:con.close()
    tags,_,_=read_tags(tagdb,set(matched.values()))
    tag_supported={s for s,t in matched.items() if t in tags and tags[t]}
    counts.update({"training_catalog":len(training),"expanded_catalog":len(training)+counts["metadata_only_song_ids"],
      "development_queries":len(panel),"hidden_positions":2*len(panel),
      "unseen_positions":sum(unseen.values()),"distinct_unseen_targets":len(unseen),
      "unseen_positions_strict_metadata":sum(unseen[s] for s in matched),
      "unseen_positions_positive_tags":sum(unseen[s] for s in tag_supported),
      "distinct_unseen_strict_metadata":len(matched),"distinct_unseen_positive_tags":len(tag_supported)})
    rows=[]
    for name,eligible in (("behavioral",training),("expanded_strict",training|set(matched)),("expanded_positive_tag_target_support",training|tag_supported)):
        pos=sum(s in eligible for w in panel for s in w[1:3]);joint=sum(w[1] in eligible and w[2] in eligible for w in panel)
        rows.append({"eligibility":name,"positions":pos,"total_positions":2*len(panel),"position_fraction":pos/(2*len(panel)),
                     "both_available":joint,"queries":len(panel),"joint_fraction":joint/len(panel)})
    m=pd.DataFrame(rows);m.to_csv(report/"availability.csv",index=False)
    (report/"diagnostics.json").write_text(json.dumps(counts,indent=2)+"\n")
    meta={"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"aotm_sha256":file_hash(archive),
          "msd_metadata_sha256":previous["msd_metadata_sha256"],"msd_mapping_sha256":previous["msd_mapping_sha256"],
          "lastfm_sha256":mm["lastfm_sha256"],"metadata_only_catalog_sha256":file_hash(path),
          "original_panel_sha256":hashlib.sha256(json.dumps(c.validation).encode()).hexdigest(),
          "scope":"independent retrospective metadata universe; original development eligibility audit only"}
    (report/"run_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
    lines=["# T16j — Genuine unseen-item catalog audit","Rayyan Pasha · original development cohort only",
           "## Independent universe",table(pd.DataFrame(counts.items(),columns=["check","count"])),
           "## Availability ceilings",table(m),
           "Full metadata source singleton track-ID agreement, independent of validation targets. Original behavioral universe retained; metadata-only ID catalog stored privately. Original raw panel replay exactly matches encoded panel. Only after catalog construction were original unseen target identities inspected for strict agreement and positive tags.",
           "The positive-tag row is a target-support diagnostic, not a proposed retrieval universe or measured recall. No candidate admission based on targets, no model scoring, no name repair. Tags not yet filtered against training vocabulary for unseen tracks; positive tags do not guarantee useful overlap. Metadata is retrospective and historical availability unproven. Full expanded retrieval and calibration pending. No new cohort/test scoring or AWS."]
    (report/"REPORT.md").write_text("\n".join(lines)+"\n")
    print(m.to_string(index=False));print(json.dumps(counts,indent=2));print("SUCCESS:",report,flush=True)
if __name__=="__main__":main()
