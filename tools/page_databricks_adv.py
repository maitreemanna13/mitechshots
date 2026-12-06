"""Card: Databricks Advanced. SCD2 MERGE examples run on Spark 3.5 + Delta 3.2 at build time;
Databricks-only features (Unity Catalog, Lakeflow, bundles) are marked as not executed."""
from docmerge import p, h3, pre, table, ul, note, make_page
from architect_modelling import summary
from adv_common import spark_py

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (works on any machine)
S = []

def dbx_only(what='Databricks-only code'):
    return note(f'{what}: follows the Databricks documentation but needs a Databricks workspace, so it was not executed here.')

def say(t):
    return summary([t])

# ------------------------------------------------------------------------------------------------ 1
S.append(('platform', 'The Databricks Platform in One Picture', [
 p('This card covers the advanced topics architects and senior data engineers are asked about. The fundamentals (DataFrames, tuning, Auto Loader basics, cluster sizing) are in the <a href="Spark Databricks Reference.html" style="color: #a93366; font-weight: 700;">Spark &amp; Databricks</a> guide.'),
 pre('''
 CONTROL PLANE (Databricks account)          DATA PLANE (your cloud account or serverless)
 workspace UI, notebooks, jobs, pipelines    clusters / SQL warehouses / serverless compute
 Unity Catalog metastore (one per region)    reads/writes your S3, ADLS or GCS storage

 GOVERNANCE   Unity Catalog: catalogs, permissions, row filters, masks, lineage, audit
 STORAGE      Delta Lake tables (also readable as Iceberg via UniForm), volumes for files
 INGEST       Auto Loader, Lakeflow Connect, Kafka / Kinesis streaming, Lakehouse Federation
 TRANSFORM    Spark + Photon, Lakeflow Declarative Pipelines, Spark Structured Streaming
 ORCHESTRATE  Lakeflow Jobs, Databricks Asset Bundles for CI/CD
 SERVE        Databricks SQL warehouses, Delta Sharing, Mosaic AI model serving'''),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('unity-catalog', 'Unity Catalog in Practice', [
 p('Unity Catalog (UC) is the governance layer for everything in Databricks: tables, views, volumes (files), functions and models. Objects use a three-level name <code>catalog.schema.object</code>, permissions are granted to account-level groups, and lineage and audit are captured automatically.'),
 h3('Securables and the permission model'),
 table(['Securable', 'Purpose', 'Key privilege'], [
  ['Metastore', 'Top container, one per region', 'Admin rights'],
  ['Catalog', 'Domain or environment (e.g. prod_sales)', 'USE CATALOG'],
  ['Schema', 'Layer or subject area (bronze, silver, gold)', 'USE SCHEMA, CREATE TABLE'],
  ['Table / view', 'Data', 'SELECT, MODIFY'],
  ['Volume', 'Files (landing zones, ML artefacts)', 'READ VOLUME, WRITE VOLUME'],
  ['Storage credential', 'Cloud IAM role or managed identity', 'CREATE EXTERNAL LOCATION'],
  ['External location', 'A storage path governed by UC', 'READ FILES, CREATE EXTERNAL TABLE'],
 ]),
 note('Privileges are inherited downwards, but a user needs <code>USE CATALOG</code> and <code>USE SCHEMA</code> on the parents as well as <code>SELECT</code> on the table. Forgetting USE privileges is the most common "permission denied" in UC.'),
 h3('Set up a governed domain'),
 pre('''
-- 1. connect cloud storage once, through a storage credential (IAM role / managed identity)
CREATE EXTERNAL LOCATION sales_landing
  URL 's3://acme-sales-landing/'
  WITH (STORAGE CREDENTIAL acme_sales_role);

-- 2. catalog per domain and environment, schemas per layer
CREATE CATALOG IF NOT EXISTS prod_sales MANAGED LOCATION 's3://acme-uc-managed/prod_sales';
CREATE SCHEMA  IF NOT EXISTS prod_sales.bronze;
CREATE SCHEMA  IF NOT EXISTS prod_sales.silver;
CREATE SCHEMA  IF NOT EXISTS prod_sales.gold;
CREATE VOLUME  IF NOT EXISTS prod_sales.bronze.landing;          -- governed file area

-- 3. grant to groups, never to individuals
GRANT USE CATALOG ON CATALOG prod_sales TO `sales-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod_sales.gold TO `sales-analysts`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod_sales.silver TO `sales-engineers`;
-- the pipeline's service principal owns its catalog
GRANT ALL PRIVILEGES ON CATALOG prod_sales TO `sales-platform-sp`;'''),
 dbx_only('Unity Catalog SQL'),
 h3('Row filters and column masks'),
 p('Fine-grained security is a SQL function attached to a table: the row filter returns TRUE for rows the user may see, the mask returns the value the user may see. Both apply in every engine and tool that reads the table through UC.'),
 pre('''
-- rows: India team sees Indian customers; admins see everything
CREATE OR REPLACE FUNCTION prod_sales.gold.region_filter(region STRING)
RETURN is_account_group_member('sales-admins') OR region = 'IN';

ALTER TABLE prod_sales.gold.dim_customer
  SET ROW FILTER prod_sales.gold.region_filter ON (region);

-- columns: only pii-readers see full email addresses
CREATE OR REPLACE FUNCTION prod_sales.gold.mask_email(email STRING)
RETURN CASE WHEN is_account_group_member('pii-readers') THEN email
            ELSE regexp_replace(email, '^[^@]+', '***') END;

ALTER TABLE prod_sales.gold.dim_customer
  ALTER COLUMN email SET MASK prod_sales.gold.mask_email;

-- tag sensitive columns so policies and catalog search can find them
ALTER TABLE prod_sales.gold.dim_customer ALTER COLUMN email SET TAGS ('pii' = 'email');'''),
 dbx_only('Row filter and mask functions'),
 note('At scale, attach policies to <strong>governed tags</strong> (attribute-based access control) rather than to individual tables: a new table tagged <code>pii=email</code> is protected the moment it is tagged. The Enterprise Data Architect guide covers ABAC in depth.'),
 h3('Lineage, audit and cost from system tables'),
 pre('''
-- who read the customer table in the last 7 days?
SELECT event_time, user_identity.email, action_name
FROM system.access.audit
WHERE action_name IN ('getTable', 'commandSubmit')
  AND request_params.full_name_arg = 'prod_sales.gold.dim_customer'
  AND event_date >= current_date() - 7;

-- what feeds the revenue table? (table-level lineage)
SELECT DISTINCT source_table_full_name, entity_type
FROM system.access.table_lineage
WHERE target_table_full_name = 'prod_sales.gold.fact_revenue';

-- DBU usage by job over the last 30 days
SELECT usage_metadata.job_id, sku_name, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= current_date() - 30
GROUP BY ALL ORDER BY dbus DESC;'''),
 dbx_only('System table queries'),
 say('"Unity Catalog gives one governance layer: a three-level namespace, grants to groups (with USE CATALOG and USE SCHEMA on parents), storage credentials and external locations instead of cloud keys in code, volumes for files, row filters and column masks as SQL functions, governed tags for attribute-based policies, and automatic lineage and audit in system tables."'),
]))

# ------------------------------------------------------------------------------------------------ 3
SCD2_SETUP = '''
from pyspark.sql import functions as F
spark.sql("""
CREATE TABLE dim_customer (
  customer_sk BIGINT, customer_id STRING, name STRING, city STRING, segment STRING,
  row_hash STRING, valid_from TIMESTAMP, valid_to TIMESTAMP,
  is_current BOOLEAN) USING DELTA""")
spark.sql("""
INSERT INTO dim_customer VALUES
 (1, 'C1', 'Asha', 'Pune', 'Retail', sha2('Asha|Pune|Retail', 256),
  TIMESTAMP'2026-01-01', NULL, true),
 (2, 'C2', 'Ravi', 'Delhi', 'SME', sha2('Ravi|Delhi|SME', 256),
  TIMESTAMP'2026-01-01', NULL, true)""")

# today's snapshot from the source: Asha moved city, Ravi unchanged, Meera is new
spark.createDataFrame([
    ("C1", "Asha",  "Mumbai",  "Retail", "2026-03-01 00:00:00"),
    ("C2", "Ravi",  "Delhi",   "SME",    "2026-03-01 00:00:00"),
    ("C3", "Meera", "Chennai", "Retail", "2026-03-01 00:00:00"),
], "customer_id STRING, name STRING, city STRING, segment STRING, changed_at STRING") \\
    .withColumn("changed_at", F.to_timestamp("changed_at")) \\
    .withColumn("row_hash", F.sha2(F.concat_ws("|", "name", "city", "segment"), 256)) \\
    .createOrReplaceTempView("updates")
'''

SCD2_MERGE = '''
SCD2_MERGE = """
MERGE INTO dim_customer t
USING (
  -- 1) every incoming row, keyed so it meets its current version
  SELECT u.customer_id AS merge_key, u.* FROM updates u
  UNION ALL
  -- 2) changed rows again with a NULL key: no match, so they INSERT
  SELECT NULL AS merge_key, u.*
  FROM updates u JOIN dim_customer d
    ON d.customer_id = u.customer_id AND d.is_current AND d.row_hash <> u.row_hash
) s
ON t.customer_id = s.merge_key AND t.is_current
WHEN MATCHED AND t.row_hash <> s.row_hash THEN          -- close the old version
  UPDATE SET valid_to = s.changed_at, is_current = false
WHEN NOT MATCHED THEN                                   -- new customers + new versions
  INSERT (customer_sk, customer_id, name, city, segment, row_hash,
          valid_from, valid_to, is_current)
  VALUES (NULL, s.customer_id, s.name, s.city, s.segment, s.row_hash,
          s.changed_at, NULL, true)
"""
print(spark.sql(SCD2_MERGE).select("num_updated_rows", "num_inserted_rows").first())

# surrogate keys for new rows (on Databricks use an IDENTITY column instead)
spark.sql("""
MERGE INTO dim_customer t
USING (SELECT customer_id, valid_from,
              (SELECT MAX(customer_sk) FROM dim_customer)
                + ROW_NUMBER() OVER (ORDER BY customer_id) AS sk
       FROM dim_customer WHERE customer_sk IS NULL) s
ON t.customer_id = s.customer_id AND t.valid_from = s.valid_from
WHEN MATCHED THEN UPDATE SET customer_sk = s.sk""")

cols = ["customer_sk", "customer_id", "city", "valid_from", "valid_to", "is_current"]
spark.table("dim_customer").select(cols).orderBy("customer_id", "valid_from").show()

rerun = spark.sql(SCD2_MERGE).select("num_updated_rows", "num_inserted_rows").first()
print("rerun changes:", rerun)
spark.sql("""SELECT customer_id, city FROM dim_customer
             WHERE TIMESTAMP'2026-02-15' >= valid_from
               AND (valid_to IS NULL OR TIMESTAMP'2026-02-15' < valid_to)
             ORDER BY customer_id""").show()
'''

S.append(('scd2', 'SCD Type 2: Two Ways on Databricks', [
 p('Slowly Changing Dimension Type 2 keeps full history: when a tracked attribute changes, the current row is closed (<code>valid_to</code>, <code>is_current = false</code>) and a new version is inserted. Facts join to the version valid at their event time, so old sales stay with the old city.'),
 table(['Approach', 'When to use', 'You write'], [
  ['<strong>Delta MERGE</strong> (below)', 'Batch snapshots or CDC in jobs and notebooks; full control; also works on open-source Delta', 'The MERGE pattern'],
  ['<strong>Lakeflow AUTO CDC</strong> (STORED AS SCD TYPE 2)', 'CDC feeds in Lakeflow Declarative Pipelines; handles ordering and late data', 'Keys and a sequence column'],
 ]),
 h3('Method 1: a single, idempotent Delta MERGE'),
 p('The trick: one MERGE must both <em>update</em> the old row and <em>insert</em> the new version for the same key, but a source row can only do one. So the source is the updates <strong>twice</strong>: once with the real key (to close the old row) and once with a NULL key for changed rows only (which never matches, so it inserts). A hash of the tracked columns detects real changes, so unchanged rows and reruns do nothing.'),
 spark_py(SCD2_SETUP + SCD2_MERGE),
 table(['What the test shows', 'Result'], [
  ['Asha moved Pune → Mumbai', 'Old row closed at 2026-03-01, new current row inserted'],
  ['Ravi unchanged', 'Untouched (the hash matched)'],
  ['Meera is new', 'Inserted as current'],
  ['Running the same MERGE again', '0 updated, 0 inserted: idempotent'],
  ['Point-in-time query for 2026-02-15', 'Asha in Pune, as she was then'],
 ]),
 note('Run on Spark 3.5 with Delta Lake 3.2. On Databricks, define <code>customer_sk BIGINT GENERATED ALWAYS AS IDENTITY</code> so surrogate keys are assigned automatically, and drop the second MERGE. If one batch can contain several changes for the same key, keep only the latest per key first (ROW_NUMBER over changed_at), or MERGE fails with "multiple source rows matched".'),
 h3('Method 2: Lakeflow Declarative Pipelines AUTO CDC'),
 pre('''
-- Lakeflow Declarative Pipelines (SQL): the pipeline engine does the SCD2 bookkeeping
CREATE OR REFRESH STREAMING TABLE silver.dim_customer;

CREATE FLOW customer_scd2 AS AUTO CDC INTO silver.dim_customer
FROM STREAM(bronze.customer_cdc)
KEYS (customer_id)
APPLY AS DELETE WHEN operation = 'DELETE'
SEQUENCE BY change_seq                       -- orders events, so late arrivals are handled
COLUMNS * EXCEPT (operation, change_seq)
STORED AS SCD TYPE 2;'''),
 pre('''
# the same in Python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

dp.create_streaming_table("silver.dim_customer")
dp.create_auto_cdc_flow(
    target="silver.dim_customer",
    source="bronze.customer_cdc",
    keys=["customer_id"],
    sequence_by=F.col("change_seq"),
    apply_as_deletes=F.expr("operation = 'DELETE'"),
    except_column_list=["operation", "change_seq"],
    stored_as_scd_type=2,
)'''),
 dbx_only('Lakeflow Declarative Pipelines code'),
 note('AUTO CDC was called APPLY CHANGES INTO before 2025, and older material still uses that name. It adds <code>__START_AT</code> and <code>__END_AT</code> columns instead of valid_from and valid_to, and it can track history on selected columns only.'),
 say('"For SCD2 on Databricks I either write a single idempotent Delta MERGE, where the source is unioned with itself so changed keys both close the old row and insert a new version, with a row hash to ignore unchanged rows and identity columns for surrogate keys, or, for CDC feeds, use Lakeflow AUTO CDC with STORED AS SCD TYPE 2 and a sequence column to handle out-of-order events."'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('lakeflow', 'Lakeflow Declarative Pipelines', [
 p('Declarative pipelines (formerly Delta Live Tables) let you declare <em>what</em> tables should contain; the engine works out dependencies, incremental processing, retries, data quality and infrastructure.'),
 pre('''
-- bronze: incremental file ingestion with Auto Loader
CREATE OR REFRESH STREAMING TABLE bronze.orders
AS SELECT *, _metadata.file_path AS source_file, current_timestamp() AS ingested_at
FROM STREAM read_files('/Volumes/prod_sales/bronze/landing/orders/', format => 'json');

-- silver: quality rules live with the table
CREATE OR REFRESH STREAMING TABLE silver.orders (
  CONSTRAINT valid_id     EXPECT (order_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_amount EXPECT (amount > 0)           ON VIOLATION DROP ROW,
  -- no ON VIOLATION clause: warn only, keep the row
  CONSTRAINT known_status EXPECT (status IN ('NEW', 'PAID', 'SHIPPED', 'CANCELLED'))
) AS SELECT CAST(order_id AS BIGINT) order_id, customer_id,
            CAST(amount AS DECIMAL(12,2)) amount, upper(status) status,
            CAST(order_ts AS TIMESTAMP) order_ts
FROM STREAM(bronze.orders);

-- gold: materialized view, refreshed incrementally where possible
CREATE OR REFRESH MATERIALIZED VIEW gold.daily_revenue
AS SELECT date(order_ts) AS order_date, SUM(amount) AS revenue, COUNT(*) AS orders
FROM silver.orders WHERE status <> 'CANCELLED'
GROUP BY ALL;'''),
 dbx_only('Lakeflow pipeline SQL'),
 table(['Object', 'Behaviour', 'Use for'], [
  ['Streaming table', 'Processes each input row once, incrementally', 'Ingestion, append-mostly transforms, CDC targets'],
  ['Materialized view', 'Result kept up to date; recomputed incrementally where possible', 'Aggregations, joins, gold tables'],
  ['Expectation: warn / DROP ROW / FAIL UPDATE', 'Records metrics, drops bad rows, or stops the update', 'Data quality enforced in the pipeline'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('ingestion-streaming', 'Advanced Ingestion and Streaming', [
 h3('Auto Loader with schema evolution and a rescue column'),
 pre('''
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/prod_sales/bronze/_schemas/orders")
   # new columns: the stream stops once, then continues with the new schema
   .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
   .option("cloudFiles.inferColumnTypes", "true")
   .load("/Volumes/prod_sales/bronze/landing/orders/")   # odd values -> _rescued_data
   .writeStream
   .option("checkpointLocation", "/Volumes/prod_sales/bronze/_chk/orders")
   .trigger(availableNow=True)          # incremental batch: process new files, then stop
   .toTable("prod_sales.bronze.orders"))'''),
 h3('Upserting a stream with foreachBatch'),
 pre('''
def upsert(batch_df, batch_id):
    latest = (batch_df.withColumn("rn", F.row_number().over(
                  Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())))
              .filter("rn = 1").drop("rn"))                     # one row per key per batch
    latest.createOrReplaceTempView("batch")
    batch_df.sparkSession.sql("""
        MERGE INTO prod_sales.silver.orders t USING batch s ON t.order_id = s.order_id
        WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *""")

(spark.readStream.table("prod_sales.bronze.orders")
   .writeStream.foreachBatch(upsert)
   .option("checkpointLocation", "/Volumes/prod_sales/silver/_chk/orders")
   .trigger(processingTime="1 minute")
   .start())'''),
 dbx_only('Auto Loader and streaming code'),
 table(['Topic', 'Advanced point'], [
  ['Triggers', '<code>availableNow</code> for incremental batch; <code>processingTime</code> for continuous micro-batches; real-time mode for lowest latency'],
  ['State store', 'Use the RocksDB state store for large stateful queries (aggregations, dedup, stream-stream joins)'],
  ['Watermarks', 'Bound state: <code>withWatermark("event_time", "30 minutes")</code> before windowed aggregations and dropDuplicates'],
  ['Exactly-once', 'Checkpoint + Delta sink = exactly-once results; foreachBatch must be idempotent (MERGE, or txnAppId/txnVersion)'],
  ['Change Data Feed', '<code>readChangeFeed</code> on a Delta table streams row-level inserts, updates and deletes downstream'],
  ['Kafka / Kinesis', 'Native connectors; keep raw payloads in bronze, parse into typed silver'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('performance', 'Performance and Layout', [
 table(['Technique', 'What it does', 'How'], [
  ['Liquid clustering', 'Clusters data by keys incrementally; keys can change', '<code>CREATE TABLE ... CLUSTER BY (customer_id, order_date)</code> or <code>CLUSTER BY AUTO</code>'],
  ['Photon', 'Vectorised C++ engine for SQL and DataFrames', 'On by default for SQL warehouses and serverless; enable on job clusters'],
  ['Predictive Optimization', 'Automatic OPTIMIZE, VACUUM, ANALYZE for UC managed tables', '<code>ALTER CATALOG prod ENABLE PREDICTIVE OPTIMIZATION</code>'],
  ['Deletion vectors', 'Deletes and updates without rewriting whole files', 'Default for new tables; purge with REORG ... APPLY (PURGE)'],
  ['Data skipping', 'Min/max stats per file skip irrelevant data', 'Put filter columns among the first 32 columns, or set delta.dataSkippingStatsColumns'],
  ['Adaptive Query Execution', 'Re-optimises joins and partitions at runtime', 'On by default; handles skew and coalesces small partitions'],
  ['Broadcast joins', 'Avoids shuffling the big side', '<code>F.broadcast(dim)</code> for small dimensions'],
  ['Disk cache', 'Caches remote files on local SSDs', 'Automatic on supported instance types'],
  ['Partitioning', 'Only for very large tables with low-cardinality keys (e.g. date)', 'Prefer liquid clustering for new tables'],
 ]),
 pre('''
CREATE TABLE prod_sales.silver.orders (
  order_id BIGINT GENERATED ALWAYS AS IDENTITY,
  customer_id STRING, order_date DATE, amount DECIMAL(12,2), status STRING,
  CONSTRAINT positive_amount CHECK (amount > 0)
) CLUSTER BY (customer_id, order_date);

OPTIMIZE prod_sales.silver.orders;               -- clusters new data incrementally
ANALYZE TABLE prod_sales.silver.orders COMPUTE STATISTICS FOR ALL COLUMNS;'''),
 dbx_only('Databricks table DDL'),
 p('Maintenance (OPTIMIZE, VACUUM, Predictive Optimization) is covered in detail in section 33 of the <a href="Spark Databricks Reference.html" style="color: #a93366; font-weight: 700;">Spark &amp; Databricks</a> guide.'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('ops', 'Jobs, Asset Bundles and CI/CD', [
 p('<strong>Databricks Asset Bundles</strong> describe jobs, pipelines and their settings as YAML in Git, so the same project deploys to dev, test and prod with one command.'),
 pre('''
# databricks.yml
bundle:
  name: sales_pipeline

targets:
  dev:
    mode: development
    workspace: { host: https://dev-workspace.cloud.databricks.com }
  prod:
    mode: production
    workspace: { host: https://prod-workspace.cloud.databricks.com }
    run_as: { service_principal_name: sales-platform-sp }

resources:
  jobs:
    daily_sales:
      name: daily_sales
      schedule: { quartz_cron_expression: "0 0 2 * * ?", timezone_id: Asia/Kolkata }
      tasks:
        - task_key: ingest
          notebook_task: { notebook_path: ./src/ingest.py }
        - task_key: scd2_customers
          depends_on: [{ task_key: ingest }]
          notebook_task: { notebook_path: ./src/scd2_customers.py }
          max_retries: 2
      email_notifications: { on_failure: [data-oncall@example.com] }'''),
 pre('''
databricks bundle validate
databricks bundle deploy --target prod
databricks bundle run daily_sales --target prod'''),
 dbx_only('Asset Bundle configuration'),
 table(['Practice', 'Why'], [
  ['Run production as a service principal', 'Jobs do not break when people leave; least privilege'],
  ['Job clusters or serverless, not all-purpose clusters', 'Cheaper, isolated, reproducible'],
  ['Cluster policies', 'Limit instance types, enforce tags and auto-termination'],
  ['Secrets in secret scopes or UC connections', 'No credentials in notebooks or Git'],
  ['Repair runs', 'Re-run only failed tasks of a job'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('sharing', 'Sharing, Federation and AI', [
 table(['Feature', 'What it does', 'Example'], [
  ['Delta Sharing', 'Share live tables with other organisations or platforms without copying', '<code>CREATE SHARE partner_share; ALTER SHARE partner_share ADD TABLE prod_sales.gold.daily_revenue;</code>'],
  ['Lakehouse Federation', 'Query external databases (PostgreSQL, SQL Server, Snowflake, BigQuery…) through UC', '<code>CREATE FOREIGN CATALOG pg USING CONNECTION pg_conn OPTIONS (database \'crm\');</code>'],
  ['UniForm', 'Delta tables readable as Iceberg by other engines', '<code>TBLPROPERTIES (\'delta.universalFormat.enabledFormats\' = \'iceberg\')</code>'],
  ['Mosaic AI Vector Search', 'Vector index kept in sync with a Delta table', 'RAG over governed data'],
  ['Model Serving', 'Serve ML models and foundation models behind endpoints', 'Real-time scoring, LLM endpoints'],
  ['MLflow', 'Experiment tracking, model registry in UC', '<code>mlflow.register_model(..., "prod_ml.models.churn")</code>'],
  ['AI Functions', 'Call models from SQL', '<code>SELECT ai_query(\'endpoint\', text) FROM reviews</code>'],
 ]),
 dbx_only('Sharing and federation examples'),
]))

# ------------------------------------------------------------------------------------------------ 9
from dbx_roadmap import BLOCKS as ROADMAP
S.append(('study-map', 'Advanced Topics Study Map', ROADMAP))

S.append(('quick-reference', 'Quick Reference', [
 h3('Unity Catalog commands'),
 table(['Task', 'Command'], [
  ['Create catalog / schema', '<code>CREATE CATALOG c;</code> · <code>CREATE SCHEMA c.s;</code>'],
  ['Grant read on a schema', '<code>GRANT USE CATALOG ON CATALOG c TO `g`; GRANT USE SCHEMA, SELECT ON SCHEMA c.s TO `g`;</code>'],
  ['Show grants', '<code>SHOW GRANTS ON TABLE c.s.t;</code>'],
  ['External location', '<code>CREATE EXTERNAL LOCATION l URL \'s3://…\' WITH (STORAGE CREDENTIAL cred);</code>'],
  ['Volume', '<code>CREATE VOLUME c.s.v;</code> → path <code>/Volumes/c/s/v/</code>'],
  ['Row filter', '<code>ALTER TABLE t SET ROW FILTER f ON (col);</code>'],
  ['Column mask', '<code>ALTER TABLE t ALTER COLUMN col SET MASK f;</code>'],
  ['Tag a column', '<code>ALTER TABLE t ALTER COLUMN col SET TAGS (\'pii\' = \'email\');</code>'],
  ['Table owner', '<code>ALTER TABLE t OWNER TO `g`;</code>'],
 ]),
 h3('Delta and table commands'),
 table(['Task', 'Command'], [
  ['Upsert', '<code>MERGE INTO t USING s ON … WHEN MATCHED … WHEN NOT MATCHED …</code>'],
  ['History / time travel', '<code>DESCRIBE HISTORY t;</code> · <code>SELECT * FROM t VERSION AS OF 5;</code>'],
  ['Undo a bad load', '<code>RESTORE TABLE t TO VERSION AS OF 5;</code>'],
  ['Compact / cluster', '<code>OPTIMIZE t;</code>'],
  ['Clean old files', '<code>VACUUM t;</code> (default 7 days)'],
  ['Change Data Feed', '<code>SET TBLPROPERTIES (delta.enableChangeDataFeed = true)</code> · <code>table_changes(\'t\', 5)</code>'],
  ['Clone for testing', '<code>CREATE TABLE t_dev SHALLOW CLONE t;</code>'],
  ['Details / size', '<code>DESCRIBE DETAIL t;</code>'],
  ['Constraint', '<code>ALTER TABLE t ADD CONSTRAINT c CHECK (amount > 0);</code>'],
 ]),
 h3('Which feature for which need'),
 table(['Need', 'Use', 'Instead of'], [
  ['Incremental file ingestion', 'Auto Loader / read_files streaming table', 'Listing folders yourself'],
  ['SCD2 from a CDC feed', 'Lakeflow AUTO CDC … STORED AS SCD TYPE 2', 'Hand-written MERGE logic'],
  ['SCD2 from snapshots in a job', 'Delta MERGE with union pattern + row hash', 'Delete-and-reload'],
  ['Data quality in pipelines', 'Expectations', 'Separate validation jobs'],
  ['Data layout for new tables', 'Liquid clustering / CLUSTER BY AUTO', 'Partitioning + ZORDER'],
  ['Table maintenance', 'Predictive Optimization', 'Scheduled OPTIMIZE/VACUUM jobs'],
  ['Row/column security', 'Row filters, column masks, governed tags', 'Many secured views'],
  ['Share data externally', 'Delta Sharing', 'File exports'],
  ['Query other databases', 'Lakehouse Federation', 'Copy pipelines for occasional queries'],
  ['Deploy jobs to environments', 'Asset Bundles', 'Manual UI configuration'],
  ['BI SQL', 'Serverless SQL warehouse', 'All-purpose clusters'],
  ['Cost visibility', 'system.billing.usage + tags', 'Guessing from invoices'],
 ]),
 h3('Renamed features (old name → current)'),
 table(['Old name', 'Current name'], [
  ['Delta Live Tables (DLT)', 'Lakeflow Declarative Pipelines'],
  ['APPLY CHANGES INTO', 'AUTO CDC'],
  ['Databricks Workflows', 'Lakeflow Jobs'],
  ['Hive metastore tables', 'Unity Catalog tables (migrate with SYNC / UCX)'],
  ['dbx / DBFS mounts', 'Asset Bundles / UC volumes and external locations'],
 ]),
]))

CODE = '<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px; overflow-wrap: anywhere;">'
sections = [(i, t, [b.replace('<code>', CODE) for b in blocks]) for i, t, blocks in S]
make_page(ROOT, 'Databricks Advanced Reference.html', 'Data Engineering', 'Databricks Advanced',
          'Unity Catalog governance with code, SCD Type 2 two ways (tested Delta MERGE and Lakeflow AUTO CDC), declarative pipelines, advanced streaming, performance, Asset Bundles, sharing and a quick-reference table.',
          sections, 'B')
print('written', len(sections), 'sections')
