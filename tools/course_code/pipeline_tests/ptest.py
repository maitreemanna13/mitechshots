"""Testing a data pipeline at every layer: unit, golden file, data tests, contracts, properties, mutation.

Standard library only (csv, json, sqlite3, random). Kestrel Freight is fictional; all data is generated.
"""
import csv
import io
import json
import random
import sqlite3
import types
from datetime import date, timedelta
from pathlib import Path

import transforms

HERE = Path(__file__).parent
FIXTURE = HERE / 'fixtures' / 'shipments.csv'
GOLDEN = HERE / 'fixtures' / 'golden_daily_sla.json'


# ---------- 1. unit tests: small, fast, about one function each ----------
def _raw(**kw):
    row = {'shipment_id': 'S1', 'customer_id': 'C1', 'status': 'DELIVERED', 'weight': '1', 'unit': 'kg',
           'shipped': '2026-11-01', 'delivered': '2026-11-02'}
    row.update(kw)
    return row


def t_to_kg_basic(m):
    assert m.to_kg(10, 'lb') == 4.536 and m.to_kg(5, 'kg') == 5.0


def t_normalise_status(m):
    assert m.normalise(_raw(status=' delivered '))['status'] == 'DELIVERED'


def t_daily_sla(m):
    rows = [m.normalise(_raw(shipment_id=i, shipped=s, status=st)) for i, s, st in
            [('a', '2026-11-01', 'DELIVERED'), ('b', '2026-10-31', 'DELIVERED'),
             ('c', '2026-10-28', 'DELIVERED'), ('d', '2026-11-01', 'RETURNED')]]
    assert m.daily_sla(rows) == {'2026-11-02': (3, 2, 0.667)}


def t_on_time_boundary(m):          # edge case: exactly on the SLA is on time
    assert m.on_time(m.normalise(_raw(shipped='2026-10-30')), 3) is True


def t_to_kg_heavy(m):               # edge case: big weights expose the conversion factor
    assert m.to_kg(1000, 'lb') == 453.592


UNIT = [t_to_kg_basic, t_normalise_status, t_daily_sla]
EDGE = [t_on_time_boundary, t_to_kg_heavy]


def run_suite(tests, module=transforms):
    failed = []
    for t in tests:
        try:
            t(module)
        except Exception:                      # an assertion or a crash both count as failing
            failed.append(t.__name__)
    return failed


# ---------- 2. golden-file (snapshot) test on a fixture ----------
def read_csv(text):
    return list(csv.DictReader(io.StringIO(text)))


def run_pipeline(csv_text, module=transforms):
    return module.daily_sla([module.normalise(r) for r in read_csv(csv_text)])


def golden_check(module=transforms, csv_text=None, golden=None):
    csv_text = csv_text if csv_text is not None else FIXTURE.read_text()
    got = {d: list(v) for d, v in run_pipeline(csv_text, module).items()}
    want = json.loads((golden or GOLDEN).read_text())
    diff = {d: (want.get(d), got.get(d)) for d in sorted(set(got) | set(want)) if want.get(d) != got.get(d)}
    return got, diff


# ---------- 3. data tests on the output (like dbt tests) ----------
def load(rows, customers):
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE customers (customer_id TEXT)')
    db.executemany('INSERT INTO customers VALUES (?)', [(c,) for c in customers])
    db.execute('CREATE TABLE shipments (shipment_id TEXT, customer_id TEXT, status TEXT, weight_kg REAL, '
               'shipped TEXT, delivered TEXT)')
    db.executemany('INSERT INTO shipments VALUES (?,?,?,?,?,?)',
                   [(r['shipment_id'] or None, r['customer_id'], r['status'], r['weight_kg'], r['shipped'].isoformat(),
                     r['delivered'].isoformat() if r['delivered'] else None) for r in rows])
    return db


DATA_TESTS = {
    'not_null(shipment_id)': 'SELECT COUNT(*) FROM shipments WHERE shipment_id IS NULL',
    'unique(shipment_id)': 'SELECT COUNT(*) FROM (SELECT shipment_id FROM shipments GROUP BY 1 HAVING COUNT(*) > 1)',
    'accepted_values(status)': "SELECT COUNT(*) FROM shipments WHERE status NOT IN ({})".format(
        ','.join("'%s'" % s for s in sorted(transforms.STATUSES))),
    'relationships(customer_id)': 'SELECT COUNT(*) FROM shipments s LEFT JOIN customers c USING (customer_id) '
                                  'WHERE c.customer_id IS NULL',
    'delivered_after_shipped': 'SELECT COUNT(*) FROM shipments WHERE delivered < shipped',
    'weight_positive': 'SELECT COUNT(*) FROM shipments WHERE weight_kg <= 0',
}


def data_tests(db):
    return {name: db.execute(sql).fetchone()[0] for name, sql in DATA_TESTS.items()}


def bad_batch():
    text = FIXTURE.read_text() + ('S003,C01,DELIVERED,4,kg,2026-10-30,2026-11-04\n'
                                  'S009,C09,DELIVERD,6,kg,2026-11-02,2026-11-03\n'
                                  'S010,C02,DELIVERED,9,kg,2026-11-06,2026-11-05\n')
    return text


# ---------- 4. contract test: does the producer still send what we read? ----------
CONTRACT = {'shipment_id': 'str', 'customer_id': 'str', 'status': 'str', 'weight': 'number', 'unit': 'str',
            'shipped': 'date', 'delivered': 'date?'}


def _kind(v):
    if v == '':
        return 'empty'
    try:
        float(v)
        return 'number'
    except ValueError:
        pass
    try:
        date.fromisoformat(v)
        return 'date'
    except ValueError:
        return 'str'


def check_contract(sample_csv, contract=CONTRACT):
    rows = read_csv(sample_csv)
    cols = list(rows[0])
    breaking, additive = [], [c for c in cols if c not in contract]
    for col, typ in contract.items():
        if col not in cols:
            breaking.append('missing column %s' % col)
            continue
        want = typ.rstrip('?')
        allowed = {want, 'empty'} if typ.endswith('?') else {want}
        if want == 'str':
            allowed |= {'number', 'date'}             # ids like 123 are still valid strings
        bad = [r[col] for r in rows if _kind(r[col]) not in allowed]
        if bad:
            breaking.append('%s expected %s, got %r' % (col, typ, bad[0]))
    return breaking, additive


# ---------- 5. property-based tests: invariants on generated data ----------
def generate(n, seed=7):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        shipped = date(2026, 11, 1) + timedelta(days=rng.randrange(20))
        status = rng.choice(sorted(transforms.STATUSES))
        delivered = shipped + timedelta(days=rng.randrange(8)) if status in ('DELIVERED', 'RETURNED') else None
        rows.append({'shipment_id': 'G%05d' % i, 'customer_id': 'C%03d' % rng.randrange(50),
                     'status': rng.choice([status, status.lower(), ' %s ' % status]),
                     'weight': str(round(rng.uniform(0.1, 900), 2)), 'unit': rng.choice(['kg', 'lb', 'LB']),
                     'shipped': shipped.isoformat(), 'delivered': delivered.isoformat() if delivered else ''})
    return rows


def properties(raw_rows, module=transforms, seed=3):
    rows = [module.normalise(r) for r in raw_rows]
    out = module.daily_sla(rows)
    shuffled = rows[:]
    random.Random(seed).shuffle(shuffled)
    delivered = sum(r['status'] == 'DELIVERED' for r in rows)
    return {
        'counts add up to delivered shipments': sum(n for n, _, _ in out.values()) == delivered,
        'on-time never exceeds count': all(0 <= ok <= n for n, ok, _ in out.values()),
        'rate between 0 and 1': all(0 <= rate <= 1 for _, _, rate in out.values()),
        'weights non-negative': all(r['weight_kg'] >= 0 for r in rows),
        'order does not matter': module.daily_sla(shuffled) == out,
    }


# ---------- 6. mutation testing: do the tests notice when the code is wrong? ----------
MUTANTS = [
    ('boundary <= to <', 'd <= sla_days', 'd < sla_days'),
    ('conversion factor', 'LB_TO_KG = 0.45359237', 'LB_TO_KG = 0.4536'),
    ('unit check', "if unit == 'lb'", "if unit == 'kg'"),
    ('drop upper()', ".strip().upper()", ".strip()"),
    ('drop status filter', "if s['status'] != 'DELIVERED':", "if False:"),
    ('rate rounding', 'round(ok / n, 3)', 'round(ok / n, 1)'),
]


def mutant(old, new):
    src = Path(transforms.__file__).read_text()
    assert src.count(old) == 1, old
    mod = types.ModuleType('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def mutation_score(tests):
    killed = {}
    for name, old, new in MUTANTS:
        killed[name] = bool(run_suite(tests, mutant(old, new)))
    return killed
