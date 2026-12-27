"""Lab: one-shot RAG versus agentic RAG on single-hop, multi-hop, numeric and unanswerable questions."""
import random

import arag as A

docs, facts, silver, gold = A.knowledge()
qs = A.questions(facts, silver, gold)
types = ['single-hop', 'multi-hop', 'numeric', 'unanswerable']
print(f'1. {len(docs)} documents (ownership, lineage, one FAQ); {len(qs)} questions: ' +
      ', '.join(f"{t} {sum(q['type'] == t for q in qs)}" for t in types))

print('\n2. A multi-hop question, step by step')
qa = next(q for q in qs if q['type'] == 'multi-hop')
print(f"   Q: {qa['q']}   (expected {qa['answer']})")
r1 = A.one_shot(qa, docs, random.Random(0))
print(f"   one-shot: retrieved {[d['id'] for d in A.search(docs, qa['q'])]} -> answers {r1['answer']}")
trace = []
r2 = A.agent(qa, docs, random.Random(0), slip=0.0, trace=trace)
for i, (q, ids) in enumerate(trace, 1):
    print(f'   agent step {i}: search "{q.strip()}" -> {ids}')
print(f"   agent answers {r2['answer']} after {r2['searches']} searches and {r2['llm']} model calls")

print(f"\n3. Results (agent slip 5%)\n   {'style':<10}" + ''.join(f'{t:>14}' for t in types) +
      f"{'overall':>9}{'wrong':>7}{'calls':>7}{'searches':>10}")
for name, fn in (('one-shot', A.one_shot), ('agentic', A.agent)):
    s = A.evaluate(fn, qs, docs)
    print(f'   {name:<10}' + ''.join(f"{s['by_type'][t]:>14.0%}" for t in types) +
          f"{s['overall']:>9.0%}{s['wrong']:>7}{s['llm']:>7.1f}{s['searches']:>10.1f}")
print('   the agent routes counts to SQL, follows lineage to a second search, and abstains without evidence')

print('\n4. Where the agent\'s extra calls go')
for t in types:
    sub = [q for q in qs if q['type'] == t]
    s = A.evaluate(A.agent, sub, docs, slip=0.0)
    print(f"   {t:<13} {s['llm']:.1f} model calls, {s['searches']:.1f} searches")
