"""A small Architecture Repository: find something to reuse, and notice what has gone stale."""
import sqlite3

ASSETS = [  # (name, part of the repository, continuum layer, state, reviewed, needs it covers)
    ('rerunnable batch load', 'reference library', 'foundation', 'approved', 2026, 'batch,rerun'),
    ('change capture to history table', 'reference library', 'common systems', 'approved', 2026, 'change capture,history,rerun'),
    ('bank account model', 'reference library', 'industry', 'approved', 2025, 'account,history'),
    ('Northmoor change capture for Oracle', 'reference library', 'organisation', 'approved', 2026, 'change capture,history,rerun,oracle'),
    ('Northmoor nightly file copy', 'reference library', 'organisation', 'retired', 2019, 'batch,oracle'),
    ('Northmoor streaming joins', 'reference library', 'organisation', 'draft', 2026, 'streaming,change capture'),
    ('table format standard', 'standards library', 'organisation', 'approved', 2022, ''),
    ('liquidity target architecture', 'architecture landscape', 'organisation', 'approved', 2026, ''),
]
ORDER = {'organisation': 4, 'industry': 3, 'common systems': 2, 'foundation': 1}


def build():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE asset (name TEXT PRIMARY KEY, part TEXT, layer TEXT, state TEXT, reviewed INT)')
    con.execute('CREATE TABLE covers (name TEXT, need TEXT)')
    for name, part, layer, state, reviewed, needs in ASSETS:
        con.execute('INSERT INTO asset VALUES (?,?,?,?,?)', (name, part, layer, state, reviewed))
        con.executemany('INSERT INTO covers VALUES (?,?)', [(name, n) for n in needs.split(',') if n])
    return con


def search(con, needs):
    """Approved assets that cover at least one need: most needs first, then the most specific layer."""
    marks = ','.join('?' * len(needs))
    rows = con.execute(f"""SELECT a.name, a.layer, count(*) FROM asset a JOIN covers c USING (name)
                           WHERE a.state = 'approved' AND c.need IN ({marks}) GROUP BY a.name, a.layer""", needs).fetchall()
    return sorted(rows, key=lambda r: (-r[2], -ORDER[r[1]], r[0]))


def uncovered(con, needs):
    """Needs that no approved asset covers: real new work, and a possible new asset."""
    return [n for n in needs if not search(con, [n])]


def stale(con, year, max_age=3):
    return con.execute("SELECT name, reviewed FROM asset WHERE state = 'approved' AND ? - reviewed > ? ORDER BY name", (year, max_age)).fetchall()
