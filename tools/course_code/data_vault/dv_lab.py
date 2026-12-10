"""Data Vault 2.0 lab: hubs, links, satellites, hash keys, hashdiffs, insert-only idempotent loads,
a point-in-time (PIT) table, a business vault rule and an information mart view.

Standard library only (sqlite3, hashlib). The customers and accounts are invented.
Run:  python dv_lab.py
"""
import hashlib
import sqlite3

# ---------------------------------------------------------------- source batches
# Each batch is what the staging area received on one load date, per source system.
BATCHES = {
    '2026-03-01': {
        'core_customers': [('C001', 'Asha Rao', 'Mass', 'Leeds'),
                           ('C002', 'Ben Hale', 'Mass', 'York')],
        'core_accounts': [('A100', 'C001', 'Open'),
                          ('A200', 'C002', 'Open')],
        'crm_contacts': [],
    },
    '2026-03-02': {
        'core_customers': [('C001', 'Asha Rao', 'Affluent', 'Leeds'),   # segment changed
                           ('C002', 'Ben Hale', 'Mass', 'York'),        # unchanged
                           ('C003', 'Chen Li', 'Mass', 'Hull')],        # new
        'core_accounts': [('A100', 'C001', 'Open'),
                          ('A101', 'C001', 'Open'),                     # new account
                          ('A200', 'C002', 'Closed'),                   # status changed
                          ('A300', 'C003', 'Open')],
        # The CRM sends the same business key with different case and spaces.
        'crm_contacts': [(' c001 ', 'asha@example.com'),
                         ('C002', 'ben@example.com')],
    },
    '2026-03-03': {
        'core_customers': [('C001', 'Asha Rao', 'Affluent', 'London'),  # city changed
                           ('C002', 'Ben Hale', 'Mass', 'York'),
                           ('C003', 'Chen Li', 'Mass', 'Hull')],
        'core_accounts': [('A100', 'C001', 'Open'),
                          ('A101', 'C001', 'Open'),
                          ('A200', 'C002', 'Closed'),
                          ('A300', 'C003', 'Open')],
        'crm_contacts': [('C001', 'asha.rao@example.com')],             # email changed
    },
}

GHOST_HK = '0' * 32          # ghost record key used by the PIT table when a satellite has no row yet
GHOST_LDTS = '1900-01-01'
DELIM = '||'


# ---------------------------------------------------------------- hashing
def norm(value):
    """Business key and attribute normalisation applied before hashing: trim, upper case, NULL as ''."""
    return '' if value is None else str(value).strip().upper()


def hash_key(*parts):
    """Hash key of one or more business keys (one for a hub, several for a link)."""
    return hashlib.md5(DELIM.join(norm(p) for p in parts).encode('utf-8')).hexdigest()


def hashdiff(*attrs):
    """Hash of the descriptive attributes of a satellite row, used to detect change."""
    return hash_key(*attrs)


def naive_hash(*parts):
    """Concatenation without a delimiter: shown only to demonstrate the collision it allows."""
    return hashlib.md5(''.join(norm(p) for p in parts).encode('utf-8')).hexdigest()


# ---------------------------------------------------------------- raw vault DDL
DDL = '''
CREATE TABLE hub_customer (customer_hk TEXT PRIMARY KEY, customer_bk TEXT NOT NULL,
                           load_dts TEXT NOT NULL, record_source TEXT NOT NULL);
CREATE TABLE hub_account  (account_hk TEXT PRIMARY KEY, account_bk TEXT NOT NULL,
                           load_dts TEXT NOT NULL, record_source TEXT NOT NULL);
CREATE TABLE link_customer_account (customer_account_hk TEXT PRIMARY KEY,
                           customer_hk TEXT NOT NULL, account_hk TEXT NOT NULL,
                           load_dts TEXT NOT NULL, record_source TEXT NOT NULL);
CREATE TABLE sat_customer_core (customer_hk TEXT NOT NULL, load_dts TEXT NOT NULL, hashdiff TEXT NOT NULL,
                           name TEXT, segment TEXT, city TEXT, record_source TEXT NOT NULL,
                           PRIMARY KEY (customer_hk, load_dts));
CREATE TABLE sat_customer_crm (customer_hk TEXT NOT NULL, load_dts TEXT NOT NULL, hashdiff TEXT NOT NULL,
                           email TEXT, record_source TEXT NOT NULL,
                           PRIMARY KEY (customer_hk, load_dts));
CREATE TABLE sat_account_core (account_hk TEXT NOT NULL, load_dts TEXT NOT NULL, hashdiff TEXT NOT NULL,
                           status TEXT, record_source TEXT NOT NULL,
                           PRIMARY KEY (account_hk, load_dts));
'''

# Staging tables carry the hash keys and hashdiffs computed once, on the way in.
STAGE_DDL = '''
CREATE TABLE stg_customer (customer_hk TEXT, customer_bk TEXT, hashdiff TEXT,
                           name TEXT, segment TEXT, city TEXT, load_dts TEXT, record_source TEXT);
CREATE TABLE stg_account  (account_hk TEXT, account_bk TEXT, customer_hk TEXT, customer_bk TEXT,
                           customer_account_hk TEXT, hashdiff TEXT, status TEXT, load_dts TEXT, record_source TEXT);
CREATE TABLE stg_crm      (customer_hk TEXT, customer_bk TEXT, hashdiff TEXT, email TEXT,
                           load_dts TEXT, record_source TEXT);
'''

# ---------------------------------------------------------------- insert-only load statements
# Every statement only inserts, and only what is not already there, so each can run in any order and any
# number of times. No statement looks up a sequence or another target table's surrogate key.
LOADS = {
    'hub_customer (core)': '''
INSERT INTO hub_customer (customer_hk, customer_bk, load_dts, record_source)
SELECT customer_hk, MIN(customer_bk), MIN(load_dts), MIN(record_source) FROM stg_customer s
WHERE NOT EXISTS (SELECT 1 FROM hub_customer h WHERE h.customer_hk = s.customer_hk)
GROUP BY customer_hk''',
    'hub_customer (crm)': '''
INSERT INTO hub_customer (customer_hk, customer_bk, load_dts, record_source)
SELECT customer_hk, MIN(customer_bk), MIN(load_dts), MIN(record_source) FROM stg_crm s
WHERE NOT EXISTS (SELECT 1 FROM hub_customer h WHERE h.customer_hk = s.customer_hk)
GROUP BY customer_hk''',
    'hub_customer (from accounts)': '''
INSERT INTO hub_customer (customer_hk, customer_bk, load_dts, record_source)
SELECT customer_hk, MIN(customer_bk), MIN(load_dts), MIN(record_source) FROM stg_account s
WHERE NOT EXISTS (SELECT 1 FROM hub_customer h WHERE h.customer_hk = s.customer_hk)
GROUP BY customer_hk''',
    'hub_account': '''
INSERT INTO hub_account (account_hk, account_bk, load_dts, record_source)
SELECT account_hk, MIN(account_bk), MIN(load_dts), MIN(record_source) FROM stg_account s
WHERE NOT EXISTS (SELECT 1 FROM hub_account h WHERE h.account_hk = s.account_hk)
GROUP BY account_hk''',
    'link_customer_account': '''
INSERT INTO link_customer_account (customer_account_hk, customer_hk, account_hk, load_dts, record_source)
SELECT customer_account_hk, MIN(customer_hk), MIN(account_hk), MIN(load_dts), MIN(record_source) FROM stg_account s
WHERE NOT EXISTS (SELECT 1 FROM link_customer_account l WHERE l.customer_account_hk = s.customer_account_hk)
GROUP BY customer_account_hk''',
    # A satellite row is inserted only when (a) no row exists for that key and load date, and (b) its hashdiff
    # differs from the latest earlier row for that key (or there is none). Re-running any batch, even an older
    # one after a newer one, therefore inserts nothing. IS NOT is SQLite's NULL-safe inequality.
    'sat_customer_core': '''
INSERT INTO sat_customer_core (customer_hk, load_dts, hashdiff, name, segment, city, record_source)
SELECT s.customer_hk, s.load_dts, s.hashdiff, s.name, s.segment, s.city, s.record_source
FROM stg_customer s
WHERE NOT EXISTS (SELECT 1 FROM sat_customer_core t WHERE t.customer_hk = s.customer_hk AND t.load_dts = s.load_dts)
  AND s.hashdiff IS NOT (SELECT t.hashdiff FROM sat_customer_core t WHERE t.customer_hk = s.customer_hk AND t.load_dts < s.load_dts
                         ORDER BY t.load_dts DESC LIMIT 1)''',
    'sat_customer_crm': '''
INSERT INTO sat_customer_crm (customer_hk, load_dts, hashdiff, email, record_source)
SELECT s.customer_hk, s.load_dts, s.hashdiff, s.email, s.record_source
FROM stg_crm s
WHERE NOT EXISTS (SELECT 1 FROM sat_customer_crm t WHERE t.customer_hk = s.customer_hk AND t.load_dts = s.load_dts)
  AND s.hashdiff IS NOT (SELECT t.hashdiff FROM sat_customer_crm t WHERE t.customer_hk = s.customer_hk AND t.load_dts < s.load_dts
                         ORDER BY t.load_dts DESC LIMIT 1)''',
    'sat_account_core': '''
INSERT INTO sat_account_core (account_hk, load_dts, hashdiff, status, record_source)
SELECT s.account_hk, s.load_dts, s.hashdiff, s.status, s.record_source
FROM stg_account s
WHERE NOT EXISTS (SELECT 1 FROM sat_account_core t WHERE t.account_hk = s.account_hk AND t.load_dts = s.load_dts)
  AND s.hashdiff IS NOT (SELECT t.hashdiff FROM sat_account_core t WHERE t.account_hk = s.account_hk AND t.load_dts < s.load_dts
                         ORDER BY t.load_dts DESC LIMIT 1)''',
}

VAULT_TABLES = ['hub_customer', 'hub_account', 'link_customer_account',
                'sat_customer_core', 'sat_customer_crm', 'sat_account_core']


def connect():
    con = sqlite3.connect(':memory:')
    con.executescript(DDL + STAGE_DDL)
    return con


def stage(con, load_dts):
    """Clear staging and stage one batch, computing hash keys and hashdiffs once."""
    b = BATCHES[load_dts]
    con.executescript('DELETE FROM stg_customer; DELETE FROM stg_account; DELETE FROM stg_crm;')
    con.executemany('INSERT INTO stg_customer VALUES (?,?,?,?,?,?,?,?)',
                    [(hash_key(c), norm(c), hashdiff(n, s, city), n, s, city, load_dts, 'core')
                     for c, n, s, city in b['core_customers']])
    con.executemany('INSERT INTO stg_account VALUES (?,?,?,?,?,?,?,?,?)',
                    [(hash_key(a), norm(a), hash_key(c), norm(c), hash_key(c, a), hashdiff(st), st, load_dts, 'core')
                     for a, c, st in b['core_accounts']])
    con.executemany('INSERT INTO stg_crm VALUES (?,?,?,?,?,?)',
                    [(hash_key(c), norm(c), hashdiff(e), e, load_dts, 'crm') for c, e in b['crm_contacts']])


def load(con, load_dts, order=None):
    """Stage a batch and run every load statement (in the given order, default dictionary order)."""
    stage(con, load_dts)
    for name in (order or list(LOADS)):
        con.execute(LOADS[name])
    con.commit()


def snapshot(con):
    """Full contents of every vault table, for comparing runs."""
    return {t: sorted(con.execute(f'SELECT * FROM {t}').fetchall()) for t in VAULT_TABLES}


def counts(con):
    return {t: con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in VAULT_TABLES}


# ---------------------------------------------------------------- PIT, business vault, mart
PIT_DDL = '''
CREATE TABLE pit_customer (customer_hk TEXT NOT NULL, snapshot_date TEXT NOT NULL,
                           core_hk TEXT NOT NULL, core_ldts TEXT NOT NULL,
                           crm_hk TEXT NOT NULL, crm_ldts TEXT NOT NULL,
                           PRIMARY KEY (customer_hk, snapshot_date));
'''

# For each customer and snapshot date, the load date of the satellite row that was current then.
# A missing satellite row points at the ghost record, so the mart can use inner equi-joins.
PIT_LOAD = '''
INSERT INTO pit_customer
SELECT h.customer_hk, d.snapshot_date,
       COALESCE((SELECT s.customer_hk FROM sat_customer_core s WHERE s.customer_hk = h.customer_hk
                 AND s.load_dts <= d.snapshot_date ORDER BY s.load_dts DESC LIMIT 1), :ghost_hk),
       COALESCE((SELECT MAX(s.load_dts) FROM sat_customer_core s WHERE s.customer_hk = h.customer_hk
                 AND s.load_dts <= d.snapshot_date), :ghost_ldts),
       COALESCE((SELECT s.customer_hk FROM sat_customer_crm s WHERE s.customer_hk = h.customer_hk
                 AND s.load_dts <= d.snapshot_date ORDER BY s.load_dts DESC LIMIT 1), :ghost_hk),
       COALESCE((SELECT MAX(s.load_dts) FROM sat_customer_crm s WHERE s.customer_hk = h.customer_hk
                 AND s.load_dts <= d.snapshot_date), :ghost_ldts)
FROM hub_customer h
CROSS JOIN snapshot_dates d
WHERE h.load_dts <= d.snapshot_date
'''

GHOSTS = '''
INSERT INTO sat_customer_core VALUES (:ghost_hk, :ghost_ldts, :ghost_hk, '(unknown)', '(unknown)', '(unknown)', 'system');
INSERT INTO sat_customer_crm  VALUES (:ghost_hk, :ghost_ldts, :ghost_hk, '(unknown)', 'system');
'''

# Business vault: a derived, rule-based satellite. The rule ("Premier" = Affluent with two or more open
# accounts) is business logic, so it lives here, not in the raw vault, and can be recomputed.
BV_DDL = '''
CREATE TABLE bv_sat_customer_tier (customer_hk TEXT NOT NULL, snapshot_date TEXT NOT NULL,
                           open_accounts INTEGER NOT NULL, tier TEXT NOT NULL,
                           PRIMARY KEY (customer_hk, snapshot_date));
'''
BV_LOAD = '''
INSERT INTO bv_sat_customer_tier
SELECT p.customer_hk, p.snapshot_date,
       (SELECT COUNT(*) FROM link_customer_account l
         JOIN sat_account_core sa ON sa.account_hk = l.account_hk
        WHERE l.customer_hk = p.customer_hk AND l.load_dts <= p.snapshot_date
          AND sa.load_dts = (SELECT MAX(x.load_dts) FROM sat_account_core x
                             WHERE x.account_hk = l.account_hk AND x.load_dts <= p.snapshot_date)
          AND sa.status = 'Open') AS open_accounts,
       '' AS tier
FROM pit_customer p;
UPDATE bv_sat_customer_tier
SET tier = CASE WHEN open_accounts >= 2 AND customer_hk IN (
                    SELECT p.customer_hk FROM pit_customer p
                    JOIN sat_customer_core s ON s.customer_hk = p.core_hk AND s.load_dts = p.core_ldts
                    WHERE p.snapshot_date = bv_sat_customer_tier.snapshot_date AND s.segment = 'Affluent')
                THEN 'Premier' ELSE 'Standard' END;
'''

# Information mart: a dimension view built from the PIT with equi-joins only.
MART = '''
CREATE VIEW dim_customer_daily AS
SELECT h.customer_bk, p.snapshot_date, c.segment, c.city, m.email, b.open_accounts, b.tier
FROM pit_customer p
JOIN hub_customer h       ON h.customer_hk = p.customer_hk
JOIN sat_customer_core c  ON c.customer_hk = p.core_hk AND c.load_dts = p.core_ldts
JOIN sat_customer_crm m   ON m.customer_hk = p.crm_hk  AND m.load_dts = p.crm_ldts
JOIN bv_sat_customer_tier b ON b.customer_hk = p.customer_hk AND b.snapshot_date = p.snapshot_date;
'''

GHOST_PARAMS = {'ghost_hk': GHOST_HK, 'ghost_ldts': GHOST_LDTS}


def build_marts(con, dates):
    con.executescript(PIT_DDL + BV_DDL + 'CREATE TABLE snapshot_dates (snapshot_date TEXT PRIMARY KEY);')
    for stmt in GHOSTS.strip().split(';\n'):
        if stmt.strip():
            con.execute(stmt, GHOST_PARAMS)
    con.executemany('INSERT INTO snapshot_dates VALUES (?)', [(d,) for d in dates])
    con.execute(PIT_LOAD, GHOST_PARAMS)
    con.executescript(BV_LOAD + MART)
    con.commit()


def build():
    """Load every batch in date order and build the PIT, business vault and mart."""
    con = connect()
    for d in BATCHES:
        load(con, d)
    build_marts(con, list(BATCHES))
    return con


# ---------------------------------------------------------------- checks
CHECKS = {
    # Each hub business key appears once, whatever the source's case or spacing.
    'duplicate hub keys': 'SELECT COUNT(*) FROM (SELECT customer_bk FROM hub_customer GROUP BY 1 HAVING COUNT(*) > 1)',
    # Every satellite row and link end has a hub row (the vault's referential check, run after loading).
    'orphan satellite rows': '''SELECT COUNT(*) FROM sat_customer_core s WHERE s.customer_hk <> :ghost_hk
                                AND NOT EXISTS (SELECT 1 FROM hub_customer h WHERE h.customer_hk = s.customer_hk)''',
    'orphan link ends': '''SELECT COUNT(*) FROM link_customer_account l
                           WHERE NOT EXISTS (SELECT 1 FROM hub_customer h WHERE h.customer_hk = l.customer_hk)
                              OR NOT EXISTS (SELECT 1 FROM hub_account a WHERE a.account_hk = l.account_hk)''',
    # Two consecutive satellite rows with the same hashdiff mean a change was recorded that was not a change.
    'consecutive duplicate hashdiffs': '''SELECT COUNT(*) FROM (
        SELECT hashdiff, LAG(hashdiff) OVER (PARTITION BY customer_hk ORDER BY load_dts) AS prev
        FROM sat_customer_core) WHERE hashdiff = prev''',
}


def run_checks(con):
    return {name: con.execute(sql, GHOST_PARAMS).fetchone()[0] for name, sql in CHECKS.items()}


def table(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = [['' if v is None else str(v) for v in r] for r in cur.fetchall()]
    widths = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    lines = ['  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip(),
             '  '.join('-' * w for w in widths)]
    lines += ['  '.join(v.ljust(w) for v, w in zip(r, widths)).rstrip() for r in rows]
    return '\n'.join(lines)


def main():
    print('1. Hash keys are computed from normalised business keys')
    for raw in ['C001', ' c001 ', 'c001']:
        print(f'   {raw!r:10} -> {hash_key(raw)}')
    print(f'   link C001|A100 -> {hash_key("C001", "A100")}')
    print('   Without a delimiter, different keys can collide:')
    print(f'   naive("AB","C") == naive("A","BC"): {naive_hash("AB", "C") == naive_hash("A", "BC")}')
    print(f'   hash_key("AB","C") == hash_key("A","BC"): {hash_key("AB", "C") == hash_key("A", "BC")}')

    con = connect()
    print('\n2. Rows after each load (insert-only)')
    for d in BATCHES:
        load(con, d)
        print(f'   {d}: {counts(con)}')

    before = snapshot(con)
    load(con, '2026-03-02')
    load(con, '2026-03-03')
    print('\n3. Re-running the 03-02 and 03-03 batches changes nothing:', snapshot(con) == before)

    other = connect()
    reverse = list(reversed(list(LOADS)))
    for d in BATCHES:
        load(other, d, order=reverse)
    print('4. Loading satellites and links before hubs gives the same vault:', snapshot(other) == before)

    print('\n5. Satellite history for C001 (core)')
    print(table(con, '''SELECT h.customer_bk, s.load_dts, s.segment, s.city, substr(s.hashdiff, 1, 8) AS hashdiff8
                        FROM sat_customer_core s JOIN hub_customer h ON h.customer_hk = s.customer_hk
                        WHERE h.customer_bk = 'C001' ORDER BY s.load_dts'''))

    build_marts(con, list(BATCHES))
    print('\n6. Checks (all should be 0):', run_checks(con))

    print('\n7. Information mart built from the PIT and business vault')
    print(table(con, 'SELECT * FROM dim_customer_daily ORDER BY customer_bk, snapshot_date'))


if __name__ == '__main__':
    main()
