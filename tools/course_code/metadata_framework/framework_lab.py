"""Lab: load five sources over two days with one generic engine driven by configuration."""
import sqlite3

import framework as F

conn = sqlite3.connect(':memory:')
F.setup(conn)
data = F.generate()

print(f'1. {len(F.SOURCES)} sources described by configuration')
for cfg in F.SOURCES:
    print(f"   {cfg['name']:<10} mode {cfg['mode']:<12} key {cfg['key']:<12} drift {cfg['drift']:<10} rules {len(cfg['rules'])}")

for run in (1, 2):
    F.run_all(conn, run, data[run])
    print(f'\n{run + 1}. Run {run}: audit')
    print(f"   {'source':<10}{'status':<8}{'read':>6}{'loaded':>8}{'quar.':>7}{'rows':>6}  {'watermark':<11}note")
    for r in conn.execute('SELECT source, status, read, loaded, quarantined, rows_after, watermark, note FROM audit WHERE run = ?', (run,)):
        rows = '-' if r[5] is None else r[5]
        print(f"   {r[0]:<10}{r[1]:<8}{r[2]:>6}{r[3]:>8}{r[4]:>7}{rows:>6}  {r[6] or '-':<11}{r[7]}".rstrip())

print('\n4. Quarantined rows and reasons')
for run, source, reason, n in conn.execute('SELECT run, source, reason, count(*) FROM quarantine GROUP BY run, source, reason ORDER BY run, source'):
    print(f'   run {run} {source:<10}{reason:<28}{n}')

print('\n5. Checks')
dup = conn.execute('SELECT count(*) - count(DISTINCT order_id) FROM orders').fetchone()[0]
seg = conn.execute('SELECT count(segment) FROM customers').fetchone()[0]
print(f'   duplicate orders after the overlapping re-send: {dup}')
print(f'   customers with the new segment column filled: {seg}')

print('\n6. Fix payments: approve the new column in configuration, then rerun day 2')
for cfg in F.SOURCES:
    if cfg['name'] == 'payments':
        cfg['columns']['currency'] = 'text'
        cfg['rules'].append(('in_set', 'currency', ['GBP', 'EUR', 'USD']))
F.run_all(conn, 3, {'payments': data[2]['payments']})
r = conn.execute("SELECT status, read, loaded, quarantined, rows_after, watermark FROM audit WHERE run = 3").fetchone()
print(f'   payments {r[0]}: read {r[1]}, loaded {r[2]}, quarantined {r[3]}, rows {r[4]}, watermark {r[5]}')

print('\n7. Onboarding a sixth source needs configuration only')
F.SOURCES.append(dict(name='returns', columns={'return_id': 'int', 'order_id': 'int', 'reason': 'text', 'returned': 'text'},
                      key='return_id', mode='incremental', watermark='returned', drift='fail',
                      rules=[('not_null', 'order_id')]))
F.run_all(conn, 4, {'returns': F.to_csv(['return_id', 'order_id', 'reason', 'returned'],
                                         [[i, i * 3, 'damaged', '2026-12-03'] for i in range(1, 26)])})
r = conn.execute("SELECT status, loaded FROM audit WHERE run = 4").fetchone()
print(f'   returns {r[0]}: loaded {r[1]} rows; engine code unchanged')
