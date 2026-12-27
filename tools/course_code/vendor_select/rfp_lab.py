"""Lab: evaluate four platform vendors from RFP scores, test the result for bias and weight sensitivity, then add PoC data."""
import rfp as R

rows = R.criterion_scores()
short = dict(zip(R.CRITERIA, ['fit', 'perf', 'security', 'ops', 'openness', 'viability', 'cost']))
print('1. Mean score per criterion (5 raters; cost scored as 5 x cheapest TCO / TCO)')
print('   ' + f"{'':<10}" + ''.join(f'{short[c]:>10}' for c in R.CRITERIA) + f"{'TCO m':>8}")
for v, row in rows.items():
    print(f'   {v:<10}' + ''.join(f'{row[c]:>10.2f}' for c in R.CRITERIA) + f'{R.TCO[v]:>8.2f}')
print('   weights %: ' + ', '.join(f'{short[c]} {w}' for c, (w, _) in R.CRITERIA.items()))

print('\n2. Knock-out criteria (security >= 3.0, viability >= 2.5)')
for v, fails in R.knocked_out(rows).items():
    print(f"   {v}: {'excluded: ' + ', '.join(fails) if fails else 'passes'}")

print('\n3. Weighted ranking of the remaining vendors')
for s, v in R.ranking(rows):
    print(f'   {v}  {s:.3f}')

print('\n4. Rater disagreement (standard deviation above 0.75): hold a calibration session')
for v, c, sd in R.disagreements():
    print(f'   {v} / {c}: scores {R.SCORES[v][c]}, sd {sd:.2f}')

print('\n5. Bias test: the architect scores Vendor C two points higher on every criterion')
biased = R.with_bias(R.SCORES, 'architect', 'Vendor C', 2)
for label, agg in (('mean', R.mean), ('trimmed mean', R.trimmed_mean)):
    top = R.ranking(R.criterion_scores(biased, agg=agg))
    print(f"   {label:<13} winner {top[0][1]} ({top[0][0]:.3f}), runner-up {top[1][1]} ({top[1][0]:.3f})")

print('\n6. Weight sensitivity: each weight moved up to +/-30%, 2,000 trials')
for v, share in R.sensitivity(rows).items():
    print(f'   {v} ranks first in {share:.0%}')

print('\n7. Proof of concept: replace rated performance with a timed benchmark on our workload')
poc = R.with_poc(rows)
for s, v in R.ranking(poc):
    print(f"   {v}  {s:.3f}  (performance {rows[v]['performance']:.1f} -> {poc[v]['performance']:.1f})")
print('   first under weight changes: ' + ', '.join(f'{v} {p:.0%}' for v, p in R.sensitivity(poc).items()))
b = poc['Vendor B']
print(f"   condition for Vendor B: openness and exit scored {b['openness and exit']:.1f}; negotiate data export and exit terms")
