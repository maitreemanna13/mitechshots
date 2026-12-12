"""What three projects really do, measured from their run history. Northmoor Bank is fictional."""
import sqlite3

RUNS = [  # (project, day, attempt, rows read, rows loaded, rows rejected, ready at minute)
    ('liquidity', 1, 1, 500, 498, 2, 405), ('liquidity', 2, 1, 510, 510, 0, 410), ('liquidity', 2, 2, 510, 510, 0, 415),
    ('credit', 1, 1, 300, 300, 0, 500), ('credit', 2, 1, 310, 304, 1, 505), ('credit', 2, 2, 310, 304, 1, 510),
    ('campaign', 1, 1, 80, 80, 0, 600), ('campaign', 2, 1, 80, 80, 0, 610), ('campaign', 2, 2, 80, 160, 0, 612),
]
SETTINGS = [  # (project, setting, value)
    ('liquidity', 'owner', 'Finance data'), ('liquidity', 'retention_years', '10'), ('liquidity', 'lineage', 'recorded'),
    ('credit', 'owner', 'Risk data'), ('credit', 'retention_years', '10'),
    ('campaign', 'owner', 'Marketing'), ('campaign', 'open_format', 'yes'),
]


def build():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE run (project, day, attempt, rows_read, loaded, rejected, ready)')
    con.execute('CREATE TABLE setting (project, name, value)')
    con.executemany('INSERT INTO run VALUES (?,?,?,?,?,?,?)', RUNS)
    con.executemany('INSERT INTO setting VALUES (?,?,?)', SETTINGS)
    return con


def setting(con, project, name):
    row = con.execute('SELECT value FROM setting WHERE project = ? AND name = ?', (project, name)).fetchone()
    return row and row[0]


# Each test returns True (done as agreed), False (done differently) or None (not implemented at all).
def rerun_safe(con, p):
    rows = con.execute('SELECT count(DISTINCT loaded), count(*) FROM run WHERE project = ? GROUP BY day HAVING count(*) > 1', (p,)).fetchall()
    return all(n == 1 for n, _ in rows) if rows else None


def reconciles(con, p):
    return con.execute('SELECT min(rows_read = loaded + rejected) FROM run WHERE project = ? AND attempt = 1', (p,)).fetchone()[0] == 1


def retention(con, p):
    years = setting(con, p, 'retention_years')
    return None if years is None else int(years) >= 10


def stated(name):
    return lambda con, p: True if setting(con, p, name) else None


TESTS = {'owner': stated('owner'), 'rerun safe': rerun_safe, 'totals reconcile': reconciles, 'retention': retention,
         'lineage': stated('lineage'), 'open format': stated('open_format')}


def measure(con, project):
    """{feature: True or False} for everything the project implements."""
    return {f: r for f, test in TESTS.items() if (r := test(con, project)) is not None}
