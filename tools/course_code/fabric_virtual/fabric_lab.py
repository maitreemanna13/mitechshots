from layer import VIEWS, broken_by, catalogue, copy_nightly, filter_pushdown, from_copy, no_pushdown, semijoin_pushdown
from sources import billing, crm

print('== 1. Revenue from Irish customers, read at query time ==')
for plan in (no_pushdown, filter_pushdown, semijoin_pushdown):
    c, b = crm(), billing()
    answer = plan(c, b, 'IE')
    print(f'{plan.__name__:<18} answer {answer}, rows moved {c.rows_sent + b.rows_sent:>6}, queries {c.queries + b.queries}')

print('\n== 2. A copy made last night, and a new invoice today ==')
c, b = crm(), billing()
copy = copy_nightly(c, b)
b.con.execute('INSERT INTO invoice VALUES (10000, 40, 5000)')
print('virtual answer:', semijoin_pushdown(c, b, 'IE'), ' copy answer:', from_copy(copy, 'IE'))

print('\n== 3. A dashboard refreshes every 2 minutes for a working day ==')
c, b = crm(), billing()
for _ in range(8 * 30):
    semijoin_pushdown(c, b, 'IE')
print(f'queries on billing: {b.queries}, rows sent by billing: {b.rows_sent}')

print('\n== 4. Billing is down for maintenance ==')
b.up = False
try:
    semijoin_pushdown(c, b, 'IE')
except ConnectionError as e:
    print('virtual:', e)
print('copy:   ', from_copy(copy, 'IE'), '(last night)')

print('\n== 5. Active metadata ==')
cat = catalogue([crm(), billing()])
print('columns found:', len(cat), ' marked personal:', [n for n, p in cat if p])
c = crm()
c.con.execute('ALTER TABLE customer RENAME COLUMN country TO country_code')
existing = {n for n, _ in catalogue([c, billing()])}
print('crm renames country, views that break:', broken_by(VIEWS, existing))
