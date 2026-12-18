"""Lab: an embedding pipeline and a vector store with metadata filters, caching and model versioning."""
import numpy as np

import vstore as V

rows = V.corpus()
print(f'1. Corpus: {len(rows)} chunks ({len(V.SITES)} sites x {len(V.EQUIPMENT)} equipment x {len(V.TOPICS)} topics)')
print(f"   example: [{rows[0]['id']}] {rows[0]['text']}")

print('\n2. Embedding pipeline: batches of 32, retries on transient errors, cache by (model, content hash)')
model = V.TrigramModel(fail_every=4)
pipe = V.EmbeddingPipeline(model)
vecs = pipe.run(rows)
print(f"   first run:   embedded {pipe.stats['embedded']}, batches {pipe.stats['batches']}, retries {pipe.stats['retries']}, cache hits {pipe.stats['cache hits']}")
changed = [dict(r) for r in rows]
changed[0]['text'] += ' Use a calibrated torque wrench.'
before = dict(pipe.stats)
pipe.run(changed)
print(f"   one chunk edited, rerun: embedded {pipe.stats['embedded'] - before['embedded']}, "
      f"cache hits {pipe.stats['cache hits'] - before['cache hits']}")
model.fail_every = 0

store = V.VectorStore()
store.upsert(rows, vecs, model.name)
print(f'   stored {len(rows)} vectors of {model.dim} dimensions as float32: {store.bytes_stored():,} bytes')

qs = V.queries(rows)
print('\n3. Search quality on 60 questions that do not name a site (the site comes from the user profile)')
print(f"   {'k':>3} {'no filter':>10} {'site filter':>12}")
for k in (1, 3, 5):
    print(f'   {k:>3} {V.recall_at_k(store, model, qs, k):>10.2f} {V.recall_at_k(store, model, qs, k, where_site=True):>12.2f}')
q, gold, site = qs[0]
v = model.embed_batch([q])[0]
print(f'   "{q}" for a {site} user')
fmt = lambda res: ', '.join(f'{i} {sc:.3f}' for i, sc in res)
print(f'     no filter:   {fmt(store.search(v, model.name, 3))}')
print(f"     site filter: {fmt(store.search(v, model.name, 3, where={'site': site}))}")

print('\n4. Filter before ranking, not after')
post = returned = 0
for q, gold, site in qs:
    res = store.search(model.embed_batch([q])[0], model.name, 3)
    kept = [i for i, _ in res if i.startswith(site[:3].lower())]
    post += gold in kept
    returned += len(kept)
print(f'   top 3 then drop other sites: recall {post / len(qs):.2f}, {returned / len(qs):.2f} results left on average')
print(f'   filter then top 3:           recall {V.recall_at_k(store, model, qs, 3, where_site=True):.2f}, 3.00 results')

print('\n5. Never mix embedding model versions')
m2 = V.TrigramModel('tri-256-v2', seed=2)
try:
    V.recall_at_k(store, m2, qs, 3, where_site=True)
except ValueError as e:
    print(f'   guard: {e}')
print(f'   without the guard, v2 queries against v1 vectors: recall@3 {V.recall_at_k(store, m2, qs, 3, where_site=True, check_model=False):.2f}'
      f' (v1 against v1: {V.recall_at_k(store, model, qs, 3, where_site=True):.2f})')

print('\n6. Storage: float16 halves the bytes')
s16 = V.VectorStore()
s16.upsert(rows, vecs, model.name, dtype=np.float16)
qv = model.embed_batch([q for q, _, _ in qs])
same = sum(store.search(v, model.name, 1)[0][0] == s16.search(v, model.name, 1, dtype=np.float16)[0][0] for v in qv)
print(f'   float32 {store.bytes_stored():,} bytes, float16 {s16.bytes_stored():,} bytes; same top result for {same} of {len(qs)} questions')
per_million = 1_000_000 * model.dim * 4 / 1e9
print(f'   at 1 million chunks: {per_million:.2f} GB in float32, {per_million / 2:.2f} GB in float16 (vectors only)')
