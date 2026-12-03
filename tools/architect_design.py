"""Architecture design interview questions and scenario-based trade-off questions.
Code tested in test_design.py (PySpark 3.5, Delta Lake 3.2)."""
from docmerge import *
from architect_modelling import summary

def nw(x):
    return f'<span style="white-space: nowrap;">{x}</span>'

def say(text):
    return summary([text])

def scenario(text):
    return note('<strong>Scenario:</strong> ' + text)

INGEST = '''
# One config row per source object; one generic loader for all of them
# ingest_config: source | source_object | target | load_type | keys | watermark_col | active
def ingest(cfg):
    df = spark.table(cfg.source_object)            # or JDBC, files, API, CDC feed
    if cfg.load_type == "incremental":
        wm = spark.sql(f"SELECT MAX(last_value) FROM ingest_watermark "
                       f"WHERE target = '{cfg.target}'").first()[0]
        if wm:
            df = df.filter(F.col(cfg.watermark_col) > wm)
    df = (df.withColumn("_source", F.lit(cfg.source))
            .withColumn("_loaded_at", F.current_timestamp()))
    n = df.count()
    if not spark.catalog.tableExists(cfg.target) or cfg.load_type == "full":
        df.write.format("delta").mode("overwrite").saveAsTable(cfg.target)
    else:
        df.createOrReplaceTempView("incoming")
        on = " AND ".join(f"t.{k} = s.{k}" for k in cfg.keys.split(","))
        spark.sql(f"MERGE INTO {cfg.target} t USING incoming s ON {on} "
                  "WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
    if cfg.load_type == "incremental" and n:
        new_wm = df.agg(F.max(cfg.watermark_col)).first()[0]
        spark.sql(f"DELETE FROM ingest_watermark WHERE target = '{cfg.target}'")
        spark.sql(f"INSERT INTO ingest_watermark VALUES ('{cfg.target}', '{new_wm}')")
    return n

for cfg in spark.table("ingest_config").filter("active").collect():
    ingest(cfg)'''

VERSION_MERGE = '''
MERGE INTO account_balance t
USING (
  SELECT account_id, balance, version FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY version DESC) AS rn
    FROM events) WHERE rn = 1           -- latest event per key within the batch
) s
ON t.account_id = s.account_id
WHEN MATCHED AND s.version > t.version THEN UPDATE SET *   -- older or repeated events change nothing
WHEN NOT MATCHED THEN INSERT *;'''

RECON = '''
-- Level 1: counts and totals
SELECT 'source' AS side, COUNT(*) AS row_count, SUM(amount) AS total_amount FROM source_orders
UNION ALL
SELECT 'target', COUNT(*), SUM(amount) FROM target_orders;

-- Level 2: row-level differences by hash
WITH s AS (SELECT order_id, sha2(concat_ws('|', customer_id, amount), 256) AS h FROM source_orders),
     t AS (SELECT order_id, sha2(concat_ws('|', customer_id, amount), 256) AS h FROM target_orders)
SELECT COALESCE(s.order_id, t.order_id) AS order_id,
       CASE WHEN t.order_id IS NULL THEN 'missing in target'
            WHEN s.order_id IS NULL THEN 'extra in target'
            ELSE 'values differ' END AS issue
FROM s FULL OUTER JOIN t ON s.order_id = t.order_id
WHERE s.h IS DISTINCT FROM t.h;'''

DESIGN = ('design-questions', 'Architecture Design Interview Questions', [
 p('Design questions have no single right answer. Interviewers look for a structured approach: <strong>clarify requirements</strong>, propose an <strong>architecture</strong>, justify <strong>key decisions and trade-offs</strong>, and cover <strong>governance, security and operations</strong>. Use the same five steps for every question below.'),
 table(['Step', 'What to say', 'Time'], [
  ['1. Clarify', 'Users, use cases, data volumes, latency, regulations, existing tools, constraints', '3–5 min'],
  ['2. High-level design', 'Sources → ingestion → storage layers → processing → serving, on a whiteboard', '5–10 min'],
  ['3. Deep dive', 'Two or three hard parts: the ones specific to this problem', '10–15 min'],
  ['4. Non-functional', 'Quality, lineage, security, reliability, cost, scaling', '5 min'],
  ['5. Trade-offs and roadmap', 'What you chose, what you rejected and why, and how you would deliver in phases', '3–5 min'],
 ]),

 # ---------------------------------------------------------------- Q1
 h3('Q1. Design a risk data platform'),
 p('<strong>Clarify first.</strong> Which risks: market, credit, liquidity, operational? Which outputs: daily VaR and Expected Shortfall, credit exposure per counterparty and group, IFRS 9 expected credit loss, regulatory reports? Which deadlines: overnight (T+1) or intraday? Volumes: millions of trades and positions, plus scenario vectors that can reach billions of values. Regulation: <strong>BCBS 239</strong>, the Basel Committee\'s principles for risk data aggregation and reporting, which demand accuracy, completeness, timeliness, adaptability and traceability.'),
 pre('''
 SOURCES                      INGEST                LAKEHOUSE (Delta / Iceberg)
 trading (Murex, Calypso) --> CDC + Kafka   -->     bronze: raw trades, positions, loans,
 loans, cards, treasury   --> batch EOD files               market data, as delivered
 market data (Bloomberg,  --> vendor feeds          silver: conformed trade model, cleansed,
   Refinitiv), curves                                       joined to golden reference data
 counterparty MDM, instrument master, GL  ------>   gold:   positions by business date + snapshot
                                                          |
                                     RISK CALCULATION (Spark, compute grid, Python/QuantLib)
                                     VaR / ES, sensitivities, exposures, PD-LGD-EAD, ECL
                                                          |
                                     RESULTS STORE: risk cube by business date, run id,
                                     legal entity, desk, counterparty hierarchy, scenario
                                                          |
                     risk dashboards  |  limit monitoring  |  regulatory reports (COREP, FR Y-14)

 CROSS-CUTTING: CDEs and DQ rules, lineage to every report cell, reconciliation to front office
                and general ledger, four-eyes sign-off, bitemporal history, access control'''),
 table(['Design decision', 'What I would do and why'], [
  ['Business date and snapshots', 'Every record carries a business date and an official end-of-day <strong>snapshot</strong> (cut-off). Risk runs read a frozen snapshot, so results can be reproduced exactly, even years later'],
  ['Reference data', 'Counterparty and legal-entity hierarchy from MDM (LEI, ultimate parent), instrument master, market data snapshots; exposures must roll up to the group correctly'],
  ['Common trade model', 'Map every trading system into one conformed model (inspired by FpML or ISDA CDM) in silver, so calculations do not depend on each source format'],
  ['Calculation layer', 'Spark for aggregation and scenario processing; a compute grid or Spark with pandas UDFs for pricing; versioned models and parameters stored with every run'],
  ['Results store', 'Partition by business date and run id; keep each run immutable; restatements create a new run, never overwrite'],
  ['History', 'Bitemporal: valid date plus recorded time, so "what did we report on 31 March?" and "what do we now know about 31 March?" are both answerable'],
  ['Quality and reconciliation', 'Completeness checks per source (did every desk send its file?), reconciliation of positions to front office and balances to the general ledger, before a run starts'],
  ['Adaptability (ad hoc requests)', 'Granular results kept at trade or position level, so new aggregations for supervisors can be produced without new pipelines'],
  ['Controls', 'Lineage from report cell to source, data quality dashboards per critical data element, sign-off workflow, audit trail'],
  ['Security', 'Entitlements by legal entity, desk and region; masking of client identifiers; data residency for regional regulators'],
 ]),
 say('"I would build a lakehouse with medallion layers and an explicit <strong>business date and snapshot</strong> model, so every risk run is reproducible. Trades, positions and loans arrive by CDC and end-of-day files, are mapped into one conformed trade model and enriched with golden counterparty, instrument and market data. A calculation layer produces VaR, Expected Shortfall, exposures and expected credit loss into an immutable results store keyed by business date and run. Around it I put BCBS 239 controls: critical data elements with quality rules, reconciliation to front office and the general ledger before each run, lineage to every report cell, bitemporal history and sign-off workflows."'),

 # ---------------------------------------------------------------- Q2
 h3('Q2. How would you integrate 50 different source systems?'),
 p('The wrong answer is "build 50 pipelines". The right answer is an <strong>ingestion factory</strong>: classify the sources, build one reusable pattern per source type, and drive everything from metadata.'),
 table(['Source type', 'Pattern', 'Tools'], [
  ['Relational databases (OLTP)', 'Change data capture from the transaction log; initial snapshot, then changes', 'Debezium + Kafka, Oracle GoldenGate, Qlik Replicate, AWS DMS, Lakeflow Connect'],
  ['SaaS applications', 'Managed connectors using the vendor API', 'Fivetran, Airbyte, Lakeflow Connect, Azure Data Factory'],
  ['Files from partners and mainframes', 'Landing zone + incremental file ingestion', 'Auto Loader, Snowpipe, SFTP to cloud storage'],
  ['Events and IoT', 'Streaming into the lakehouse', 'Kafka, Kinesis, Event Hubs + Structured Streaming'],
  ['Internal APIs', 'Scheduled API extraction with pagination and retries', 'Custom Python, Airflow, Data Factory'],
  ['Legacy with no access', 'Agreed extract files with a data contract', 'File drops, then the file pattern'],
 ]),
 ul(['<strong>Metadata-driven framework</strong>: one config table holds source, object, target, load type (full or incremental), keys and watermark column. One generic, tested loader reads it, so adding a source is a config row, not new code',
     '<strong>Standard landing and bronze</strong>: every source lands the same way with load metadata (_source, _loaded_at, file name), so downstream logic is uniform',
     '<strong>Data contracts</strong> per source: schema, keys, frequency, owner, quality rules; schema drift is detected and alerted, not silently loaded',
     '<strong>Onboarding in waves</strong>: prioritise by business value and complexity; build the patterns with the first 5 sources, then onboard the rest quickly',
     '<strong>Operations</strong>: one monitoring dashboard for all 50 (freshness, row counts, failures), secrets in a vault, retries and dead-letter handling, lineage registered automatically']),
 pre(INGEST),
 note('Tested on PySpark 3.5 with Delta Lake 3.2 and three sources (two incremental, one full). Run 1 loaded 2, 2 and 2 rows. Run 2, with no source changes, loaded 0 and 0 incremental rows (the full-refresh table reloaded 2). Run 3 picked up exactly one changed and one new customer and merged them by key.'),
 say('"I would not build 50 pipelines. I would classify the sources into a handful of types (databases, SaaS, files, events, APIs) and build one reusable pattern each: CDC for databases, managed connectors for SaaS, Auto Loader for files, streaming for events. A metadata-driven framework makes onboarding a configuration change. Every source lands in a standard bronze format with a data contract, schema-drift alerts and one monitoring view. I would deliver in waves, proving the patterns on the first few sources."'),

 # ---------------------------------------------------------------- Q3
 h3('Q3. How would you build a centralised data catalog?'),
 p('The full design, with tools, metadata types and tested examples, is in the section <em>Implementing Centralised Metadata, Lineage, Governance and Security</em>. In an interview, answer in this order:'),
 table(['Step', 'Key point'], [
  ['1. Purpose and owners', 'Start from use cases: discovery, trust, compliance, impact analysis. Set up domain owners and stewards before buying a tool'],
  ['2. Choose the platform', 'Collibra or Alation for business-led governance, DataHub or OpenMetadata for engineering-led and open source, Purview for Microsoft estates; native catalogs (Unity Catalog, Glue, Dataplex) stay as sources'],
  ['3. Harvest automatically', 'Connectors for every platform on a schedule; push lineage with OpenLineage; register Kafka topics, APIs and BI reports'],
  ['4. Add business context', 'Glossary terms, owners, domains and certification on the most used and most critical assets first'],
  ['5. Classify and connect to security', 'One tag vocabulary; tags synced to platforms where ABAC policies enforce them'],
  ['6. Show trust signals', 'Quality scores, freshness, usage and certification next to each dataset'],
  ['7. Drive adoption', 'Access requests through the catalog, catalog links in BI tools and pull requests, search in chat tools'],
  ['8. Measure', 'Coverage of owners, descriptions, classification and lineage per domain; active users; time to find data'],
 ]),
 say('"A catalog succeeds through ownership and automation, not the tool. I would set up domain owners first, choose a central platform that fits the culture, harvest metadata and lineage automatically from every system, add business context starting with critical data, connect classifications to native security policies, show quality and usage signals, and measure coverage per domain."'),

 # ---------------------------------------------------------------- Q4
 h3('Q4. How would you handle batch and streaming data?'),
 table(['Architecture', 'How it works', 'Verdict'], [
  ['Lambda', 'Separate batch layer (accurate) and speed layer (fast); results merged at query time', 'Two codebases that drift apart; mostly legacy today'],
  ['Kappa', 'Everything is a stream; reprocessing means replaying the log', 'Simple model, but replaying years of history from Kafka is expensive'],
  ['Unified lakehouse', 'Streams and batch both read and write the same ACID tables (Delta, Iceberg); one engine and often the same code', 'The common modern choice'],
 ]),
 ul(['<strong>Decide per use case, by latency need</strong>: fraud scoring and alerts need seconds; most reporting is fine hourly or daily. Streaming everything raises cost and complexity for no benefit',
     '<strong>Same tables, same logic</strong>: Spark Structured Streaming runs continuously for low latency, or with <code>trigger(availableNow=True)</code> to process only new data as an incremental batch job, using the same code and checkpoint. The medallion section shows a tested run: 10 rows, then 0 new on re-run, then only the 3 new rows',
     '<strong>Late and out-of-order data</strong>: event-time windows with watermarks; idempotent MERGE by key and version (Q5)',
     '<strong>Backfills</strong>: rerun the batch path over historical partitions into the same tables, without touching the live stream',
     '<strong>Exactly-once results</strong>: checkpoints plus transactional sinks (Delta) or idempotent writes',
     '<strong>Serving</strong>: real-time needs may go to a low-latency store (Redis, Cassandra, Druid, Pinot) fed from the stream, while analytics reads the lakehouse']),
 say('"I choose latency per use case rather than streaming everything. Architecturally I prefer a unified lakehouse over Lambda: streaming and batch jobs write the same Delta or Iceberg tables, often with the same Structured Streaming code, running continuously where seconds matter and as incremental availableNow jobs elsewhere. I handle late data with watermarks and idempotent merges, backfill through the batch path, and serve real-time lookups from a low-latency store when needed."'),

 # ---------------------------------------------------------------- Q5
 h3('Q5. How would you ensure data consistency across systems?'),
 p('First clarify which consistency: <strong>copies</strong> of the same data agreeing (source vs warehouse vs cache), <strong>meaning</strong> agreeing (the same "revenue" everywhere), or <strong>transactions</strong> spanning several systems.'),
 table(['Technique', 'Problem it solves'], [
  ['One system of record per entity', 'Everyone knows which copy wins; others are read-only replicas'],
  ['CDC instead of dual writes', 'An application writing to its database and to Kafka separately loses messages when one write fails; CDC reads the committed log instead'],
  ['Transactional outbox', 'The service writes the change and an outbox event in one database transaction; a relay publishes the event, so state and events never disagree'],
  ['Idempotent, version-guarded upserts', 'Retries, duplicates and out-of-order events cannot overwrite newer data'],
  ['ACID table formats', 'Readers never see half-written data (Delta, Iceberg)'],
  ['Sagas', 'Multi-service business processes use compensating steps instead of distributed transactions'],
  ['MDM, conformed dimensions, semantic layer', 'Same customer and same metric definitions everywhere'],
  ['Data contracts', 'Producers cannot change schemas or meaning without notice'],
  ['Reconciliation', 'Detects drift that slipped through: counts, totals and row hashes compared regularly'],
  ['Consistency SLAs', 'Agree how stale a replica may be (eventual consistency within, say, 5 minutes) and monitor it'],
 ]),
 p('A version-guarded MERGE makes replays and late events harmless:'),
 pre(VERSION_MERGE),
 note('Tested on Delta Lake 3.2: versions 1 and 2, then 3, then a late duplicate of version 2, then a replay of version 3. The final balance is 120.00 at version 3, as it should be.'),
 p('Reconciliation catches what prevention misses. Compare totals first, then rows:'),
 pre(RECON),
 table(['Check', 'Result in the test', 'Lesson'], [
  ['Counts', 'Source 4, target 4', 'Counts alone said everything was fine'],
  ['Totals', 'Source 265.5, target 267.5', 'Something is wrong'],
  ['Row hashes', 'Order 11 values differ, order 13 missing in target, order 14 extra in target', 'Exactly what to fix'],
 ]),
 say('"I start by clarifying which consistency we need. Then: one system of record per entity; CDC or the transactional outbox instead of dual writes; idempotent, version-guarded upserts so retries and out-of-order events are harmless; ACID tables; sagas for cross-service processes; MDM and a semantic layer for consistent meaning; and data contracts. Finally I reconcile counts, totals and row hashes regularly, because matching counts can hide wrong values, and I monitor freshness against an agreed consistency SLA."'),
])

# ---------------------------------------------------------------------------------------------- trade-offs
TRADEOFFS = ('tradeoffs', 'Scenario-Based Trade-off Questions', [
 p('"X vs Y" questions test judgement, not memory. A strong answer has three parts: <strong>the real difference</strong> in one sentence, <strong>a comparison</strong> on the dimensions that matter, and <strong>a decision for the scenario</strong> with the reason. Avoid "it depends" without saying what it depends on.'),

 h3('1. Delta Lake vs Apache Iceberg'),
 scenario('A company runs Databricks for engineering, but finance queries the same data from Snowflake and analysts use Trino. Which table format?'),
 table(['', 'Delta Lake', 'Apache Iceberg'], [
  [nw('Origin'), 'Databricks; now a Linux Foundation project', 'Netflix; Apache Software Foundation project'],
  [nw('Core features'), 'ACID, time travel, schema evolution, MERGE, Change Data Feed, liquid clustering, deletion vectors', 'ACID, time travel, schema and <strong>partition evolution</strong>, <strong>hidden partitioning</strong>, branching and tagging'],
  [nw('Engine support'), 'Best in Databricks and Spark; readable by many engines through connectors', 'Broadest multi-engine support: Spark, Flink, Trino, Snowflake, BigQuery, Athena, Dremio'],
  [nw('Catalogs'), 'Unity Catalog', 'REST catalog standard: Polaris, Unity Catalog, Glue, Nessie and others'],
  [nw('Interoperability'), '<strong>UniForm</strong> writes Iceberg metadata as well, so Iceberg engines can read Delta tables', 'Native format for most non-Databricks engines'],
  [nw('Best fit'), 'Databricks-centric platforms wanting the deepest optimisation', 'Multi-engine, vendor-neutral platforms'],
 ]),
 say('"For this scenario I would choose <strong>Iceberg</strong> if no single engine dominates, because Snowflake, Trino and Spark all read and write it natively. If Databricks is the main engine, I would keep <strong>Delta with UniForm</strong>, so Databricks gets full Delta optimisations and Snowflake and Trino read the same tables as Iceberg. Either way the key decision is the catalog, since the formats are converging."'),
 note('The section <em>Choosing an Open Table Format</em> covers the formats in more depth.'),

 h3('2. MongoDB vs PostgreSQL'),
 scenario('An e-commerce company needs a product catalogue where each category has different attributes, and an order and payment system. Which database for each?'),
 table(['', 'MongoDB', 'PostgreSQL'], [
  [nw('Model'), 'Documents (BSON), flexible schema per document', 'Relational tables with a defined schema; also JSONB for semi-structured data'],
  [nw('Queries'), 'Rich document queries and aggregation pipeline; joins via $lookup are limited', 'Full SQL: joins, window functions, CTEs, constraints, foreign keys'],
  [nw('Transactions'), 'Single-document atomic; multi-document ACID transactions since version 4.0, with more overhead', 'Mature ACID transactions across any tables'],
  [nw('Scaling'), 'Built-in horizontal sharding and replica sets', 'Vertical scaling, read replicas, partitioning; horizontal via extensions such as Citus'],
  [nw('Integrity'), 'Enforced mostly by the application (optional schema validation)', 'Enforced by the database: constraints, foreign keys, types'],
  [nw('Extras'), 'Atlas Search, vector search in Atlas, time series collections', 'Extensions: PostGIS (geo), pgvector (vectors), TimescaleDB'],
  [nw('Best fit'), 'Varied, evolving document-shaped data at high scale: catalogues, content, user profiles, event data', 'Relational, consistency-critical data: orders, payments, ledgers, inventory'],
 ]),
 say('"I would use <strong>PostgreSQL</strong> for orders and payments, because they are relational and need strict transactions, constraints and joins. For the product catalogue, <strong>MongoDB</strong> fits well because attributes vary by category and documents map directly to the API. If the team wants one database, PostgreSQL with JSONB columns for the variable attributes is a strong alternative. For analytics, both feed the lakehouse through CDC."'),

 h3('3. Data lake vs data warehouse'),
 scenario('A retailer wants BI dashboards on sales, plus data science on clickstream logs, images and customer reviews. Lake, warehouse, or both?'),
 table(['', 'Data lake', 'Data warehouse'], [
  [nw('Data'), 'Any: structured, semi-structured, unstructured (logs, images, text)', 'Structured, modelled data'],
  [nw('Schema'), 'Schema on read', 'Schema on write'],
  [nw('Storage'), 'Cheap object storage in open file formats', 'Managed, optimised storage (often proprietary)'],
  [nw('Users'), 'Data engineers, data scientists, ML', 'Analysts, BI users, finance'],
  [nw('Strengths'), 'Scale, flexibility, low cost, ML and AI workloads', 'Fast SQL, concurrency, governance, ease of use'],
  [nw('Risk'), 'Becomes a "data swamp" without governance; weak transactions (before table formats)', 'Expensive for raw and unstructured data; less suited to ML'],
 ]),
 say('"Today I would build a <strong>lakehouse</strong>: open table formats such as Delta or Iceberg on object storage give lake flexibility for clickstream, images and reviews, plus warehouse features (ACID, SQL performance, governance) for the sales dashboards, on one copy of the data. A separate warehouse is still reasonable if the company already runs one well for BI; then the lake feeds it with curated gold data."'),

 h3('4. Batch vs streaming'),
 scenario('A bank wants card-fraud detection and a daily regulatory report. Batch or streaming?'),
 table(['', 'Batch', 'Streaming'], [
  [nw('Latency'), 'Minutes to hours', 'Milliseconds to seconds'],
  [nw('Complexity'), 'Simpler: bounded data, easy reruns', 'Harder: state, late events, watermarks, exactly-once, 24×7 operations'],
  [nw('Cost'), 'Compute runs only when scheduled', 'Always-on compute'],
  [nw('Correctness'), 'Complete data, easy to reconcile', 'Needs care for late and out-of-order data'],
  [nw('Use cases'), 'Reporting, finance close, model training, backfills', 'Fraud, alerts, IoT monitoring, real-time personalisation'],
 ]),
 say('"Fraud detection must be <strong>streaming</strong>: the decision is needed before the payment completes, so Kafka plus a stream processor or a low-latency model service. The regulatory report should be <strong>batch</strong>: it needs a complete, reconciled, reproducible snapshot. I would let both write to the same lakehouse tables, so fraud events and transactions are also available for the daily report and for retraining the model."'),

 h3('5. Microservices vs monolithic architecture'),
 scenario('A startup with eight engineers is building a new trading app. A large bank with 40 teams is modernising its payments platform. Which architecture for each?'),
 table(['', 'Monolith', 'Microservices'], [
  [nw('Structure'), 'One deployable application and usually one database', 'Many small services, each owning its data and deployed independently'],
  [nw('Development'), 'Simple to build, test and debug at first', 'Teams work and release independently'],
  [nw('Scaling'), 'Scale the whole application', 'Scale each service separately'],
  [nw('Operations'), 'One thing to deploy and monitor', 'Service discovery, API gateways, tracing, Kubernetes; much more complexity'],
  [nw('Data'), 'One database: joins and transactions are easy', 'Database per service: needs events, sagas and eventual consistency'],
  [nw('Failure'), 'One bug can bring down everything', 'Failures isolated, but network failures become normal'],
  [nw('Best fit'), 'Small teams, new products, unclear domain boundaries', 'Large organisations with many teams and clear domain boundaries'],
 ]),
 say('"For the startup, a <strong>modular monolith</strong>: one deployable application with clean internal modules, so the team moves fast and can split services out later when boundaries are clear. For the bank, <strong>microservices</strong> aligned to business domains, because 40 teams need to release independently. From the data side, microservices mean many databases, so I would use CDC or the outbox pattern to publish changes to Kafka and the lakehouse, rather than letting services query each other\'s databases."'),

 h3('6. Data mesh vs centralised data platform'),
 scenario('A global insurer has 15 business domains and a central data team that has become a bottleneck. Should it move to a data mesh?'),
 table(['', 'Centralised platform', 'Data mesh'], [
  [nw('Ownership'), 'Central data team owns pipelines and models', 'Domain teams own their data as products'],
  [nw('Platform'), 'Built and run by the central team', 'Self-serve platform provided centrally, used by domains'],
  [nw('Governance'), 'Central and direct', 'Federated: global standards, applied by domains'],
  [nw('Strengths'), 'Consistency, simpler control, efficient for small or medium organisations', 'Scales with the organisation; domain expertise close to the data'],
  [nw('Risks'), 'Bottleneck, slow delivery, weak domain knowledge', 'Duplication, inconsistent quality, needs mature domains and a strong platform'],
  [nw('Prerequisites'), 'A capable central team', 'Domain teams with data engineers, a self-serve platform, federated governance, product thinking'],
 ]),
 say('"With 15 domains and a central bottleneck, a <strong>data mesh</strong> direction makes sense, but gradually and as a hybrid. The central team becomes a platform team providing self-serve ingestion, storage, catalog, quality and security. Two or three mature domains start publishing data products with owners, contracts and SLAs, under federated governance with global standards for identity, classification and interoperability. Less mature domains stay supported centrally. A small company with one data team should usually stay centralised."'),
 note('The section <em>Implementing a Data Mesh</em> covers the implementation in detail.'),
])

FAQ_DESIGN = [
 ['How do you integrate 50 source systems?', 'Classify sources, build one reusable pattern per type (CDC, connectors, files, streams), drive it from a metadata config, standardise landing, add contracts and onboard in waves'],
 ['How do you ensure consistency across systems?', 'One system of record, CDC or outbox instead of dual writes, idempotent version-guarded upserts, ACID tables, sagas, MDM and contracts, plus reconciliation of counts, totals and row hashes'],
 ['Lambda vs Kappa vs unified lakehouse?', 'Lambda has separate batch and speed layers; Kappa treats everything as a stream; a unified lakehouse lets batch and streaming write the same ACID tables with the same code'],
 ['Delta Lake or Iceberg?', 'Delta for Databricks-centric platforms (with UniForm for Iceberg readers); Iceberg for multi-engine, vendor-neutral platforms'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_DESIGN) + '</sc-raw-tbody>') for b in blocks]
            out += [DESIGN, TRADEOFFS]
        out.append((sid, title, blocks))
    return out
