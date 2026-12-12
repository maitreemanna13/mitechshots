"""Unity Catalog access rules, modelled: inheritance, USE privileges, row filters, column masks, DROP and UNDROP.

    python uc_lab.py
"""
from catalog import Denied, Metastore

PAYMENTS = [
    {'id': 1, 'region': 'EU', 'card': '4111111111111111', 'amount': 120},
    {'id': 2, 'region': 'US', 'card': '5500000000000004', 'amount': 75},
    {'id': 3, 'region': 'EU', 'card': '340000000000009', 'amount': 300},
]


def build():
    m = Metastore()
    m.add_user('ana', 'analysts', 'eu_staff')
    m.add_user('ben', 'analysts', 'us_staff')
    m.add_user('cara', 'fraud_team')
    m.add_user('dev', 'engineers')
    m.create_table('prod.finance.payments', PAYMENTS)
    m.grant('USE CATALOG', 'prod', 'analysts')
    m.grant('USE SCHEMA', 'prod.finance', 'analysts')
    m.grant('SELECT', 'prod.finance', 'analysts')          # schema-level: covers current and future tables
    m.grant('USE CATALOG', 'prod', 'fraud_team')
    m.grant('USE SCHEMA', 'prod.finance', 'fraud_team')
    m.grant('SELECT', 'prod.finance.payments', 'fraud_team')
    m.grant('SELECT', 'prod.finance.payments', 'engineers')  # SELECT but no USE CATALOG / USE SCHEMA
    return m


def attempt(m, user, table):
    try:
        rows = m.select(user, table)
        return f'{len(rows)} rows ' + str([(r['id'], r['region'], r['card']) for r in rows])
    except Denied as exc:
        return f'denied ({exc})'


def main():
    m = build()
    print('== 1. Who can read prod.finance.payments? ==')
    for u in ('ana', 'ben', 'cara', 'dev'):
        print(f'{u:5s} {sorted(m.members[u])}: {attempt(m, u, "prod.finance.payments")}')

    print('\n== 2. A new table in the schema: inherited SELECT ==')
    m.create_table('prod.finance.refunds', [{'id': 9, 'region': 'US', 'card': '4000000000000002', 'amount': 5}])
    for u in ('ana', 'cara'):
        print(f'{u:5s}: {attempt(m, u, "prod.finance.refunds")}')

    print('\n== 3. Row filter by region and a card mask, applied at query time ==')
    m.set_row_filter('prod.finance.payments',
                     lambda ms, u, r: ms.is_member(u, 'fraud_team') or ms.is_member(u, r['region'].lower() + '_staff'))
    m.set_mask('prod.finance.payments', 'card',
               lambda ms, u, v: v if ms.is_member(u, 'fraud_team') else '*' * (len(v) - 4) + v[-4:])
    for u in ('ana', 'ben', 'cara'):
        print(f'{u:5s}: {attempt(m, u, "prod.finance.payments")}')

    print('\n== 4. DROP: managed against external ==')
    m.create_table('prod.finance.fx_rates', [{'ccy': 'EUR'}], kind='external', location='s3://lake/fx_rates/')
    m.drop('prod.finance.fx_rates', day=0)
    print(f'external fx_rates dropped: files still in storage: {"s3://lake/fx_rates/" in m.storage}')
    m.drop('prod.finance.refunds', day=0)
    print(f'managed refunds dropped on day 0: files still in storage: '
          f'{"managed://prod.finance.refunds" in m.storage}')
    m.undrop('prod.finance.refunds', day=3)
    print(f'UNDROP on day 3: table back: {"prod.finance.refunds" in m.tables}')
    m.drop('prod.finance.refunds', day=10)
    print(f'dropped again on day 10; purge on day 15 removes {m.purge(15)}; on day 18 removes {m.purge(18)}')
    try:
        m.undrop('prod.finance.refunds', day=18)
    except Denied as exc:
        print(f'UNDROP on day 18: {exc}')

    print('\n== 5. Audit log ==')
    allowed = sum(1 for a in m.audit if a[3] == 'allowed')
    print(f'{len(m.audit)} SELECT attempts: {allowed} allowed, {len(m.audit) - allowed} denied')
    print(f'denied: {[(u, t) for u, _, t, r in m.audit if r == "denied"]}')


if __name__ == '__main__':
    main()
