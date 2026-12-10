"""P2 backend parity and request benchmark. No individual songs/IDs in public outputs."""
import argparse
import json
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from retrieval.application import load_application,POLICIES
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from experiments.report import table

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    start=perf_counter();app=load_application(args.device,allow_classical_fallback=False);load_seconds=perf_counter()-start
    out=Path("experiments/results/app_integration_v1_"+args.device)
    if (out/"run_metadata.json").exists():raise FileExistsError("Completed run already exists")
    cases=[(0,1),(0,100),(100,2500),(2500,10000),(10000,25000),(25000,50000)]
    rows=[]
    for policy in POLICIES:
        for budget in (100,500):
            for penalty in ((0.,.25,.5) if policy=="mlp_aa_tags" else (0.,)):
                for i,(a,d) in enumerate(cases):
                    r=app.recommend(a,d,policy,budget,penalty)
                    p=pools_for(app.service,a,d,budget,policy);q=order_pairs(p,100)
                    if penalty:q=artist_mmr(q,app.artists,penalty)
                    if r["candidate_ids"]!=[x.tolist() for x in p] or [x["tracks"][1:3] for x in r["bridges"]]!=q[:5].tolist():raise ValueError("Serving/evaluator policy mismatch")
                    for bridge in r["bridges"]:
                        assert len(set(bridge["tracks"]))==4 and bridge["tracks"][0]==a and bridge["tracks"][-1]==d
                        for ev in bridge["evidence"]:
                            if policy in ("mlp_aa_tags","aa_tags"):
                                assert ev["rrf_contributions"] and all(np.isclose(ev["rrf_contributions"][ch],1/(60+rank)) for ch,rank in ev["channel_ranks"].items())
                    rows.append({"case":i+1,"policy":policy,"budget":budget,"diversity":penalty,"valid_bridges":len(r["bridges"]),"parity":True})
    if not app.search(app.labels[0],30):raise ValueError("Known-track search failed")
    if app.search("zzzzzzzzzz_nonexistent_test"):raise ValueError("Unexpected search result")
    for a,d in ((0,0),(-1,1),(0,app.service.n)):
        try:app.recommend(a,d)
        except ValueError:pass
        else:raise ValueError("Invalid endpoints accepted")
    # Warm request timing, deterministic diverse endpoints from original dev panel.
    # No target labels read here; repeats are not an independent quality test.
    panel=app.service.c.validation
    bench=[]
    for i,(a,_,_,d) in enumerate(panel[:200]):
        r=app.recommend(a,d,"mlp_aa_tags",100,.25)
        if len(r["bridges"])!=5:raise ValueError("Expected five valid alternatives on warm benchmark")
        bench.append(r["timing"])
    if len(bench)!=200:raise ValueError("Expected 200 warm requests")
    m=pd.DataFrame(rows);t=pd.DataFrame(bench)
    timing=pd.DataFrame([{"stage":col,"p50_ms":t[col].quantile(.5),"p95_ms":t[col].quantile(.95),"p99_ms":t[col].quantile(.99)} for col in t])
    diag={"catalog_rows":app.service.n,"model_device":app.device,"initial_load_seconds":load_seconds,"policy_parity_cases":len(m),"cases_with_five_bridges":int((m.valid_bridges==5).sum()),"warm_requests":len(t),"invalid_endpoint_cases_rejected":3,"browser_tested":False}
    out.mkdir(parents=True,exist_ok=True);m.to_csv(out/"smoke.csv",index=False);timing.to_csv(out/"latency.csv",index=False)
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":app.catalog_sha256,"snapshot_manifest_sha256":app.snapshot_sha256,"scope":"local backend only; no new quality scores"},indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# P2 — Local application integration","Shared policy parity, actual channel evidence and local request timing.",table(pd.DataFrame(diag.items(),columns=["check","value"])),table(timing),"Six deterministic endpoint pairs, each evaluated across all supported policies and budgets; MMR only for neural hybrid. Candidate and displayed pair arrays compared directly with P1 functions. Two hundred warm development endpoint requests with fixed MLP/K100/MMR. No hidden target scores, no browser/network or cloud timing. Manual browser smoke still required."])+ "\n")
    print(diag);print(timing.to_string(index=False));print("SUCCESS:",out)
if __name__=="__main__":main()
