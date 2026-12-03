import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'archtest2'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(); cust = (W / 'customers').resolve().as_posix()
b = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
spark.sql("SELECT * FROM VALUES ('C100','asha@example.com'),('C200','ben@example.com'),('C300','ivy@example.com') AS t(customer_id,email)").coalesce(1).write.format('delta').save(cust)
spark.sql(f"DELETE FROM delta.`{cust}` WHERE customer_id = 'C200'")
v0 = lambda: [r.email for r in spark.read.format('delta').option('versionAsOf', 0).load(cust).filter("customer_id='C200'").collect()]
print('before vacuum, version 0 row:', v0())
spark.conf.set('spark.databricks.delta.retentionDurationCheck.enabled', 'false')
spark.sql(f"VACUUM delta.`{cust}` RETAIN 0 HOURS").collect()
spark.catalog.clearCache()
for name, fn in (('version 0 count()', lambda: spark.read.format('delta').option('versionAsOf', 0).load(cust).count()), ('version 0 read C200', v0)):
    try: print('after vacuum,', name, '->', fn())
    except Exception as e: print('after vacuum,', name, 'FAILS ::', str(e)[:120].replace(chr(10), ' '))
spark.stop()
