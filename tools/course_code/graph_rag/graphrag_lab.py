"""Lab: build a knowledge graph from documents and compare graph traversal with chunk retrieval."""
from collections import Counter
from statistics import mean

import graphrag as G

w = G.world()
docs = G.documents(w)
print(f"1. Corpus: {len(docs)} documents: {len(w['equipment'])} register entries, {len(w['incidents'])} incident "
      f"reports, {len(w['recalls'])} recall notices")
for kind in ('register', 'incident', 'recall'):
    print(f"   {kind:<9} {next(d['text'] for d in docs if d['kind'] == kind)}")

print('\n2. Extraction: patterns stand in for an LLM extraction prompt')
triples = [t for d in docs for t in G.extract(d)]
missed = [d for d in docs if not G.extract(d)]
print(f'   {len(triples)} triples from {len(docs) - len(missed)} documents; {len(missed)} documents yielded nothing:')
for d in missed:
    print(f"     {d['text']}")
names = Counter(o for s, r, o, _ in triples if r == 'SUPPLIED_BY')
print(f'   supplier names as written: {len(names)} distinct strings for {len(G.SUPPLIERS)} suppliers')

print('\n3. Entity resolution')
raw, g = G.Graph(triples, resolve_entities=False), G.Graph(triples)
print(f'   nodes before {len(raw.nodes)}, after {len(g.nodes)}; edges {g.edges()}')
qs = G.questions(w)
kinds = sorted({q['kind'] for q in qs})
print(f"   {len(qs)} multi-hop questions; answer F1 by traversal ({', '.join(kinds)})")
for name, gr in (('without resolution', raw), ('with resolution', g)):
    scores = {k: mean(G.f1(q['ask'][0](gr, *q['ask'][1:]), q['answer']) for q in qs if q['kind'] == k) for k in kinds}
    print(f'   {name:<19} ' + '  '.join(f'{scores[k]:.3f}' for k in kinds))

print('\n4. Chunk retrieval with a perfect reader (it can only use what was retrieved)')
q = next(q for q in qs if q['kind'] == 'recall exposure')
print(f"   e.g. {q['text']} needs {len(q['support'])} documents; the register entries never mention the recall")
print(f"   {'top k':>6} {'answer F1':>10} {'evidence recall':>16}")
for k in (5, 10, 20, 40):
    res = [G.chunk_answer(docs, q, k) for q in qs]
    print(f"   {k:>6} {mean(G.f1(a, q['answer']) for (a, _), q in zip(res, qs)):>10.3f} "
          f"{mean(len(s & q['support']) / len(q['support']) for (_, s), q in zip(res, qs)):>16.3f}")
print(f"   graph traversal: answer F1 {mean(G.f1(q['ask'][0](g, *q['ask'][1:]), q['answer']) for q in qs):.3f}")

print('\n5. A global question: what are the three most common failure modes?')
truth = Counter(i['failure'] for i in w['incidents'])
print(f'   truth over all {sum(truth.values())} incidents: {truth.most_common(3)}')
sample = G.chunk_retrieve(docs, 'which failure stopped equipment most often', 10)
seen = Counter(t[2] for d in sample for t in G.extract(d) if t[1] == 'FAILURE')
print(f'   chunk RAG, top 10 chunks: sees {sum(seen.values())} incidents -> {[f for f, _ in seen.most_common(3)]}')
cs = G.communities(g)
top, total = G.global_answer([G.summarise(g, c) for c in cs])
print(f'   GraphRAG: {len(cs)} communities (sizes {sorted(len(c) for c in cs)}), map-reduce over their summaries '
      f'-> {top}, covering {sum(total.values())} incidents')
print(f'   indexing cost: {len(docs)} extraction calls + {len(cs)} summary calls, against 0 for chunk RAG; '
      f'query cost: {len(cs)} map calls + 1 reduce, against 1')
