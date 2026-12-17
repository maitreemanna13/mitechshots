"""Metadata: harvest technical metadata, link it to a business glossary, add operational metadata.

Technical metadata is read from a real SQLite database (tables, columns, types). Business metadata comes from a
glossary of terms with owners and definitions, linked to columns. Operational metadata comes from job runs
(last load time, rows, status). The catalogue joins all three and reports coverage, conflicts and freshness.
All names and figures are illustrative.
"""
import sqlite3
from datetime import datetime, timedelta

DDL = """
CREATE TABLE customer (customer_id INTEGER, full_name TEXT, segment TEXT, opened_on DATE, status TEXT);
CREATE TABLE account (account_id INTEGER, customer_id INTEGER, product TEXT, balance NUMERIC, status TEXT);
CREATE TABLE txn (txn_id INTEGER, account_id INTEGER, amount NUMERIC, booked_at TIMESTAMP, channel TEXT);
CREATE TABLE cust_daily (cust_no INTEGER, active_flag INTEGER, bal_total NUMERIC, as_of DATE);
"""

GLOSSARY = {
    # term: (definition, owner, unit that wrote it)
    'Customer': ('A person or organisation with at least one account.', 'amara', 'retail'),
    'Active customer': ('A customer with a transaction in the last 90 days.', 'amara', 'retail'),
    'Active client': ('A customer with any open account.', 'dana', 'corporate'),
    'Account balance': ('Ledger balance at end of day in account currency.', 'hana', 'finance'),
    'Transaction': ('A booked movement of money on an account.', 'amara', 'retail'),
    'Customer segment': ('Retail, SME or corporate, assigned at onboarding.', None, 'retail'),
}

# business descriptions and glossary links captured by stewards: (table, column) -> (description, term)
ANNOTATIONS = {
    ('customer', 'customer_id'): ('Surrogate key for a customer.', 'Customer'),
    ('customer', 'segment'): ('Segment at onboarding.', 'Customer segment'),
    ('customer', 'status'): ('Open or closed.', None),
    ('account', 'balance'): ('End-of-day ledger balance.', 'Account balance'),
    ('account', 'customer_id'): ('Owning customer.', 'Customer'),
    ('txn', 'amount'): ('Signed amount in account currency.', 'Transaction'),
    ('cust_daily', 'active_flag'): ('1 if active.', 'Active customer'),
}
TABLE_OWNERS = {'customer': 'amara', 'account': 'amara', 'txn': 'amara'}

NOW = datetime(2026, 12, 17, 9, 0)
RUNS = {   # table: (last successful load, rows, freshness SLA in hours)
    'customer': (NOW - timedelta(hours=7), 1_204_331, 24),
    'account': (NOW - timedelta(hours=7), 2_870_114, 24),
    'txn': (NOW - timedelta(hours=1), 98_442_017, 2),
    'cust_daily': (NOW - timedelta(days=9), 1_190_002, 24),
}


def harvest(conn):
    """Technical metadata from the database itself: {(table, column): type}."""
    cols = {}
    for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"):
        for _, c, typ, *_ in conn.execute(f'PRAGMA table_info({t})'):
            cols[(t, c)] = typ
    return cols


def coverage(cols):
    tables = sorted({t for t, _ in cols})
    described = sum(1 for k in cols if k in ANNOTATIONS)
    linked = sum(1 for k in cols if ANNOTATIONS.get(k, (None, None))[1])
    owned = sum(1 for t in tables if t in TABLE_OWNERS)
    return {'tables': len(tables), 'columns': len(cols), 'described': described, 'linked': linked,
            'owned_tables': owned}


def term_lookup(term):
    """Where is a business term physically stored?"""
    return sorted(k for k, (_, t) in ANNOTATIONS.items() if t == term)


def conflicts():
    """Pairs of terms that are the same after normalising synonyms (client = customer) but define it differently."""
    synonyms = {'client': 'customer'}

    def key(term):
        return ' '.join(synonyms.get(w, w) for w in term.lower().split())
    seen, out = {}, []
    for term, (definition, _, unit) in GLOSSARY.items():
        k = key(term)
        if k in seen and GLOSSARY[seen[k]][0] != definition:
            out.append((seen[k], term))
        seen.setdefault(k, term)
    return out


def glossary_issues():
    return [(t, 'no owner') for t, (_, o, _) in GLOSSARY.items() if not o] + \
           [(t, 'not linked to any column') for t in GLOSSARY if not term_lookup(t)]


def stale():
    return [(t, round((NOW - last).total_seconds() / 3600, 1), sla) for t, (last, _, sla) in RUNS.items()
            if (NOW - last).total_seconds() / 3600 > sla]


def build():
    conn = sqlite3.connect(':memory:')
    conn.executescript(DDL)
    return harvest(conn)
