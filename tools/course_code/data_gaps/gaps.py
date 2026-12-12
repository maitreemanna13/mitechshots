"""Data gaps between a running system and its target, measured from the data itself. Northmoor Bank is fictional."""
import sqlite3

TARGET = {  # attribute -> (type, empty values allowed, unique, history needed)
    'account_key': ('TEXT', False, True, False),
    'customer_key': ('TEXT', False, False, False),
    'status': ('TEXT', False, False, True),
    'balance_minor': ('INTEGER', False, False, True),
    'currency': ('TEXT', False, False, False),
    'risk_class': ('TEXT', False, False, True),
}
MAPPED = {'ACCOUNT': 'account_key', 'CUSTOMER': 'customer_key', 'ST': 'status', 'BAL': 'balance_minor', 'CCY': 'currency'}
HAS_HISTORY = set()          # the old table is overwritten every night


def baseline():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE old_account (ACCOUNT TEXT, CUSTOMER TEXT, ST TEXT, BAL TEXT, CCY TEXT, FAXNO TEXT)')
    con.executemany('INSERT INTO old_account VALUES (?,?,?,?,?,?)', [
        ('A1', 'C1', 'A', '1250.50', 'GBP', None), ('A2', 'C2', 'A', '-20.00', 'GBP', None), ('A3', None, 'C', '0.99', 'GBP', '555-01'),
        ('A4', 'C4', 'A', '77.00', 'PLN', None), ('A4', 'C4', 'A', '78.00', 'PLN', None), ('A5', None, '7', '10.00', 'PLN', None)])
    return con


def gaps(con, target=TARGET, mapped=MAPPED):
    """[(attribute, kind of gap, evidence)]"""
    types = {r[1]: r[2] for r in con.execute('PRAGMA table_info(old_account)')}
    rows = con.execute('SELECT count(*) FROM old_account').fetchone()[0]
    source = {t: s for s, t in mapped.items()}
    out = []
    for name, (kind, empty_ok, unique, history) in target.items():
        col = source.get(name)
        if col is None:
            out.append((name, 'missing', 'no column holds it'))
            continue
        if types[col] != kind:
            out.append((name, 'type', f'{types[col]} today, {kind} needed'))
        empty, distinct = con.execute(f'SELECT sum({col} IS NULL), count(DISTINCT {col}) FROM old_account').fetchone()
        if empty and not empty_ok:
            out.append((name, 'quality', f'{empty} of {rows} rows empty'))
        if unique and distinct < rows - empty:
            out.append((name, 'quality', f'{rows - empty - distinct} repeated'))
        if history and name not in HAS_HISTORY:
            out.append((name, 'history', 'only today is kept'))
    return out + [(c, 'no target', f"{con.execute(f'SELECT count({c}) FROM old_account').fetchone()[0]} of {rows} rows filled")
                  for c in types if c not in mapped]
