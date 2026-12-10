"""Synthetic bank data for the joins lab. Every name and figure is invented.

In-memory SQLite (Python's sqlite3; FULL OUTER JOIN needs SQLite 3.39 or later):

    customer(customer_id, name, referred_by)       referred_by may be NULL
    account(account_id, customer_id, balance)
    loan(loan_id, customer_id, principal)
    kyc_check(check_id, customer_id, checked_on, result)
    fx_rate(currency, valid_from, rate_to_gbp)      rate valid from valid_from until the next row
    payment(payment_id, customer_id, paid_on, currency, amount)
    ledger_total(account_id, balance)               the core ledger's view, for reconciliation
"""
import sqlite3

CUSTOMERS = [(1, 'Asha', None), (2, 'Ben', 1), (3, 'Chen', 1), (4, 'Dara', None), (5, 'Eli', 4)]
ACCOUNTS = [('A1', 1, 1000), ('A2', 1, 500), ('A3', 2, 250), ('A4', 3, 0), ('A5', 5, 75)]
LOANS = [('L1', 1, 5000), ('L2', 1, 2000), ('L3', 1, 1000), ('L4', 3, 8000)]
KYC = [(1, 1, '2025-06-01', 'pass'), (2, 1, '2026-01-10', 'pass'), (3, 2, '2025-11-20', 'refer'),
       (4, 2, '2026-02-01', 'pass'), (5, 3, '2024-12-15', 'pass'), (6, 5, '2026-01-05', 'fail')]
FX = [('EUR', '2026-01-01', 0.86), ('EUR', '2026-02-01', 0.85), ('USD', '2026-01-01', 0.79),
      ('USD', '2026-01-15', 0.78)]
PAYMENTS = [(1, 1, '2026-01-10', 'EUR', 100), (2, 2, '2026-01-20', 'USD', 200), (3, 3, '2026-02-03', 'EUR', 50),
            (4, 3, '2026-01-14', 'USD', 10), (5, 4, '2026-02-10', 'GBP', 30)]
LEDGER = [('A1', 1000), ('A2', 450), ('A3', 250), ('A6', 90)]


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(':memory:')
    con.executescript('''
        CREATE TABLE customer (customer_id INTEGER PRIMARY KEY, name TEXT NOT NULL, referred_by INTEGER);
        CREATE TABLE account (account_id TEXT PRIMARY KEY, customer_id INTEGER NOT NULL, balance NUMERIC NOT NULL);
        CREATE TABLE loan (loan_id TEXT PRIMARY KEY, customer_id INTEGER NOT NULL, principal NUMERIC NOT NULL);
        CREATE TABLE kyc_check (check_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, checked_on TEXT NOT NULL,
                                result TEXT NOT NULL);
        CREATE TABLE fx_rate (currency TEXT NOT NULL, valid_from TEXT NOT NULL, rate_to_gbp NUMERIC NOT NULL,
                              PRIMARY KEY (currency, valid_from));
        CREATE TABLE payment (payment_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, paid_on TEXT NOT NULL,
                              currency TEXT NOT NULL, amount NUMERIC NOT NULL);
        CREATE TABLE ledger_total (account_id TEXT PRIMARY KEY, balance NUMERIC NOT NULL);
    ''')
    con.executemany('INSERT INTO customer VALUES (?, ?, ?)', CUSTOMERS)
    con.executemany('INSERT INTO account VALUES (?, ?, ?)', ACCOUNTS)
    con.executemany('INSERT INTO loan VALUES (?, ?, ?)', LOANS)
    con.executemany('INSERT INTO kyc_check VALUES (?, ?, ?, ?)', KYC)
    con.executemany('INSERT INTO fx_rate VALUES (?, ?, ?)', FX)
    con.executemany('INSERT INTO payment VALUES (?, ?, ?, ?, ?)', PAYMENTS)
    con.executemany('INSERT INTO ledger_total VALUES (?, ?)', LEDGER)
    return con
