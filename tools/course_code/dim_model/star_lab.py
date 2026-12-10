"""Dimensional modelling lab: build a star from source rows, declare and test the grain, and see the traps.

    python star_lab.py

Source: card transactions and order baskets of a synthetic retailer's co-branded card. Steps:
1. Build dim_date, dim_customer, dim_merchant (with an unknown member) and fact_card_txn at a declared grain.
2. Test the grain: the declared key must be unique, and every foreign key must resolve.
3. Measure additivity: amount is additive; month-end balance is semi-additive; approval rate is non-additive.
4. Mixed grain: a basket-level delivery fee placed on line-level rows is counted once per line.
5. Star versus snowflake: the same question with one join per dimension or a chain of joins.
All data is invented.
"""
import sqlite3

SOURCE_TXNS = [
    # (source_txn_id, card_no, merchant_code, txn_date, amount, approved)
    ('T01', 'C-1', 'M-GROC', '2026-01-03', 54.20, 1), ('T02', 'C-1', 'M-FUEL', '2026-01-04', 61.00, 1),
    ('T03', 'C-2', 'M-GROC', '2026-01-04', 23.75, 1), ('T04', 'C-2', 'M-TRVL', '2026-01-15', 420.00, 0),
    ('T05', 'C-3', 'M-GROC', '2026-01-20', 88.10, 1), ('T06', 'C-1', 'M-TRVL', '2026-02-02', 310.00, 1),
    ('T07', 'C-3', 'M-FUEL', '2026-02-07', 45.00, 1), ('T08', 'C-2', 'M-NEW', '2026-02-09', 12.99, 1),
    ('T09', 'C-3', 'M-TRVL', '2026-02-21', 980.00, 0), ('T10', 'C-1', 'M-GROC', '2026-02-27', 70.40, 1),
]
CUSTOMERS = [('C-1', 'Asha', 'Gold', 'North'), ('C-2', 'Ben', 'Standard', 'South'), ('C-3', 'Chen', 'Gold', 'South')]
MERCHANTS = [('M-GROC', 'FreshMart', 'Grocery', 'Everyday'), ('M-FUEL', 'RoadFuel', 'Fuel', 'Everyday'),
             ('M-TRVL', 'SkyTrips', 'Travel', 'Leisure')]          # M-NEW is not yet in the merchant feed
BALANCES = [('C-1', '2026-01-31', 500.0), ('C-2', '2026-01-31', 300.0), ('C-3', '2026-01-31', 200.0),
            ('C-1', '2026-02-28', 650.0), ('C-2', '2026-02-28', 120.0), ('C-3', '2026-02-28', 900.0)]
# basket: (basket_id, delivery_fee, [(line, product, amount)])
BASKETS = [('B1', 4.99, [(1, 'bread', 2.10), (2, 'milk', 1.30), (3, 'coffee', 6.50)]),
           ('B2', 0.00, [(1, 'rice', 3.20)]), ('B3', 3.99, [(1, 'tea', 2.80), (2, 'eggs', 2.60)])]


def build(con):
    con.executescript('''
        CREATE TABLE dim_date (date_key INTEGER PRIMARY KEY, full_date TEXT, month TEXT, is_month_end INTEGER);
        CREATE TABLE dim_customer (customer_key INTEGER PRIMARY KEY, card_no TEXT, name TEXT, tier TEXT, region TEXT);
        CREATE TABLE dim_merchant (merchant_key INTEGER PRIMARY KEY, merchant_code TEXT, name TEXT,
                                   category TEXT, category_group TEXT);
        -- grain: one row per card transaction (source_txn_id)
        CREATE TABLE fact_card_txn (source_txn_id TEXT, date_key INTEGER, customer_key INTEGER,
                                    merchant_key INTEGER, amount NUMERIC, approved INTEGER);
    ''')
    con.execute('''WITH RECURSIVE d(x) AS (SELECT '2026-01-01' UNION ALL SELECT date(x, '+1 day') FROM d
                                          WHERE x < '2026-02-28')
                   INSERT INTO dim_date SELECT CAST(strftime('%Y%m%d', x) AS INTEGER), x, substr(x, 1, 7),
                                               x = date(x, 'start of month', '+1 month', '-1 day') FROM d''')
    con.executemany('INSERT INTO dim_customer VALUES (?, ?, ?, ?, ?)',
                    [(i + 1,) + c for i, c in enumerate(CUSTOMERS)])
    con.execute("INSERT INTO dim_merchant VALUES (-1, 'UNKNOWN', 'Unknown merchant', 'Unknown', 'Unknown')")
    con.executemany('INSERT INTO dim_merchant VALUES (?, ?, ?, ?, ?)', [(i + 1,) + m for i, m in enumerate(MERCHANTS)])
    con.execute('CREATE TABLE src_txn (source_txn_id, card_no, merchant_code, txn_date, amount, approved)')
    con.executemany('INSERT INTO src_txn VALUES (?, ?, ?, ?, ?, ?)', SOURCE_TXNS)
    # surrogate key lookups; a merchant missing from the dimension maps to the unknown member, not to a lost row
    con.execute('''INSERT INTO fact_card_txn
                   SELECT s.source_txn_id, CAST(strftime('%Y%m%d', s.txn_date) AS INTEGER), c.customer_key,
                          COALESCE(m.merchant_key, -1), s.amount, s.approved
                   FROM src_txn s
                   JOIN dim_customer c ON c.card_no = s.card_no
                   LEFT JOIN dim_merchant m ON m.merchant_code = s.merchant_code''')
    con.execute('CREATE TABLE fact_balance_snapshot (date_key INTEGER, customer_key INTEGER, balance NUMERIC)')
    con.executemany('''INSERT INTO fact_balance_snapshot
                       SELECT CAST(strftime('%Y%m%d', ?) AS INTEGER), customer_key, ? FROM dim_customer
                       WHERE card_no = ?''', [(d, b, c) for c, d, b in BALANCES])


GRAIN_TESTS = {
    'fact_card_txn grain (source_txn_id) is unique':
        'SELECT COUNT(*) FROM (SELECT source_txn_id FROM fact_card_txn GROUP BY 1 HAVING COUNT(*) > 1)',
    'every fact row has a date':
        'SELECT COUNT(*) FROM fact_card_txn f LEFT JOIN dim_date d USING (date_key) WHERE d.date_key IS NULL',
    'every fact row has a merchant (unknown member allowed)':
        'SELECT COUNT(*) FROM fact_card_txn f LEFT JOIN dim_merchant m USING (merchant_key) WHERE m.merchant_key IS NULL',
    'source and fact row counts match':
        'SELECT (SELECT COUNT(*) FROM src_txn) - (SELECT COUNT(*) FROM fact_card_txn)',
}


def main():
    con = sqlite3.connect(':memory:')
    build(con)
    print('1. Star built: ' + ', '.join(f'{t} {con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]} rows'
                                        for t in ['dim_date', 'dim_customer', 'dim_merchant', 'fact_card_txn']))
    print('   T08 (merchant M-NEW, not yet in the feed) maps to merchant_key '
          f'{con.execute("SELECT merchant_key FROM fact_card_txn WHERE source_txn_id = ?", ("T08",)).fetchone()[0]}\n')

    print('2. Grain and integrity tests (each must return 0)')
    for name, sql in GRAIN_TESTS.items():
        print(f'   {name}: {con.execute(sql).fetchone()[0]}')
    print()

    print('3. Additivity')
    rows = con.execute('''SELECT d.month, m.category_group, ROUND(SUM(f.amount), 2) FROM fact_card_txn f
                          JOIN dim_date d USING (date_key) JOIN dim_merchant m USING (merchant_key)
                          WHERE f.approved = 1 GROUP BY 1, 2 ORDER BY 1, 2''').fetchall()
    print('   approved spend (additive across every dimension):')
    for r in rows:
        print(f'     {r[0]}  {r[1]:<9} {r[2]:>8.2f}')
    wrong = con.execute('SELECT SUM(balance) FROM fact_balance_snapshot').fetchone()[0]
    right = con.execute('''SELECT SUM(balance) FROM fact_balance_snapshot
                           WHERE date_key = (SELECT MAX(date_key) FROM fact_balance_snapshot)''').fetchone()[0]
    avg = con.execute('''SELECT ROUND(AVG(t), 2) FROM (SELECT SUM(balance) t FROM fact_balance_snapshot
                         GROUP BY date_key)''').fetchone()[0]
    print(f'   balance summed across months (meaningless): {wrong:.2f}; at the latest month-end: {right:.2f}; '
          f'average month-end total: {avg:.2f}')
    per_cust = con.execute('''SELECT c.name, COUNT(*), SUM(f.approved) FROM fact_card_txn f JOIN dim_customer c
                              USING (customer_key) GROUP BY 1 ORDER BY 1''').fetchall()
    avg_of_rates = sum(a / n for _, n, a in per_cust) / len(per_cust)
    rate_of_sums = sum(a for _, _, a in per_cust) / sum(n for _, n, _ in per_cust)
    print('   approval rate by customer: ' + ', '.join(f'{c} {a}/{n}' for c, n, a in per_cust))
    print(f'   average of customer rates {avg_of_rates:.3f} versus rate over all transactions {rate_of_sums:.3f}: '
          'store the counts, compute the ratio last\n')

    print('4. Mixed grain: a basket-level fee on line-level rows')
    con.execute('CREATE TABLE fact_basket_line_wrong (basket_id TEXT, line INT, product TEXT, amount NUMERIC, '
                'delivery_fee NUMERIC)')
    con.executemany('INSERT INTO fact_basket_line_wrong VALUES (?, ?, ?, ?, ?)',
                    [(b, ln, p, a, fee) for b, fee, lines in BASKETS for ln, p, a in lines])
    wrong = con.execute('SELECT ROUND(SUM(delivery_fee), 2) FROM fact_basket_line_wrong').fetchone()[0]
    right = round(sum(fee for _, fee, _ in BASKETS), 2)
    print(f'   SUM(delivery_fee) over lines: {wrong}; actual fees charged: {right}')
    print('   fix: a basket-grain fact for the fee, or allocate the fee across lines so the lines sum to it\n')

    print('5. Star versus snowflake')
    con.executescript('''
        CREATE TABLE snow_category (category_id INTEGER PRIMARY KEY, category TEXT, group_id INTEGER);
        CREATE TABLE snow_group (group_id INTEGER PRIMARY KEY, category_group TEXT);
        CREATE TABLE snow_merchant (merchant_key INTEGER PRIMARY KEY, name TEXT, category_id INTEGER);
        INSERT INTO snow_group VALUES (1, 'Everyday'), (2, 'Leisure'), (-1, 'Unknown');
        INSERT INTO snow_category VALUES (1, 'Grocery', 1), (2, 'Fuel', 1), (3, 'Travel', 2), (-1, 'Unknown', -1);
        INSERT INTO snow_merchant SELECT merchant_key, name,
            CASE category WHEN 'Grocery' THEN 1 WHEN 'Fuel' THEN 2 WHEN 'Travel' THEN 3 ELSE -1 END FROM dim_merchant;
    ''')
    star = '''SELECT m.category_group, ROUND(SUM(f.amount), 2) FROM fact_card_txn f
              JOIN dim_merchant m USING (merchant_key) GROUP BY 1 ORDER BY 1'''
    snow = '''SELECT g.category_group, ROUND(SUM(f.amount), 2) FROM fact_card_txn f
              JOIN snow_merchant m USING (merchant_key) JOIN snow_category c ON c.category_id = m.category_id
              JOIN snow_group g ON g.group_id = c.group_id GROUP BY 1 ORDER BY 1'''
    a, b = con.execute(star).fetchall(), con.execute(snow).fetchall()
    print(f'   spend by category group: {a}')
    print(f'   identical: {a == b}; joins: star 1, snowflake 3')


if __name__ == '__main__':
    main()
