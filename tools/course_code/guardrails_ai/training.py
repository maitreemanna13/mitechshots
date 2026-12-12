"""Data architecture for a model: may we use the data, was it known at the time, and can we rebuild the same set?"""
import hashlib
import json
import sqlite3

PURPOSES = {'transactions': {'fraud', 'credit'}, 'complaint texts': {'service'}, 'risk class': {'credit'}}
LOANS = [('L1', 'C1', 100, 0), ('L2', 'C2', 110, 1), ('L3', 'C1', 130, 0), ('L4', 'C3', 140, 1)]      # loan, customer, decision day, defaulted later
RISK = [('C1', 90, 'low'), ('C1', 120, 'medium'), ('C2', 105, 'medium'), ('C2', 150, 'high'), ('C3', 135, 'medium'), ('C3', 180, 'high')]


def build(risk=RISK):
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE loan (id, customer, decided, defaulted)')
    con.execute('CREATE TABLE risk (customer, known_from, class)')
    con.executemany('INSERT INTO loan VALUES (?,?,?,?)', LOANS)
    con.executemany('INSERT INTO risk VALUES (?,?,?)', risk)
    return con


def refused_sources(purpose, sources):
    """Sources that may not be used for this purpose. A source without an entry is refused as well."""
    return [s for s in sources if purpose not in PURPOSES.get(s, set())]


def latest_join(con):
    """The quick way: today's risk class. It already knows who defaulted."""
    return con.execute("""SELECT l.id, r.class, l.defaulted FROM loan l JOIN risk r USING (customer)
        WHERE r.known_from = (SELECT max(known_from) FROM risk WHERE customer = l.customer) ORDER BY l.id""").fetchall()


def as_known_join(con):
    """The class that was known on the day of the decision."""
    return con.execute("""SELECT l.id, (SELECT class FROM risk r WHERE r.customer = l.customer AND r.known_from <= l.decided
        ORDER BY known_from DESC LIMIT 1), l.defaulted FROM loan l ORDER BY l.id""").fetchall()


def guess_from(rows):
    """How often does 'high means default' match? Too good a result is a warning."""
    return sum((c == 'high') == bool(d) for _, c, d in rows), len(rows)


def fingerprint(rows):
    """The same rows give the same short code in any order. Stored with the model."""
    return hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()[:12]
