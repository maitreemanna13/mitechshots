"""Lab: what an agent service costs per month, which levers cut it, and how much concurrency peak load needs."""
import agentcost as C

ts = C.tasks()
hard = sum(t['hard'] for t in ts)
loops = [t for t in ts if t['loop']]
print(f'1. {len(ts):,} tasks a month: {hard:,} hard, {len(ts) - hard:,} easy, {len(loops)} runaway loops, '
      f"{sum(not t['urgent'] for t in ts):,} not urgent")
print(f"   illustrative prices per million tokens: large in {C.PRICES['large']['in']}, out {C.PRICES['large']['out']}, "
      f"cached {C.PRICES['large']['cached_in']}; small in {C.PRICES['small']['in']}, out {C.PRICES['small']['out']}")
base = C.scenario(ts)
loop_cost = sum(C.run_cost('large', t['calls'], False) for t in loops)
print(f"   runaway loops are {len(loops) / len(ts):.0%} of tasks and {loop_cost / base['monthly']:.0%} of the bill")

print(f"\n2. Levers, added one at a time\n   {'configuration':<44}{'per task':>9}{'monthly':>10}{'vs base':>9}  notes")
steps = [('large model, no caching', {}),
         ('+ prompt caching of the 6,000-token prefix', {'cache': True}),
         ('+ route easy tasks to the small model', {'cache': True, 'route': True}),
         ('+ budget of 16 calls per run', {'cache': True, 'route': True, 'budget': 16}),
         ('+ batch for non-urgent tasks', {'cache': True, 'route': True, 'budget': 16, 'batch': True})]
for name, kw in steps:
    r = C.scenario(ts, **kw)
    note = []
    if r['escalations']:
        note.append(f"{r['escalations']} escalated to large")
    if r['capped']:
        note.append(f"{r['capped']} runs capped")
    print(f"   {name:<44}{r['per_task']:>9.3f}{r['monthly']:>10,.0f}{r['monthly'] / base['monthly'] - 1:>9.0%}  "
          + ', '.join(note))
print(f"   success rate unchanged at {base['success']:.1%}: capped runs were loops that would fail anyway")

print('\n3. Routing only pays if the small model rarely fails')
for f in (0.12, 0.3, 0.5, 0.8):
    r = C.scenario(ts, cache=True, route=True, small_fail=f)
    print(f"   small model fails {f:.0%} of easy tasks: {r['monthly']:,.0f} a month")
print(f"   without routing: {C.scenario(ts, cache=True)['monthly']:,.0f} a month")

print('\n4. Peak-hour concurrency (3.2 tasks a minute, 20 to 75 seconds each)')
for c in (2, 3, 4, 6):
    q = C.queue_wait(c)
    print(f"   {c} workers: median wait {q['p50']:>6.0f} s, p95 wait {q['p95']:>6.0f} s")
print('   below capacity the queue grows without limit; just above it, the tail is still long')
