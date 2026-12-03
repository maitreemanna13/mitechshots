"""Run every example in qbank_sql.py and save the real output to qbank_sql_out.json.

Needs DuckDB (pip install duckdb). The site build reads only the JSON, so it does not need DuckDB.
Usage: python run_qbank.py
"""
import datetime, decimal, json, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qbank_sql import QUESTIONS

def fmt(v):
    if v is None:
        return 'NULL'
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d %H:%M') if (v.second, v.microsecond) == (0, 0) else str(v)
    if isinstance(v, (datetime.date, datetime.time)):
        return str(v)
    if isinstance(v, float):
        return f'{v:,.2f}' if abs(v) >= 1000 else ('%g' % v)
    if isinstance(v, decimal.Decimal):
        return format(v.normalize(), 'f') if v == v.to_integral() else str(v)
    if isinstance(v, int):
        return f'{v:,}' if abs(v) >= 10000 else str(v)
    return str(v)

def run_duckdb(q):
    import duckdb
    con = duckdb.connect()
    con.execute(q['setup'])
    out = []
    for ex in q['examples']:
        try:
            cur = con.execute(ex['sql'])
            cols = [d[0] for d in cur.description]
            out.append({'cols': cols, 'rows': [[fmt(v) for v in r] for r in cur.fetchall()]})
            assert not ex.get('error'), f"{q['slug']}: expected an error"
        except Exception as e:  # noqa: BLE001 - we want the engine's message
            if not ex.get('error'):
                raise
            msg = str(e).split('\n')[0]
            out.append({'error': msg})
    return out

def run_sqlite(q):
    con = sqlite3.connect(':memory:')
    con.executescript(q['setup'])
    out = []
    for ex in q['examples']:
        rows = con.execute(ex['sql']).fetchall()
        if ex.get('plan'):
            out.append({'plan': '\n'.join(r[-1] for r in rows)})
        else:
            out.append({'cols': [], 'rows': [[fmt(v) for v in r] for r in rows]})
    return out

results = {}
for q in QUESTIONS:
    results[q['slug']] = run_sqlite(q) if q.get('engine') == 'sqlite' else run_duckdb(q)

# sanity checks on the claims the text makes about the output
def col(slug, ex, name):
    r = results[slug][ex]
    i = r['cols'].index(name)
    return [row[i] for row in r['rows']]

assert col('row-number-vs-rank-vs-dense-rank', 0, 'rnk') == ['1', '2', '2', '4', '1', '2']
assert col('row-number-vs-rank-vs-dense-rank', 0, 'dense_rnk') == ['1', '2', '2', '3', '1', '2']
assert len(set(col('last-value-window-frame-trap', 0, 'last_full_frame')[:4])) == 1
assert results['filter-on-window-function'][0].get('error')
assert results['join-fan-out-double-counting'][0]['rows'] == [['1,900', '7', '1,000']] or \
       results['join-fan-out-double-counting'][0]['rows'] == [['1900', '7', '1000']]
assert results['join-fan-out-double-counting'][1]['rows'][0] == ['400', '4', '400']
assert results['top-n-per-group-with-ties'][0]['rows'] == [['Books', '3', '4', '5'], ['Games', '3', '3', '3']]
assert [r[1] for r in results['not-in-with-null'][0]['rows']] == ['0', '2', '2']
assert 'SCAN' in results['sargable-predicates-and-indexes'][0]['plan']
assert 'USING' in results['sargable-predicates-and-indexes'][1]['plan']
streaks = results['gaps-and-islands-consecutive-days'][1]['rows']
assert [r[0] for r in streaks] == ['1', '3'], streaks
assert col('remove-duplicates-keep-latest', 0, 'email')[1] == 'ben@new.com'
assert col('nth-highest-distinct-salary', 0, 'second_highest') == ['110']
assert col('nth-highest-distinct-salary', 0, 'third_highest') == ['95']
assert col('nth-highest-distinct-salary', 0, 'tenth_highest') == ['NULL']

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qbank_sql_out.json')
with open(path, 'w', encoding='utf-8', newline='\n') as fh:
    json.dump(results, fh, indent=1, ensure_ascii=False)
print('ran', sum(len(v) for v in results.values()), 'examples for', len(results), 'questions ->', path)
