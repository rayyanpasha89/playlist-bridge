"""Playlist membership and matched-anchor context sampling; no raw identifiers exported."""
import numpy as np
from scipy.sparse import coo_matrix

def context_samples(segments,rng):
    """One local and one broad context per eligible anchor occurrence.
    Broad context means co-membership, not a claim of sequence adjacency.
    """
    members=sorted(set(x for seg in segments for x in seg))
    local=[];broad=[]
    if len(members)<2:return members,local,broad
    for seg in segments:
        for i,a in enumerate(seg):
            opts=[seg[j] for j in (i-1,i+1) if 0<=j<len(seg) and seg[j]!=a]
            if not opts:continue
            b=int(rng.choice(opts))
            # Uniform distinct playlist member without rejection loops.
            k=int(rng.integers(len(members)-1))
            ix=int(np.searchsorted(members,a))
            d=members[k+(k>=ix)]
            local.append((a,b));broad.append((a,d))
    return members,local,broad

def matrix_from_rows(rows,cols,m,n):
    return coo_matrix((np.ones(len(rows),dtype=np.float32),(rows,cols)),shape=(m,n)).tocsr()

class Structural:
    def __init__(self,B):
        self.B=B.astype(float).copy().tocsr();self.B.data[:]=1
        self.T=self.B.T.tocsr()
        degree=np.asarray(self.B.sum(axis=1)).ravel()
        self.aa=np.divide(1,np.log(np.maximum(degree,2)),out=np.zeros_like(degree),where=degree>1)
    def score(self,near,far,weighted=True):
        x=2*self.B[:,near].toarray().ravel()+self.B[:,far].toarray().ravel()
        return self.T@(self.aa*x if weighted else x)
