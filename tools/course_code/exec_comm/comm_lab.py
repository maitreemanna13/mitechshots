"""Lab: check two drafts of the same message for executives, then turn platform metrics into a status headline."""
import execcomm as E

print('1. The same news, two drafts')
a, b = E.analyse(E.DRAFT_TECHNICAL), E.analyse(E.DRAFT_EXECUTIVE)
print(f"   {'':<32}{'technical':>11}{'executive':>11}")
for key in a:
    fa, fb = a[key], b[key]
    fmt = (lambda v: f'{v:>11.1f}') if isinstance(fa, float) else (lambda v: f'{str(v):>11}')
    print(f'   {key:<32}' + fmt(fa) + fmt(fb))
print('   (reading ease: higher is easier; 60+ reads comfortably for most adults)')

print('\n2. Where the ask appears')
for label, text in (('technical', E.DRAFT_TECHNICAL), ('executive', E.DRAFT_EXECUTIVE)):
    first = E.sentences(text)[0]
    print(f'   {label}: "' + (first if len(first) <= 90 else first[:87] + '...') + '"')

metrics = {'positions_freshness_p95_min': 14, 'late_regulatory_reports': 3,
           'monthly_cost_vs_budget_pct': 4, 'open_high_risks': 2}
worst, lines = E.status(metrics)
print('\n3. Monthly status from platform metrics, in business terms (worst first)')
for r, text in lines:
    print(f'   {r:<6} {text}')
print('\n4. Headline')
print('   ' + E.headline(worst, lines, 'approve phase two (420k) so the finance reports leave the old cluster'))
