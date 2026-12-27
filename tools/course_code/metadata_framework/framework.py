"""Capstone 3 core: a metadata-driven ingestion engine on SQLite (standard library).

Each source is described by configuration: columns and types, key, load mode, watermark column,
quality rules and a schema-drift policy. One generic engine loads every source and writes an
audit row per run. Data is generated and fictional.
"""
import csv
import io
import random
import sqlite3

TYPES = {'int': int, 'float': float, 'text': str}
SQL_TYPES = {'int': 'INTEGER', 'float': 'REAL', 'text': 'TEXT'}

SOURCES = [
    dict(name='customers', columns={'customer_id': 'int', 'name': 'text', 'country': 'text', 'updated': 'text'},
         key='customer_id', mode='merge', watermark='updated', drift='allow_new',
         rules=[('not_null', 'name'), ('in_set', 'country', ['UK', 'DE', 'FR', 'IN', 'US'])]),
    dict(name='orders', columns={'order_id': 'int', 'customer_id': 'int', 'amount': 'float', 'order_date': 'text'},
         key='order_id', mode='incremental', watermark='order_date', drift='fail',
         rules=[('range', 'amount', 0.01, 50000), ('not_null', 'customer_id')]),
    dict(name='products', columns={'sku': 'text', 'title': 'text', 'price': 'float'},
         key='sku', mode='full', watermark=None, drift='allow_new',
         rules=[('range', 'price', 0.01, 10000)]),
    dict(name='payments', columns={'payment_id': 'int', 'order_id': 'int', 'method': 'text', 'paid_at': 'text'},
         key='payment_id', mode='incremental', watermark='paid_at', drift='fail',
         rules=[('in_set', 'method', ['card', 'bank', 'wallet'])]),
    dict(name='stores', columns={'store_id': 'int', 'city': 'text', 'opened': 'text'},
         key='store_id', mode='merge', watermark='opened', drift='allow_new',
         rules=[('not_null', 'city')]),
]


def to_csv(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def generate(seed=31):
    """Return {day: {source: csv_text}} for two days with updates, drift and bad rows."""
    rnd = random.Random(seed)
    countries = ['UK', 'DE', 'FR', 'IN', 'US']
    cust = [[i, f'Customer {i}', rnd.choice(countries), '2026-12-01'] for i in range(1, 201)]
    orders1 = [[i, rnd.randint(1, 200), round(rnd.uniform(5, 900), 2), f'2026-12-0{1 + i % 2}'] for i in range(1, 501)]
    orders1[17][2] = -40.0  # a negative amount
    prods = [[f'SKU{i:03d}', f'Product {i}', round(rnd.uniform(2, 300), 2)] for i in range(1, 81)]
    pays1 = [[i, i, rnd.choice(['card', 'bank', 'wallet']), f'2026-12-0{1 + i % 2}'] for i in range(1, 451)]
    pays1[9][2] = 'cheque'
    stores = [[i, rnd.choice(['Leeds', 'Lyon', 'Pune', 'Austin', 'Bonn']), '2026-11-01'] for i in range(1, 21)]
    day1 = {
        'customers': to_csv(['customer_id', 'name', 'country', 'updated'], cust),
        'orders': to_csv(['order_id', 'customer_id', 'amount', 'order_date'], orders1),
        'products': to_csv(['sku', 'title', 'price'], prods),
        'payments': to_csv(['payment_id', 'order_id', 'method', 'paid_at'], pays1),
        'stores': to_csv(['store_id', 'city', 'opened'], stores),
    }
    # day 2: 30 changed customers, 20 new, a new 'segment' column (allowed drift)
    cust2 = [[c[0], c[1], rnd.choice(countries), '2026-12-03', rnd.choice(['retail', 'business'])] for c in rnd.sample(cust, 30)]
    cust2 += [[i, f'Customer {i}', rnd.choice(countries), '2026-12-03', 'retail'] for i in range(201, 221)]
    cust2[5][1] = ''  # missing name
    # orders re-send the last day (overlap) plus a new day
    orders2 = [o for o in orders1 if o[3] == '2026-12-02'] + \
              [[i, rnd.randint(1, 220), round(rnd.uniform(5, 900), 2), '2026-12-03'] for i in range(501, 741)]
    # products: full refresh with 5 removed, 3 new and a new 'brand' column
    prods2 = [p + [rnd.choice(['Acme', 'Nord'])] for p in prods[5:]] + \
             [[f'SKU{i:03d}', f'Product {i}', round(rnd.uniform(2, 300), 2), 'Acme'] for i in range(81, 84)]
    # payments: a new 'currency' column arrives, but drift policy is 'fail'
    pays2 = [[i, i, rnd.choice(['card', 'bank']), '2026-12-03', 'GBP'] for i in range(451, 700)]
    day2 = {
        'customers': to_csv(['customer_id', 'name', 'country', 'updated', 'segment'], cust2),
        'orders': to_csv(['order_id', 'customer_id', 'amount', 'order_date'], orders2),
        'products': to_csv(['sku', 'title', 'price', 'brand'], prods2),
        'payments': to_csv(['payment_id', 'order_id', 'method', 'paid_at', 'currency'], pays2),
        'stores': to_csv(['store_id', 'city', 'opened'], [[21, 'Turin', '2026-12-03']]),
    }
    return {1: day1, 2: day2}


def setup(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS audit (run INTEGER, source TEXT, status TEXT, read INTEGER, '
                 'loaded INTEGER, quarantined INTEGER, rows_after INTEGER, watermark TEXT, note TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS quarantine (run INTEGER, source TEXT, row TEXT, reason TEXT)')


def ensure_table(conn, cfg, columns):
    cols = ', '.join(f'{c} {SQL_TYPES[t]}' for c, t in columns.items())
    conn.execute(f"CREATE TABLE IF NOT EXISTS {cfg['name']} ({cols}, PRIMARY KEY ({cfg['key']}))")
    existing = {r[1] for r in conn.execute(f"PRAGMA table_info({cfg['name']})")}
    for c, t in columns.items():
        if c not in existing:
            conn.execute(f"ALTER TABLE {cfg['name']} ADD COLUMN {c} {SQL_TYPES[t]}")


def check(rule, row):
    kind, col = rule[0], rule[1]
    v = row.get(col)
    if kind == 'not_null':
        return v not in (None, '')
    if kind == 'range':
        return v is not None and rule[2] <= v <= rule[3]
    if kind == 'in_set':
        return v in rule[2]
    raise ValueError(kind)


def last_watermark(conn, name):
    r = conn.execute("SELECT max(watermark) FROM audit WHERE source = ? AND status = 'ok'", (name,)).fetchone()
    return r[0]


def run_source(conn, run, cfg, text):
    reader = csv.DictReader(io.StringIO(text))
    header = reader.fieldnames
    columns = dict(cfg['columns'])
    extra = [h for h in header if h not in columns]
    missing = [c for c in columns if c not in header]
    note = ''
    if missing or (extra and cfg['drift'] == 'fail'):
        note = f"schema drift: +{','.join(extra) or '-'} -{','.join(missing) or '-'}; policy {cfg['drift']}"
        conn.execute('INSERT INTO audit VALUES (?,?,?,?,?,?,?,?,?)',
                     (run, cfg['name'], 'failed', 0, 0, 0, None, last_watermark(conn, cfg['name']), note))
        return
    for h in extra:
        columns[h] = 'text'
        note = f'added column {h}'
    ensure_table(conn, cfg, columns)
    good, bad, read = [], 0, 0
    wm_prev = last_watermark(conn, cfg['name'])
    for raw in reader:
        read += 1
        try:
            row = {c: (TYPES[t](raw[c]) if raw[c] != '' else None) for c, t in columns.items()}
        except ValueError:
            row = None
        failed = ['type'] if row is None else [r[0] + ':' + r[1] for r in cfg['rules'] if not check(r, row)]
        if failed:
            bad += 1
            conn.execute('INSERT INTO quarantine VALUES (?,?,?,?)', (run, cfg['name'], str(raw), ','.join(failed)))
            continue
        good.append(row)
    if cfg['mode'] == 'incremental' and wm_prev is not None:
        # keep rows at or after the last watermark; the key makes the overlap safe
        good = [r for r in good if r[cfg['watermark']] >= wm_prev]
    cols = list(columns)
    placeholders = ','.join('?' for _ in cols)
    if cfg['mode'] == 'full':
        conn.execute(f"DELETE FROM {cfg['name']}")
    # every mode writes by key, so re-sent rows replace instead of duplicating
    conn.executemany(f"INSERT OR REPLACE INTO {cfg['name']} ({','.join(cols)}) VALUES ({placeholders})",
                     [[r[c] for c in cols] for r in good])
    wm = max((r[cfg['watermark']] for r in good), default=wm_prev) if cfg['watermark'] else None
    after = conn.execute(f"SELECT count(*) FROM {cfg['name']}").fetchone()[0]
    conn.execute('INSERT INTO audit VALUES (?,?,?,?,?,?,?,?,?)',
                 (run, cfg['name'], 'ok', read, len(good), bad, after, wm, note))


def run_all(conn, run, data, sources=SOURCES):
    for cfg in sources:
        if cfg['name'] in data:
            run_source(conn, run, cfg, data[cfg['name']])
    conn.commit()
