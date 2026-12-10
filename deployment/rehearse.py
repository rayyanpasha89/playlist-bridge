"""Local deployment rehearsal: CPU/MPS parity, loopback API timing and synthetic lifecycle.
No protected evaluation, cloud requests or uploads. Report aggregate only.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import http.client
import importlib.metadata as im
import json
from pathlib import Path
import platform
import subprocess
import tempfile
from threading import Thread
from time import perf_counter
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from deployment.service import load_release,make_server,DEFAULT_BUNDLE,FREEZE_SHA
from deployment.registry import rehearsal
from data_pipeline.aotm import file_hash
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from mlops.bundle import require

OUT=Path("experiments/results/deployment_rehearsal_v1")

@contextmanager
def running(runtime):
    server=make_server(runtime);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield server.server_port
    finally:server.shutdown();thread.join();server.server_close()

def request(port,body=None,path="/recommend",content_type="application/json"):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=15)
    start=perf_counter()
    try:
        if body is None:conn.request("GET",path)
        else:conn.request("POST",path,body=body,headers={"Content-Type":content_type})
        response=conn.getresponse();data=json.loads(response.read())
        return response.status,data,(perf_counter()-start)*1000
    finally:conn.close()

def body(a,d):return json.dumps({"a":int(a),"d":int(d)}).encode()

def percentiles(values):
    x=np.asarray(values,float)
    return {key:float(np.percentile(x,p)) for key,p in (("p50",50),("p95",95),("p99",99))}

def endpoints(n,count=200):
    # Fixed deterministic, label-free requests from catalog ranks, not panel IDs.
    rng=np.random.default_rng(160);bands=[(0,2500),(2500,10000),(10000,25000),(25000,n)]
    result=[]
    for i in range(count):
        lo,hi=bands[i%4];l2,h2=bands[(i//4)%4]
        a=int(rng.integers(lo,hi));d=int(rng.integers(l2,h2))
        if d==a:d=(d+1)%n
        result.append((a,d))
    return result

def signature(r):return (r["candidate_digest"],r["bridges"])

def benchmark(runtime,queries):
    with running(runtime) as port:
        status,health,_=request(port,path="/health");require(status==200 and health["status"]=="ready","Health failure")
        # Baseline direct policy on 24 deterministic endpoints; verify same response via API.
        for a,d in queries[:24]:
            r=runtime.recommend({"a":a,"d":d})
            status,api,_=request(port,body(a,d))
            require(status==200 and signature(r)==signature(api),"Direct/HTTP parity failure")
            with threadpool_limits(limits=1):
                p=pools_for(runtime.service,a,d,100,"mlp_aa_tags")
                expected=artist_mmr(order_pairs(p,100),runtime.artists,.25)[:5]
            require(api["bridges"]==[[a,int(b),int(c),d] for b,c in expected],"Frozen policy mismatch")
        invalid=[(b"not-json","/recommend","application/json",400),(body(1,1),"/recommend","application/json",400),
            (body(-1,2),"/recommend","application/json",400),(body(0,runtime.service.n),"/recommend","application/json",400),
            (b'{"a":true,"d":2}',"/recommend","application/json",400),
            (b'{"a":0,"d":2,"k":500}',"/recommend","application/json",400),
            (b"x"*1025,"/recommend","application/json",413),(body(0,2),"/recommend","text/plain",415),
            (body(0,2),"/unknown","application/json",404)]
        for raw,path,ctype,expected in invalid:
            status,_,_=request(port,raw,path,ctype);require(status==expected,"Invalid request accepted or wrong status")
        # Warm sequential round trips, no connection reuse; no dashboard/UI or external network.
        before=runtime.counters.copy();responses=[];http=[];compute=[]
        for a,d in queries:
            status,r,ms=request(port,body(a,d));require(status==200,"Warm API failure")
            require(r["release"]==runtime.spec["release_id"] and all(x[0]==a and x[-1]==d and len(set(x))==4 for x in r["bridges"]),"Invalid bridge")
            responses.append(r);http.append(ms);compute.append(r["compute_ms"])
        seq={k:runtime.counters[k]-before[k] for k in ("success","underfilled_requests","candidate_slots","internal_errors")}
        require(seq["success"]==len(queries) and seq["internal_errors"]==0,"Unexpected metrics")
        # Small bounded contention probe: serial server, four clients, 40 requests.
        start=perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            concurrent=list(pool.map(lambda q:request(port,body(*q)),queries[:40]))
        elapsed=perf_counter()-start
        require(all(s==200 and signature(r)==signature(responses[i]) for i,(s,r,_) in enumerate(concurrent)),"Concurrent parity failure")
        status,health,_=request(port,path="/health");require(status==200 and health["counters"]["rejected"]==len(invalid),"Counter mismatch")
    return responses,{"device":runtime.device,"requests":len(queries),"api_parity_cases":24,"invalid_requests_rejected":len(invalid),
                      "concurrent_requests":40,"concurrent_clients":4,"concurrent_p95_ms":percentiles([ms for _,_,ms in concurrent])["p95"],
                      "concurrent_throughput_rps":40/elapsed,"http_ms":percentiles(http),"compute_ms":percentiles(compute),
                      "candidate_fill_fraction":seq["candidate_slots"]/(len(queries)*200),"underfilled_requests":seq["underfilled_requests"]}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--bundle",type=Path,default=DEFAULT_BUNDLE);args=ap.parse_args()
    require(not OUT.exists(),"Preserve completed or partial rehearsal")
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Tracked worktree must be clean")
    import torch
    require(torch.backends.mps.is_available(),"This comparison requires MPS and CPU")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    OUT.mkdir(parents=True)
    runtimes={};timings={};responses={}
    for device in ("cpu","mps"):
        print("Verified bundle load",device,flush=True);start=perf_counter()
        rt=load_release(args.bundle,device);load_ms=(perf_counter()-start)*1000
        runtimes[device]=rt
        q=endpoints(rt.service.n)
        print("API rehearsal",device,flush=True)
        responses[device],timings[device]=benchmark(rt,q);timings[device]["verified_load_ms"]=load_ms
    # Compare scores, exact candidate orders and displayed sequences without test labels.
    errs=[]
    with threadpool_limits(limits=1):
        for a,d in q[:24]:
            x=runtimes["cpu"].service.snapshot.scores(a,d);y=runtimes["mps"].service.snapshot.scores(a,d)
            require(np.isfinite(x).all() and np.isfinite(y).all(),"Nonfinite scores")
            errs.append(float(np.max(np.abs(x-y))))
    cp,mp=responses["cpu"],responses["mps"]
    candidate_equal=sum(x["candidate_digest"]==y["candidate_digest"] for x,y in zip(cp,mp))
    displayed_equal=sum(x["bridges"]==y["bridges"] for x,y in zip(cp,mp))
    overlaps=[]
    for x,y in zip(cp,mp):
        a={tuple(p) for p in x["bridges"]};b={tuple(p) for p in y["bridges"]}
        overlaps.append(len(a&b)/max(1,len(a|b)))
    with tempfile.TemporaryDirectory() as tmp:lifecycle=rehearsal(Path(tmp))
    diag={"queries_per_device":len(q),"cpu_mps_candidate_order_matches":candidate_equal,
          "cpu_mps_display_order_matches":displayed_equal,"display_pair_jaccard_mean":float(np.mean(overlaps)),
          "max_neural_score_abs_error_24_queries":max(errs),
          "exact_cross_device_parity":candidate_equal==displayed_equal==len(q),
          "synthetic_lifecycle":lifecycle,"cloud_tested":False,"protected_panel_scored":False}
    # Mismatch is valid evidence, not automatic promotion; preserve release.
    (OUT/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (OUT/"timing.json").write_text(json.dumps(timings,indent=2)+"\n")
    rows=[]
    for device,v in timings.items():
        rows.append({"device":device,"load_ms":v["verified_load_ms"],"http_p50_ms":v["http_ms"]["p50"],
                     "http_p95_ms":v["http_ms"]["p95"],"http_p99_ms":v["http_ms"]["p99"],
                     "compute_p95_ms":v["compute_ms"]["p95"],"four_client_p95_ms":v["concurrent_p95_ms"],
                     "four_client_rps":v["concurrent_throughput_rps"],"underfilled":v["underfilled_requests"],"fill":v["candidate_fill_fraction"]})
    pd.DataFrame(rows).to_csv(OUT/"metrics.csv",index=False)
    from experiments.report import table
    (OUT/"REPORT.md").write_text("\n".join(["# P9a — Local deployment rehearsal",table(pd.DataFrame(rows)),
        table(pd.DataFrame([{"check":k,"value":str(v)} for k,v in diag.items()])),
        "Fixed frozen release; CPU and MPS on same Mac. 24 direct/HTTP parity cases and nine invalid requests per device, 200 warm sequential loopback requests per device, four-client/40-request contention probe on serial reference server. Cross-device exact candidate order and displayed order compared; mismatch blocks a claim of exact portable parity. No protected labels read or scored. Synthetic pointer rollback is not rollback between two trained models. Loopback timings exclude cloud/network distance and are not the deployed charter latency. Reference server is loopback-only, unauthenticated and not production-hardened. No AWS provision/upload."])+ "\n")
    env={name:im.version(name) for name in ("numpy","scipy","pandas","scikit-learn","torch","ijson","threadpoolctl")}
    (OUT/"run_metadata.json").write_text(json.dumps({"commit":commit,"freeze_sha256":FREEZE_SHA,"bundle_manifest_sha256":file_hash(args.bundle/"manifest.json"),
        "python":platform.python_version(),"platform":platform.system(),"architecture":platform.machine(),"packages":env,
        "scope":"local label-free deployment rehearsal; no cloud; no final evaluation"},indent=2)+"\n")
    print(json.dumps(diag,indent=2));print("SUCCESS:",OUT,flush=True)
if __name__=="__main__":main()
