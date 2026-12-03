"""Tests for the Data Architect guide: erasure on Delta, hashing pitfalls, OpenLineage capture."""
import json, os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'archtest'
def rm(p):
    if Path(p).exists(): shutil.rmtree(p, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
rm(W); W.mkdir()
P = lambda n: (W / n).resolve().as_posix()
OL = 'io.openlineage:openlineage-spark_2.12:1.23.0'
b = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false')
     .config('spark.sql.warehouse.dir', P('wh'))
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
     .config('spark.extraListeners', 'io.openlineage.spark.agent.OpenLineageSparkListener')
     .config('spark.openlineage.transport.type', 'file')
     .config('spark.openlineage.transport.location', P('lineage.jsonl'))
     .config('spark.openlineage.namespace', 'retail'))
spark = configure_spark_with_delta_pip(b, extra_packages=[OL]).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
def T(name, fn):
    try: print('OK  ', name, '->', fn(), flush=True)
    except Exception as e: print('FAIL', name, '::', type(e).__name__, str(e)[:140].replace('\n', ' '), flush=True)

print('== right to erasure on Delta')
cust = P('customers')
spark.sql("SELECT * FROM VALUES ('C100','asha@example.com','Pune'),('C200','ben@example.com','Delhi'),('C300','ivy@example.com','Goa') AS t(customer_id,email,city)").write.format('delta').save(cust)
spark.sql(f"DELETE FROM delta.`{cust}` WHERE customer_id = 'C200'")
T('current rows', lambda: spark.read.format('delta').load(cust).count())
T('time travel still shows C200', lambda: [r.email for r in spark.read.format('delta').option('versionAsOf', 0).load(cust).filter("customer_id='C200'").collect()])
T('files on disk', lambda: len(list(Path(cust).glob('*.parquet'))))
T('vacuum 0 hours (safety check on)', lambda: spark.sql(f"VACUUM delta.`{cust}` RETAIN 0 HOURS").count())
spark.conf.set('spark.databricks.delta.retentionDurationCheck.enabled', 'false')
T('vacuum 0 hours (check off)', lambda: spark.sql(f"VACUUM delta.`{cust}` RETAIN 0 HOURS").count())
T('files after vacuum', lambda: len(list(Path(cust).glob('*.parquet'))))
T('time travel after vacuum', lambda: spark.read.format('delta').option('versionAsOf', 0).load(cust).count())
T('history keeps the operation', lambda: [r.operation for r in spark.sql(f"DESCRIBE HISTORY delta.`{cust}`").select('operation').collect()])

print('== hashing is not anonymisation')
pseud = spark.sql("SELECT * FROM VALUES ('asha@example.com',120.0),('ben@example.com',80.0) AS t(email,spend)") \
    .select(F.sha2('email', 256).alias('email_hash'), 'spend')
guesses = spark.sql("SELECT * FROM VALUES ('asha@example.com'),('ben@example.com'),('ravi@example.com') AS t(email)") \
    .select('email', F.sha2('email', 256).alias('email_hash'))
T('re-identified by guessing', lambda: [tuple(r) for r in pseud.join(guesses, 'email_hash').select('email', 'spend').collect()])
key = 'kept-in-a-secret-store'
keyed = spark.sql("SELECT * FROM VALUES ('asha@example.com',120.0) AS t(email,spend)") \
    .select(F.sha2(F.concat(F.lit(key), 'email'), 256).alias('email_hash'), 'spend')
T('keyed hash defeats the guess list', lambda: keyed.join(guesses, 'email_hash').count())
T('same input same keyed hash (joins still work)', lambda: keyed.select('email_hash').first()[0] == spark.range(1).select(F.sha2(F.concat(F.lit(key), F.lit('asha@example.com')), 256)).first()[0])

print('== masking with SQL functions')
spark.sql("SELECT * FROM VALUES ('asha@example.com','4111111111111111') AS t(email,card)").createOrReplaceTempView('pii')
T('masks', lambda: [tuple(r) for r in spark.sql("""SELECT concat(left(email, 1), '***@', substring_index(email, '@', -1)) AS email,
                                     concat(repeat('*', 12), right(card, 4)) AS card FROM pii""").collect()])

print('== lineage with OpenLineage')
spark.sql("SELECT * FROM VALUES ('O1','C100',200.0),('O2','C300',50.0) AS t(order_id,customer_id,amount)") \
    .write.format('delta').save(P('orders'))
spark.sql(f"""CREATE TABLE sales_by_city USING DELTA AS
              SELECT c.city, SUM(o.amount) AS revenue
              FROM delta.`{P('orders')}` o JOIN delta.`{cust}` c ON o.customer_id = c.customer_id
              GROUP BY c.city""")
spark.stop()
ev = [json.loads(l) for l in Path(P('lineage.jsonl')).read_text().splitlines() if l.strip()]
print('events', len(ev))
for e in ev:
    if e.get('eventType') == 'COMPLETE' and e.get('outputs'):
        o = e['outputs'][0]
        print('job', e['job']['name'][:70])
        print(' inputs ', [i['name'].split('/')[-1] for i in e.get('inputs', [])])
        print(' output ', o['name'].split('/')[-1])
        cl = o.get('facets', {}).get('columnLineage', {}).get('fields', {})
        for col, v in cl.items():
            print('  column', col, '<-', [(f['name'].split('/')[-1], f['field']) for f in v.get('inputFields', [])])
