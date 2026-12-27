"""Lab: run the pipeline doctor end to end: one traced incident, approvals, crash recovery and an evaluation suite."""
import random

import doctor as D

print(f'1. {len(D.INCIDENTS)} failed jobs: ' + ', '.join(f"{k} {sum(i[1] == k for i in D.INCIDENTS)}"
                                                     for k in ('drift', 'dupes', 'late', 'permission')))
print('   expected outcomes: ' + ', '.join(f'{k} -> {v}' for k, v in D.EXPECTED.items()))

print('\n2. One incident, traced')
db = D.make_db()
tools = D.Tools(db, approver=lambda n, a: True)
trace = []
out = D.run_agent(tools, 'billing_gold', random.Random(0), trace=trace)
for step, name, detail, result in trace:
    print(f'   step {step}: {name:<17}{detail:<12} -> {result}')
print(f"   {out['status']} in {out['steps']} steps; graded {D.grade(db, 'billing_gold', 'dupes')}")

print('\n3. Approvals: an approver who rejects schema changes')
db = D.make_db()
tools = D.Tools(db, approver=lambda n, a: n != 'add_cast_rule')
out = D.run_agent(tools, 'meter_reads_silver', random.Random(0))
print(f"   meter_reads_silver: {out['status']} after {out['steps']} steps, outcome "
      f"{db.execute('SELECT outcome FROM runs WHERE job = ?', ('meter_reads_silver',)).fetchone()[0]}, "
      f'approvals asked {tools.approvals}; ticket to {db.execute("SELECT team FROM tickets").fetchone()[0]}')

print('\n4. A crash mid-run, resumed from the checkpoint')
db = D.make_db()
tools = D.Tools(db, approver=lambda n, a: True)
cps, trace = {}, []
try:
    D.run_agent(tools, 'payments_gold', random.Random(0), checkpoints=cps, crash_after=3, trace=trace)
except RuntimeError as e:
    print(f'   {e} after step 3; checkpoint holds {sorted(D.json.loads(cps["payments_gold"])["obs"])}')
out = D.run_agent(tools, 'payments_gold', random.Random(0), checkpoints=cps, trace=trace)
print(f"   resumed: {out['status']} at step {out['steps']}; dedupe ran "
      f"{sum(t[1] == 'dedupe_staging' for t in trace)} time(s); graded {D.grade(db, 'payments_gold', 'dupes')}")

print('\n5. Evaluation suite: 12 incidents x 3 runs, deterministic graders on the database')
print(f"   {'model slip':<12}{'pass@1':>8}{'pass^3':>8}{'steps':>7}{'approvals/run':>15}")
for slip in (0.0, 0.1, 0.25):
    r = D.evaluate(slip=slip)
    print(f"   {slip:<12}{r['pass@1']:>8.0%}{r['pass^k']:>8.0%}{r['steps']:>7.1f}{r['approvals']:>15.1f}")
r = D.evaluate(slip=0.25)
weak = sorted(j for j, v in r['per_incident'].items() if not all(v))
print(f'   at slip 0.25, unreliable incidents: {weak}')
