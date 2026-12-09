"""Local baseline service; no cloud or learned coherence claims."""
from time import perf_counter
import numpy as np
from retrieval.playlist_context import Structural
from retrieval.modalities import positive_topk,fuse
from retrieval.joint_bridge import MarkovBridge

class DemoService:
    def __init__(self,corpus,tags):
        self.c=corpus;self.tags=tags;self.aa=Structural(corpus.interactions)
        self.decoder=MarkovBridge(corpus.edges,corpus.popularity.copy())
        self.n=len(corpus.songs)
    def recommend(self,a,d,k=500,limit=5):
        if not (0<=a<self.n and 0<=d<self.n) or a==d:raise ValueError("Choose two distinct known tracks")
        start=perf_counter();pools=[]
        for near,far in ((a,d),(d,a)):
            g=positive_topk(self.aa.score(near,far,True),2*k,(a,d))
            t=positive_topk((self.tags@(2*self.tags[near]+self.tags[far]).T).toarray().ravel(),2*k,(a,d))
            pools.append(fuse([g,t],self.n,k,(a,d)))
        pairs=self.decoder.rank(a,d,pools[0][:100],pools[1][:100],"independent",limit)
        result=[]
        for b,c in pairs:
            path=[a,int(b),int(c),d]
            counts=[int(self.c.edges[x,y]) for x,y in zip(path,path[1:])]
            result.append({"tracks":path,"observed_transition_counts":counts})
        return {"bridges":result,"candidate_counts":[len(p) for p in pools],"local_ms":(perf_counter()-start)*1000}
