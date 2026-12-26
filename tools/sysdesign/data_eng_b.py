"""Data Engineering Design, part B: modelling and serving, orchestration, governance and quality, security and DR, cost (modules 30 to 34)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)

DBX = 'https://docs.databricks.com/aws/en/'


def modelling():
    return chapter('sd-de-modelling', 'Data Modelling and Serving Architecture', 'Advanced',
        table(('Level', 'Describes', 'Audience'),
              ('Conceptual', 'Business entities and relationships (Customer places Order)', 'Business and architects'),
              ('Logical', 'Attributes, keys, cardinality, normalisation, independent of technology', 'Data modellers, engineers'),
              ('Physical', 'Tables, types, partitioning, clustering, indexes for one platform', 'Engineers')),
        h3('Normalised and dimensional models'),
        p('**Normalised** models (3NF) remove redundancy so each fact is stored once: ideal for OLTP writes and integrity. **Dimensional** '
          'models (star schemas) denormalise descriptive attributes into dimensions around a central fact table: ideal for analytics, '
          'because queries join one fact to a few small dimensions. A **snowflake schema** normalises dimensions further, saving space '
          'and adding joins.'),
        defs(('Fact table', 'Measurements of a business process at a declared grain (one row per order line, per account per day).'),
             ('Grain', 'Exactly what one fact row represents. Decide it first; mixing grains in one table double-counts.'),
             ('Dimension', 'Descriptive context (customer, product, date) referenced by surrogate keys.'),
             ('Surrogate key', 'A warehouse-generated key independent of source keys, so history versions and multiple sources can coexist.'),
             ('Late-arriving dimension', 'A fact arrives before its dimension row: insert an "inferred" dimension row with the natural key and fill attributes when the real row arrives.')),
        h3('Slowly changing dimensions'),
        table(('Type', 'Behaviour', 'Use when'),
              ('Type 1', 'Overwrite the attribute; no history', 'Corrections, attributes nobody reports historically'),
              ('Type 2', 'Close the current row (end date, is_current = false) and insert a new version', 'Reports must reflect the attribute value at the time of the fact'),
              ('Type 3', 'Keep the previous value in an extra column', 'Only one prior value matters')),
        py('''
            from datetime import date
            dim = [  # customer dimension, SCD2
                {"sk": 1, "customer_id": "C1", "segment": "Retail", "valid_from": date(2025, 1, 1), "valid_to": None, "current": True},
                {"sk": 2, "customer_id": "C2", "segment": "SME",    "valid_from": date(2025, 1, 1), "valid_to": None, "current": True},
            ]
            def scd2_apply(dim, changes, as_of):
                next_sk = max(r["sk"] for r in dim) + 1
                for c in changes:
                    cur = next((r for r in dim if r["customer_id"] == c["customer_id"] and r["current"]), None)
                    if cur and cur["segment"] == c["segment"]:
                        continue                                       # no change: idempotent rerun does nothing
                    if cur:
                        cur["valid_to"], cur["current"] = as_of, False # close the old version
                    dim.append({"sk": next_sk, **c, "valid_from": as_of, "valid_to": None, "current": True})
                    next_sk += 1
                return dim

            changes = [{"customer_id": "C1", "segment": "Private"}, {"customer_id": "C2", "segment": "SME"}, {"customer_id": "C3", "segment": "Retail"}]
            scd2_apply(dim, changes, date(2026, 6, 1))
            scd2_apply(dim, changes, date(2026, 6, 1))                 # rerun: no duplicates
            for r in dim: print(r)

            def segment_at(customer_id, d):                            # point-in-time lookup for a fact dated d
                return next(r["segment"] for r in dim if r["customer_id"] == customer_id and r["valid_from"] <= d
                            and (r["valid_to"] is None or d < r["valid_to"]))
            print("C1 segment for a 2026-03 order:", segment_at("C1", date(2026, 3, 15)), "| for a 2026-07 order:", segment_at("C1", date(2026, 7, 2)))
        '''),
        p('Common SCD2 bugs: comparing attributes with `=` when values can be NULL (use null-safe comparison), processing several changes for '
          'the same key in one batch out of order (order by the source sequence and apply in sequence), and overlapping validity ranges '
          'after reruns (make the MERGE idempotent and test for overlaps).'),
        h3('Other modelling approaches'),
        table(('Approach', 'Idea', 'Strength', 'Cost'),
              ('Data Vault', 'Hubs (business keys), links (relationships), satellites (attributes with history)', 'Auditable, parallel loading from many sources, resilient to change', 'Many joins; needs a presentation layer (star schemas) for users'),
              ('One Big Table (OBT)', 'A wide, pre-joined table per use case', 'Simple, fast scans in columnar engines', 'Redundant storage; hard to keep consistent; changes ripple'),
              ('Aggregate tables / materialised views', 'Precomputed summaries at coarser grains', 'Fast dashboards', 'Refresh cost and freshness lag'),
              ('Semantic layer', 'Metric definitions in one place (dbt semantic layer, LookML, Unity Catalog metric views)', 'Consistent numbers across tools', 'Another layer to govern')),
        h3('Serving'),
        table(('Consumer need', 'Serving store', 'Why'),
              ('BI dashboards, ad hoc SQL', 'Lakehouse SQL warehouse or cloud data warehouse', 'Columnar scans, concurrency, governance'),
              ('Sub-second slice-and-dice on fresh events', 'Real-time OLAP (Apache Pinot, Druid, ClickHouse)', 'Pre-indexed, streaming ingestion, low latency at high concurrency'),
              ('Lookups by key from applications', 'Redis, DynamoDB, Cassandra', 'Millisecond reads by key'),
              ('Document-shaped profiles for apps', 'MongoDB', 'Nested documents, flexible schema'),
              ('Operational tools (CRM, marketing)', 'Reverse ETL from gold', 'Puts modelled data where business users work'),
              ('Full-text and vector search', 'OpenSearch / Elasticsearch, vector indexes', 'Inverted and ANN indexes')),
        answer('I declare the grain of every fact table first, model analytics as star schemas with surrogate keys and SCD2 where history '
               'matters, use Data Vault only when many sources and auditability justify it, and serve each consumer from a store that fits '
               'its access pattern, all derived from gold so they can be rebuilt. Metrics are defined once in a semantic layer.'),
        mistakes('Undeclared or mixed grain.', 'SCD2 MERGE that is not idempotent or not null-safe.', 'Joining facts to the current dimension row when the report needs history.',
                 'Serving application lookups straight from the warehouse.'),
        followups(('How do you join a fact to an SCD2 dimension correctly?', 'On the natural key and the fact\'s event date between valid_from and '
                   'valid_to (or by surrogate key assigned at load time from that same point-in-time lookup).'),
                  ('When is OBT better than a star schema?', 'For a single, stable, high-traffic use case in a columnar engine where join cost matters '
                   'more than redundancy; keep the star schema as the source it is built from.')),
        see(('modelling', 'Data Modelling guide'), ('dwh', 'Data Warehousing Deep Dive guide (SCD types)'), ('mongodb', 'MongoDB guide'), ('dbt', 'dbt guide')),
        refs(('Kimball Group: dimensional modelling techniques', 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/'),
             ('Delta Lake: MERGE for SCD type 2', 'https://docs.delta.io/latest/delta-update.html#slowly-changing-data-scd-type-2-operation-into-delta-tables'),
             ('Data Vault 2.0 (Linstedt)', 'https://datavaultalliance.com/'), ('Apache Pinot documentation', 'https://docs.pinot.apache.org/')),
    )


def orchestration():
    return chapter('sd-de-orchestration', 'Data Orchestration and Metadata-Driven Frameworks', 'Advanced',
        table(('Tool', 'Model', 'Good fit'),
              ('Apache Airflow (Amazon MWAA)', 'Python-defined DAGs of tasks, scheduler, metadata database', 'Heterogeneous pipelines across many systems'),
              ('Databricks Workflows (Lakeflow Jobs)', 'Jobs of tasks on Databricks compute, with repair runs', 'Pipelines that run mostly on Databricks'),
              ('AWS Step Functions', 'State machines (JSON/ASL), serverless, service integrations', 'AWS-native event-driven workflows'),
              ('Dagster', 'Software-defined assets with lineage and partitions', 'Asset-centric platforms with strong typing and testing'),
              ('Prefect', 'Python flows with dynamic tasks, hybrid execution', 'Python-heavy, dynamic workflows'),
              ('dbt', 'SQL models with dependencies, tests and docs (run by an orchestrator)', 'Transformations inside the warehouse or lakehouse')),
        h3('DAG design'),
        ul('One task per meaningful, restartable unit of work; idempotent tasks keyed by the logical date or batch id, never by "now".',
           'Dependencies express data readiness: sensors or events on upstream completion, not fixed sleep times.',
           'Retries with backoff for transient failures; fail fast on data errors (do not retry a schema mismatch five times).',
           'Backfills run the same tasks for past logical dates, in parallel only where outputs are independent.',
           'Parameterise by date, source and environment; no hard-coded paths.',
           'Keep heavy compute out of the orchestrator: it triggers Spark, SQL or containers and waits.'),
        h3('A metadata-driven pipeline architecture'),
        arch('Metadata-driven ingestion: configuration tables drive one generic job per load pattern; every run writes audit and quality results',
             ('Metadata store (tables)', 'Source registry: connection, owner, classification -> Table config: keys, load type, watermark, schedule -> DQ rules: per table and column'),
             ('Execution', 'Orchestrator: generates tasks from config -> Generic ingestion job: parameterised -> Bronze / Silver tables\n'
                           'Generic ingestion job -> DQ engine: quarantine on ERROR -> Run audit: rows, watermark, status, duration'),
             ('Operations', 'Run audit -> SLA monitor: expected completion per table -> Alerts and dashboards')),
        untested('''
            CREATE TABLE meta.table_config (
              table_id        STRING NOT NULL,   -- e.g. 'core_banking.accounts'
              source_id       STRING NOT NULL,
              load_type       STRING NOT NULL,   -- FULL | INCREMENTAL | CDC
              primary_keys    ARRAY<STRING>,
              watermark_col   STRING,
              target_table    STRING NOT NULL,
              schedule_cron   STRING,
              sla_ready_by    STRING,            -- e.g. '06:30 Asia/Kolkata'
              enabled         BOOLEAN,
              version         INT,               -- configuration is versioned and changed through pull requests
              owner_email     STRING
            );
            CREATE TABLE meta.run_audit (
              run_id STRING, table_id STRING, logical_date DATE, started_at TIMESTAMP, ended_at TIMESTAMP,
              status STRING, rows_read BIGINT, rows_written BIGINT, rows_quarantined BIGINT,
              watermark_from STRING, watermark_to STRING, error STRING, config_version INT
            );
        ''', 'SQL', 'Delta Lake DDL for illustration; adapt the types to your platform.'),
        p('The generic job reads its configuration row, builds the read (full, incremental from the last audited watermark, or CDC), '
          'applies mappings and quality rules, MERGEs into the target, and writes the audit row in the same commit as the data where the '
          'platform allows. The ' + link('python', 'Python guide') + ' and the metadata-driven ETL problem in the Low-Level Design track '
          'show a tested miniature of the same design.'),
        h3('Recovery, SLAs and change management'),
        table(('Concern', 'Practice'),
              ('Dependency-aware recovery', 'Rerun the failed task and its downstream only (Airflow clear downstream, Databricks repair run)'),
              ('SLA monitoring', 'Expected ready-by time per output; alert when a run has not succeeded by then, not only when it fails'),
              ('Event-driven orchestration', 'Trigger on file arrival or table update instead of a fixed schedule when sources are irregular'),
              ('Dynamic task generation', 'Tasks created from configuration at parse time (Airflow dynamic task mapping), with a cap on parallelism'),
              ('Workflow versioning', 'DAGs and configuration in git; deployments through CI/CD; the audit row records code and config versions'),
              ('CI/CD', 'Unit tests for transformations, data tests on sample data, deployment per environment (dev, test, prod) with separate credentials')),
        answer('I keep the orchestrator thin: idempotent tasks keyed by logical date, dependencies on data readiness, retries only for '
               'transient errors, and heavy compute delegated to Spark or SQL. Onboarding is configuration, not code: versioned metadata '
               'tables drive generic jobs, every run writes audit and quality results, SLA monitors watch ready-by times, and recovery '
               'reruns only the failed part of the graph.'),
        mistakes('Tasks that use the current time instead of the logical date, so backfills produce wrong data.', 'Retrying data errors.',
                 'Business logic inside the orchestrator code.', 'Configuration changed directly in production tables without review or versioning.'),
        followups(('How do you backfill a year of data without overloading the source?', 'Run logical dates in parallel with a concurrency cap, read '
                   'from bronze rather than the source where possible, and schedule outside source peak hours.'),
                  ('Airflow or Step Functions on AWS?', 'Airflow (MWAA) for complex cross-system DAGs and Python operators; Step Functions for '
                   'event-driven, serverless AWS-native flows with fine-grained retries and no scheduler to run.')),
        see(('airflow', 'Apache Airflow guide'), ('stepfn', 'AWS Step Functions guide'), ('dbt', 'dbt guide'), ('devops', 'DevOps for Data Engineering guide')),
        refs(('Apache Airflow: best practices', 'https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html'),
             ('Databricks: repair a job run', DBX + 'jobs/repair-job-failures'), ('AWS Step Functions developer guide', 'https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html'),
             ('Dagster: software-defined assets', 'https://docs.dagster.io/concepts/assets/software-defined-assets')),
    )


def governance():
    return chapter('sd-de-governance', 'Data Governance and Data Quality', 'Advanced',
        table(('Capability', 'Examples', 'What it gives'),
              ('Catalogue and access control', 'Unity Catalog, AWS Glue Data Catalog with Lake Formation, Collibra, DataHub', 'Discoverability, ownership, permissions in one place'),
              ('Lineage', 'Unity Catalog lineage, OpenLineage (with Marquez), DataHub', 'Which sources feed which reports, down to columns'),
              ('Contracts', 'Schema, semantics, freshness and quality SLOs agreed between producer and consumer', 'Breaking changes caught before they reach consumers'),
              ('Quality', 'Expectations in pipelines (Lakeflow declarative pipelines, Great Expectations, dbt tests)', 'Bad data stopped or quarantined')),
        defs(('Technical lineage', 'Job and table level: which process read and wrote which tables.'),
             ('Column-level lineage', 'Which source columns a target column derives from: needed for impact analysis and for proving how a reported figure was computed.'),
             ('Business lineage', 'The same flow described in business terms (glossary terms, critical data elements, reports).'),
             ('Data owner / steward', 'The owner is accountable for a dataset (access decisions, quality targets); stewards manage definitions and quality day to day.'),
             ('Critical data element (CDE)', 'A data element whose quality materially affects key reports or decisions; gets stricter controls and monitoring.')),
        h3('Data quality dimensions'),
        table(('Dimension', 'Question', 'Example check'),
              ('Completeness', 'Is everything there?', 'Row count versus source; required fields not null'),
              ('Accuracy', 'Does it match reality or the system of record?', 'Balances reconcile to the general ledger'),
              ('Validity', 'Does it follow the rules?', 'Currency is ISO 4217; dates in range'),
              ('Uniqueness', 'No unintended duplicates?', 'One row per transaction id'),
              ('Consistency', 'Do related values agree across datasets?', 'Customer segment the same in risk and finance marts'),
              ('Timeliness', 'Is it available when needed and fresh enough?', 'Loaded by 06:30; data as of the previous business day')),
        h3('Banking scenario: risk reporting under BCBS 239'),
        p('A bank aggregates credit exposures from core banking, cards, treasury and trade finance into a daily risk report for its risk '
          'committee and supervisors. BCBS 239 sets out principles (among them governance, data architecture and IT infrastructure, '
          'accuracy and integrity, completeness, timeliness, adaptability, and accuracy, comprehensiveness and clarity of reports). The '
          'architecture supports them; the bank\'s governance, processes and evidence demonstrate adherence.'),
        table(('Principle area', 'Architecture support'),
              ('Governance', 'Named owners per dataset and CDE in the catalogue; documented data quality targets; change control on models'),
              ('Data architecture', 'Single authoritative source per exposure type; consistent identifiers (legal entity, counterparty) across sources through master data'),
              ('Accuracy and integrity', 'Reconciliation of aggregated exposures to the general ledger and to source totals; automated controls, with manual adjustments logged and approved'),
              ('Completeness', 'Completeness checks per source and legal entity; quarantined records tracked to resolution'),
              ('Timeliness', 'SLA monitoring of each pipeline stage against the reporting deadline; capacity for stress-period frequency'),
              ('Adaptability', 'Ad hoc and stress-scenario aggregation on the same governed data (by industry, geography, counterparty) without new pipelines'),
              ('Traceability', 'Column-level lineage from report figures back to source records; versioned tables (time travel) to reproduce any past report')),
        arch('Risk data aggregation: sources land through governed ingestion; reconciliation and quality controls gate the risk mart; lineage covers every hop',
             ('Sources', 'Core banking, cards, treasury, trade ~> CDC and file ingestion ~> Bronze: raw, immutable'),
             ('Controls', 'Bronze -> Silver: conformed counterparties, accounts, exposures -> DQ and reconciliation: to GL and source totals\n'
                          'DQ and reconciliation -> Quarantine and issue log: owners resolve breaks'),
             ('Reporting', 'DQ and reconciliation -> Risk mart: gold, versioned -> Risk reports and supervisory returns\n'
                           'Risk mart -> Lineage and catalogue: report figure to source column')),
        warn('Implementing this architecture does not make a bank compliant with BCBS 239. Supervisors assess the bank\'s governance, '
             'processes, controls and evidence against the principles. Describe architecture as supporting the principles.', 'Compliance claims'),
        answer('Governance gives every dataset an owner, a catalogue entry, access rules and lineage; quality is enforced in the pipeline by '
               'declarative rules with quarantine, and completeness and accuracy are proven by reconciliation to systems of record. For '
               'regulated reporting such as BCBS 239, I add critical data elements with stricter controls, column-level lineage, versioned '
               'reproducible reports and SLA monitoring, while being clear that compliance is assessed on the bank\'s evidence, not on the design.'),
        mistakes('Quality checks that only log and never stop bad data.', 'Lineage at table level only for regulatory figures.',
                 'Manual spreadsheet adjustments outside the controlled pipeline.', 'No owner for shared dimensions such as counterparty.'),
        followups(('A supervisor asks how a reported exposure figure was derived. What can you show?', 'The report version, the gold table '
                   'version it read (time travel), column-level lineage back to source columns, the reconciliation results and quality results '
                   'for that run, and any approved manual adjustments with their audit trail.'),
                  ('How do you introduce data contracts without slowing teams down?', 'Contracts as code in the producer\'s repository, '
                   'checked in CI for breaking changes; consumers subscribe; start with the critical datasets.')),
        see(('architect', 'Data Architect guide'), ('dbx-cert', 'Databricks certification hub (Unity Catalog permissions tool)')),
        refs(('BIS: BCBS 239 Principles for effective risk data aggregation and risk reporting', 'https://www.bis.org/publ/bcbs239.htm'),
             ('Unity Catalog documentation', DBX + 'data-governance/unity-catalog/'), ('OpenLineage', 'https://openlineage.io/docs/'),
             ('DataHub documentation', 'https://datahubproject.io/docs/'), ('Great Expectations documentation', 'https://docs.greatexpectations.io/')),
    )


def security_dr():
    return chapter('sd-de-security-dr', 'Data Platform Security and Disaster Recovery', 'Expert',
        h3('Securing data access'),
        table(('Control', 'How', 'Example'),
              ('Workload identities', 'Jobs assume IAM roles or service principals; no long-lived keys', 'An EMR or Databricks job role with read on bronze, write on silver'),
              ('Cross-account access', 'Bucket policy in the data account trusts a role in the compute account; the role policy grants the same actions; KMS key policy allows the role', 'Producer and consumer accounts in a data mesh'),
              ('Fine-grained access', 'Catalogue-level grants on catalogues, schemas, tables, columns', 'Unity Catalog grants; Lake Formation permissions'),
              ('Row-level security', 'Filters applied per user or group', 'Relationship managers see only their branch\'s customers'),
              ('Column-level security and dynamic masking', 'Column masks evaluated at query time', 'PAN shown as ****1234 unless in the cards-ops group'),
              ('Tokenization', 'Sensitive identifiers replaced by tokens before landing in analytics', 'Analysts join on tokens; only a vault service detokenizes'),
              ('Network isolation', 'Private subnets, private endpoints, no public buckets, egress controls', 'S3 gateway endpoint; Databricks private link'),
              ('Audit', 'Access logs from the catalogue, storage and identity provider, retained and monitored', 'Alerts on unusual bulk reads')),
        untested('''
            -- Unity Catalog: row filter and column mask (Databricks SQL)
            CREATE FUNCTION gov.branch_filter(branch STRING) RETURN is_account_group_member('risk_all') OR branch = current_user_branch();
            ALTER TABLE gold.customer_exposure SET ROW FILTER gov.branch_filter ON (branch);

            CREATE FUNCTION gov.mask_pan(pan STRING) RETURN CASE WHEN is_account_group_member('cards_ops') THEN pan
                                                                ELSE concat('****', right(pan, 4)) END;
            ALTER TABLE silver.cards ALTER COLUMN pan SET MASK gov.mask_pan;
        ''', 'SQL', 'Unity Catalog syntax; `current_user_branch()` is a placeholder for your own lookup function. Not executed here.'),
        h3('Disaster recovery, component by component'),
        p('A data platform is several systems with different recovery needs. Plan each separately and then test them together.'),
        table(('Component', 'What to protect', 'Recovery approach', 'Typical objective'),
              ('Storage (lake)', 'Table data files and transaction logs', 'Cross-region replication of buckets (with versioning), or deep clones to the DR region; object lock for critical data', 'RPO = replication lag (minutes); RTO = repoint compute'),
              ('Metadata', 'Catalogue (table definitions, grants), table format metadata', 'Export or replicate catalogue definitions as code; table metadata travels with the data files', 'Must be restorable before anything else'),
              ('Processing', 'Job definitions, cluster policies, libraries', 'Infrastructure as code and CI/CD can redeploy jobs in the DR region', 'RTO = deploy time'),
              ('Streaming state', 'Checkpoints and state stores', 'Replicate checkpoints with the data, or restart from source offsets with idempotent sinks', 'Replay window must be within source retention'),
              ('Orchestration', 'DAGs, schedules, run history', 'Code in git; metadata database backed up; DR orchestrator ready but paused', 'Avoid two orchestrators running the same jobs (split brain)'),
              ('Serving', 'Warehouses, caches, APIs', 'Rebuild from gold or replicate; caches warm up', 'Depends on consumer SLAs')),
        h3('After recovery: reconcile before you publish'),
        ol('Freeze publication of gold outputs in the recovered environment.',
           'Find the last consistent point for each table (table version and source offsets that match).',
           'Replay sources from that point (CDC log, Kafka, landing files) with idempotent writes.',
           'Reconcile counts and control totals against sources for the recovery window.',
           'Resume publication and record the incident evidence.'),
        warn('Replicating the bucket is not a backup: a bad job that overwrites a table replicates its damage. Keep versioning, time travel '
             'retention and immutable backups for critical tables, and test restores, not just failovers.', 'Replication versus backup'),
        p('**Business continuity** covers what the business does while data is unavailable (manual procedures, last good report). '
          '**DR testing** should run at least yearly for the full platform and more often for critical pipelines: fail over, run a day\'s '
          'processing, reconcile, and fail back.'),
        answer('I secure the platform with workload identities, least-privilege catalogue grants, row filters and column masks, tokenization '
               'of identifiers, private networking and audited access. For disaster recovery I plan storage, metadata, processing, streaming '
               'state, orchestration and serving separately: replicate data and metadata, redeploy compute from code, replay sources from a '
               'consistent point with idempotent writes, and reconcile before publishing again, testing the whole sequence regularly.'),
        followups(('Cross-account S3 reads fail with AccessDenied although the bucket policy allows the role. What else do you check?',
                   'The role\'s own IAM policy, the KMS key policy (and grants) for SSE-KMS objects, object ownership (ACLs from another account), '
                   'S3 Block Public Access or SCPs, VPC endpoint policies, and Lake Formation permissions if the table is registered there.'),
                  ('How do you fail over a streaming pipeline without double counting?', 'Stop the primary, start the DR query from the '
                   'replicated checkpoint (or from source offsets recorded with the last committed table version), and rely on idempotent sinks; '
                   'never run both at once.')),
        see(('aws', 'AWS guide'), ('s3', 'Amazon S3 guide (replication, object lock)'), ('aws-migration', 'AWS migration use case (multi-region DR)')),
        refs(('Unity Catalog: row filters and column masks', DBX + 'tables/row-and-column-filters'),
             ('Amazon S3 replication', 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html'),
             ('AWS Lake Formation permissions', 'https://docs.aws.amazon.com/lake-formation/latest/dg/lake-formation-permissions.html'),
             ('Databricks: disaster recovery', DBX + 'admin/disaster-recovery')),
    )


def cost():
    return chapter('sd-de-cost', 'Data Platform Cost Optimisation', 'Advanced',
        p('Cost is a design requirement, not an afterthought. The model below is illustrative: the unit prices are **placeholders** '
          'chosen to make the arithmetic readable, not real prices. Use your provider\'s current price list and your own billing data.'),
        py('''
            # placeholder unit prices, NOT real prices: replace with your contract or the provider's current price list
            PRICE = {"compute_node_hour": 1.00, "storage_tb_month": 20.0, "egress_tb": 50.0}

            def monthly(tb_processed_per_day, node_hours_per_tb, util, stored_tb, egress_tb):
                compute = tb_processed_per_day * 30 * node_hours_per_tb / util * PRICE["compute_node_hour"]
                storage = stored_tb * PRICE["storage_tb_month"]
                egress = egress_tb * PRICE["egress_tb"]
                return compute, storage, egress

            base = monthly(5, node_hours_per_tb=4, util=0.45, stored_tb=800, egress_tb=10)
            better = monthly(5, node_hours_per_tb=2.5, util=0.75, stored_tb=500, egress_tb=2)
            for name, (c, s, e) in (("baseline", base), ("after changes", better)):
                total = c + s + e
                print(f"{name:14} compute {c:8,.0f}  storage {s:7,.0f}  egress {e:6,.0f}  total {total:8,.0f}  "
                      f"per TB processed {total / (5 * 30):6,.1f}")
            print("changes modelled: incremental processing and file compaction (node-hours per TB 4 -> 2.5),")
            print("job clusters with autoscaling and auto-termination (utilisation 45% -> 75%),")
            print("lifecycle tiering and VACUUM (800 -> 500 TB billed at the hot rate), co-located consumers (egress 10 -> 2 TB)")
        ''', 'Illustrative units only. The point is which levers move which line, not the totals.'),
        table(('Lever', 'Effect', 'Trade-off'),
              ('Incremental processing instead of full reloads', 'Processes only changed data', 'Needs CDC or watermarks, plus reconciliation'),
              ('Job clusters instead of all-purpose interactive clusters', 'Lower rate and no idle time for scheduled work', 'Start-up time per job (pools or serverless reduce it)'),
              ('Serverless compute', 'No idle capacity, fast start', 'Higher unit price; less control over configuration'),
              ('Spot / preemptible instances', 'Large discount for workers', 'Interruptions: keep the driver on-demand; use for retry-tolerant work'),
              ('Autoscaling and auto-termination', 'Capacity follows load; idle clusters stop', 'Scale-up delay; long-running streams need care'),
              ('File sizing and compaction', 'Fewer tasks and requests, better compression', 'Maintenance jobs cost compute too'),
              ('Partitioning and clustering for pruning', 'Less data scanned', 'Wrong choices create small files or skew'),
              ('Compression and columnar formats', 'Less storage and I/O', 'CPU to compress (usually worth it)'),
              ('Storage lifecycle and retention', 'Cold data on cheaper tiers; old versions removed', 'Retrieval delays and fees on archive tiers; time travel limits'),
              ('Avoiding data transfer', 'Keep compute in the same region as data; private endpoints instead of NAT for storage', 'Multi-region designs must budget replication traffic'),
              ('Query optimisation', 'Fewer scans, broadcast joins, materialised aggregates', 'Engineering time')),
        h3('FinOps for data platforms'),
        ul('**Attribution:** tag every cluster, job and warehouse with team, pipeline and environment; enforce tags with cluster policies.',
           '**Unit economics:** report cost per pipeline run, per TB processed and per data product, trended weekly.',
           '**Budgets and alerts:** per team and per environment, with anomaly alerts on daily spend.',
           '**Showback or chargeback:** make owners see their costs; the biggest savings usually come from turning off what nobody uses.',
           '**Review regularly:** idle clusters, oversized warehouses, tables nobody queries, duplicate pipelines.'),
        warn('Do not promise a percentage saving in a design or interview without measuring the baseline. Say which lever addresses which '
             'cost line, and how you would measure the effect.', 'Cost claims'),
        answer('I break cost into compute, storage and data transfer, attribute it to pipelines and teams through tags, and track cost per TB '
               'processed. The main levers are processing only what changed, right-sized ephemeral job compute with autoscaling, spot capacity '
               'for tolerant workloads, well-sized files with pruning, storage lifecycle policies, and keeping compute next to data.'),
        followups(('The monthly bill jumped 40%. How do you investigate?', 'Break it down by service and tag, find the line that moved, compare '
                   'job run durations and data volumes before and after, and look for new idle clusters, a changed query plan, a full reload '
                   'replacing an incremental one, or cross-region traffic.'),
                  ('When is serverless cheaper than provisioned compute?', 'When load is spiky or low and provisioned capacity would sit idle; '
                   'for steady, high utilisation, provisioned or reserved capacity usually costs less. Measure both on your workload.')),
        see(('dbx-cert', 'Databricks certification hub (cost estimator tool)'), ('dbx-adv', 'Databricks Advanced guide (cost)')),
        refs(('AWS Well-Architected: cost optimisation pillar', 'https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html'),
             ('FinOps Foundation: FinOps framework', 'https://www.finops.org/framework/'), ('Databricks: cost optimisation best practices', DBX + 'lakehouse-architecture/cost-optimization/best-practices')),
    )


def chapters():
    return [modelling(), orchestration(), governance(), security_dr(), cost()]
