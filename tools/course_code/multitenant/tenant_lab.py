from tenancy import Gateway, chargeback, schedule, shared_store

con = shared_store()
print('== 1. An analyst in Ireland forgets the tenant filter ==')
print('straight to the table:', len(con.execute('SELECT * FROM sales').fetchall()), 'rows, from', con.execute('SELECT count(DISTINCT tenant) FROM sales').fetchone()[0], 'business units')
ie = Gateway(con, 'ie')
print('through the gateway:  ', len(ie.query('SELECT * FROM sales_ie')), 'rows')
for sql in ('SELECT * FROM sales', 'SELECT * FROM sales_ie JOIN sales_uk USING (shop)'):
    try:
        ie.query(sql)
    except PermissionError as e:
        print('refused:', e)

print('\n== 2. UK submits ten 10-minute jobs at minute 0; Ireland one 5-minute job at minute 1; 2 slots ==')
jobs = [(0, 'uk', 10)] * 10 + [(1, 'ie', 5)]
for label, policy, cap in (('first come, first served', 'fifo', None), ('fair share', 'fair', None), ('at most 1 slot each', 'fifo', 1)):
    f = schedule(jobs, 2, policy, cap)
    print(f"{label:<26} Ireland done at minute {f['ie']:>2}, UK done at minute {f['uk']}")

print('\n== 3. A platform cost of 12,000 units a month ==')
usage = {'uk': 600, 'ie': 50, 'nl': 150}
print('all by usage:       ', chargeback(12000, 0.0, usage))
print('30% shared equally: ', chargeback(12000, 0.3, usage))

print('\n== 4. A schema change for 300 business units ==')
for model, migrations, reach in (('one shared table', 1, 300), ('schema per unit', 300, 1), ('database per unit', 300, 1)):
    print(f'{model:<18} migrations to run: {migrations:>3}; units hit if one goes wrong: {reach}')
