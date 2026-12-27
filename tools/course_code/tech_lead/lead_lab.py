"""Lab: read leadership signals from a quarter of a data platform team's work and plan interventions."""
import teamhealth as T

ch = T.make_quarter()
print(f'1. One quarter: {len(ch)} changes by {len(T.PEOPLE)} engineers across {len(T.COMPONENTS)} components')

print('\n2. Bus factor (people with at least 20% of a component\'s changes)')
for comp in T.COMPONENTS:
    bf = T.bus_factor(ch, comp)
    print(f"   {comp:<18}{bf}  {', '.join(sorted(T.knows(ch, comp)))}{'   <- single point of failure' if bf == 1 else ''}")

top, share = T.review_concentration(ch)
overall, by_top, cfr = T.delivery(ch)
print(f'\n3. Reviews: {top} reviewed {share:.0%} of all changes')
print(f'   median lead time {overall:.1f} days overall, {by_top:.1f} days when {top} reviews')

n_sig, cov, f_adr, f_no = T.adr_coverage(ch)
print(f'\n4. Decision records: {n_sig} significant changes, {cov:.0%} had an ADR')
print(f'   change failure rate: {f_adr:.0%} with an ADR, {f_no:.0%} without')

print('\n5. Intervention: rotate reviews across the team (same changes, same seed)')
rot = T.make_quarter(rotation=True)
top_r, share_r = T.review_concentration(rot)
overall_r, _, _ = T.delivery(rot)
print(f'   top reviewer share {share:.0%} -> {share_r:.0%} ({top_r}); median lead time {overall:.1f} -> {overall_r:.1f} days')

print('\n6. Intervention: pairing plan to reach two people per component (load-aware)')
for comp, expert, learner in T.pairing_plan(ch):
    print(f'   {comp:<18}{expert} pairs with {learner}')
