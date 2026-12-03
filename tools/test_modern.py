"""Legacy modernisation checks: in-place Parquet to Delta conversion, and source/target reconciliation."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'modtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(); P = lambda n: (W / n).resolve().as_posix()
b = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
def T(n, f):
    try: print('OK  ', n, '->', f(), flush=True)
    except Exception as e: print('FAIL', n, '::', type(e).__name__, str(e)[:130].replace('\n', ' '), flush=True)

print('== convert legacy Hive-style Parquet to Delta in place')
legacy = P('legacy_sales')
spark.range(100000).selectExpr('id AS order_id', "cast(id % 3 AS int) AS region_id", 'rand(1) * 100 AS amount') \
     .write.partitionBy('region_id').parquet(legacy)
files_before = sorted(str(x) for x in Path(legacy).rglob('*.parquet'))
T('convert without partition schema', lambda: spark.sql(f"CONVERT TO DELTA parquet.`{legacy}`").collect())
T('convert with partition schema', lambda: spark.sql(f"CONVERT TO DELTA parquet.`{legacy}` PARTITIONED BY (region_id INT)").collect())
files_after = sorted(str(x) for x in Path(legacy).rglob('*.parquet'))
T('data files unchanged (no rewrite)', lambda: files_before == files_after)
T('delta log created', lambda: (Path(legacy) / '_delta_log').exists())
T('rows readable as Delta', lambda: spark.read.format('delta').load(legacy).count())
T('history', lambda: [r.operation for r in spark.sql(f"DESCRIBE HISTORY delta.`{legacy}`").collect()])

print('== reconciliation between legacy source and migrated target')
src = spark.read.parquet(P('legacy_sales')) if False else spark.read.format('delta').load(legacy)
tgt_path = P('migrated_sales')
src.write.format('delta').save(tgt_path)
spark.sql(f"UPDATE delta.`{tgt_path}` SET amount = amount + 0.01 WHERE order_id = 4242")
spark.sql(f"DELETE FROM delta.`{tgt_path}` WHERE order_id = 7")
tgt = spark.read.format('delta').load(tgt_path)
def profile(df, key, cols):
    row_hash = F.xxhash64(*[F.col(c) for c in cols])
    return df.agg(F.count('*').alias('rows'), F.countDistinct(key).alias('keys'),
                  F.sum('amount').alias('sum_amount'), F.sum(row_hash).alias('hash_sum')).first()

cols = ['order_id', 'region_id', 'amount']
s, t = profile(src, 'order_id', cols), profile(tgt, 'order_id', cols)
for k in ('rows', 'keys', 'sum_amount', 'hash_sum'):
    print(f'{k:11}', 'match' if s[k] == t[k] else f'DIFF  source={s[k]}  target={t[k]}')

missing = src.join(tgt, 'order_id', 'left_anti').select('order_id')
changed = src.exceptAll(tgt).join(tgt.select('order_id'), 'order_id')
print('missing in target:', [r.order_id for r in missing.collect()])
print('changed rows     :', [r.order_id for r in changed.collect()])
spark.stop()
