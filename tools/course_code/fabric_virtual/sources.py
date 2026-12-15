"""Two operational systems that a virtual layer reads without copying. Meridale Group is fictional."""
import sqlite3


class Source:
    """A database behind a connector. Counts what crosses the network and how often it is asked."""

    def __init__(self, name, con):
        self.name, self.con, self.rows_sent, self.queries, self.up = name, con, 0, 0, True

    def query(self, sql, params=()):
        if not self.up:
            raise ConnectionError(f'{self.name} is not reachable')
        self.queries += 1
        rows = self.con.execute(sql, params).fetchall()
        self.rows_sent += len(rows)
        return rows

    def columns(self):
        out = {}
        for (table,) in self.con.execute("SELECT name FROM sqlite_master WHERE type = 'table'"):
            out[table] = [r[1] for r in self.con.execute(f'PRAGMA table_info({table})')]
        return out


def crm():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE customer (customer_id INTEGER, country TEXT, email TEXT)')
    con.executemany('INSERT INTO customer VALUES (?, ?, ?)',
                    [(i, 'IE' if i % 20 == 0 else 'UK', f'c{i}@example.com') for i in range(2000)])
    return Source('crm', con)


def billing():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE invoice (invoice_id INTEGER, customer_id INTEGER, pence INTEGER)')
    con.executemany('INSERT INTO invoice VALUES (?, ?, ?)', [(i, i % 2000, 100 + i % 7) for i in range(10000)])
    return Source('billing', con)
