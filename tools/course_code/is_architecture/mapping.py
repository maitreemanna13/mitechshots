"""A canonical account model, and source-to-target mappings that are executed, not just documented."""
import sqlite3
from datetime import datetime
from decimal import Decimal

SOURCES = {
    'core UK': [
        dict(ACNO='10001', CUST='U1', CCY='GBP', BAL='125050', ST='A', OPENED='2019-03-04', BRANCH='LEEDS'),
        dict(ACNO='10002', CUST='U2', CCY='GBP', BAL='-2000', ST='A', OPENED='2021-11-30', BRANCH='BATH'),
        dict(ACNO='10003', CUST='U3', CCY='EUR', BAL='99', ST='C', OPENED='2015-01-01', BRANCH='LEEDS'),
    ],
    'core PL': [
        dict(nr='10001', klient='P1', waluta='PLN', saldo='4 310,25', status='1', data='07.02.2020'),
        dict(nr='20002', klient='P2', waluta='PLN', saldo='-15,00', status='0', data='31.12.2022'),
        dict(nr='20003', klient='P2', waluta='EUR', saldo='1 000,00', status='7', data='01.06.2023'),
    ],
}


def codes(table):
    def convert(value):
        if value not in table:
            raise ValueError(f'code {value!r} has no mapping')
        return table[value]
    return convert


def polish_amount(text):
    return int(Decimal(text.replace(' ', '').replace(',', '.')) * 100)


MAPPINGS = {  # source -> {target column: (source column, rule)}
    'core UK': {'local_no': ('ACNO', str), 'customer': ('CUST', str), 'currency': ('CCY', str), 'balance_minor': ('BAL', int),
                'status': ('ST', codes({'A': 'active', 'C': 'closed'})), 'opened_on': ('OPENED', str)},
    'core PL': {'local_no': ('nr', str), 'customer': ('klient', str), 'currency': ('waluta', str), 'balance_minor': ('saldo', polish_amount),
                'status': ('status', codes({'1': 'active', '0': 'closed'})),
                'opened_on': ('data', lambda d: datetime.strptime(d, '%d.%m.%Y').date().isoformat())},
}
COLUMNS = ['local_no', 'customer', 'currency', 'balance_minor', 'status', 'opened_on']


def unmapped_columns():
    """Source columns nobody has decided about. Dropping one must be a decision, not an accident."""
    return {s: sorted(set(rows[0]) - {c for c, _ in MAPPINGS[s].values()}) for s, rows in SOURCES.items()}


def load(sources=SOURCES):
    """Loads the canonical table. The key is (source, local number), because local numbers collide."""
    con = sqlite3.connect(':memory:')
    con.execute(f"CREATE TABLE account (source TEXT, {', '.join(COLUMNS)}, PRIMARY KEY (source, local_no))")
    rejected = []
    for s, rows in sources.items():
        for r in rows:
            try:
                values = [rule(r[c]) for c, rule in (MAPPINGS[s][t] for t in COLUMNS)]
            except ValueError as e:
                rejected.append((s, r[MAPPINGS[s]['local_no'][0]], str(e)))
                continue
            con.execute(f"INSERT INTO account VALUES (?{', ?' * len(COLUMNS)})", [s] + values)
    return con, rejected


def reconcile(con, rejected, sources=SOURCES):
    """Rows and money by source and currency, source against target plus rejected."""
    out = []
    for s, rows in sources.items():
        col, rule = MAPPINGS[s]['balance_minor']
        ccy = MAPPINGS[s]['currency'][0]
        no = MAPPINGS[s]['local_no'][0]
        bad = {n for src, n, _ in rejected if src == s}
        for cur in sorted({r[ccy] for r in rows}):
            src = [rule(r[col]) for r in rows if r[ccy] == cur]
            held = [rule(r[col]) for r in rows if r[ccy] == cur and r[no] in bad]
            n, total = con.execute('SELECT count(*), coalesce(sum(balance_minor), 0) FROM account WHERE source = ? AND currency = ?', (s, cur)).fetchone()
            out.append((s, cur, len(src), n, len(held), sum(src) - total - sum(held)))
    return out
