"""Fixed-budget cold transfer and exposure controls; no evaluation labels in policies."""
import numpy as np

def exact_top(scores,k):
    """Finite scores, descending score then ascending local ID; linear selection."""
    s=np.asarray(scores);ids=np.flatnonzero(np.isfinite(s))
    if k<=0 or not len(ids):return np.empty(0,dtype=int)
    if len(ids)>k:
        cut=np.partition(s[ids],len(ids)-k)[len(ids)-k]
        above=ids[s[ids]>cut];ties=ids[s[ids]==cut][:k-len(above)]
        ids=np.r_[above,ties]
    return ids[np.lexsort((ids,-s[ids]))]

def penalized_pool(pool,popularity,alpha):
    """Within-pool rank penalty; no candidate admission, no propensity claim."""
    p=np.asarray(pool,dtype=int)
    if alpha<0:raise ValueError("Negative penalty")
    if not len(p):return p
    # Log count relative to catalog median, a constant irrelevant to ordering.
    s=-np.log1p(np.arange(len(p)))-alpha*np.log1p(np.asarray(popularity)[p])
    return p[np.argsort(-s,kind="stable")]

def artist_counts(exposure,artists):
    from collections import Counter
    counts=Counter()
    for i,v in exposure.items():counts[artists[int(i)]]+=v
    return counts

def cold_fusion(tag,neural,k):
    from collections import defaultdict
    scores=defaultdict(float)
    for r in (tag,neural):
        for j,i in enumerate(r):scores[int(i)]+=1/(61+j)
    return np.asarray(sorted(scores,key=lambda i:(-scores[i],i))[:k],dtype=int)
