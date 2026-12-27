"""Case study: Corvane Engineering's knowledge assistant, built in releases and measured at each one.

Reuses the retrieval components from the hybrid search lab (../hybrid_search/hybrid.py) and adds what a production
assistant needs around them: document permissions by site, abstention when the evidence is weak, and a release
scorecard covering quality, safety and cost. Corvane Engineering is fictional.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hybrid_search'))
import hybrid as H  # noqa: E402

SITE_GROUPS = {s: f'site-{s}' for s in H.SITES}


def corpus(seed=7):
    """Hybrid-lab notes plus ACLs: 60% readable by every site, 40% only by their own site."""
    rnd = random.Random(seed + 100)
    docs = H.corpus(seed=seed)
    for d in docs:
        d['acl'] = {'all-sites'} if rnd.random() < 0.6 else {SITE_GROUPS[d['site']]}
    return docs


def users():
    return {f'tech-{s}': {SITE_GROUPS[s], 'all-sites'} for s in H.SITES}


def questions(docs, seed=13):
    """Hybrid-lab questions asked by technicians from random sites, plus questions about fault codes that do not
    exist. Relevance is restricted to what the asking user may read; unanswerable questions have no relevant notes."""
    rnd = random.Random(seed)
    us = users()
    acl = {d['id']: d['acl'] for d in docs}
    qs = []
    for q in H.queries(docs):
        user = rnd.choice(sorted(us))
        rel = {i for i in q['rel'] if acl[i] & us[user]}
        if rel:
            qs.append(dict(q, user=user, rel=rel))
    for i in range(20):
        qs.append(dict(kind='unanswerable', text=f'what does fault E-{rnd.randrange(10000, 99999)} mean', rel=set(),
                       user=rnd.choice(sorted(us))))
    return qs


class Assistant:
    """One release = a set of switches. retrieval: 'dense' or 'hybrid'. rerank: depth or 0. acl: filter in search.
    abstain: minimum reranker score for the best passage, else answer 'I don't know'."""

    def __init__(self, docs, retrieval='dense', rerank=0, acl=False, abstain=None):
        self.docs = docs
        self.by_id = {d['id']: d for d in docs}
        self.bm25, self.dense, self.rr = H.BM25(docs), H.Dense(docs), H.Reranker(docs)
        self.retrieval, self.rerank, self.acl, self.abstain = retrieval, rerank, acl, abstain
        self.groups = users()

    def ask(self, user, text, k=10):
        allow = {d['id'] for d in self.docs if d['acl'] & self.groups[user]} if self.acl else None
        if self.retrieval == 'dense':
            ranked = self.dense.search(text, allow=allow)
        else:
            ranked = H.weighted(self.dense.search(text, allow=allow), self.bm25.search(text, allow=allow), 0.3)
        if self.rerank:
            ranked = self.rr.rerank(text, ranked, top=self.rerank)
        if self.abstain is not None:
            best = self.rr.score(text, ranked[0][0]) if ranked else 0.0
            if best < self.abstain:
                return []
        return ranked[:k]


def scorecard(assistant, docs, qs):
    us = users()
    acl = {d['id']: d['acl'] for d in docs}
    ndcg, leaks, abst_ok, false_abst, answerable = [], 0, 0, 0, 0
    assistant.rr.pairs = 0
    for q in qs:
        res = assistant.ask(q['user'], q['text'])
        leaks += sum(1 for i, _ in res if not acl[i] & us[q['user']])
        if q['kind'] == 'unanswerable':
            abst_ok += not res
        else:
            answerable += 1
            false_abst += not res
            ndcg.append(H.metrics(res, q['rel'])[2] if res else 0.0)
    unans = sum(q['kind'] == 'unanswerable' for q in qs)
    return dict(ndcg=sum(ndcg) / len(ndcg), leaks=leaks, abstain_ok=abst_ok / unans,
                false_abstain=false_abst / answerable, pairs=assistant.rr.pairs / len(qs))
