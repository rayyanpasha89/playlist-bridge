"""Signed Day 5 charter metrics. Explicit denominators; never conflate pair and slot ranks."""
from collections import Counter
from itertools import combinations
import numpy as np

def distinct_top(values,k=10):
    return list(dict.fromkeys(int(v) for v in values))[:k]

def slot_metrics(target,ranking):
    rank=ranking.index(target)+1 if target>=0 and target in ranking else 0
    return {"ndcg":1/np.log2(rank+1) if rank else 0.,
            "mrr":1/rank if rank else 0.,"hit":float(rank>0)}

def artist_ild(pairs,artists):
    sets=[{artists[int(b)],artists[int(c)]} for b,c in pairs]
    vals=[1-len(x&y)/len(x|y) for x,y in combinations(sets,2)]
    return float(np.mean(vals)) if vals else 0.

def gini(counts):
    x=np.sort(np.asarray(counts,dtype=float))
    if len(x)==0 or x.sum()==0:return 0.
    if (x<0).any():raise ValueError("Negative exposure")
    n=len(x)
    return float(np.dot(2*np.arange(1,n+1)-n-1,x)/(n*x.sum()))

def query_metrics(target,pools,pairs,artists,popularity):
    """Pair order defines up to ten distinct songs per slot, as in Day 6 pilot.
    Displayed alternatives are the first five pairs; separate from slot ranking.
    Unknown target ID -1 is always a miss. Unknown artists share explicit bucket.
    """
    b,c=map(int,target);pairs=np.asarray(pairs,dtype=int).reshape(-1,2)
    ranks=[distinct_top(pairs[:,i]) for i in (0,1)]
    sm=[slot_metrics(t,r) for t,r in zip((b,c),ranks)]
    hits=[t>=0 and t in r for t,r in zip((b,c),pools)]
    ids=ranks[0]+ranks[1]
    shown=pairs[:5].ravel()
    pop=np.asarray(popularity,dtype=float)
    if ids and (pop[ids]<=0).any():raise ValueError("Warm-only novelty requires positive training support")
    novelty=float(-np.log2(pop[ids]/pop.sum()).mean()) if ids else 0.
    return {"recall":float(np.mean(hits)),"known_hits":sum(hits),"known_positions":int(b>=0)+int(c>=0),
            "joint":float(all(hits)),
            "ndcg10":float(np.mean([r["ndcg"] for r in sm])),
            "mrr10":float(np.mean([r["mrr"] for r in sm])),
            "slot_hit10":float(np.mean([r["hit"] for r in sm])),
            "exact1":float(any(x==b and y==c for x,y in pairs[:1])),
            "exact5":float(any(x==b and y==c for x,y in pairs[:5])),
            "exact10":float(any(x==b and y==c for x,y in pairs[:10])),
            "artist_ild5":artist_ild(pairs[:5],artists),"novelty_bits10":novelty,
            "unknown_artist_slots":sum(artists[i]=="unknown" for i in ids),
            "ranked_slots":len(ids),"displayed_distinct_tracks":len(set(shown.tolist())),
            "displayed_pairs":min(5,len(pairs))},ids

def exposure_summary(exposure,artists):
    artist_counts=Counter()
    for track,count in exposure.items():artist_counts[artists[int(track)]]+=count
    universe=set(artists)
    return {"coverage10":len(exposure)/len(artists),"artist_gini10":gini([artist_counts[a] for a in universe]),
            "exposed_artists":sum(v>0 for v in artist_counts.values()),"artist_universe":len(universe)}
