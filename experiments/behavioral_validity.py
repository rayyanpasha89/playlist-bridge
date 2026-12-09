"""Training-only behavioral validity contrasts. Aggregate outputs only."""
from collections import Counter,defaultdict
import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from experiments.retrieval_controls import tag_indexes
from experiments.report import table
from threadpoolctl import threadpool_limits

def band(i):
    return int(np.searchsorted([2500,10000,25000,50000],i,side="right"))

def contrast_features(a,b,frame,tags,arrays):
    tempo,loud,key,conf,artists=arrays
    known=artists[a]!="" and artists[b]!=""
    return [float(artists[a]==artists[b]) if known else np.nan,
            float(tags[a].multiply(tags[b]).sum()) if tags[a].nnz and tags[b].nnz else np.nan,
            abs(np.log(tempo[a]/tempo[b])) if np.isfinite(tempo[a]) and np.isfinite(tempo[b]) and tempo[a]>0 and tempo[b]>0 else np.nan,
            abs(loud[a]-loud[b]),
            min(abs(key[a]-key[b]),12-abs(key[a]-key[b])) if np.isfinite(key[a]) and np.isfinite(key[b]) and min(conf[a],conf[b])>=.5 else np.nan]

def main():
    out=Path("experiments/results/behavioral_validity_training");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    idx={s:i for i,s in enumerate(c.songs)};n=len(idx);rng=np.random.default_rng(82)
    bands=np.searchsorted([2500,10000,25000,50000],np.arange(n),side='right')
    groups=[np.flatnonzero(bands==b) for b in range(5)]
    pairs=defaultdict(Counter);support=Counter();activity=Counter();stats=Counter();years=defaultdict(Counter);comparisons=[]
    print("Scan training behavioral records",flush=True)
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["validation_start"]:continue
        stats["playlists"]+=1;yr=years[ts[:4]];yr["playlists"]+=1
        member=(p.get("user") or {}).get("name")
        if member:activity[member]+=1
        raw=[idx[s] for seg in p["filtered_lists"] for s in seg if s in idx]
        present=set(raw)
        stats["matched_positions"]+=len(raw);stats["repeat_matched_positions"]+=len(raw)-len(present)
        eligible=[]
        for seg in p["filtered_lists"]:
            for a,b,t,d in windows(seg):
                if not all(s in idx for s in (a,b,t,d)):continue
                w=tuple(idx[s] for s in (a,b,t,d));pairs[w[0],w[3]][w[1],w[2]]+=1;support.update(w);stats["windows"]+=1;yr["windows"]+=1
            for i in range(len(seg)-2):
                if seg[i] not in idx or seg[i+1] not in idx or seg[i]==seg[i+1]:continue
                opts=[idx[s] for s in seg[i+2:] if s in idx and s!=seg[i] and s!=seg[i+1]]
                if opts:eligible.append((idx[seg[i]],idx[seg[i+1]],opts))
        if eligible:
            a,b,opts=eligible[rng.integers(len(eligible))];other=int(rng.choice(opts))
            catalog=groups[band(b)];rand=None
            for _ in range(100):
                x=int(rng.choice(catalog))
                if x not in present:rand=x;break
            if rand is not None:comparisons.append((a,b,other,rand))
    counts=np.array(list(activity.values()),dtype=int)
    if not len(counts):raise RuntimeError("No curator activity")
    unique=sum(len(v) for v in pairs.values());repeat=sum(len(v)>1 for v in pairs.values())
    diag={**dict(stats),"unique_windows":unique,"unique_endpoint_pairs":len(pairs),
          "endpoint_pairs_with_multiple_distinct_bridges":repeat,
          "tracks_in_valid_windows":len(support),"tracks_without_valid_window":n-len(support),
          "curators":len(counts),"curator_playlist_count_quantiles":np.percentile(counts,[0,25,50,75,95,99,100]).tolist(),
          "top_1pct_curator_playlist_share":float(np.sort(counts)[-max(1,int(np.ceil(.01*len(counts)))):].sum()/counts.sum()),
          "matched_contrast_playlists":len(comparisons)}
    print("Compute matched feature contrasts",flush=True)
    with threadpool_limits(limits=1):
        tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
        arrays=(frame.msd_tempo.to_numpy(float),frame.msd_loudness.to_numpy(float),frame.msd_key.to_numpy(float),
                frame.msd_key_confidence.to_numpy(float),frame.artist_id.fillna("").to_numpy())
        features=np.array([[contrast_features(a,x,frame,tags,arrays) for x in (b,o,r)] for a,b,o,r in comparisons])
    names=["same_artist","tag_cosine","absolute_log_tempo_ratio","absolute_loudness_difference","circular_key_distance_conf_ge_0.5"]
    rows=[]
    # Bootstrap paired playlist mean using bounded chunks, no huge resample matrix.
    for k,name in enumerate(names):
        for col,control in ((1,"same_segment_nonadjacent"),(2,"rank_band_catalog")):
            a=features[:,0,k];b=features[:,col,k];keep=np.isfinite(a)&np.isfinite(b);delta=a[keep]-b[keep]
            if len(delta):
                rg=np.random.default_rng(82);means=[]
                for _ in range(1000):means.append(float(delta[rg.integers(0,len(delta),len(delta))].mean()))
                lo,hi=np.quantile(means,[.025,.975])
                rows.append({"feature":name,"control":control,"paired_playlists":len(delta),"adjacent_mean":a[keep].mean(),"control_mean":b[keep].mean(),"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(rows);m.to_csv(out/"contrasts.csv",index=False)
    y=pd.DataFrame([{"year":year,**v} for year,v in sorted(years.items())]);y.to_csv(out/"yearly_support.csv",index=False)
    pd.DataFrame([{"rank_band":i,"tracks":len(g),"tracks_with_window":sum(int(x) in support for x in g)} for i,g in enumerate(groups)]).to_csv(out/"window_support.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    lines=["# T16c — Behavioral validity and learnability","Training-only; one paired contrast per eligible playlist.",
           "## Behavioral support",table(pd.DataFrame([{"check":k,"value":str(v)} for k,v in diag.items()])),
           "## Paired feature contrasts",table(m),"## Temporal support",table(y),
           "Forward adjacent vs a random farther-forward distinct track from the same matched segment, and a random track in the same training popularity-rank band not present in the playlist. Controls are not verified dislikes. Feature-specific common-support counts differ. Negative deltas indicate smaller differences for adjacent tracks; positive tag/artist differences indicate greater similarity. Bootstrap by playlist, unadjusted intervals. Nonadjacent comparison also changes distance and available segment lengths; not a causal effect.",
           "Repeated endpoint pairs can have several observed bridges; this is not a theoretical ceiling. Window support is not equivalent to catalog or graph support. Retrospective tags/audio are not guaranteed historical features. No validation/test labels used in contrasts."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive),"scope":"training-only behavioral contrasts"},indent=2)+"\n")
    print(m.to_string(index=False));print(json.dumps(diag,indent=2));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
