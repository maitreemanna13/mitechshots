import sqlite3
from data import BROKERS, BROKERS_HEADER, CLAIMS, CLAIMS_HEADER, DAYS, MAPPINGS, REGISTERED
from mapping import compile_select, decide, drift

con = sqlite3.connect(':memory:')
for name, header, rows in (('raw_claims', CLAIMS_HEADER, CLAIMS), ('raw_brokers', BROKERS_HEADER, BROKERS)):
    con.execute(f'CREATE TABLE {name} (' + ', '.join(f'"{c}" TEXT' for c in header) + ')')
    con.executemany(f'INSERT INTO {name} VALUES ({", ".join("?" * len(header))})', rows)

print('== 1. One function, two datasets, no new code ==')
for ds in ('claims', 'brokers'):
    sql = compile_select('raw_' + ds, ds, MAPPINGS[ds])
    print(sql)
    con.execute(sql)
    for row in con.execute(f'SELECT * FROM {ds}'):
        print('  ', row)

print('\n== 2. Metadata cannot smuggle in SQL ==')
bad = [
    [{'target': 'x', 'source': ['amount_pence); DROP TABLE claims; --'], 'type': 'text'}],
    [{'target': 'x', 'source': ['status'], 'func': 'eval', 'type': 'text'}],
]
for cols in bad:
    try:
        compile_select('raw_claims', 'oops', cols)
    except ValueError as e:
        print('refused:', e)
print('tables still present:', [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")])

print('\n== 3. Schema drift under three policies ==')
print(f"{'file':<28}{'evolve':<8}{'ignore':<8}{'fail':<8}reasons (evolve)")
for label, header, rows in DAYS:
    found = drift(REGISTERED, header, rows)
    res = {p: decide(p, found, REGISTERED) for p in ('evolve', 'ignore', 'fail')}
    print(f"{label:<28}{res['evolve'][0]:<8}{res['ignore'][0]:<8}{res['fail'][0]:<8}{'; '.join(res['evolve'][1]) or '-'}")
