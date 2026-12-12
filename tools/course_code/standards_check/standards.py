"""Data standards as an automatic check with a ratchet: old problems are listed and shrink, new ones are stopped."""
import re
import sqlite3

JANUARY = """
CREATE TABLE silver_scans (scan_id TEXT NOT NULL, parcel_id TEXT NOT NULL, at_utc TEXT NOT NULL, loaded_at_utc TEXT NOT NULL);
CREATE TABLE silver_claims (claim_id TEXT NOT NULL, amount REAL, created TEXT);
CREATE TABLE CustomerMaster (id TEXT, Email TEXT, loaded_at_utc TEXT NOT NULL);
CREATE TABLE gold_depot_day (depot TEXT NOT NULL, day TEXT NOT NULL, parcels INT);
"""
JUNE = """
CREATE TABLE silver_scans (scan_id TEXT NOT NULL, parcel_id TEXT NOT NULL, at_utc TEXT NOT NULL, loaded_at_utc TEXT NOT NULL);
CREATE TABLE silver_claims (claim_id TEXT NOT NULL, amount_pence INT, created_at_utc TEXT, loaded_at_utc TEXT NOT NULL);
CREATE TABLE CustomerMaster (id TEXT, Email TEXT, loaded_at_utc TEXT NOT NULL);
CREATE TABLE gold_depot_day (depot TEXT NOT NULL, day TEXT NOT NULL, parcels INT, loaded_at_utc TEXT NOT NULL);
CREATE TABLE silver_refunds (refund_id TEXT, amount REAL, loaded_at_utc TEXT NOT NULL);
"""
RULES = {
    'S1': 'tables are named layer_subject in lower case',
    'S2': 'columns are lower_case words',
    'S3': 'the first column is the key and may not be empty',
    'S4': 'money is a whole number of pence, named _pence',
    'S5': 'every table records loaded_at_utc',
}


def tables(ddl):
    con = sqlite3.connect(':memory:')
    con.executescript(ddl)
    return {t: con.execute(f'PRAGMA table_info({t})').fetchall()
            for t, in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def violations(ddl):
    """A set of (rule, table, column). The same problem has the same identity next month."""
    out = set()
    for t, cols in tables(ddl).items():
        if not re.fullmatch(r'(bronze|silver|gold)_[a-z0-9_]+', t):
            out.add(('S1', t, ''))
        for _, name, kind, not_null, _, _ in cols:
            if not re.fullmatch(r'[a-z][a-z0-9_]*', name):
                out.add(('S2', t, name))
            if re.search(r'amount|price|total', name, re.I) and not (name.endswith('_pence') and kind.upper().startswith('INT')):
                out.add(('S4', t, name))
        if not cols[0][3]:
            out.add(('S3', t, cols[0][1]))
        if 'loaded_at_utc' not in [c[1] for c in cols]:
            out.add(('S5', t, ''))
    return out


def ratchet(baseline, now):
    """New problems block the change. Known ones do not, and fixed ones leave the baseline for good."""
    return {'blocked by': sorted(now - baseline), 'still open': sorted(now & baseline), 'fixed': sorted(baseline - now)}


def compliance(ddl):
    """Share of tables that meet every rule."""
    bad = {t for _, t, _ in violations(ddl)}
    return len(tables(ddl)) - len(bad), len(tables(ddl))


PRACTICES = {  # practice -> evidence counted in the repositories of the six data teams
    'code review before merge': 6, 'tests run on every change': 5, 'standards check in the pipeline': 4,
    'recovery rehearsed this year': 2, 'cost visible per dataset': 1,
}
TEAMS = 6


def practice_level(teams_doing_it, teams=TEAMS):
    share = teams_doing_it / teams
    return 'standard' if share == 1 else 'common' if share >= 0.6 else 'emerging' if share > 1 / 6 else 'isolated'
