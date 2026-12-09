"""T16l: equal-budget warm/cold quota experiments; original development only."""
import argparse
from array import array
from collections import defaultdict
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.unseen_catalog import original_raw_panel
from retrieval.playlist_context import Structural
from retrieval.offline import topk
from retrieval.modalities import positive_topk
from experiments.cross_cohort import pair_rank
from experiments.modality_ablation import paired_ci
from experiments.report import table

def train_index(raw):
    docs=[json.loads(x) for x in raw];df=defaultdict(int)
    for doc in docs:
        for tag in doc:df[tag]+=1
    vec=DictVectorizer(dtype=np.float32)
    X=vec.fit_transform({k:np.log1p(float(v)) for k,v in doc.items()} for doc in docs).tocsr()
    keep=np.array([df[k]>=3 for k in vec.feature_names_])
    vocab={tag:i for i,tag in enumerate(np.asarray(vec.feature_names_)[keep])}
    X=X[:,keep].tocsr();tfidf=TfidfTransformer().fit(X)
    return tfidf.transform(X).tocsr(),vocab,tfidf

def cold_index(path,track_ids,vocab,tfidf):
    # Stream source associations, keeping only independent metadata IDs and training vocabulary.
    # Compact typed arrays, no dense million-by-vocabulary allocation.
    ids={t:i for i,t in enumerate(track_ids)}
    conn=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    rows=array("i");cols=array("i");vals=array("f")
    try:
        wanted={rid:ids[tid] for rid,tid in conn.execute("SELECT rowid,tid FROM tids") if tid in ids}
        tagcols={}
        for rid,label in conn.execute("SELECT rowid,tag FROM tags"):
            k=" ".join(str(label or "").casefold().split())
            if k in vocab:tagcols[rid]=vocab[k]
        last=None;doc={}
        def emit(tid,doc):
            if tid not in wanted:return
            for col,v in doc.items():
                rows.append(wanted[tid]);cols.append(col);vals.append(float(np.log1p(v)))
        for tid,tag,raw in conn.execute("SELECT tid,tag,val FROM tid_tag ORDER BY tid"):
            if tid!=last:
                emit(last,doc);doc={};last=tid
            if tid not in wanted or tag not in tagcols:continue
            try:v=float(raw)
            except (TypeError,ValueError):continue
            if not np.isfinite(v) or v<=0:continue
            col=tagcols[tag];doc[col]=max(v,doc.get(col,0.))
        emit(last,doc)
    finally:conn.close()
    X=coo_matrix((np.frombuffer(vals,dtype=np.float32),(np.frombuffer(rows,dtype=np.int32),np.frombuffer(cols,dtype=np.int32))),shape=(len(track_ids),len(vocab))).tocsr()
    return tfidf.transform(X).tocsr()

def merge_scores(warm,inv,q,n,exclude,k=1000):
    # Exact sparse product over all cold rows; merge topK by score, stable global ID tie break.
    wr=positive_topk(warm,k,exclude)
    z=(q@inv).tocsr();z.sum_duplicates()
    ok=np.isfinite(z.data)&(z.data>0)
    ci=z.indices[ok]+n;cv=z.data[ok]
    order=np.lexsort((ci,-cv))[:k]
    ids=np.r_[wr,ci[order]];values=np.r_[warm[wr],cv[order]]
    return ids[np.lexsort((ids,-values))[:k]],ci[order]

def rrf_sparse(rankings,k):
    s=defaultdict(float)
    for rank in rankings:
        for i,t in enumerate(rank):s[int(t)]+=1/(61+i)
    return np.asarray(sorted(s,key=lambda i:(-s[i],i))[:k],dtype=int)

def quota_merge(warm,cold,k,fraction):
    """Reserve cold slots, fill shortfalls from the other channel; stable interleaving."""
    quota=int(round(k*fraction))
    nc=min(quota,len(cold));nw=min(k-nc,len(warm))
    nc=min(k-nw,len(cold));total=nw+nc
    result=[];i=j=0
    for rank in range(total):
        if ((rank+1)*nc)//total>(rank*nc)//total:
            result.append(cold[j]);j+=1
        else:result.append(warm[i]);i+=1
    return np.asarray(result,dtype=int)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--cpu-threads",type=int,default=8);args=ap.parse_args()
    if args.cpu_threads<1:ap.error("positive thread count required")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs)
    cp=Path("data/processed/multimodal_catalog_v1.csv");coldpath=Path("data/processed/unseen_catalog_v1/metadata_only_ids.csv");tagdb=Path("data/raw/lastfm/lastfm_tags.db")
    mm=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    audit=json.loads(Path("experiments/results/unseen_catalog_v1/run_metadata.json").read_text())
    if file_hash(cp)!=mm["local_catalog_sha256"] or file_hash(coldpath)!=audit["metadata_only_catalog_sha256"] or file_hash(tagdb)!=audit["lastfm_sha256"]:raise ValueError("Source hash changed")
    frame=pd.read_csv(cp,dtype={"song_id":str});extra=pd.read_csv(coldpath,dtype=str)
    if frame.song_id.tolist()!=c.songs or extra.song_id.duplicated().any() or extra.track_id.duplicated().any() or set(extra.song_id)&set(c.songs):raise ValueError("Catalog integrity")
    N=n+len(extra)
    print("Fit training vocabulary; build full cold sparse postings",flush=True)
    start=perf_counter()
    with threadpool_limits(limits=args.cpu_threads):
        warm,vocab,tfidf=train_index(frame.tags_json.fillna("{}"))
        cold=cold_index(tagdb,extra.track_id.tolist(),vocab,tfidf)
        inv=cold.T.tocsr()
    prep=perf_counter()-start
    cold_support=np.diff(cold.indptr)>0
    diag={"warm_catalog":n,"metadata_only_catalog":len(extra),"expanded_catalog":N,"training_vocabulary":len(vocab),
          "cold_tracks_with_training_vocab_tags":int(cold_support.sum()),"cold_tag_nnz":int(cold.nnz),
          "index_preparation_seconds":prep,"cpu_threads":args.cpu_threads}
    # Raw labels accessed only after the independent indexes are built.
    idx={s:i for i,s in enumerate(c.songs)};idx.update({s:n+i for i,s in enumerate(extra.song_id)})
    panel=[tuple(idx.get(s,-1) for s in w) for w in original_raw_panel(archive,c)]
    target=np.asarray([[b,t] for _,b,t,_ in panel]);oldtarget=np.asarray([[b,t] for _,b,t,_ in c.validation])
    aa=Structural(c.interactions)
    hits=defaultdict(list);ranks=defaultdict(list);times=defaultdict(list);fill=defaultdict(list);cov=defaultdict(set);cold_share=defaultdict(list)
    with threadpool_limits(limits=1):
        for qi,(a,b,t,d) in enumerate(panel):
            pools=defaultdict(list);tim=defaultdict(float)
            for slot in (0,1):
                near,far=(a,d) if slot==0 else (d,a);ex=(a,d)
                start=perf_counter();q=2*warm[near]+warm[far];s=(warm@q.T).toarray().ravel();w=positive_topk(s,1000,ex);wt=(perf_counter()-start)*1000
                start=perf_counter();e,cr=merge_scores(s,inv,q,n,ex);et=wt+(perf_counter()-start)*1000
                start=perf_counter();g=positive_topk(aa.score(near,far,True),1000,ex);gt=(perf_counter()-start)*1000
                for k in (100,500):
                    for name,p,ms in (("warm_tags",w,wt),("expanded_tags",e,et)):
                        pools[name,k].append(p[:k]);tim[name,k]+=ms
                    for name,p,ms in (("warm_aa_tags",w,wt),("expanded_aa_tags",e,et)):
                        start=perf_counter();r=rrf_sparse([g[:2*k],p[:2*k]],k)
                        pools[name,k].append(r);tim[name,k]+=ms+gt+(perf_counter()-start)*1000
                    start=perf_counter();wr=rrf_sparse([g[:2*k],w[:2*k]],k);warm_fusion=(perf_counter()-start)*1000
                    for pct in (5,10,20):
                        name=f"quota_{pct}";start=perf_counter();p=quota_merge(wr,cr,k,pct/100)
                        pools[name,k].append(p);tim[name,k]+=et+gt+warm_fusion+(perf_counter()-start)*1000
            for key,(left,right) in pools.items():
                k=key[1];hits[key].append([b>=0 and b in left,t>=0 and t in right])
                fill[key].append((len(left)+len(right))/(2*k));cov[key].update(left);cov[key].update(right)
                cold_share[key].append((int((left>=n).sum())+int((right>=n).sum()))/(2*k))
                start=perf_counter();ranks[key].append(pair_rank(left,right,b,t));times[key].append(tim[key]+(perf_counter()-start)*1000)
            if (qi+1)%50==0:print("Development",qi+1,len(panel),flush=True)
    masks={"training_known":oldtarget>=0,"genuine_unseen":oldtarget<0,"newly_eligible":target>=n,
           "warm_tail":oldtarget>=10000}
    rows=[];groups=[];effects=[]
    for (name,k),v in hits.items():
        h=np.asarray(v,dtype=bool);r=np.asarray(ranks[name,k]);joint=h.all(axis=1)
        rows.append({"method":name,"budget":k,"recall":h.mean(),"joint_count":int(joint.sum()),"exact_top5":int(((r>0)&(r<=5)).sum()),"exact_top10":int((r>0).sum()),"fill":np.mean(fill[name,k]),"cold_slot_fraction_of_budget":np.mean(cold_share[name,k]),"distinct_candidates":len(cov[name,k]),"metadata_only_distinct_candidates":sum(x>=n for x in cov[name,k]),"local_combined_p95_ms":np.percentile(times[name,k],95)})
        for label,m in masks.items():groups.append({"method":name,"budget":k,"group":label,"positions":int(m.sum()),"hits":int(h[m].sum()),"recall":float(h[m].mean()) if m.any() else np.nan})
        base=np.asarray(hits["warm_aa_tags" if name.startswith("quota_") else name.replace("expanded","warm"),k],dtype=bool)
        for metric,delta in (("position",h.mean(axis=1)-base.mean(axis=1)),("joint",joint.astype(float)-base.all(axis=1).astype(float))):
            lo,hi=paired_ci(delta);effects.append({"method":name,"budget":k,"metric":metric,"delta":delta.mean(),"lo":lo,"hi":hi})
    m=pd.DataFrame(rows);g=pd.DataFrame(groups)
    old=pd.read_csv("experiments/results/playlist_context_full_q450_e5_s83/metrics.csv")
    for name,ref in (("warm_tags","tags_df3"),("warm_aa_tags","curator_aa_tags")):
        for k in (100,500):
            x=m[(m.method==name)&(m.budget==k)].iloc[0];y=old[(old.method==ref)&(old.budget==k)].iloc[0]
            if not np.isclose(x.recall,y.recall) or x.joint_count!=y.joint_count:raise ValueError("Warm baseline replay mismatch: "+name)
    prior=pd.read_csv("experiments/results/cold_retrieval_v1/metrics.csv")
    for _,r in prior.iterrows():
        z=m[(m.method==r.method)&(m.budget==r.budget)].iloc[0]
        if not np.isclose(z.recall,r.recall) or z.joint_count!=r.joint_count or z.exact_top10!=r.exact_top10:raise ValueError("Expanded control replay mismatch")
    out=Path("experiments/results/cold_quota_v1");out.mkdir(parents=True,exist_ok=True)
    m.to_csv(out/"metrics.csv",index=False);g.to_csv(out/"subgroups.csv",index=False);pd.DataFrame(effects).to_csv(out/"paired_effects.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":mm["local_catalog_sha256"],"metadata_only_catalog_sha256":audit["metadata_only_catalog_sha256"],"lastfm_sha256":audit["lastfm_sha256"],"aotm_sha256":audit["aotm_sha256"],"panel_sha256":audit["original_panel_sha256"],"scope":"original development only; retrospective unseen retrieval"},indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# T16l — Warm/cold quota comparison","Exact sparse scores; no target-dependent catalog admission.",table(pd.DataFrame(diag.items(),columns=["check","value"])),table(m),table(g),"Training-only DF>=3 vocabulary and IDF, positive normalized weights. Cold candidates require positive overlap; unsupported rows remain in universe but cannot get positive tag scores. AA uses existing behavioral graph only. Rank fusion at equal K, fixed endpoint weights, same decoder. Warm baseline replay checked. Same retrospective development cohort; not genuine historical metadata availability or final test. CPU sparse operations; no cloud uploads. Separate cold rank uses exact tag similarity; warm rank uses original AA+tags. Fixed 5/10/20% reserved cold quota, fill shortfalls from available other channel, evenly interleave preserving within-channel order; no added candidates beyond K. Timing includes shared expanded merge work even where unnecessary. Paired intervals for quotas versus warm AA+tags are exploratory, not confirmation. No neural cold extension yet."])+ "\n")
    print(m.to_string(index=False));print(g.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
