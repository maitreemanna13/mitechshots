"""Lab: estimate three architecture interview prompts and diagnose a candidate's slips."""
import estimate as E

print('1. Estimates')
print(f"   {'prompt':<12}{'events/day':>11}{'avg/s':>9}{'peak/s':>9}{'raw TB/day':>12}{'stored TB':>11}{'storage $/month':>17}")
results = {}
for name, p in E.PROMPTS.items():
    r = E.estimate(p)
    results[name] = r
    print(f"   {name:<12}{E.fmt(r['events_day']):>11}{E.fmt(r['avg_per_s']):>9}{E.fmt(r['peak_per_s']):>9}"
          f"{r['raw_tb_day']:>12.2f}{r['stored_tb']:>11.0f}{E.fmt(r['cost_month']):>17}")

print('\n2. Derivation for clickstream, said aloud')
p, r = E.PROMPTS['clickstream'], results['clickstream']
print(f"   {E.fmt(p['units'])} users x {p['per_day']} events = {E.fmt(r['events_day'])} events a day")
print(f"   / 86,400 s = {E.fmt(r['avg_per_s'])} a second on average, x{p['peak']} = {E.fmt(r['peak_per_s'])} at peak")
print(f"   x 1 KB = {r['raw_tb_day']:.1f} TB a day raw; x {p['days']} days / {p['compression']} = {r['stored_tb']:.0f} TB stored")
print(f"   x 1,000 GB x ${E.STORAGE_PRICE_GB_MONTH} = about ${E.fmt(r['cost_month'])} a month for storage alone")

print("\n3. A candidate's clickstream numbers, checked")
candidate = dict(events_day=2e9, avg_per_s=2e9 / 3600, peak_per_s=2e9 / 3600, raw_tb_day=2000,
                 stored_tb=2000 * 730, cost_month=2000 * 730 * 1000 * 0.023)
for k, v in candidate.items():
    print(f"   {k:<12}{E.fmt(v):>10} vs {E.fmt(r[k]):>8}  {E.diagnose(v, r[k], p)}")
print('   (the checker names the slip from the ratio: x means too high, / means too low)')

print('\n4. What the numbers change in the design')
for name, r in results.items():
    hints = []
    if r['peak_per_s'] > 50_000:
        hints.append('partitioned log, autoscaled consumers')
    if r['stored_tb'] > 150:
        hints.append('tiered storage and lifecycle rules')
    if E.PROMPTS[name]['days'] >= 7 * 365:
        hints.append('retention and legal hold policy')
    print(f"   {name:<12}{'; '.join(hints) or 'a single well-sized cluster is enough'}")
