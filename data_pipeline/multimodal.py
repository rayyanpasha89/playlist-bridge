"""Exact track-ID joins for MSD summary and Last.fm. No network, no fuzzy joins."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import sqlite3
import numpy as np

AUDIO_FIELDS=("tempo","loudness","key","mode","time_signature","key_confidence",
              "mode_confidence","time_signature_confidence","duration","danceability","energy")
INTEGER_FIELDS={"key","mode","time_signature"}

def as_text(value):
    if isinstance(value,(bytes,np.bytes_)):
        return value.decode("utf-8",errors="strict").rstrip("\x00")
    return str(value)

def clean_audio(field,value):
    """Range sanity only. Zero energy/danceability treated as unavailable pending source validation."""
    try:v=float(value)
    except (TypeError,ValueError):return None
    if not math.isfinite(v):return None
    if field in ("tempo","duration","time_signature") and v<=0:return None
    if field=="key" and (v not in range(12)):return None
    if field=="mode" and v not in (0,1):return None
    if field=="time_signature" and not v.is_integer():return None
    if field.endswith("_confidence") and not 0<=v<=1:return None
    if field in ("energy","danceability") and not 0<v<=1:return None
    return int(v) if field in INTEGER_FIELDS else v

def read_summary(path,track_to_song,chunk=32768):
    import h5py
    values={};seen=set();ambiguous=set();counts=Counter();schema={}
    with h5py.File(path,"r") as f:
        def visit(name,obj):
            if isinstance(obj,h5py.Dataset):
                schema[name]={"shape":list(obj.shape),"dtype":str(obj.dtype)}
        f.visititems(visit)
        if "analysis/songs" not in f:raise ValueError("HDF5 missing analysis/songs; inspect actual schema")
        a=f["analysis/songs"];fields=set(a.dtype.names or ())
        if "track_id" not in fields:raise ValueError("HDF5 analysis/songs missing track_id")
        selected=[field for field in AUDIO_FIELDS if field in fields]
        if not selected:raise ValueError("No recognized acoustic descriptors in summary")
        # MSD summary tables are row-aligned; confirm song ID from paired metadata rows.
        if "metadata/songs" not in f:raise ValueError("HDF5 missing metadata/songs")
        m=f["metadata/songs"]
        if "song_id" not in (m.dtype.names or ()) or len(m)!=len(a):
            raise ValueError("Cannot cross-check HDF5 track and song identity")
        counts["source_rows"]=len(a)
        for start in range(0,len(a),chunk):
            stop=min(start+chunk,len(a))
            ar=a.fields(["track_id",*selected])[start:stop]
            mr=m.fields(["song_id"])[start:stop]
            for row,meta in zip(ar,mr):
                tid=as_text(row["track_id"])
                if tid not in track_to_song:continue
                counts["target_rows"]+=1
                if tid in seen:ambiguous.add(tid)
                seen.add(tid)
                if as_text(meta["song_id"])!=track_to_song[tid]:
                    counts["song_id_disagreement_rows"]+=1;ambiguous.add(tid);continue
                values[tid]={field:clean_audio(field,row[field]) for field in selected}
        for tid in ambiguous:values.pop(tid,None)
        counts["quarantined_track_ids"]=len(ambiguous)
        counts["accepted_track_ids"]=len(values)
    return values,selected,dict(counts),schema

def read_tags(path,track_ids):
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    counts=Counter();result=defaultdict(dict);schema={}
    try:
        check=db.execute("PRAGMA quick_check").fetchall()
        if check!=[("ok",)]:raise ValueError("Last.fm database integrity check failed")
        for table in ("tids","tags","tid_tag"):
            schema[table]=[list(r) for r in db.execute(f"PRAGMA table_info({table})")]
        required={"tids":{"tid"},"tags":{"tag"},"tid_tag":{"tid","tag","val"}}
        for table,fields in required.items():
            if not fields.issubset({r[1] for r in schema[table]}):
                raise ValueError(f"Unexpected Last.fm schema for {table}: {schema[table]}")
        # Official compact database uses one-based SQLite rowids for tid/tag links.
        sample=db.execute("SELECT typeof(tid),typeof(tag) FROM tid_tag LIMIT 1").fetchone()
        if sample!=("integer","integer"):raise ValueError("Unexpected Last.fm link key types")
        # Temporary table only, source remains read-only.
        db.execute("CREATE TEMP TABLE wanted(tid TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO wanted VALUES (?)",((t,) for t in sorted(track_ids)))
        counts["source_track_rows"]=db.execute("SELECT count(*) FROM tids").fetchone()[0]
        counts["source_tag_rows"]=db.execute("SELECT count(*) FROM tags").fetchone()[0]
        counts["source_associations"]=db.execute("SELECT count(*) FROM tid_tag").fetchone()[0]
        # Reject incorrect rowid interpretation before joining.
        orphan=db.execute("""SELECT count(*) FROM tid_tag AS x
              LEFT JOIN tids AS t ON t.rowid=x.tid LEFT JOIN tags AS g ON g.rowid=x.tag
              WHERE t.rowid IS NULL OR g.rowid IS NULL""").fetchone()[0]
        counts["orphan_associations"]=orphan
        if orphan:raise ValueError(f"Last.fm link rows fail rowid integrity: {orphan}")
        counts["target_tracks_in_tids"]=db.execute("SELECT count(DISTINCT t.tid) FROM tids t JOIN wanted w ON w.tid=t.tid").fetchone()[0]
        for tid,tag,weight in db.execute("""SELECT t.tid,g.tag,x.val
                FROM tid_tag x JOIN tids t ON t.rowid=x.tid
                JOIN tags g ON g.rowid=x.tag JOIN wanted w ON w.tid=t.tid"""):
            counts["target_associations"]+=1
            label=" ".join(str(tag or "").casefold().split())
            try:v=float(weight)
            except (ValueError,TypeError):counts["invalid_associations"]+=1;continue
            if not label or not math.isfinite(v) or v<=0:
                counts["invalid_associations"]+=1;continue
            result[tid][label]=max(v,result[tid].get(label,0.))
        counts["tracks_with_positive_tags"]=len(result)
        counts["normalized_positive_associations"]=sum(len(v) for v in result.values())
        return dict(result),dict(counts),schema
    finally:db.close()
