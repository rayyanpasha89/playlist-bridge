"""Exact offline retrieval baselines; no AWS or ANN performance claims."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer

def topk(scores, k, exclude=()):
    scores = np.asarray(scores,dtype=float).copy()
    scores[list(exclude)] = -np.inf
    order = np.argsort(-scores,kind="stable")
    return order[np.isfinite(scores[order])][:k]

def rrf(rankings, n, constant=60):
    scores = np.zeros(n,dtype=float)
    for ranking in rankings:
        ids = np.asarray(ranking,dtype=int)
        scores[ids] += 1/(constant+1+np.arange(len(ids)))
    return scores

class OfflineRetrieval:
    def __init__(self, corpus, budget=100):
        self.c = corpus
        self.n = len(corpus.songs)
        self.k = min(budget,self.n-2)
        self.prior = corpus.popularity/corpus.popularity.sum()
        self.forward = (corpus.edges,corpus.skips)
        self.backward = (corpus.skips.T.tocsr(),corpus.edges.T.tocsr())
        self.tfidf = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b",ngram_range=(1,2),dtype=np.float32).fit_transform(corpus.documents)
        self.counts = CountVectorizer(token_pattern=r"(?u)\b\w+\b").fit_transform(corpus.documents).tocsr()
        df = np.asarray((self.counts>0).sum(axis=0)).ravel()
        self.idf = np.log1p((self.n-df+.5)/(df+.5))
        dl = np.asarray(self.counts.sum(axis=1)).ravel()
        self.denom = 1.2*(.25+.75*dl/max(dl.mean(),1e-12))
        # BM25 postings normalized once, sparse storage only.
        self.bm = self.counts.astype(np.float64).tocoo()
        self.bm.data = self.bm.data*2.2/(self.bm.data+self.denom[self.bm.row])*self.idf[self.bm.col]
        self.bm = self.bm.tocsr()

    def graph(self,a,d,slot,both=True):
        left = self.forward[slot].getrow(a).toarray().ravel()
        s = (left+5*self.prior)/(left.sum()+5)
        if both:
            right = self.backward[slot].getrow(d).toarray().ravel()
            s = (s+(right+5*self.prior)/(right.sum()+5))/2
        return s

    def text(self,a,d,slot,method):
        near,far = (a,d) if slot==0 else (d,a)
        if method=="tfidf":
            return (self.tfidf @ (2*self.tfidf[near]+self.tfidf[far]).T).toarray().ravel()
        q = 2*self.counts[near].sign()+self.counts[far].sign()
        return (self.bm @ q.T).toarray().ravel()

    def retrieve(self,a,d,slot,method):
        exclude=(a,d)
        if method=="random":
            rng=np.random.default_rng(np.random.SeedSequence([42,a,d,slot]))
            return topk(rng.random(self.n),self.k,exclude)
        if method=="popularity":
            return topk(self.prior,self.k,exclude)
        if method in ("opener","graph"):
            return topk(self.graph(a,d,slot,method=="graph"),self.k,exclude)
        if method in ("tfidf","bm25"):
            return topk(self.text(a,d,slot,method),self.k,exclude)
        channels=method.split("+")
        scores=[]
        for ch in channels:
            s=self.graph(a,d,slot) if ch=="graph" else self.text(a,d,slot,ch)
            scores.append(topk(s,min(2*self.k,self.n-2),exclude))
        return topk(rrf(scores,self.n),self.k,exclude)
