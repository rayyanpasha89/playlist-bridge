"""P3a — training-only temporal EDA and fixed recency ablations.
No supplementary validation or final test scoring. Prefix-only song universe.
"""
import hashlib
import json
import subprocess
from collections import Counter,defaultdict
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,playlists,windows,make_panel,file_hash
from retrieval.offline import topk
from retrieval.temporal import age_days,recency_weights,js_divergence,top_overlap,TemporalGraph
from experiments.modality_ablation import paired_ci
from experiments.report import table

MODES=("static","recent365","decay365")
CONFIGS=(("pop_static",None,"static"),("pop_recent",None,"recent365"),
         ("pop_decay",None,"decay365"),("graph_static","static","static"),
         ("graph_recent_only","recent365","static"),("graph_decay_only","decay365","static"),
         ("graph_prior_decay","static","decay365"),("graph_recent_both","recent365","recent365"),
         ("graph_decay_both","decay365","decay365"))

def matrix(counter,index,scale):
    triples=[(index[a],index[b],v*scale) for (a,b),v in counter.items() if a in index and b in index and v>0]
    if not triples:return coo_matrix((len(index),len(index)),dtype=np.float32).tocsr()
    a,b,v=zip(*triples)
    return coo_matrix((v,(a,b)),shape=(len(index),len(index)),dtype=np.float32).tocsr()

def main():
    out=Path("experiments/results/temporal_drift_v1")
    if (out/"run_metadata.json").exists():raise FileExistsError("Preserve completed temporal run")
    archive=get_archive()
    dates=sorted((p["timestamp"],p["mix_id"]) for p in playlists(archive) if p.get("timestamp"))
    val_start=dates[int(.7*len(dates))][0]
    train_dates=[ts for ts,_ in dates if ts<val_start]
    prefix_cutoff=train_dates[int(.8*len(train_dates))]
    # Build weighted graphs only from the earlier prefix. Later training is held out.
    freq={m:Counter() for m in MODES};edges={m:Counter() for m in MODES};skips={m:Counter() for m in MODES}
    mass=Counter();squares=Counter();seen=set();late=[]
    annual=defaultdict(Counter);annual_tracks=defaultdict(Counter);annual_artists=defaultdict(Counter)
    annual_curators=defaultdict(set);annual_edges=defaultdict(Counter)
    print("Scan original training period; fit recency features on prefix only",flush=True)
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=val_start:continue
        segs=p["filtered_lists"];year=ts[:4];y=annual[year]
        members={s for seg in segs for s in seg if s is not None}
        y["playlists"]+=1;y["track_memberships"]+=len(members)
        annual_tracks[year].update(members)
        member=(p.get("user") or {}).get("name")
        if member:annual_curators[year].add(member)
        names=set()
        for (artist,title),s in p["playlist"]:
            y["raw_positions"]+=1
            if s:y["matched_positions"]+=1
            if s and artist and str(artist).strip():names.add(str(artist).strip().casefold())
        annual_artists[year].update(names)
        local_e=Counter();local_s=Counter()
        for seg in segs:
            local_e.update((a,b) for a,b in zip(seg,seg[1:]) if a is not None and b is not None)
            local_s.update((a,c) for a,b,c in zip(seg,seg[1:],seg[2:]) if None not in (a,b,c))
            y["valid_windows"]+=sum(1 for _ in windows(seg))
        annual_edges[year].update(local_e)
        if ts>=prefix_cutoff:
            late.append((ts,p["mix_id"],segs));continue
        for seg in segs:seen.update(windows(seg))
        for mode,w in zip(MODES,recency_weights(age_days(ts,prefix_cutoff))):
            if w<=0:continue
            mass[mode]+=w;squares[mode]+=w*w
            freq[mode].update({s:w for s in members})
            edges[mode].update({ab:v*w for ab,v in local_e.items()})
            skips[mode].update({ab:v*w for ab,v in local_s.items()})
    if not all(mass[m]>0 for m in MODES):raise ValueError("Empty temporal weighting support")
    songs=sorted(freq["static"],key=lambda s:(-freq["static"][s],s))
    idx={s:i for i,s in enumerate(songs)}
    if len(songs)<2500:raise ValueError("Unexpected prefix universe")
    panel,eligible=make_panel(late,seen,idx,1000,91,{s:i for i,s in enumerate(songs[:2500])})
    if not panel:raise ValueError("No internal validation queries")
    # Annual drift is descriptive only; it does not drive weights or select the panel.
    years=[];drift=[];prior_year=None;past=set()
    for year,y in sorted(annual.items()):
        tr=annual_tracks[year];ar=annual_artists[year];ed=annual_edges[year]
        years.append({"year":year,**y,"distinct_tracks":len(tr),"newly_observed_tracks":len(set(tr)-past),
                      "distinct_matched_artist_names":len(ar),"named_curators":len(annual_curators[year]),
                      "distinct_directed_edges":len(ed),"matched_position_fraction":y["matched_positions"]/max(1,y["raw_positions"]),
                      "top100_track_membership_share":sum(sorted(tr.values(),reverse=True)[:100])/max(1,sum(tr.values()))})
        past.update(tr)
        if prior_year is not None:
            drift.append({"earlier_year":prior_year,"later_year":year,
                "track_jsd_bits":js_divergence(annual_tracks[prior_year],tr),
                "artist_jsd_bits":js_divergence(annual_artists[prior_year],ar),
                "transition_jsd_bits":js_divergence(annual_edges[prior_year],ed),
                "top1000_track_jaccard":top_overlap(annual_tracks[prior_year],tr),
                "top1000_artist_jaccard":top_overlap(annual_artists[prior_year],ar)})
        prior_year=year
    # Normalize each weighted graph to the same total playlist weight as static.
    # This controls global mass, not local support; smoothing still responds to local evidence.
    graph={};priors={};support=[]
    for mode in MODES:
        scale=mass["static"]/mass[mode]
        E=matrix(edges[mode],idx,scale);S=matrix(skips[mode],idx,scale)
        graph[mode]=TemporalGraph(E,S)
        p=np.array([freq[mode][s] for s in songs],dtype=float)
        priors[mode]=p/p.sum()
        support.append({"weighting":mode,"nonzero_track_support":int((p>0).sum()),
            "directed_edges":E.nnz,"skip_edges":S.nnz,"total_playlist_weight_before_scaling":mass[mode],
            "effective_playlist_sample_size":mass[mode]**2/squares[mode],"global_rescale":scale})
    del annual_edges,annual_artists,annual_tracks,annual_curators,edges,skips,late,seen
    target=np.asarray([[b,c] for _,b,c,_ in panel]);known=target>=0;safe=np.maximum(target,0)
    recent=np.array([freq["recent365"][s]>0 for s in songs])
    masks={"known":known,"unseen":~known,"known_recent":known&recent[safe],
           "known_not_recent":known&~recent[safe],"known_tail":target>=10000}
    hits=defaultdict(list);lat=defaultdict(list);coverage=defaultdict(set)
    # All comparisons use identical candidate universe, labels, K, and endpoint exclusions.
    # Sort max depth once and slice K100/K500. No ranking or coherence claims.
    with threadpool_limits(limits=1):
        for qi,(a,b,c,d) in enumerate(panel):
            for name,g,p in CONFIGS:
                start=perf_counter();pools=[]
                for slot in (0,1):
                    score=priors[p] if g is None else graph[g].score(a,d,slot,priors[p])
                    pools.append(topk(score,500,(a,d)))
                ms=(perf_counter()-start)*1000
                for k in (100,500):
                    key=(name,k);l,r=pools[0][:k],pools[1][:k]
                    hits[key].append([b>=0 and b in l,c>=0 and c in r])
                    coverage[key].update(l);coverage[key].update(r);lat[key].append(ms)
            if (qi+1)%100==0:print("Internal chronological evaluation",qi+1,len(panel),flush=True)
    rows=[];groups=[];effects=[]
    for (name,k),h in hits.items():
        h=np.asarray(h,dtype=bool);joint=h.all(axis=1)
        rows.append({"method":name,"budget":k,"queries":len(panel),"recall":h.mean(),
            "conditional_recall":h[known].mean() if known.any() else np.nan,
            "joint_count":int(joint.sum()),"joint_recall":joint.mean(),
            "conditional_joint_recall":joint[known.all(axis=1)].mean() if known.all(axis=1).any() else np.nan,
            "candidate_coverage":len(coverage[name,k])/len(songs),"local_retrieval_p95_ms":np.percentile(lat[name,k],95)})
        for group,mask in masks.items():
            groups.append({"method":name,"budget":k,"group":group,"positions":int(mask.sum()),"hits":int(h[mask].sum()),
                           "recall":h[mask].mean() if mask.any() else np.nan})
        baseline="pop_static" if name.startswith("pop_") else "graph_static"
        base=np.asarray(hits[baseline,k],dtype=bool)
        for metric,delta in (("position",h.mean(axis=1)-base.mean(axis=1)),("joint",joint.astype(float)-base.all(axis=1).astype(float))):
            lo,hi=paired_ci(delta);effects.append({"method":name,"budget":k,"baseline":baseline,
                "metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(rows);g=pd.DataFrame(groups);e=pd.DataFrame(effects)
    y=pd.DataFrame(years);dr=pd.DataFrame(drift);su=pd.DataFrame(support)
    primary=e[(e.method=="graph_decay_both")&(e.budget==100)&(e.metric=="position")]
    diag={"original_training_playlists":len(train_dates),"prefix_playlists":int(mass["static"]),
          "internal_late_playlists":len(train_dates)-int(mass["static"]),"prefix_cutoff":prefix_cutoff,
          "original_validation_start":val_start,"prefix_catalog":len(songs),"eligible_internal_playlists":eligible,
          "sampled_queries":len(panel),"known_positions":int(known.sum()),"both_known":int(known.all(axis=1).sum()),
          "known_not_recent_positions":int(masks["known_not_recent"].sum()),
          "timestamped_source_playlists":len(dates),
          "panel_sha256":hashlib.sha256(json.dumps(panel).encode()).hexdigest(),
          "half_life_days":365,"recent_window_days":365}
    out.mkdir(parents=True,exist_ok=True)
    for name,df in (("metrics",m),("subgroups",g),("paired_effects",e),("annual_eda",y),("annual_drift",dr),("weight_support",su)):
        df.to_csv(out/(name+".csv"),index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(8,4));ax.plot(y.year,y.distinct_tracks,marker="o",label="Distinct tracks")
    ax.plot(y.year,y.playlists,marker="o",label="Playlists");ax.tick_params(axis="x",rotation=45)
    ax.set(ylabel="Count",title="Training-year catalog and playlist activity");ax.legend();fig.tight_layout();fig.savefig(out/"annual_activity.png",dpi=160);plt.close(fig)
    if len(dr):
        fig,ax=plt.subplots(figsize=(8,4))
        for col in ("track_jsd_bits","artist_jsd_bits","transition_jsd_bits"):
            ax.plot(dr.later_year,dr[col],marker="o",label=col.replace("_jsd_bits",""))
        ax.set(ylim=(0,1),ylabel="Jensen–Shannon divergence (bits)",title="Adjacent calendar-year distribution drift")
        ax.tick_params(axis="x",rotation=45);ax.legend();fig.tight_layout();fig.savefig(out/"annual_drift.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,5));v=m[m.budget==100].sort_values("recall")
    ax.barh(v.method,v.recall*100);ax.set(xlabel="Recall@100 (%)",title="Static versus recency-weighted retrieval");fig.tight_layout();fig.savefig(out/"recall.png",dpi=160);plt.close(fig)
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "aotm_sha256":file_hash(archive),"panel_sha256":diag["panel_sha256"],"scope":"internal chronological split of original training only; no original validation or test scoring"},indent=2)+"\n")
    lines=["# P3a — Temporal drift and recency intelligence","Original training only; prefix fit, later internal evaluation.",
        "## Design",table(pd.DataFrame(diag.items(),columns=["check","value"])),
        "## Annual behavior",table(y),"![Annual activity](annual_activity.png)","## Distribution drift",table(dr)]
    if len(dr):lines+=["![Annual drift](annual_drift.png)"]
    lines+=["## Temporal training support",table(su),"## Predeclared primary exploratory contrast",table(primary),
        "## Retrieval",table(m),"![Recall](recall.png)","## K100 subgroups",table(g[g.budget==100]),
        "Calendar-year membership counts are per playlist; artist counts are matched normalized raw names, not canonical artist IDs. First and last calendar years may be partial, and changing observation volume and support affect JSD. Track order uses original segments. Annual summaries cover original training only, including the internal later period; do not feed these diagnostics into fixed recency parameters.",
        "Fit catalog and rank from prefix only. Recent365 includes events within 365 days; decay365 gives half weight after 365 days. Scale edge weights to equal global playlist mass; local support still differs. Prior is separately normalized. Fixed weight policies compare graph-only, prior-only and combined; no future behavior features, no tag/neural effects measured here. Same known head endpoint policy and K; unknown targets misses. Paired query bootstrap intervals exploratory; primary graph_decay_both versus graph_static at K100. Timing includes exact top500 sorting even for K100. No actual music release/listening timestamps. No original validation/test scores, no AWS.",
        "Decision rule: do not adopt temporal weighting solely on drift. Retain static if primary interval includes zero or favors static, unless separately justified and evaluated. No tuning on later internal panel after this run for confirmation claims."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    print(primary.to_string(index=False));print(m.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
