"""Training-only directed Markov bridge baselines. No dense catalog-square matrix."""
import numpy as np

def rank_scores(scores,b,c,k=10):
    """Stable top-k by descending score, then input order; mask invalid pairs."""
    scores=np.asarray(scores,dtype=float)
    b=np.asarray(b,dtype=int);c=np.asarray(c,dtype=int)
    if scores.ndim!=1 or b.shape!=scores.shape or c.shape!=scores.shape:raise ValueError("scores and pair IDs must be aligned 1D arrays")
    if k<0:raise ValueError("k must be nonnegative")
    valid=np.flatnonzero(np.isfinite(scores))
    if not len(valid) or k==0:return np.empty((0,2),dtype=int)
    if len(valid)>k:
        cutoff=np.partition(scores[valid],len(valid)-k)[len(valid)-k]
        better=valid[scores[valid]>cutoff]
        ties=valid[scores[valid]==cutoff][:k-len(better)]
        valid=np.r_[better,ties]
    order=valid[np.lexsort((valid,-scores[valid]))][:k]
    return np.column_stack((b[order],c[order]))

class MarkovBridge:
    def __init__(self,edges,popularity,alpha=5.):
        self.edges=edges.tocsr();self.reverse=self.edges.T.tocsr()
        self.total=np.asarray(self.edges.sum(axis=1)).ravel().astype(float)
        self.prior=np.asarray(popularity,dtype=float);self.prior/=self.prior.sum()
        self.alpha=alpha
    def prob(self,src,dst):
        src,dst=np.broadcast_arrays(src,dst)
        counts=np.asarray(self.edges[src.ravel().copy(),dst.ravel().copy()]).ravel().reshape(src.shape)
        return (counts+self.alpha*self.prior[dst])/(self.total[src]+self.alpha)
    def observed_paths(self,a,d):
        """Enumerate observed a->b->c->d paths. Unseen edges not fabricated."""
        left=self.edges.getrow(a).indices
        right=self.reverse.getrow(d).indices
        left=left[(left!=a)&(left!=d)];right=right[(right!=a)&(right!=d)]
        if not len(left) or not len(right):return np.empty((0,2),dtype=int)
        sub=self.edges[left,:][:,right].tocoo()
        b=left[sub.row];c=right[sub.col];mask=b!=c;b=b[mask];c=c[mask]
        if not len(b):return np.empty((0,2),dtype=int)
        score=np.log(self.prob(a,b))+np.log(self.prob(b,c))+np.log(self.prob(c,d))
        order=np.argsort(-score,kind="stable")
        return np.column_stack((b[order],c[order]))
    def rank(self,a,d,left,right,method,limit=10):
        left=np.asarray(left,dtype=int);right=np.asarray(right,dtype=int)
        if not len(left) or not len(right):return np.empty((0,2),dtype=int)
        b=np.repeat(left,len(right));c=np.tile(right,len(left))
        ranklog=-np.log1p(np.repeat(np.arange(len(left)),len(right)))-np.log1p(np.tile(np.arange(len(right)),len(left)))
        if method=="independent":score=ranklog
        elif method=="markov":
            # Conditional on a,d, normalizer is constant for the query.
            score=np.log(self.prob(a,b))+np.log(self.prob(b,c))+np.log(self.prob(c,d))
        elif method=="middle_lift":
            # Fixed exploratory coefficient, not a learned probabilistic model.
            lift=np.log(self.prob(b,c)/self.prior[c])
            score=ranklog+lift
        else:raise ValueError(method)
        score=np.where((b!=c)&(b!=a)&(b!=d)&(c!=a)&(c!=d),score,-np.inf)
        return rank_scores(score,b,c,limit)

def augment(base,paths,slot,k=500,quota=100):
    """Path-derived prefix plus original ranking, deduplicated and bounded."""
    chosen=[];seen=set()
    for x in paths[:,slot]:
        x=int(x)
        if x not in seen:
            chosen.append(x);seen.add(x)
            if len(chosen)>=min(quota,k):break
    for x in base:
        if len(chosen)>=k:break
        x=int(x)
        if x not in seen:chosen.append(x);seen.add(x)
    return np.asarray(chosen,dtype=int)
