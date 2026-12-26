"""Lab: embeddings for a data catalog. Run: python emb_lab.py"""
import numpy as np

import emb as E

lines = E.corpus()
idx, vecs = E.word_vectors(lines)
print('1. Word vectors: PPMI + SVD over %d generated sentences, %d words, %d dimensions'
      % (len(lines), len(idx), vecs.shape[1]))
for w in ['customer', 'revenue', 'shipment', 'employee']:
    print('   nearest to %-9s %s' % (w, E.nearest(w, idx, vecs)))
print('   cosine customer~item: %.2f (related words all score high; compare rankings, not raw values)'
      % float(vecs[idx['customer']] @ vecs[idx['item']]))

print('\n2. Finding tables: keyword, vector and hybrid search (top result)')
hits = {'keyword': 0, 'vector': 0, 'hybrid': 0}
for q, gold in E.QUERIES:
    res = {'keyword': E.top1(E.keyword_scores(q, E.CATALOG)),
           'vector': E.top1(E.vector_scores(q, E.CATALOG, idx, vecs)),
           'hybrid': E.top1(E.hybrid_scores(q, E.CATALOG, idx, vecs))}
    for k, v in res.items():
        hits[k] += v == gold
    print('   %-34s want %-18s kw %-18s vec %-18s hyb %s' % (q, gold, res['keyword'], res['vector'], res['hybrid']))
print('   correct out of %d: %s' % (len(E.QUERIES), hits))
print('   words the vector model knows in "invoice 88231":', E.content_words('invoice 88231', idx))

print('\n3. Matching column names across two systems (character trigrams, hashed to 256 dims)')
crm = ['cust_id', 'cust_name', 'postcode', 'signup_dt', 'loyalty_tier']
erp = ['customer_id', 'customer_name', 'postal_code', 'created_date', 'credit_limit']
for a, b, s in E.match_columns(crm, erp):
    print('   %-13s -> %-14s similarity %.2f' % (a, b or 'no match', s))

print('\n4. Storage: float32 against int8 for 10,000 catalogue vectors of 384 dimensions')
rng = np.random.default_rng(0)
V = rng.normal(size=(10_000, 384)).astype(np.float32)
V /= np.linalg.norm(V, axis=1, keepdims=True)
Qv, scale = E.quantize(V)
queries = V[rng.choice(10_000, 200, replace=False)] + rng.normal(scale=0.05, size=(200, 384)).astype(np.float32)
exact = (queries @ V.T).argmax(axis=1)
approx = (queries @ E.dequantize(Qv, scale).T).argmax(axis=1)
print('   float32 %.1f MB, int8 %.1f MB (+ scales)' % (V.nbytes / 1e6, Qv.nbytes / 1e6))
print('   same top-1 result for %d of 200 queries' % int((exact == approx).sum()))
err = np.abs(queries @ V.T - queries @ E.dequantize(Qv, scale).T).max()
print('   largest change in any similarity score: %.4f' % err)
