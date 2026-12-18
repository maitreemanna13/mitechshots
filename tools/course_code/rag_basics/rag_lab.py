"""Lab: a minimal RAG pipeline over Corvane Engineering's plant documents (numpy, no model or API)."""
import rag as R

chunks = R.chunk(R.DOCS)
ix = R.Index(chunks)
kinds = {}
for c in chunks:
    kinds[c['kind']] = kinds.get(c['kind'], 0) + 1
print(f'1. Knowledge base: {len(R.DOCS)} documents ({", ".join(f"{k} {v}" for k, v in kinds.items())}), '
      f'{len(chunks)} chunks, vocabulary of {len(ix.vocab)} words')

print('\n2. Questions answered from the top 3 retrieved chunks, with citations')
rows = R.run(R.QUESTIONS, ix, k=3)
for r in rows:
    mark = 'ok ' if r['correct'] else 'BAD'
    print(f"   {mark} {r['q']}")
    print(f"       -> {r['answer']['text']} [{r['answer']['citation']}]")

print('\n3. How much context to send: top 1, top 3, or every document')
print(f"   {'context':<14} {'right doc retrieved':>20} {'correct':>8} {'tokens per question':>20}")
for k, label in ((1, 'top 1'), (3, 'top 3'), (len(chunks), 'all documents')):
    rs = R.run(R.QUESTIONS, ix, k)
    print(f"   {label:<14} {sum(r['hit'] for r in rs):>17}/{len(rs)} {sum(r['correct'] for r in rs):>5}/{len(rs)} "
          f"{sum(r['context_tokens'] for r in rs) / len(rs):>20.0f}")

print('\n4. Questions the documents cannot answer: abstain instead of guessing')
for q in R.OUT_OF_SCOPE:
    p = ix.search(q, 3)
    a = R.answer(q, p, ix.weight)
    print(f"   {q}  top score {p[0][0]:.3f} -> {a['text'] or 'not found in the knowledge base'}")
print('   answer coverage threshold sweep (in-scope correct / out-of-scope answered):')
for th in (0.0, 0.2, 0.4, 0.6):
    ok = sum((a := R.answer(q, ix.search(q, 3), ix.weight, min_coverage=th))['text'] is not None and e in a['text']
             for q, _, e in R.QUESTIONS)
    bad = sum(R.answer(q, ix.search(q, 3), ix.weight, min_coverage=th)['text'] is not None for q in R.OUT_OF_SCOPE)
    print(f'     {th:.1f}: {ok}/{len(R.QUESTIONS)} correct, {bad}/{len(R.OUT_OF_SCOPE)} out-of-scope answered')

print('\n5. Not every question is a retrieval question')
q = 'How many runbooks mention P-101?'
top = [c['doc'] for _, c in ix.search(q, 3)]
print(f'   "{q}"')
print(f'   counting the top 3 retrieved chunks gives {len(top)}: {", ".join(top)}  (one is a manual; others may be missed)')
print(f'   a metadata query gives {len(R.count_by_metadata(R.DOCS, "runbook", "P-101"))}: {", ".join(R.count_by_metadata(R.DOCS, "runbook", "P-101"))}')
for q in ('How many runbooks mention P-101?', 'Is P-101 running right now?', 'How often are the P-101 bearings greased?'):
    print(f'   route "{q}" -> {R.route(q)}')
