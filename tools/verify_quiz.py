"""Check every quiz answer that has a `check` by running the SQL. Needs DuckDB (pip install duckdb).
Usage: python verify_quiz.py   (exits non-zero if an answer key disagrees with the engine)"""
import os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quiz_sql import QUIZ

def run(check):
    if check.get('engine') == 'sqlite':
        con = sqlite3.connect(':memory:')
        if check['setup']:
            con.executescript(check['setup'])
        return con.execute(check['sql']).fetchall()
    import duckdb
    con = duckdb.connect()
    if check['setup']:
        con.execute(check['setup'])
    return con.execute(check['sql']).fetchall()

checked = 0
for n, q in enumerate(QUIZ['questions'], 1):
    assert 0 <= q['answer'] < len(q['options']), n
    c = q.get('check')
    if not c:
        continue
    rows = run(c)
    if 'expect_rows' in c:
        assert len(rows) == c['expect_rows'] and rows[0][0] is None, (n, rows)
    else:
        got = str(rows[0][0])
        assert got == q['options'][q['answer']], f'question {n}: engine says {got!r}, key says {q["options"][q["answer"]]!r}'
    checked += 1

# claims made in the explanations
import duckdb
assert duckdb.sql('SELECT 1 / 2').fetchone()[0] == 0.5
con = duckdb.connect()
con.execute("CREATE TABLE customers (id INT); CREATE TABLE orders (customer_id INT); "
            "INSERT INTO customers VALUES (1), (2), (3); INSERT INTO orders VALUES (1), (NULL);")
assert con.execute("SELECT COUNT(*) FROM customers c WHERE NOT EXISTS "
                   "(SELECT 1 FROM orders o WHERE o.customer_id = c.id)").fetchone()[0] == 2
con.execute("CREATE TABLE t (salary INT); INSERT INTO t VALUES (100), (90), (90), (80);")
assert con.execute("SELECT r FROM (SELECT salary, RANK() OVER (ORDER BY salary DESC) r FROM t) WHERE salary = 80").fetchone()[0] == 4
con.execute("CREATE TABLE e (x INT);")
assert con.execute("SELECT SUM(x) FROM e GROUP BY x").fetchall() == []
print(f'{checked} of {len(QUIZ["questions"])} answers verified by running the query; explanation claims OK')
