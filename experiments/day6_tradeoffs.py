"""Day 6 reproducible trade-off audit. Run from repo root with Python 3.12.

Uses the existing notebook's training-only pipeline, not its saved outputs.
Only aggregated results are written. The 100x workload is synthetic.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("MPLBACKEND", "Agg")
import hashlib
import json
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT = ROOT / "experiments/results/day6_tradeoffs"
OUT.mkdir(parents=True, exist_ok=True)
NOTEBOOK = ROOT / "notebooks/Playlist_Bridge_Day6_Comparisons.ipynb"

def main():
    nb = json.loads(NOTEBOOK.read_text())
    ns = {"__name__": "__main__", "raw_factors": {}}
    # Execute source cells, not saved outputs. Retain raw latent factors for audits.
    for index in (1, 3, 5, 7, 9, 11, 13, 15):
        code = "".join(nb["cells"][index]["source"])
        if index == 9:
            old = "return normalize(factors)"
            assert code.count(old) == 1, "Notebook changed; review factor hook."
            code = code.replace(old, 'raw_factors[method, k] = (factors.copy(), model.user_factors.copy() if method == "Implicit ALS" else None)\n    return normalize(factors)')
        if index == 15:
            code = code.split("fig, axes =")[0]
        print(f"Executing notebook cell {index}", flush=True)
        exec(compile(code, f"{NOTEBOOK.name}:cell-{index}", "exec"), ns)
    import numpy as np
    import pandas as pd
    from threadpoolctl import threadpool_limits

    def save(frame, name):
        frame.to_csv(OUT / name, index=True)
        print(name, "\n", frame.to_string(), flush=True)

    n, users = ns["n"], ns["R"].shape[0]
    selected = ns["selection"]
    als_k = int(selected[selected.Model == "Implicit ALS"].sort_values(
        ["Validation NDCG@10", "Factors"], ascending=[False, True]).iloc[0].Factors)
    Q, P = ns["raw_factors"]["Implicit ALS", als_k]
    Q = Q.astype(np.float32, copy=False)
    P = P.astype(np.float32, copy=False)
    K = ns["knn"]
    save(ns["scores"], "pilot_metrics.csv")
    save(selected, "factor_selection.csv")
    save(ns["effects"], "paired_bootstrap.csv")

    # Q1: exact model array bytes, analytical projections, and actual score kernels.
    # Dense KNN at 250k would exhaust most laptops; never allocate it.
    rows = []
    for scale in (1, 100):
        m = n * scale
        for u in (users, users * scale) if scale > 1 else (users,):
            rows.append({"catalog": m, "curators": u, "factors": als_k,
                         "dense_knn_float32_bytes": m*m*4,
                         "mf_float32_bytes": (m+u)*als_k*4,
                         "scope": "estimate; model arrays only"})
    save(pd.DataFrame(rows), "storage_projection.csv")

    rng = np.random.default_rng(42)
    def timing(fn, repeats=200):
        for _ in range(10):
            fn()
        samples = []
        for _ in range(repeats):
            t = perf_counter()
            fn()
            samples.append((perf_counter()-t)*1000)
        return {f"p{p}_ms": float(np.percentile(samples,p)) for p in (50,95,99)}

    latency = []
    # Current catalog: actual trained KNN and normalized ALS factors.
    # 100x: synthetic two KNN rows and factor matrix, NOT trained at that scale.
    with threadpool_limits(limits=1):
        for scale in (1, 100):
            m = n*scale
            if scale == 1:
                knn_rows = K[:2].astype(np.float32, copy=False)
                factors = ns["base_models"]["Implicit ALS"].astype(np.float32, copy=False)
            else:
                knn_rows = rng.random((2,m), dtype=np.float32)
                factors = rng.standard_normal((m,als_k), dtype=np.float32)
                factors /= np.maximum(np.linalg.norm(factors,axis=1,keepdims=True),1e-12)
            anchors = factors[:2]
            for budget in (100, m):
                pool = rng.choice(m, size=budget, replace=False) if budget < m else np.arange(m)
                def knn_score():
                    return 2*knn_rows[0,pool] + knn_rows[1,pool]
                def mf_score():
                    return factors[pool] @ (2*anchors[0]+anchors[1])
                for label, fn in (("KNN",knn_score),("ALS",mf_score)):
                    latency.append({"catalog":m,"candidate_count":budget,"model":label,
                                    "workload":"trained arrays" if scale==1 else "synthetic arrays",
                                    **timing(fn)})
    save(pd.DataFrame(latency), "scoring_latency.csv")

    # Q2: actual online ALS folding-in against frozen factors; two known endpoint
    # choices serve as a request-time profile. This is not a real new-user cohort.
    gram = Q.T @ Q
    reg = 1.0
    def fold_in(ids):
        x = Q[np.asarray(ids)]
        c = 1 + 15*np.log1p(np.ones(len(ids),dtype=np.float32))
        return np.linalg.solve(gram + x.T @ ((c-1)[:,None]*x) + reg*np.eye(als_k),
                               x.T @ c)
    queries = ns["valid"]
    times, quality = [], []
    with threadpool_limits(limits=1):
        for a,b,c,d in queries:
            start = perf_counter()
            profile = fold_in([a,d])
            times.append((perf_counter()-start)*1000)
            pools = ns["candidates"](a,d,"Both endpoints")
            rankings = []
            for slot,pool in enumerate(pools):
                near,far = (a,d) if slot == 0 else (d,a)
                factors = ns["base_models"]["Implicit ALS"]
                affinity = 2*(factors[pool] @ factors[near]) + factors[pool] @ factors[far]
                personal = Q[pool] @ profile
                r1 = np.argsort(np.argsort(-affinity,kind="stable"),kind="stable")
                r2 = np.argsort(np.argsort(-personal,kind="stable"),kind="stable")
                base = np.arange(len(pool))
                fused = 1/(11+base)+1/(11+r1)+1/(11+r2)
                rankings.append(pool[np.argsort(-fused,kind="stable")])
            pairs = ns["make_pairs"](*rankings,False,True)
            b10,c10 = [ns["distinct_top"](col) for col in pairs.T]
            quality.append(.5*(ns["position_ndcg"](b,b10)+ns["position_ndcg"](c,c10)))
    save(pd.DataFrame([{"cohort":"validation known endpoints; simulated request profile",
                        "queries":len(queries),"fold_in_p50_ms":np.percentile(times,50),
                        "fold_in_p95_ms":np.percentile(times,95),
                        "fold_in_ndcg":np.mean(quality),
                        "endpoint_only_als_ndcg":ns["validation_scores"]["Implicit ALS"]}]),
         "fold_in.csv")

    # Q3/Q4: raw pre-normalization latent norms, not normalized factors.
    pop = ns["pop"]
    audit = []
    for (family,k),(raw,_) in ns["raw_factors"].items():
        norms = np.linalg.norm(raw,axis=1)
        audit.append({"model":family,"factors":k,"norm_mean":norms.mean(),
                      "pearson_log_pop_norm":np.corrcoef(np.log1p(pop),norms)[0,1]})
    save(pd.DataFrame(audit), "factor_norm_audit.csv")

    # Validation-only Stage 3 sweep. Popularity scaling is a heuristic, not
    # causal IPS. Apply it to nonnegative pair relevance and measure exposure.
    original = "".join(nb["cells"][7]["source"])
    start = original.index("def make_pairs(")
    pair_source = original[start:]
    assert "0.8*rel - 0.2*penalty" in pair_source
    assert "relevance[b == c] = -np.inf" in pair_source
    sweep = []
    p = pop / pop.sum()
    ns["pop_prob"] = p
    ns["clip_floor"] = float(np.quantile(p,.05))
    model = ns["base_models"][ns["winner"]] if ns["winner"] in ns["base_models"] else None
    for alpha in (0.0,0.1,0.2,0.4):
        for lam in (1.0,0.8,0.6,0.4):
            source = pair_source.replace("relevance[b == c] = -np.inf",
                "relevance = relevance / np.maximum(np.sqrt(pop_prob[b]*pop_prob[c]), clip_floor)**pop_alpha\n    relevance[b == c] = -np.inf")
            source = source.replace("0.8*rel - 0.2*penalty","mmr_lambda*rel - (1-mmr_lambda)*penalty")
            ns["pop_alpha"],ns["mmr_lambda"] = alpha,lam
            exec(compile(source,"pair_sweep","exec"),ns)
            with threadpool_limits(limits=1):
                metrics,_ = ns["evaluate"](queries,model=model,mmr=(lam != 1))
            sweep.append({"popularity_alpha":alpha,"mmr_lambda":lam,**metrics})
    save(pd.DataFrame(sweep), "rerank_validation.csv")

    metadata = {"git_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                "notebook_sha256":hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
                "data_sha256":hashlib.sha256(ns["DATA"].read_bytes()).hexdigest(),
                "python":platform.python_version(),"platform":platform.system(),
                "machine":platform.machine(),
                "packages":{p:version(p) for p in ("numpy","scipy","pandas","scikit-learn","cornac","implicit","ijson")},
                "catalog":n,"curators":users,"selected_als_factors":als_k,
                "knn_actual_array_bytes":K.nbytes,"knn_dtype":str(K.dtype),
                "als_actual_factor_bytes":P.nbytes+Q.nbytes,
                "interaction_nnz":ns["R"].nnz,
                "interaction_density":ns["R"].nnz/(n*users),
                "validation_queries":len(queries),"test_queries":len(ns["test"]),
                "notes":["100x storage projections are analytical; 100x score timings are synthetic.",
                         "Scoring kernel timing excludes retrieval, pair decoding, networking and deployment.",
                         "Folding-in is a known-endpoint profile experiment, not a true cold-start evaluation.",
                         "Rerank sweeps use validation only; historical test panel was already inspected.",
                         "No explicit ratings or valid historical exposure propensities exist.",
                         "Original MovieLens lab output and true new-song cold-start are not verified by this run."]}
    (OUT/"run_metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print("SUCCESS: aggregate results saved in", OUT.relative_to(ROOT),flush=True)

if __name__ == "__main__":
    main()
