"""Lab: compare keyword, dense and hybrid retrieval, then add reranking, filters and query rewriting."""
import hybrid as H

docs = H.corpus()
qs = H.queries(docs)
bm25, dense, rr = H.BM25(docs), H.Dense(docs), H.Reranker(docs)
KINDS = ['paraphrase', 'fault code', 'equipment + symptom', 'all']


def row(name, result):
    print(f'   {name:<28}' + ''.join(f'{result[k][2]:>12.3f}' for k in KINDS))


print(f'1. Data: {len(docs)} maintenance notes, {len(qs)} questions ({", ".join(KINDS[:3])}), 40 of each')
print(f'   sample note: {docs[0]["text"]}')
print('\n2. One retriever at a time, nDCG@10 (1.000 = every relevant note at the top)')
print(f"   {'':<28}" + ''.join(f'{k[:11]:>12}' for k in KINDS))
row('BM25 (keywords)', H.evaluate(lambda t: bm25.search(t), qs))
row('dense (embedding)', H.evaluate(lambda t: dense.search(t), qs))
print('   keywords win on codes and ids; the embedding wins on paraphrase but misses jargon and blurs identifiers')

print('\n3. Fusion of the two top-50 lists')
row('RRF (k = 60)', H.evaluate(lambda t: H.rrf(dense.search(t), bm25.search(t)), qs))
for a in (0.1, 0.3, 0.5, 0.7, 0.9):
    row(f'weighted, dense weight {a}', H.evaluate(lambda t: H.weighted(dense.search(t), bm25.search(t), a), qs))
print('   RRF needs no tuning but gives the weak retriever an equal vote; a weight tuned on your own questions does better')

print('\n4. Reranking the head of the fused list (weighted, dense weight 0.3)')
fuse = lambda t: H.weighted(dense.search(t), bm25.search(t), 0.3)
for top in (5, 10, 20, 50):
    rr.pairs = 0
    res = H.evaluate(lambda t: rr.rerank(t, fuse(t), top=top), qs)
    print(f'   rerank top {top:<3}: nDCG@10 {res["all"][2]:.3f}, MRR {res["all"][1]:.3f}, '
          f'{rr.pairs // len(qs)} query-passage pairs scored per question')
print('   a cross-encoder runs a model once per pair: cost grows in step with depth, so stop where the gain no longer pays')

print('\n5. Metadata filter: only notes from the harbour site')
sq = H.site_queries(docs)
allow = {d['id'] for d in docs if d['site'] == 'harbour'}
print(f'   {len(allow)} of {len(docs)} notes pass the filter, {len(sq)} questions')
for mode in ('post', 'pre'):
    found, short = [], 0
    for q in sq:
        res = H.filtered(lambda allow=None: H.weighted(dense.search(q['text'], allow=allow),
                                                       bm25.search(q['text'], allow=allow), 0.3), allow, mode)
        short += len(res) < min(10, len(allow))
        found.append(H.metrics(res, q['rel'])[0])
    print(f'   {mode}-filter: recall@10 {sum(found) / len(found):.3f}, '
          f'{short} of {len(sq)} questions returned fewer than 10 results')

print('\n6. Query rewriting: technicians type abbreviations')
aq = H.abbreviated_queries(docs)
for name, rw in (('as typed', lambda t: t), ('abbreviations expanded', H.rewrite)):
    res = H.evaluate(lambda t: H.weighted(dense.search(rw(t)), bm25.search(rw(t)), 0.3), aq)
    print(f'   {name:<24} nDCG@10 {res["all"][2]:.3f}   e.g. {aq[0]["text"]!r} -> {rw(aq[0]["text"])!r}')
