"""T14b: popularity, tag quality and joint-recovery controls on frozen validation data."""
import argparse
from collections import defaultdict
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from retrieval.offline import OfflineRetrieval,topk
from retrieval.modalities import positive_topk,fuse
from experiments.foundation_audit import candidate_pair
from experiments.modality_ablation import paired_ci
from experiments.report import table

def explicit_fill(evidence,pop,k):
    """Evidence-ranked prefix, then distinct popularity fallback."""
    result=list(evidence[:k]);seen=set(result)
    for x in pop:
        if len(result)>=k:break
        if x not in seen:result.append(x);seen.add(x)
    return np.asarray(result,dtype=int)

def tag_indexes(raw):
    docs=[json.loads(x) for x in raw]
    df=defaultdict(int)
    for doc in docs:
        for tag in doc:df[tag]+=1
    vec=DictVectorizer(dtype=np.float32)
    x=vec.fit_transform({k:np.log1p(float(v)) for k,v in d.items()} for d in docs).tocsr()
    keep=np.array([df[k]>=3 for k in vec.feature_names_])
    clean=x[:,keep].tocsr()
    binary=clean.copy();binary.data[:]=1
    return {"tags":TfidfTransformer().fit_transform(x).tocsr(),
            "tags_df3":TfidfTransformer().fit_transform(clean).tocsr(),
            "tags_binary_df3":TfidfTransformer().fit_transform(binary).tocsr()}, {"vocab_all":int(x.shape[1]),"vocab_df3":int(keep.sum()),"tracks_with_tags_df3":int((np.diff(clean.indptr)>0).sum())}

def weight_audit(path,tracks):
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("CREATE TEMP TABLE wanted(tid TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO wanted VALUES (?)",((t,) for t in tracks))
        q="""SELECT CASE
          WHEN x.val IS NULL THEN 'null'
          WHEN typeof(x.val) NOT IN ('integer','real') THEN 'nonnumeric'
          WHEN trim(coalesce(g.tag,''))='' THEN 'empty_tag'
          WHEN x.val=0 THEN 'zero'
          WHEN x.val<0 THEN 'negative'
          WHEN abs(x.val)>1.7976931348623157e308 THEN 'nonfinite'
          ELSE 'positive' END AS reason,count(*)
          FROM tid_tag x JOIN tids t ON t.rowid=x.tid JOIN tags g ON g.rowid=x.tag
          JOIN wanted w ON w.tid=t.tid GROUP BY reason"""
        return dict(db.execute(q))
    finally:db.close()

METHODS=("popularity","graph","graph_explicit_fill","graph_tags","pop_tags",
         "explicit_graph_tags","graph_tags_df3","graph_tags_binary_df3",
         "tags","tags_df3","tags_binary_df3")

def main():
    p=argparse.ArgumentParser();p.add_argument("--tags",type=Path,default=Path("data/raw/lastfm/lastfm_tags.db"));args=p.parse_args()
    out=Path("experiments/results/retrieval_controls_full_q450");out.mkdir(parents=True,exist_ok=True)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    if file_hash(cp)!=expected["local_catalog_sha256"] or file_hash(args.tags)!=expected["lastfm_sha256"]:
        raise ValueError("Source checksum changed")
    frame=pd.read_csv(cp,dtype={"song_id":str,"track_id":str,"artist_id":str})
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs);panel=c.validation
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order mismatch")
    ph=hashlib.sha256(json.dumps(panel).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"]:
        raise ValueError("Panel changed")
    print("Audit Last.fm raw weight rejection reasons",flush=True)
    weights=weight_audit(args.tags,frame.track_id.dropna().unique())
    print("Build three tag representations",flush=True)
    matrices,diag=tag_indexes(frame.tags_json.fillna("{}"))
    artists=frame.artist_id.fillna("").to_numpy();degrees=frame.transition_degree.to_numpy()
    targets=np.asarray([[b,t] for _,b,t,_ in panel])
    same=np.zeros_like(targets,dtype=bool);different=same.copy();known_artist=same.copy()
    for i,(a,b,t,d) in enumerate(panel):
        for slot,target in enumerate((b,t)):
            if target>=0 and artists[target] and artists[a] and artists[d]:
                known_artist[i,slot]=True;same[i,slot]=artists[target] in (artists[a],artists[d])
                different[i,slot]=not same[i,slot]
    hits=defaultdict(list);exact=defaultdict(list);timings=defaultdict(list)
    with threadpool_limits(limits=1):
        old=OfflineRetrieval(c)
        for i,(a,b,t,d) in enumerate(panel):
            slot_pools=defaultdict(list);elapsed=defaultdict(float)
            for slot in (0,1):
                ex=(a,d);near,far=(a,d) if slot==0 else (d,a)
                tic=perf_counter();pop=topk(old.prior,1000,ex);pc=(perf_counter()-tic)*1000
                tic=perf_counter();g=old.graph(a,d,slot);graph=topk(g,1000,ex);gc=(perf_counter()-tic)*1000
                tic=perf_counter();mask=np.zeros(n,dtype=bool)
                mask[old.forward[slot].getrow(a).indices]=True;mask[old.backward[slot].getrow(d).indices]=True
                ev=positive_topk(np.where(mask,g,0.),1000,ex);ef=explicit_fill(ev,pop,1000);ec=(perf_counter()-tic)*1000+gc+pc
                ranks={};cost={}
                for name,mat in matrices.items():
                    tic=perf_counter();score=(mat@(2*mat[near]+mat[far]).T).toarray().ravel()
                    ranks[name]=positive_topk(score,1000,ex);cost[name]=(perf_counter()-tic)*1000
                for k in (100,500):
                    definitions={"popularity":(pop[:k],pc),"graph":(graph[:k],gc),"graph_explicit_fill":(ef[:k],ec)}
                    for name in ranks:definitions[name]=(ranks[name][:k],cost[name])
                    for name,left,leftcost,right in (
                        ("graph_tags",graph,gc,"tags"),("pop_tags",pop,pc,"tags"),
                        ("explicit_graph_tags",ef,ec,"tags"),("graph_tags_df3",graph,gc,"tags_df3"),
                        ("graph_tags_binary_df3",graph,gc,"tags_binary_df3")):
                        tic=perf_counter();pool=fuse([left[:2*k],ranks[right][:2*k]],n,k,ex)
                        definitions[name]=(pool,leftcost+cost[right]+(perf_counter()-tic)*1000)
                    for name,(pool,ms) in definitions.items():
                        slot_pools[k,name].append(pool);elapsed[k,name]+=ms
            for key,(left,right) in slot_pools.items():
                hits[key].append([b>=0 and b in left,t>=0 and t in right])
                pairs=candidate_pair(left,right,c.edges,20)
                exact[key].append(any(x==b and y==t for x,y in pairs[:5]))
                timings[key].append(elapsed[key])
            if (i+1)%50==0:print(f"{i+1}/{len(panel)}",flush=True)
    masks={"all":np.ones_like(targets,dtype=bool),"known":targets>=0,"head":(targets>=0)&(targets<10000),
           "tail":targets>=10000,"isolated":(targets>=0)&(degrees[np.maximum(targets,0)]==0),
           "same_endpoint_artist":same,"different_endpoint_artist":different,"artist_unknown_or_unseen":~known_artist}
    metrics=[];groups=[];effects=[]
    for (k,name),vals in hits.items():
        h=np.asarray(vals,dtype=bool);joint=h.all(axis=1)
        metrics.append({"budget":k,"method":name,"recall":h.mean(),"both_retrieved":int(joint.sum()),
                        "pair_recall":joint.mean(),"retrieval_only_exact_top5_depth20":int(sum(exact[k,name])),
                        "local_two_slot_p95_ms":np.percentile(timings[k,name],95)})
        for label,mask in masks.items():
            groups.append({"budget":k,"method":name,"group":label,"positions":int(mask.sum()),"hits":int(h[mask].sum()),
                           "recall":float(h[mask].mean()) if mask.any() else np.nan})
        for base in ("popularity","graph","pop_tags","graph_tags"):
            bh=np.asarray(hits[k,base],dtype=bool)
            for metric,delta in (("position",h.mean(axis=1)-bh.mean(axis=1)),("pair",joint.astype(float)-bh.all(axis=1).astype(float))):
                lo,hi=paired_ci(delta)
                effects.append({"budget":k,"method":name,"baseline":base,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(metrics);g=pd.DataFrame(groups);e=pd.DataFrame(effects)
    m.to_csv(out/"metrics.csv",index=False);g.to_csv(out/"subgroups.csv",index=False);e.to_csv(out/"paired_effects.csv",index=False)
    diag["weight_rejection_reasons"]=weights;diag["group_denominators"]={k:int(v.sum()) for k,v in masks.items()}
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    d=m[m.budget==500].sort_values("recall")
    fig,ax=plt.subplots(figsize=(9,6));ax.barh(d.method,d.recall*100,label="Position recall");ax.scatter(d.pair_recall*100,d.method,label="Pair recall",marker="D")
    ax.set(xlabel="Recall (%)",title="Popularity and tag controls — K500");ax.legend();fig.tight_layout();fig.savefig(out/"controls.png",dpi=160);plt.close(fig)
    lines=["# T14b — Retrieval confound controls","Rayyan Pasha · frozen reused validation; no new final test","",
           "## Source tag quality",table(pd.DataFrame(weights.items(),columns=["reason","associations"])),
           f"Vocabulary: {diag['vocab_all']:,} before filtering, {diag['vocab_df3']:,} at predeclared DF>=3; tracks with retained tags {diag['tracks_with_tags_df3']:,}. Raw SQL rejection groups may differ from Python Unicode whitespace normalization; investigate discrepancies rather than forcing equality.",
           "## Controlled retrieval",table(m),"![Controls](controls.png)",
           "Explicit graph fill puts evidence-bearing graph candidates first then popularity; unlike smoothed graph it never lets prior-only items outrank evidence. Pop+tags controls for whether graph contributes beyond popularity. Binary DF3 tags isolate the effect of weight values conditional on rare-tag filtering.",
           "## Same/different-artist and tail analysis",table(g[g.group.isin(["same_endpoint_artist","different_endpoint_artist","tail","isolated"])]),
           "Same artist uses verified artist IDs, requires both endpoint and target artist IDs; unknowns separately reported. Counts are not proof of shortcut use.",
           "## Paired effects against popularity+tags",table(e[e.baseline=="pop_tags"]),
           "All paired effects in CSV. Unadjusted query bootstrap intervals exploratory. Timing is summed shared local channel work, not service latency. Exact top five uses the old retrieval-order decoder at depth 20, not a trained ranker. No AWS operations.",
           "## Gate","Retain graph only if it improves on popularity controls or provides justified pair/coverage gains. Select tag representation on actual gains, not vocabulary size. If exact recovery remains low, move to a joint bridge retrieval/ranking experiment rather than more superficial channel additions."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "catalog_sha256":expected["local_catalog_sha256"],"lastfm_sha256":expected["lastfm_sha256"],"panel_sha256":ph,
        "scope":"reused validation; fixed controls; retrieval-only decoder"},indent=2)+"\n")
    print(m.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
