import hashlib
import re
import sqlite3
from generate import generate
from inspect_dag import edges
from meta import DATASETS, GROUPS

files = generate(DATASETS, GROUPS)
print(f'== 1. {len(DATASETS)} metadata rows produced {len(files)} files ==')
for path, text in sorted(files.items()):
    print(f'{path:<34}{len(text.splitlines()):>4} lines')

print('\n== 2. The generated nightly DAG ==')
print(files['dags/nightly_core.py'], end='')

print('\n== 3. Parsed without Airflow: tasks and edges ==')
tasks, found = edges(files['dags/nightly_core.py'])
print(len(tasks), 'tasks;', len(found), 'edges')
for a, b in found:
    if a.startswith('publish_') and b.startswith('load_'):
        print('  cross-dataset:', a, '>>', b)

print('\n== 4. dbt tests generated from metadata ==')
print(files['models/staging/schema.yml'], end='')

print('\n== 5. A staging model rendered by simple substitution and run on SQLite ==')
sql = files['models/staging/stg_claims.sql']
print(sql, end='')
rendered = re.sub(r"\{\{ config\(.*?\) \}\}\n", '', sql)
rendered = re.sub(r"\{\{ source\('calder', '(\w+)'\) \}\}", r'raw_\1', rendered)
con = sqlite3.connect(':memory:')
con.execute('CREATE TABLE raw_claims (claim_ref TEXT, policy_ref TEXT, status TEXT)')
con.executemany('INSERT INTO raw_claims VALUES (?, ?, ?)', [(' C-1 ', 'P-1', 'open'), ('C-2', ' P-2', 'Closed ')])
print('rows:', con.execute(rendered.replace('-- GENERATED from metadata\n', '')).fetchall())

print('\n== 6. Same metadata, same files; one new row, a small diff ==')
again = generate(DATASETS, GROUPS)
digest = lambda fs: hashlib.sha256(''.join(k + v for k, v in sorted(fs.items())).encode()).hexdigest()[:12]
print('regenerated identical:', digest(files) == digest(again))
more = DATASETS + [dict(name='brokers', group='nightly_core', depends_on=[], key='broker_id',
                        columns=[('broker_id', 'trim', 'broker_code')], tests={'broker_id': ['unique', 'not_null']})]
after = generate(more, GROUPS)
changed = sorted(k for k in after if after[k] != files.get(k))
print('files added or changed by one new dataset:', ', '.join(changed))
