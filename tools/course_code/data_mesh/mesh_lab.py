from governance import readers, review
from products import PRODUCTS, build

JOIN = 'SELECT m.level, sum(s.pence) FROM daily_sales s JOIN members m ON m.{} = s.customer_id GROUP BY m.level ORDER BY m.level'

print('== 1. Four products against five shared rules ==')
con = build()
for name, problems in review(con, PRODUCTS).items():
    print(f"{name:<20} {'; '.join(problems) or 'fine'}")

print('\n== 2. A question that crosses two domains: sales by loyalty level ==')
print('with the number each domain invented:', con.execute(JOIN.format('member_no')).fetchall())
con = build(shared_id=True)
print('with the shared customer number:     ', con.execute(JOIN.format('customer_id')).fetchall())
matched, total = con.execute('SELECT sum(m.customer_id IS NOT NULL), count(*) FROM daily_sales s LEFT JOIN members m USING (customer_id)').fetchone()
print(f'sales rows that belong to a member: {matched} of {total}')

print('\n== 3. After the domains have repaired their products ==')
fixed = {n: dict(p) for n, p in PRODUCTS.items()}
fixed['stock.levels']['owner'] = 'Stock data'
fixed['loyalty.members'].update(fresh_hours=36, personal=['member_no', 'email', 'customer_id'])
fixed['finance.cost'] = dict(domain='finance', owner='Finance data', table='margin', purpose='cost by day', key='day', personal=[], fresh_hours=48, uses=[])
fixed['finance.margin']['uses'] = ['orders.daily_sales', 'finance.cost']
print('open points:', sum(len(p) for p in review(con, fixed).values()))

print('\n== 4. Orders wants to rename a column. Who must be asked? ==')
print(readers(fixed, 'orders.daily_sales'))

print('\n== 5. Products nobody reads ==')
print([n for n in fixed if not readers(fixed, n)])
