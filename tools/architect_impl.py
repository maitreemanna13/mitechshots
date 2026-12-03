"""Implementation playbooks: data lake, warehouse, lakehouse, data mesh, legacy modernisation."""
import re
from docmerge import *

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

LAKE = ('impl-lake', 'Implementing an Enterprise Data Lake', [
 p('A data lake is cheap object storage plus the rules that stop it becoming a <strong>data swamp</strong>: files nobody can find, trust or delete. The storage is the easy part; the conventions are the architecture.'),
 h3('Zones'),
 table(['Zone', 'Contents', 'Who writes', 'Who reads'], [
  ['Landing', 'Files exactly as delivered, kept briefly', 'Ingestion tools', 'Ingestion jobs only'],
  ['Raw (bronze)', 'Immutable copy of every source, with load metadata', 'Ingestion jobs', 'Engineers'],
  ['Curated (silver)', 'Cleaned, typed, deduplicated, conformed', 'Pipelines', 'Engineers, analysts'],
  ['Consumption (gold)', 'Business-ready, modelled, documented', 'Pipelines', 'Everyone with access'],
  ['Sandbox', 'Personal and team experiments, auto-expiring', 'Analysts, scientists', 'Their owners'],
  ['Archive', 'Old data kept for legal reasons', 'Lifecycle rules', 'Rarely, on request'],
 ]),
 h3('Storage layout'),
 p('Separate by environment and zone at the bucket or container level, because that is where cloud permissions, encryption keys and lifecycle rules apply. Use a fixed path convention below that.'),
 pre('''
s3://acme-lake-prod-raw/       one bucket per environment and zone
  crm/customers/ingest_date=2026-11-07/part-0000.parquet
  orders_db/orders/ingest_date=2026-11-07/...
s3://acme-lake-prod-curated/
  sales/orders/                  table format folder (Delta or Iceberg)
s3://acme-lake-prod-gold/
  sales/fact_order_line/

pattern: <env>-<zone> / <source or domain> / <dataset> / <partition>'''),
 h3('Implementation steps'),
 step(1, 'Set up the landing zone.', 'Cloud accounts or subscriptions per environment, network isolation, encryption with managed keys, central logging. Do this before any data arrives.'),
 step(2, 'Create zones with their own permissions.', 'Ingestion roles can write raw; only pipelines write curated and gold; analysts read gold. Deny public access everywhere.'),
 step(3, 'Register everything in a catalog.', 'Glue Data Catalog, Unity Catalog, Purview or Knowledge Catalog. A file that is not in the catalog does not exist for consumers.'),
 step(4, 'Standardise ingestion.', 'One framework, with a metadata contract per source: owner, classification, schema, frequency, retention. Reject sources without an owner.'),
 step(5, 'Choose formats.', 'Keep raw in the delivered format or Parquet; use an open table format from curated onwards, so you get updates, deletes and schema evolution.'),
 step(6, 'Apply lifecycle rules.', 'Landing files expire in days, sandbox in weeks, raw moves to cheaper storage classes after months, archive follows legal retention.'),
 step(7, 'Add quality and lineage.', 'Checks between zones; lineage captured automatically where possible.'),
 step(8, 'Publish and measure.', 'Track the share of datasets with an owner, a description and a classification. Falling numbers are the first sign of a swamp.'),
 table(['Building block', 'AWS', 'Azure', 'Google Cloud'], [
  ['Storage', 'S3', 'ADLS Gen2', 'Cloud Storage'],
  ['Catalog and permissions', 'Glue Data Catalog, Lake Formation', 'Purview, storage RBAC and ACLs', 'Knowledge Catalog, IAM'],
  ['Query', 'Athena, Redshift Spectrum', 'Synapse serverless, Fabric', 'BigQuery external and BigLake tables'],
  ['Processing', 'Glue, EMR', 'Databricks, Fabric Spark', 'Dataproc, Dataflow'],
 ]),
])

DWH = ('impl-dwh', 'Implementing an Enterprise Data Warehouse', [
 p('A warehouse gives the business one trusted, modelled version of its data, optimised for SQL and BI. Three classic design approaches still shape how it is built:'),
 table(['Approach', 'Idea', 'Strengths', 'Weaknesses'], [
  ['Kimball (bottom-up)', 'Build star-schema marts per business process, joined by conformed dimensions', 'Fast value, easy for BI users', 'Needs discipline to keep dimensions conformed'],
  ['Inmon (top-down)', 'A normalised enterprise warehouse first, then marts from it', 'Integrated, consistent core', 'Slow to deliver'],
  ['Data Vault 2.0', 'Hubs (keys), links (relationships) and satellites (history) in the core, marts on top', 'Auditable, absorbs source changes, parallel loading', 'Complex; still needs marts for users'],
 ]),
 pre('''
 Sources ─► Staging ─► Integration layer ─► Data marts ─► Semantic layer ─► BI
            (as is)    (3NF or Data Vault)   (star schemas)  (metrics)'''),
 h3('The bus matrix'),
 p('Kimball\'s <strong>bus matrix</strong> is the planning tool: business processes as rows, shared dimensions as columns. Each tick is a fact table that must use that conformed dimension, and the matrix becomes the delivery roadmap.'),
 table(['Business process', 'Date', 'Customer', 'Product', 'Store', 'Supplier'], [
  ['Orders', '✓', '✓', '✓', '✓', ''],
  ['Returns', '✓', '✓', '✓', '✓', ''],
  ['Inventory', '✓', '', '✓', '✓', '✓'],
  ['Purchasing', '✓', '', '✓', '', '✓'],
 ]),
 h3('Implementation steps'),
 step(1, 'Start from business questions.', 'Interview stakeholders, list the key metrics and decisions, and build the bus matrix.'),
 step(2, 'Choose the core approach and platform.', 'Kimball for speed, Data Vault when sources change often and audit matters; then a platform from the evaluation criteria in this card.'),
 step(3, 'Build conformed dimensions first.', 'Date, customer and product, with surrogate keys and SCD rules agreed per attribute.'),
 step(4, 'Deliver one process at a time.', 'Typically the highest-value row of the bus matrix, end to end, including tests and a dashboard.'),
 step(5, 'Load incrementally.', 'CDC or watermarks into staging, MERGE into the core, idempotent at every step.'),
 step(6, 'Manage workloads.', 'Separate compute for loading, BI and ad hoc queries; materialised views for hot aggregates.'),
 step(7, 'Secure and govern.', 'Role-based access, masking of personal data, documented metrics in the semantic layer.'),
 note('The Data Warehouse card covers star and snowflake schemas, SCDs and normal forms; the Data Modelling card builds a full mart with DDL and PySpark.'),
])

LAKEHOUSE = ('impl-lakehouse', 'Implementing a Lakehouse on Delta Lake', [
 p('A lakehouse combines the lake\'s cheap open storage with the warehouse\'s reliability, using an open table format. Here is an enterprise implementation on Delta Lake with Unity Catalog, followed by the Iceberg equivalent.'),
 pre('''
 Ingestion           Storage and catalog            Consumption
 ─────────           ───────────────────            ───────────
 CDC, Auto Loader ─► prod catalog               ─►  SQL warehouses, BI
 Kafka streams       ├─ bronze  raw, append-only    ML, feature store
 Batch connectors    ├─ silver  cleaned            Delta Sharing
                     └─ gold    marts, products    Semantic layer, AI
                     Unity Catalog: access, lineage, audit, tags'''),
 h3('Step 1: lay out catalogs and schemas'),
 p('Decide early how catalogs map to the organisation, because permissions and isolation follow this structure. Two common designs: one catalog per environment with schemas per layer, or one catalog per domain per environment.'),
 pre('''
CREATE CATALOG IF NOT EXISTS prod_sales
  MANAGED LOCATION 's3://acme-lakehouse-prod/sales';

CREATE SCHEMA IF NOT EXISTS prod_sales.bronze;
CREATE SCHEMA IF NOT EXISTS prod_sales.silver;
CREATE SCHEMA IF NOT EXISTS prod_sales.gold;

GRANT USE CATALOG ON CATALOG prod_sales TO `sales-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod_sales.gold TO `sales-analysts`;'''),
 h3('Step 2: set table standards'),
 p('Write the defaults once and apply them to every table through templates or code review.'),
 pre('''
CREATE TABLE prod_sales.silver.orders (
  order_id     STRING NOT NULL COMMENT 'Business key from the order system',
  customer_id  STRING,
  order_ts     TIMESTAMP COMMENT 'UTC',
  amount       DECIMAL(18,2),
  _ingested_at TIMESTAMP COMMENT 'Load time, for audit'
)
CLUSTER BY (order_ts)
COMMENT 'One row per order. Owner: sales-domain'
TBLPROPERTIES (
  'delta.enableChangeDataFeed'      = 'true',
  'delta.deletedFileRetentionDuration' = 'interval 7 days',
  'delta.logRetentionDuration'      = 'interval 30 days'
);'''),
 table(['Standard', 'Why'], [
  ['Managed tables in Unity Catalog', 'Governance, lineage and automatic maintenance'],
  ['Liquid clustering, not partitioning, for most tables', 'Databricks guidance for tables under 1 TB, and flexible later'],
  ['Comments and owners on every table', 'Discoverability and accountability'],
  ['Retention properties set deliberately', 'They decide time travel and how long deleted personal data survives'],
  ['UTC timestamps, DECIMAL money, audit columns', 'Consistency across domains'],
 ]),
 h3('Step 3: ingestion and processing'),
 ul(['Bronze: Auto Loader for files, Lakeflow Connect or CDC tools for databases, Structured Streaming for Kafka; append-only',
     'Silver: deduplicate, type and conform; MERGE for idempotency',
     'Gold: dimensional models or data products, built with SQL, dbt or Lakeflow Declarative Pipelines',
     'Orchestrate with Lakeflow Jobs or Airflow; deploy with Asset Bundles through CI/CD']),
 h3('Step 4: operate it'),
 ul(['Maintenance: enable predictive optimization, or schedule OPTIMIZE, VACUUM and ANALYZE',
     'Quality: expectations, dbt tests or monitoring on gold tables',
     'Cost: tagged compute per team, serverless where usage is uneven',
     'Security: groups, tag-based masking, audit reviews']),
 h3('The same lakehouse on Iceberg'),
 table(['Concern', 'Delta Lake on Databricks', 'Iceberg (open or multi-engine)'], [
  ['Catalog', 'Unity Catalog', 'Glue Data Catalog, Apache Polaris, Snowflake Horizon, Unity Catalog'],
  ['Engines', 'Databricks, Spark', 'Spark, Trino, Flink, Athena, Snowflake, BigQuery'],
  ['Layout', 'Liquid clustering', 'Hidden partitioning, sort orders, partition evolution'],
  ['Compaction', 'OPTIMIZE', 'rewrite_data_files procedure'],
  ['Removing old data', 'VACUUM', 'expire_snapshots, then remove_orphan_files'],
  ['Change feed', 'Change data feed', 'Incremental reads between snapshots; row lineage in v3'],
 ]),
])

MESH = ('impl-mesh', 'Implementing a Data Mesh', [
 p('Data mesh is mostly an <strong>organisational</strong> change, not a product you install. It answers a scaling problem: one central data team becomes a bottleneck when hundreds of sources and consumers depend on it.'),
 table(['Principle', 'Meaning', 'In practice'], [
  ['Domain ownership', 'The teams who know the data own it end to end', 'Sales owns sales data products, including quality and support'],
  ['Data as a product', 'Data is published with the care of a product', 'Owner, documentation, SLOs, contract, version'],
  ['Self-serve platform', 'A platform team makes publishing easy', 'Templates for pipelines, catalogs, CI/CD, access'],
  ['Federated computational governance', 'Shared rules, enforced automatically', 'Policies as code, tag-based security, standard checks'],
 ]),
 h3('Is it right for you?'),
 table(['Signal', 'Mesh helps', 'Mesh is premature'], [
  ['Organisation', 'Many domains, many data teams', 'One small data team'],
  ['Bottleneck', 'Central team backlog of months', 'Delivery is fast enough'],
  ['Domain skills', 'Domains have or can hire engineers', 'Domains have no technical staff'],
  ['Platform maturity', 'Strong platform and governance automation', 'Basics such as a catalog are missing'],
 ]),
 h3('A data product specification'),
 p('Every product is described in a standard, machine-readable file, so the platform can validate it, publish it to the catalog and enforce its policies.'),
 pre('''
name: sales.orders_daily
domain: sales
owner: sales-data-team@acme.example
description: Daily orders by store and product, net of returns
output_ports:
  - type: table
    location: prod_sales.gold.orders_daily
  - type: share
    name: orders_daily_partners
schema_contract: contracts/orders_daily.yaml    # columns, types, compatibility
classification: internal
slo:
  freshness: "07:00 daily"
  completeness: ">= 99.9% of stores"
version: 2.1.0'''),
 h3('Implementation steps'),
 step(1, 'Pick two or three domains.', 'Choose domains with strong teams and real consumers, not the hardest problem first.'),
 step(2, 'Build the self-serve platform.', 'A product template that creates storage, a catalog or schema, CI/CD, quality checks and access groups from the specification above.'),
 step(3, 'Define global standards.', 'Naming, classification tags, security policies, interoperability formats and SLO reporting, enforced by the platform rather than by review meetings.'),
 step(4, 'Publish products to a marketplace.', 'A catalog where consumers find products, read contracts and request access.'),
 step(5, 'Share between domains without copying.', 'Use the platform\'s sharing features, so domains consume each other\'s products in place.'),
 step(6, 'Measure and expand.', 'Track product usage, SLO compliance and time-to-publish; add domains as the platform matures.'),
 table(['Platform', 'Domain boundary', 'Sharing between domains'], [
  ['Databricks', 'Catalog per domain in Unity Catalog', 'Grants across catalogs, Delta Sharing'],
  ['Snowflake', 'Database or account per domain', 'Secure data sharing, listings'],
  ['AWS', 'Account per domain', 'Lake Formation cross-account grants, SageMaker Catalog'],
  ['Azure', 'Fabric domains and workspaces', 'OneLake shortcuts, Purview'],
  ['Google Cloud', 'Project per domain', 'BigQuery sharing (Analytics Hub), Knowledge Catalog'],
 ]),
 note('Common failures: renaming central teams as "domains" without giving them ownership, building no platform so each domain reinvents pipelines, and skipping governance so products are incompatible. Many companies end up with a hybrid: a central platform and core data, with domains owning their products.'),
])

def modernise(migration_blocks):
    return ('modernise', 'Modernising Legacy Systems', [
 p('Most enterprises do not start from scratch. They have a warehouse appliance, a Hadoop cluster, decades of ETL jobs and perhaps a mainframe. Modernisation moves these to a cloud platform <strong>without breaking the business while it happens</strong>, which is why it is a programme of waves, not a single project.'),
 h3('Why modernise'),
 ul(['Hardware or licence end of life, and rising support costs',
     'Fixed capacity that cannot scale for month-end or AI workloads',
     'Skills scarcity for old technologies',
     'No support for streaming, unstructured data or machine learning',
     'Governance gaps: no lineage, coarse access control']),
 h3('Typical legacy estates and where they go'),
 table(['Legacy', 'Common target', 'Approach and tools'], [
  ['Teradata, Netezza, Exadata, Oracle or SQL Server warehouses', 'Snowflake, BigQuery, Databricks, Redshift or Fabric', 'Automated SQL conversion (Databricks Lakebridge, Snowflake SnowConvert, BigQuery SQL translation, AWS Schema Conversion Tool), then manual fixes'],
  ['Hadoop: Hive, Impala, HDFS', 'Lakehouse on Delta or Iceberg', 'Copy data to object storage, convert Parquet tables in place, port HiveQL, replace Oozie with Airflow or jobs'],
  ['ETL tools: Informatica PowerCenter, DataStage, SSIS, Ab Initio', 'dbt, Spark, Data Factory, Glue', 'Converters where available, or rebuild using lineage to prioritise'],
  ['Mainframe: DB2, IMS, VSAM, COBOL batch', 'Cloud data platform, mainframe kept as system of record at first', 'CDC replication of DB2; parse EBCDIC files with COBOL copybooks, for example with the Cobrix library for Spark'],
  ['On-premise OLTP databases', 'Managed cloud databases', 'Database migration services plus CDC into analytics'],
  ['Reporting: Business Objects, Cognos, MicroStrategy, SSRS', 'Power BI, Tableau, Looker', 'Rebuild on a semantic layer; retire unused reports'],
 ]),
 note('Migration tools change quickly: Databricks made the BladeBridge conversion technology free as Lakebridge in 2025, and Snowflake now centres on SnowConvert AI. Always run a proof of concept on your own code, because conversion rates vary widely by source.'),
 h3('Modernisation patterns'),
 table(['Pattern', 'How it works', 'When'], [
  ['Strangler fig', 'Replace the legacy system piece by piece, routing one domain or report at a time to the new platform', 'Default for large estates: low risk, value early'],
  ['Coexistence with CDC', 'Keep the legacy source running and stream its changes to the new platform', 'Mainframes and core databases that cannot move yet'],
  ['Big bang', 'Move everything and switch over at once', 'Small, simple estates only'],
  ['Lift and shift first', 'Move as is, modernise later', 'A hard data-centre exit date'],
 ]),
 *migration_blocks,
 h3('A modernisation programme, phase by phase'),
 step(1, 'Discover.', 'Inventory every table, job, report and user. Usage logs and lineage show what is really used; it is common to find a large share of reports and tables nobody reads, which can be retired instead of migrated.'),
 step(2, 'Assess and plan.', 'Score each workload by business value and migration complexity, group them into waves by domain, and build the business case on total cost, including running both systems in parallel.'),
 step(3, 'Build the foundation.', 'Landing zone, network, identity, catalog, security policies, CI/CD and the ingestion framework, before the first wave.'),
 step(4, 'Migrate a pilot wave.', 'One domain end to end: bulk-load history, keep it current with CDC, convert and test the code, and rebuild its reports.'),
 step(5, 'Validate by reconciliation.', 'Prove the new platform gives the same answers as the old one, at several levels (below).'),
 step(6, 'Run in parallel, then cut over.', 'Both systems run side by side for an agreed period; consumers switch domain by domain once results match.'),
 step(7, 'Decommission.', 'Switch off legacy jobs and hardware wave by wave. Savings only appear when the old system is actually turned off.'),
 h3('Tested: converting legacy Parquet tables in place'),
 p('Hadoop estates often hold Hive tables already stored as Parquet. Delta can adopt them <strong>without rewriting any data</strong>, which makes migrating very large tables fast and cheap:'),
 pre('''
CONVERT TO DELTA parquet.`s3://legacy/warehouse/sales`
  PARTITIONED BY (region_id INT);'''),
 table(['Check on 100,000 rows in 3 partitions', 'Result'], [
  ['Converting without PARTITIONED BY', 'Rejected: partition columns found in folder names'],
  ['Converting with PARTITIONED BY', 'Succeeded'],
  ['Data files', 'All 6 untouched; only a transaction log was added'],
  ['Reading as Delta', 'All 100,000 rows'],
  ['Table history', 'One CONVERT operation'],
 ]),
 note('Iceberg offers similar procedures, such as migrate and snapshot, which add Iceberg metadata over existing files. Test them on a copy first: an in-place conversion changes how the folder must be written from then on.'),
 h3('Tested: reconciling source and target'),
 p('Reconciliation proves the migration is correct. We copied a table, then deliberately deleted one row and changed one amount in the target. A layered check caught both:'),
 pre('''
from pyspark.sql import functions as F

def profile(df, key, cols):
    row_hash = F.xxhash64(*[F.col(c) for c in cols])
    return df.agg(F.count("*").alias("rows"),
                  F.countDistinct(key).alias("keys"),
                  F.sum("amount").alias("sum_amount"),
                  F.sum(row_hash).alias("hash_sum")).first()

s = profile(source, "order_id", ["order_id", "region_id", "amount"])
t = profile(target, "order_id", ["order_id", "region_id", "amount"])
for k in ("rows", "keys", "sum_amount", "hash_sum"):
    print(k, "match" if s[k] == t[k] else f"DIFF {s[k]} vs {t[k]}")

missing = source.join(target, "order_id", "left_anti")
changed = source.exceptAll(target).join(target.select("order_id"), "order_id")'''),
 table(['Check', 'Result', 'What it found'], [
  ['Row count', '100,000 vs 99,999', 'Something is missing'],
  ['Sum of amount', 'Differs', 'A value changed or is missing'],
  ['Hash of all columns', 'Differs', 'Any change in any column'],
  ['Missing keys', 'order 7', 'The deleted row'],
  ['Changed rows', 'order 4242', 'The edited amount'],
 ]),
 p('Use the cheap aggregate checks on every table and every load; run the row-level comparison when aggregates disagree, or on a sample. Finish with <strong>report-level</strong> checks: the top business reports must show the same numbers on both platforms.'),
 h3('What usually goes wrong'),
 table(['Problem', 'Example', 'Prevention'], [
  ['SQL semantics differ', 'Integer division, NULL ordering, case-insensitive comparison defaults, date functions', 'Automated conversion plus targeted tests on edge cases'],
  ['Data types differ', 'Oracle DATE includes a time; legacy NUMBER precision; CHAR padding', 'Explicit type mapping document, reviewed per table'],
  ['Time zones', 'Legacy stored local time without a zone', 'Convert to UTC once, at ingestion'],
  ['Mainframe encodings', 'EBCDIC text and packed decimals', 'Copybook-driven parsing, validated against known totals'],
  ['Hidden dependencies', 'A spreadsheet macro reading a legacy table', 'Usage logs, lineage, and asking users before switching off'],
  ['Running two systems too long', 'Cost doubles and attention splits', 'Fixed parallel-run periods and decommission dates per wave'],
  ['Copying old problems', 'Migrating unused tables and bad models as is', 'Retire first; redesign where it matters'],
 ]),
])

FAQ_IMPL = [
 ['How do you stop a data lake becoming a swamp?', 'Zones with permissions, a mandatory catalog entry with owner and classification at ingestion, lifecycle rules, and quality checks between zones'],
 ['Kimball, Inmon or Data Vault?', 'Kimball for fast value with conformed star schemas; Inmon for an integrated normalised core; Data Vault for auditable history when sources change often, always with marts on top'],
 ['What is a bus matrix?', 'Business processes against conformed dimensions; it plans the warehouse and keeps dimensions shared'],
 ['How do you structure catalogs in a lakehouse?', 'By environment and layer, or by domain and environment; permissions and isolation follow that choice'],
 ['What are the four principles of data mesh?', 'Domain ownership, data as a product, a self-serve platform, and federated computational governance'],
 ['When is data mesh a bad idea?', 'Small organisations, domains without technical staff, or a platform that lacks basic governance'],
 ['What is the strangler fig pattern?', 'Replacing a legacy system piece by piece, routing one part at a time to the new platform'],
 ['How do you validate a migration?', 'Layered reconciliation: counts, aggregates, column hashes, row-level differences, then the top business reports'],
 ['How do you migrate Hive tables to a lakehouse?', 'Copy to object storage and convert Parquet tables in place to Delta or Iceberg, adding metadata without rewriting files'],
 ['How do you modernise a mainframe data estate?', 'Keep it as the system of record at first, replicate with CDC, parse files with copybooks, and move consumers gradually'],
]

def apply(sections):
    out = []
    migration = []
    for sid, title, blocks in sections:
        if sid == 'selection':
            title = 'Choosing Technology'
            i = next(k for k, b in enumerate(blocks) if '>Migrating to the cloud<' in b)
            mig = blocks[i:]
            j = next(k for k, b in enumerate(mig) if 'A warehouse migration usually runs' in b)
            migration = [h3('The six Rs of migration')] + mig[1:j]
            blocks = blocks[:i]
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_IMPL) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'selection':
            out += [LAKE, DWH, LAKEHOUSE, MESH, modernise(migration)]
    return out
