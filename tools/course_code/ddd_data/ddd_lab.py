from contexts import CONTEXT_MAP, CUSTOMERS, active, change_impact, contexts_in, translate

print('== 1. "How many active customers do we have?" ==')
for ctx in ('sales', 'billing', 'support'):
    ids = active(ctx)
    print(f'{ctx:<8} {len(ids)}: {", ".join(ids)}')
both = sorted(set(active('sales')) & set(active('billing')))
print(f'active in both sales and billing: {len(both)} ({", ".join(both)}) - same count, different people')
everyone = set().union(*(active(c) for c in ('sales', 'billing', 'support')))
print(f'"active anywhere": {len(everyone)} of {len(CUSTOMERS)} - a number no team uses')

print('\n== 2. Which contexts does each table speak for? ==')
tables = {'sales.orders': ['order_id', 'customer_id', 'channel', 'promotion_code'],
          'billing.invoices': ['invoice_id', 'account_id', 'balance_pence', 'payment_due'],
          'customer_360': ['customer_id', 'last_order_day', 'account_balance', 'open_tickets', 'dunning_level']}
for name, cols in tables.items():
    found = contexts_in(cols)
    print(f'{name:<17} {", ".join(found)}{"  <- mixed: who owns it?" if len(found) > 1 else ""}')

print('\n== 3. Legacy CRM records through an anti-corruption layer ==')
for rec in ('ID=1;ST=2;CUSTTYP=B1', 'ID=4;ST=2;CUSTTYP=B2', 'ID=5;ST=3;CUSTTYP=B1', 'ID=10;ST=1;CUSTTYP=B1', 'ID=11;ST=7;CUSTTYP=B1'):
    try:
        print(rec, '->', translate(rec))
    except ValueError as e:
        print(rec, '-> refused:', e)

print('\n== 4. Billing changes its model. Where must code change? ==')
for place in change_impact('billing', CONTEXT_MAP):
    print('-', place)
