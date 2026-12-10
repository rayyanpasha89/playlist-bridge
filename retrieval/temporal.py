"""Temporal weighting and drift statistics. No file access or future-label fitting."""
from datetime import datetime
import math
import numpy as np

def age_days(timestamp,cutoff):
    days=(datetime.fromisoformat(cutoff)-datetime.fromisoformat(timestamp)).total_seconds()/86400
    if days<0:raise ValueError("Event after training cutoff")
    return days

def recency_weights(age,half_life=365):
    if age<0 or half_life<=0:raise ValueError("Invalid age or half-life")
    return (1.,float(age<=365),math.exp2(-age/half_life))

def js_divergence(a,b):
    """Base-2 Jensen-Shannon divergence, [0,1], on union support."""
    ids=set(a)|set(b)
    x=np.array([a.get(i,0) for i in ids],dtype=float)
    y=np.array([b.get(i,0) for i in ids],dtype=float)
    if (x<0).any() or (y<0).any() or not x.sum() or not y.sum():return float("nan")
    x/=x.sum();y/=y.sum();m=(x+y)/2
    return float(.5*sum(np.sum(z[z>0]*np.log2(z[z>0]/m[z>0])) for z in (x,y)))

def top_overlap(a,b,k=1000):
    x=set(sorted(a,key=lambda i:(-a[i],i))[:k]);y=set(sorted(b,key=lambda i:(-b[i],i))[:k])
    return len(x&y)/len(x|y) if x|y else float("nan")

class TemporalGraph:
    """Same directional formula as OfflineRetrieval; fixed smoothing mass."""
    def __init__(self,edges,skips):
        self.forward=(edges,skips)
        self.backward=(skips.T.tocsr(),edges.T.tocsr())
    def score(self,a,d,slot,prior):
        l=self.forward[slot].getrow(a).toarray().ravel()
        r=self.backward[slot].getrow(d).toarray().ravel()
        return .5*((l+5*prior)/(l.sum()+5)+(r+5*prior)/(r.sum()+5))
