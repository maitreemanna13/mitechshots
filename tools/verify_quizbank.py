"""Check the Quiz centre answers that can be run.

  check='spark'  -> the question's code runs on a local Spark session; its printed output must equal the correct option.
  check={setup, sql} -> runs in SQLite; str() of the first value must equal the correct option.
Usage: python verify_quizbank.py [--no-spark]   (needs pyspark + Java for the Spark checks)
"""
import contextlib, io, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quizbank_pyspark import QUESTIONS as PYSPARK
from quizbank_streaming import KAFKA, AIRFLOW
from quizbank_design import ARCHITECTURE, GENAI
from quizbank_sql_dbx import SQL, DATABRICKS

ALL = PYSPARK + KAFKA + AIRFLOW + ARCHITECTURE + GENAI + SQL + DATABRICKS
bad = 0


def expect(q):
    return q['options'][q['answer'][0]]


for q in ALL:
    c = q.get('check')
    if isinstance(c, dict):
        con = sqlite3.connect(':memory:')
        if c['setup']:
            con.executescript(c['setup'])
        got = str(con.execute(c['sql']).fetchone()[0])
        if got != expect(q):
            print(f'FAIL {q["id"]}: sqlite says {got!r}, key says {expect(q)!r}'); bad += 1
        else:
            print(f'ok   {q["id"]}')

if '--no-spark' not in sys.argv:
    os.environ.setdefault('PYSPARK_PYTHON', sys.executable)
    from pyspark.sql import SparkSession, functions as F, Window
    spark = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false')
             .config('spark.sql.shuffle.partitions', '4').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    for q in ALL:
        if q.get('check') != 'spark':
            continue
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(q['code'], {'spark': spark, 'F': F, 'Window': Window})
            got = buf.getvalue().strip()
        except Exception as e:
            got = f'{type(e).__name__}: {str(e)[:200]}'
        if got != expect(q):
            print(f'FAIL {q["id"]}: spark printed {got!r}, key says {expect(q)!r}'); bad += 1
        else:
            print(f'ok   {q["id"]}')
    spark.stop()

print('failures:', bad)
sys.exit(1 if bad else 0)
