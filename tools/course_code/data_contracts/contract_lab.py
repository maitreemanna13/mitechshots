import copy
from checks import check_batch, compare, drift, needed_version
from contract import CONSUMERS, ORDERS_V1, batch

print('== 1. Ten rows against the contract ==')
good, quarantine, stop = check_batch(batch(), ORDERS_V1, hours_old=1)
for order, problems in quarantine:
    print(f'quarantine {order}: {"; ".join(problems)}')
print(f'loaded {len(good)}, quarantined {len(quarantine)}, batch stopped: {stop or "no"}')

print('\n== 2. The same rows, but late and with half of them broken ==')
worse = batch() + [{'order_id': f'X-{i}', 'amount_pence': 1} for i in range(2)]
print('batch stopped:', check_batch(worse, ORDERS_V1, hours_old=5)[2])

print('\n== 3. Four proposed changes ==')
proposals = {}
p = copy.deepcopy(ORDERS_V1); p['fields']['promo_code'] = {'type': 'str', 'required': False}; proposals['add promo_code'] = p
p = copy.deepcopy(ORDERS_V1); p['fields']['amount_minor'] = p['fields'].pop('amount_pence'); proposals['rename amount_pence'] = p
p = copy.deepcopy(ORDERS_V1); p['fields']['channel']['allowed'].append('marketplace'); proposals['new channel'] = p
p = copy.deepcopy(ORDERS_V1); p['fields']['amount_pence']['meaning'] = 'price paid, with VAT'; proposals['include VAT'] = p
for title, new in proposals.items():
    changes = compare(ORDERS_V1, new, CONSUMERS)
    print(f'{title:<20} -> {needed_version(ORDERS_V1["version"], changes)}')
    for name, kind, what, who in changes:
        print(f'   {kind:<8} {name}: {what}; ask {", ".join(who) or "nobody"}')

print('\n== 4. VAT is added without telling anyone ==')
rows = [dict(r, amount_pence=r['amount_pence'] * 120 // 100) for r in good]
print('rows quarantined after the change:', len(check_batch(rows, ORDERS_V1, 1)[1]))
history = [8000, 8100, 7900, 8050, 7950, 8000, 8000]
today = sum(r['amount_pence'] for r in rows)
pct, alarm = drift(today, history, limit_pct=10)
print(f'total {today} pence against an average of 8000: {pct:+}% -> alarm: {alarm}')
