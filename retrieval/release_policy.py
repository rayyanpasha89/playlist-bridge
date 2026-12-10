"""Shared deterministic retrieval and pair order for evaluator and local UI."""
import numpy as np
from retrieval.offline import topk
from retrieval.modalities import positive_topk,fuse
from retrieval.pair_policy import pair_scores
from retrieval.joint_bridge import rank_scores

def pools_for(service,a,d,k,policy,query_destination=None,extra_excluded=(),return_trace=False):
    if k<1 or a==d or not (0<=a<service.n and 0<=d<service.n):raise ValueError("Invalid endpoints or budget")
    qd=d if query_destination is None else int(query_destination)
    if qd==a or not 0<=qd<service.n:raise ValueError("Invalid diagnostic destination")
    ex=tuple(sorted({a,d,*extra_excluded}))
    prior=service.c.popularity/service.c.popularity.sum()
    if policy=="mlp_aa_tags":
        if service.snapshot is None:raise ValueError("MLP snapshot required")
        scores=service.snapshot.scores(a,qd)
    out=[];trace=[]
    for slot,(near,far) in enumerate(((a,qd),(qd,a))):
        channels_by_name={}
        if policy=="popularity":r=topk(prior,k,ex);channels_by_name={"popularity":r}
        elif policy=="opener":
            mat=service.c.edges if slot==0 else service.c.skips
            counts=mat.getrow(a).toarray().ravel()
            r=topk((counts+5*prior)/(counts.sum()+5),k,ex);channels_by_name={"opener":r}
        elif policy in ("aa_tags","mlp_aa_tags","aa_tags_opener"):
            if policy=="aa_tags_opener":
                # Same opener-only evidence in both slots; no destination signal.
                # AA score(a,a) and three times tag[a] preserve rank ties except roundoff.
                g=positive_topk(service.aa.score(a,a,True),2*k,ex)
                t=positive_topk((service.tags@service.tags[a].T).toarray().ravel(),2*k,ex)
            else:
                g=positive_topk(service.aa.score(near,far,True),2*k,ex)
                t=positive_topk((service.tags@(2*service.tags[near]+service.tags[far]).T).toarray().ravel(),2*k,ex)
            channels=[g,t];channels_by_name={"collaborative":g,"semantic":t}
            if policy=="mlp_aa_tags":
                neural=topk(np.where(service.snapshot.support,scores[slot],-np.inf),2*k,ex)
                channels.append(neural);channels_by_name["neural"]=neural
            r=fuse(channels,service.n,k,ex)
        elif policy=="tags":
            r=positive_topk((service.tags@(2*service.tags[near]+service.tags[far]).T).toarray().ravel(),k,ex);channels_by_name={"semantic":r}
        else:raise ValueError("Unknown retrieval policy")
        out.append(r)
        if return_trace:trace.append(channels_by_name)
    return (out,trace) if return_trace else out

def order_pairs(pools,depth=100):
    """Return bounded complete pair order, so distinct-slot top10 is not truncated at ten pairs."""
    b,c,s=pair_scores(pools[0],pools[1],depth)
    return rank_scores(s,b,c,len(s))

def artist_mmr(pairs,artists,penalty=.25,shortlist=100,display=5):
    """Reorder first five from same shortlist, preserve remaining rank order."""
    if penalty<0:raise ValueError("Penalty must be nonnegative")
    p=np.asarray(pairs,dtype=int).reshape(-1,2)
    if penalty==0 or len(p)<2:return p.copy()
    n=min(shortlist,len(p));sets=[{artists[b],artists[c]} for b,c in p[:n]]
    # Rank-only relevance, fixed across queries and policies.
    rel=1-np.arange(n)/max(n-1,1);red=np.zeros(n);available=np.ones(n,dtype=bool);chosen=[]
    for _ in range(min(display,n)):
        i=int(np.argmax(np.where(available,rel-penalty*red,-np.inf)))
        chosen.append(i);available[i]=False
        sim=np.asarray([len(sets[i]&s)/len(sets[i]|s) for s in sets])
        red=np.maximum(red,sim)
    remaining=[i for i in range(len(p)) if i not in chosen]
    return p[chosen+remaining]

def matched_destination(a,d,tag_support,seed,query_index,head=2500):
    """No target labels. Select decoy from same fixed popularity-rank band and tag-support flag."""
    start=(d//250)*250;stop=min(start+250,head,len(tag_support))
    pool=[i for i in range(start,stop) if i not in (a,d) and tag_support[i]==tag_support[d]]
    if not pool:return None
    rng=np.random.default_rng(np.random.SeedSequence([seed,query_index]))
    return int(rng.choice(pool))
