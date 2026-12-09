"""Local Neptune Gremlin CSV snapshot. Never uploads or contacts AWS."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import numpy as np

def track_id(i):return f"pb1:t:{int(i):06d}"
def curator_id(i):return f"pb1:u:{int(i):06d}"
def artist_id(s):return "pb1:a:"+hashlib.sha256(str(s).encode()).hexdigest()
def tag_id(s):return "pb1:g:"+hashlib.sha256(str(s).encode()).hexdigest()

def write_csv(path,header,rows):
    count=0
    with open(path,"w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(header)
        for row in rows:w.writerow(row);count+=1
    return count

def write_edges(path,label,rows,typ="Int"):
    return write_csv(path,["~id","~from","~to","~label",f"weight:{typ}"],
        ((f"pb1:e:{label}:{i}",a,b,label,w) for i,(a,b,w) in enumerate(rows)))

def validate(directory):
    """Check ID uniqueness, edge endpoints, label and numeric weight; stream edges."""
    vertices={};counts=Counter()
    for p in sorted(directory.glob("v_*.csv")):
        with p.open(encoding="utf-8",newline="") as f:
            for r in csv.DictReader(f):
                key=r["~id"];label=r["~label"]
                if not key or key in vertices:raise ValueError("Duplicate or empty vertex ID")
                vertices[key]=label;counts[label]+=1
    allowed={"NEXT_TRACK":("Track","Track"),"SKIP_TRACK":("Track","Track"),
             "SELECTED":("Curator","Track"),"PERFORMED_BY":("Track","Artist"),"HAS_TAG":("Track","Tag")}
    edges=Counter()
    for p in sorted(directory.glob("e_*.csv")):
        with p.open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            weight=[x for x in reader.fieldnames if x.startswith("weight:")]
            if len(weight)!=1:raise ValueError("Missing weight column")
            label_file=p.stem.removeprefix("e_")
            for i,r in enumerate(reader):
                label=r["~label"]
                if label!=label_file or r["~id"]!=f"pb1:e:{label}:{i}":raise ValueError("Edge identity mismatch")
                if (vertices.get(r["~from"]),vertices.get(r["~to"]))!=allowed[label]:
                    raise ValueError("Missing vertex or wrong endpoint label")
                w=float(r[weight[0]])
                if not np.isfinite(w) or w<=0:raise ValueError("Invalid edge weight")
                if weight[0].endswith(":Int") and not w.is_integer():raise ValueError("Noninteger count")
                edges[label]+=1
    return dict(counts),dict(edges)

def tag_documents(raw):
    docs=[json.loads(s) for s in raw]
    df=Counter(k for doc in docs for k in doc)
    return docs,{k for k,v in df.items() if v>=3}

def export(directory,c,frame):
    directory.mkdir(parents=True,exist_ok=True)
    if any(directory.glob("*.csv")):raise ValueError("Use an empty snapshot directory; do not mix exports")
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog row order mismatch")
    docs,keep=tag_documents(frame.tags_json.fillna("{}"))
    art=frame.artist_id.fillna("").tolist()
    n=len(c.songs);R=c.interactions.tocsr()
    expected={}
    expected["Track"]=write_csv(directory/"v_Track.csv",["~id","~label","playlist_count:Int(single)"],
         ((track_id(i),"Track",int(c.popularity[i])) for i in range(n)))
    expected["Curator"]=write_csv(directory/"v_Curator.csv",["~id","~label"],
         ((curator_id(i),"Curator") for i in range(R.shape[0])))
    expected["Artist"]=write_csv(directory/"v_Artist.csv",["~id","~label"],
         ((artist_id(a),"Artist") for a in sorted(set(art)-{""})))
    expected["Tag"]=write_csv(directory/"v_Tag.csv",["~id","~label"],
         ((tag_id(t),"Tag") for t in sorted(keep)))
    ee={}
    for label,M in (("NEXT_TRACK",c.edges),("SKIP_TRACK",c.skips),("SELECTED",R)):
        m=M.tocoo();src=curator_id if label=="SELECTED" else track_id
        ee[label]=write_edges(directory/f"e_{label}.csv",label,((src(a),track_id(b),int(w)) for a,b,w in zip(m.row,m.col,m.data)))
    ee["PERFORMED_BY"]=write_edges(directory/"e_PERFORMED_BY.csv","PERFORMED_BY",
                                  ((track_id(i),artist_id(a),1) for i,a in enumerate(art) if a))
    ee["HAS_TAG"]=write_edges(directory/"e_HAS_TAG.csv","HAS_TAG",
                              ((track_id(i),tag_id(t),float(w)) for i,doc in enumerate(docs) for t,w in sorted(doc.items()) if t in keep),"Double")
    v,e=validate(directory)
    if v!=expected or e!=ee:raise ValueError(f"Export count mismatch: {v}, {e}")
    return v,e

def parity_fixtures(c):
    """Private fixture IDs; exact direct neighbors and single-anchor AA expected results."""
    B=c.interactions.astype(float).copy();B.data[:]=1
    BT=B.T.tocsr();deg=np.asarray(B.sum(axis=1)).ravel()
    aa=np.divide(1,np.log(np.maximum(deg,2)),out=np.zeros_like(deg),where=deg>1)
    anchors=sorted(set([0,2499,9999,24999,49999,len(c.songs)-1]))
    records=[]
    for a in anchors:
        if not 0<=a<len(c.songs):continue
        row=c.edges.getrow(a)
        direct=sorted(((track_id(b),int(w)) for b,w in zip(row.indices,row.data)),key=lambda x:(-x[1],x[0]))[:20]
        scores=BT@(aa*B[:,a].toarray().ravel());scores[a]=0
        ids=np.flatnonzero(scores>0);order=ids[np.lexsort((ids,-scores[ids]))][:20]
        records.append({"anchor":track_id(a),"next_top20":direct,"aa_top20":[[track_id(i),float(scores[i])] for i in order]})
    return records
