"""Bounded ordered-pair scoring and diversity controls."""
import numpy as np
from retrieval.joint_bridge import rank_scores

def pair_arrays(left,right,depth):
    l=np.asarray(left[:depth],dtype=int);r=np.asarray(right[:depth],dtype=int)
    b=np.repeat(l,len(r));c=np.tile(r,len(l))
    prior=-np.log1p(np.repeat(np.arange(len(l)),len(r)))-np.log1p(np.tile(np.arange(len(r)),len(l)))
    return b,c,prior

def rerank_pairs(b,c,score,features,limit=10,penalty=.25):
    """Greedy MMR-style pair selection from a bounded ranked shortlist.
    Features normalized; penalty in score units after min-max relevance scaling.
    """
    pairs=rank_scores(score,b,c,min(100, len(score)))
    if len(pairs)==0:return pairs
    # Scores in rank order without relying on a dense catalog matrix.
    values=np.asarray(score)[np.isfinite(score)]
    values=np.sort(values)[::-1][:len(pairs)]
    rel=(values-values.min())/max(float(values.max()-values.min()),1e-12)
    vec=np.concatenate((features[pairs[:,0]],features[pairs[:,1]]),axis=1)
    norm=np.linalg.norm(vec,axis=1,keepdims=True)
    vec=vec/np.maximum(norm,1e-12)
    selected=[];redundancy=np.zeros(len(pairs));available=np.ones(len(pairs),dtype=bool)
    for _ in range(min(limit,len(pairs))):
        i=int(np.argmax(np.where(available,rel-penalty*redundancy,-np.inf)))
        selected.append(i);available[i]=False
        redundancy=np.maximum(redundancy,vec@vec[i])
    return pairs[selected]

def pair_scores(left,right,depth,compat=None,weight=1.):
    b,c,prior=pair_arrays(left,right,depth)
    score=prior.copy()
    if compat is not None:
        score+=weight*np.asarray(compat(b,c),dtype=float)
    return b,c,np.where(b!=c,score,-np.inf)
