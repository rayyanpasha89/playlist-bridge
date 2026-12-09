"""Sparse exact content retrieval; no fitted deep model or ANN claims."""
import json
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer,CountVectorizer
from retrieval.offline import topk,rrf

def positive_topk(scores,k,exclude=()):
    s=np.asarray(scores,dtype=float)
    return topk(np.where(np.isfinite(s)&(s>0),s,-np.inf),k,exclude)

class MetadataBM25:
    def __init__(self,docs):
        self.counts=CountVectorizer(token_pattern=r"(?u)\b\w+\b").fit_transform(docs).tocsr()
        n=self.counts.shape[0]
        df=np.asarray((self.counts>0).sum(axis=0)).ravel()
        idf=np.log1p((n-df+.5)/(df+.5))
        dl=np.asarray(self.counts.sum(axis=1)).ravel()
        denom=1.2*(.25+.75*dl/max(dl.mean(),1e-12))
        m=self.counts.astype(float).tocoo()
        m.data=m.data*2.2/(m.data+denom[m.row])*idf[m.col]
        self.bm=m.tocsr()
    def score(self,near,far):
        q=2*self.counts[near].sign()+self.counts[far].sign()
        return (self.bm@q.T).toarray().ravel()

class TagSimilarity:
    def __init__(self,rows):
        self.tag_counts=[];prevalence={}
        def docs():
            for raw in rows:
                tags=json.loads(raw)
                self.tag_counts.append(len(tags))
                for k in tags:prevalence[k]=prevalence.get(k,0)+1
                yield {k:np.log1p(float(v)) for k,v in tags.items()}
        x=DictVectorizer(dtype=np.float32).fit_transform(docs()).tocsr()
        self.matrix=TfidfTransformer(norm="l2").fit_transform(x).tocsr()
        self.prevalence=prevalence
    def score(self,near,far):
        return (self.matrix@(2*self.matrix[near]+self.matrix[far]).T).toarray().ravel()

class AcousticSimilarity:
    def __init__(self,frame):
        # Robust scales from catalog only. Tempo on log scale; no artificial imputation.
        self.tempo=np.log(frame.msd_tempo.to_numpy(float))
        self.loud=frame.msd_loudness.to_numpy(float)
        self.key=frame.msd_key.to_numpy(float)
        self.mode=frame.msd_mode.to_numpy(float)
        self.kconf=frame.msd_key_confidence.to_numpy(float)
        self.mconf=frame.msd_mode_confidence.to_numpy(float)
        self.valid=np.isfinite(self.tempo)&np.isfinite(self.loud)
        def scale(x):
            q=np.nanpercentile(x,[25,75])
            return max(float(q[1]-q[0]),1e-6)
        self.ts=scale(self.tempo);self.ls=scale(self.loud)
    def one(self,i,harmony=False):
        if not self.valid[i]:return np.zeros(len(self.tempo)),False
        dist=(np.abs(self.tempo-self.tempo[i])/self.ts+np.abs(self.loud-self.loud[i])/self.ls)/2
        if harmony:
            # Exploratory pitch-class proximity, NOT a validated harmonic-mixing rule.
            kd=np.abs(self.key-self.key[i])
            kw=np.minimum(self.kconf,self.kconf[i])
            mw=np.minimum(self.mconf,self.mconf[i])
            extra=np.nan_to_num(kw*np.minimum(kd,12-kd)/6,nan=0.)+np.nan_to_num(mw*(self.mode!=self.mode[i]),nan=0.)
            dist=dist+.5*extra
        return np.where(self.valid,np.exp(-dist),0.),True
    def score(self,near,far,harmony=False):
        a,ok_a=self.one(near,harmony);b,ok_b=self.one(far,harmony)
        return (2*a+b)/max(1,2*ok_a+ok_b)

def fuse(rankings,n,k,exclude,positive=True):
    scores=rrf(rankings,n)
    return positive_topk(scores,k,exclude) if positive else topk(scores,k,exclude)
