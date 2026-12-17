"""Environment isolation for a data platform: config, schema parity, safe test data, access and leak checks.

Kestrel Freight runs dev, test and prod. Each is a separate SQLite database here, standing in for a separate
catalog or account. The lab resolves one config per environment, scans code for hard-coded environment names,
compares schemas across environments, builds test data from prod by subsetting customers (keeping every one of
their shipments) and masking personal data with a keyed hash, checks access grants against a policy, and scans
dev for values that match prod personal data. All data is generated.
"""
import hashlib
import hmac
import random
import re
import sqlite3

ENVS = ('dev', 'test', 'prod')
BASE = {'catalog': 'kestrel_{env}', 'workers': 1, 'alerts': 'data-dev@kestrel.example', 'schedule': 'paused'}
OVERLAY = {'test': {'workers': 2}, 'prod': {'workers': 6, 'alerts': 'data-oncall@kestrel.example', 'schedule': 'active'}}


def config(env):
    c = dict(BASE, **OVERLAY.get(env, {}))
    return {k: v.format(env=env) if isinstance(v, str) else v for k, v in c.items()}


CODE = {
    'models/fct_shipments.sql': "select * from {{ catalog }}.silver.shipments where status = 'DELIVERED'",
    'models/dim_customer.sql': "select * from kestrel_prod.silver.customers",
    'jobs/load.py': "TARGET = f'{cfg.catalog}.bronze.shipments'",
    'jobs/export.py': "s3_path = 's3://kestrel-prod-exports/daily/'",
}


def hardcoded(code=CODE):
    pat = re.compile(r'\b(?:kestrel[_-](?:dev|test|prod))\b')
    return [(f, m) for f, text in code.items() for m in pat.findall(text)]


SCHEMA = {
    'customers': 'customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, postcode TEXT',
    'shipments': 'shipment_id TEXT PRIMARY KEY, customer_id TEXT REFERENCES customers, weight_kg REAL, status TEXT',
}


def make_prod(path_or_mem=':memory:', seed=6):
    rng = random.Random(seed)
    db = sqlite3.connect(path_or_mem)
    for t, cols in SCHEMA.items():
        db.execute(f'create table {t} ({cols})')
    first = ['Ana', 'Ben', 'Chloe', 'Dev', 'Elif', 'Femi', 'Grace', 'Hugo']
    for i in range(400):
        n = f'{rng.choice(first)} {rng.choice(["Shah", "Novak", "Oduya", "Walsh", "Kaur"])}'
        db.execute('insert into customers values (?,?,?,?)',
                   (f'C{i:04d}', n, f'{n.lower().replace(" ", ".")}{i}@mail.example', f'AB{rng.randrange(1, 99)} {rng.randrange(1, 9)}XY'))
    for j in range(3000):
        db.execute('insert into shipments values (?,?,?,?)',
                   (f'S{j:05d}', f'C{rng.randrange(400):04d}', round(rng.lognormvariate(2.5, 1), 2),
                    rng.choices(['DELIVERED', 'IN_TRANSIT', 'RETURNED'], [85, 12, 3])[0]))
    db.commit()
    return db


def schema(db):
    out = {}
    for (t,) in db.execute("select name from sqlite_master where type = 'table'"):
        out[t] = [(r[1], r[2]) for r in db.execute(f'pragma table_info({t})')]
    return out


def parity(dbs):
    """Differences in tables and columns, using prod as the reference."""
    ref, diffs = schema(dbs['prod']), []
    for env, db in dbs.items():
        if env == 'prod':
            continue
        s = schema(db)
        for t in sorted(set(ref) | set(s)):
            a, b = dict(ref.get(t, [])), dict(s.get(t, []))
            for col in sorted(set(a) | set(b)):
                if col not in b:
                    diffs.append((env, t, col, 'missing (prod has it)'))
                elif col not in a:
                    diffs.append((env, t, col, 'extra (not in prod yet)'))
                elif a[col] != b[col]:
                    diffs.append((env, t, col, f'type {b[col]} vs prod {a[col]}'))
    return diffs


def mask(value, key):
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:12]


def build_test(prod, key=b'test-env-key', share=0.05, seed=1):
    """Subset customers, keep all their shipments, mask personal fields. Same input + key -> same output."""
    rng = random.Random(seed)
    test = sqlite3.connect(':memory:')
    for t, cols in SCHEMA.items():
        test.execute(f'create table {t} ({cols})')
    ids = [r[0] for r in prod.execute('select customer_id from customers order by customer_id')]
    keep = sorted(rng.sample(ids, max(1, int(len(ids) * share))))
    q = ','.join('?' * len(keep))
    for cid, name, email, postcode in prod.execute(f'select * from customers where customer_id in ({q})', keep):
        test.execute('insert into customers values (?,?,?,?)',
                     (cid, 'Customer ' + mask(name, key)[:6], mask(email, key) + '@masked.example', postcode.split()[0]))
    for row in prod.execute(f'select * from shipments where customer_id in ({q})', keep):
        test.execute('insert into shipments values (?,?,?,?)', row)
    test.commit()
    return test


def orphans(db):
    return db.execute('select count(*) from shipments s left join customers c using (customer_id) '
                      'where c.customer_id is null').fetchone()[0]


GRANTS = [   # principal, environment, privilege
    ('grp-data-engineers', 'dev', 'ALL'), ('grp-data-engineers', 'test', 'READ'),
    ('grp-data-engineers', 'prod', 'READ'),
    ('sp-ci-dev', 'dev', 'WRITE'), ('sp-ci-test', 'test', 'WRITE'), ('sp-ci-prod', 'prod', 'WRITE'),
    ('sp-ci-dev', 'prod', 'WRITE'),
    ('grp-analysts', 'prod', 'READ_GOLD'),
]


def access_violations(grants=GRANTS):
    out = []
    for who, env, priv in grants:
        if who.startswith('sp-ci-') and env != who.rsplit('-', 1)[1]:
            out.append((who, env, priv, 'CI identity can reach another environment'))
        if who == 'grp-data-engineers' and env == 'prod' and priv != 'READ_METADATA':
            out.append((who, env, priv, 'engineers read prod data directly; use masked test data or break-glass'))
    return out


def leak_scan(dev, prod, key=b'scan'):
    """Find dev values that exactly match prod emails, without moving prod values: compare keyed hashes."""
    prod_hashes = {mask(e, key) for (e,) in prod.execute('select email from customers')}
    hits = []
    for (t,) in dev.execute("select name from sqlite_master where type = 'table'"):
        cols = [r[1] for r in dev.execute(f'pragma table_info({t})')]
        for c in cols:
            n = sum(1 for (v,) in dev.execute(f'select {c} from {t}') if isinstance(v, str) and mask(v, key) in prod_hashes)
            if n:
                hits.append((t, c, n))
    return hits
