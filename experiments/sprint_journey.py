"""Reproducible Day 1–7 comparison extension. Validation only.
Original measured runs are preserved; this runner adds controlled comparisons.
"""
import argparse
import hashlib
import json
import subprocess
import platform
from pathlib import Path
from collections import Counter
from itertools import combinations
from time import perf_counter
import numpy as np
import pandas as pd
from scipy import sparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from implicit.cpu.als import AlternatingLeastSquares
from cornac.data import Dataset
from cornac.models import BPR
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive, load_corpus, file_hash
from retrieval.offline import OfflineRetrieval, topk
from experiments.report import table

def scale(x,mode):
    x=np.asarray(x,dtype=float)
    if mode=="minmax":
        return (x-x.min())/np.ptp(x) if np.ptp(x)>1e-12 else np.zeros_like(x)
    return (x-x.mean())/x.std() if x.std()>1e-12 else np.zeros_like(x)

def fuse(graph,lex,n,k,excluded):
    s=np.zeros(n)
    for ids in (graph,lex):
        s[ids]+=1/(61+np.arange(len(ids)))
    s[s==0]=-np.inf
    ids=topk(s,k,excluded)
    return ids,s[ids]

def blend(pool,rel,aff,mode,alpha):
    if mode=="rrf":
        ar=np.argsort(np.argsort(-aff,kind="stable"),kind="stable")
        v=alpha/(61+np.arange(len(pool)))+(1-alpha)/(61+ar)
    else:
        v=alpha*scale(rel,mode)+(1-alpha)*scale(aff,mode)
    return pool[np.argsort(-v,kind="stable")]

def pairs(left,right,edges,artists,pop,depth,alpha=0,lam=1):
    left,right=left[:depth],right[:depth]
    b=np.repeat(left,len(right));c=np.tile(right,len(left))
    if not len(b):return np.empty((0,2),dtype=int)
    s=(np.repeat(11/(11+np.arange(len(left))),len(right))+np.tile(11/(11+np.arange(len(right))),len(left)))/2
    e=np.asarray(edges[b,c]).ravel();s+=.2*e/(5+e)
    pr=pop/pop.sum();s/=np.maximum(np.sqrt(pr[b]*pr[c]),np.quantile(pr,.05))**alpha
    s[b==c]=-np.inf
    order=np.argsort(-s,kind="stable");order=order[np.isfinite(s[order])]
    if lam<1 and len(order):
        pool=order[:30];sets=[{artists[b[i]],artists[c[i]]} for i in pool]
        rel=scale(s[pool],"minmax");pen=np.zeros(len(pool));avail=np.ones(len(pool),bool);chosen=[]
        for _ in range(min(5,len(pool))):
            j=int(np.argmax(np.where(avail,lam*rel-(1-lam)*pen,-np.inf)))
            chosen.append(pool[j]);avail[j]=False
            pen=np.maximum(pen,[len(sets[j]&x)/len(sets[j]|x) for x in sets])
        order=np.r_[chosen,order[~np.isin(order,chosen)]]
    return np.column_stack((b[order],c[order]))

def ndcg(target,items):
    ids=list(dict.fromkeys(items))[:10]
    return 1/np.log2(ids.index(target)+2) if target in ids else 0.

def gini(x):
    x=np.sort(np.asarray(x,dtype=float));n=len(x)
    return ((2*np.arange(1,n+1)-n-1)*x).sum()/(n*x.sum()) if n and x.sum() else 0.

def paired(a,b,boot):
    d=np.asarray(a)-np.asarray(b);lo,hi=np.quantile(d[boot].mean(axis=1),[.025,.975])
    return d.mean(),lo,hi

def bar(df,label,metric,path,title):
    d=df.sort_values(metric)
    fig,ax=plt.subplots(figsize=(9,max(3.5,.36*len(d)+1.4)))
    bars=ax.barh(d[label],d[metric],color="#317d87")
    ax.bar_label(bars,fmt="%.4g",padding=3,fontsize=8)
    ax.margins(x=.2);ax.set(title=title,xlabel=metric)
    fig.tight_layout();fig.savefig(path,dpi=160);plt.close(fig)

def bandits():
    """Synthetic stationary Bernoulli rewards; shared random reward tables per seed."""
    truth=np.array([.05,.08,.12,.18,.25,.35]);T=1000;rows=[]
    for seed in range(30):
        rng=np.random.default_rng(seed);reward=rng.random((T,len(truth)))<truth
        for method in ("greedy","epsilon_0.1","ucb1","thompson"):
            policy=np.random.default_rng(seed+10000);wins=np.zeros(len(truth));count=np.zeros(len(truth));reg=0.;total=0
            for t in range(T):
                avg=np.divide(wins,count,out=np.zeros_like(wins),where=count>0)
                if method=="thompson": arm=int(np.argmax(policy.beta(wins+1,count-wins+1)))
                elif method=="ucb1":arm=int(np.argmax(np.where(count==0,np.inf,avg+np.sqrt(2*np.log(t+1)/np.maximum(count,1)))))
                elif method=="epsilon_0.1" and policy.random()<.1:arm=int(policy.integers(len(truth)))
                else:arm=int(np.argmax(avg))
                r=reward[t,arm];wins[arm]+=r;count[arm]+=1;total+=r;reg+=truth.max()-truth[arm]
                if (t+1)%50==0:rows.append((seed,method,t+1,reg,total))
    return pd.DataFrame(rows,columns=["seed","method","round","expected_regret","reward"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--catalog",type=int,default=10000);p.add_argument("--queries",type=int,default=450);args=p.parse_args()
    if args.catalog<2500 or args.queries<1:p.error("catalog >=2500 and queries >0")
    out=Path(f"experiments/results/sprint_journey_c{args.catalog}_q{args.queries}");out.mkdir(parents=True,exist_ok=True)
    archive=get_archive();c=load_corpus(archive,args.catalog,args.queries,endpoint_catalog_size=2500)
    panel=c.validation;n=len(c.songs);R=c.interactions;pop=c.popularity;artists=np.asarray(c.artists)
    if not panel or n!=args.catalog:raise RuntimeError("Invalid cohort or catalog")
    rng=np.random.default_rng(42);boot=rng.integers(len(panel),size=(1500,len(panel)))
    (out/"eda.json").write_text(json.dumps(c.summary,indent=2)+"\n")
    retr=OfflineRetrieval(c,100)
    # Days 1–3: isolate budget, lexical zero-score backfill, and graph/text fusion.
    retrieval=[];pools=[];retr_hits={}
    for k in (50,100,200,500):
        for method in ("random","popularity","opener","graph","tfidf","bm25","graph_bm25","positive_graph_bm25"):
            per=[];times=[]
            for a,b,t,d in panel:
                start=perf_counter();query=[];hits=[]
                for slot,target in enumerate((b,t)):
                    ex=(a,d)
                    if method=="random":
                        s=np.random.default_rng(np.random.SeedSequence([42,a,d,slot])).random(n)
                        ids=topk(s,k,ex);rel=s[ids]
                    elif method=="popularity":
                        ids=topk(pop,k,ex);rel=pop[ids]
                    elif method in ("graph","opener"):
                        s=retr.graph(a,d,slot,method=="graph");ids=topk(s,k,ex);rel=s[ids]
                    elif method in ("tfidf","bm25"):
                        s=retr.text(a,d,slot,method);ids=topk(s,k,ex);rel=s[ids]
                    else:
                        gs=retr.graph(a,d,slot);ls=retr.text(a,d,slot,"bm25")
                        if method=="positive_graph_bm25":ls[ls<=0]=-np.inf
                        ids,rel=fuse(topk(gs,2*k,ex),topk(ls,2*k,ex),n,k,ex)
                    query.append((ids,rel));hits.append(target in ids)
                if k==100 and method=="graph_bm25":pools.append(query)
                per.append(np.mean(hits));times.append((perf_counter()-start)*1000)
            retr_hits[k,method]=per
            retrieval.append({"budget":k,"method":method,"recall":np.mean(per),"p95_ms":np.percentile(times,95)})
            print("retrieval",k,method,retrieval[-1]["recall"],flush=True)
    ret=pd.DataFrame(retrieval);ret.to_csv(out/"retrieval.csv",index=False)
    effects=[]
    for (k,m),v in retr_hits.items():
        delta,lo,hi=paired(v,retr_hits[k,"opener"],boot);effects.append((k,m,delta,lo,hi))
    pd.DataFrame(effects,columns=["budget","method","delta_vs_opener","ci_low","ci_high"]).to_csv(out/"retrieval_effects.csv",index=False)
    fig,ax=plt.subplots(figsize=(9,5))
    for m,d in ret.groupby("method"):ax.plot(d.budget,d.recall,marker="o",label=m)
    ax.set(xlabel="Candidates per position",ylabel="Recall",title="Days 1–3: budget and retrieval ablation");ax.legend(fontsize=8,ncol=2);fig.tight_layout();fig.savefig(out/"retrieval_budget.png",dpi=160);plt.close(fig)

    # Days 4 and 6: sparse on-demand cosine (no dense NxN allocation), UserKNN
    # proxy based only on endpoints, and latent factors trained on implicit counts.
    B=R.copy();B.data[:]=1;BT=B.T.tocsr();freq=np.asarray(B.sum(axis=0)).ravel();usernorm=np.sqrt(np.asarray(B.sum(axis=1)).ravel())
    factors={};train=[]
    with threadpool_limits(limits=1):
        for k in (16,32):
            start=perf_counter();factors[f"SVD{k}"]=normalize(TruncatedSVD(n_components=k,random_state=42).fit_transform(R.T))
            train.append((f"SVD{k}",perf_counter()-start,factors[f"SVD{k}"].nbytes))
            start=perf_counter();conf=R.copy();conf.data=1+15*np.log1p(conf.data)
            als=AlternatingLeastSquares(factors=k,regularization=1,iterations=12,use_cg=False,num_threads=1,random_state=42)
            als.fit(conf,show_progress=False);factors[f"ALS{k}"]=normalize(als.item_factors)
            train.append((f"ALS{k}",perf_counter()-start,als.item_factors.nbytes+als.user_factors.nbytes))
        # Cornac BPR: use internal matrix IDs mapped back to song IDs.
        coo=R.tocoo();triples=sorted(zip(coo.row.tolist(),coo.col.tolist(),coo.data.tolist()))
        dataset=Dataset.from_uir([(str(u),str(i),float(v)) for u,i,v in triples])
        for k in (16,32):
            start=perf_counter();model=BPR(k=k,max_iter=40,learning_rate=.03,lambda_reg=.01,seed=42,num_threads=1,verbose=False)
            model.fit(dataset);order=[dataset.iid_map[str(i)] for i in range(n)]
            factors[f"BPR{k}"]=normalize(model.i_factors[order]);train.append((f"BPR{k}",perf_counter()-start,model.i_factors.nbytes+model.u_factors.nbytes))
    pd.DataFrame(train,columns=["model","training_seconds","array_bytes"]).to_csv(out/"training.csv",index=False)
    def item_sim(anchor,ids,beta):
        overlap=(BT[ids]@B[:,anchor]).toarray().ravel()
        sim=overlap/np.maximum(np.sqrt(freq[ids]*freq[anchor]),1e-12)
        return sim if beta==0 else sim*overlap/(overlap+beta)
    def affinity(name,a,d,ids):
        if name.startswith("ItemKNN"):
            beta=int(name.split("_")[1]);return 2*item_sim(a,ids,beta)+item_sim(d,ids,beta)
        if name.startswith("UserKNN"):
            neighbors=int(name.split("_")[1])
            sim=np.asarray((2*B[:,a]+B[:,d]).toarray()).ravel()/np.maximum(usernorm,1)
            users=np.argsort(-sim,kind="stable")[:neighbors];users=users[sim[users]>0]
            return np.asarray(B[users][:,ids].T@sim[users]).ravel()
        return factors[name][ids]@(2*factors[name][a]+factors[name][d])
    names=["ItemKNN_0","ItemKNN_5","ItemKNN_20","ItemKNN_100","UserKNN_20","UserKNN_50","UserKNN_100",*factors]
    configs=[("retrieval_only",None,"rrf",1.,0.,1.)]+[(name,name,"rrf",.5,0.,1.) for name in names]
    # Cache all affinities once per request and shared candidate pool.
    cache={}
    with threadpool_limits(limits=1):
        for name in names:
            start=perf_counter();cache[name]=[(affinity(name,a,d,pool[0][0]),affinity(name,d,a,pool[1][0])) for (a,b,t,d),pool in zip(panel,pools)]
            print("affinity",name,"seconds",perf_counter()-start,flush=True)
    artist_universe=sorted(set(artists));prior=pop/pop.sum()
    metrics=[];query_scores={};cases=[]
    def evaluate(config):
        label,model,mode,weight,alpha,lam=config
        exposure=Counter();position_exposure=Counter();covered=set();slate_covered=set();q=[];exact=[];ild=[];nov=[];lat=[];depth_hits=[]
        for i,((a,b,t,d),pool) in enumerate(zip(panel,pools)):
            start=perf_counter()
            ranked=[ids if model is None else blend(ids,rel,cache[model][i][slot],mode,weight) for slot,(ids,rel) in enumerate(pool)]
            slate=pairs(*ranked,c.edges,artists,pop,20,alpha,lam);top=slate[:5]
            lat.append((perf_counter()-start)*1000)
            b10=list(dict.fromkeys(slate[:,0]))[:10];t10=list(dict.fromkeys(slate[:,1]))[:10]
            q.append(.5*(ndcg(b,b10)+ndcg(t,t10)));exact.append(any(x==b and y==t for x,y in top))
            depth_hits.append(b in ranked[0][:20] and t in ranked[1][:20])
            covered.update(b10+t10);position_exposure.update(artists[b10+t10])
            ids=top.ravel();slate_covered.update(ids);exposure.update(artists[ids])
            sets=[set(artists[row]) for row in top];dist=[1-len(x&y)/len(x|y) for x,y in combinations(sets,2)]
            ild.append(np.mean(dist) if dist else 0);nov.append(np.mean(-np.log2(prior[ids])) if len(ids) else 0)
        query_scores[label]=q
        result={"configuration":label,"model":model or "none","normalization":mode,"retrieval_weight":weight,"pop_alpha":alpha,"mmr_lambda":lam,
                "ndcg":np.mean(q),"ordered_hit5":np.mean(exact),"both_in_decoder20":np.mean(depth_hits),
                "position_coverage":len(covered)/n,"displayed_coverage":len(slate_covered)/n,
                "position_gini":gini([position_exposure[a] for a in artist_universe]),"displayed_gini":gini([exposure[a] for a in artist_universe]),
                "artist_ild":np.mean(ild),"displayed_novelty":np.mean(nov),"cached_rank_decode_p95_ms":np.percentile(lat,95)}
        metrics.append(result);print(label,result["ndcg"],flush=True)
    for cfg in configs:evaluate(cfg)
    initial=pd.DataFrame(metrics);winner=initial[initial.model!="none"].sort_values("ndcg",ascending=False).iloc[0].model
    # Day 7: normalization and alpha ablation on validation-selected challenger.
    for mode in ("minmax","zscore","rrf"):
        for weight in (0.,.25,.5,.75,1.):evaluate((f"hybrid_{mode}_{weight}",winner,mode,weight,0.,1.))
    best=pd.DataFrame(metrics).sort_values("ndcg",ascending=False).iloc[0]
    chosen=best.model if best.model!="none" else None
    # Day 5: audit actual displayed exposure, not only deduplicated position lists.
    for alpha in (0.,.1,.2,.4):
        for lam in (1.,.8,.6,.4):evaluate((f"rerank_{alpha}_{lam}",chosen,best.normalization,float(best.retrieval_weight),alpha,lam))
    result=pd.DataFrame(metrics);result.to_csv(out/"ranking.csv",index=False)
    deltas=[]
    for label,v in query_scores.items():
        mean,lo,hi=paired(v,query_scores["retrieval_only"],boot);deltas.append((label,mean,lo,hi))
    pd.DataFrame(deltas,columns=["configuration","delta_vs_retrieval_only","ci_low","ci_high"]).to_csv(out/"ranking_effects.csv",index=False)
    bar(initial,"configuration","ndcg",out/"models.png","Days 4 and 6: identical candidate pools")
    hy=result[result.configuration.str.startswith("hybrid_")]
    fig,ax=plt.subplots(figsize=(8,5))
    for mode,d in hy.groupby("normalization"):ax.plot(d.retrieval_weight,d.ndcg,marker="o",label=mode)
    ax.set(xlabel="Retrieval weight",ylabel="NDCG@10",title="Day 7: hybrid normalization");ax.legend();fig.tight_layout();fig.savefig(out/"hybrid.png",dpi=160);plt.close(fig)
    rr=result[result.configuration.str.startswith("rerank_")]
    fig,ax=plt.subplots(figsize=(8,5))
    for a,d in rr.groupby("pop_alpha"):ax.scatter(d.displayed_gini,d.ndcg,label=f"pop alpha {a:g}",s=35+80*d.artist_ild)
    ax.set(xlabel="Displayed artist Gini (lower better)",ylabel="NDCG@10",title="Day 5: displayed exposure trade-off");ax.legend();fig.tight_layout();fig.savefig(out/"exposure.png",dpi=160);plt.close(fig)
    sim=bandits();sim.to_csv(out/"bandit_simulation.csv",index=False)
    fig,ax=plt.subplots(figsize=(8,5))
    for m,d in sim.groupby("method"):
        a=d.groupby("round").expected_regret.agg(["mean","std","count"]);err=1.96*a["std"]/np.sqrt(a["count"])
        ax.plot(a.index,a["mean"],label=m);ax.fill_between(a.index,a["mean"]-err,a["mean"]+err,alpha=.15)
    ax.set(xlabel="Round",ylabel="Cumulative expected regret",title="Day 5: synthetic stationary bandit simulation");ax.legend();fig.tight_layout();fig.savefig(out/"bandits.png",dpi=160);plt.close(fig)
    # Chronological evidence document, generated from actual results only.
    bestret=ret.loc[ret.groupby("budget").recall.idxmax()]
    lines=["# Sprint 6 · Day 1–7 research journey","Rayyan Pasha · Playlist Bridge · reused validation cohort","",
           "## Day 1 — Data and baselines",f"Catalog {n:,}; curators {R.shape[0]:,}; interaction density {c.summary['density']:.3%}; hidden catalog availability {c.summary['hidden_catalog_fraction']:.2%}.",
           "Random and popularity establish minimum references. Prior EDA and catalog reports remain in the dashboard.","",
           "## Days 2–3 — Content and retrieval",table(bestret),"![Candidate budget sweep](retrieval_budget.png)",
           "Compare lexical-only, graph-only, hybrid and positive-match-only variants. See retrieval.csv and paired effects for all rows. These are local exact methods, not actual AWS services.","",
           "## Days 4 and 6 — Memory and latent models",table(initial[["configuration","ndcg","ordered_hit5","position_coverage","displayed_gini"]]),"![Shared-candidate model tournament](models.png)",
           "UserKNN is an endpoint-conditioned proxy, not a known-user experiment. Item similarities are computed on demand. SVD is truncated spectral factorization, ALS uses confidence-weighted implicit observations, BPR optimizes pairwise ranking. Explicit-rating RMSE is inappropriate here.","",
           "## Day 5 — Exposure and exploration",table(rr[["configuration","ndcg","artist_ild","displayed_gini","displayed_coverage"]]),"![Displayed exposure](exposure.png)",
           "![Synthetic bandit regret](bandits.png)","Bandit rewards are simulated, not real listener feedback; popularity scaling is not causal IPS.","",
           "## Day 7 — Hybrid integration",table(hy[["configuration","ndcg","ordered_hit5"]]),"![Hybrid weight sweep](hybrid.png)",
           f"Validation-selected ranking challenger: {winner}. Best observed pre-reranking configuration: {best.configuration}.",
           "## Decisions and limitations","- These are exploratory validation results, not independent confirmation. Preserve all failures and compare paired intervals.",
           "- Cached rank/decode timing excludes retrieval and affinity computation; it is not full serving latency.",
           "- Investigate misses at retrieval, rank-depth and pair-decoder stages before drawing conclusions.",
           "- Original charter still requires AWS ingestion, real cold-start tests, actual exposure logging and deployed p95. No simulated reward or projected latency substitutes for these.",
           "- Next: inspect the measured outputs, write evidence-based decisions, then evaluate a frozen configuration on a fresh cohort."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"data_sha256":file_hash(archive),"panel_sha256":hashlib.sha256(json.dumps(panel).encode()).hexdigest(),"catalog":n,"queries":len(panel),"python":platform.python_version(),"machine":platform.machine(),"seed":42,"scope":"validation only; bandits synthetic"},indent=2)+"\n")
    print("SUCCESS:",out,flush=True)

if __name__=="__main__":main()
