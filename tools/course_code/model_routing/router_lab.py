"""Lab: choose and route models with an evaluation set. Run: python router_lab.py"""
import router as R

tasks = R.eval_set()
print('Evaluation set: %d tasks (%s), illustrative model profiles:' % (len(tasks), ', '.join(
    '%d %s' % (sum(t['type'] == k for t in tasks), k) for k in R.TASK_TYPES)))
for name, m in R.MODELS.items():
    print('   %-11s capability %.1f  price %.1f / %.1f per 1M tokens  %s' % (name, m['capability'], m['price_in'],
                                                                          m['price_out'], m['hosting']))

print('\n1. Policies compared (cost in illustrative units)')
policies = [('always small-open', R.policy_always('small-open'), False), ('always medium', R.policy_always('medium'), False),
            ('always large', R.policy_always('large'), False), ('rules by task type', R.policy_rules, False),
            ('cascade with validation', R.policy_cascade, True)]
print('   %-24s %8s %10s %10s %8s   accuracy by type' % ('policy', 'accuracy', 'cost/1k', 'cost/1k ok', 'p95 s'))
for name, pol, cascade in policies:
    res = R.run(pol, tasks, cascade)
    s = R.summarise(res)
    print('   %-24s %8.3f %10.2f %10.3f %8.2f   %s' % (name, s['accuracy'], s['cost per 1k tasks'], s['cost per 1k correct'],
                                                     s['p95 latency s'], R.by_type(res)))

print('\n2. Where the cascade sent tasks')
res = R.run(R.policy_cascade, tasks, cascade=True)
for t in R.TASK_TYPES:
    used = [r['model'] for r in res if r['task']['type'] == t]
    print('   %-9s %s' % (t, {m: used.count(m) for m in R.MODELS if used.count(m)}))
escaped = sum(1 for r in res if not r['correct'] and r['model'] != 'large')
print('   wrong answers that passed validation and stayed on a cheaper model: %d' % escaped)

print('\n3. Failover during a 30-request outage of the primary (large -> medium)')
for k, v in R.with_failover(tasks).items():
    print('   %-26s %d' % (k, v))

print('\n4. A new version of "medium": better at SQL, worse at extraction')
old, new = R.regression(tasks, 'medium', {'sql': 0.4, 'extract': -0.6})
for t in R.TASK_TYPES:
    flag = '  <- regression' if new[t] < old[t] else ''
    print('   %-9s pinned %.2f  candidate %.2f%s' % (t, old[t], new[t], flag))
