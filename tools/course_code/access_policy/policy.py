"""RBAC versus ABAC, with row filters and column masks enforced in SQL.

RBAC needs a role for every combination of region, business line and clearance. ABAC writes a few policies over
user attributes and data tags. The ABAC policies are compiled into a SQLite view per user (a row filter in the
WHERE clause, column masks in the SELECT list) and checked against an expected-access matrix.
All people, tags and figures are invented.
"""
import itertools
import sqlite3

REGIONS = ['UK', 'IE', 'DE', 'FR', 'SG', 'US']
LINES = ['retail', 'corporate', 'markets', 'wealth']
CLEARANCE = ['standard', 'confidential', 'pii']


def rbac_roles():
    """One role per region x line x clearance, e.g. role_uk_retail_pii."""
    return [f'role_{r.lower()}_{l}_{c}' for r, l, c in itertools.product(REGIONS, LINES, CLEARANCE)]


COLUMNS = {   # column: tag
    'account_id': 'standard', 'region': 'standard', 'line': 'standard', 'balance': 'confidential',
    'customer_name': 'pii', 'email': 'pii', 'risk_score': 'confidential',
}
ROWS = [
    (1, 'UK', 'retail', 1200.0, 'Asha Rao', 'asha@example.com', 0.12),
    (2, 'UK', 'corporate', 980000.0, 'Hale Ltd', 'ops@hale.example', 0.30),
    (3, 'DE', 'retail', 310.5, 'Jonas Weber', 'jonas@example.de', 0.08),
    (4, 'SG', 'markets', 5400000.0, 'Lim Capital', 'desk@lim.example', 0.55),
    (5, 'US', 'wealth', 2250000.0, 'Maya Reyes', 'maya@example.com', 0.21),
    (6, 'IE', 'retail', 45.0, 'Noor Khan', 'noor@example.ie', 0.66),
]
USERS = {   # user: attributes
    'priya': {'regions': ['UK'], 'lines': ['retail'], 'clearance': 'pii', 'purpose': 'servicing'},
    'tom': {'regions': ['UK', 'IE'], 'lines': ['retail', 'corporate'], 'clearance': 'confidential', 'purpose': 'analytics'},
    'lena': {'regions': ['*'], 'lines': ['*'], 'clearance': 'confidential', 'purpose': 'risk'},
    'sam': {'regions': ['SG'], 'lines': ['markets'], 'clearance': 'standard', 'purpose': 'analytics'},
    'fraud_bot': {'regions': ['*'], 'lines': ['*'], 'clearance': 'pii', 'purpose': 'fraud'},
}
LEVEL = {c: i for i, c in enumerate(CLEARANCE)}

# ABAC policies, written once:
#  P1 row filter: a user sees rows in their regions and business lines ('*' means all).
#  P2 column mask: a column is shown only if the user's clearance is at or above its tag; otherwise masked.
#  P3 purpose: PII is shown in clear only for servicing or fraud, even with pii clearance.
PII_PURPOSES = {'servicing', 'fraud'}


def sql_list(values):
    return ', '.join("'" + v.replace("'", "''") + "'" for v in values)


def view_sql(user):
    a = USERS[user]
    conds = []
    if '*' not in a['regions']:
        conds.append(f'region IN ({sql_list(a["regions"])})')
    if '*' not in a['lines']:
        conds.append(f'line IN ({sql_list(a["lines"])})')
    cols = []
    for c, tag in COLUMNS.items():
        visible = LEVEL[a['clearance']] >= LEVEL[tag] and (tag != 'pii' or a['purpose'] in PII_PURPOSES)
        cols.append(c if visible else f"'***' AS {c}" if tag == 'pii' else f'NULL AS {c}')
    where = ' AND '.join(conds) or '1 = 1'
    return f'SELECT {", ".join(cols)} FROM accounts WHERE {where}'


def connect():
    db = sqlite3.connect(':memory:')
    db.execute(f'CREATE TABLE accounts ({", ".join(COLUMNS)})')
    db.executemany(f'INSERT INTO accounts VALUES ({", ".join("?" * len(COLUMNS))})', ROWS)
    for u in USERS:
        db.execute(f'CREATE VIEW v_{u} AS {view_sql(u)}')
    return db


EXPECTED = {   # (user, account_id, column): should the value be visible in clear?
    ('priya', 1, 'email'): True, ('priya', 2, 'balance'): False, ('priya', 3, 'account_id'): False,
    ('tom', 2, 'balance'): True, ('tom', 6, 'balance'): True, ('tom', 1, 'email'): False,
    ('lena', 4, 'risk_score'): True, ('lena', 5, 'customer_name'): False,
    ('sam', 4, 'balance'): False, ('sam', 4, 'account_id'): True, ('sam', 1, 'account_id'): False,
    ('fraud_bot', 6, 'email'): True,
}


def visible(db, user, account_id, column):
    row = db.execute(f'SELECT {column} FROM v_{user} WHERE account_id = ?', (account_id,)).fetchone()
    return row is not None and row[0] not in (None, '***')


def check(db):
    return [(k, exp, visible(db, *k)) for k, exp in EXPECTED.items() if visible(db, *k) != exp]


def who_sees(db, column):
    """Access review: which users can read this column in clear, and how many rows."""
    out = {}
    for u in USERS:
        n = db.execute(f"SELECT COUNT(*) FROM v_{u} WHERE {column} IS NOT NULL AND {column} != '***'").fetchone()[0]
        if n:
            out[u] = n
    return out
