"""EXP-00/01/02/03/05/06/13: reproducible EDA and local retrieval tournament."""
import argparse
import json
import platform
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive, load_corpus, file_hash
from retrieval.offline import OfflineRetrieval

METHODS=("random","popularity","opener","graph","tfidf","bm25",
         "tfidf+bm25","graph+tfidf","graph+bm25","graph+tfidf+bm25")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--catalog",type=int,default=2500)
    parser.add_argument("--queries",type=int,default=450)
    parser.add_argument("--budget",type=int,default=100)
    args=parser.parse_args()
    if args.catalog<4 or args.queries<1 or args.budget<1:
        parser.error("catalog >= 4; queries and budget > 0")
    out=Path(f"experiments/results/retrieval_c{args.catalog}_q{args.queries}_k{args.budget}")
    out.mkdir(parents=True,exist_ok=True)
    archive=get_archive()
    print("Loading training data and validation panel",flush=True)
    corpus=load_corpus(archive,args.catalog,args.queries)
    if not corpus.validation:
        raise RuntimeError("No eligible validation queries")
    summary={**corpus.summary,"data_sha256":file_hash(archive),"git_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
             "python":platform.python_version(),"platform":platform.system(),"machine":platform.machine(),
             "scope":"validation only; train-derived artist/title metadata; local exact retrieval"}
    (out/"eda.json").write_text(json.dumps(summary,indent=2)+"\n")
    np.savez_compressed(Path("data/raw")/"eda_local_arrays.npz",popularity=corpus.popularity)
    fig,ax=plt.subplots()
    ax.loglog(np.arange(1,len(corpus.popularity)+1),np.sort(corpus.popularity)[::-1])
    ax.set(xlabel="Training track popularity rank",ylabel="Distinct training playlists",title="Catalog long tail")
    fig.savefig(out/"popularity.png",dpi=150);plt.close(fig)
    retriever=OfflineRetrieval(corpus,args.budget)
    rows=[]; detail={}
    with threadpool_limits(limits=1):
        for method in METHODS:
            hits=[]; elapsed=[]; covered=set()
            a,_,_,d=corpus.validation[0]
            retriever.retrieve(a,d,0,method)
            for a,b,c,d in corpus.validation:
                start=perf_counter()
                left=retriever.retrieve(a,d,0,method)
                right=retriever.retrieve(a,d,1,method)
                elapsed.append((perf_counter()-start)*1000)
                covered.update(left);covered.update(right)
                hits.append(.5*(int(b in left)+int(c in right)))
            detail[method]=np.array(hits)
            rows.append({"method":method,"candidate_budget":retriever.k,"queries":len(hits),
                         "recall":np.mean(hits),"candidate_coverage":len(covered)/len(corpus.songs),
                         **{f"p{p}_ms":np.percentile(elapsed,p) for p in (50,95,99)}})
            print(rows[-1],flush=True)
    results=pd.DataFrame(rows)
    results.to_csv(out/"retrieval_metrics.csv",index=False)
    rng=np.random.default_rng(42)
    samples=rng.integers(len(corpus.validation),size=(1500,len(corpus.validation)))
    contrasts=[]
    for method in METHODS:
        delta=detail[method]-detail["opener"]
        low,high=np.quantile(delta[samples].mean(axis=1),[.025,.975])
        contrasts.append({"method":method,"reference":"opener","delta":delta.mean(),"ci_low":low,"ci_high":high})
    pd.DataFrame(contrasts).to_csv(out/"paired_effects.csv",index=False)
    fig,ax=plt.subplots(figsize=(8,5))
    ordered=results.sort_values("recall")
    ax.barh(ordered.method,ordered.recall)
    ax.set(xlabel="Validation candidate recall",title="Local retrieval tournament")
    fig.tight_layout();fig.savefig(out/"retrieval_recall.png",dpi=150);plt.close(fig)
    print("SUCCESS:",out,flush=True)

if __name__=="__main__":
    main()
