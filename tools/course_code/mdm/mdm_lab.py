"""Master data, reference data and semantic layer lab: rule-based matching into golden records with
survivorship and a crosswalk, reference code mapping with unmapped-code detection, and a tiny semantic
layer that compiles metric definitions to SQL and feeds a reconciled data mart.

Standard library only. All people, emails and postcodes are invented.
Run:  python mdm_lab.py
"""
import re
import sqlite3

# ===================================================================== source records
# (source, source_id, name, dob, postcode, email, updated, country_code)
SOURCE_RECORDS = [
    ('core', 'K1', 'Asha Rao', '1990-04-12', 'LS1 4AB', 'asha@example.com', '2026-01-10', 'GB'),
    ('core', 'K2', 'Ben Hale', '1985-09-30', 'YO1 7HH', None, '2026-01-05', 'GB'),
    ('core', 'K3', 'Chen Li', '1992-02-02', 'HU1 1AA', 'chen@example.com', '2026-01-08', 'IE'),
    ('crm', 'R10', 'ASHA  RAO', '1990-04-12', 'ls14ab', 'Asha@Example.com', '2026-02-01', 'UK'),
    ('crm', 'R11', 'Ben Hale', '1985-09-30', 'YO1 7HH', 'ben.hale@example.com', '2026-02-03', 'UK'),
    # A different person with the same name: a name-only rule would merge him with K2 and R11.
    ('crm', 'R12', 'Ben Hale', '1979-06-01', 'M1 1AE', 'bhale@example.com', '2026-01-20', 'UK'),
    ('web', 'W7', 'asha rao', None, None, 'asha@example.com', '2026-03-01', 'GBR'),
    ('web', 'W8', 'Dana Kerr', None, None, 'dana@example.com', '2026-02-15', 'XX'),
]

SOURCE_PRIORITY = {'core': 1, 'crm': 2, 'web': 3}     # lower is more trusted

# ===================================================================== reference data
REF_COUNTRY = [('GB', 'United Kingdom'), ('IE', 'Ireland')]
# Each source's code set mapped to the enterprise code set (ISO 3166-1 alpha-2).
COUNTRY_MAP = [('core', 'GB', 'GB'), ('core', 'IE', 'IE'), ('crm', 'UK', 'GB'), ('web', 'GBR', 'GB')]

# ===================================================================== transactions (by source id)
TRANSACTIONS = [('T1', 'K1', 100), ('T2', 'R10', 50), ('T3', 'W7', 30), ('T4', 'K2', 70),
                ('T5', 'R12', 20), ('T6', 'K3', 40), ('T7', 'W8', 10)]


def norm_name(s):
    return re.sub(r'\s+', ' ', s.strip().lower()) if s else None


def norm_postcode(s):
    return re.sub(r'\s+', '', s.upper()) if s else None


def norm_email(s):
    return s.strip().lower() if s else None


DDL = '''
CREATE TABLE src_customer (source TEXT, source_id TEXT PRIMARY KEY, name TEXT, dob TEXT, postcode TEXT,
                           email TEXT, updated TEXT, country_code TEXT,
                           n_name TEXT, n_postcode TEXT, n_email TEXT);
CREATE TABLE ref_country (code TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE map_country (source TEXT, source_code TEXT, code TEXT REFERENCES ref_country(code),
                          PRIMARY KEY (source, source_code));
CREATE TABLE match_pair (a TEXT, b TEXT, rule TEXT);
CREATE TABLE xwalk (source_id TEXT PRIMARY KEY, master_id TEXT NOT NULL);
CREATE TABLE golden_customer (master_id TEXT PRIMARY KEY, name TEXT, dob TEXT, postcode TEXT, email TEXT,
                              country TEXT, source_count INTEGER);
CREATE TABLE fact_txn (txn_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, amount INTEGER NOT NULL);
'''

# Matching rules: each returns candidate pairs of source records that refer to the same customer.
MATCH_RULES = {
    'email': '''
SELECT a.source_id, b.source_id FROM src_customer a JOIN src_customer b
  ON a.source_id < b.source_id AND a.n_email = b.n_email''',
    'name+dob+postcode': '''
SELECT a.source_id, b.source_id FROM src_customer a JOIN src_customer b
  ON a.source_id < b.source_id AND a.n_name = b.n_name AND a.dob = b.dob AND a.n_postcode = b.n_postcode''',
}
# Shown only to demonstrate a false merge.
NAME_ONLY_RULE = '''
SELECT a.source_id, b.source_id FROM src_customer a JOIN src_customer b
  ON a.source_id < b.source_id AND a.n_name = b.n_name'''

# Survivorship: for each golden attribute, which source record wins.
#   name, dob, postcode: most trusted source with a value
#   email: most recently updated record with a value
#   country: mapped code from the most trusted source whose code maps
SURVIVE = '''
INSERT INTO golden_customer
SELECT x.master_id,
  (SELECT s.name FROM src_customer s JOIN xwalk y USING (source_id) WHERE y.master_id = x.master_id
     AND s.name IS NOT NULL ORDER BY CASE s.source WHEN 'core' THEN 1 WHEN 'crm' THEN 2 ELSE 3 END LIMIT 1),
  (SELECT s.dob FROM src_customer s JOIN xwalk y USING (source_id) WHERE y.master_id = x.master_id
     AND s.dob IS NOT NULL ORDER BY CASE s.source WHEN 'core' THEN 1 WHEN 'crm' THEN 2 ELSE 3 END LIMIT 1),
  (SELECT s.postcode FROM src_customer s JOIN xwalk y USING (source_id) WHERE y.master_id = x.master_id
     AND s.postcode IS NOT NULL ORDER BY CASE s.source WHEN 'core' THEN 1 WHEN 'crm' THEN 2 ELSE 3 END LIMIT 1),
  (SELECT s.n_email FROM src_customer s JOIN xwalk y USING (source_id) WHERE y.master_id = x.master_id
     AND s.n_email IS NOT NULL ORDER BY s.updated DESC LIMIT 1),
  (SELECT m.code FROM src_customer s JOIN xwalk y USING (source_id)
     JOIN map_country m ON m.source = s.source AND m.source_code = s.country_code
   WHERE y.master_id = x.master_id ORDER BY CASE s.source WHEN 'core' THEN 1 WHEN 'crm' THEN 2 ELSE 3 END LIMIT 1),
  COUNT(*)
FROM xwalk x GROUP BY x.master_id'''

UNMAPPED_CODES = '''
SELECT s.source, s.country_code, COUNT(*) AS records
FROM src_customer s
LEFT JOIN map_country m ON m.source = s.source AND m.source_code = s.country_code
WHERE m.code IS NULL
GROUP BY s.source, s.country_code ORDER BY 1, 2'''


def clusters(pairs, ids):
    """Union-find over matched pairs; returns {source_id: master_id}. Master ids are M1.. in order of the
    smallest source id in each cluster, so the result is deterministic."""
    parent = {i: i for i in ids}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    roots = sorted({find(i) for i in ids})
    names = {r: f'M{n}' for n, r in enumerate(roots, 1)}
    return {i: names[find(i)] for i in ids}


def load_sources(con):
    con.executemany('INSERT INTO src_customer VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                    [r + (norm_name(r[2]), norm_postcode(r[4]), norm_email(r[5])) for r in SOURCE_RECORDS])
    con.executemany('INSERT INTO ref_country VALUES (?,?)', REF_COUNTRY)
    con.executemany('INSERT INTO map_country VALUES (?,?,?)', COUNTRY_MAP)
    con.executemany('INSERT INTO fact_txn VALUES (?,?,?)', TRANSACTIONS)


def match(con, rules=None):
    con.execute('DELETE FROM match_pair')
    for name, sql in (rules or MATCH_RULES).items():
        con.executemany('INSERT INTO match_pair VALUES (?,?,?)', [(a, b, name) for a, b in con.execute(sql)])
    ids = [r[0] for r in con.execute('SELECT source_id FROM src_customer ORDER BY source_id')]
    pairs = con.execute('SELECT a, b FROM match_pair').fetchall()
    return clusters(pairs, ids)


def master(con):
    con.execute('DELETE FROM xwalk')
    con.execute('DELETE FROM golden_customer')
    con.executemany('INSERT INTO xwalk VALUES (?,?)', sorted(match(con).items()))
    con.execute(SURVIVE)
    con.commit()


# ===================================================================== semantic layer
# A metric is defined once: its expression, the model it reads and the dimensions it may be sliced by.
SEMANTIC_MODEL = {
    'model': '''mart_sales''',
    'dimensions': {'country': "COALESCE(country, '(unmapped)')", 'customer': 'master_id'},
    'metrics': {
        'revenue': {'expr': 'SUM(amount)', 'description': 'Sum of transaction amounts.'},
        'customers': {'expr': 'COUNT(DISTINCT master_id)', 'description': 'Distinct mastered customers with a '
                                                                          'transaction.'},
        'revenue_per_customer': {'expr': 'ROUND(1.0 * SUM(amount) / COUNT(DISTINCT master_id), 2)',
                                 'description': 'Revenue divided by customers, computed at the query grain.'},
    },
}

MART_VIEW = '''
CREATE VIEW mart_sales AS
SELECT f.txn_id, f.amount, x.master_id, g.country
FROM fact_txn f
JOIN xwalk x ON x.source_id = f.source_id
JOIN golden_customer g ON g.master_id = x.master_id'''


class SemanticError(ValueError):
    pass


def compile_query(metrics, dimensions=()):
    """Compile metric names and dimension names to one SQL statement, rejecting anything undefined."""
    m = SEMANTIC_MODEL
    for name in metrics:
        if name not in m['metrics']:
            raise SemanticError(f'unknown metric: {name}')
    for name in dimensions:
        if name not in m['dimensions']:
            raise SemanticError(f'unknown dimension: {name}')
    select = [f"{m['dimensions'][d]} AS {d}" for d in dimensions]
    select += [f"{m['metrics'][x]['expr']} AS {x}" for x in metrics]
    sql = f"SELECT {', '.join(select)} FROM {m['model']}"
    if dimensions:
        cols = ', '.join(str(i) for i in range(1, len(dimensions) + 1))
        sql += f' GROUP BY {cols} ORDER BY {cols}'
    return sql


# Two hand-written "active customers" queries, as two teams might write them without a semantic layer.
TEAM_A_CUSTOMERS = 'SELECT COUNT(DISTINCT source_id) FROM fact_txn'
TEAM_B_CUSTOMERS = 'SELECT COUNT(DISTINCT x.master_id) FROM fact_txn f JOIN xwalk x USING (source_id)'


def build():
    con = sqlite3.connect(':memory:')
    con.executescript(DDL)
    load_sources(con)
    master(con)
    con.executescript(MART_VIEW)
    # A materialised departmental mart, generated from the semantic layer rather than hand-written.
    con.execute('CREATE TABLE mart_country_sales AS ' + compile_query(['revenue', 'customers'], ['country']))
    con.commit()
    return con


def reconcile(con):
    """Mart total must equal the metric total and the fact total."""
    mart = con.execute('SELECT SUM(revenue) FROM mart_country_sales').fetchone()[0]
    metric = con.execute(compile_query(['revenue'])).fetchone()[0]
    fact = con.execute('SELECT SUM(amount) FROM fact_txn').fetchone()[0]
    return mart, metric, fact


CHECKS = {
    'source records not in crosswalk': '''SELECT COUNT(*) FROM src_customer s
                                          WHERE NOT EXISTS (SELECT 1 FROM xwalk x WHERE x.source_id = s.source_id)''',
    'facts without a master': '''SELECT COUNT(*) FROM fact_txn f
                                 WHERE NOT EXISTS (SELECT 1 FROM xwalk x WHERE x.source_id = f.source_id)''',
    'golden records with conflicting dob': '''SELECT COUNT(*) FROM (SELECT x.master_id FROM xwalk x
                                 JOIN src_customer s USING (source_id) WHERE s.dob IS NOT NULL
                                 GROUP BY x.master_id HAVING COUNT(DISTINCT s.dob) > 1)''',
    'mapped codes not in reference': '''SELECT COUNT(*) FROM map_country m
                                        WHERE NOT EXISTS (SELECT 1 FROM ref_country r WHERE r.code = m.code)''',
}


def run_checks(con):
    return {n: con.execute(s).fetchone()[0] for n, s in CHECKS.items()}


def table(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = [['' if v is None else str(v) for v in r] for r in cur.fetchall()]
    widths = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    out = ['  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip(), '  '.join('-' * w for w in widths)]
    out += ['  '.join(v.ljust(w) for v, w in zip(r, widths)).rstrip() for r in rows]
    return '\n'.join(out)


def main():
    con = build()
    print('1. Matched pairs by rule')
    print(table(con, 'SELECT a, b, rule FROM match_pair ORDER BY a, b, rule'))

    print('\n2. Crosswalk: 8 source records ->', con.execute('SELECT COUNT(DISTINCT master_id) FROM xwalk').fetchone()[0],
          'masters')
    print(table(con, 'SELECT master_id, group_concat(source_id, \' \') AS source_ids FROM '
                     '(SELECT * FROM xwalk ORDER BY source_id) GROUP BY master_id ORDER BY master_id'))

    naive = match(con, {'name only': NAME_ONLY_RULE})
    print('\n   A name-only rule would give', len(set(naive.values())), 'masters and merge',
          sorted(k for k, v in naive.items() if v == naive['K2']), '(two different people)')

    print('\n3. Golden records after survivorship')
    print(table(con, 'SELECT * FROM golden_customer ORDER BY master_id'))

    print('\n4. Reference data: source codes with no mapping')
    print(table(con, UNMAPPED_CODES))

    print('\n5. Two teams, one question ("how many customers bought?")')
    print('   team A (distinct source ids):', con.execute(TEAM_A_CUSTOMERS).fetchone()[0])
    print('   team B (distinct masters):   ', con.execute(TEAM_B_CUSTOMERS).fetchone()[0])
    print('   semantic layer "customers":  ', con.execute(compile_query(['customers'])).fetchone()[0])

    print('\n6. Semantic layer query: revenue, customers, revenue_per_customer by country')
    sql = compile_query(['revenue', 'customers', 'revenue_per_customer'], ['country'])
    print('   ' + sql)
    print(table(con, sql))
    try:
        compile_query(['revenue'], ['segment'])
    except SemanticError as e:
        print('   rejected:', e)

    print('\n7. Mart reconciliation (mart, metric, fact):', reconcile(con))
    print('8. Checks (all 0):', run_checks(con))


if __name__ == '__main__':
    main()
