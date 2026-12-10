"""Matched sampled-negative selection and ordered-pair contrast for bridge retrieval."""
from collections import defaultdict
import numpy as np
import torch
import torch.nn.functional as F

def observed_targets(windows):
    known=defaultdict(lambda:(set(),set()))
    pairs=set()
    for a,b,c,d in windows:
        known[a,d][0].add(b);known[a,d][1].add(c)
        pairs.add((a,b,c,d))
    return known,pairs

def negative_mask(raw,ids,known):
    """Exclude endpoints, both observed targets, and other known same-slot positives."""
    invalid=(ids[None,:]==raw[:,0,None])|(ids[None,:]==raw[:,3,None])
    invalid|=(ids[None,:]==raw[:,1,None])|(ids[None,:]==raw[:,2,None])
    mask=np.broadcast_to(invalid[:,None,:],(len(raw),2,len(ids))).copy()
    for i,(a,b,c,d) in enumerate(raw):
        for slot,targets in enumerate(known[a,d]):
            cols=np.searchsorted(ids,sorted(targets))
            cols=cols[cols<len(ids)]
            # searchsorted may point to a nonmember.
            cols=cols[np.isin(ids[cols],list(targets))]
            mask[i,slot,cols]=True
    return mask

def select_negatives(logits,mask,priority,k,hard):
    """Equal count per slot, choose hardest valid sampled negatives or random priority."""
    if k<1 or logits.shape[-1]<k:raise ValueError("Invalid negative count")
    score=logits.detach() if hard else priority.expand_as(logits)
    return torch.topk(score.masked_fill(mask,-torch.inf),k,dim=-1).indices

def slot_loss(logits,labels,negative_ids):
    positive=logits.gather(-1,labels.unsqueeze(-1))
    negatives=logits.gather(-1,negative_ids)
    selected=torch.cat((positive,negatives),dim=-1)
    return -F.log_softmax(selected,dim=-1)[...,0].mean()

def swap_margin(logits,labels,eligible):
    """True pair should outscore swapped pair, excluding observed reversed alternatives."""
    correct=logits.gather(-1,labels.unsqueeze(-1)).squeeze(-1).sum(dim=1)
    swapped=logits.gather(-1,labels.flip(1).unsqueeze(-1)).squeeze(-1).sum(dim=1)
    per=F.softplus(1.-correct+swapped)
    return (per*eligible).sum()/eligible.sum().clamp_min(1)
