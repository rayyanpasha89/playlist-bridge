"""Explicit device policy; avoid implicit fallback or pretending sparse graph code runs on GPU."""
import argparse
import os
import platform

def add_device_args(parser,default_batch):
    parser.add_argument("--device",choices=("auto","cpu","mps","cuda"),default="auto")
    parser.add_argument("--embedding-optimizer",choices=("auto","sparse","dense"),default="auto")
    parser.add_argument("--batch-size",type=int,default=default_batch)
    parser.add_argument("--cpu-threads",type=int,default=min(8,os.cpu_count() or 1))

def configure(args,torch):
    if args.batch_size<1 or args.cpu_threads<1:raise ValueError("Batch size and threads must be positive")
    if args.device=="auto":
        name="mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    else:name=args.device
    if name=="mps" and not torch.backends.mps.is_available():raise RuntimeError("MPS explicitly requested but unavailable")
    if name=="cuda" and not torch.cuda.is_available():raise RuntimeError("CUDA explicitly requested but unavailable")
    mode=args.embedding_optimizer
    if mode=="auto":mode="dense" if name!="cpu" else "sparse"
    if mode=="sparse" and name!="cpu":raise ValueError("This project supports SparseAdam on CPU only; choose dense for GPU")
    torch.set_num_threads(args.cpu_threads)
    return torch.device(name),mode

def sync(device,torch):
    if device.type=="mps":torch.mps.synchronize()
    elif device.type=="cuda":torch.cuda.synchronize(device)

def device_metadata(args,device,mode,torch):
    result={"device":str(device),"embedding_optimizer":"SparseAdam" if mode=="sparse" else "Adam",
            "batch_size":args.batch_size,"cpu_threads":torch.get_num_threads(),
            "machine_architecture":platform.machine(),"mps_available":torch.backends.mps.is_available(),
            "mps_fallback_environment":os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK","unset")}
    if device.type=="mps":
        result["mps_current_allocated_bytes"]=torch.mps.current_allocated_memory()
        result["mps_driver_allocated_bytes"]=torch.mps.driver_allocated_memory()
    return result
