"""Lab: operate a RAG service: latency SLOs by stage, rate limits, caching risks, drift alerts and cost."""
import random

import ops as O

reqs = O.day_traffic()
rnd = random.Random(2)
print(f'1. One day: {len(reqs):,} questions, peak at {max(range(24), key=lambda h: sum(r["hour"] == h for r in reqs))}:00, '
      f"{sum(r['complex'] for r in reqs) / len(reqs):.0%} complex")
served = []
for r in reqs:
    stages, tin, tout = O.serve(r, rnd)
    served.append((sum(stages.values()), stages, tin, tout, r))
lat = [s[0] for s in served]
print(f'   end-to-end latency ms: p50 {O.percentile(lat, 50):,.0f}, p95 {O.percentile(lat, 95):,.0f}, p99 {O.percentile(lat, 99):,.0f}')
slow = sorted(served, key=lambda s: s[0])[-len(served) // 20:]
print('   where the slowest 5% spend their time:')
for st in ('embed', 'retrieve', 'rerank', 'first token', 'generate'):
    share = sum(s[1][st] for s in slow) / sum(s[0] for s in slow)
    print(f'     {st:<12} {share:>5.1%}')
slo = 6000
print(f'   SLO "95% under {slo / 1000:.0f} s": {sum(x <= slo for x in lat) / len(lat):.1%} met; '
      f'complex questions are {sum(s[4]["complex"] for s in slow) / len(slow):.0%} of the slowest 5% '
      '(stream tokens, cap output length)')

print('\n2. Provider rate limit on the large model, busiest hour replayed minute by minute')
for tpm in (60_000, 80_000):
    for mode in ('reject', 'queue', 'route'):
        r = O.rate_limited(reqs, tpm, mode)
        print(f"   {tpm:>6,} tokens/min, {mode:<6}: {r['failed']:>4} of {r['requests']} failed, "
              f"{r['delayed']:>4} delayed (up to {r['max_wait_min']} min)")
print('   routing simple questions to a small model removes the peak from the large model\'s quota')

print('\n3. Answer cache over a sample of 2,000 questions (entries kept all day)')
sample = reqs[::10]
for mode, th in (('exact', 1), ('semantic', 0.9), ('semantic', 0.7), ('semantic', 0.5), ('semantic+entity', 0.5)):
    hits, wrong = O.cache_replay(sample, mode, th)
    label = mode if mode == 'exact' else f'{mode} >= {th}'
    print(f'   {label:<24} hit rate {hits / len(sample):>5.1%}, wrong answers served {wrong:>4}')
print(f"   'torque for P-101' and 'torque for P-102' are {O.similarity('coupling bolt torque P-101', 'coupling bolt torque P-102'):.2f} "
      'similar: a loose threshold serves the wrong pump\'s value')

print('\n4. Monitoring a month: a new plant\'s questions arrive from day 18, its documents not yet indexed')
rows = O.month_monitoring()
for r in rows[15:24]:
    print(f"   day {r['day']:>2}: median top score {r['median_score']:.3f}, no-answer rate {r['no_answer']:.1%}")
d1, mu, sd = O.detect(rows)
d2, mu2, sd2 = O.detect(rows, 'no_answer', direction=1, k=4)
print(f'   alert on median score (3 sd below {mu:.3f}): day {d1}; alert on no-answer rate (4 sd above {mu2:.1%}): day {d2}')
quiet = O.month_monitoring(change_day=99)
print(f"   same month without the new plant: no-answer alert at 3 sd fires on day {O.detect(quiet, 'no_answer', direction=1)[0]} "
      f"(a false alarm), at 4 sd {O.detect(quiet, 'no_answer', direction=1, k=4)[0] or 'never'}")
print('   the no-answer rate reacts first: averages hide a new minority of questions; tune thresholds on quiet periods')

print('\n5. Cost for the day (illustrative prices)')
large = sum(O.cost(s[2], s[3], 'large') for s in served)
routed = sum(O.cost(s[2], s[3], 'large' if s[4]['complex'] else 'small') for s in served)
exact_hit = O.cache_replay(sample, 'exact')[0] / len(sample)
print(f'   all on the large model: ${large:,.2f} (${large / len(reqs) * 1000:.2f} per 1,000 questions)')
print(f'   simple questions on the small model: ${routed:,.2f} ({1 - routed / large:.0%} less)')
print(f'   plus an exact-match cache ({exact_hit:.0%} hits): about ${routed * (1 - exact_hit):,.2f}')
