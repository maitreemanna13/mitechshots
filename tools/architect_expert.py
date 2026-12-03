"""Expert architecture sections for the Enterprise Data Architect card."""
from docmerge import *

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

FORMATS = ('table-formats', 'Choosing an Open Table Format', [
 p('An open table format turns a folder of Parquet files into a real table: transactions, schema evolution, time travel and efficient updates, while the data stays in your own storage. The choice matters because it decides which engines can read and write your data for years. There is no single winner; there is a right answer for each situation.'),
 table(['', 'Delta Lake', 'Iceberg', 'Hudi', 'Paimon'], [
  ['<span style="white-space: nowrap;">Origin</span>', 'Databricks; now Linux Foundation', 'Netflix; Apache', 'Uber; Apache', 'Flink Table Store; Apache'],
  ['<span style="white-space: nowrap;">Focus</span>', 'Simple, fast batch and streaming on Spark', 'Engine-neutral tables at very large scale', 'Frequent upserts and incremental processing', 'Streaming-first on Flink'],
  ['<span style="white-space: nowrap;">Features</span>', 'Deletion vectors, liquid clustering, change data feed, UniForm', 'Hidden partitioning, partition evolution, column IDs, REST catalog standard', 'Merge-on-read, record-level index, incremental queries, built-in table services', 'LSM-tree storage for high-rate streaming updates'],
  ['<span style="white-space: nowrap;">Engines</span>', 'Databricks, Spark, Fabric', 'Snowflake, BigQuery, Athena, Trino, Spark, Flink', 'Spark, Flink', 'Flink'],
  ['<span style="white-space: nowrap;">Catalogs</span>', 'Unity Catalog, Hive', 'Iceberg REST catalogs (Polaris, Glue, Unity, Horizon), Nessie', 'Hive, Glue', 'Paimon catalog, Hive'],
 ]),
 h3('Which one, in which scenario'),
 table(['Scenario', 'Usual choice', 'Why'], [
  ['Databricks is the main platform', '<strong>Delta</strong>', 'Deepest integration: liquid clustering, predictive optimization, Unity Catalog; UniForm or managed Iceberg for other readers'],
  ['Microsoft Fabric', '<strong>Delta</strong>', 'OneLake stores tables as Delta; Iceberg can be added through virtualisation'],
  ['Several engines share one copy (Snowflake, Spark, Trino, Athena)', '<strong>Iceberg</strong>', 'The widest engine support and an open catalog protocol'],
  ['AWS-native lake (Athena, Glue, EMR, Redshift)', '<strong>Iceberg</strong>', 'First-class support across AWS analytics services'],
  ['Snowflake or BigQuery with external tables', '<strong>Iceberg</strong>', 'Both support Iceberg tables natively'],
  ['Migrating Hive tables in place', '<strong>Iceberg</strong>', 'In-place migration, and partition evolution avoids rewrites later'],
  ['Heavy CDC upserts with frequent small updates', '<strong>Hudi</strong> (or Delta/Iceberg with deletion vectors)', 'Merge-on-read and record-level indexes keep writes cheap'],
  ['Incremental pipelines reading only changes', '<strong>Hudi</strong>, or Delta change data feed', 'Built-in incremental queries'],
  ['Flink streaming lakehouse', '<strong>Paimon</strong> or Hudi', 'Designed for continuous streaming writes'],
  ['Small, append-only data read by one engine', 'Plain <strong>Parquet</strong>', 'A table format adds little'],
 ]),
 pre('''
Which engines must WRITE the tables?
  ├─ Mostly Databricks or Fabric ............... Delta (+ UniForm for readers)
  ├─ Many engines, or Snowflake / BigQuery ..... Iceberg
  └─ Flink-heavy streaming ..................... Paimon or Hudi
Then check the workload:
  ├─ Update-heavy CDC with tight latency ....... consider Hudi or MoR
  └─ Mostly append and large scans ............. any; follow the engines'''),
 h3('You do not always have to choose just one'),
 table(['Tool', 'What it does', 'Limit'], [
  ['Delta UniForm', 'Writes Iceberg (and Hudi) metadata for Delta tables, so Iceberg engines can read them', 'Iceberg side is read-only; writes go through Delta'],
  ['Apache XTable (incubating)', 'Translates metadata between Delta, Iceberg and Hudi over one copy of data', 'Sync job to run and monitor; feature gaps'],
  ['Managed Iceberg in Unity Catalog or Snowflake', 'Native Iceberg tables inside the platform', 'Feature parity varies by platform'],
 ]),
 h3('Format versions are a compatibility decision'),
 p('Formats keep adding features that older readers cannot understand. Delta tracks this with reader and writer protocol features; Iceberg with format versions. <strong>Iceberg v3</strong>, which adds deletion vectors, row lineage and the VARIANT type, became generally available in Snowflake in May 2026 and was in public preview on Databricks in April 2026. A v3 table is unreadable by engines that only support v2, so upgrade a format version only after every reader supports it.'),
 note('Details of each format are in the Delta Lake, Apache Iceberg and Apache Hudi cards. Feature support moves quickly; check each engine\'s documentation for the exact version you run.'),
])

COMPAT = ('compatibility', 'Compatibility and Schema Evolution', [
 p('Data outlives the code that writes it. A schema change that is harmless for the producer can break ten consumers, so an architect defines <strong>which changes are allowed, how they are checked, and how breaking changes are rolled out</strong>.'),
 h3('The four kinds of compatibility'),
 table(['Mode', 'Meaning', 'Upgrade order'], [
  ['Backward', 'Consumers using the new schema can read data written with the old one', 'Upgrade consumers first'],
  ['Forward', 'Consumers using the old schema can read data written with the new one', 'Upgrade producers first'],
  ['Full', 'Both directions', 'Any order'],
  ['None', 'No guarantee', 'Coordinated release, everyone at once'],
 ]),
 p('Schema registries add <strong>transitive</strong> variants: the new schema must be compatible with <em>all</em> earlier versions, not only the previous one. This matters when consumers can replay old data, such as a Kafka topic kept for months.'),
 h3('Tested: which changes break readers'),
 p('We wrote Avro records with one schema and read them with another, in both directions:'),
 table(['Change', 'New reader, old data (backward)', 'Old reader, new data (forward)'], [
  ['Add a field with a default', 'OK', 'OK'],
  ['Add a field without a default', '<strong>Fails</strong>', 'OK'],
  ['Remove a field that had no default', 'OK', '<strong>Fails</strong>'],
  ['Remove a field that had a default', 'OK', 'OK'],
  ['Widen int to long', 'OK', '<strong>Fails</strong>'],
  ['Narrow long to int', '<strong>Fails</strong>', 'OK'],
  ['Rename without an alias', '<strong>Fails</strong>', '<strong>Fails</strong>'],
  ['Rename with an alias', 'OK', '<strong>Fails</strong>'],
  ['Make a field optional (null by default)', 'OK', 'OK while values are present'],
 ]),
 p('The pattern to remember: <strong>defaults make changes safe</strong>, renames are almost never free, and an alias only helps the new reader. That is why many teams default to <strong>full</strong> compatibility for shared topics: add optional fields with defaults, and never rename or retype in place.'),
 h3('Schema registries'),
 table(['Registry', 'Where'], [
  ['Confluent Schema Registry', 'Kafka and Confluent; Avro, Protobuf, JSON Schema'],
  ['AWS Glue Schema Registry', 'MSK, Kinesis'],
  ['Azure Schema Registry', 'Event Hubs'],
  ['Apicurio Registry', 'Open source'],
 ]),
 p('A registry stores every version of a schema and <strong>rejects incompatible versions when the producer registers them</strong>, so a breaking change fails at deploy time rather than in a consumer at 3 a.m. Protobuf follows similar rules through field numbers: never reuse or renumber a field.'),
 h3('Tables evolve differently'),
 table(['Change', 'Delta Lake', 'Iceberg', 'Plain Parquet'], [
  ['Add a column', 'Yes', 'Yes', 'Yes, but readers may miss it'],
  ['Rename a column', 'Needs column mapping', 'Yes, columns tracked by ID', 'Breaks readers'],
  ['Drop a column', 'Needs column mapping', 'Yes', 'Breaks readers'],
  ['Widen a type', 'Type widening on newer versions', 'Safe promotions, such as int to long', 'Risky'],
  ['Change partitioning', 'Rewrite, or use liquid clustering', 'Partition evolution without rewrite', 'Rewrite'],
 ]),
 note('Tested in the other cards: on Delta Lake 3.2, a rename and a drop both failed until column mapping was enabled, and changing INT to BIGINT failed. Appending an extra column to plain Parquet succeeded, but the new column was invisible when reading the folder.'),
 h3('Rolling out a breaking change: expand and contract'),
 step(1, 'Expand.', 'Add the new column or field alongside the old one, for example <code>email_address</code> next to <code>email</code>.'),
 step(2, 'Dual-write.', 'Producers fill both, so old and new consumers keep working.'),
 step(3, 'Migrate consumers.', 'Lineage lists every consumer; each moves to the new field, tracked to completion.'),
 step(4, 'Deprecate.', 'Announce a removal date in the catalog and data contract.'),
 step(5, 'Contract.', 'Remove the old field once nothing reads it, which lineage and query logs can prove.'),
 h3('Other compatibility an architect manages'),
 table(['Area', 'Rule of thumb'], [
  ['Data products and APIs', 'Semantic versioning: a breaking change means a new major version, such as /v2, with the old one kept for an agreed period'],
  ['SQL dialects', 'Prefer ANSI SQL in shared logic; translate with tools such as SQLGlot when migrating engines'],
  ['File formats', 'Parquet for analytics, Avro or Protobuf for messages, JSON only at the edges'],
  ['Time', 'Store timestamps in UTC; convert at display time'],
  ['Codes and encodings', 'UTF-8 text; ISO 8601 dates, ISO 3166 country codes, ISO 4217 currencies'],
  ['Numbers', 'DECIMAL for money, never floating point'],
  ['Client libraries', 'Pin versions; test upgrades in a staging environment against real data'],
 ]),
])

RELIABILITY = ('reliability', 'Reliability and Consistency Patterns', [
 p('Pipelines fail: networks drop, jobs are retried, data arrives late or twice. Reliable architecture does not try to prevent every failure; it makes failure <strong>safe to repeat</strong>.'),
 table(['Pattern', 'Problem it solves', 'How'], [
  ['Idempotent writes', 'A retried job duplicates data', 'MERGE on a business key, or overwrite a whole partition, instead of plain append'],
  ['At-least-once plus dedupe', 'Streams can redeliver messages', 'Deduplicate on an event ID within a time window'],
  ['Exactly-once', 'Duplicates are unacceptable, such as payments', 'Checkpointed source offsets plus a transactional or idempotent sink'],
  ['Retries with backoff', 'Temporary failures', 'Retry with increasing waits; give up after a limit and alert'],
  ['Dead-letter queue', 'Bad records block the stream', 'Divert failures to a separate table or topic for review'],
  ['Replay and backfill', 'Logic changed or data was wrong', 'Keep raw data, make jobs parameterised by date, rerun a range'],
  ['Watermarks', 'Late-arriving events', 'Wait a bounded time, then finalise; route later data separately'],
  ['Write-audit-publish', 'Bad data reaching consumers', 'Write to a hidden area, test it, then publish atomically'],
 ]),
 h3('Write-audit-publish on different platforms'),
 table(['Platform', 'How to stage, test and publish'], [
  ['Iceberg', 'Write to a branch, validate, then fast-forward main'],
  ['Delta / Databricks', 'Write to a staging table, test, then swap or MERGE into production'],
  ['Snowflake', 'Zero-copy clone, load and test the clone, then swap tables'],
  ['Any lake', 'Git-like branching with lakeFS or Project Nessie'],
  ['dbt', 'dbt build: tests run after each model and failures stop downstream models'],
 ]),
 h3('Consistency across systems'),
 p('A single Delta, Iceberg or Snowflake table gives ACID transactions. Across systems there is no shared transaction: a row can be in the orders database but not yet in the lakehouse. Architects design for <strong>eventual consistency</strong> and make the delay explicit, with a freshness SLA per dataset.'),
 ul(['<strong>CAP:</strong> during a network partition a distributed system must choose between consistency and availability; most data platforms choose availability and catch up later',
     '<strong>Transactional outbox:</strong> an application writes the business change and an event row in the same database transaction, and a relay publishes the event, so the two cannot disagree (see the Data Architecture Patterns card)',
     '<strong>Reconciliation:</strong> compare counts and totals between source and target daily; it is the safety net for every pattern above']),
 note('The idempotency patterns are tested in the Data Modelling and dbt cards, where MERGE reruns created no duplicates while plain append did.'),
])

SCALE = ('scalability', 'Scalability, Performance and Workload Isolation', [
 p('Modern platforms <strong>separate storage from compute</strong>: data sits once in cheap object storage or a warehouse\'s storage layer, and any number of compute clusters read it. This is what lets an architect scale and isolate workloads independently.'),
 table(['Lever', 'What it does', 'Examples'], [
  ['Scale up', 'A bigger cluster or warehouse for one heavy job', 'Larger warehouse size, bigger instances'],
  ['Scale out', 'More clusters for more concurrent users', 'Snowflake multi-cluster warehouses, Databricks SQL warehouse scaling, Redshift concurrency scaling'],
  ['Workload isolation', 'Separate compute so ETL never slows dashboards', 'One warehouse or cluster per workload; BigQuery reservations'],
  ['Data layout', 'Read less data', 'Partitioning, clustering, Z-order, sort keys, file sizing'],
  ['Pre-computation', 'Answer common questions in advance', 'Materialised views, aggregate tables, BI extracts'],
  ['Caching', 'Avoid repeating work', 'Result caches, local SSD caches, semantic-layer caches'],
 ]),
 h3('Isolation by workload'),
 pre('''
                 one copy of the data
                          │
   ┌──────────────┬───────┴──────┬──────────────┐
   │ ETL compute   │ BI warehouse │ Data science  │ Ad hoc SQL
   │ scheduled,    │ always on,   │ GPU or large  │ small, auto-
   │ job clusters  │ auto-scaling │ memory        │ suspends
   └──────────────┴──────────────┴──────────────┘
     each billed and tagged to its own team'''),
 h3('Multi-tenancy'),
 table(['Model', 'Isolation', 'Cost', 'Use when'], [
  ['Separate account or workspace per tenant', 'Strongest', 'Highest', 'Regulated clients, strict contracts'],
  ['Separate catalog or database', 'Strong', 'Medium', 'Business units, data residency'],
  ['Separate schema', 'Moderate', 'Low', 'Teams inside one unit'],
  ['Shared tables with row-level security', 'Logical only', 'Lowest', 'Many small tenants, SaaS analytics'],
 ]),
 h3('Capacity planning'),
 p('Estimate from data volume, growth rate, concurrency and freshness: for example, "5 TB growing 60% a year, 200 dashboard users at 9 a.m., hourly refresh". Load-test with realistic data before go-live, because skew, small files and concurrency show up only at real scale. Then set budgets and alerts, since elastic platforms scale costs as easily as performance.'),
])

EVENTS = ('event-driven', 'Event-Driven Architecture', [
 p('Instead of systems asking each other for data, an <strong>event-driven</strong> architecture has systems publish facts, such as <em>OrderPlaced</em>, to a durable log that many consumers read independently.'),
 table(['Concept', 'Meaning'], [
  ['Event vs command', 'An event states something happened (OrderPlaced); a command asks for something (ShipOrder)'],
  ['Topic and partition', 'Events with the same key go to one partition, which preserves their order'],
  ['Retention and compaction', 'Keep events for a period, or keep only the latest value per key'],
  ['Event sourcing', 'Store every change as an event; current state is rebuilt by replaying them'],
  ['CQRS', 'Separate models for writing and for reading, kept in sync by events'],
  ['Exactly-once in Kafka', 'Idempotent producers and transactions within Kafka; end to end needs an idempotent sink too'],
 ]),
 h3('Design decisions'),
 ul(['<strong>Choose the key carefully:</strong> ordering is only guaranteed within a partition, so key by the entity whose order matters, such as order_id',
     '<strong>Govern schemas:</strong> every topic has a registered schema and a compatibility mode',
     '<strong>Avoid personal data in topics where possible:</strong> messages are hard to delete from a retained log, so send IDs and keep details in a governed table',
     '<strong>Plan replay:</strong> retention must cover the longest backfill you may need',
     '<strong>Land events in the lakehouse:</strong> bronze tables keep the full history for analytics, beyond the topic\'s retention']),
])

SEMANTIC = ('semantic', 'Enterprise Modelling and the Semantic Layer', [
 p('Physical models were covered in the Data Modelling card. At enterprise level the architect also standardises <strong>meaning</strong>, so that "revenue" or "active customer" is the same number in every tool.'),
 table(['Concept', 'Purpose'], [
  ['Enterprise data model', 'A high-level map of the main business entities and their relationships across all systems'],
  ['Canonical model', 'A shared format for data exchanged between systems, so each system maps to one model rather than to every other system'],
  ['Conformed dimensions', 'One customer, product and date dimension reused by every fact table'],
  ['Reference data', 'Shared code lists: countries, currencies, status codes'],
  ['Semantic layer', 'Business metrics defined once, used by every BI and AI tool'],
 ]),
 h3('Semantic layer options'),
 table(['Tool', 'Notes'], [
  ['dbt Semantic Layer (MetricFlow)', 'Metrics defined in the dbt project'],
  ['Looker (LookML)', 'Semantic modelling inside Looker'],
  ['Power BI semantic models', 'Shared datasets in Microsoft Fabric and Power BI'],
  ['Databricks metric views', 'Metrics defined in Unity Catalog'],
  ['Snowflake semantic views', 'Metrics and relationships defined in Snowflake'],
  ['Cube, AtScale', 'Independent semantic layers over many sources'],
 ]),
 p('A semantic layer also matters for AI: natural-language tools such as chat-with-data assistants answer far more reliably when metrics and relationships are defined explicitly rather than guessed from table names.'),
 h3('Standards worth fixing early'),
 ul(['Naming: <code>snake_case</code>, consistent prefixes such as <code>dim_</code> and <code>fact_</code>, no abbreviations outside an agreed glossary',
     'Keys: surrogate keys in dimensions, business keys kept for tracing',
     'Time: UTC storage, an explicit time zone column where local time matters',
     'Money: DECIMAL with currency code; never mix currencies in one column',
     'Nulls and unknowns: a defined unknown member rather than silent NULLs']),
])

OBSERVABILITY = ('observability', 'Observability and Operations', [
 p('A platform in production needs the same discipline as any software system. <strong>Data observability</strong> watches the data itself, not just whether jobs succeeded, because a job can succeed while writing wrong data.'),
 table(['Pillar', 'Question', 'Signal'], [
  ['Freshness', 'Is the data up to date?', 'Time since last update'],
  ['Volume', 'Did we get the expected amount?', 'Row counts against history'],
  ['Schema', 'Did the structure change?', 'Added, removed or retyped columns'],
  ['Distribution', 'Do the values look normal?', 'Null rates, ranges, category mix'],
  ['Lineage', 'What is affected?', 'Upstream causes, downstream impact'],
 ]),
 h3('SLIs, SLOs and SLAs'),
 table(['Term', 'Meaning', 'Example'], [
  ['SLI (indicator)', 'What you measure', 'Minutes after 06:00 that gold sales tables were ready'],
  ['SLO (objective)', 'Internal target', 'Ready by 07:00 on 99% of days'],
  ['SLA (agreement)', 'Promise to consumers, often with consequences', 'Ready by 08:00 or the business is notified'],
 ]),
 h3('Tools'),
 table(['Need', 'Options'], [
  ['Data observability', 'Monte Carlo, Bigeye, Soda, Elementary (dbt), Lakehouse Monitoring'],
  ['Pipeline and infrastructure monitoring', 'Datadog, Grafana, cloud monitoring services'],
  ['Platform usage and cost', 'System tables and account usage views on each platform'],
  ['Incidents', 'PagerDuty, Opsgenie, ServiceNow'],
 ]),
 h3('Operating model'),
 ul(['<strong>Everything as code:</strong> infrastructure with Terraform, Bicep or CloudFormation; jobs with Asset Bundles, dbt or similar; permissions as code where possible',
     '<strong>Environments:</strong> dev, test and prod separated by account, workspace or catalog, with production data access restricted',
     '<strong>CI/CD:</strong> every change reviewed and tested before deployment, including data tests on representative data',
     '<strong>Runbooks and on-call:</strong> a documented response for each critical pipeline, and blameless reviews after incidents',
     '<strong>Change management:</strong> data contracts and lineage-based impact checks before breaking changes']),
])

FAQ_EXPERT = [
 ['Delta, Iceberg or Hudi?', 'Delta when Databricks or Fabric is the main engine; Iceberg when many engines share data or on AWS, Snowflake and BigQuery; Hudi or Paimon for heavy upserts and Flink streaming'],
 ['Backward vs forward compatibility?', 'Backward: new readers read old data, so upgrade consumers first. Forward: old readers read new data, so upgrade producers first'],
 ['Which schema changes are safe?', 'Adding optional fields with defaults. Renames, removing required fields and narrowing types break someone'],
 ['How do you make a breaking change safely?', 'Expand and contract: add the new field, dual-write, migrate consumers using lineage, deprecate, then remove'],
 ['How do you make pipelines idempotent?', 'MERGE on a business key or overwrite whole partitions, so a rerun produces the same result'],
 ['What is write-audit-publish?', 'Write to a hidden branch, clone or staging table, validate, then publish atomically'],
 ['How do you isolate workloads?', 'Separate compute per workload over shared storage, with each tagged and budgeted'],
 ['What is a semantic layer?', 'Business metrics defined once and reused by every BI and AI tool, so numbers agree'],
 ['What are the pillars of data observability?', 'Freshness, volume, schema, distribution and lineage'],
 ['SLI vs SLO vs SLA?', 'The measurement, the internal target, and the external promise'],
 ['Why keep personal data out of Kafka topics?', 'Retained logs are hard to erase selectively; send IDs and keep details in governed tables'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'styles':
            blocks = [b.replace('For an architect, this separates the choice of storage from the choice of engine.',
                                'For an architect, this separates the choice of storage from the choice of engine. The next section explains which format to choose.') for b in blocks]
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_EXPERT) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'styles':
            out.append(FORMATS)
        if sid == 'integration':
            out += [COMPAT, RELIABILITY, SCALE, EVENTS, SEMANTIC]
        if sid == 'quality':
            out.append(OBSERVABILITY)
    return out
