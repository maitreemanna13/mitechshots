"""Lab: run the architecture recommender on seven client briefs and evaluate it (local, no paid API)."""
import recommender as R

model = R.LocalModel({k: list(v) for k, v in R.FAULTS.items()})
audit, results = [], []
for brief in R.BRIEFS:
    results.append(R.recommend(brief, model, audit))

print('1. Extracted requirements (missing facts become questions, never guesses)')
for r in results:
    q = r.get('requirements')
    if q:
        print(f"   {q['client']:<21} fresh {R.human_freshness(q['freshness_seconds']):<11} {q['daily_volume_gb']:>5} GB/day  "
              f"sources {','.join(q['sources']):<15} team {q['team_size']:>2}  budget {q['budget_per_month'] or '?':>7}  "
              f"pii {'yes' if q['pii'] else 'no ':<3}  residency {q['residency']}")

print('\n2. Decisions: rules score the patterns; the model only writes')
for r in results:
    top = r['options'][0]
    alt = ', '.join(f"{o['pattern']} {o['score']}" for o in r['options'][1:]) or '-'
    print(f"   {r['client']:<21} -> {top['pattern']:<16} score {top['score']:>3}  est. {top['cost']:>6,}/month  "
          f"add {'+'.join(r['addons']) or '-':<25} others: {alt}")
    for note in top['notes']:
        print(f'   {"":<24} risk: {note}')
    for q in r['questions']:
        print(f'   {"":<24} question: {q}')

print('\n3. Rejected patterns for one client (Aster Mobility) and why')
for pid, why in next(r for r in results if r['client'] == 'Aster Mobility')['rejected']:
    print(f'   {pid:<16} {why}')

print('\n4. Retrieval as a cross-check (it finds related patterns; it does not decide)')
agree = 0
for r in results:
    top_doc = r['retrieved'][0][1]
    same = top_doc == r['options'][0]['pattern']
    agree += same
    print(f"   {r['client']:<21} query \"{R.query_terms(r['requirements'])}\" -> {top_doc}{'' if same else '   (differs from the rules)'}")
print(f'   retrieval top result matches the rules for {agree} of {len(results)} clients')

print('\n5. Draft checks (grounding, sections, citations, required controls)')
for row in audit:
    if row[1].startswith('draft') and row[2] != 'ok':
        print(f'   {row[0]:<21} {row[1]} rejected: {row[2]}')
print(f'   writer calls {model.calls}, rejected drafts {sum(1 for a in audit if a[1].startswith("draft") and a[2] != "ok")}')

print('\n6. Final recommendation for Aster Mobility (after one rejected draft)')
for line in next(r for r in results if r['client'] == 'Aster Mobility')['draft'].splitlines():
    print(f'   {line}')

print('\n7. Evaluation against a senior architect\'s choices')
match = 0
for r in results:
    chosen, expert = r['options'][0]['pattern'], R.EXPERT[r['client']]
    match += chosen == expert
    print(f"   {r['client']:<21} tool {chosen:<16} expert {expert:<52} {'match' if chosen == expert else 'DIFFERENT'}  status {r['status']}")
print(f'   matches {match} of {len(results)}; sent to human review {sum(r["status"] == "human review" for r in results)} of {len(results)}')

print('\n8. Audit log and token estimate')
print(f'   audit entries {len(audit)}; statuses: ' + ', '.join(f'{k} {v}' for k, v in sorted(
    {s: sum(1 for r in results if r["status"] == s) for s in {r["status"] for r in results}}.items())))
tok = sum(R.tokens(b) for b in R.BRIEFS) + sum(R.tokens(r['draft']) for r in results)
print(f'   about {tok:,} tokens of briefs and drafts for 7 clients if a hosted model did the writing (illustrative)')
