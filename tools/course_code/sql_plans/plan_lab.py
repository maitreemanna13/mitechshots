"""Execution plan lab: read SQLite query plans, change one thing, read them again.

    python plan_lab.py

Builds a synthetic bank (seeded, so every run is identical) and runs each experiment before and after a change.
It prints the plan from EXPLAIN QUERY PLAN and a deterministic work measure: SQLite virtual machine steps, counted in
hundreds with a progress handler. Work units are comparable between plans on the same data and SQLite version; they
are not timings. Plan wording is SQLite's (3.40 here) and differs between versions and engines; the ideas do not.
"""
import random
import sqlite3

N_ACCOUNTS, N_TXNS = 2000, 60000


def build() -> sqlite3.Connection:
    rnd = random.Random(42)
    con = sqlite3.connect(':memory:')
    con.executescript('''
        CREATE TABLE branch (branch_id INTEGER PRIMARY KEY, region TEXT NOT NULL);
        CREATE TABLE account (account_id INTEGER PRIMARY KEY, branch_id INTEGER NOT NULL, segment TEXT NOT NULL);
        CREATE TABLE txn (txn_id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL, txn_date TEXT NOT NULL,
                          channel TEXT NOT NULL, amount NUMERIC NOT NULL);
    ''')
    con.executemany('INSERT INTO branch VALUES (?, ?)', [(b, ['North', 'South', 'East', 'West'][b % 4])
                                                         for b in range(1, 41)])
    con.executemany('INSERT INTO account VALUES (?, ?, ?)',
                    [(a, rnd.randint(1, 40), rnd.choice(['retail', 'retail', 'retail', 'business']))
                     for a in range(1, N_ACCOUNTS + 1)])
    rows = []
    for t in range(1, N_TXNS + 1):
        day = rnd.randint(0, 364)
        rows.append((t, rnd.randint(1, N_ACCOUNTS), f'2026-{1 + day // 31 % 12:02d}-{1 + day % 28:02d}',
                     rnd.choice(['card', 'card', 'transfer', 'atm']), round(rnd.uniform(-500, 500), 2)))
    con.executemany('INSERT INTO txn VALUES (?, ?, ?, ?, ?)', rows)
    return con


def plan(con, sql):
    """EXPLAIN QUERY PLAN as an indented tree."""
    rows = con.execute('EXPLAIN QUERY PLAN ' + sql).fetchall()
    depth = {0: -1}
    out = []
    for node, parent, _, detail in rows:
        depth[node] = depth.get(parent, -1) + 1
        out.append('  ' * depth[node] + detail)
    return out


def work(con, sql):
    """Hundreds of SQLite VM steps to run the query to completion, and the number of rows it returns."""
    steps = [0]

    def tick():
        steps[0] += 1
        return 0
    con.set_progress_handler(tick, 100)
    n = len(con.execute(sql).fetchall())
    con.set_progress_handler(None, 0)
    return steps[0], n


def show(con, title, sql):
    w, n = work(con, sql)
    print(f'  {title}: {w} work units, {n} rows')
    for line in plan(con, sql):
        print('    ' + line)


EXPERIMENTS = [
    ('1. Filter on a column with no index, then add one', [
        ('before', None, "SELECT txn_id, amount FROM txn WHERE account_id = 1234"),
        ('after CREATE INDEX ix_txn_account ON txn(account_id)', 'CREATE INDEX ix_txn_account ON txn(account_id)',
         "SELECT txn_id, amount FROM txn WHERE account_id = 1234"),
    ]),
    ('2. A function on the indexed column hides it from the index (not sargable)', [
        ('setup CREATE INDEX ix_txn_date ON txn(txn_date); function on column', 'CREATE INDEX ix_txn_date ON txn(txn_date)',
         "SELECT COUNT(*) FROM txn WHERE substr(txn_date, 1, 7) = '2026-03'"),
        ('rewritten as a range on the bare column', None,
         "SELECT COUNT(*) FROM txn WHERE txn_date >= '2026-03-01' AND txn_date < '2026-04-01'"),
    ]),
    ('3. Composite index: column order decides which filters can seek', [
        ('index (txn_date, account_id), filter on account_id only',
         'CREATE INDEX ix_date_acct ON txn(txn_date, account_id)',
         "SELECT SUM(amount) FROM txn INDEXED BY ix_date_acct WHERE account_id = 77 AND txn_date >= '2026-06-01'"),
        ('index (account_id, txn_date): equality column first',
         'CREATE INDEX ix_acct_date ON txn(account_id, txn_date)',
         "SELECT SUM(amount) FROM txn INDEXED BY ix_acct_date WHERE account_id = 77 AND txn_date >= '2026-06-01'"),
    ]),
    ('4. Covering index: the query never visits the table', [
        ('index (account_id, txn_date) must look up amount in the table', None,
         "SELECT SUM(amount) FROM txn INDEXED BY ix_acct_date WHERE account_id BETWEEN 100 AND 400"),
        ('index (account_id, amount) covers the query',
         'CREATE INDEX ix_acct_amount ON txn(account_id, amount)',
         "SELECT SUM(amount) FROM txn INDEXED BY ix_acct_amount WHERE account_id BETWEEN 100 AND 400"),
    ]),
    ('5. Correlated subqueries: fine with a supporting index, costly without one', [
        ('correlated, index on (account_id, ...) available', None,
         "SELECT a.account_id, (SELECT MAX(t.txn_date) FROM txn t WHERE t.account_id = a.account_id) AS last_txn "
         "FROM account a WHERE a.branch_id = 7"),
        ('correlated, index not usable (NOT INDEXED): one full scan per outer row', None,
         "SELECT a.account_id, (SELECT MAX(t.txn_date) FROM txn t NOT INDEXED WHERE t.account_id = a.account_id) "
         "AS last_txn FROM account a WHERE a.branch_id = 7"),
        ('aggregate every account once, then join', None,
         "SELECT a.account_id, m.last_txn FROM account a "
         "JOIN (SELECT account_id, MAX(txn_date) AS last_txn FROM txn GROUP BY account_id) m "
         "ON m.account_id = a.account_id WHERE a.branch_id = 7"),
    ]),
    ('6. Leading wildcard: an index on text cannot seek on a suffix', [
        ('LIKE with a leading wildcard',
         'CREATE INDEX ix_txn_channel ON txn(channel)',
         "SELECT COUNT(*) FROM txn WHERE channel LIKE '%fer'"),
        ('equality on the full value', None, "SELECT COUNT(*) FROM txn WHERE channel = 'transfer'"),
    ]),
]


def main():
    con = build()
    print(f'Synthetic bank: {N_ACCOUNTS} accounts, {N_TXNS} transactions. SQLite {sqlite3.sqlite_version}.\n')
    for title, steps in EXPERIMENTS:
        print(title)
        for label, ddl, sql in steps:
            if ddl:
                con.execute(ddl)
            show(con, label, sql)
        print()


if __name__ == '__main__':
    main()
