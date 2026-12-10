"""Synthetic retail-bank data for the analytical SQL lab. Every name and figure is invented.

Builds an in-memory SQLite database (Python's sqlite3, SQLite 3.28 or later for RANGE frames with offsets):

    branch(branch_id, name, parent_id)              a region -> area -> branch hierarchy
    account(account_id, customer, branch_id)
    txn(txn_id, account_id, txn_date, day_no, amount)   amount > 0 is a credit, < 0 a debit
"""
import sqlite3

BRANCHES = [
    (1, 'North region', None),
    (2, 'Leeds area', 1),
    (3, 'Leeds Central', 2),
    (4, 'Leeds Headingley', 2),
    (5, 'York area', 1),
    (6, 'York Minster', 5),
    (7, 'South region', None),
    (8, 'Bristol Harbour', 7),
]

ACCOUNTS = [
    ('A100', 'Asha', 3),
    ('A200', 'Ben', 4),
    ('A300', 'Chen', 6),
    ('A400', 'Dara', 8),
]

# (txn_id, account_id, txn_date, amount)
TXNS = [
    (1, 'A100', '2026-01-02', 2500.00),
    (2, 'A100', '2026-01-05', -400.00),
    (3, 'A100', '2026-01-05', -150.00),   # same day as txn 2: a tie in ORDER BY txn_date
    (4, 'A100', '2026-01-20', -2200.00),
    (5, 'A100', '2026-01-21', -100.00),
    (6, 'A100', '2026-01-23', 600.00),
    (7, 'A100', '2026-03-02', 2500.00),   # 38 days after the previous transaction
    (8, 'A200', '2026-01-03', 1200.00),
    (9, 'A200', '2026-01-04', -1300.00),
    (10, 'A200', '2026-01-06', 50.00),
    (11, 'A200', '2026-01-07', 100.00),
    (12, 'A200', '2026-01-10', -900.00),
    (13, 'A200', '2026-01-15', 1000.00),
    (14, 'A300', '2026-01-08', 5000.00),
    (15, 'A300', '2026-02-11', -1200.00),
    (16, 'A300', '2026-02-11', -1200.00),  # an exact duplicate amount on the same day
    (17, 'A300', '2026-02-28', 300.00),
    (18, 'A400', '2026-01-12', 800.00),
    (19, 'A400', '2026-02-02', -200.00),
    (20, 'A400', '2026-02-20', 450.00),
]


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(':memory:')
    con.executescript('''
        CREATE TABLE branch (branch_id INTEGER PRIMARY KEY, name TEXT NOT NULL, parent_id INTEGER REFERENCES branch);
        CREATE TABLE account (account_id TEXT PRIMARY KEY, customer TEXT NOT NULL,
                              branch_id INTEGER NOT NULL REFERENCES branch);
        CREATE TABLE txn (txn_id INTEGER PRIMARY KEY, account_id TEXT NOT NULL REFERENCES account,
                          txn_date TEXT NOT NULL, day_no INTEGER NOT NULL, amount NUMERIC NOT NULL);
    ''')
    con.executemany('INSERT INTO branch VALUES (?, ?, ?)', BRANCHES)
    con.executemany('INSERT INTO account VALUES (?, ?, ?)', ACCOUNTS)
    # day_no: whole days since 2026-01-01, so RANGE frames can use a numeric offset
    con.executemany("INSERT INTO txn VALUES (?, ?, ?, CAST(julianday(?) - julianday('2026-01-01') AS INTEGER), ?)",
                    [(t, a, d, d, amt) for t, a, d, amt in TXNS])
    return con
