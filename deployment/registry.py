"""Local activation pointer rehearsal, not cloud registry or production promotion."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import fcntl

def read_pointer(path):
    path=Path(path)
    return json.loads(path.read_text()) if path.exists() else {"current":None,"previous":None}

def _update(path,expected,transform,verify):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        old=read_pointer(path)
        if old["current"]!=expected:raise ValueError("Activation pointer changed")
        new=transform(old)
        if new["current"] is None:raise ValueError("No rollback release")
        verify(new["current"])
        fd,name=tempfile.mkstemp(prefix=".pointer-",dir=path.parent)
        try:
            with os.fdopen(fd,"w") as handle:
                json.dump(new,handle,sort_keys=True);handle.write("\n");handle.flush();os.fsync(handle.fileno())
            os.replace(name,path)
            # Durable local pointer where filesystem supports directory fsync.
            dirfd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(dirfd)
            finally:os.close(dirfd)
        finally:
            if os.path.exists(name):os.unlink(name)
        return new

def activate(path,candidate,expected,verify):
    if not isinstance(candidate,str) or not candidate or candidate==expected:raise ValueError("Invalid candidate")
    return _update(path,expected,lambda old:{"current":candidate,"previous":old["current"]},verify)

def rollback(path,expected,verify):
    return _update(path,expected,lambda old:{"current":old["previous"],"previous":old["current"]},verify)

def rehearsal(root):
    """Two synthetic versions; validates rejection and rollback, not two trained models."""
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    hashes={}
    for release in ("synthetic-v1","synthetic-v2"):
        p=root/(release+".bin");p.write_bytes(release.encode());hashes[release]=hashlib.sha256(p.read_bytes()).hexdigest()
    def verify(release):
        if release not in hashes or hashlib.sha256((root/(release+".bin")).read_bytes()).hexdigest()!=hashes[release]:
            raise ValueError("Artifact integrity mismatch")
    path=root/"active.json"
    activate(path,"synthetic-v1",None,verify)
    activate(path,"synthetic-v2","synthetic-v1",verify)
    rollback(path,"synthetic-v2",verify)
    (root/"synthetic-v2.bin").write_bytes(b"corrupted")
    try:activate(path,"synthetic-v2","synthetic-v1",verify)
    except ValueError:pass
    else:raise RuntimeError("Corrupted artifact accepted")
    if read_pointer(path)["current"]!="synthetic-v1":raise RuntimeError("Invalid activation after rejected artifact")
    return {"synthetic_activation":True,"synthetic_rollback":True,"corrupt_candidate_rejected":True}
