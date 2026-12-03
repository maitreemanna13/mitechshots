import json, os, shutil, stat, sys
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
V = sys.argv[1]
W = Path(__file__).parent / ('oltest_' + V)
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
W.mkdir(); P = lambda n: (W / n).resolve().as_posix()
b = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false').config('spark.sql.warehouse.dir', P('wh'))
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
     .config('spark.extraListeners', 'io.openlineage.spark.agent.OpenLineageSparkListener')
     .config('spark.openlineage.transport.type', 'file').config('spark.openlineage.transport.location', P('lineage.jsonl'))
     .config('spark.openlineage.namespace', 'retail'))
spark = configure_spark_with_delta_pip(b, extra_packages=[f'io.openlineage:openlineage-spark_2.12:{V}']).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
spark.sql("SELECT * FROM VALUES ('C100','Pune'),('C300','Goa') AS t(customer_id,city)").write.parquet(P('customers'))
spark.sql("SELECT * FROM VALUES ('O1','C100',200.0),('O2','C300',50.0) AS t(order_id,customer_id,amount)").write.parquet(P('orders'))
o = spark.read.parquet(P('orders')); c = spark.read.parquet(P('customers'))
o.join(c, 'customer_id').groupBy('city').sum('amount').withColumnRenamed('sum(amount)', 'revenue').write.parquet(P('sales_by_city_parquet'))
o.join(c, 'customer_id').groupBy('city').sum('amount').withColumnRenamed('sum(amount)', 'revenue').write.format('delta').save(P('sales_by_city_delta'))
spark.stop()
ev = [json.loads(l) for l in Path(P('lineage.jsonl')).read_text().splitlines() if l.strip()]
seen = set()
for e in ev:
    for out in e.get('outputs', []):
        n = out['name'].split('/')[-1]
        if e['eventType'] != 'COMPLETE' or n in seen or n in ('customers', 'orders'): continue
        seen.add(n)
        cl = out.get('facets', {}).get('columnLineage', {}).get('fields', {})
        print(V, 'output', n, 'inputs', sorted({i['name'].split('/')[-1] for i in e.get('inputs', [])}))
        for col, v in cl.items():
            print('   column', col, '<-', sorted({(f['name'].split('/')[-1], f['field']) for f in v.get('inputFields', [])}))
print(V, 'events', len(ev), 'outputs seen', sorted(seen))
