"""Project walkthrough questions: model answers about 'your' architecture. Code tested in test_project.py
(PySpark 3.5, Delta Lake 3.2)."""
from docmerge import *
from architect_modelling import summary

def say(text):
    return summary([text])

CDF = '''
-- Enable once on the silver table
ALTER TABLE silver_orders SET TBLPROPERTIES (delta.enableChangeDataFeed = true);

-- Each run reads only what changed since the last processed version
SELECT order_id, amount, status, _change_type, _commit_version
FROM table_changes('silver_orders', 2);      -- 2 = last processed version + 1'''

TXN = '''
def write_batch(df, batch_id):
    (df.write.format("delta").mode("append")
       .option("txnAppId", "gold_daily_loader")   # stable id of this writer
       .option("txnVersion", batch_id)            # increasing batch number
       .saveAsTable("gold_daily"))

write_batch(day1, 1)
write_batch(day1, 1)    # retry after a failure: Delta skips it, no duplicates
write_batch(day2, 2)'''

RESTORE = '''
DESCRIBE HISTORY silver_orders;                       -- find the last good version
RESTORE TABLE silver_orders TO VERSION AS OF 4;       -- undo the bad load in seconds'''

PROJECT = ('project-questions', 'Project Walkthrough Questions', [
 p('After the theory, most architect interviews switch to <em>your</em> project: "explain your architecture", "why Databricks?", "what happens when a job fails?". Interviewers check that you really built it, that you understand <strong>why</strong> each choice was made, and that you know its weak points.'),
 p('The model answers below describe one realistic project: an <strong>enterprise lakehouse on Azure Databricks</strong> for a retailer with about 40 source systems. <strong>Replace every number, tool and example with your own</strong>. Interviewers follow up on details, and an answer you cannot defend hurts more than a simpler true one.'),
 h3('How to structure any project answer'),
 table(['Part', 'What to cover', 'Example'], [
  ['Context', 'Business goal, users, scale', '"Retail group, 40 sources, about 2 TB a day, 600 BI users, daily and near-real-time reporting"'],
  ['Architecture', 'Flow from source to consumer, in layers', 'Sources → ingestion → bronze/silver/gold → serving'],
  ['Your role', 'What you personally designed or built', '"I designed the ingestion framework and the governance model"'],
  ['Decisions', 'Two or three choices and why, with the alternative rejected', 'Delta over Parquet; Auto Loader over custom file listing'],
  ['Results', 'Measurable outcomes', '"Daily load from 6 hours to 90 minutes; 40% lower compute cost"'],
  ['Lessons', 'What you would do differently', '"Introduce data contracts earlier"'],
 ]),

 # ---------------------------------------------------------------- Q1
 h3('Q1. Explain your end-to-end architecture'),
 pre('''
 SOURCES              INGESTION                         LAKEHOUSE (ADLS Gen2 + Delta, Unity Catalog)
 SQL Server, Oracle   CDC (Lakeflow Connect)            BRONZE  raw, append-only, + load metadata
 SAP, Salesforce      managed connectors          --->          Auto Loader, schema tracking
 POS events, web      Event Hubs (Kafka API)            
 partner files        landing container + Auto Loader   
                                                           |
                                                           v
                                                        SILVER  cleansed, deduplicated, conformed,
                                                                SCD2 dimensions, DQ expectations
                                                           |
                                                           v
                                                        GOLD    star schemas, aggregates, features
                                                           |
                                                           v
   Power BI (SQL warehouses)  |  ML models (MLflow)  |  APIs  |  Delta Sharing to partners

 ORCHESTRATION: Lakeflow Jobs   CI/CD: Git + Databricks Asset Bundles   IaC: Terraform
 GOVERNANCE: Unity Catalog (access, lineage, tags)   MONITORING: system tables + alerts'''),
 table(['Layer', 'What we did', 'Why'], [
  ['Ingestion', 'CDC for databases, managed connectors for SaaS, Event Hubs for events, Auto Loader for files', 'One pattern per source type, driven by a config table'],
  ['Bronze', 'Raw data as delivered, append-only, with _source and _loaded_at', 'Replay and audit without asking sources to resend'],
  ['Silver', 'Typed, deduplicated, conformed keys, SCD2 for customer and product; bad rows quarantined', 'One clean version of each entity'],
  ['Gold', 'Star schemas per business process, aggregates for dashboards, feature tables for ML', 'Fast, business-friendly consumption'],
  ['Serving', 'Databricks SQL warehouses for Power BI; Delta Sharing for partners', 'Isolated compute per workload'],
  ['<span style="white-space: nowrap;">Governance</span>', 'Unity Catalog: catalogs per environment and domain, groups from Entra ID, PII tags with masks, automatic lineage', 'Security and audit in one place'],
  ['<span style="white-space: nowrap;">Operations</span>', 'Lakeflow Jobs with retries, Asset Bundles for deployment, Terraform for workspaces', 'Repeatable, reviewed changes'],
 ]),
 say('"We built a lakehouse on Azure Databricks with ADLS Gen2 and Delta Lake, organised in bronze, silver and gold layers and governed by Unity Catalog. About 40 sources come in through four patterns: CDC for databases, managed connectors for SaaS, Event Hubs for point-of-sale and web events, and Auto Loader for partner files. Silver holds cleansed, conformed entities with SCD2 history; gold holds star schemas and aggregates served to Power BI through SQL warehouses, plus feature tables for ML. Everything is orchestrated with Lakeflow Jobs, deployed through Git and Asset Bundles, and monitored through system tables and alerts. My part was the ingestion framework and the governance model."'),

 # ---------------------------------------------------------------- Q2
 h3('Q2. Why did you choose Databricks?'),
 p('Never answer "because the company already had it" alone. Show that you compared options against requirements:'),
 table(['Requirement', 'Why Databricks fitted'], [
  ['Mixed workloads: ETL, streaming, BI and ML on the same data', 'One platform and one copy of data for engineering, SQL analytics and ML (MLflow, feature tables)'],
  ['Open formats, no lock-in for storage', 'Data stays in our own ADLS account as Delta; readable by other engines, and as Iceberg through UniForm'],
  ['Large and semi-structured data', 'Spark scales out for TB-sized daily loads, JSON events and files'],
  ['Streaming and batch', 'Structured Streaming and Lakeflow Declarative Pipelines use the same tables and largely the same code'],
  ['Governance', 'Unity Catalog gives access control, tags, masking, row filters, lineage and audit for tables, files and models'],
  ['Azure fit', 'First-party Azure service, Entra ID integration, private networking'],
 ]),
 table(['Alternative', 'Why not chosen (in this project)'], [
  ['Snowflake', 'Excellent for SQL and BI, but our heavy Python, streaming and ML workloads and open-format requirement fitted Databricks better'],
  ['Microsoft Fabric / Synapse', 'Evaluated; at the time Databricks was more mature for large-scale engineering and ML'],
  ['Self-managed Spark (HDInsight, EMR)', 'More operations work; no Unity Catalog governance or serverless SQL'],
 ]),
 p('Also name the <strong>trade-offs</strong> honestly: cost needs active management (cluster policies, autoscaling, serverless, auto-stop on SQL warehouses), and teams need Spark skills. Mentioning how you controlled cost shows maturity.'),
 say('"We needed one platform for batch and streaming ETL, BI and ML on large, partly semi-structured data, with open formats in our own storage and strong governance. Databricks met all of those: Delta on ADLS, Spark for scale, SQL warehouses for Power BI, MLflow for ML and Unity Catalog for security and lineage. We compared Snowflake, which is excellent for SQL and BI but fitted our Python, streaming and ML-heavy workloads less well. The main trade-off is cost control, which we handled with cluster policies, serverless compute and monitoring through system billing tables."'),

 # ---------------------------------------------------------------- Q3
 h3('Q3. How do you handle incremental data?'),
 table(['Stage', 'Technique', 'How it works'], [
  ['Source databases', 'CDC', 'Read inserts, updates and deletes from the transaction log; no full extracts'],
  ['Sources without CDC', 'Watermark column', 'Load rows where updated_at > last stored watermark (tested in the design questions section)'],
  ['Files', 'Auto Loader', 'Tracks which files were processed in its checkpoint; only new files are read'],
  ['Bronze → silver', 'Structured Streaming with <code>availableNow</code>', 'Processes only new bronze data each run, then stops'],
  ['Silver → gold', 'Delta Change Data Feed', 'Reads row-level changes since the last processed version'],
  ['Applying changes', 'MERGE by business key', 'Upsert; SCD2 or apply-changes APIs for history; deletes applied from CDC flags'],
  ['Late data', 'Reprocess a rolling window', 'For example, recompute the last 3 days of gold aggregates each run'],
 ]),
 pre(CDF),
 table(['order_id', 'amount', 'status', '_change_type', '_commit_version'], [
  ['1', '100.00', 'NEW', 'update_preimage', '2'],
  ['1', '90.00', 'SHIPPED', 'update_postimage', '2'],
  ['3', '45.00', 'NEW', 'delete', '3'],
  ['4', '300.00', 'NEW', 'insert', '4'],
 ]),
 note('Tested on Delta Lake 3.2: after an update, a delete and an insert, the change feed returned exactly those changes, with before and after images of the update. Store the last processed version per consumer, or let a streaming read with <code>readChangeFeed</code> track it in its checkpoint.'),
 say('"We never reload full tables when we can avoid it. Databases come in through CDC, sources without CDC through a watermark column, and files through Auto Loader, which remembers processed files in its checkpoint. Bronze to silver runs as Structured Streaming with availableNow, so each run handles only new data, and silver to gold reads Delta Change Data Feed. Changes are applied with MERGE by business key, with SCD2 where history matters, and gold aggregates recompute a rolling window to absorb late data."'),

 # ---------------------------------------------------------------- Q4
 h3('Q4. How do you manage data quality?'),
 table(['Where', 'What we check', 'Tool', 'Action on failure'], [
  ['Ingestion', 'File arrived, schema matches the contract, row count in expected range', 'Auto Loader schema tracking, custom checks', 'Alert; hold the load'],
  ['Bronze → silver', 'Not null keys, valid types and ranges, valid codes, duplicates', 'Lakeflow expectations', 'Bad rows to a quarantine table; good rows continue'],
  ['Silver', 'Referential integrity, uniqueness of business keys', 'Expectations, dbt-style tests', 'Fail the update for critical rules'],
  ['Gold', 'Reconciliation to source totals, KPI movement within thresholds', 'SQL checks', 'Block publishing; notify the owner'],
  ['Over time', 'Freshness, volume and distribution drift', 'Databricks data quality monitoring, alerts', 'Incident with the owner'],
 ]),
 ul(['Rules are agreed with <strong>data owners</strong> and stored with the table, not hidden in code',
     'Severity decides the action: <em>warn</em>, <em>drop and quarantine</em>, or <em>fail</em>',
     'The <strong>quarantine pattern</strong> keeps bad rows for investigation instead of losing them; the medallion section shows a tested run where one corrupt row was quarantined and the rest loaded',
     'Quality results go into one table and a dashboard, with KPIs per domain (see <em>Data Quality KPIs at Enterprise Level</em>)']),
 say('"Quality is checked at every layer. At ingestion we validate schema and volumes against the data contract. Between bronze and silver, Lakeflow expectations validate keys, types, ranges and codes; failing rows go to a quarantine table, and critical rules stop the pipeline. In gold we reconcile totals to the source and check KPI movements before publishing. Results feed a quality dashboard per domain, and owners get alerts with the failing rule and sample rows."'),

 # ---------------------------------------------------------------- Q5
 h3('Q5. How do you ensure data consistency?'),
 ul(['<strong>ACID tables</strong>: every write to Delta is a transaction, so readers never see a half-finished load',
     '<strong>Idempotent loads</strong>: MERGE by business key, with a version or timestamp guard so replays and late events never overwrite newer data',
     '<strong>One system of record</strong> per entity, and CDC rather than dual writes',
     '<strong>Conformed dimensions and one semantic layer</strong>, so every report uses the same customer and the same revenue definition',
     '<strong>Publish together</strong>: gold tables for one business process are refreshed in one job and exposed only after all succeed, so a dashboard never mixes today\'s facts with yesterday\'s dimensions',
     '<strong>Reconciliation</strong>: counts, totals and row hashes against sources every day']),
 note('The tested version-guarded MERGE and reconciliation queries are in the next section, under <em>How would you ensure data consistency across systems?</em>'),
 say('"Delta gives us atomic writes, so no reader sees partial data. Loads are idempotent: MERGE by business key with a version guard, so retries and late events are harmless. Each entity has one system of record fed by CDC, dimensions are conformed and metrics live in one semantic layer. Related gold tables publish together after the whole job succeeds, and we reconcile counts, totals and row hashes against sources daily."'),

 # ---------------------------------------------------------------- Q6
 h3('Q6. How do you handle failures and recovery?'),
 table(['Failure', 'How we prevent or recover'], [
  ['Transient task failure (network, spot loss)', 'Automatic task retries in Lakeflow Jobs; <strong>repair run</strong> re-runs only the failed tasks'],
  ['Job rerun after a partial write', 'Idempotent writes: MERGE by key, or <code>txnAppId</code> / <code>txnVersion</code> for appends, so a retried batch is not written twice'],
  ['Streaming job crash', 'Restart from the checkpoint; exactly-once results into Delta'],
  ['Bad data or bad deployment', 'Quarantine stops most bad rows; if a bad load lands, <code>RESTORE</code> the table to the last good version, fix, and reprocess from bronze'],
  ['Source outage or late files', 'Freshness alerts; when the source returns, watermarks and checkpoints catch up automatically'],
  ['Schema change at source', 'Schema tracking and contracts detect it; additive changes evolve, breaking ones alert'],
  ['Region or workspace outage', 'Disaster recovery: infrastructure as code (Terraform, Asset Bundles), storage replication or Deep Clone to a secondary region, agreed RPO and RTO, tested failover'],
  ['Human error (dropped table)', '<code>UNDROP</code> for managed tables in Unity Catalog within the retention period, plus least-privilege permissions'],
 ]),
 pre(TXN),
 pre(RESTORE),
 note('Tested on Delta Lake 3.2: a batch written twice with the same txnAppId and txnVersion produced one copy (2 rows after 3 writes). A bad UPDATE that multiplied every amount by 100 was undone with RESTORE; the table history shows the UPDATE and the RESTORE as separate versions, so the audit trail is kept. Remember that VACUUM limits how far back RESTORE and time travel can go.'),
 ul(['<strong>Alerting</strong>: job failure and SLA alerts to the on-call channel; data quality and freshness alerts to owners',
     '<strong>Runbooks</strong> for common failures, so anyone on call can recover',
     '<strong>Post-incident reviews</strong> that fix the cause, add a test or check, and update the runbook']),
 say('"We design for failure. Tasks retry automatically and we repair only failed tasks. Every write is idempotent, using MERGE by key or Delta\'s txnAppId and txnVersion for appends, so reruns never duplicate data. Streams restart from checkpoints. If bad data lands, we RESTORE the table to the last good version and reprocess from bronze, which keeps the raw history. For larger outages we have infrastructure as code, replication to a secondary region and tested RPO and RTO targets. Alerts, runbooks and post-incident reviews close the loop."'),
])

FAQ_PROJECT = [
 ['How do you process only changed data in Delta Lake?', 'Enable Change Data Feed and read table_changes (or readChangeFeed in a stream) from the last processed version; use MERGE by key to apply'],
 ['How do you make a Delta append idempotent?', 'Use the txnAppId and txnVersion writer options; Delta skips a batch whose version was already committed by that app id'],
 ['How do you recover from a bad load in Delta?', 'Find the last good version with DESCRIBE HISTORY, RESTORE the table to it, fix the cause and reprocess from bronze'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_PROJECT) + '</sc-raw-tbody>') for b in blocks]
        if sid == 'design-questions':
            out.append(PROJECT)
        out.append((sid, title, blocks))
    return out
