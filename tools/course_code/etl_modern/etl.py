"""ETL modernisation: a row-by-row cursor procedure, rewritten as set-based, idempotent SQL.

The legacy job loops over staging rows, adds each amount to a running balance and appends to a ledger, the way many
PL/SQL and T-SQL procedures do. Rerunning it after a failure double-counts. The rewrite loads the ledger by
transaction key (insert-if-absent) and recomputes affected balances from the ledger, so reruns change nothing.
SQLite's trace callback counts the statements each approach sends to the database.
"""
import sqlite3


class Rng:
    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return (self.x >> 16) % n   # high bits: the low bits of an LCG repeat quickly


def staging(n=3000, policies=400, seed=3, start_id=1):
    r = Rng(seed)
    return [(start_id + i, f'P{r.next(policies):04d}', f'2026-11-{1 + r.next(28):02d}',
             ('premium', 'premium', 'premium', 'refund')[r.next(4)], 1 + r.next(50000) / 100) for i in range(n)]


def database():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.executescript('''
        CREATE TABLE stg_txn (txn_id INTEGER, policy TEXT, txn_date TEXT, kind TEXT, amount REAL);
        CREATE TABLE ledger (txn_id INTEGER, policy TEXT, txn_date TEXT, signed REAL);
        CREATE TABLE balance (policy TEXT PRIMARY KEY, amount REAL, last_txn TEXT);''')
    return db


class Counter:
    def __init__(self, db):
        self.n, self.db = 0, db

    def __enter__(self):
        self.db.set_trace_callback(self._count)
        return self

    def _count(self, sql):
        if not sql.lstrip().upper().startswith(('BEGIN', 'COMMIT')):
            self.n += 1

    def __exit__(self, *exc):
        self.db.set_trace_callback(None)


def legacy_cursor(db):
    """Row by row, like a PL/SQL cursor loop. Not idempotent: balance := balance + amount."""
    for txn_id, policy, day, kind, amount in db.execute('SELECT * FROM stg_txn ORDER BY txn_id').fetchall():
        signed = round(amount if kind == 'premium' else -amount, 2)
        db.execute('INSERT INTO ledger VALUES (?,?,?,?)', (txn_id, policy, day, signed))
        row = db.execute('SELECT amount, last_txn FROM balance WHERE policy = ?', (policy,)).fetchone()
        if row:
            db.execute('UPDATE balance SET amount = round(amount + ?, 2), last_txn = max(last_txn, ?) WHERE policy = ?',
                       (signed, day, policy))
        else:
            db.execute('INSERT INTO balance VALUES (?,?,?)', (policy, signed, day))


def modern_set(db):
    """Set-based and idempotent: ledger keyed by txn_id, balances recomputed from the ledger for touched policies."""
    db.execute('CREATE UNIQUE INDEX IF NOT EXISTS ledger_key ON ledger (txn_id)')
    db.execute('''INSERT INTO ledger (txn_id, policy, txn_date, signed)
                  SELECT txn_id, policy, txn_date, round(CASE kind WHEN 'premium' THEN amount ELSE -amount END, 2)
                  FROM stg_txn WHERE true
                  ON CONFLICT (txn_id) DO NOTHING''')
    db.execute('''INSERT INTO balance (policy, amount, last_txn)
                  SELECT policy, round(sum(signed), 2), max(txn_date) FROM ledger
                  WHERE policy IN (SELECT policy FROM stg_txn) GROUP BY policy
                  ON CONFLICT (policy) DO UPDATE SET amount = excluded.amount, last_txn = excluded.last_txn''')


def load(db, rows):
    db.execute('DELETE FROM stg_txn')
    db.executemany('INSERT INTO stg_txn VALUES (?,?,?,?,?)', rows)


def balances(db):
    return {p: (a, t) for p, a, t in db.execute('SELECT policy, amount, last_txn FROM balance')}


def run(job, batches):
    """Runs a job over batches (each a list of rows); returns (db, statements per batch)."""
    db, counts = database(), []
    for rows in batches:
        load(db, rows)
        with Counter(db) as c:
            job(db)
        counts.append(c.n)
    return db, counts


def compare(a, b):
    """Policies whose balance or last date differ beyond half a cent."""
    keys = a.keys() | b.keys()
    return sorted(k for k in keys if k not in a or k not in b or abs(a[k][0] - b[k][0]) > 0.005 or a[k][1] != b[k][1])
