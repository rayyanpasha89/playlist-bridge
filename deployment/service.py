"""Loopback-only reference inference API. No cloud, no test labels, no public binding."""
import argparse
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import file_hash
from mlops.bundle import load_bundle,require
from retrieval.release_policy import pools_for,order_pairs,artist_mmr

FREEZE=Path("experiments/results/release_freeze_v1/run_metadata.json")
FREEZE_SHA="0f4d2b3427007569244fa332eca2307af35eb451f23040784cdc0a95cbdce2b4"
DEFAULT_BUNDLE=Path("data/processed/pipeline_bundles/warm_v1_772dbdc9a7f4_mps")
MAX_BODY=1024

def load_release(bundle=DEFAULT_BUNDLE,device="cpu"):
    import torch
    require(device in ("cpu","mps"),"Unsupported device")
    require(device!="mps" or torch.backends.mps.is_available(),"MPS unavailable")
    torch.set_num_threads(8)
    require(file_hash(FREEZE)==FREEZE_SHA,"Frozen manifest mismatch")
    f=json.loads(FREEZE.read_text())
    for path,digest in f["code_hashes"].items():
        require(file_hash(Path(path))==digest,"Frozen implementation mismatch: "+path)
    spec=f["policy"]
    require(spec["policy"]=="mlp_aa_tags" and spec["candidate_budget"]==100 and spec["decoder_depth"]==100
            and spec["artist_mmr"]==.25 and spec["popularity_alpha"]==0,"Unexpected release policy")
    svc,meta=load_bundle(bundle,f["bundle_manifest_sha256"],device)
    require(meta["catalog_sha256"]==f["catalog_sha256"],"Frozen catalog mismatch")
    return Runtime(svc,spec,device)

def digest_pools(pools):
    return hashlib.sha256(json.dumps([p.tolist() for p in pools],separators=(",",":")).encode()).hexdigest()

class Runtime:
    def __init__(self,service,spec,device):
        self.service=service;self.spec=spec;self.device=device
        self.artists=[str(a).strip().casefold() or "unknown" for a in service.c.artists]
        self.counters=Counter()
    def recommend(self,body):
        if not isinstance(body,dict) or set(body)!={"a","d"}:raise ValueError("Expected exactly a and d")
        a,d=body["a"],body["d"]
        if type(a) is not int or type(d) is not int or not (0<=a<self.service.n and 0<=d<self.service.n) or a==d:
            raise ValueError("Distinct in-catalog integer endpoints required")
        start=perf_counter();s=self.spec
        with threadpool_limits(limits=1):
            p=pools_for(self.service,a,d,s["candidate_budget"],s["policy"])
            r=artist_mmr(order_pairs(p,s["decoder_depth"]),self.artists,s["artist_mmr"])
            bridges=[[a,int(b),int(c),d] for b,c in r[:5]]
        if any(len(set(x))!=4 for x in bridges):raise RuntimeError("Invalid recommendation")
        ms=(perf_counter()-start)*1000
        self.counters["success"]+=1
        self.counters["underfilled_requests"]+=int(len(bridges)<5)
        self.counters["candidate_slots"]+=sum(map(len,p))
        return {"release":s["release_id"],"bridges":bridges,"candidate_counts":list(map(len,p)),
                "candidate_digest":digest_pools(p),"compute_ms":ms}
    def health(self):
        return {"status":"ready","release":self.spec["release_id"],"device":self.device,
                "catalog_rows":self.service.n,"counters":dict(self.counters)}

class Handler(BaseHTTPRequestHandler):
    # Serial reference server only: bounded body, socket timeout, sanitized errors.
    def setup(self):
        self.request.settimeout(5)
        super().setup()
    def log_message(self,*args):pass
    @property
    def runtime(self):return self.server.runtime
    def send_json(self,status,body):
        raw=json.dumps(body,separators=(",",":"),allow_nan=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)))
        self.end_headers();self.wfile.write(raw)
    def reject(self,status,message):
        self.runtime.counters["rejected"]+=1
        self.send_json(status,{"error":message})
    def do_GET(self):
        if self.path=="/health":self.send_json(200,self.runtime.health())
        else:self.reject(404,"Not found")
    def do_POST(self):
        if self.path!="/recommend":return self.reject(404,"Not found")
        if self.headers.get("Transfer-Encoding"):return self.reject(400,"Transfer encoding unsupported")
        if self.headers.get_content_type()!="application/json":return self.reject(415,"JSON required")
        try:n=int(self.headers.get("Content-Length","-1"))
        except ValueError:return self.reject(400,"Invalid length")
        if n<0:return self.reject(400,"Invalid length")
        if n>MAX_BODY:return self.reject(413,"Request too large")
        try:
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError("Incomplete body")
            body=json.loads(raw)
            # Separate client input validation from internal failures.
            if not isinstance(body,dict) or set(body)!={"a","d"}:raise ValueError("Invalid fields")
            a,d=body["a"],body["d"]
            if type(a) is not int or type(d) is not int or not (0<=a<self.runtime.service.n and 0<=d<self.runtime.service.n) or a==d:
                raise ValueError("Invalid endpoints")
        except (ValueError,UnicodeError,TimeoutError):
            return self.reject(400,"Invalid request")
        try:result=self.runtime.recommend(body)
        except Exception:
            self.runtime.counters["internal_errors"]+=1
            return self.send_json(500,{"error":"Inference failed"})
        self.send_json(200,result)

def make_server(runtime,port=0):
    server=HTTPServer(("127.0.0.1",port),Handler);server.runtime=runtime
    return server

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--bundle",type=Path,default=DEFAULT_BUNDLE)
    ap.add_argument("--device",choices=("cpu","mps"),default="cpu");ap.add_argument("--port",type=int,default=8765)
    args=ap.parse_args();rt=load_release(args.bundle,args.device)
    with make_server(rt,args.port) as server:
        print("Verified research service on loopback port",server.server_port,flush=True)
        server.serve_forever()
if __name__=="__main__":main()
