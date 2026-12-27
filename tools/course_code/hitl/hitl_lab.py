"""Lab: which agent actions should a person review? Policies, reviewer load and calibrated confidence."""
import hitl as H

ps = H.proposals()
wrong = [p for p in ps if p['wrong']]
print(f"1. {len(ps)} actions proposed in a week; {len(wrong)} are wrong; total harm if all run: "
      f"{sum(p['impact'] for p in wrong)} impact points")
print('   impact per wrong action: ' + ', '.join(f'{k} {v}' for k, v in H.IMPACT.items()))

print(f"\n2. Review policies (2 reviewers, 5 days, {H.REVIEW_MINUTES} min per review)")
print(f"   {'policy':<28}{'reviews':>8}{'per day':>9}{'catch':>7}{'harm':>6}{'hours':>7}")
for name, pol in H.POLICIES.items():
    r = H.evaluate(ps, pol)
    print(f"   {name:<28}{r['reviews']:>8}{r['per_day']:>9.0f}{r['catch']:>7.0%}{r['harm']:>6}{r['hours']:>7.1f}")

print('\n3. Reviewer load: "review everything" with more or fewer people')
for n in (1, 2, 4, 8):
    r = H.evaluate(ps, H.POLICIES['review everything'], reviewers=n)
    print(f"   {n} reviewer(s): {r['per_day']:.0f} reviews each per day, catch {r['catch']:.0%}, harm {r['harm']}")

print('\n4. The agent is overconfident: stated confidence versus observed accuracy')
for c, acc in H.calibration(ps).items():
    print(f'   says {c:.0%} -> right {acc:.0%}')
rc = H.recalibrated(ps)
for name in ('risk score >= 0.5', 'risk score >= 1.5'):
    a, b = H.evaluate(ps, H.POLICIES[name]), H.evaluate(rc, H.POLICIES[name])
    print(f"   {name}: stated confidence {a['reviews']} reviews, harm {a['harm']}; "
          f"recalibrated {b['reviews']} reviews, harm {b['harm']}")
print('   risk scores built on uncalibrated confidence send too little to people')
