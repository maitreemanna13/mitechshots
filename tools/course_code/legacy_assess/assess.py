"""Assessing a legacy data platform from its own metadata: inventory, usage, SQL features and effort.

The legacy estate is generated (deterministic) to look like an on-premises warehouse with an ETL tool: tables with
sizes and last-read dates, and ETL scripts in an Oracle-like SQL dialect. Effort weights are this course's
assumptions; calibrate them with a pilot.
"""
import re


# Dialect features that need work when moving to Spark SQL or Databricks SQL, with an effort weight (hours per use).
FEATURES = {
    'CONNECT BY': (r'\bCONNECT\s+BY\b', 6, 'hierarchical query: rewrite as recursive CTE or iterative joins'),
    'ROWNUM': (r'\bROWNUM\b', 1, 'use ROW_NUMBER() or LIMIT'),
    'DECODE': (r'\bDECODE\s*\(', 0.5, 'use CASE'),
    'NVL': (r'\bNVL\s*\(', 0.1, 'use COALESCE'),
    'MERGE': (r'\bMERGE\s+INTO\b', 2, 'Delta MERGE works; check matching rules and duplicates'),
    '(+) outer join': (r'\(\+\)', 1, 'rewrite as ANSI LEFT/RIGHT JOIN'),
    'cursor loop': (r'\bFOR\s+\w+\s+IN\s*\(|\bOPEN\s+\w+\s+FOR\b|\bFETCH\b', 8, 'row-by-row logic: redesign set-based'),
    'dynamic SQL': (r'\bEXECUTE\s+IMMEDIATE\b', 5, 'generate SQL in Python or parameterise'),
    'SYSDATE': (r'\bSYSDATE\b', 0.2, 'use current_timestamp(); check time zone'),
}

SCHEMAS = ['claims', 'policy', 'finance', 'marketing', 'staging']


def lcg(seed):
    while True:
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        yield seed


def estate(n_tables=120, n_scripts=60, seed=7):
    r = lcg(seed)
    tables = []
    for i in range(n_tables):
        schema = SCHEMAS[next(r) % len(SCHEMAS)]
        gb = round((next(r) % 4000) / 10 * (10 if next(r) % 9 == 0 else 1), 1)
        days_since_read = [3, 10, 40, 200, 900][next(r) % 5]
        tables.append({'name': f'{schema}.t{i:03d}', 'schema': schema, 'gb': gb, 'days_since_read': days_since_read,
                       'rows_m': round(gb * 3.1, 1)})
    snippets = [
        'SELECT NVL(a.amount, 0) FROM {t} a',
        'SELECT DECODE(status, \'O\', \'open\', \'closed\') FROM {t}',
        'SELECT * FROM {t} WHERE ROWNUM <= 100',
        'SELECT a.id FROM {t} a, {u} b WHERE a.id = b.id(+)',
        'MERGE INTO {t} t USING {u} s ON (t.id = s.id) WHEN MATCHED THEN UPDATE SET t.v = s.v',
        'SELECT id FROM {t} START WITH parent IS NULL CONNECT BY PRIOR id = parent',
        'FOR r IN (SELECT * FROM {t}) LOOP UPDATE {u} SET v = r.v WHERE id = r.id; END LOOP',
        'EXECUTE IMMEDIATE \'TRUNCATE TABLE \' || v_table',
        'INSERT INTO {t} SELECT id, SYSDATE FROM {u}',
        'INSERT INTO {t} SELECT id, amount FROM {u} WHERE amount > 0',
    ]
    scripts = []
    for j in range(n_scripts):
        reads = sorted({tables[next(r) % n_tables]['name'] for _ in range(1 + next(r) % 3)})
        target = tables[next(r) % n_tables]['name']
        body = ';\n'.join(snippets[next(r) % len(snippets)].format(t=target, u=reads[0])
                          for _ in range(1 + next(r) % 4))
        runs_per_month = [0, 1, 30, 720][next(r) % 4]
        scripts.append({'name': f'etl_{j:03d}', 'sql': body, 'reads': reads, 'writes': target,
                        'runs_per_month': runs_per_month})
    return tables, scripts


def features(sql):
    found = {}
    for name, (pattern, _, _) in FEATURES.items():
        n = len(re.findall(pattern, sql, flags=re.IGNORECASE))
        if n:
            found[name] = n
    return found


def script_effort(script, base_hours=2.0):
    return base_hours + sum(FEATURES[f][1] * n for f, n in features(script['sql']).items())


def classify_table(t, cold_days=180):
    if t['days_since_read'] >= cold_days:
        return 'candidate to retire or archive'
    return 'migrate'


def summary(tables, scripts):
    total_gb = sum(t['gb'] for t in tables)
    cold = [t for t in tables if classify_table(t) != 'migrate']
    cold_gb = sum(t['gb'] for t in cold)
    unused_scripts = [s for s in scripts if s['runs_per_month'] == 0]
    feat = {}
    for s in scripts:
        for f, n in features(s['sql']).items():
            feat[f] = feat.get(f, 0) + n
    live = [s for s in scripts if s['runs_per_month'] > 0]
    effort = sum(script_effort(s) for s in live)
    effort_all = sum(script_effort(s) for s in scripts)
    return {'tables': len(tables), 'total_gb': total_gb, 'cold_tables': len(cold), 'cold_gb': cold_gb,
            'scripts': len(scripts), 'unused_scripts': len(unused_scripts), 'features': feat,
            'effort_live': effort, 'effort_all': effort_all}


def by_schema(tables):
    out = {}
    for t in tables:
        s = out.setdefault(t['schema'], {'tables': 0, 'gb': 0.0, 'hot_gb': 0.0})
        s['tables'] += 1
        s['gb'] += t['gb']
        if t['days_since_read'] <= 10:
            s['hot_gb'] += t['gb']
    return out
