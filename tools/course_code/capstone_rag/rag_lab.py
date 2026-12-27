"""Lab: improve an enterprise knowledge assistant step by step and measure answers, staleness and leaks."""
import kb as K

answerable = sum(1 for q in K.QUESTIONS if q[2] is not None)
restricted = len(K.QUESTIONS) - answerable
print(f'1. {len(K.DOCS)} documents ({sum(not d["current"] for d in K.DOCS)} superseded, '
      f'{sum("all" not in d["acl"] for d in K.DOCS)} restricted), {len(K.USERS)} users')
print(f'   {len(K.QUESTIONS)} questions: {answerable} answerable, {restricted} the asker must not be answered')

fixed = K.BM25(K.build(K.chunk_fixed))
sections = K.BM25(K.build(K.chunk_sections))
steps = [
    ('naive: fixed chunks, no filters', fixed, 'none', False),
    ('+ access filter after ranking', fixed, 'post', False),
    ('+ access filter before ranking', fixed, 'pre', False),
    ('+ current versions only', fixed, 'pre', True),
    ('+ section chunks with titles', sections, 'pre', True),
]
print('\n2. Step by step (top 3 chunks; the answer is judged on the top chunk)')
print(f"   {'pipeline':<34}{'correct':>9}{'stale':>7}{'missed':>8}{'leaks':>7}{'refused ok':>12}{'context':>9}")
for name, index, acl, cur in steps:
    r = K.evaluate(index, acl, cur)
    print(f"   {name:<34}{r['correct']:>5}/{answerable:<3}{r['stale']:>7}{r['missed']:>8}{r['leaks']:>7}"
          f"{r['refused_ok']:>8}/{restricted:<3}{r['context'] / answerable:>9.2f}")

print('\n3. Why filter before ranking: Ben asks about annual leave')
q = 'How many days of annual leave do employees get?'
for acl in ('none', 'post', 'pre'):
    hits = K.retrieve(fixed, 'ben', q, acl)
    print(f"   {acl:<5} -> {len(hits)} chunk{'s' if len(hits) != 1 else ''}: {', '.join(h['doc'] for h in hits) or '-'}")

print('\n4. The final pipeline answering with citations')
for user, q in [('ben', 'What is the nightly hotel limit for business travel?'),
                ('ben', 'What is the due diligence budget for Project Falcon?'),
                ('dara', 'What is the due diligence budget for Project Falcon?')]:
    print(f'   {user}: {q}\n      {K.answer(sections, user, q)}')
