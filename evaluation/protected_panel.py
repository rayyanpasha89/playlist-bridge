"""Replay the exposed Day6 cohort and construct a later-period panel, without scoring."""
from collections import Counter
import numpy as np
from data_pipeline.aotm import windows

def pilot_panel(records,seen,index,limit,seed):
    """Exact Day6 notebook cell 5, retaining source IDs and raw windows privately."""
    rng=np.random.default_rng(seed);cases=[]
    for ts,mix,segments in sorted(records):
        eligible=[]
        for seg in segments:
            for w in zip(seg,seg[1:],seg[2:],seg[3:]):
                if len(set(w))!=4 or w in seen:continue
                seen.add(w)
                if w[0] in index and w[3] in index:eligible.append(w)
        if eligible:
            w=eligible[rng.integers(len(eligible))]
            cases.append((mix,w))
    order=rng.permutation(len(cases))[:limit]
    return [cases[i] for i in order],len(cases)

def protected_panel(records,seen,index,blocked_ids,blocked_windows,limit=1000,seed=104):
    """One eligible unique window per source playlist, sampled without replacement.
    All earlier windows enter seen; blocked later playlists also consume duplicates.
    """
    rng=np.random.default_rng(seed);cases=[];eligible_ids=set();counts=Counter()
    for ts,mix,segments in sorted(records):
        eligible=[]
        for seg in segments:
            for w in windows(seg):
                if w in seen:continue
                seen.add(w)
                if mix in blocked_ids or w in blocked_windows:continue
                if w[0] in index and w[3] in index:eligible.append(w)
        if mix in blocked_ids:
            counts["blocked_source_records"]+=1;continue
        if eligible and mix not in eligible_ids:
            eligible_ids.add(mix);cases.append((mix,eligible[rng.integers(len(eligible))]))
    order=rng.permutation(len(cases))[:limit]
    selected=[cases[i] for i in order]
    counts["eligible_source_playlists"]=len(cases)
    return selected,dict(counts)
