"""Synthetic CPU/MPS dense training and full-catalog scoring benchmark; no model evaluation."""
import argparse
import json
import platform
import subprocess
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from experiments.compute_backend import sync
from experiments.report import table

def main():
    import torch
    from torch import nn
    import torch.nn.functional as F
    ap=argparse.ArgumentParser()
    ap.add_argument("--cpu-threads",type=int,default=8)
    args=ap.parse_args()
    if args.cpu_threads<1:ap.error("positive CPU threads required")
    torch.set_num_threads(args.cpu_threads)
    if not torch.backends.mps.is_available():raise RuntimeError("MPS unavailable; no GPU results produced")
    n=85051;dim=64;batch=512;negatives=256;steps=20
    rng=np.random.default_rng(85)
    # Same initialized dense model, integer samples and workload on each device.
    weights=torch.from_numpy(rng.normal(0,.05,(n,dim)).astype(np.float32))
    aa=torch.from_numpy(rng.integers(0,n,(steps+5,batch),dtype=np.int64))
    pp=torch.from_numpy(rng.integers(0,n,(steps+5,batch),dtype=np.int64))
    nnids=torch.from_numpy(rng.integers(0,n,(steps+5,negatives),dtype=np.int64))
    query=torch.from_numpy(rng.normal(size=(64,dim)).astype(np.float32))
    ref=(query@weights.T).numpy()
    rows=[]
    for name in ("cpu","mps"):
        device=torch.device(name)
        e=nn.Embedding.from_pretrained(weights.clone(),freeze=False).to(device)
        opt=torch.optim.Adam(e.parameters(),lr=.001)
        a,p,neg=aa.to(device),pp.to(device),nnids.to(device)
        q,w=query.to(device),weights.to(device)
        actual=(q@w.T).cpu().numpy()
        if not np.allclose(actual,ref,rtol=1e-3,atol=1e-4):raise RuntimeError("CPU/GPU score parity check failed")
        def update(i):
            h=e(a[i]);pos=(h*e(p[i])).sum(-1,keepdim=True);logits=torch.cat((pos,h@e(neg[i]).T),dim=1)
            loss=F.cross_entropy(logits,torch.zeros(batch,dtype=torch.long,device=device))
            opt.zero_grad();loss.backward();opt.step();return loss
        for i in range(5):update(i)
        sync(device,torch);start=perf_counter()
        for i in range(5,5+steps):loss=update(i)
        sync(device,torch);elapsed=perf_counter()-start
        for _ in range(3):q@w.T
        sync(device,torch);timings=[]
        for _ in range(20):
            start=perf_counter();z=q@w.T;sync(device,torch);timings.append((perf_counter()-start)*1000)
        rows.append({"device":name,"dense_adam_examples_per_second":steps*batch/elapsed,"training_seconds_20_steps":elapsed,
                     "last_training_loss":float(loss.item()),"batch64_score_p50_ms":float(np.median(timings)),"batch64_score_p95_ms":float(np.percentile(timings,95)),
                     "max_abs_score_error_vs_cpu":float(np.max(np.abs(actual-ref))),
                     "mps_driver_allocated_bytes_after_work":torch.mps.driver_allocated_memory() if name=="mps" else None})
        print(rows[-1],flush=True)
    out=Path("experiments/results/compute_backend_v1");out.mkdir(parents=True,exist_ok=True)
    m=pd.DataFrame(rows);m.to_csv(out/"metrics.csv",index=False)
    metadata={"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"torch_version":str(torch.__version__),
              "architecture":platform.machine(),"cpu_threads":args.cpu_threads,"catalog_rows":n,"dimension":dim,"batch":batch,"negatives":negatives,"scope":"synthetic identical dense Adam and scoring kernel; not actual model or service benchmark"}
    (out/"run_metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# Compute backend benchmark","Synthetic workload; no recommendation quality claims.",table(m),
      "Same initialization, inputs and dense Adam training objective on CPU and MPS. Five warm-up updates, 20 timed steps; 64-query full-catalog matrix multiplication, three warmups and 20 synchronized measurements. Scoring parity checked within tolerance; timing excludes host transfer and ranking. Memory is driver allocation at measurement, not peak. No claim of full GPU utilization. Actual sparse CPU model may be faster."])+ "\n")
    print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
