"""Lab: isolate dev, test and prod."""
import sqlite3

import envs as E


def main():
    print('1. One config, three environments')
    for env in E.ENVS:
        print(f'   {env:<5} {E.config(env)}')
    print('   hard-coded environment names in code:')
    for f, m in E.hardcoded():
        print(f'      {f:<26} {m}')

    prod = E.make_prod()
    dev = sqlite3.connect(':memory:')
    dev.execute('create table customers (customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, postcode TEXT, loyalty_tier TEXT)')
    dev.execute('create table shipments (shipment_id TEXT PRIMARY KEY, customer_id TEXT, weight_kg TEXT, status TEXT)')
    test = E.build_test(prod)
    print('\n2. Schema parity against prod')
    for env, t, col, what in E.parity({'dev': dev, 'test': test, 'prod': prod}):
        print(f'   {env:<5} {t}.{col:<12} {what}')
    print('   test: no differences' if not [d for d in E.parity({'test': test, 'prod': prod})] else '')

    print('\n3. Test data built from prod: 5% of customers, all their shipments, personal data masked')
    n = lambda db, t: db.execute(f'select count(*) from {t}').fetchone()[0]
    print(f'   prod: {n(prod, "customers")} customers, {n(prod, "shipments")} shipments')
    print(f'   test: {n(test, "customers")} customers, {n(test, "shipments")} shipments, orphan shipments {E.orphans(test)}')
    print(f'   sample row: {test.execute("select * from customers limit 1").fetchone()}')
    again = E.build_test(prod)
    print(f'   rebuilt with the same key: identical {list(test.iterdump()) == list(again.iterdump())}')
    print(f'   prod emails found in test: {E.leak_scan(test, prod)}')

    print('\n4. Access grants against policy')
    for v in E.access_violations():
        print(f'   {v[0]:<19} {v[1]:<5} {v[2]:<6} {v[3]}')

    print('\n5. Someone copies prod customers into dev to debug')
    dev.executemany('insert into customers values (?,?,?,?,?)',
                    [r + (None,) for r in prod.execute('select * from customers limit 25')])
    print(f'   leak scan of dev: {E.leak_scan(dev, prod)}')


if __name__ == '__main__':
    main()
