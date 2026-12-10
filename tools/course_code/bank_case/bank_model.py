"""Case study lab: a small banking transaction and risk reporting model built from the module's patterns.

Conformed dimensions (customer with Type 2 rating history, account, date, currency with as-of FX rates), a
transaction fact, a daily balance periodic snapshot generated from a date spine, a reconciliation between the
two, and a month-end credit exposure report by rating, as was.

Standard library only. Customers, accounts and amounts are invented; FX rates are illustrative, not market data.
Run:  python bank_model.py
"""
import sqlite3

HIGH = '9999-12-31'
PERIOD_START, PERIOD_END = '2026-01-01', '2026-01-31'

DDL = '''
CREATE TABLE dim_date (date_key TEXT PRIMARY KEY, month TEXT NOT NULL, is_month_end INTEGER NOT NULL);
CREATE TABLE dim_customer (customer_key INTEGER PRIMARY KEY, customer_id TEXT NOT NULL, name TEXT NOT NULL,
                           rating TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT NOT NULL,
                           is_current INTEGER NOT NULL);
CREATE TABLE dim_account (account_key INTEGER PRIMARY KEY, account_id TEXT UNIQUE NOT NULL,
                          customer_id TEXT NOT NULL, product TEXT NOT NULL, currency TEXT NOT NULL,
                          opening_balance NUMERIC NOT NULL);
CREATE TABLE fx_rate (currency TEXT NOT NULL, rate_to_gbp NUMERIC NOT NULL,
                      valid_from TEXT NOT NULL, valid_to TEXT NOT NULL);
-- Grain: one row per posted transaction.
CREATE TABLE fact_transaction (txn_id TEXT PRIMARY KEY, date_key TEXT NOT NULL REFERENCES dim_date,
                               account_key INTEGER NOT NULL REFERENCES dim_account,
                               customer_key INTEGER NOT NULL REFERENCES dim_customer,
                               amount NUMERIC NOT NULL, amount_gbp NUMERIC NOT NULL, txn_type TEXT NOT NULL);
-- Grain: one row per account per calendar day (periodic snapshot; balance is semi-additive).
CREATE TABLE fact_balance_daily (date_key TEXT NOT NULL, account_key INTEGER NOT NULL,
                                 customer_key INTEGER NOT NULL, balance NUMERIC NOT NULL,
                                 balance_gbp NUMERIC NOT NULL, PRIMARY KEY (date_key, account_key));
'''

CUSTOMERS = [  # Type 2: Asha's rating improves on 20 January
    (1, 'C1', 'Asha Rao', 'B', PERIOD_START, '2026-01-20', 0),
    (2, 'C2', 'Ben Hale', 'C', PERIOD_START, HIGH, 1),
    (3, 'C3', 'Chen Li', 'B', PERIOD_START, HIGH, 1),
    (4, 'C1', 'Asha Rao', 'A', '2026-01-20', HIGH, 1),
]
ACCOUNTS = [
    (1, 'A1', 'C1', 'Current', 'GBP', 1000),
    (2, 'A2', 'C1', 'Loan', 'GBP', -5000),
    (3, 'A3', 'C2', 'Loan', 'EUR', -2000),
    (4, 'A4', 'C3', 'Current', 'GBP', 300),
]
FX = [('GBP', 1, PERIOD_START, HIGH), ('EUR', 0.86, PERIOD_START, '2026-01-20'), ('EUR', 0.85, '2026-01-20', HIGH)]
TRANSACTIONS = [  # (txn_id, account_id, date, amount in account currency, type)
    ('T1', 'A1', '2026-01-05', 500, 'Credit'),
    ('T2', 'A1', '2026-01-10', -200, 'Debit'),
    ('T3', 'A2', '2026-01-15', 1000, 'Repayment'),
    ('T4', 'A3', '2026-01-12', 500, 'Repayment'),
    ('T5', 'A4', '2026-01-20', -100, 'Debit'),
    ('T6', 'A1', '2026-01-25', -300, 'Debit'),
    ('T7', 'A2', '2026-01-28', -250, 'Interest'),
]

# Date spine for the period, generated in SQL.
LOAD_DATES = '''
WITH RECURSIVE d(day) AS (SELECT :start UNION ALL SELECT date(day, '+1 day') FROM d WHERE day < :end)
INSERT INTO dim_date
SELECT day, substr(day, 1, 7), CASE WHEN date(day, '+1 day', 'start of month') = date(day, '+1 day')
                                    AND strftime('%d', date(day, '+1 day')) = '01' THEN 1 ELSE 0 END
FROM d'''

# Transaction fact: customer version valid on the transaction date; FX rate valid on the transaction date.
LOAD_TRANSACTIONS = '''
INSERT INTO fact_transaction
SELECT s.txn_id, s.txn_date, a.account_key, c.customer_key, s.amount, ROUND(s.amount * r.rate_to_gbp, 2), s.txn_type
FROM stg_txn s
JOIN dim_account a  ON a.account_id = s.account_id
JOIN dim_customer c ON c.customer_id = a.customer_id
                   AND s.txn_date >= c.valid_from AND s.txn_date < c.valid_to
JOIN fx_rate r      ON r.currency = a.currency
                   AND s.txn_date >= r.valid_from AND s.txn_date < r.valid_to'''

# Daily balance snapshot: opening balance plus running total of transactions, for every account and every day
# (including days with no activity), with the customer version and FX rate valid on that day.
LOAD_BALANCES = '''
INSERT INTO fact_balance_daily
WITH daily AS (
    SELECT d.date_key, a.account_key, a.customer_id, a.currency,
           a.opening_balance + COALESCE(SUM(t.day_amount) OVER (
               PARTITION BY a.account_key ORDER BY d.date_key
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 0) AS balance
    FROM dim_date d
    CROSS JOIN dim_account a
    LEFT JOIN (SELECT account_key, date_key, SUM(amount) AS day_amount
               FROM fact_transaction GROUP BY 1, 2) t
           ON t.account_key = a.account_key AND t.date_key = d.date_key
)
SELECT x.date_key, x.account_key, c.customer_key, x.balance, ROUND(x.balance * r.rate_to_gbp, 2)
FROM daily x
JOIN dim_customer c ON c.customer_id = x.customer_id
                   AND x.date_key >= c.valid_from AND x.date_key < c.valid_to
JOIN fx_rate r      ON r.currency = x.currency
                   AND x.date_key >= r.valid_from AND x.date_key < r.valid_to'''

# Reconciliation: closing = opening + sum of transactions, per account, in account currency.
RECONCILE = '''
SELECT a.account_id, a.opening_balance AS opening,
       COALESCE((SELECT SUM(amount) FROM fact_transaction t WHERE t.account_key = a.account_key), 0) AS movements,
       b.balance AS closing,
       b.balance - a.opening_balance
         - COALESCE((SELECT SUM(amount) FROM fact_transaction t WHERE t.account_key = a.account_key), 0) AS difference
FROM dim_account a
JOIN fact_balance_daily b ON b.account_key = a.account_key AND b.date_key = :end
ORDER BY a.account_id'''

# Credit exposure by rating, as was on a reporting date: loans only, exposure = -balance in GBP.
EXPOSURE = '''
SELECT c.rating, COUNT(*) AS loans, SUM(-b.balance_gbp) AS exposure_gbp
FROM fact_balance_daily b
JOIN dim_account a  ON a.account_key = b.account_key
JOIN dim_customer c ON c.customer_key = b.customer_key
WHERE b.date_key = :as_of AND a.product = 'Loan' AND b.balance < 0
GROUP BY c.rating ORDER BY c.rating'''

# Balances are semi-additive: summing across days is meaningless; average or take period end instead.
SEMI_ADDITIVE = '''
SELECT a.account_id,
       SUM(b.balance)            AS wrong_sum_over_days,
       ROUND(AVG(b.balance), 2)  AS average_daily_balance,
       MAX(CASE WHEN d.is_month_end = 1 THEN b.balance END) AS month_end_balance
FROM fact_balance_daily b
JOIN dim_account a ON a.account_key = b.account_key
JOIN dim_date d    ON d.date_key = b.date_key
WHERE a.account_id = 'A1'
GROUP BY a.account_id'''

BUS_MATRIX = {
    # business process: dimensions it uses (conformed across processes)
    'Transactions': ['Date', 'Customer', 'Account', 'Currency', 'TxnType'],
    'Daily balances': ['Date', 'Customer', 'Account', 'Currency'],
    'Credit exposure': ['Date', 'Customer', 'Account', 'Currency', 'Rating'],
}

CHECKS = {
    'reconciliation differences': '''SELECT COUNT(*) FROM (''' + RECONCILE + ''') WHERE difference <> 0''',
    'snapshot rows missing': '''SELECT (SELECT COUNT(*) FROM dim_date) * (SELECT COUNT(*) FROM dim_account)
                                - (SELECT COUNT(*) FROM fact_balance_daily)''',
    'facts on wrong customer version': '''SELECT COUNT(*) FROM fact_transaction f JOIN dim_customer c
                                          USING (customer_key)
                                          WHERE NOT (f.date_key >= c.valid_from AND f.date_key < c.valid_to)''',
    'one current customer row': '''SELECT COUNT(*) FROM (SELECT customer_id FROM dim_customer WHERE is_current = 1
                                   GROUP BY 1 HAVING COUNT(*) <> 1)''',
    'transactions not loaded': '''SELECT (SELECT COUNT(*) FROM stg_txn) - (SELECT COUNT(*) FROM fact_transaction)''',
}


def build():
    con = sqlite3.connect(':memory:')
    con.executescript(DDL + 'CREATE TABLE stg_txn (txn_id TEXT, account_id TEXT, txn_date TEXT, amount NUMERIC, '
                            'txn_type TEXT);')
    con.execute(LOAD_DATES, {'start': PERIOD_START, 'end': PERIOD_END})
    con.executemany('INSERT INTO dim_customer VALUES (?,?,?,?,?,?,?)', CUSTOMERS)
    con.executemany('INSERT INTO dim_account VALUES (?,?,?,?,?,?)', ACCOUNTS)
    con.executemany('INSERT INTO fx_rate VALUES (?,?,?,?)', FX)
    con.executemany('INSERT INTO stg_txn VALUES (?,?,?,?,?)', TRANSACTIONS)
    con.execute(LOAD_TRANSACTIONS)
    con.execute(LOAD_BALANCES)
    con.commit()
    return con


def exposure(con, as_of):
    return con.execute(EXPOSURE, {'as_of': as_of}).fetchall()


def run_checks(con):
    return {n: con.execute(s, {'end': PERIOD_END}).fetchone()[0] for n, s in CHECKS.items()}


def table(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = [['' if v is None else str(v) for v in r] for r in cur.fetchall()]
    widths = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    out = ['  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip(), '  '.join('-' * w for w in widths)]
    out += ['  '.join(v.ljust(w) for v, w in zip(r, widths)).rstrip() for r in rows]
    return '\n'.join(out)


def main():
    con = build()
    print('1. Bus matrix (process x conformed dimensions)')
    dims = ['Date', 'Customer', 'Account', 'Currency', 'TxnType', 'Rating']
    print('   ' + 'process'.ljust(16) + ' '.join(d.ljust(9) for d in dims).rstrip())
    for proc, used in BUS_MATRIX.items():
        print('   ' + proc.ljust(16) + ' '.join(('x' if d in used else '.').ljust(9) for d in dims).rstrip())

    print('\n2. Row counts')
    for t in ['dim_date', 'dim_customer', 'dim_account', 'fact_transaction', 'fact_balance_daily']:
        print(f'   {t}: {con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]}')

    print('\n3. Transaction fact (customer version and FX on the transaction date)')
    print(table(con, '''SELECT f.txn_id, f.date_key, a.account_id, c.rating, f.amount, a.currency, f.amount_gbp
                        FROM fact_transaction f JOIN dim_account a USING (account_key)
                        JOIN dim_customer c USING (customer_key) ORDER BY f.txn_id'''))

    print('\n4. Reconciliation: closing = opening + movements')
    print(table(con, RECONCILE, {'end': PERIOD_END}))

    print('\n5. Semi-additive balance for A1 over January')
    print(table(con, SEMI_ADDITIVE))

    for d in ['2026-01-15', PERIOD_END]:
        print(f'\n6. Credit exposure by rating, as was on {d}')
        print(table(con, EXPOSURE, {'as_of': d}))

    print('\n7. Checks (all 0):', run_checks(con))


if __name__ == '__main__':
    main()
