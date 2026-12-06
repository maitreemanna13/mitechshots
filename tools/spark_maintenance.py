"""Append 'Table Maintenance: OPTIMIZE, VACUUM and Predictive Optimization' to the Spark & Databricks guide."""
from docmerge import p, h3, pre, table, ul, note, append_sections
from architect_modelling import summary

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (works on any machine)

SECTION = ('table-maintenance', 'Table Maintenance: OPTIMIZE, VACUUM and Predictive Optimization', [
 p('Delta tables need housekeeping, like any database. Three features do it, and each has one job:'),
 table(['Feature', 'One-line job', 'What it changes', 'Runs'], [
  ['<strong>OPTIMIZE</strong>', '<strong>Performance</strong>: compact small files and cluster data', 'Rewrites many small files into fewer large ones; adds a new table version', 'On demand, on a schedule, or automatically'],
  ['<strong>VACUUM</strong>', '<strong>Storage cleanup</strong>: delete files no table version needs', 'Physically deletes old data files from storage', 'On demand, on a schedule, or automatically'],
  ['<strong>Predictive Optimization</strong>', '<strong>Automated maintenance</strong>: Databricks decides when to run them', 'Runs OPTIMIZE, VACUUM and ANALYZE for you on serverless compute', 'Continuously, for Unity Catalog managed tables'],
 ]),
 p('The key insight: <strong>OPTIMIZE and VACUUM are a pair</strong>. OPTIMIZE never deletes anything: it writes new, larger files and marks the old ones as removed in the transaction log, so time travel still works. Storage therefore <em>grows</em> after OPTIMIZE. Only VACUUM deletes the old files and gives the storage back.'),

 h3('Why tables need maintenance: the small-files problem'),
 table(['Cause of small files', 'Example'], [
  ['Frequent small appends', 'A job loading every 5 minutes writes a few files each run'],
  ['Streaming micro-batches', 'Each micro-batch commits its own files'],
  ['Over-partitioning', 'Partitioning by a high-cardinality column (user_id, hour) creates thousands of tiny folders'],
  ['UPDATE, DELETE, MERGE', 'Each operation rewrites the affected files, leaving the old versions behind'],
 ]),
 table(['Cost of small files', 'Why'], [
  ['Slow queries', 'Every file means opening, reading a footer and scheduling a task; 10,000 files of 1 MB are far slower than 10 files of 1 GB'],
  ['Slow planning', 'More files to list and more metadata in the transaction log'],
  ['Poor compression and statistics', 'Small Parquet files compress worse, and min/max statistics per file are less useful'],
  ['Higher cloud cost', 'More storage API requests (GET, LIST) per query'],
 ]),

 h3('OPTIMIZE: compaction and clustering'),
 p('<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">OPTIMIZE</code> reads small files and rewrites them into larger ones (<strong>bin-packing</strong>), close to a target size: about 1 GB in open-source Delta, and tuned automatically by table size on Databricks. The result is committed as a new table version, so readers never see a half-finished state and queries keep running during it.'),
 pre('''
-- compact the whole table
OPTIMIZE sales.orders;

-- compact only recent partitions (partition columns only in WHERE)
OPTIMIZE sales.orders WHERE order_date >= current_date() - INTERVAL 7 DAYS;

-- compact and co-locate rows by a frequently filtered column (classic, non-liquid tables)
OPTIMIZE sales.orders ZORDER BY (customer_id);

-- liquid clustering tables: OPTIMIZE clusters incrementally by the table's CLUSTER BY keys
ALTER TABLE sales.orders CLUSTER BY (customer_id, order_date);
OPTIMIZE sales.orders;
OPTIMIZE sales.orders FULL;        -- Databricks: recluster all data, e.g. after changing keys'''),
 p('What the result looked like in a local test with Delta Lake 3.2: 20 separate appends of 1,000 rows each produced 20 small files.'),
 table(['Step', 'Active files in the table', 'Parquet files on disk'], [
  ['After 20 appends', '20', '20'],
  ['After <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">OPTIMIZE ... ZORDER BY (customer_id)</code>', '1 (20 removed, 1 added)', '21: the old files are still there'],
  ['Second OPTIMIZE', '1 (0 added, 0 removed): nothing to do', '21'],
  ['After VACUUM', '1', '1'],
 ]),
 table(['Fact about OPTIMIZE', 'Detail'], [
  ['Idempotent', 'Running it again on a compacted table does nothing, so it is safe to schedule'],
  ['Does not free storage', 'Old files remain for time travel until VACUUM deletes them'],
  ['Data skipping statistics', 'Min/max statistics are collected on the first 32 columns by default (<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">delta.dataSkippingNumIndexedCols</code>); put filter columns early or set <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">delta.dataSkippingStatsColumns</code>'],
  ['ZORDER vs liquid clustering', 'ZORDER rewrites everything each time and only works with partitions; liquid clustering is incremental and keys can be changed. Databricks recommends liquid clustering for new tables (section 29); the two cannot be combined'],
  ['Concurrency', 'Runs alongside appends without conflict; can conflict with concurrent UPDATE, DELETE or MERGE touching the same files, so schedule it in a quiet window or let Databricks manage it'],
  ['Cost', 'It reads and rewrites data, so it uses compute; compact the partitions that changed, not the whole history every night'],
 ]),
 h3('Preventing small files at write time'),
 pre('''
-- Databricks: write fewer, larger files in the first place, and compact small ones after writes
ALTER TABLE sales.orders SET TBLPROPERTIES (
  'delta.autoOptimize.optimizeWrite' = 'true',   -- shuffles data before writing so each partition gets fewer, larger files
  'delta.autoOptimize.autoCompact'   = 'true'    -- after a write, compacts small files synchronously
);'''),
 note('Optimized writes and auto compaction reduce the problem; scheduled or predictive OPTIMIZE finishes the job. For streaming tables they matter most, because every micro-batch would otherwise add files.'),

 h3('VACUUM: deleting files nobody needs'),
 p('<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">VACUUM</code> deletes data files that are <strong>not referenced by the current table version</strong> and were <strong>removed longer ago than the retention period</strong>. It also removes files in the table directory that Delta never tracked (for example leftovers from failed jobs) once they are older than the retention period. It never touches the <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">_delta_log</code> transaction log.'),
 pre('''
VACUUM sales.orders DRY RUN;               -- list what would be deleted, delete nothing
VACUUM sales.orders;                       -- default retention: 7 days
VACUUM sales.orders RETAIN 336 HOURS;      -- keep 14 days of history
VACUUM sales.orders LITE;                  -- Databricks: use the transaction log instead of listing all files (faster)

-- retention is a table property, so jobs and Predictive Optimization use the same value
ALTER TABLE sales.orders SET TBLPROPERTIES (
  'delta.deletedFileRetentionDuration' = 'interval 14 days',   -- how long removed data files are kept
  'delta.logRetentionDuration'         = 'interval 30 days'    -- how long version history is kept in the log
);'''),
 table(['Fact about VACUUM', 'Detail'], [
  ['Default retention', '7 days (<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">delta.deletedFileRetentionDuration</code>)'],
  ['Safety check', 'A retention shorter than the configured minimum is refused ("Are you sure you would like to vacuum files with such a low retention period?") unless <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">spark.databricks.delta.retentionDurationCheck.enabled</code> is set to false. Disable it only in tests'],
  ['Time travel', 'After VACUUM you cannot read versions whose files were deleted. In the local test, a <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">count()</code> on an old version still returned a number, because Delta answers counts from statistics in the log, but actually reading the data (a SUM) failed with missing files'],
  ['Running readers', 'A long-running query or a streaming job lagging behind can fail if VACUUM deletes files it still needs; retention must exceed your longest query and stream lag'],
  ['Log retention is separate', 'Version history in <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">_delta_log</code> is cleaned up automatically at checkpoints after <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">delta.logRetentionDuration</code> (30 days by default); VACUUM handles data files only'],
  ['Cloud storage versioning', 'If the S3 bucket or ADLS account keeps object versions, deleted files still cost money as non-current versions; add a lifecycle rule to expire them'],
 ]),
 note('Practical rule: retention = the longest of (time-travel window your users or auditors need, longest-running query, maximum streaming lag, restore window for bad loads). 7 days is a sensible default; regulated tables often keep 30 days or more and rely on backups or clones for longer history.'),

 h3('Deletion vectors, REORG and "really deleted"'),
 p('With <strong>deletion vectors</strong> (enabled by default for new tables on recent Databricks Runtime versions), DELETE, UPDATE and MERGE do not rewrite whole files; they record which rows are deleted in a small side file. Writes become much faster, but the deleted rows still physically exist in the old Parquet files until those files are rewritten and vacuumed.'),
 pre('''
DELETE FROM crm.customers WHERE customer_id = 4711;        -- fast: marks the row as deleted

REORG TABLE crm.customers APPLY (PURGE);                   -- rewrite files that carry deletion vectors
VACUUM crm.customers;                                      -- after the retention period, the old files are gone'''),
 note('This matters for privacy requests such as GDPR or DPDP erasure: a DELETE alone does not remove the bytes. The full sequence is DELETE, then REORG ... APPLY (PURGE) (or an OPTIMIZE that rewrites those files), then VACUUM after the retention period, which also means retention must be short enough to meet the legal deadline.'),

 h3('Predictive Optimization: automated maintenance'),
 p('<strong>Predictive Optimization</strong> is a Databricks feature for <strong>Unity Catalog managed tables</strong>. Instead of you scheduling maintenance jobs, Databricks watches how each table is written and queried, decides when maintenance is worth it, and runs it on serverless compute:'),
 table(['Operation it runs', 'Why'], [
  ['OPTIMIZE', 'Compacts files and, for liquid-clustered tables, clusters incrementally'],
  ['VACUUM', 'Deletes unreferenced files, respecting the table\'s retention property'],
  ['ANALYZE (statistics)', 'Keeps statistics fresh so the optimiser and data skipping work well'],
 ]),
 pre('''
-- enable for a catalog; schemas and tables inherit unless overridden
ALTER CATALOG prod ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA  prod.scratch DISABLE PREDICTIVE OPTIMIZATION;     -- opt a schema out
ALTER SCHEMA  prod.scratch INHERIT PREDICTIVE OPTIMIZATION;     -- go back to the parent setting

-- check the effective setting of a table
DESCRIBE TABLE EXTENDED prod.sales.orders;

-- what did it do, and what did it cost?
SELECT table_name, operation_type, operation_status, start_time, usage_quantity, operation_metrics
FROM system.storage.predictive_optimization_operations_history
WHERE catalog_name = 'prod'
ORDER BY start_time DESC
LIMIT 20;'''),
 table(['Fact about Predictive Optimization', 'Detail'], [
  ['Scope', 'Unity Catalog <strong>managed</strong> tables only; external tables still need your own OPTIMIZE and VACUUM jobs'],
  ['Where it is set', 'Account, catalog or schema level, inherited downwards; Databricks has been enabling it by default for Unity Catalog managed tables, so check what your account and catalogs show'],
  ['Compute and billing', 'Runs on serverless compute, billed as serverless usage; track it in the system table above'],
  ['Retention', 'Uses each table\'s <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">delta.deletedFileRetentionDuration</code>; it does not shorten your history'],
  ['Liquid clustering', 'Works with liquid clustering; with <code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">CLUSTER BY AUTO</code>, Databricks also chooses and evolves the clustering keys from query patterns'],
  ['When it is not enough', 'Tables needing maintenance at an exact time (before a critical batch), external tables, or open-source Delta outside Databricks: schedule OPTIMIZE and VACUUM yourself'],
 ]),

 h3('Choosing a setup'),
 table(['Situation', 'Recommended setup'], [
  ['New tables on Databricks with Unity Catalog', 'Managed tables + liquid clustering (or CLUSTER BY AUTO) + Predictive Optimization; no maintenance jobs to write'],
  ['External tables on Databricks', 'Optimized writes and auto compaction, plus a scheduled job: OPTIMIZE recent data daily, VACUUM weekly'],
  ['Open-source Delta (Spark on EMR, Kubernetes, local)', 'Scheduled OPTIMIZE and VACUUM jobs; same rules for retention'],
  ['Streaming tables', 'Optimized writes, auto compaction, frequent OPTIMIZE; retention above maximum stream lag'],
  ['Regulated data', 'Longer retention for audit, plus REORG PURGE and VACUUM for erasure requests within the legal deadline'],
 ]),
 h3('Monitoring table health'),
 pre('''
-- file count and size: many files with a small average size means OPTIMIZE is due
SELECT numFiles, sizeInBytes, ROUND(sizeInBytes / numFiles / 1024 / 1024, 1) AS avg_file_mb
FROM (DESCRIBE DETAIL sales.orders);

-- what maintenance has run, and what it did
SELECT version, timestamp, operation, operationMetrics
FROM (DESCRIBE HISTORY sales.orders)
WHERE operation IN ('OPTIMIZE', 'VACUUM START', 'VACUUM END')
ORDER BY version DESC;'''),
 table(['Common mistake', 'Consequence', 'Fix'], [
  ['Running OPTIMIZE but never VACUUM', 'Storage keeps growing; every compaction keeps all old files', 'Schedule VACUUM, or use Predictive Optimization'],
  ['VACUUM with very short retention', 'Breaks time travel, RESTORE, long queries and lagging streams', 'Keep at least 7 days unless you have a strong reason'],
  ['OPTIMIZE the full history every night', 'Wasted compute rewriting unchanged data', 'Compact recent partitions, or use liquid clustering (incremental)'],
  ['Assuming DELETE removes personal data', 'Data still in old files and deletion-vector files', 'REORG ... APPLY (PURGE), then VACUUM'],
  ['Expecting Predictive Optimization on external tables', 'No maintenance happens', 'Use managed tables or schedule jobs'],
  ['Over-partitioning', 'Tiny files no compaction can fully fix', 'Fewer partitions, or liquid clustering instead'],
 ]),
 summary([
  '"<strong>OPTIMIZE is for performance</strong>: it bin-packs small files into large ones and clusters data with ZORDER or liquid clustering, committed as a new version. It never deletes anything, so storage grows. <strong>VACUUM is for storage</strong>: it deletes files no longer referenced by any version within the retention period (7 days by default), which ends time travel to older versions and can break long queries or lagging streams if retention is too short."',
  '"<strong>Predictive Optimization automates both</strong>, plus statistics collection, for Unity Catalog managed tables on serverless compute, deciding when each table benefits. My default on Databricks is managed tables with liquid clustering and Predictive Optimization; for external or open-source Delta tables I schedule OPTIMIZE on recent data and VACUUM weekly, and for erasure requests I use REORG PURGE then VACUUM, because DELETE with deletion vectors does not remove the bytes."',
 ]),
 h3('Interview questions'),
 table(['Question', 'Answer'], [
  ['Does OPTIMIZE reduce storage?', 'No. It adds new compacted files and keeps the old ones for time travel; storage drops only after VACUUM'],
  ['Why can\'t I time travel to last month?', 'VACUUM deleted the files of that version after the retention period, or the log entries expired after logRetentionDuration'],
  ['What is the default VACUUM retention, and why the safety check?', '7 days; shorter retention can delete files that running queries, streams or time travel still need'],
  ['OPTIMIZE ZORDER or liquid clustering?', 'Liquid clustering for new tables: incremental, keys can change, no partitioning needed; ZORDER for existing partitioned tables'],
  ['What does Predictive Optimization run, and where?', 'OPTIMIZE, VACUUM and ANALYZE on serverless compute, for Unity Catalog managed tables'],
  ['A user asked to be forgotten. Is DELETE enough?', 'Not with deletion vectors: run REORG TABLE ... APPLY (PURGE), then VACUUM after retention so the old files are physically removed'],
 ]),
])

if __name__ == '__main__':
    n = append_sections(ROOT + '/Spark Databricks Reference.html', [SECTION])
    print('sections appended:', n)
