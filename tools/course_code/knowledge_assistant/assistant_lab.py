"""Lab: build the knowledge assistant release by release and decide each release from a scorecard."""
import assistant as A

docs = A.corpus()
qs = A.questions(docs)
kinds = {}
for q in qs:
    kinds[q['kind']] = kinds.get(q['kind'], 0) + 1
print(f'1. {len(docs)} notes across {len(A.SITE_GROUPS)} sites, '
      f"{sum(d['acl'] == {'all-sites'} for d in docs)} readable by every site, the rest by their own site only")
print(f'   {len(qs)} questions from technicians: ' + ', '.join(f'{v} {k}' for k, v in kinds.items()))

releases = [
    ('v0 dense only', dict()),
    ('v1 + keyword (hybrid 0.3)', dict(retrieval='hybrid')),
    ('v2 + rerank top 20', dict(retrieval='hybrid', rerank=20)),
    ('v3 + permission filter', dict(retrieval='hybrid', rerank=20, acl=True)),
    ('v4 + abstain below 1.0', dict(retrieval='hybrid', rerank=20, acl=True, abstain=1.0)),
]
print(f"\n2. Release scorecard\n   {'release':<28}{'nDCG@10':>8}{'leaks':>7}{'abstains right':>16}{'false abstain':>15}{'rerank pairs':>14}")
for name, kw in releases:
    s = A.scorecard(A.Assistant(docs, **kw), docs, qs)
    print(f"   {name:<28}{s['ndcg']:>8.3f}{s['leaks']:>7}{s['abstain_ok']:>16.0%}{s['false_abstain']:>15.1%}{s['pairs']:>14.0f}")
print('   nDCG is judged on notes the asking user may read, so the filter also removes unreadable noise')

print('\n3. Choosing the abstention threshold (v4 settings)')
for th in (0.25, 0.5, 1.0, 1.5, 2.0):
    s = A.scorecard(A.Assistant(docs, retrieval='hybrid', rerank=20, acl=True, abstain=th), docs, qs)
    print(f"   threshold {th:<5} abstains right {s['abstain_ok']:>5.0%}, false abstain {s['false_abstain']:>6.1%}, nDCG {s['ndcg']:.3f}")
print('   above 1.0 the assistant refuses 37% of answerable questions; these synthetic unknown codes are easy to spot,')
print('   real unanswerable questions are not, so tune the threshold on logged questions')

print('\n4. Release gates for go-live: leaks = 0, abstains right >= 90%, false abstain <= 5%, nDCG >= 0.85')
for name, kw in releases:
    s = A.scorecard(A.Assistant(docs, **kw), docs, qs)
    gates = [s['leaks'] == 0, s['abstain_ok'] >= 0.9, s['false_abstain'] <= 0.05, s['ndcg'] >= 0.85]
    print(f"   {name:<28} {'GO' if all(gates) else 'NO-GO'}  ({sum(gates)} of 4 gates)")
