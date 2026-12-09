"""Conservative exact-ID metadata join and aggregate identity diagnostics."""
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

def canonical_name(value):
    # No punctuation removal, edit distance, or guessing recordings.
    return " ".join(unicodedata.normalize("NFKC",str(value or "")).casefold().split())

def name_key(artist,title):
    return canonical_name(artist),canonical_name(title)

def read_mapping(path, wanted):
    """Read unique_tracks.txt as track<SEP>song<SEP>artist<SEP>title."""
    counts=Counter()
    ids=defaultdict(set)
    with open(path,"rb") as f:
        for line in f:
            counts["rows"]+=1
            try:
                parts=line.decode("utf-8").rstrip("\r\n").split("<SEP>",3)
            except UnicodeDecodeError:
                counts["invalid_utf8"]+=1
                continue
            if len(parts)!=4 or not all(parts[:2]):
                counts["malformed"]+=1
                continue
            track,song,artist,title=parts
            if song in wanted:ids[song].add(track)
    return ids,counts

def read_catalog(path, wanted, names):
    """Scan source SQLite read-only; keep only relevant IDs and exact name keys."""
    if not Path(path).is_file():raise FileNotFoundError(path)
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    db=sqlite3.connect(uri,uri=True)
    try:
        db.row_factory=sqlite3.Row
        columns=("track_id","song_id","artist_id","artist_name","title","release",
                 "duration","year","artist_familiarity","artist_hotttnesss")
        data=defaultdict(list);by_name=defaultdict(set);counts=Counter()
        for row in db.execute("SELECT "+",".join(columns)+" FROM songs"):
            counts["rows"]+=1
            song=row["song_id"]
            key=name_key(row["artist_name"],row["title"])
            if song in wanted:data[song].append(dict(row))
            if song and key in names:by_name[key].add(song)
        return data,by_name,counts
    finally:db.close()

def resolve(song,rows,mapping):
    """Strict one-to-one agreement; quarantine ambiguous or inconsistent IDs."""
    tracks={row["track_id"] for row in rows}
    mapped=set(mapping)
    if not tracks:return "missing_in_db",None
    if not mapped:return "missing_in_mapping",None
    if tracks!=mapped:return "source_disagreement",None
    if len(tracks)!=1:return "one_to_many",None
    return "exact_agreement",rows[0]
