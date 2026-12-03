import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'lhtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config('spark.sql.warehouse.dir', W.resolve().as_posix())
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
spark.sql('CREATE SCHEMA silver')
spark.sql(open('lh_table.sql', encoding='utf-8').read().replace('prod_sales.silver.orders', 'silver.orders').replace('CLUSTER BY (order_ts)', 'USING DELTA CLUSTER BY (order_ts)'))
d = spark.sql('DESCRIBE DETAIL silver.orders').first()
print('clustering', d.clusteringColumns, '| props', {k: v for k, v in d.properties.items() if k.startswith('delta.')})
spark.stop()
