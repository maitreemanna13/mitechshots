"""Medallion architecture, its layers and tools, and how data reaches the landing zone from the edge."""
from docmerge import *

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

MEDALLION = ('medallion', 'Medallion Architecture and Data Layers', [
 p('The <strong>medallion architecture</strong> organises a lake or lakehouse into layers of increasing quality: <strong>bronze</strong> (raw), <strong>silver</strong> (cleaned and conformed) and <strong>gold</strong> (business-ready). Databricks popularised the name, but the idea is older and platform-neutral: warehouses have long used staging, integration and mart layers, and Snowflake, Fabric, BigQuery and AWS lakes use the same layering under other names.'),
 p('It is a <strong>design pattern, not a product</strong>. Each layer has a clear contract: what it contains, who writes it, who may read it, and what quality it guarantees. That contract is what makes data traceable, replayable and trustworthy.'),
 pre('''
SOURCES  ->  LANDING  ->  BRONZE  ->  SILVER  ->  GOLD  ->  SERVING (BI, APIs, ML, AI)

         SOURCES          LANDING          BRONZE           SILVER           GOLD
         databases, SaaS, files exactly    raw history,     cleaned, typed,  business models,
         devices, events, as delivered,    append-only,     deduplicated,    KPIs, star
         files, APIs      short-lived      + load metadata  conformed keys   schemas

quality  unknown          unknown          as the source    validated        certified
users    source teams     ingestion jobs   engineers        engineers, DS    analysts, BI'''),
 h3('Every layer at a glance'),
 table(['Layer', 'Purpose', 'Typical contents', 'Write pattern', 'Retention'], [
  ['<strong>Edge / source</strong>', 'Where data is produced and first collected', 'OLTP databases, SaaS apps, IoT devices, logs, partner files', 'Owned by source teams', 'Source-defined'],
  ['<strong>Landing</strong>', 'A safe drop zone for files exactly as delivered', 'CSV, JSON, XML, Avro, Parquet, zip files, CDC batches', 'Write once by ingestion tools; never edited', 'Days to weeks, then deleted or archived'],
  ['<strong>Bronze</strong> (raw)', 'An immutable, queryable copy of every source', 'Source columns, often as strings, plus load metadata and rescued bad records', 'Append-only', 'Long: it is the replay point'],
  ['<strong>Silver</strong> (cleaned, conformed)', 'One trusted, deduplicated version of each business entity', 'Typed, validated, deduplicated tables; SCD history; conformed keys; personal data protected', 'MERGE / upsert', 'Long'],
  ['<strong>Gold</strong> (curated)', 'Answers to business questions', 'Star schemas, aggregates, KPIs, wide feature tables, data products', 'Overwrite or MERGE per partition', 'As the business needs'],
  ['<strong>Serving</strong> (optional)', 'Fast delivery to tools and applications', 'Semantic models, metric views, caches, low-latency stores, vector indexes', 'Refreshed from gold', 'Rebuildable'],
 ]),
 h3('Why each layer matters'),
 tiles([
  ('Landing: decouples delivery from processing', 'Sources can deliver at any time, in any format, even when pipelines are down. Nothing is lost if a job fails, and files can be checked (checksums, manifests, virus scans) before anyone reads them.'),
  ('Bronze: the system of record for replay', 'Because bronze keeps everything exactly as received, a bug in silver logic is fixed by reprocessing bronze, not by asking the source to resend months of data. It is also the audit evidence of what the source actually sent.'),
  ('Silver: one version of the truth per entity', 'Data quality, deduplication, type casting, standardisation and joins across sources happen once here, so every consumer inherits the same rules instead of reinventing them.'),
  ('Gold: speed and meaning for the business', 'Modelled for the question, pre-aggregated, documented and certified. BI stays fast and metrics mean the same in every report.'),
 ]),
 h3('What each layer does, in detail'),
 table(['Concern', 'Bronze', 'Silver', 'Gold'], [
  ['Schema', 'Source schema; schema evolution allowed; often everything as string', 'Enforced, typed, documented', 'Business-friendly names, stable contract'],
  ['Quality', 'None applied: keep bad records (rescued or corrupt column)', 'Expectations: not null, ranges, referential checks; failures quarantined', 'Reconciled totals, certified metrics'],
  ['Duplicates', 'Kept, because they are what the source sent', 'Removed: latest version per key', 'None'],
  ['History', 'Every delivery appended', 'SCD Type 1 or 2 per attribute', 'Snapshots and facts as modelled'],
  ['Organised by', 'Source system', 'Business entity (customer, order, product)', 'Business use or domain (sales, finance)'],
  ['Personal data', 'Restricted access; encrypted', 'Masked, tokenised or separated', 'Only what the use case needs'],
  ['Who reads', 'Data engineers', 'Engineers, data scientists, power users', 'Analysts, BI, apps, executives'],
  ['Typical modelling', 'None', '3NF, Data Vault or cleaned source shape', 'Kimball star schemas, wide tables, aggregates'],
 ]),
 h3('Tools used in each layer'),
 table(['Layer', 'Databricks', 'Snowflake', 'Open source'], [
  ['Landing', 'Unity Catalog volumes, cloud storage', 'Internal or external stages', 'MinIO, HDFS'],
  ['Into bronze', 'Auto Loader, Lakeflow Connect, COPY INTO', 'Snowpipe, Snowpipe Streaming, COPY INTO, Openflow', 'Kafka Connect, NiFi, Airbyte, Debezium'],
  ['Bronze to silver', 'Lakeflow Declarative Pipelines, Spark jobs, MERGE', 'Dynamic Tables, Streams and Tasks, Snowpark', 'Spark, Flink, dbt'],
  ['Silver to gold', 'Declarative Pipelines, dbt, Databricks SQL, materialized views', 'Dynamic Tables, dbt', 'dbt, Trino, Spark'],
  ['Serving', 'Databricks SQL, metric views, Lakebase, Vector Search', 'Semantic views, Cortex Search', 'Superset, Cube'],
  ['Quality', 'Declarative Pipelines expectations, Lakehouse Monitoring', 'Data metric functions', 'Great Expectations, Soda, dbt tests'],
  ['<span style="white-space: nowrap;">Orchestration</span>', 'Lakeflow Jobs', 'Tasks', 'Airflow, Dagster'],
 ]),
 h3('The same layers on the cloud platforms'),
 table(['Layer', 'AWS', 'Azure / Fabric', 'Google Cloud'], [
  ['Landing', 'S3', 'ADLS Gen2, OneLake Files', 'Cloud Storage'],
  ['Into bronze', 'Glue, Firehose, DMS, AppFlow', 'Data Factory, Fabric pipelines, Mirroring, Eventstream', 'Datastream, Dataflow, BigQuery Data Transfer Service'],
  ['Bronze to silver', 'Glue, EMR', 'Databricks, Fabric Spark, Data Factory data flows', 'Dataproc, Dataflow, BigQuery SQL, Dataform'],
  ['Silver to gold', 'Redshift, Glue, dbt', 'Fabric Warehouse, Synapse, dbt', 'BigQuery, Dataform, dbt'],
  ['Serving', 'Redshift, Athena, QuickSight, OpenSearch', 'Power BI semantic models (Direct Lake)', 'BigQuery BI Engine, Looker'],
  ['Quality', 'Glue Data Quality, Deequ', 'Purview data quality', 'Dataplex data quality'],
  ['<span style="white-space: nowrap;">Orchestration</span>', 'Step Functions, MWAA', 'Data Factory, Fabric pipelines', 'Cloud Composer, Workflows'],
 ]),
 note('Product names move quickly: Databricks renamed Delta Live Tables to Lakeflow Declarative Pipelines and Workflows to Lakeflow Jobs in 2025. Check the current name before an interview, but explain the role of the tool, which does not change.'),
 h3('Tested: a medallion pipeline end to end'),
 p('We dropped two JSON files into a landing folder. The second file contained a re-sent duplicate, an amount of <code>"abc"</code>, a truncated line, and a later update to order 1. Then we built each layer with PySpark and Delta Lake:'),
 pre('''
from pyspark.sql import functions as F, Window

# BRONZE: read everything as strings, keep bad lines, add load metadata
bronze = (spark.read
    .schema("order_id STRING, customer STRING, amount STRING, "
            "status STRING, updated_at STRING, _corrupt_record STRING")
    .option("columnNameOfCorruptRecord", "_corrupt_record")
    .option("recursiveFileLookup", "true")      # landing/orders/2026-11-07/*.json
    .json("/lake/landing/orders")
    .withColumn("_source_file", F.col("_metadata.file_name"))
    .withColumn("_ingested_at", F.current_timestamp()))
bronze.write.format("delta").mode("append").save("/lake/bronze/orders")

# SILVER: type, validate, quarantine, keep the latest version per key
br = spark.read.format("delta").load("/lake/bronze/orders")
typed = (br.filter("_corrupt_record IS NULL")
    .withColumn("order_id", F.col("order_id").cast("int"))
    .withColumn("amount", F.expr("try_cast(amount AS DECIMAL(10,2))"))
    .withColumn("updated_at", F.to_timestamp("updated_at")))

bad = typed.filter("amount IS NULL OR amount < 0")
bad.write.format("delta").mode("append").save("/lake/quarantine/orders")

w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())
silver = (typed.filter("amount IS NOT NULL AND amount >= 0")
    .withColumn("rn", F.row_number().over(w)).filter("rn = 1")
    .drop("rn", "_corrupt_record"))
silver.write.format("delta").mode("overwrite").save("/lake/silver/orders")

# GOLD: answer a business question
gold = (silver.groupBy("customer")
    .agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue")))
gold.write.format("delta").mode("overwrite").save("/lake/gold/customer_revenue")'''),
 table(['Layer', 'Rows', 'What happened'], [
  ['Landing', '2 files, 8 lines', 'Stored exactly as delivered'],
  ['Bronze', '8', 'Every line kept, including the duplicate and the truncated line, which sits in <code>_corrupt_record</code> with its source file name'],
  ['Quarantine', '1', 'Order 5 with amount "abc": <code>try_cast</code> returned NULL instead of failing the job'],
  ['Silver', '4', 'Duplicate of order 2 removed; order 1 shows its latest state, SHIPPED at 100.50'],
  ['Gold', '3 customers', 'C1: 2 orders, 145.50; C2: 1 order, 80.00; C3: 1 order, 300.00'],
 ]),
 p('<strong>A gotcha we hit:</strong> without <code>recursiveFileLookup</code>, reading <code>/lake/landing/orders</code> returned <strong>0 rows with no error</strong>, because the files were in a date subfolder that was not named <code>key=value</code>. Spark only discovers subfolders as partitions in that form. Always check row counts after a landing read.'),
 h3('On Databricks: declarative pipelines with expectations'),
 p('On Databricks the same flow is usually written as a Lakeflow Declarative Pipeline. Auto Loader picks up only new files, and expectations record, drop or fail on bad rows, with the results shown in the pipeline\'s event log:'),
 pre('''
import dlt                                   # also: from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dlt.table(comment="Raw orders, exactly as landed")
def bronze_orders():
    return (spark.readStream.format("cloudFiles")            # Auto Loader
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", "/Volumes/prod/landing/_schemas/orders")
        .option("cloudFiles.schemaEvolutionMode", "rescue")  # unknown fields -> _rescued_data
        .load("/Volumes/prod/landing/orders/")
        .select("*", F.col("_metadata.file_path").alias("_source_file"),
                F.current_timestamp().alias("_ingested_at")))

@dlt.table(comment="Clean orders")
@dlt.expect_or_drop("valid_amount", "amount IS NOT NULL AND amount >= 0")
@dlt.expect("has_customer", "customer IS NOT NULL")         # record only
def silver_orders_clean():
    return (dlt.read_stream("bronze_orders")
        .withColumn("amount", F.expr("try_cast(amount AS DECIMAL(10,2))")))

dlt.create_streaming_table("silver_orders")
# create_auto_cdc_flow was called apply_changes before 2025
dlt.create_auto_cdc_flow(target="silver_orders", source="silver_orders_clean",
                  keys=["order_id"], sequence_by=F.col("updated_at"),
                  stored_as_scd_type=1)

@dlt.table(comment="Revenue per customer")
def gold_customer_revenue():
    return (dlt.read("silver_orders").groupBy("customer")
        .agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue")))'''),
 h3('On Snowflake: stages, Snowpipe and Dynamic Tables'),
 pre('''
-- landing: an external stage over cloud storage
CREATE STAGE landing.orders_stage URL = 's3://acme-landing/orders/'
  STORAGE_INTEGRATION = s3_int FILE_FORMAT = (TYPE = JSON);

-- bronze: Snowpipe loads each new file as it arrives
CREATE TABLE bronze.orders (raw VARIANT, _source_file STRING, _ingested_at TIMESTAMP_LTZ);
CREATE PIPE bronze.orders_pipe AUTO_INGEST = TRUE AS
  COPY INTO bronze.orders
  FROM (SELECT $1, METADATA$FILENAME, CURRENT_TIMESTAMP() FROM @landing.orders_stage);

-- silver: a Dynamic Table keeps itself up to date
CREATE DYNAMIC TABLE silver.orders TARGET_LAG = '15 minutes' WAREHOUSE = transform_wh AS
SELECT raw:order_id::INT AS order_id, raw:customer::STRING AS customer,
       TRY_TO_DECIMAL(raw:amount::STRING, 10, 2) AS amount,
       raw:updated_at::TIMESTAMP_NTZ AS updated_at
FROM bronze.orders
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1;

-- gold
CREATE DYNAMIC TABLE gold.customer_revenue TARGET_LAG = '1 hour' WAREHOUSE = transform_wh AS
SELECT customer, COUNT(*) AS orders, SUM(amount) AS revenue FROM silver.orders GROUP BY customer;'''),
 h3('How to lay out the layers'),
 table(['Option', 'Example', 'Good for'], [
  ['Catalog or database per layer', '<code>prod_bronze.crm.customers</code>, <code>prod_silver.sales.orders</code>', 'Strict isolation and permissions per layer; central platform teams'],
  ['Schema per layer inside a domain catalog', '<code>sales.bronze_orders</code>, <code>sales.silver.orders</code>, <code>sales.gold.daily_revenue</code>', 'Data mesh: each domain owns its own three layers'],
  ['Storage account or bucket per layer', '<code>acme-prod-bronze</code>, <code>acme-prod-silver</code>', 'Separate keys, lifecycle rules and network rules per layer'],
 ]),
 p('Always separate <strong>environments</strong> (dev, test, prod) first and layers second. Grant users read access to gold by default, silver on request, and bronze to engineers only.'),
 h3('Variations you will meet'),
 table(['Variation', 'What it means'], [
  ['Other names', 'Raw / enriched / curated; staging / core / mart; raw / cleansed / conformed / presentation. Same idea.'],
  ['Fewer layers', 'Small or simple sources may go landing to silver directly, or skip a separate landing zone when Auto Loader or Snowpipe reads the delivery location. Keep bronze if you ever need replay or audit.'],
  ['More layers', 'A <em>platinum</em> or <em>serving</em> layer for semantic models, feature stores or APIs; a <em>sandbox</em> for experiments; a <em>quarantine</em> table beside silver.'],
  ['Streaming medallion', 'Every layer is a streaming table, so data flows from bronze to gold in seconds or minutes, with checkpoints providing exactly-once processing.'],
  ['Medallion and modelling', 'Medallion says <em>where</em> data sits; Kimball, Inmon and Data Vault say <em>how</em> it is modelled. A common enterprise combination is Data Vault or 3NF in silver and Kimball stars in gold.'],
 ]),
 h3('Common mistakes'),
 table(['Mistake', 'Why it hurts', 'Better'], [
  ['Cleaning data in bronze', 'The original is lost, so a bad rule cannot be undone', 'Bronze stays raw; clean in silver'],
  ['Silver tables that mirror each source', 'Every consumer still has to join and reconcile sources', 'Conform to business entities with shared keys'],
  ['Reports reading silver or bronze', 'Logic is duplicated and numbers disagree', 'BI reads gold or the semantic layer only'],
  ['One gold table per report request', 'Hundreds of near-duplicate tables', 'Reusable facts and dimensions, metrics in a semantic layer'],
  ['Copying every layer in full every run', 'Cost and runtime grow with history', 'Incremental processing: Auto Loader, streams, MERGE, Change Data Feed'],
  ['Treating layers as quality by name', '"Gold" means nothing without checks', 'Explicit tests and owners per table, shown in the catalog'],
 ]),
])

LANDING = ('landing', 'Edge, Ingestion and the Landing Zone', [
 p('Before the medallion layers begin, data has to travel from where it is produced, the <strong>edge</strong>, into the platform. This is where most real-world failures start: missing files, duplicates, half-written files, schema surprises, firewalls, and sources that cannot take extra load.'),
 h3('What the edge layer is'),
 p('The <strong>edge</strong> is everything outside the central platform that produces or first collects data: factory sensors and gateways, shop tills, mobile apps, branch servers, on-premise databases, partner SFTP servers and SaaS applications. In IoT architectures the edge also has its own compute, an <strong>edge gateway</strong>, which does useful work before sending anything:'),
 ul(['<strong>Buffering</strong> when the network drops, so no readings are lost (store and forward)',
     '<strong>Filtering and aggregating</strong>, for example sending one-minute averages instead of every 10 ms reading',
     '<strong>Protocol translation</strong> from OPC UA, Modbus or MQTT to HTTPS or Kafka',
     '<strong>Compression and encryption</strong> before data crosses the internet',
     '<strong>Local decisions</strong> such as stopping a machine, without waiting for the cloud']),
 table(['Edge tool', 'Platform'], [
  ['AWS IoT Greengrass, IoT Core, IoT SiteWise', 'AWS'],
  ['Azure IoT Edge, IoT Hub, IoT Operations', 'Azure'],
  ['Partner solutions (Google Cloud IoT Core was retired in 2023), then Pub/Sub', 'Google Cloud'],
  ['MQTT brokers (Mosquitto, EMQX, HiveMQ), Apache NiFi MiNiFi, Kafka at the edge', 'Open source and vendor-neutral'],
 ]),
 h3('Two meanings of "landing zone"'),
 table(['Term', 'What it is', 'Contains'], [
  ['<strong>Data landing zone</strong>', 'The first storage area where incoming data is dropped exactly as delivered, before bronze', 'Files and CDC batches in their original format'],
  ['<strong>Cloud landing zone</strong>', 'The secure, pre-built cloud foundation that everything runs on', 'Accounts or subscriptions per environment, network, identity, encryption keys, logging, guardrail policies'],
 ]),
 p('Both matter in an interview. Cloud landing zones are built with AWS Control Tower, the Azure landing zone accelerators (and Cloud Adoption Framework data landing zones), or the Google Cloud landing zone blueprints, usually as Terraform. Build it <strong>before</strong> any data arrives, because moving networks and permissions later is painful.'),
 h3('How data lands: the ingestion patterns'),
 table(['Pattern', 'How it works', 'Tools'], [
  ['File drop (push)', 'The source sends files to an SFTP server or storage bucket', 'AWS Transfer Family, Azure Blob SFTP, partner SFTP, AzCopy, gsutil and gcloud storage'],
  ['File pull', 'The platform fetches files or extracts on a schedule', 'Data Factory, Glue, Storage Transfer Service, DataSync, NiFi'],
  ['Database CDC', 'Changes are read from the transaction log, with no load on source tables', 'Debezium, AWS DMS, Datastream, Qlik Replicate, Oracle GoldenGate, Fivetran HVR, Lakeflow Connect, Fabric Mirroring, Snowflake Openflow'],
  ['Bulk database extract', 'Full or incremental queries by watermark column', 'Spark JDBC, Data Factory copy, Sqoop (legacy), Airbyte'],
  ['Event streaming', 'Applications publish events continuously', 'Kafka, Confluent, Amazon Kinesis and MSK, Azure Event Hubs, Google Pub/Sub'],
  ['SaaS APIs', 'Managed connectors call the vendor API incrementally', 'Fivetran, Airbyte, AppFlow, Lakeflow Connect (Salesforce, Workday and others), Data Factory connectors'],
  ['Offline transfer', 'Petabytes shipped on physical devices', 'AWS Snowball, Azure Data Box, Google Transfer Appliance'],
 ]),
 h3('Connecting the edge to the cloud'),
 table(['Need', 'AWS', 'Azure', 'Google Cloud'], [
  ['Private dedicated link from a data centre', 'Direct Connect', 'ExpressRoute', 'Cloud Interconnect'],
  ['Encrypted tunnel over the internet', 'Site-to-Site VPN', 'VPN Gateway', 'Cloud VPN'],
  ['Agent inside the private network', 'DMS replication instance, DataSync agent', 'Self-hosted integration runtime, on-premises data gateway', 'Datastream private connectivity'],
  ['Private access to storage', 'VPC endpoints, PrivateLink', 'Private endpoints', 'Private Service Connect'],
 ]),
 h3('How data should arrive in the landing zone'),
 step(1, 'Agree an ingestion contract per source.', 'Owner, format, schema, delivery frequency, file naming, expected volume, classification and retention. No contract, no onboarding.'),
 step(2, 'Use a predictable path.', '<code>landing/&lt;source&gt;/&lt;dataset&gt;/&lt;yyyy-mm-dd&gt;/&lt;file&gt;_&lt;timestamp&gt;.json</code>, so files are easy to find, replay and expire.'),
 step(3, 'Make "complete" explicit.', 'Write to a temporary name and rename, or send a <code>_SUCCESS</code> marker or manifest listing files, row counts and checksums. Never process a file still being written.'),
 step(4, 'Make it write-once.', 'Ingestion roles may add files but not change or delete them; object lock or immutability policies where audit requires it.'),
 step(5, 'Validate on arrival.', 'Checksum, row count against the manifest, file format, malware scan for external files. Move failures to a rejected folder and alert the source owner.'),
 step(6, 'Load into bronze incrementally and idempotently.', 'Auto Loader, Snowpipe or COPY INTO track which files were already loaded, so a re-run never loads a file twice.'),
 step(7, 'Expire the landing zone.', 'Once a file is safely in bronze, lifecycle rules delete or archive it after days or weeks. Landing is a buffer, not a store.'),
 h3('Tested: what happens when a load runs twice'),
 p('Jobs get re-run after failures, so loading from landing into bronze must be <strong>idempotent</strong>: a re-run must not load the same file again. We put two files of 5 rows each in a landing folder and compared a plain batch load with a streaming load that keeps a checkpoint:'),
 pre('''
# plain batch: no memory of what was loaded
spark.read.schema(schema).json("/lake/landing/orders") \
     .write.format("delta").mode("append").save("/lake/bronze/orders")

# incremental: the checkpoint records which files were processed
(spark.readStream.schema(schema).json("/lake/landing/orders")
     .writeStream.format("delta")
     .option("checkpointLocation", "/lake/_checkpoints/bronze_orders")
     .trigger(availableNow=True)        # process what is there, then stop
     .start("/lake/bronze/orders"))'''),
 table(['Run', 'Batch append', 'Stream with checkpoint'], [
  ['First run (10 rows landed)', '10', '10'],
  ['Same job again, no new files', '<strong>20: every row duplicated</strong>', '10: nothing reloaded'],
  ['After a third file with 3 rows', '-', '13: only the new file loaded'],
 ]),
 p('Managed tools give the same guarantee: <strong>Auto Loader</strong> (a streaming read with file tracking that scales to millions of files), Databricks and Snowflake <code>COPY INTO</code>, which skip files they have already loaded unless forced, and <strong>Snowpipe</strong>, which keeps load history per pipe:'),
 pre('''
COPY INTO prod_bronze.shop.orders
FROM '/Volumes/prod/landing/shop/orders/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('rescuedDataColumn' = '_rescued_data')
COPY_OPTIONS ('mergeSchema' = 'true');     -- 'force' = 'true' would reload everything'''),
 h3('Typical enterprise flow, end to end'),
 pre('''
 Factory sensors -> IoT Edge gateway -(MQTT/HTTPS)-> IoT Hub -> Event Hubs --+
 Oracle ERP ---- CDC (GoldenGate / Debezium) -----------------> Kafka ------+-> bronze (streaming)
 Salesforce ---- Fivetran / Lakeflow Connect ---------------------------------> bronze
 Partner CSVs -- SFTP (Transfer Family) -> s3://landing/partner/ -- Auto Loader -> bronze
                                              |
                       checksum, manifest, schema check, lifecycle expiry
 bronze -> silver (quality, dedupe, conform) -> gold (marts, KPIs) -> Power BI / APIs / ML'''),
])

FAQ_MEDALLION = [
 ['What is the medallion architecture?', 'Layers of increasing quality in a lakehouse: bronze keeps raw data, silver holds cleaned and conformed entities, gold holds business-ready models'],
 ['Why keep a bronze layer?', 'It is the replay point and audit record: fix silver logic and rebuild from bronze without asking the source to resend'],
 ['What is the difference between landing and bronze?', 'Landing holds files exactly as delivered and is short-lived; bronze is a queryable, append-only table of the same data with load metadata, kept long term'],
 ['What is a landing zone?', 'Either the first drop area for incoming data, or the secure cloud foundation of accounts, networks, identity and policies; know both meanings'],
 ['What is the edge layer?', 'Devices, sites and systems outside the platform where data is produced; edge gateways buffer, filter, translate and encrypt before sending'],
 ['Where do you apply data quality in medallion?', 'Silver: expectations validate rows and quarantine failures; bronze keeps everything; gold gets reconciliation and certification'],
 ['Is medallion the same as Kimball?', 'No. Medallion is about layers of refinement; Kimball is a modelling technique, usually used for gold'],
 ['How do you avoid loading a file twice?', 'Use tools that track loaded files, such as Auto Loader, COPY INTO or Snowpipe, or a streaming checkpoint'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_MEDALLION) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'styles':
            out += [MEDALLION, LANDING]
    return out
