"""Training-only AOTM ingestion and deterministic chronological evaluation panels."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from urllib.request import urlretrieve
import gzip
import hashlib
import os

import ijson
import numpy as np
from scipy.sparse import coo_matrix

SOURCE = "https://brianmcfee.net/data/aotm2011_playlists.json.gz"
EXPECTED_SHA = "bafd7329784201d874be6b4f440d832b243d011dc6f1d51f99a78b7465e4c83b"

def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def get_archive():
    path = Path(os.environ.get("AOTM_ARCHIVE", "data/raw/aotm2011_playlists.json.gz"))
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".part")
        urlretrieve(SOURCE, temp)
        if file_hash(temp) != EXPECTED_SHA:
            raise ValueError("Downloaded archive checksum differs from original pilot.")
        temp.replace(path)
    if file_hash(path) != EXPECTED_SHA:
        raise ValueError("Archive checksum differs from original pilot; verify source.")
    return path

def playlists(path):
    with gzip.open(path, "rb") as stream:
        yield from ijson.items(stream, "item")

def windows(segment):
    return (w for w in zip(segment, segment[1:], segment[2:], segment[3:])
            if None not in w and len(set(w)) == 4)

def make_panel(records, seen, index, limit, seed, endpoint_index=None):
    endpoints = index if endpoint_index is None else endpoint_index
    rng = np.random.default_rng(seed)
    cases = []
    for _, _, segments in sorted(records):
        eligible = []
        for segment in segments:
            for w in windows(segment):
                if w in seen:
                    continue
                seen.add(w)
                if w[0] in endpoints and w[3] in endpoints:
                    eligible.append(tuple(index.get(s, -1) for s in w))
        if eligible:
            cases.append(eligible[rng.integers(len(eligible))])
    indices = rng.permutation(len(cases))[:limit]
    return [cases[i] for i in indices], len(cases)

@dataclass
class Corpus:
    songs: list
    artists: list
    documents: list
    popularity: np.ndarray
    interactions: object
    edges: object
    skips: object
    validation: list
    summary: dict

def load_corpus(path, catalog_size=2500, validation_size=450, seed=42, endpoint_catalog_size=None, cutoffs=None):
    dates = sorted((p["timestamp"], p["mix_id"]) for p in playlists(path) if p.get("timestamp"))
    if len(dates) < 10:
        raise ValueError("Not enough timestamped playlists")
    val_start, test_start = (dates[int(.7*len(dates))][0], dates[int(.85*len(dates))][0]) if cutoffs is None else cutoffs
    if not val_start < test_start:raise ValueError("Invalid chronological cutoffs")
    freq, counts, transitions, skips = Counter(), Counter(), Counter(), Counter()
    labels, lengths = defaultdict(Counter), Counter()
    splits, missing, repeated = Counter(), Counter(), Counter()
    seen, later = set(), []
    valid_window_count = 0
    for p in playlists(path):
        timestamp = p.get("timestamp")
        if not timestamp:
            missing["missing_timestamp"] += 1
            continue
        segments = p["filtered_lists"]
        split = "train" if timestamp < val_start else ("validation" if timestamp < test_start else "test")
        splits[split] += 1
        if split != "train":
            if split == "validation":
                later.append((timestamp, p["mix_id"], segments))
            continue
        lengths[len(p["playlist"])] += 1
        member = (p.get("user") or {}).get("name")
        for s in set(chain.from_iterable(segments)):
            if s is not None:
                freq[s] += 1
                if member:
                    counts[member,s] += 1
        for (artist,title), s in p["playlist"]:
            missing["raw_positions"] += 1
            if not s:
                missing["unmatched_positions"] += 1
            elif artist and title:
                labels[s][(artist.strip().casefold(),title.strip().casefold())] += 1
        for segment in segments:
            transitions.update(zip(segment,segment[1:]))
            skips.update(zip(segment,segment[2:]))
            for w in windows(segment):
                valid_window_count += 1
                if w in seen:
                    repeated["train_duplicate_windows"] += 1
                seen.add(w)
    songs = sorted(freq,key=lambda s:(-freq[s],s))[:catalog_size]
    index = {s:i for i,s in enumerate(songs)}
    n = len(songs)
    names = [labels[s].most_common(1)[0][0] if labels[s] else ("","") for s in songs]
    artists = [a or "unknown" for a,_ in names]
    documents = [f"{a} {t}".strip() or "unknown" for a,t in names]
    rows = [(u,index[s],c) for (u,s),c in counts.items() if s in index]
    members = {u:i for i,u in enumerate(sorted({u for u,_,_ in rows}))}
    R = coo_matrix(([v for _,_,v in rows],([members[u] for u,_,_ in rows],[i for _,i,_ in rows])),
                   shape=(len(members),n),dtype=np.float32).tocsr()
    def matrix(counter):
        entries = [(index[a],index[b],v) for (a,b),v in counter.items() if a in index and b in index]
        return coo_matrix(([v for _,_,v in entries],([a for a,_,_ in entries],[b for _,b,_ in entries])),
                          shape=(n,n),dtype=np.float32).tocsr()
    E, S = matrix(transitions), matrix(skips)
    endpoint_index = None if endpoint_catalog_size is None else {s:i for i,s in enumerate(songs[:endpoint_catalog_size])}
    validation, eligible = make_panel(later,seen,index,validation_size,seed,endpoint_index)
    pop = np.array([freq[s] for s in songs],dtype=np.float64)
    summary = {"split_counts":dict(splits),"validation_start":val_start,"test_start":test_start,
               "catalog_size":n,"full_training_catalog":len(freq),"curators":len(members),
               "interaction_nnz":R.nnz,"density":R.nnz/(max(1,len(members)*n)),
               "missing":dict(missing),"duplicate_windows":dict(repeated),
               "train_valid_windows":valid_window_count,"train_playlist_lengths":dict(lengths),
               "validation_queries":len(validation),"validation_eligible_playlists":eligible,
               "hidden_catalog_fraction":float(np.mean([s>=0 for _,b,c,_ in validation for s in (b,c)])) if validation else None,
               "directed_edges":E.nnz,"skip_edges":S.nnz,
               "tracks_missing_metadata":sum(not a or not t for a,t in names)}
    return Corpus(songs,artists,documents,pop,R,E,S,validation,summary)
