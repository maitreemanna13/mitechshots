import json

from layers import FILES, account_for, available_at_source, build, clean_v1, clean_v2, to_bronze, to_gold, to_silver


def show(con):
    for shop, day, pence in con.execute('SELECT * FROM gold ORDER BY day, shop'):
        print(f'  day {day} {shop} {pence / 100:>7.2f}')


con = build()
print('== 1. Four days with the first rules ==')
for file in FILES:
    to_bronze(con, file)
    days = to_silver(con, [file], clean_v1)
    to_gold(con, days)
    print(f'file {file}: gold rebuilt for days {sorted(days)}')
print('bronze %d = silver %d + rejected %d + repeats %d' % account_for(con))
print('rejected:', con.execute('SELECT file, line, reason FROM rejected').fetchall())
before = dict(((s, d), p) for s, d, p in con.execute('SELECT * FROM gold'))

print('\n== 2. Day 4: finance notices that refunds were added ==')
print('files still at the source:', available_at_source(4), ' files in bronze:', sorted(FILES))
to_gold(con, to_silver(con, FILES, clean_v2))
show(con)
changed = [(k, before[k], p) for *k_, p in con.execute('SELECT * FROM gold') for k in [tuple(k_)] if before[k] != p]
for (shop, day), old, new in sorted(changed, key=lambda c: c[0][1]):
    print(f'  corrected: day {day} {shop} from {old / 100:.2f} to {new / 100:.2f}')

print('\n== 3. The same repair without bronze ==')
kept = set(available_at_source(4))
wrong = sorted({day for (_, day), _, _ in changed})
possible = [d for d in wrong if {f for f, in con.execute('SELECT DISTINCT file FROM silver WHERE day = ?', (d,))} <= kept]
print('days that need repair:', wrong, ' still complete at the source:', possible)

print('\n== 4. Two reports straight from bronze ==')
rows = [json.loads(r) for r, in con.execute('SELECT raw FROM bronze')]
good = [r for r in rows if r['amount'] != 'abc']
print('team A (sum of all rows):      %.2f' % sum(float(r['amount']) for r in good))
print('team B (sales only):           %.2f' % sum(float(r['amount']) for r in good if r['kind'] == 'sale'))
print('silver, one shared definition: %.2f' % (con.execute('SELECT sum(pence) FROM silver').fetchone()[0] / 100))
