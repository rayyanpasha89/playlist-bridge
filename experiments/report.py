"""Generate human-readable evidence packs from actual aggregate run artifacts."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def table(df):
    def cell(x):
        if pd.isna(x): return "—"
        if isinstance(x,(float,np.floating)): return f"{x:.5g}"
        return str(x).replace("|","\\|").replace("\n"," ")
    cols=list(df.columns)
    return "\n".join(["| "+" | ".join(cols)+" |",
                       "| "+" | ".join("---" for _ in cols)+" |"]+
                      ["| "+" | ".join(cell(x) for x in row)+" |" for row in df.itertuples(index=False,name=None)])

def bar(df,label,metric,path,title,xlabel=None,lower=False):
    d=df.sort_values(metric,ascending=lower)
    fig,ax=plt.subplots(figsize=(8,max(3,len(d)*.43+1.2)))
    bars=ax.barh(d[label].astype(str),d[metric],color="#527A9B")
    ax.bar_label(bars,fmt="%.4g",padding=3,fontsize=8)
    ax.margins(x=.18)
    ax.set(xlabel=xlabel or metric,title=title)
    ax.spines[["top","right"]].set_visible(False)
    fig.tight_layout();fig.savefig(path,dpi=180);plt.close(fig)

def scatter(df,x,y,label,path,title):
    fig,ax=plt.subplots(figsize=(8,5))
    ax.scatter(df[x],df[y],c="#287F78")
    for _,r in df.iterrows():
        ax.annotate(str(r[label]),(r[x],r[y]),xytext=(4,4),textcoords="offset points",fontsize=8)
    ax.set(xlabel=x,ylabel=y,title=title);ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(path,dpi=180);plt.close(fig)

def read(path,name):
    file=path/name
    if not file.exists(): raise FileNotFoundError(f"Incomplete experiment: {file}")
    return pd.read_csv(file)

def day6(path):
    m=read(path,"pilot_metrics.csv").rename(columns={"Unnamed: 0":"Model"})
    boot=read(path,"paired_bootstrap.csv")
    storage=read(path,"storage_projection.csv")
    latency=read(path,"scoring_latency.csv")
    fold=read(path,"fold_in.csv")
    norms=read(path,"factor_norm_audit.csv")
    sweep=read(path,"rerank_validation.csv")
    meta=json.loads((path/"run_metadata.json").read_text())
    lines=["# Day 6 — Capstone trade-offs","Rayyan Pasha · Playlist Bridge","",
           "## Setup and reproducibility",
           f"Catalog: {meta['catalog']:,} tracks; curators: {meta['curators']:,}; test queries: {meta['test_queries']}.",
           f"Code commit: `{meta['git_commit']}`; dataset SHA-256: `{meta['data_sha256']}`.",
           f"Python {meta['python']}; {meta['platform']} / {meta['machine']}.","",
           "## Model tournament — held-out historical pilot panel",table(m),"",
           "![Ranking quality](ndcg.png)","![Accuracy and coverage](accuracy_coverage.png)","",
           "## Q1 — Storage and scoring latency",
           "Analytical model-array estimates; not measured process RAM. The 100x kernel uses synthetic arrays, not a trained 100x catalog.",
           table(storage.drop(columns=["Unnamed: 0"],errors="ignore")),"",
           table(latency.drop(columns=["Unnamed: 0"],errors="ignore")),"",
           "![Current pilot local latency](local_latency.png)",
           "Local pilot timing includes retrieval and pair decoding; kernel timings above isolate scoring. Neither measures EC2 end-to-end latency.","",
           "## Q2 — Updating and cold start",
           table(fold.drop(columns=["Unnamed: 0"],errors="ignore")),
           "Folding-in uses known endpoints as a simulated profile; no claim of real new-user or new-song performance. Proposed fallback: metadata retrieval when collaborative factors are missing, endpoint/transition scoring when available, popularity as a last resort; refresh global factors in batch.","",
           "## Q3 — Objective alignment",
           "Playlist membership is implicit feedback, not star ratings. WMF/ALS uses confidence weighting; BPR optimizes pairwise preference. RMSE is not a valid capstone metric without ratings. A lower RMSE on a rating task does not guarantee better top-K ranking.","",
           "## Q4 — Exposure and reranking",
           table(norms.drop(columns=["Unnamed: 0"],errors="ignore")),
           "Factor-norm correlations are diagnostics, not causal evidence of bias. Popularity scaling is a heuristic, not causal IPS. The current ALS affinity uses normalized factors.",
           "![Validation reranking trade-off](rerank_tradeoff.png)","",
           "## Statistical evidence",table(boot.drop(columns=["Unnamed: 0"],errors="ignore")),""]
    best=m.loc[m["NDCG@10"].idxmax()]
    cov=m.loc[m["Coverage@10"].idxmax()]
    lines += ["## Findings and decision log",
              f"- Highest observed test NDCG: **{best.Model}**, {best['NDCG@10']:.5f}. This is descriptive, not a new model selection.",
              f"- Highest observed coverage: **{cov.Model}**, {cov['Coverage@10']:.2%}.",
              "- Inspect paired confidence intervals before interpreting small differences.",
              "- Choose new reranking parameters using validation only; reserve an untouched confirmation cohort.",
              "- Investigate candidate and catalog constraints before escalating ranker complexity.",
              "- Review whether the fixed exposure metric measures the actual displayed top-five bridges.",
              "", "## Limitations"]+["- "+x for x in meta["notes"]]
    bar(m,"Model","NDCG@10",path/"ndcg.png","Held-out ranking quality")
    scatter(m,"Coverage@10","NDCG@10","Model",path/"accuracy_coverage.png","Accuracy–coverage trade-off")
    bar(m,"Model","Local p95 ms",path/"local_latency.png","Local pilot latency",lower=True)
    fig,ax=plt.subplots(figsize=(8,5))
    for alpha,d in sweep.groupby("popularity_alpha"):
        ax.scatter(d["Artist Gini"],d["NDCG@10"],label=f"pop alpha={alpha:g}")
        for _,r in d.iterrows():
            ax.annotate(f"λ={r.mmr_lambda:g}",(r["Artist Gini"],r["NDCG@10"]),fontsize=7)
    ax.set(xlabel="Artist Gini (lower better)",ylabel="Validation NDCG@10",title="Reranking trade-off — validation only")
    ax.legend(fontsize=8);fig.tight_layout();fig.savefig(path/"rerank_tradeoff.png",dpi=180);plt.close(fig)
    return lines

def retrieval(path):
    m=read(path,"retrieval_metrics.csv")
    effects=read(path,"paired_effects.csv")
    eda=json.loads((path/"eda.json").read_text())
    best=m.loc[m.recall.idxmax()]
    lines=["# EDA and candidate retrieval — validation report","Rayyan Pasha · Playlist Bridge","",
           "## Data audit",f"Catalog: {eda['catalog_size']:,}; training catalog universe: {eda['full_training_catalog']:,}; curators: {eda['curators']:,}.",
           f"Interaction density: {eda['density']:.3%}; hidden positions inside catalog: {eda['hidden_catalog_fraction']:.2%}.",
           f"Directed edges: {eda['directed_edges']:,}; tracks missing metadata: {eda['tracks_missing_metadata']:,}.",
           f"Code: `{eda['git_commit']}`; source hash: `{eda['data_sha256']}`.",
           "![Long tail](popularity.png)","","## Candidate retrieval comparison",table(m),
           "![Recall comparison](retrieval_recall.png)","","## Paired changes versus opener-only",table(effects),"",
           "![Recall-latency trade-off](recall_latency.png)","","## Findings",
           f"- Highest observed validation recall: **{best.method}** ({best.recall:.2%}), local p95 {best.p95_ms:.3f} ms.",
           "- A positive point estimate is not conclusive when its paired interval spans zero.",
           "- Compare methods on identical candidate budgets and query panels; larger catalogs need a common cohort for cross-catalog conclusions.",
           "- Exact local lexical/graph search is not a deployed OpenSearch/Neptune measurement.",
           "- Next decision: inspect channel complementarity and catalog misses before selecting a retrieval strategy."]
    scatter(m,"p95_ms","recall","method",path/"recall_latency.png","Validation recall versus local latency")
    return lines

def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    args=p.parse_args()
    path=args.run
    if (path/"pilot_metrics.csv").exists(): lines=day6(path)
    elif (path/"retrieval_metrics.csv").exists(): lines=retrieval(path)
    else: p.error("Expected a completed Day 6 or retrieval run directory")
    (path/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Report:",path/"REPORT.md")
if __name__=="__main__":
    main()
