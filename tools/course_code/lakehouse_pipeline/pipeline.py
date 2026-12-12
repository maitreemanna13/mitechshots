"""An orders lakehouse pipeline on Delta: landing files -> bronze -> silver (plus quarantine) -> gold.

Runs locally with PySpark 3.5, delta-spark 3.2 and Java; the same shape runs on Databricks, EMR or Glue.
- bronze keeps every raw line and its file name, loaded by a file stream whose checkpoint remembers the files read;
- silver reads bronze as a stream, sends bad lines to quarantine, keeps the latest change per order and MERGEs it;
- gold is revenue per day and country; only the days that changed are replaced;
- every step can run again after a failure without changing the result.
"""
import json
import os
import sys

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402

KNOWN = ['order_id', 'customer', 'country', 'amount', 'order_date', 'updated_at']


def session(app):
    b = (SparkSession.builder.master('local[2]').appName(app)
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         # Delta rebuilds a table's state with 50 tasks by default: too many for a laptop and tiny tables
         .config('spark.databricks.delta.snapshotPartitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def land(root, name, lines):
    """Writes one file to the landing folder, as a source system would. Strings are written as they are."""
    folder = os.path.join(root, 'landing')
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(root, name + '.tmp')
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        for line in lines:
            f.write((line if isinstance(line, str) else json.dumps(line)) + '\n')
    os.replace(tmp, os.path.join(folder, name))          # move into place, so a half-written file is never read


class Pipeline:
    def __init__(self, spark, root):
        self.spark, self.root = spark, root.replace('\\', '/')
        self.silver_hook = None                          # tests use this to fail after the MERGE has committed
        spark.sql(f"CREATE TABLE IF NOT EXISTS {self.t('bronze')} (raw STRING, source_file STRING) USING delta")
        spark.sql(f"""CREATE TABLE IF NOT EXISTS {self.t('silver')} (order_id INT, customer STRING, country STRING,
                      amount DOUBLE, order_date DATE, updated_at INT) USING delta""")
        spark.sql(f"""CREATE TABLE IF NOT EXISTS {self.t('quarantine')} (raw STRING, source_file STRING,
                      reason STRING) USING delta""")
        spark.sql(f"""CREATE TABLE IF NOT EXISTS {self.t('gold')} (order_date DATE, country STRING, orders BIGINT,
                      revenue DOUBLE) USING delta PARTITIONED BY (order_date)""")

    def path(self, name):
        return f'{self.root}/{name}'

    def t(self, name):
        return f'delta.`{self.path(name)}`'

    def rows(self, sql):
        return [tuple(r) for r in self.spark.sql(sql).collect()]

    # bronze ------------------------------------------------------------------------------------------------
    def ingest(self):
        """Loads files not seen before into bronze. Returns the number of lines added."""
        before = self.count('bronze')
        q = (self.spark.readStream.format('text').load(self.path('landing'))
             .selectExpr('value AS raw', '_metadata.file_name AS source_file')
             .writeStream.format('delta').option('checkpointLocation', self.path('_chk/bronze'))
             .trigger(availableNow=True).start(self.path('bronze')))
        q.awaitTermination()
        return self.count('bronze') - before

    # silver ------------------------------------------------------------------------------------------------
    def build_silver(self):
        """Processes bronze rows not seen before. Safe to run again after a failure at any point."""
        q = (self.spark.readStream.format('delta').load(self.path('bronze'))
             .writeStream.option('checkpointLocation', self.path('_chk/silver'))
             .trigger(availableNow=True).foreachBatch(self._silver_batch).start())
        q.awaitTermination()

    def _silver_batch(self, df, batch_id):
        spark = df.sparkSession
        df.createOrReplaceTempView('new_lines')
        spark.sql("""CREATE OR REPLACE TEMP VIEW parsed AS
            SELECT raw, source_file, json_object_keys(raw) AS keys,
                   CAST(get_json_object(raw, '$.order_id') AS INT) AS order_id,
                   get_json_object(raw, '$.customer') AS customer, get_json_object(raw, '$.country') AS country,
                   CAST(get_json_object(raw, '$.amount') AS DOUBLE) AS amount,
                   CAST(get_json_object(raw, '$.order_date') AS DATE) AS order_date,
                   CAST(get_json_object(raw, '$.updated_at') AS INT) AS updated_at
            FROM new_lines""")
        spark.sql("""CREATE OR REPLACE TEMP VIEW checked AS
            SELECT *, CASE WHEN keys IS NULL THEN 'not valid JSON'
                           WHEN order_id IS NULL THEN 'order_id missing'
                           WHEN amount IS NULL THEN 'amount is not a number'
                           WHEN order_date IS NULL THEN 'order_date missing' END AS reason FROM parsed""")
        spark.sql(f"""MERGE INTO {self.t('quarantine')} q
            USING (SELECT DISTINCT raw, source_file, reason FROM checked WHERE reason IS NOT NULL) s
            ON q.raw = s.raw AND q.source_file = s.source_file
            WHEN NOT MATCHED THEN INSERT *""")
        spark.sql(f"""MERGE INTO {self.t('silver')} t
            USING (SELECT order_id, customer, country, amount, order_date, updated_at FROM (
                     SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY updated_at DESC) AS rn
                     FROM checked WHERE reason IS NULL) WHERE rn = 1) s
            ON t.order_id = s.order_id
            WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
            WHEN NOT MATCHED THEN INSERT *""")
        if self.silver_hook:
            self.silver_hook()

    def unknown_fields(self):
        """Fields that producers send and silver does not use yet: {field: lines}."""
        known = ', '.join(f"'{k}'" for k in KNOWN)
        return dict(self.rows(f"""SELECT field, count(*) FROM (
            SELECT explode(array_except(json_object_keys(raw), array({known}))) AS field
            FROM {self.t('bronze')} WHERE json_object_keys(raw) IS NOT NULL) GROUP BY field ORDER BY field"""))

    # gold --------------------------------------------------------------------------------------------------
    def build_gold(self):
        """Replaces only the days whose totals changed. Returns those days."""
        fresh = f"""SELECT order_date, country, count(*) AS orders, sum(amount) AS revenue
                    FROM {self.t('silver')} GROUP BY order_date, country"""
        changed = [str(d) for d, in self.rows(f"""SELECT DISTINCT order_date FROM (
            (SELECT * FROM ({fresh}) EXCEPT SELECT * FROM {self.t('gold')}) UNION ALL
            (SELECT * FROM {self.t('gold')} EXCEPT SELECT * FROM ({fresh}))) ORDER BY order_date""")]
        if changed:
            days = ', '.join(f"DATE'{d}'" for d in changed)
            (self.spark.sql(f'SELECT * FROM ({fresh}) WHERE order_date IN ({days})').write.format('delta')
             .mode('overwrite').option('replaceWhere', f'order_date IN ({days})').save(self.path('gold')))
        return changed

    # checks ------------------------------------------------------------------------------------------------
    def count(self, name):
        return self.spark.sql(f'SELECT count(*) FROM {self.t(name)}').first()[0]

    def reconcile(self):
        """Every bronze line must be accounted for, and gold must add up to silver."""
        valid = self.rows(f"""SELECT count(*), count(DISTINCT get_json_object(b.raw, '$.order_id'))
            FROM {self.t('bronze')} b LEFT ANTI JOIN {self.t('quarantine')} q
            ON b.raw = q.raw AND b.source_file = q.source_file""")[0]
        silver = self.rows(f"SELECT count(*), coalesce(sum(amount), 0) FROM {self.t('silver')}")[0]
        gold = self.rows(f"SELECT coalesce(sum(orders), 0), coalesce(sum(revenue), 0) FROM {self.t('gold')}")[0]
        return {'bronze': self.count('bronze'), 'quarantined': self.count('quarantine'),
                'older or repeated versions': valid[0] - valid[1], 'silver': silver[0],
                'silver matches bronze': silver[0] == valid[1], 'gold matches silver': tuple(gold) == tuple(silver)}
