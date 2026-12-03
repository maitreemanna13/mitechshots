import os, shutil, stat, json
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'reruntest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
land = W / 'landing'; land.mkdir(parents=True)
def drop(name, ids):
    (land / name).write_text('\n'.join(json.dumps({"order_id": i, "amount": 10.0}) for i in ids) + '\n')
drop('a.json', range(1, 6)); drop('b.json', range(6, 11))
b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
P = lambda x: (W / x).resolve().as_posix()
SCHEMA = "order_id INT, amount DOUBLE"

# batch append, run twice
for _ in range(2):
    spark.read.schema(SCHEMA).json(P('landing')).write.format('delta').mode('append').save(P('bronze_batch'))
print('batch twice ->', spark.read.format('delta').load(P('bronze_batch')).count())

def stream_once():
    q = (spark.readStream.schema(SCHEMA).json(P('landing')).writeStream.format('delta')
         .option('checkpointLocation', P('_chk/orders')).trigger(availableNow=True).start(P('bronze_stream')))
    q.awaitTermination()
    return spark.read.format('delta').load(P('bronze_stream')).count()
print('stream run 1 ->', stream_once())
print('stream run 2 ->', stream_once())
drop('c.json', range(11, 14))
print('stream run 3 after new file ->', stream_once())
spark.stop()
