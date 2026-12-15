"""Two ways to write a day's partition. One survives retries, one does not."""
import sqlite3

ROWS = [('C-1', 100), ('C-2', 250), ('C-3', 75), ('C-4', 410)]


def table():
    con = sqlite3.connect(':memory:', isolation_level=None)
    con.execute('CREATE TABLE claims_fact (business_date TEXT, claim_id TEXT, amount INTEGER)')
    return con


def append(con, day, fail_after=None):
    for n, (k, a) in enumerate(ROWS):
        if n == fail_after:
            raise RuntimeError('connection lost')
        con.execute('INSERT INTO claims_fact VALUES (?, ?, ?)', (day, k, a))   # each insert commits


def replace_partition(con, day, fail_after=None):
    con.execute('BEGIN')
    try:
        con.execute('DELETE FROM claims_fact WHERE business_date = ?', (day,))
        for n, (k, a) in enumerate(ROWS):
            if n == fail_after:
                raise RuntimeError('connection lost')
            con.execute('INSERT INTO claims_fact VALUES (?, ?, ?)', (day, k, a))
        con.execute('COMMIT')
    except RuntimeError:
        con.execute('ROLLBACK')
        raise


def count(con, day):
    return con.execute('SELECT count(*) FROM claims_fact WHERE business_date = ?', (day,)).fetchone()[0]
