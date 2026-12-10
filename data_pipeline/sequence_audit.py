"""Training sequence audit helpers and short-context auxiliary objective."""
from collections import Counter
import numpy as np

def contiguous_runs(ids):
    run=[]
    for x in ids:
        if not x:
            if run:yield tuple(run);run=[]
        else:run.append(x)
    if run:yield tuple(run)

def raw_window_reasons(ids):
    counts=Counter()
    for w in zip(ids,ids[1:],ids[2:],ids[3:]):
        counts["missing_id" if not all(w) else "repeated_id" if len(set(w))<4 else "valid"]+=1
    return counts

def window_weights(occurrence,balanced):
    o=np.asarray(occurrence,dtype=float);b=np.asarray(balanced,dtype=float)
    if o.shape!=b.shape or o.ndim!=1 or not len(o) or not np.isfinite(o).all() or not np.isfinite(b).all() or (o<=0).any() or (b<=0).any():raise ValueError("Invalid weights")
    return {"unique":np.ones_like(o),"frequency":o/o.mean(),"curator_playlist_balanced":b/b.mean()}

def effective_size(w):
    w=np.asarray(w,dtype=float)
    return float(w.sum()**2/np.square(w).sum())

def edge_auxiliary(model,pairs,ids):
    """Predict neighboring item in each direction, with the opposite projected anchor zero."""
    import torch
    import torch.nn.functional as F
    a,b=pairs.T
    l=model.anchor(model.features[a]);r=model.anchor(model.features[b])
    ql=model.encoder(torch.cat((l,torch.zeros_like(l)),dim=-1)).reshape(-1,2,model.d)[:,0]
    qr=model.encoder(torch.cat((torch.zeros_like(r),r),dim=-1)).reshape(-1,2,model.d)[:,1]
    q=F.normalize(torch.stack((ql,qr),dim=1),dim=-1)
    logits=(q@model.items(ids).T)/.07
    return logits.masked_fill(ids[None,None,:]==torch.stack((a,b),dim=1)[:,:,None],-1e9)
