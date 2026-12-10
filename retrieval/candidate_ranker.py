"""Candidate-aware ordered pair features and bounded supervised training examples."""
import numpy as np
from retrieval.release_policy import pools_for
from retrieval.joint_bridge import rank_scores
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse

FEATURES=("log_rank_left","log_rank_right","neural_left","neural_right",
          "log_pop_left","log_pop_right","tag_left","tag_right","latent_middle",
          "tag_middle","same_middle_artist","same_open_artist","same_dest_artist",
          "log_edge_ab","log_edge_bc","log_edge_cd","log_skip_ac","log_skip_bd",
          "markov_log_path","middle_lift")
DEPTH=100

def candidate_context(service,a,d,k):
    """Same fusion as release policy; raw slot scores retained for pair features."""
    neural=service.snapshot.scores(a,d);tags=[];pools=[]
    for slot,(near,far) in enumerate(((a,d),(d,a))):
        t=(service.tags@(2*service.tags[near]+service.tags[far]).T).toarray().ravel()
        g=service.aa.score(near,far,True)
        r=fuse([positive_topk(g,2*k,(a,d)),positive_topk(t,2*k,(a,d)),
                topk(np.where(service.snapshot.support,neural[slot],-np.inf),2*k,(a,d))],service.n,k,(a,d))
        pools.append(r);tags.append(t)
    return pools,neural,np.asarray(tags)

class PairFeatures:
    def __init__(self,service):
        self.service=service;self.c=service.c
        self.artists=np.asarray([str(a).strip().casefold() or "unknown" for a in self.c.artists])
        self.pop=np.asarray(self.c.popularity,dtype=float)
        self.prior=self.pop/self.pop.sum()
        self.out=np.asarray(self.c.edges.sum(axis=1)).ravel()
    def arrays(self,a,d,pools,neural,tag_scores,depth=DEPTH,inject=None):
        left=np.asarray(pools[0][:depth],dtype=int);right=np.asarray(pools[1][:depth],dtype=int)
        lr=np.arange(1,len(left)+1);rr=np.arange(1,len(right)+1)
        if inject is not None:
            b,c=inject
            if b>=0 and b not in left:left=np.r_[left,b];lr=np.r_[lr,depth+1]
            if c>=0 and c not in right:right=np.r_[right,c];rr=np.r_[rr,depth+1]
        if not len(left) or not len(right):return np.empty((0,2),int),np.empty((0,len(FEATURES)),np.float32)
        b=np.repeat(left,len(right));c=np.tile(right,len(left))
        bl=np.repeat(lr,len(right));cr=np.tile(rr,len(left))
        middle_tag=(self.service.tags[left]@self.service.tags[right].T).toarray().ravel()
        f=self.service.snapshot.features
        middle_latent=(f[left]@f[right].T).ravel()
        def count(mat,x,y):
            x,y=np.broadcast_arrays(x,y)
            return np.asarray(mat[x.ravel().copy(),y.ravel().copy()]).ravel().astype(float)
        ab=count(self.c.edges,a,b);bc=count(self.c.edges,b,c);cd=count(self.c.edges,c,d)
        ac=count(self.c.skips,a,c);bd=count(self.c.skips,b,d)
        p1=(ab+5*self.prior[b])/(self.out[a]+5)
        p2=(bc+5*self.prior[c])/(self.out[b]+5)
        p3=(cd+5*self.prior[d])/(self.out[c]+5)
        art=self.artists
        cols=(np.log(bl),np.log(cr),neural[0,b],neural[1,c],
              np.log1p(self.pop[b]),np.log1p(self.pop[c]),tag_scores[0,b],tag_scores[1,c],
              middle_latent,middle_tag,(art[b]!="unknown")&(art[b]==art[c]),
              (art[b]!="unknown")&(art[b]==art[a]),(art[c]!="unknown")&(art[c]==art[d]),
              np.log1p(ab),np.log1p(bc),np.log1p(cd),np.log1p(ac),np.log1p(bd),
              np.log(p1)+np.log(p2)+np.log(p3),np.log(p2/self.prior[c]))
        x=np.column_stack(cols).astype(np.float32)
        valid=(b!=c)&(b!=a)&(b!=d)&(c!=a)&(c!=d)
        if not np.isfinite(x).all():raise ValueError("Nonfinite pair features")
        return np.column_stack((b,c))[valid],x[valid]

def grades(pairs,target):
    hits=(pairs==np.asarray(target)[None,:])&(np.asarray(target)[None,:]>=0)
    return (hits.sum(axis=1)**2-(hits.sum(axis=1)==2)).astype(np.float32) # 0,1,3

def sample_pairs(pairs,x,target,rng):
    """One bounded query group: exact positives, up to 16 each partial slot, 64 hard and 64 random zero-grade pairs."""
    y=grades(pairs,target)
    prior=-(x[:,0]+x[:,1])
    order=np.argsort(-prior,kind="stable")
    exact=order[y[order]==3]
    partial=[]
    for slot in (0,1):
        partial.extend(order[(y[order]==1)&(pairs[order,slot]==target[slot])][:16])
    zero=order[y[order]==0];hard=zero[:64];rest=zero[64:]
    random=rng.choice(rest,size=min(64,len(rest)),replace=False)
    ids=np.unique(np.r_[exact,np.asarray(partial,dtype=int),hard,random])
    if not len(ids) or not (y[ids]>0).any():return None
    # Query-balanced and grade-stratified weighting, not empirical click propensity.
    yy=y[ids];w=np.zeros(len(ids),float)
    for g in np.unique(yy):w[yy==g]=1/(len(np.unique(yy))*np.sum(yy==g))
    return x[ids],yy,w

def rank(pairs,scores):
    return rank_scores(scores,pairs[:,0],pairs[:,1],len(pairs))
