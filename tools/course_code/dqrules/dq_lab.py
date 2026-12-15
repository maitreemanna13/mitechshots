import sqlite3
from data import CLAIMS, POLICIES, PREVIOUS_COUNT, RULES
from rules import compile_rule, decide, evaluate, volume

con = sqlite3.connect(':memory:')
con.execute('CREATE TABLE policies (policy_id TEXT)')
con.executemany('INSERT INTO policies VALUES (?)', [(p,) for p in POLICIES])
con.execute('CREATE TABLE claims (row_id INTEGER, claim_id TEXT, policy_id TEXT, amount REAL, status TEXT)')
con.executemany('INSERT INTO claims VALUES (?, ?, ?, ?, ?)', CLAIMS)

print(f'== 1. Six rules from metadata on {len(CLAIMS)} claims ==')
print(f"{'column':<10}{'rule':<11}{'severity':<9}{'limit':>6}{'failing':>9}{'share':>7}  verdict  rows")
results = evaluate(con, RULES)
for x in results:
    r = x['rule']
    print(f"{r['column']:<10}{r['rule']:<11}{r['severity']:<9}{r.get('threshold', 0):>6.0%}{len(x['ids']):>9}"
          f"{x['share']:>7.0%}  {x['verdict']:<8} {x['ids']}")

print('\n== 2. The SQL behind two rules ==')
for r in (RULES[0], RULES[4]):
    sql, args = compile_rule(r)
    print(sql, args)

print('\n== 3. Volume against the previous load ==')
change, verdict = volume(len(CLAIMS), PREVIOUS_COUNT, 0.5)
print(f'today {len(CLAIMS)}, previous {PREVIOUS_COUNT}, change {change:.0%}, limit 50%: {verdict}')

print('\n== 4. What gets published ==')
for mode in ('batch', 'row'):
    action, bad = decide(results, mode)
    published = len(CLAIMS) - len(bad) if action == 'publish' else 0
    print(f'{mode:<6} mode: {action:<8} published {published:>2}, quarantined {len(bad)} {sorted(bad) if bad else ""}')

print('\n== 5. Only the reference rule left blocking, with its 10% limit ==')
loose = [dict(r, severity='warn') if r['rule'] != 'reference' else r for r in RULES]
action, _ = decide(evaluate(con, loose), 'batch')
print('batch mode:', action, '(1 unknown policy in 12 rows is 8%, under the limit)')
