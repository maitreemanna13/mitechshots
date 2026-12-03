"""Project walkthrough 2: a bank risk lakehouse on Apache Iceberg (no Databricks), 50 sources, and the metadata
operating model. Tested: test_iceberg.py (Spark 3.5 + Iceberg 1.6.1), govtest/check_metadata.py."""
from docmerge import *
from architect_modelling import summary
from iceberg_modelling_part import BLOCKS as MODEL_BLOCKS

def say(text):
    return summary([text])

def nw(x):
    return f'<span style="white-space: nowrap;">{x}</span>'

DDL = '''
CREATE TABLE risk.silver.positions (
  position_id     STRING        COMMENT 'Unique position key from the trading system',
  book            STRING        COMMENT 'Trading book',
  counterparty_id STRING        COMMENT 'Golden counterparty ID from MDM',
  notional        DECIMAL(18,2) COMMENT 'Notional in book currency',
  currency        STRING        COMMENT 'ISO 4217 currency code',
  business_date   DATE          COMMENT 'Risk business date (end-of-day cut-off)',
  updated_at      TIMESTAMP     COMMENT 'Last change time in the source'
) USING iceberg
PARTITIONED BY (days(business_date), bucket(16, counterparty_id))   -- hidden partitioning
COMMENT 'Positions by business date, conformed from 12 trading systems'
TBLPROPERTIES (
  'data_owner'        = 'market-risk-data-owner',
  'steward'           = 'risk-data-stewards',
  'classification'    = 'confidential',
  'cde'               = 'true',
  'source_systems'    = 'murex,calypso,summit',
  'format-version'    = '2',
  'write.merge.mode'  = 'copy-on-write',
  'write.update.mode' = 'copy-on-write',
  'write.delete.mode' = 'copy-on-write'
);'''

EOD = '''
-- Load and amend positions, then freeze the official end-of-day view
MERGE INTO risk.silver.positions t
USING staged_positions s
ON t.position_id = s.position_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

ALTER TABLE risk.silver.positions CREATE TAG `eod_2026_11_07`;

-- Any engine can reproduce exactly what the risk run used
SELECT position_id, notional
FROM risk.silver.positions VERSION AS OF 'eod_2026_11_06';'''

CHANGES = '''
CALL risk.system.create_changelog_view(
  table              => 'risk.silver.positions',
  options            => map('start-snapshot-id', '<eod_2026_11_06 snapshot>',
                            'end-snapshot-id',   '<eod_2026_11_07 snapshot>'),
  identifier_columns => array('position_id'),
  changelog_view     => 'positions_changes');

SELECT position_id, notional, _change_type FROM positions_changes;'''

MAINT = '''
-- Undo a bad load
CALL risk.system.rollback_to_snapshot('risk.silver.positions', <last good snapshot id>);

-- Daily maintenance: compact small files, expire old snapshots (tagged EOD snapshots are kept)
CALL risk.system.rewrite_data_files(table => 'risk.silver.positions');
CALL risk.system.expire_snapshots(table => 'risk.silver.positions',
                                  older_than => TIMESTAMP '2026-11-01 00:00:00', retain_last => 5);
CALL risk.system.remove_orphan_files(table => 'risk.silver.positions');

-- Inspect any table through its metadata tables
SELECT * FROM risk.silver.positions.snapshots;   -- every commit
SELECT * FROM risk.silver.positions.refs;        -- branches and tags
SELECT * FROM risk.silver.positions.partitions;  -- rows and files per partition
SELECT * FROM risk.silver.positions.files;       -- every data file'''

CI_CHECK = '''
# check_metadata.py: runs in CI on every pull request; a non-zero exit blocks the merge
import sys, yaml

REQUIRED_META = ("data_owner", "steward", "classification")

def check(path):
    errors = []
    for m in yaml.safe_load(open(path))["models"]:
        name, meta = m["name"], m.get("meta", {})
        if not m.get("description"):
            errors.append(f"{name}: missing description")
        for key in REQUIRED_META:
            if not meta.get(key):
                errors.append(f"{name}: missing meta.{key}")
        for c in m.get("columns", []):
            if not c.get("description"):
                errors.append(f"{name}.{c['name']}: missing description")
            if c.get("meta", {}).get("pii") and not c.get("meta", {}).get("masking_policy"):
                errors.append(f"{name}.{c['name']}: PII column without masking_policy")
        if meta.get("cde"):                      # critical data elements need tests
            for c in m.get("columns", []):
                if not c.get("data_tests"):
                    errors.append(f"{name}.{c['name']}: CDE column without data tests")
    return errors

errors = check(sys.argv[1])
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)'''

ICEBERG_PROJECT = ('project-iceberg', 'Project Walkthrough 2: Bank Risk Lakehouse on Apache Iceberg', [
 p('A second model project, deliberately different from the first: a <strong>risk data platform for a global bank</strong>, built on <strong>Apache Iceberg</strong> with open-source and multi-vendor engines instead of Databricks, integrating <strong>50 source systems</strong>. It also answers the questions architects get about metadata: <em>which tool maintains which metadata, who is responsible, and how it stays up to date</em>. As before, adapt the numbers and tools to your own experience.'),

 h3('1. Context and requirements'),
 table(['Area', 'Requirement'], [
  ['Business', 'Market risk (VaR, Expected Shortfall), credit risk (exposure per counterparty and group), IFRS 9 expected credit loss, liquidity, stress testing, regulatory reporting'],
  ['Regulation', '<strong>BCBS 239</strong>: accurate, complete, timely, adaptable risk data with lineage and reconciliation; model risk management (SR 11-7 in the US, SS1/23 in the UK); data residency'],
  ['Scale', '50 sources, about 3 TB a day, 7–10 years of history, intraday positions every 15 minutes, official end-of-day by 06:00'],
  ['Reproducibility', 'Any past risk run must be re-creatable exactly, for auditors and regulators'],
  ['Architecture principle', 'Open formats and no single-vendor lock-in; several engines on one copy of data; runs on AWS with on-premises sources'],
 ]),

 h3('2. Why Iceberg (and not Databricks) for this bank'),
 table(['Reason', 'Detail'], [
  ['Multi-engine by design', 'Spark for batch ETL, Flink for streaming, Trino for interactive SQL, and Snowflake for finance all read and write the same Iceberg tables through one REST catalog'],
  ['Open and vendor-neutral', 'Bank architecture policy required an open table format and an open catalog API, to avoid lock-in and allow engines to change over a 10-year horizon'],
  ['End-of-day tags and time travel', 'Each official end-of-day is a named <strong>tag</strong>; risk runs and reports read the tag, so results are reproducible'],
  ['Hidden partitioning and partition evolution', 'Users filter on business_date, not on partition columns; partitioning can change without rewriting years of data'],
  ['Existing skills and platform', 'The bank already ran Kubernetes, Kafka and Spark; Databricks would have added a platform rather than replaced one'],
 ]),
 p('<strong>Trade-offs to state honestly</strong>: you assemble and operate more components yourself (catalog, engines, security plugins, table maintenance), and features that Databricks bundles, such as lineage capture, quality monitoring and serverless SQL, need separate tools. Managed options such as AWS S3 Tables, Snowflake-managed Iceberg or a managed Polaris service reduce that operational load.'),

 h3('3. Architecture'),
 pre('''
 50 SOURCES                 INGESTION                       LAKEHOUSE: S3 + Apache Iceberg
 trading, loans, cards ---> Debezium CDC -> Kafka    ---+   bronze  raw, append-only, as delivered
 treasury, collateral       (Schema Registry)           |
 market data vendors   ---> Airflow API jobs         ---+-> silver  conformed trade model, golden
 GL, reference, KYC    ---> EOD files -> S3 landing  ---+           counterparty and instrument keys
                                                            gold    positions and exposures by
                                                                    business date, EOD tags

 STREAMING: Flink (Kafka -> Iceberg, intraday)                     business date, EOD tags
 BATCH:     Spark on Kubernetes / EMR, dbt for SQL models

 CATALOG:   Iceberg REST catalog (Apache Polaris or AWS Glue) - one catalog for every engine
 ENGINES:   Spark (ETL)  |  Flink (streaming)  |  Trino (SQL, BI)  |  Snowflake (finance, read)
 RISK:      risk engines and Python grid read gold EOD tags -> results tables (Iceberg)
 SERVING:   Tableau / Power BI on Trino, regulatory reporting tool, limit monitoring

 METADATA:  DataHub (technical metadata, lineage)  <->  Collibra (glossary, CDEs, policies)
 SECURITY:  Lake Formation or Apache Ranger policies from tags, KMS, Vault, audit to SIEM
 QUALITY:   Great Expectations / Soda in pipelines, results published to the catalogs
 OPS:       Airflow, Prometheus + Grafana, Terraform, GitLab CI'''),
 table(['Layer', 'Tool', 'Why'], [
  ['Storage', 'Amazon S3 with Apache Iceberg (format v2)', 'Cheap, durable, open; ACID and time travel from Iceberg'],
  ['Catalog', 'Iceberg REST catalog: Apache Polaris or AWS Glue Data Catalog', 'One catalog API every engine understands; credential vending'],
  ['Change capture', 'Debezium + Kafka + Schema Registry', 'Log-based CDC from Oracle, SQL Server, DB2; schemas versioned'],
  ['Streaming', 'Apache Flink with the Iceberg sink', 'Intraday positions and trades into bronze and silver with exactly-once commits'],
  ['Batch', 'Spark on Kubernetes or EMR; dbt (dbt-spark or dbt-trino) for SQL models', 'Scales for EOD loads; SQL models versioned and tested in Git'],
  ['SQL and BI', 'Trino (or Starburst), Tableau or Power BI', 'Interactive queries on Iceberg; federated access to legacy stores'],
  ['Orchestration', 'Apache Airflow', 'Dependencies across 50 sources, SLAs, OpenLineage provider'],
  ['Quality', 'Great Expectations or Soda; reconciliation SQL', 'Rules as code; results stored and published'],
  ['Metadata', 'DataHub for technical metadata and lineage; Collibra for business governance', 'See the metadata model below'],
  ['Security', 'Lake Formation (with Glue) or Apache Ranger (with Trino and Spark plugins); KMS; Vault', 'Tag-based access, encryption, secrets'],
 ]),

 h3('4. Integrating the 50 sources'),
 table(['Category', 'Sources', 'Examples', 'Pattern'], [
  ['Trading and front office', '12', 'Murex, Calypso, Summit, in-house pricing and booking systems', 'CDC for trades intraday + EOD position files'],
  ['Loans and credit', '8', 'Corporate lending, retail mortgages, credit approval, ratings', 'CDC; nightly files from older cores'],
  ['Cards and retail banking', '5', 'Cards, current accounts, overdrafts', 'CDC and files'],
  ['Treasury and liquidity', '5', 'Funding, deposits, liquidity buffers, FTP', 'Files and APIs'],
  ['Market data', '6', 'Bloomberg, LSEG (Refinitiv) prices and curves, volatility surfaces, FX rates', 'Vendor files and APIs, snapshot at the EOD cut-off'],
  ['Reference and master data', '6', 'Counterparty MDM, instrument master, GLEIF LEI, legal-entity hierarchy, calendars, org hierarchy', 'APIs and CDC'],
  ['Finance', '3', 'General ledger, sub-ledgers, chart of accounts', 'EOD files for reconciliation'],
  ['Collateral and netting', '3', 'Collateral management, CSA and netting agreements, margin', 'CDC and files'],
  ['Operations and compliance', '2', 'KYC, limit management', 'APIs'],
  ['<strong>Total</strong>', '<strong>50</strong>', '', ''],
 ]),
 ul(['<strong>Five patterns, not 50 pipelines</strong>: CDC, EOD files, vendor APIs, streams and reference APIs, each a reusable, tested template',
     '<strong>Metadata-driven</strong>: a config table lists source, object, target, load type, keys, watermark, owner and SLA; the generic loader is the one tested in the design questions section, here writing Iceberg tables',
     '<strong>Onboarding checklist</strong> per source: data contract signed by the source owner, schema registered, owner and steward named, classification done, quality rules agreed, lineage verified, reconciliation in place',
     '<strong>Waves</strong>: wave 1 is the 15 sources behind market risk VaR; wave 2 credit exposure; wave 3 IFRS 9 and liquidity; each wave ends with parallel runs against the legacy system',
     '<strong>One cut-off</strong>: every source declares when its EOD is complete; the EOD process waits for all critical sources or runs with an approved fallback and flags it']),

 h3('5. Iceberg table design, tested'),
 pre(DDL),
 note('Tested on Spark 3.5 with Iceberg 1.6.1. Two lessons from the test: Spark reserves the <code>owner</code> table property for the current user, so store the business owner as <code>data_owner</code>; and Iceberg 1.6 cannot build a changelog over merge-on-read delete files ("Delete files are currently not supported in changelog scans"), so tables whose changes feed downstream jobs use copy-on-write.'),
 pre(EOD),
 table(['Query', 'Result'], [
  ['Current table', 'P1 1,200,000 (amended), P2, P3, P4 (new)'],
  ['<code>VERSION AS OF \'eod_2026_11_06\'</code>', 'P1 1,000,000, P2, P3: exactly what the 6 November risk run used'],
 ]),
 p('Incremental processing between two end-of-day tags uses the changelog view:'),
 pre(CHANGES),
 table(['position_id', 'notional', '_change_type'], [
  ['P1', '1,000,000.00', 'UPDATE_BEFORE'],
  ['P1', '1,200,000.00', 'UPDATE_AFTER'],
  ['P4', '500,000.00', 'INSERT'],
 ]),
 pre(MAINT),
 note('Tested: an UPDATE that multiplied every notional by 1,000 was undone with rollback_to_snapshot. After adding <code>book</code> as a new partition field, old files kept spec 0 and new files used spec 1, and one query read both. Compaction rewrote 4 small files; expire_snapshots removed the untagged history but kept both EOD tags, and the 6 November view still returned the original figures. Tag retention can be limited with <code>RETAIN n DAYS</code> to match the regulatory retention period.'),

 *MODEL_BLOCKS,
 h3('7. The metadata model: which tool maintains which metadata'),
 p('The golden rule: <strong>every kind of metadata has exactly one master</strong>. Other tools receive copies, never edit them.'),
 table(['Metadata', 'Master (system of record)', 'Captured how', 'Copied to'], [
  ['Table schemas, partitions, snapshots, file statistics', 'Iceberg metadata via the REST catalog', 'Automatically on every commit', 'DataHub (harvested hourly)'],
  ['Event schemas', 'Schema Registry', 'Producers register; compatibility rules enforced', 'DataHub'],
  ['Transformation logic, column descriptions, tests', 'dbt project in Git (metadata as code)', 'Pull requests with review and CI checks', 'DataHub, table comments'],
  ['Technical lineage (job, table, column)', 'DataHub', 'OpenLineage from Spark, Flink, Airflow and dbt; SQL parsing for Trino', 'Collibra (summarised)'],
  ['Business glossary, definitions, critical data elements', 'Collibra', 'Stewardship workflow with approval', 'DataHub (terms linked to tables)'],
  ['Ownership and stewardship', 'Collibra', 'Assigned by the governance office; HR feed flags leavers', 'DataHub, table properties'],
  ['Classification (PII, confidential)', 'Collibra (approved), proposed by scanners such as Amazon Macie or BigID', 'Scanner proposes, steward approves', 'DataHub tags, Lake Formation or Ranger tags'],
  ['Access policies', 'Lake Formation or Ranger', 'Policies written against tags, as code in Git', 'Audit reports'],
  ['Data quality rules and results', 'Rules: Git (Great Expectations or Soda); results: DQ results table', 'Pipelines publish after every run', 'DataHub assertions, Collibra DQ scores'],
  ['Operational metadata (runs, SLAs, freshness)', 'Airflow and monitoring', 'Automatic', 'DataHub, dashboards'],
  ['Reference and master data', 'MDM hub', 'Stewardship in the hub', 'Silver and gold tables'],
  ['Risk model inventory', 'Model risk management system', 'Model owners, validation team', 'Collibra (model to CDE links)'],
  ['Report inventory (report cell → CDE)', 'Collibra', 'Report owners map each regulatory report cell', 'Lineage view for BCBS 239'],
 ]),

 h3('8. Who is responsible for metadata'),
 table(['Role', 'Who in the bank', 'Responsible for'], [
  ['Chief Data Officer / governance office', 'Central team', 'Policies, metadata standards, the operating model, KPIs, tool ownership for Collibra'],
  ['Data owner', 'Senior business leader, e.g. Head of Market Risk Data', 'Accountable for a domain: approves definitions, classification, access, quality thresholds'],
  ['Business data steward', 'Risk analysts in each domain', 'Writes and maintains glossary terms, CDEs, descriptions; resolves quality issues; reviews scanner proposals'],
  ['Technical data steward', 'Lead data engineer per domain', 'Technical descriptions, dbt documentation, lineage completeness, DQ rules as code'],
  ['Data custodian / platform team', 'Central data platform team', 'Runs the catalog, harvesters, Iceberg catalog, security tooling; keeps automation working'],
  ['Data producer', 'Source system owners', 'Data contracts, schema changes announced through the registry, source-side definitions'],
  ['Data consumer', 'Risk and finance users', 'Report issues, rate and comment, request access through the catalog'],
  ['Model owner', 'Quant teams', 'Model inventory entries and the data each model uses'],
  ['Security and privacy', 'CISO and DPO teams', 'Classification scheme, access policy standards, reviews'],
  ['Internal audit', 'Third line of defence', 'Independently checks that metadata, lineage and controls are accurate'],
 ]),
 p('<strong>Who does what</strong> for the most common metadata activities (RACI):'),
 table(['Activity', 'Owner', 'Steward', 'Engineer', 'Platform', 'Governance office'], [
  ['Define a business term or CDE', 'A', 'R', 'C', '—', 'C'],
  ['Register a new dataset', 'A', 'C', 'R', 'C', 'I'],
  ['Classify columns', 'A', 'R', 'C', 'I', 'C'],
  ['Approve access', 'A', 'C', '—', 'R (applies)', 'I'],
  ['Keep lineage complete', 'I', 'C', 'R', 'R (tools)', 'A'],
  ['Fix a data quality issue', 'A', 'R', 'R', 'I', 'I'],
  ['Certify a dataset', 'A', 'R', 'C', '—', 'C'],
 ]),
 note('R = responsible (does the work), A = accountable (signs off), C = consulted, I = informed.'),

 h3('9. How we keep metadata up to date'),
 p('Metadata goes stale when it depends on people remembering. The rule is: <strong>automate what can be captured, make the rest part of the delivery process, and measure staleness</strong>.'),
 table(['Mechanism', 'What it keeps current', 'How'], [
  ['Automatic capture', 'Schemas, snapshots, statistics, freshness', 'Iceberg writes metadata on every commit; DataHub harvests the REST catalog hourly and on events'],
  ['Runtime lineage', 'Job, table and column lineage', 'OpenLineage integrations in Spark, Flink, Airflow and dbt emit lineage on every run, so it cannot fall behind the code'],
  ['Metadata as code', 'Descriptions, owners, classification, tests', 'Stored in dbt YAML next to the SQL; a pull request cannot merge without them (CI check below)'],
  ['Properties set by pipelines', 'Owner, steward, CDE flag on each table', 'The ingestion framework writes table properties from the config table, so every new table is born with metadata'],
  ['Contracts and Schema Registry', 'Source schemas', 'Compatibility rules block breaking changes; new versions are registered automatically'],
  ['Stewardship workflows', 'Glossary, CDEs, classification', 'Collibra workflows route proposals to stewards and owners for approval, with deadlines and escalation'],
  ['Scanners', 'Classification of new data', 'Macie or BigID scans new tables; findings become proposals, not silent changes'],
  ['Periodic attestation', 'Ownership, definitions, access', 'Owners re-certify their CDEs and datasets every quarter; uncertified assets lose the certified badge'],
  ['People changes', 'Owners and stewards', 'HR leaver and mover events create tasks to reassign ownership within 10 days'],
  ['Impact analysis in CI', 'Downstream awareness', 'A pull request that changes a column lists affected tables, reports and owners from lineage'],
  ['Decommissioning', 'Dead assets', 'Tables with no reads for 90 days are flagged; owners archive or justify them'],
  ['Metadata KPIs', 'Everything above', 'Coverage and staleness per domain (owners, descriptions, classification, lineage, last review date) on a dashboard'],
 ]),
 p('The CI gate that makes metadata part of "done":'),
 pre(CI_CHECK),
 table(['Model', 'Result'], [
  ['positions', 'Passes: description, data_owner, steward, classification, column descriptions and tests present'],
  ['counterparty_exposure', 'Blocked with 7 errors: no description, no data_owner, no steward, a PII column (client_name) without description or masking policy, and two CDE columns without data tests'],
 ]),
 note('Tested with Python 3.10 and PyYAML; the script exited with code 1, which fails the CI job. The same check can read Iceberg table properties for tables created outside dbt.'),

 h3('10. More metadata questions interviewers ask'),
 table(['Question', 'Answer'], [
  ['How do Collibra and DataHub stay in sync?', 'One-way flows per metadata type: technical metadata and lineage flow DataHub → Collibra; terms, owners and classifications flow Collibra → DataHub and to table tags. Integration jobs run hourly and on change events; a nightly comparison reports drift'],
  ['What happens when a source adds a column?', 'The registry accepts it if compatible; bronze evolves the Iceberg schema (adding a column is metadata-only); DataHub picks it up on the next harvest; the CI gate forces a description and classification before the column reaches silver or gold'],
  ['How do you prove BCBS 239 lineage to a regulator?', 'From a report cell, Collibra shows the CDE and its definition; DataHub shows column lineage back to source tables; the EOD tag shows the exact data used; DQ results and reconciliations show it was complete and accurate'],
  ['How do you know metadata is wrong or stale?', 'Staleness KPIs (last review date), harvest failures, assets without owners, lineage gaps (tables with no upstream), and user feedback in the catalog'],
  ['Who pays for metadata work?', 'It is part of every delivery: a dataset is not "done" until its metadata passes the gate; stewards have stewardship written into their objectives'],
 ]),

 h3('11. The six walkthrough questions, for this project'),
 table(['Question', 'Answer for the Iceberg project'], [
  ['Explain your end-to-end architecture', '50 sources via CDC, EOD files and APIs into S3 Iceberg bronze, silver and gold; Spark and dbt for batch, Flink for intraday; one REST catalog shared by Spark, Flink, Trino and Snowflake; risk engines read gold EOD tags; DataHub and Collibra for metadata; Lake Formation or Ranger for security'],
  ['Why Iceberg and not Databricks?', 'Multi-engine access to one copy of data, open catalog API, no vendor lock-in required by policy, EOD tags for reproducibility; trade-off is more components to operate'],
  ['How do you handle incremental data?', 'CDC into bronze, watermark loads where CDC is impossible, MERGE into silver, Iceberg changelog views between EOD tags for gold, Flink for intraday'],
  ['How do you manage data quality?', 'Contracts at ingestion, Great Expectations or Soda between layers with quarantine, reconciliation to front office and GL before each risk run, results in DataHub and Collibra'],
  ['How do you ensure consistency?', 'Iceberg snapshot isolation, one REST catalog for all engines, MERGE with version guards, golden reference keys from MDM, every risk run reads one EOD tag, daily reconciliation'],
  ['How do you handle failures and recovery?', 'Airflow retries, idempotent MERGE, Flink checkpoints, rollback_to_snapshot for bad loads, reprocessing from bronze, S3 cross-region replication and catalog backups for disaster recovery'],
 ]),

 h3('Interview-ready summary'),
 summary([
  '"I built a risk data platform for a bank on <strong>Apache Iceberg</strong> on S3, with one Iceberg REST catalog shared by Spark, Flink, Trino and Snowflake. Fifty sources (trading, lending, cards, treasury, market data, reference data and the general ledger) come in through five reusable patterns: CDC through Debezium and Kafka, end-of-day files, vendor APIs, streams and reference APIs, driven by a metadata config."',
  '"Silver holds a conformed trade model with golden counterparty and instrument keys. Gold holds positions and exposures by business date, and every official end of day is an <strong>Iceberg tag</strong>, so any risk run or regulatory report can be reproduced exactly. That is central to BCBS 239."',
  '"For metadata, each type has one master. Iceberg and the catalog own schemas and snapshots. dbt in Git owns transformation documentation. DataHub owns technical metadata and runtime lineage from OpenLineage. Collibra owns the glossary, critical data elements, owners and classifications, which flow out as tags that Lake Formation or Ranger enforce. Data owners are accountable, stewards maintain business metadata, engineers maintain technical metadata, and the platform team runs the tooling."',
  '"We keep it current through automation (catalog harvesting and runtime lineage), metadata as code with a CI gate that blocks incomplete models, stewardship workflows, quarterly owner attestation, HR-driven ownership changes, and staleness KPIs per domain."',
 ]),
])

FAQ_ICEBERG_PROJECT = [
 ['At which layer do you do data modelling?', 'Conceptual and logical model before the build; none in bronze; the conformed model (often Data Vault in banks) in silver; dimensional star schemas in gold; metric definitions in the semantic layer'],
 ['How do you make risk runs reproducible on Iceberg?', 'Tag each official end-of-day snapshot and have every risk run and report read the tag; tagged snapshots survive snapshot expiry'],
 ['Who is responsible for metadata?', 'Data owners are accountable; business stewards maintain definitions and classifications; technical stewards maintain technical metadata and lineage; the platform team runs the tools; the governance office sets standards'],
 ['How do you keep metadata up to date?', 'Automate capture (harvesting, runtime lineage), treat metadata as code with CI gates, route business changes through stewardship workflows, attest periodically, and track staleness KPIs'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_ICEBERG_PROJECT) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'project-questions':
            out.append(ICEBERG_PROJECT)
    return out
