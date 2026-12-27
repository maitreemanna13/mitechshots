"""Lab: quality checks, ledger reconciliation, ECL report, and reproducing a submitted report after a late correction."""
import riskreport as R

feed, ledger, held_back, fixes = R.generate()
print(f'1. Risk feed: {len(feed)} rows across {len(R.SEGMENTS)} segments')
clean, quarantine = R.quality(feed)
for loan_id, reasons in quarantine:
    print(f'   quarantined {loan_id}: {", ".join(reasons)}')
print(f'   clean rows: {len(clean)}')

print('\n2. Reconcile to the general ledger (tolerance 0.1%)')
print(f"   {'segment':<10}{'risk':>16}{'ledger':>16}{'difference':>14}  status")
for s, (risk, gl, diff, ok) in R.reconcile(clean, ledger).items():
    print(f"   {s:<10}{risk:>16,.2f}{gl:>16,.2f}{diff:>14,.2f}  {'ok' if ok else 'BREAK'}")

print('\n3. Fix: load the 4 missing SME loans and the corrected quarantined rows')
fixed = clean + held_back
for row in feed:
    if row['loan_id'] in fixes and row not in fixed:
        good = dict(row)
        if good['rating'] is None:
            good['rating'] = fixes[row['loan_id']]
        good['balance'] = abs(good['balance'])
        fixed.append(good)
breaks = [s for s, v in R.reconcile(fixed, ledger).items() if not v[3]]
print(f'   rows {len(fixed)}; breaks: {", ".join(breaks) or "none"}')

print('\n4. Expected credit loss by segment and stage (thousands)')
rep = R.report(fixed)
print(f"   {'segment':<10}{'stage 1':>10}{'stage 2':>10}{'stage 3':>10}")
for s in R.SEGMENTS:
    print(f"   {s:<10}" + ''.join(f'{rep[s][k]:>10,.1f}' for k in (1, 2, 3)))
print(f'   total ECL {R.total(rep):,.1f}k')

print('\n5. Submit, then a late correction arrives')
store = R.Bitemporal()
store.record(fixed, as_of='2026-12-31', recorded_at='2027-01-05')
submitted = R.total(R.report(store.snapshot('2026-12-31', '2027-01-10')))
big = max((r for r in fixed if r['segment'] == 'corporate' and R.stage(r) == 1), key=lambda r: r['balance'])
late = dict(big, rating=min(8, big['rating'] + 3))
store.record([late], as_of='2026-12-31', recorded_at='2027-01-20')
restated = R.total(R.report(store.snapshot('2026-12-31', '2027-01-31')))
reproduced = R.total(R.report(store.snapshot('2026-12-31', '2027-01-10')))
print(f"   submitted on 2027-01-10: {submitted:,.1f}k")
print(f"   {big['loan_id']} downgraded {big['rating']} -> {late['rating']} (recorded 2027-01-20)")
print(f'   restated: {restated:,.1f}k ({restated - submitted:+,.1f}k)')
print(f"   reproduce as known on 2027-01-10: {reproduced:,.1f}k -> {'matches submission' if reproduced == submitted else 'DIFFERS'}")
