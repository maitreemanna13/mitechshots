"""Study map section for the Databricks Advanced card: 2–3 line explanation + small example per topic.
Examples are illustrative and were not executed."""
from docmerge import h3, table, note

H, M, L = 'High', 'Medium', 'Low'

def c(x):
    return f'<code>{x}</code>'

def t(title, rows):
    return [h3(title), table(['Topic', 'What it is and why it matters', 'Example', 'Priority'],
                             [[f'<strong style="overflow-wrap: normal; word-break: normal;">{a}</strong>', b, ex, pr] for a, b, ex, pr in rows])]

BLOCKS = [note('Examples are short illustrations for learning; they follow Databricks syntax but were not executed. Replace table and path names with your own.')]

BLOCKS += t('1. Advanced Delta Lake', [
 ('Transaction log', 'Every write adds a JSON commit file to <code>_delta_log</code>; every 10 commits a Parquet checkpoint summarises the table state. Readers replay the latest checkpoint plus newer commits, which is how Delta gives ACID and time travel on plain files.', c('DESCRIBE HISTORY sales.orders;') + '<br>Files: <code>…010.checkpoint.parquet</code>, <code>…011.json</code>', H),
 ('Optimistic concurrency', 'Writers read a snapshot, write new files, then try to commit; if another commit touched the same files first, the later writer fails with a conflict and retries. Blind appends almost never conflict; concurrent MERGE/UPDATE on the same data can.', 'Two jobs MERGE into the same date → one fails with <code>ConcurrentAppendException</code>. Fix: make them touch different files, or run them one after another', H),
 ('Change Data Feed', 'When enabled, Delta records row-level changes (insert, update_preimage, update_postimage, delete) per version. Downstream jobs read only what changed instead of rescanning the table.', c("ALTER TABLE silver.orders SET TBLPROPERTIES (delta.enableChangeDataFeed = true);") + '<br>' + c("SELECT * FROM table_changes('silver.orders', 12);"), H),
 ('Deletion vectors', 'DELETE/UPDATE/MERGE mark rows as removed in a small side file instead of rewriting the whole Parquet file, making writes much faster. The old bytes stay until files are rewritten, which matters for GDPR erasure.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.enableDeletionVectors' = true);") + '<br>' + c('REORG TABLE t APPLY (PURGE);'), H),
 ('Liquid clustering', 'Co-locates rows with similar key values so data skipping works, without fixed folder partitions. Clustering is incremental (only new data is clustered) and keys can be changed later without rewriting history.', c('CREATE TABLE gold.sales (...) CLUSTER BY (customer_id, sale_date);') + '<br>' + c('ALTER TABLE gold.sales CLUSTER BY (region);'), H),
 ('Automatic liquid clustering', 'Databricks watches query filters and chooses or changes clustering keys for you. It requires Unity Catalog managed tables with Predictive Optimization.', c('ALTER TABLE gold.sales CLUSTER BY AUTO;'), H),
 ('Predictive Optimization', 'Databricks decides when tables need OPTIMIZE, VACUUM and statistics, and runs them on serverless compute. Removes the need to schedule maintenance jobs for managed tables.', c('ALTER CATALOG prod ENABLE PREDICTIVE OPTIMIZATION;'), H),
 ('UniForm', 'Writes Iceberg metadata alongside Delta metadata, so Iceberg engines (Snowflake, Trino, Athena) read the same files. One copy of data, two formats.', c("ALTER TABLE gold.sales SET TBLPROPERTIES ('delta.universalFormat.enabledFormats' = 'iceberg');"), M),
 ('Column mapping', 'Maps logical column names to physical IDs, so renaming or dropping a column is a metadata change instead of a full rewrite. Also allows spaces and special characters in names.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name');") + '<br>' + c('ALTER TABLE t RENAME COLUMN cust TO customer_id;'), M),
 ('Schema evolution', 'Additive changes (new columns) can be merged automatically; type changes and renames need deliberate handling. Allow evolution in bronze, control it in silver and gold so bad source changes do not reach reports.', c('df.write.option("mergeSchema", "true").mode("append").saveAsTable("bronze.orders")'), H),
 ('Time travel + RESTORE', 'Query any retained version by number or timestamp, and roll a table back after a bad load. History is limited by VACUUM retention (7 days by default).', c("SELECT * FROM orders TIMESTAMP AS OF '2026-11-30';") + '<br>' + c('RESTORE TABLE orders TO VERSION AS OF 42;'), H),
 ('Shallow vs deep clone', 'A shallow clone copies only metadata and points to the source files (instant, cheap, good for testing). A deep clone copies the data too, so it is independent (backups, DR, migrations).', c('CREATE TABLE dev.orders SHALLOW CLONE prod.orders;') + '<br>' + c('CREATE TABLE dr.orders DEEP CLONE prod.orders;'), M),
 ('Managed vs external tables', 'Managed tables store data in UC-managed storage; Databricks controls layout and deletes files on DROP. External tables point at your own path; DROP removes only metadata. Managed is the recommended default.', c('CREATE TABLE s.t (id INT);') + ' (managed)<br>' + c("CREATE TABLE s.t (id INT) LOCATION 's3://bucket/t';") + ' (external)', H),
 ('Table features / protocol (added)', 'Features such as deletion vectors or column mapping raise the table\'s reader/writer protocol. Older Spark or external readers may then fail to read it, so check consumers before enabling.', c('DESCRIBE DETAIL t;') + ' → <code>minReaderVersion</code>, <code>tableFeatures</code>', M),
 ('Row tracking (added)', 'Gives every row a stable ID and commit version, which lets materialized views and change tracking work incrementally.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.enableRowTracking' = true);"), L),
])

BLOCKS += t('2. Spark and Performance', [
 ('Photon', 'A native C++ vectorised engine that runs Spark SQL and DataFrame operations much faster, especially scans, joins and aggregations. On by default for SQL warehouses and serverless; enable it on job clusters.', 'Job cluster setting: <code>"runtime_engine": "PHOTON"</code>', H),
 ('Catalyst optimizer', 'Turns your query into a logical plan, optimises it (predicate pushdown, column pruning, join reordering), then picks a physical plan. Reading the plan explains most performance surprises.', c('df.explain("formatted")'), H),
 ('Adaptive Query Execution', 'Re-plans at runtime using real shuffle statistics: switches to broadcast joins, coalesces small partitions and splits skewed ones. On by default since Spark 3.2.', c('spark.conf.get("spark.sql.adaptive.enabled")') + ' → true', H),
 ('Dynamic file pruning', 'When a fact table is joined to a filtered dimension, Databricks uses the dimension\'s join keys at runtime to skip fact files that cannot match.', c("... FROM fact f JOIN dim_date d ON f.date_key = d.date_key WHERE d.year = 2026"), M),
 ('Data skipping', 'Delta stores min/max statistics per file for the first 32 columns; filters on those columns skip whole files. Put filter columns early or choose them explicitly.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.dataSkippingStatsColumns' = 'order_date,customer_id');"), H),
 ('Predictive I/O', 'Photon features that speed up selective reads and make updates and deletes cheaper (using deletion vectors). Mostly automatic on supported compute.', 'Point lookups like <code>WHERE order_id = 123</code> on large tables run faster without extra indexes', M),
 ('Join strategies', 'Broadcast hash join ships a small table to every executor (no shuffle); sort-merge join shuffles and sorts both large sides; shuffle hash join hashes one side. Broadcasting small dimensions is the biggest easy win.', c('fact.join(F.broadcast(dim_store), "store_id")'), H),
 ('Skew handling', 'A few huge keys make one task run for hours. AQE splits skewed partitions automatically; for extreme cases add a random salt to the hot key and replicate the other side.', c('df.withColumn("salt", (F.rand() * 16).cast("int"))') + ' then join on <code>[key, salt]</code>', H),
 ('Memory management', 'Executor memory is shared between execution (joins, sorts) and storage (cache). When it runs out, Spark spills to disk, which is slow; spill usually means too few partitions or too little memory.', 'Spark UI → stage → "Spill (disk)"; fix with more partitions or larger workers', M),
 ('Spark UI', 'Jobs → stages → tasks shows where time goes. Look for one slow task (skew), large shuffle read/write, spill and GC time.', 'Stage with max task 40 min vs median 20 s → skewed key', H),
 ('Query Profile', 'The Databricks SQL view of an executed query: time and rows per operator, files read vs pruned, spill. The first place to look for slow SQL.', 'SQL editor → Query history → query → "See query profile"', M),
 ('Compute sizing', 'Start from data scanned and shuffle size: aim for 128–256 MB per task and enough cores to run tasks in a few waves. Use memory-optimised workers for big joins and caching.', '1 TB scan / 200 MB per task ≈ 5,000 tasks; with 160 cores ≈ 31 waves; double the cores to roughly halve the time', H),
 ('Disk caching', 'Copies remote Parquet/Delta files to local SSDs on first read, so repeated reads are fast. Automatic on suitable instance types; different from <code>df.cache()</code>.', c('spark.conf.set("spark.databricks.io.cache.enabled", "true")'), L),
 ('Small files', 'Thousands of tiny files slow every query. Prevent them with optimized writes and auto compaction, then compact with OPTIMIZE or Predictive Optimization.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.autoOptimize.optimizeWrite' = true, 'delta.autoOptimize.autoCompact' = true);"), H),
])

BLOCKS += t('3. Ingestion and Streaming', [
 ('Auto Loader internals', 'Auto Loader (<code>cloudFiles</code>) remembers which files it has processed in its checkpoint, so each file loads once, even across restarts. It infers and tracks the schema in <code>schemaLocation</code>.', c('spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")'), H),
 ('File notification mode', 'Instead of listing huge folders every run, Auto Loader subscribes to cloud storage events (SQS/SNS, Event Grid). Faster and cheaper when millions of files exist.', c('.option("cloudFiles.useNotifications", "true")'), M),
 ('Rescued data column', 'Values that do not match the schema (wrong type, unexpected field) go into <code>_rescued_data</code> as JSON instead of failing the stream or being lost.', c('SELECT _rescued_data FROM bronze.orders WHERE _rescued_data IS NOT NULL'), H),
 ('Structured Streaming', 'Treats a stream as an unbounded table processed in micro-batches. The checkpoint stores offsets and state, so a restarted query continues exactly where it stopped.', c('.writeStream.option("checkpointLocation", "/Volumes/c/s/v/_chk/orders").toTable("silver.orders")'), H),
 ('Watermarking', 'Tells Spark how late events may arrive; older state is dropped and later events are ignored. Without it, windowed aggregations and dedup keep state forever.', c('df.withWatermark("event_time", "30 minutes").groupBy(F.window("event_time", "5 minutes")).count()'), H),
 ('Stateful processing', 'Aggregations, dedup and custom logic keep state between micro-batches. <code>transformWithState</code> (Spark 4) gives full control: timers, TTL, multiple state variables.', c('df.dropDuplicatesWithinWatermark(["event_id"])'), M),
 ('Stream-stream joins', 'Joining two streams (e.g. ad impressions and clicks) needs watermarks on both and a time-range condition, so Spark knows when unmatched rows can be dropped.', c('imp.join(clk, F.expr("clk.ad_id = imp.ad_id AND clk.ts BETWEEN imp.ts AND imp.ts + INTERVAL 1 HOUR"))'), M),
 ('Stream-static joins', 'Enrich each event with a Delta dimension table. The static side is re-read every micro-batch, so dimension updates are picked up automatically.', c('events.join(spark.table("gold.dim_store"), "store_id")'), H),
 ('RocksDB state store', 'Stores streaming state in RocksDB on local disk instead of JVM memory, so large state (millions of keys) does not cause garbage-collection pauses or out-of-memory errors.', 'Spark config: set <code>stateStore.providerClass</code> to the RocksDB provider (on by default in many recent runtimes)', M),
 ('Exactly-once', 'Achieved by combining replayable sources, checkpoints, and a sink that commits atomically (Delta) or writes idempotently. Duplicates appear when foreachBatch writes are not idempotent.', 'Kafka → checkpoint → Delta table: a crash mid-batch re-runs the batch without duplicate rows', H),
 ('foreachBatch', 'Runs batch code on each micro-batch, typically a MERGE into a Delta table or writes to several sinks. Must be idempotent because a batch can be retried.', c('.writeStream.foreachBatch(lambda df, batch_id: upsert(df, batch_id))'), H),
 ('Lakeflow Connect', 'Managed ingestion connectors (Salesforce, Workday, SQL Server and more) with built-in CDC, landing data straight into UC tables without custom code.', 'Create an ingestion pipeline in the UI: source = SQL Server, target = <code>bronze</code> schema', M),
 ('CDC sequencing', 'CDC events can arrive out of order or duplicated. Order by a sequence number (LSN, timestamp), keep the latest per key, and apply deletes explicitly.', c('ROW_NUMBER() OVER (PARTITION BY id ORDER BY lsn DESC) = 1') + ' or <code>SEQUENCE BY lsn</code> in AUTO CDC', H),
])

BLOCKS += t('4. Lakeflow Declarative Pipelines (formerly DLT)', [
 ('Declarative pipelines', 'You declare tables as queries; the engine builds the dependency graph, runs them in order, retries, scales compute and tracks lineage. Less orchestration code to maintain.', c('CREATE OR REFRESH STREAMING TABLE silver.orders AS SELECT ... FROM STREAM(bronze.orders);'), H),
 ('Streaming tables', 'Append-style tables that process each new input row once. Ideal for ingestion and as targets of AUTO CDC.', c("CREATE OR REFRESH STREAMING TABLE bronze.orders AS SELECT * FROM STREAM read_files('/Volumes/c/s/landing/');"), H),
 ('Materialized views', 'Store the result of a query and keep it current; Databricks refreshes incrementally when possible, otherwise fully. Ideal for gold aggregates.', c('CREATE OR REFRESH MATERIALIZED VIEW gold.daily_sales AS SELECT order_date, SUM(amount) FROM silver.orders GROUP BY ALL;'), H),
 ('AUTO CDC', 'Applies a CDC feed to a target: upserts by key, applies deletes, and orders events by a sequence column so late or duplicate events are handled. Formerly APPLY CHANGES INTO.', c('AUTO CDC INTO silver.customers FROM STREAM(bronze.cdc) KEYS (id) SEQUENCE BY lsn'), H),
 ('AUTO CDC FROM SNAPSHOT', 'For sources that only give full snapshots (no change log): the pipeline compares each snapshot with the previous one and derives inserts, updates and deletes.', c('dp.create_auto_cdc_from_snapshot_flow(target="silver.products", source="bronze.products_snapshot", keys=["product_id"])'), M),
 ('SCD Type 1', 'Keeps only the latest version of each key, overwriting changes. Use for attributes where history does not matter (corrections, contact details).', c('... STORED AS SCD TYPE 1;'), H),
 ('SCD Type 2', 'Keeps full history: each change closes the old row and adds a new one with <code>__START_AT</code> / <code>__END_AT</code>. Can track history on selected columns only.', c('... STORED AS SCD TYPE 2 TRACK HISTORY ON (city, segment);'), H),
 ('Expectations', 'Data quality rules on a table: warn (keep row, record metric), DROP ROW, or FAIL UPDATE. Results appear in the pipeline UI and event log.', c('CONSTRAINT valid_amount EXPECT (amount > 0) ON VIOLATION DROP ROW'), H),
 ('Quarantine pattern', 'Instead of silently dropping bad rows, write them to a separate table with the reason, so they can be fixed and replayed.', 'Two tables from one source: <code>WHERE is_valid</code> → silver, <code>WHERE NOT is_valid</code> → quarantine', H),
 ('Event log', 'A Delta table recording every pipeline update: flows, row counts, expectation pass/fail, errors and lineage. Query it for monitoring and alerting.', c("SELECT * FROM event_log(TABLE(silver.orders)) WHERE event_type = 'flow_progress';"), M),
 ('Incremental refresh', 'Materialized views recompute only changed data when the query shape allows (aggregations, supported joins); otherwise they fall back to a full recompute.', 'Check the event log <code>planning_information</code> event to see whether a refresh was incremental', M),
])

BLOCKS += t('5. Unity Catalog and Governance', [
 ('UC architecture', 'One metastore per region holds catalogs → schemas → tables, views, volumes, functions and models. Permissions, lineage and audit work the same across every workspace attached to it.', 'Name every object fully: <code>prod_sales.gold.fact_orders</code>', H),
 ('Storage credentials', 'Wrap a cloud identity (AWS IAM role, Azure managed identity) so Databricks can reach storage without keys in notebooks. Admins create them once.', 'Catalog Explorer → External data → Credentials → AWS IAM role ARN', H),
 ('External locations', 'Bind a storage credential to a path, then grant READ FILES / CREATE EXTERNAL TABLE on it. All access to that path is governed and audited.', c("CREATE EXTERNAL LOCATION landing URL 's3://acme-landing/' WITH (STORAGE CREDENTIAL acme_role);"), H),
 ('Volumes', 'Governed storage for files (CSV, images, PDFs, model files) with the same permissions as tables. Replace DBFS mounts.', c('CREATE VOLUME prod_sales.bronze.landing;') + ' → <code>/Volumes/prod_sales/bronze/landing/</code>', H),
 ('Workspace bindings', 'Restrict a catalog to chosen workspaces, e.g. production data visible only from the prod workspace, even to users with grants.', 'Catalog → Workspaces tab → bind <code>prod_sales</code> to the prod workspace only', H),
 ('Row filters', 'A SQL function attached to a table that returns TRUE for rows the user may see. Applies in every tool and engine reading through UC.', c("ALTER TABLE t SET ROW FILTER region_filter ON (region);"), H),
 ('Column masks', 'A SQL function that returns the value a user may see, e.g. full email for privileged groups, masked for everyone else.', c('ALTER TABLE t ALTER COLUMN email SET MASK mask_email;'), H),
 ('ABAC', 'Attribute-based policies attach to governed tags rather than to tables, so any new table tagged <code>pii</code> is protected automatically. Scales to thousands of tables.', 'Policy: mask columns tagged <code>pii=email</code> unless the user is in <code>pii-readers</code>', H),
 ('Governed tags', 'Tags with a controlled list of allowed values and permissions on who can assign them, so classifications are consistent and trustworthy.', c("ALTER TABLE t ALTER COLUMN email SET TAGS ('pii' = 'email');"), H),
 ('Column-level lineage', 'UC records which source columns feed each target column for queries run on Databricks. Used for impact analysis and audits.', c("SELECT * FROM system.access.column_lineage WHERE target_table_full_name = 'prod.gold.revenue';"), H),
 ('System tables', 'Databricks-managed tables in the <code>system</code> catalog for audit logs, lineage, billing, compute and query history. The basis of monitoring and FinOps.', c('SELECT sku_name, SUM(usage_quantity) FROM system.billing.usage GROUP BY ALL;'), H),
 ('Data classification', 'Scans UC tables to detect likely PII (emails, phone numbers, IDs) and suggests tags for review.', 'Review suggested classifications in Catalog Explorer, then apply governed tags', M),
 ('Delta Sharing', 'Open protocol to share live tables with other organisations or platforms (even non-Databricks) without copying data.', c('CREATE SHARE partner; ALTER SHARE partner ADD TABLE prod.gold.daily_sales;'), M),
 ('Lakehouse Federation', 'Query external databases (PostgreSQL, SQL Server, Snowflake, BigQuery) through UC with the same permissions, without building ingestion first.', c("CREATE FOREIGN CATALOG crm USING CONNECTION pg_conn OPTIONS (database 'crm');"), M),
 ('Service principals', 'Non-human identities that own and run jobs and CI/CD. Jobs keep working when people leave, and permissions stay least-privilege.', 'Bundle setting: <code>run_as: { service_principal_name: etl-sp }</code>', H),
])

BLOCKS += t('6. Compute and Infrastructure', [
 ('Classic compute', 'Clusters run as VMs in your cloud account; you choose instance types and pay both Databricks DBUs and the cloud bill. Needed for custom networking or libraries not supported on serverless.', 'Job cluster: <code>node_type_id: "r6i.2xlarge"</code>, <code>num_workers: 8</code>', H),
 ('Serverless compute', 'Databricks manages the machines; compute starts in seconds and scales automatically. Less tuning, and often cheaper for spiky or short workloads.', 'Notebook or job compute selector → "Serverless"', H),
 ('Job compute', 'A cluster created for one job run and terminated afterwards. Cheaper DBU rate and isolated from other workloads compared with all-purpose clusters.', 'Production jobs: job clusters or serverless, never a shared all-purpose cluster', H),
 ('SQL warehouses', 'Compute dedicated to SQL and BI, with Photon, caching and concurrency scaling. Serverless warehouses start fast and stop when idle.', 'Power BI connects to a serverless SQL warehouse with auto-stop after 10 minutes', H),
 ('Standard vs dedicated access mode', 'Standard (formerly shared) isolates multiple users on one cluster with UC enforcement; dedicated (formerly single user) is assigned to one user or group and supports more features, such as some ML runtimes.', 'Team notebooks → standard; GPU ML training → dedicated', H),
 ('Compute policies', 'Rules that limit what users can create: instance types, maximum workers, mandatory tags, auto-termination. The main cost and governance control for classic compute.', c('"autotermination_minutes": {"type": "range", "maxValue": 60}'), H),
 ('Autoscaling', 'Adds workers when tasks queue and removes them when idle. Set min and max sensibly; streaming in declarative pipelines uses enhanced autoscaling.', c('"autoscale": {"min_workers": 2, "max_workers": 10}'), M),
 ('Instance pools', 'Keep idle, pre-started VMs so clusters start in seconds instead of minutes. Useful for frequent short jobs on classic compute.', 'Pool with <code>min_idle_instances: 2</code> shared by many job clusters', L),
 ('Spot instances', 'Use cheap spare cloud capacity for workers; keep the driver on-demand so a reclaim does not kill the job. Spark recomputes lost tasks.', c('"aws_attributes": {"first_on_demand": 1, "availability": "SPOT_WITH_FALLBACK"}'), M),
 ('Control vs compute plane', 'The control plane (Databricks account) hosts the UI, jobs and metadata; the compute plane runs data processing in your cloud account or in serverless. Data stays in your storage.', 'Security review: "where does our data go?" → processed on classic or serverless compute, stored in your storage', H),
 ('PrivateLink', 'Private network paths from users and clusters to the Databricks control plane, so traffic never crosses the public internet.', 'Front-end PrivateLink for users, back-end PrivateLink for clusters', M),
 ('Customer-managed VPC', 'Deploy workspace compute into your own VPC/VNet to control subnets, routing, firewalls and egress.', 'Workspace created with your VPC ID and private subnets', M),
 ('Customer-managed keys', 'Encrypt managed services and workspace storage with your own KMS keys, which you can rotate or revoke.', 'KMS key ARN configured for managed storage at workspace setup', M),
 ('Disaster recovery', 'Keep a secondary-region workspace ready via IaC, replicate data with deep clone or storage replication, and re-point jobs on failover. Define RPO and RTO per data tier.', 'Nightly <code>DEEP CLONE</code> of gold tables to the DR region + Terraform to rebuild jobs', M),
])

BLOCKS += t('7. Data Modelling and Analytics', [
 ('Medallion architecture', 'Bronze keeps raw data for replay, silver holds cleaned and conformed entities, gold holds business-ready models. Each layer has a clear contract and owner.', '<code>bronze.orders_raw</code> → <code>silver.orders</code> → <code>gold.fact_sales</code>', H),
 ('Data Vault 2.0', 'Hubs (business keys), links (relationships) and satellites (history) integrate many changing sources with full audit. Gold star schemas are built on top for users.', '<code>hub_customer</code>, <code>link_customer_account</code>, <code>sat_customer_details</code>', M),
 ('Dimensional modelling', 'Facts at a declared grain plus descriptive dimensions (a star schema) give fast, understandable analytics. Always write the grain down.', 'Grain: "one row per order line" for <code>fact_sales</code>', H),
 ('Conformed dimensions', 'The same customer, product and date dimensions reused by every fact, so numbers from different processes can be compared.', '<code>dim_customer</code> shared by sales, returns and support facts', H),
 ('Fact-to-fact joins', 'Joining two facts on a shared dimension multiplies rows (fan-out) and double counts. Aggregate each fact to the same grain first, then join (drill-across).', c('WITH s AS (SELECT cust, SUM(amt) AS sales ...), r AS (...) SELECT ... FROM s FULL JOIN r USING (cust)'), H),
 ('Metric views', 'Business metrics (revenue, margin) defined once in Unity Catalog and reused by dashboards, Genie and SQL, so everyone gets the same number.', 'Metric view <code>sales_metrics</code> with measure <code>revenue = SUM(amount)</code>', M),
 ('Semantic layer', 'A shared layer of business definitions over the data model, so "active customer" means the same in every tool.', 'Revenue defined once, used by Power BI and Genie', M),
 ('Materialized views', 'Precomputed gold datasets refreshed automatically; good for heavy aggregations read by many dashboards.', c('CREATE MATERIALIZED VIEW gold.mv_sales_by_month AS SELECT ...'), M),
 ('AI/BI dashboards', 'Native Databricks dashboards on SQL warehouses, governed by UC permissions.', 'Dashboard on <code>gold.fact_sales</code> shared with sales leadership', L),
 ('AI/BI Genie', 'Natural-language questions over a curated set of tables; works best with good table comments, metric views and example queries.', '"What was revenue by region last quarter?" → generated SQL + chart', M),
 ('Data mesh', 'Domains own and publish their data as products on a shared self-serve platform with federated governance.', 'Sales domain owns the <code>sales</code> catalog; the platform team owns UC, compute policies and CI/CD', M),
 ('Data products', 'Datasets with an owner, documentation, quality checks, SLAs and access rules, designed for reuse.', '<code>gold.customer_360</code> with an owner, a 07:00 freshness SLA and DQ checks', M),
])

BLOCKS += t('8. DevOps and Production', [
 ('Asset Bundles', 'Describe jobs, pipelines, permissions and settings as YAML in Git, then validate and deploy the same project to dev, test and prod targets.', c('databricks bundle deploy --target prod'), H),
 ('Databricks CLI', 'Command-line access to workspaces, jobs, UC and bundles; the basis of scripts and CI pipelines.', c('databricks jobs run-now 123'), M),
 ('Databricks SDK', 'Python, Java and Go libraries for automating the platform: create jobs, manage permissions, query system tables.', c('from databricks.sdk import WorkspaceClient; w = WorkspaceClient(); w.jobs.list()'), M),
 ('REST API', 'The HTTP API behind the CLI and SDK; used by external schedulers and tools.', c('POST /api/2.2/jobs/run-now {"job_id": 123}'), L),
 ('Terraform', 'Infrastructure as code for workspaces, UC objects, permissions and cluster policies; common for platform teams.', c('resource "databricks_catalog" "sales" { name = "prod_sales" }'), H),
 ('Git folders', 'Connect a workspace folder to a Git repository so notebooks and code are versioned, reviewed and branched.', 'Workspace → Git folder → clone <code>github.com/acme/sales-pipeline</code>', H),
 ('CI/CD', 'On every pull request: lint, unit tests, <code>bundle validate</code>. On merge: deploy to test, run integration tests, then promote to prod.', 'GitHub Actions: <code>pytest</code> → <code>databricks bundle deploy -t test</code>', H),
 ('Lakeflow Jobs', 'Production orchestration: tasks with dependencies, retries, schedules or file-arrival triggers, alerts and repair runs. Formerly Workflows.', 'Job: ingest → transform → quality check → refresh dashboard', H),
 ('Task values', 'Pass small values (counts, dates, flags) from one task to downstream tasks.', c('dbutils.jobs.taskValues.set(key="rows", value=1200)'), M),
 ('Job parameters', 'One job definition reused for many sources or dates by passing parameters at run time.', 'Run with <code>run_date = 2026-12-01</code>; tasks read it as <code>{{job.parameters.run_date}}</code>', H),
 ('For each task', 'Runs a nested task once per item in a list, in parallel, e.g. one load per source table.', 'Input <code>["orders", "customers", "products"]</code> → 3 parallel ingest runs', M),
 ('Repair runs', 'Re-run only the failed tasks (and their downstream tasks) of a job run, keeping successful results.', 'Job run page → "Repair run"', M),
 ('Unit + integration tests', 'Unit-test pure transformation functions with pytest and a local SparkSession; integration-test the pipeline on sample data in a test workspace.', c('def test_clean(spark): assert clean(sample_df).count() == 3'), H),
 ('Environment promotion', 'The same code and bundle deployed to separate dev, UAT and prod targets, each with its own catalog (e.g. <code>dev_sales</code>, <code>prod_sales</code>) and service principal.', c('databricks bundle deploy -t uat && databricks bundle deploy -t prod'), H),
])
BLOCKS.append(note('Naming check: the deployment tool is documented as <strong>Databricks Asset Bundles</strong>; if you see another name, confirm it against the current Databricks docs before quoting it in an interview.'))

BLOCKS += t('9. AI and Generative AI', [
 ('Mosaic AI', 'Databricks\' umbrella for building, serving, evaluating and governing AI, all on Unity Catalog data and permissions.', 'RAG app: Vector Search + Model Serving + MLflow evaluation', M),
 ('Vector Search', 'A vector index that stays in sync with a Delta table: new or changed rows are embedded and indexed automatically. Used for semantic search and RAG.', c('index.similarity_search(query_text="refund policy", columns=["chunk"], num_results=5)'), H),
 ('Feature Store', 'Feature tables in UC reused across models, with point-in-time joins for training and online serving for low-latency inference.', c('FeatureLookup(table_name="ml.customer_features", lookup_key="customer_id")'), M),
 ('MLflow', 'Tracks experiments, registers models in UC, evaluates models and LLM apps, and traces agent calls.', c('mlflow.register_model("runs:/&lt;run_id&gt;/model", "prod_ml.models.churn")'), H),
 ('Model Serving', 'Deploys ML models and foundation models as scalable REST endpoints with autoscaling and monitoring.', c('POST /serving-endpoints/churn/invocations {"dataframe_records": [...]}'), M),
 ('Agent Framework', 'Tools to build agents that call functions and query enterprise data, evaluate them with judges, and deploy them with review apps.', 'Agent with a UC function tool <code>get_order_status(order_id)</code>', M),
 ('AI Gateway', 'Central controls on model endpoints: rate limits, usage tracking, payload logging and guardrails.', 'Limit an endpoint to 100 requests per minute per user; log requests to a UC table', M),
 ('AI Functions (added)', 'Call models directly from SQL for classification, extraction, summarisation and translation at scale.', c("SELECT ai_classify(review, ARRAY('positive', 'negative')) FROM reviews;"), M),
])

BLOCKS += t('10. Enterprise Architecture and Cost', [
 ('Metadata-driven framework', 'A config table lists sources, targets, load types and keys; one generic, tested pipeline reads it. Adding a source becomes a config row, not new code.', c("INSERT INTO ctl.ingest_config VALUES ('crm', 'customers', 'incremental', 'customer_id', 'updated_at');"), H),
 ('Multi-workspace design', 'Separate workspaces per environment (and sometimes per domain) for isolation, all attached to one regional metastore with workspace bindings.', '<code>dev</code>, <code>uat</code>, <code>prod</code> workspaces; prod catalogs bound to prod only', H),
 ('Multi-account cloud setup', 'Separate cloud accounts for prod, non-prod, security and logging limit the blast radius and simplify compliance.', 'AWS Organizations: <code>data-prod</code>, <code>data-dev</code>, <code>security</code>, <code>log-archive</code>', M),
 ('Data observability', 'Monitor freshness, volume, schema and distribution changes on key tables and alert owners before users notice.', 'Alert if <code>gold.fact_sales</code> is not updated by 07:00 or its row count drops 30%', H),
 ('Reconciliation', 'Compare source and target with counts, sums and row hashes; counts alone can hide wrong values.', c('SELECT COUNT(*), SUM(amount), SUM(xxhash64(*)) FROM t'), H),
 ('Disaster recovery', 'Agree RPO and RTO per data tier, replicate critical tables to another region, and keep jobs and permissions in IaC so they can be rebuilt.', 'Tier 1 gold: deep clone hourly to DR; sandbox: no DR', H),
 ('Cost attribution', 'Tag compute by team or project and query <code>system.billing.usage</code> to charge back DBU cost.', c("SELECT custom_tags['team'], SUM(usage_quantity) FROM system.billing.usage GROUP BY 1;"), H),
 ('FinOps', 'Budgets, compute policies, serverless where it is cheaper, auto-termination and regular reviews of the biggest jobs.', 'Monthly review: top 10 jobs by DBUs, idle clusters, oversized warehouses', H),
 ('Workload isolation', 'Separate compute for ETL, streaming and BI, so a heavy batch never slows dashboards.', 'Streaming on its own job cluster; BI on a dedicated SQL warehouse', H),
 ('Regulatory compliance', 'BCBS 239, GDPR/DPDP and PCI DSS require lineage, masking, audit logs, retention and erasure procedures you can evidence.', 'Audit query: who read PII tables last month (<code>system.access.audit</code>)', H),
 ('Data contracts', 'Producers and consumers agree schema, meaning, quality rules and freshness SLAs; breaking changes need notice and versioning.', 'Contract YAML in Git, checked in CI before a schema change merges', H),
 ('Historical backfill', 'Reprocess a date range into the same tables with an idempotent MERGE, in chunks, without touching the live pipeline.', 'Job parameters <code>start_date=2025-01-01</code>, <code>end_date=2025-12-31</code>, looped per month', H),
 ('Data retention', 'Retention per table (log and file retention, archival tiers) plus deletion procedures for erasure requests.', c("ALTER TABLE t SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = 'interval 30 days');"), H),
])
