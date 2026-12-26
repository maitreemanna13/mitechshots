"""Data Engineering Design case studies in the standard 23-step format. Hypothetical designs with stated assumptions."""
from sysdesign.kit import chapter, case, p, h3, ul, ol, table, warn, py, untested, contract, arch

NOTE = p('A hypothetical design for interview practice and architecture study. Volumes and targets are stated assumptions.')


def cdc_framework():
    return chapter('sd-case-cdc-framework', 'Case Study: Enterprise CDC Ingestion Framework (Oracle to Lakehouse)', 'Expert', NOTE, case('cdc',
        problem='A bank runs its core systems on Oracle (about 300 tables, the largest with 2 billion rows). Analytics needs these tables in the lakehouse within 15 minutes of each change, with deletes, history and proof of completeness, without hurting the source.',
        clarify=ul('Which tables need history (SCD2) and which only the current state?', 'Freshness target per table?', 'Can we read the redo logs (supplemental logging), or only query the tables?',
                   'Change volume per day and at peak (month end)?', 'Which columns are sensitive?', 'Who approves onboarding a new table?'),
        functional=ul('Initial load and continuous CDC for configured tables.', 'Current-state silver tables and SCD2 history where configured.', 'Deletes applied.',
                      'Schema changes detected and handled per policy.', 'Daily reconciliation against the source.'),
        nonfunctional=table(('Quality', 'Target'), ('Freshness', 'P95 under 15 minutes from commit to silver'), ('Completeness', 'Zero unexplained differences at daily reconciliation'),
                            ('Source impact', 'No full-table scans during business hours'), ('Security', 'PII tokenized before landing; encryption everywhere'), ('Operability', 'New table onboarded by configuration in a day')),
        assumptions=ul('300 tables; 40 million changes on a normal day, 150 million at month end.', 'Average change event 1 KB.', 'Supplemental logging can be enabled on the source.',
                       'Peak hour carries 15% of a day\'s changes.'),
        capacity=py('''
            DAY = 86_400
            normal, month_end, size = 40e6, 150e6, 1_000
            peak_hour = month_end * 0.15 / 3600
            print(f"changes: {normal/DAY:,.0f}/s avg normal day; month-end peak hour {peak_hour:,.0f}/s")
            print(f"stream throughput at peak: {peak_hour*size/1e6:.1f} MB/s; bronze growth {month_end*size/1e9:.0f} GB on month end")
            partitions = max(12, round(peak_hour * size / 1e6 / 1.0 * 2))     # ~1 MB/s per partition target, x2 growth room
            print(f"Kafka partitions for the busiest topics combined: ~{partitions} (keyed by primary key)")
            initial = 2e9 * 300                                                # largest table rows x bytes
            print(f"initial snapshot of the largest table: ~{initial/1e9:,.0f} GB raw; run in parallel ranges off-peak")
        '''),
        architecture=arch('CDC framework: log-based capture into Kafka, bronze append, silver MERGE by log position, reconciliation and audit',
                          ('Source (on premises)', 'Oracle redo logs ~> CDC connector: Debezium (LogMiner) or DMS ~> Kafka / MSK: topic per table, keyed by PK'),
                          ('Lakehouse', 'Kafka / MSK ~> Bronze streaming writer: append raw events + metadata ~> Bronze tables\n'
                                        'Bronze tables -> Silver MERGE job: dedupe by SCN, apply deletes, SCD2 -> Silver tables\n'
                                        'Silver tables -> Reconciliation: counts and control totals vs source -> Audit and alerts'),
                          ('Control plane', 'Table config: keys, mode, schedule -> Orchestrator -> Silver MERGE job')),
        api=p('No public API. The interfaces are the configuration table (one row per source table), the bronze event schema '
              '(op, scn, commit_ts, before, after, table) registered in a schema registry, and the audit and reconciliation tables.'),
        data=table(('Table', 'Key / partitioning', 'Purpose'), ('bronze.<table>_cdc', 'partitioned by ingest date', 'Every change event as received, plus Kafka offset'),
                   ('silver.<table>', 'primary key; clustered by common filters', 'Current state with source_scn of the last applied change'),
                   ('silver.<table>_history', 'primary key + valid_from', 'SCD2 versions for configured tables'),
                   ('meta.recon', 'table + business date', 'Source and target counts and control totals, status')),
        components=[p('**Capture:** log-based CDC reads redo logs, so the source sees no query load beyond log mining. Debezium needs Kafka '
                      'Connect; AWS DMS is managed and can write to Kinesis, Kafka or S3. Both start with a snapshot at a known SCN and '
                      'then stream from it.'),
                    p('**Bronze:** a streaming job appends events with the Kafka offset, partition and ingestion time. It never transforms, '
                      'so any silver bug can be fixed by replaying bronze.'),
                    p('**Silver:** every few minutes, per table, a MERGE takes the latest event per key from new bronze rows (ordered by SCN) '
                      'and applies it only if its SCN is newer than the row\'s stored SCN. This makes reruns and duplicates harmless.'),
                    py('''
                        silver = {}                                   # pk -> (row, scn)
                        def merge(events):
                            latest = {}
                            for e in sorted(events, key=lambda e: e["scn"]):
                                latest[e["pk"]] = e                    # keep the newest event per key in this batch
                            for pk, e in latest.items():
                                cur = silver.get(pk)
                                if cur and cur[1] >= e["scn"]:
                                    continue                           # stale or duplicate: ignore
                                if e["op"] == "D": silver.pop(pk, None)
                                else: silver[pk] = (e["after"], e["scn"])

                        batch1 = [{"pk": 1, "op": "I", "scn": 10, "after": {"bal": 100}}, {"pk": 2, "op": "I", "scn": 11, "after": {"bal": 50}},
                                  {"pk": 1, "op": "U", "scn": 12, "after": {"bal": 80}}]
                        merge(batch1)
                        merge(batch1)                                  # replayed batch: no change
                        merge([{"pk": 2, "op": "D", "scn": 13, "after": None}, {"pk": 1, "op": "U", "scn": 9, "after": {"bal": 999}}])
                        print(silver)
                        assert silver == {1: ({"bal": 80}, 12)}
                    '''),
                    p('**Schema changes:** added nullable columns evolve the target automatically; type changes or dropped columns stop the '
                      'table\'s pipeline and alert the owner (policy per table).'),
                    p('**Reconciliation:** daily, per table, compare source counts and control totals (sums of key amounts, per business '
                      'date) read from a standby or at a quiet time with silver as of the matching SCN.')],
        tech=table(('Layer', 'AWS-native option', 'Databricks-based option', 'Notes'),
                   ('Capture', 'AWS DMS (CDC) to Kinesis or MSK', 'Debezium on Kafka Connect, or a partner CDC tool', 'Licensing and Oracle features (LogMiner, XStream) affect the choice'),
                   ('Transport', 'Amazon MSK or Kinesis Data Streams', 'Kafka (MSK or Confluent)', 'Needs per-key ordering and replay'),
                   ('Bronze and silver', 'Glue streaming or EMR Spark writing Iceberg tables; Glue Data Catalog', 'Structured Streaming / Lakeflow declarative pipelines with APPLY CHANGES into Delta; Unity Catalog', 'Both use MERGE semantics keyed by SCN'),
                   ('Orchestration', 'Step Functions or MWAA', 'Databricks Workflows', ''),
                   ('Governance', 'Lake Formation, Macie for PII discovery', 'Unity Catalog with masks and lineage', '')),
        flow=ol('A teller transaction commits on Oracle at SCN 8,812,001.', 'The CDC connector reads it from the redo log and publishes an UPDATE event to the accounts topic, keyed by account id.',
                'The bronze writer appends it with its Kafka offset within seconds.', 'The silver MERGE (every 5 minutes) applies it because its SCN is newer than the stored SCN.',
                'At night, reconciliation compares account counts and balance totals with the source for the business date.'),
        scale=ul('More tables: the framework is configuration-driven; tables are grouped into jobs by size to share compute.', 'Higher change rates: more partitions for hot topics; silver MERGEs per table run in parallel.',
                 '100x: split large tables\' MERGE by key range or cluster silver by the MERGE key so each MERGE touches few files.'),
        failures=table(('Failure', 'Handling'), ('CDC connector down', 'It resumes from its stored log position if redo logs are still retained; alert on lag; keep log retention above the longest outage you plan for'),
                       ('Logs purged before catch-up', 'Re-snapshot the affected tables (incremental snapshot), MERGE, reconcile'),
                       ('Silver MERGE fails', 'Retry; bronze keeps everything, so no data is lost'), ('Bad deploy corrupts silver', 'Restore the table to the previous version (time travel), fix, replay bronze from that point'),
                       ('Duplicate or out-of-order events', 'Ignored by the SCN comparison')),
        correctness=ul('Per-key order by partitioning on the primary key; SCN comparison makes MERGE idempotent.', 'Transactions spanning several tables are applied table by table, so cross-table reads can be briefly inconsistent; consumers needing a consistent cut read as of a common SCN (record the SCN per MERGE).',
                       'Reconciliation provides evidence of completeness.'),
        security=ul('Tokenize account numbers and national ids in the bronze writer; the token vault is a separate, audited service.', 'TLS from source to Kafka to lake; KMS encryption; private connectivity (Direct Connect or VPN) from on premises.',
                    'Catalogue grants per table; PII columns masked.'),
        observability=ul('CDC lag (source commit time to bronze), bronze-to-silver lag per table, MERGE duration, schema-change events, reconciliation breaks.'),
        dr=p('Bronze and silver replicated to the DR region; connector configuration as code; on failover, start the connector from the last '
             'recorded SCN (or re-snapshot) and replay. RPO is bounded by redo retention plus replication lag.'),
        cost=p('Costs: CDC tooling or licences, Kafka, and MERGE compute. Batch MERGE frequency per table to its freshness target; cluster silver '
               'by the MERGE key so each MERGE rewrites few files.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Capture', 'Query-based incremental (simple, misses deletes)', 'Log-based CDC (complete, more to operate)', 'Log-based'),
                        ('Silver update', 'Continuous streaming MERGE', 'Micro-batch MERGE every few minutes', 'Few-minute batches: cheaper, meets 15 minutes'),
                        ('Bronze', 'Skip bronze, MERGE straight from Kafka', 'Keep immutable bronze', 'Keep bronze: replay and audit')),
        follow=[('How do you add a column on the source without breaking the pipeline?', 'Additive nullable columns evolve bronze and silver automatically (schema evolution on MERGE); the contract and catalogue are updated; consumers see the new column.'),
                ('A primary key changes on the source (rare but happens). What happens?', 'CDC emits a delete of the old key and an insert of the new; the MERGE applies both; history links them if the business needs it.'),
                ('How do you give consumers a consistent snapshot across tables?', 'Record the SCN reached per table after each MERGE; publish a "consistent as of SCN x" marker when all related tables pass it, and have consumers read table versions at that marker.'),
                ('How would you prove to auditors that nothing was lost?', 'Daily reconciliation results stored with evidence, CDC lag history, and the ability to replay bronze into a fresh silver and compare.'),
                ('Why not use the vendor\'s managed replication straight into the warehouse?', 'It may be simpler, but you lose the raw change history in bronze, replay control and open formats; it can be the right answer for a small team.')],
        principal=ul('Treat the framework as a product: self-service onboarding, SLAs per table tier, cost per table reported to owners.', 'Plan the Oracle exit: the same framework later supports dual running and cutover to new systems.'),
        summary=p('Log-based CDC captures Oracle changes into Kafka keyed by primary key; an immutable bronze layer stores every event; '
                  'configuration-driven silver MERGEs apply the newest change per key only if its SCN is newer, handling deletes and SCD2, '
                  'so duplicates and replays are harmless. Daily reconciliation proves completeness, PII is tokenized at landing, and '
                  'bronze replay is the recovery path for any downstream error.')))


def batch_1tb():
    return chapter('sd-case-batch-1tb', 'Case Study: Processing 1 TB a Day Within One Hour', 'Advanced', NOTE, case('tb',
        problem='Each night, 1 TB of compressed transaction and event data must be joined with reference data, aggregated and published to gold tables within a one-hour window that starts at 02:00.',
        clarify=ul('Is 1 TB compressed input or raw? What format?', 'How much of it is new each day versus reprocessed history?', 'What are the joins and aggregations?',
                   'What happens if the window is missed: late reports, or regulatory breach?', 'How fast is the data growing?', 'Can the processing start before 02:00 as data arrives?'),
        functional=ul('Read the day\'s 1 TB of Parquet input.', 'Join with customer, merchant and product dimensions.', 'Produce daily aggregates and an enriched fact table.', 'Publish atomically: consumers never see half a day.'),
        nonfunctional=table(('Quality', 'Target'), ('Duration', 'Under 60 minutes end to end, P95'), ('Correctness', 'Rerunnable without duplicates'), ('Growth', '30% a year without redesign'),
                            ('Cost', 'Pay for compute only during the window')),
        assumptions=ul('1 TB of compressed Parquet, about 8 billion rows.', 'Dimensions: customers 50 GB, merchants 2 GB, products 200 MB.', 'One wide join to customers, broadcastable joins to the others.',
                       'Measured on a sample: 20 MB/s per core for this job\'s mix of work.'),
        capacity=py('''
            import math
            input_mb = 1_000_000
            rate = 20                                   # MB per core-second, measured on a sample (assumption)
            core_s = input_mb / rate * 1.6              # x1.6 for the shuffle stage of the customer join
            target_s = 40 * 60                          # aim for 40 minutes to keep 20 minutes of slack
            cores = math.ceil(core_s / target_s * 1.3)  # 30% headroom for skew and retries
            print(f"work: {core_s/3600:,.0f} core-hours -> {cores} cores for 40 min ({math.ceil(cores/16)} nodes of 16 cores)")
            shuffle_gb = 1_000 * 0.6
            print(f"shuffle ~{shuffle_gb:.0f} GB -> ~{math.ceil(shuffle_gb*1024/150):,} shuffle partitions of ~150 MB")
            print(f"in 3 years at 30% growth: {1.3**3:.1f} TB/day -> {math.ceil(cores*1.3**3)} cores for the same window")
        ''', 'Model only: the real per-core rate must come from running the job on a sample.'),
        architecture=arch('Nightly 1 TB batch: pruned reads, broadcast small dimensions, one shuffle join, atomic publish',
                          ('Inputs', 'Landing: day partition, 1 TB Parquet -> Silver facts: partitioned by date\nDimensions: customers, merchants, products'),
                          ('Processing (ephemeral job cluster)', 'Silver facts -> Read with partition pruning -> Broadcast join: merchants, products -> Shuffle join: customers, AQE skew handling -> Aggregate'),
                          ('Publish', 'Aggregate -> Gold: overwrite the day partition in one commit -> Consumers notified')),
        api=p('Not applicable: a batch pipeline. The contract is the gold table schema and the ready-by time (03:00), published in the catalogue.'),
        data=table(('Table', 'Partitioning / layout', 'Notes'), ('silver.transactions', 'by txn_date; clustered by customer_id', '~8 billion rows per day'),
                   ('silver.customers', 'clustered by customer_id', '50 GB, SCD2'), ('gold.daily_customer_spend', 'by txn_date', 'Overwritten per day atomically')),
        components=[p('**Read less:** prune to the day\'s partition; select only needed columns (columnar reads).'),
                    p('**Shuffle less:** broadcast merchants and products; join customers with a sort-merge join on customer_id; aggregate '
                      'early where the logic allows. Clustering both sides by customer_id reduces shuffle work in engines that exploit it.'),
                    p('**Even tasks:** AQE on (coalescing and skew-join splitting); salt known hot keys if AQE is not enough.'),
                    p('**Write well:** target 256 MB to 1 GB files; overwrite only the day\'s partition (dynamic partition overwrite or '
                      '`replaceWhere`), which is atomic in Delta and Iceberg, so reruns are idempotent and readers never see half a day.'),
                    untested('''
                        (enriched.groupBy("txn_date", "customer_id", "segment")
                                 .agg(F.sum("amount").alias("spend"), F.count("*").alias("txns"))
                                 .write.format("delta").mode("overwrite")
                                 .option("replaceWhere", f"txn_date = '{run_date}'")     # atomic, idempotent day overwrite
                                 .saveAsTable("gold.daily_customer_spend"))
                    ''', 'PySpark', 'Delta Lake write on a Spark cluster; not executed here.')],
        tech=table(('Option', 'AWS-native', 'Databricks-based'), ('Compute', 'EMR on EC2 (transient cluster, spot workers) or EMR Serverless', 'Job cluster or serverless jobs compute'),
                   ('Table format', 'Iceberg on S3 with the Glue catalogue', 'Delta Lake with Unity Catalog'), ('Orchestration', 'Step Functions or MWAA', 'Databricks Workflows')),
        flow=ol('At 02:00 the orchestrator checks the day partition is complete (a _SUCCESS marker or the source\'s control record).', 'It starts an ephemeral cluster sized from the volume.',
                'The job reads, joins, aggregates and overwrites the day partition in gold.', 'Quality checks run on gold; on success the ready flag is published; the cluster terminates.'),
        scale=ul('Linear growth: scale cores with volume, re-measuring the per-core rate quarterly.', 'Better: process incrementally through the day (hourly micro-batches into silver), so the night window handles only the last hour plus aggregation.',
                 'At 10x, split by business unit or region into independent jobs.'),
        failures=table(('Failure', 'Handling'), ('Spot capacity lost mid-run', 'Retries of lost tasks; driver on on-demand; fall back to on-demand workers'),
                       ('Job fails at minute 45', 'Rerun is idempotent; with checkpointed intermediate tables, resume from the last completed stage'),
                       ('Input incomplete at 02:00', 'Wait until a deadline, then alert; do not publish partial days'), ('Window missed', 'Publish a status so consumers know; escalate per SLA')),
        correctness=ul('Atomic partition overwrite gives exactly one version of each day.', 'Point-in-time dimension join (SCD2 on txn_date) for correct historical attributes.', 'Row counts and amount totals reconciled between silver and gold.'),
        security=ul('Job runs under a role with read on silver and write on the gold schema only; PII columns excluded from gold.'),
        observability=ul('Run duration trend against the window, stage-level metrics (shuffle size, spill, skew), input volume, cost per run.'),
        dr=p('Inputs and code are replicated; in a regional outage the same job runs in the DR region against replicated silver; RTO is the job duration plus start-up.'),
        cost=p('Ephemeral clusters with spot workers for one hour a day; the main lever is reading and shuffling less.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Schedule', 'One nightly batch', 'Incremental through the day', 'Nightly now; incremental when growth threatens the window'),
                        ('Compute', 'Long-running cluster', 'Ephemeral per run', 'Ephemeral')),
        follow=[('The job takes 75 minutes after a year. Where do you look first?', 'The Spark UI: which stage grew, skew in task durations, spill, shuffle size; then input growth and file counts.'),
                ('How do you test that the job meets the window before production?', 'Run on a full-size copy (or a scaled sample with a measured scaling factor) on the target cluster size.'),
                ('Why not just make the cluster twice as large?', 'It helps only while work is evenly parallel; skewed stages, driver-side work and write commits do not shrink.'),
                ('How do you make reruns safe?', 'Deterministic inputs for the run date and an atomic overwrite of only that date\'s partition.'),
                ('Could you avoid the shuffle join with customers?', 'Pre-cluster or bucket both tables by customer_id, or precompute customer attributes into silver transactions during ingestion.')],
        principal=ul('Move from a nightly window to continuous processing as the organisation needs fresher data; the window then becomes a reconciliation and publication step.'),
        summary=p('Prune the read to one day\'s partition, broadcast small dimensions, shuffle only for the large customer join with AQE '
                  'handling skew, and overwrite the day partition atomically so reruns are safe. Size an ephemeral cluster from the measured '
                  'per-core rate with headroom, and move to incremental processing as volume grows.')))


def fraud():
    return chapter('sd-case-fraud', 'Case Study: Real-Time Fraud Detection Platform', 'Expert', NOTE, case('fraud',
        problem='A card issuer must score each card authorisation for fraud risk before approving it, using the card\'s recent behaviour, and alert analysts on suspicious patterns.',
        clarify=ul('What is the latency budget inside the authorisation flow?', 'Decision types: approve, decline, step-up authentication?', 'Which features: velocity, geography, merchant risk, device?',
                   'Who trains the models, and how often?', 'False positive tolerance?', 'Regulatory requirements on explainability?'),
        functional=ul('Score every authorisation synchronously and return a decision.', 'Compute real-time features per card (counts and amounts in sliding windows).', 'Store all decisions and features for model training and audit.',
                      'Create cases for analysts.'),
        nonfunctional=table(('Quality', 'Target'), ('Latency', 'Scoring P99 under 50 ms (within an authorisation budget of a few hundred ms)'), ('Availability', '99.99%; if scoring fails, fall back to rules'),
                            ('Throughput', '5,000 authorisations per second at peak'), ('Correctness', 'Features computed on event time; training uses point-in-time features')),
        assumptions=ul('50 million cards; 200 million authorisations a day; peak 5,000/s.', 'Features need the last 24 hours of activity per card.', 'Model retrained weekly; rules changed daily.'),
        capacity=py('''
            DAY = 86_400
            auth = 200e6
            print(f"authorisations: {auth/DAY:,.0f}/s avg; 5,000/s peak")
            active_cards, feat_bytes = 20e6, 500
            print(f"online feature store: {active_cards:,.0f} cards x {feat_bytes} B = {active_cards*feat_bytes/1e9:.0f} GB (fits a replicated in-memory or key-value store)")
            print(f"events to the lake: {auth*1_500/1e9:,.0f} GB/day (auth + decision + features)")
            reads_per_auth = 3
            print(f"feature store reads at peak: {5_000*reads_per_auth:,}/s")
        '''),
        architecture=arch('Fraud scoring: the synchronous path reads precomputed features; streaming jobs keep features fresh; everything lands in the lake for training',
                          ('Synchronous (authorisation path)', 'Card network -> Authorisation service -> Scoring service: rules + model, 50 ms budget -> Online feature store: by card id'),
                          ('Streaming', 'Authorisation service ~> Event stream: keyed by card ~> Feature jobs: windows on event time ~> Online feature store\n'
                                        'Event stream ~> Case manager: alerts for analysts'),
                          ('Offline', 'Event stream ~> Lakehouse: bronze, silver ~> Training: point-in-time features ~> Model registry ~> Scoring service')),
        api=contract('''
            POST /score   (internal, mutual TLS, 30 ms client timeout)
            {"auth_id": "a-1", "card_token": "tok_9f..", "amount": "2499.00", "currency": "INR", "merchant_id": "m-77",
             "mcc": "5732", "country": "IN", "channel": "ECOM", "event_ts": "2026-12-26T10:15:02.120Z"}
            -> 200 {"auth_id": "a-1", "decision": "STEP_UP", "score": 0.83, "reasons": ["velocity_1h", "new_merchant_high_risk"], "model": "fraud-v42"}
        '''),
        data=table(('Store', 'Key', 'Content'), ('Online features (Redis / DynamoDB)', 'card_token', 'count_1h, amount_24h, distinct_merchants_24h, last_country, updated_at'),
                   ('Decisions (lake)', 'auth_id; partitioned by date', 'Inputs, features used, score, decision, model version'),
                   ('Labels (lake)', 'auth_id', 'Confirmed fraud from chargebacks and analyst outcomes (arrive weeks later)')),
        components=[p('**Features:** streaming jobs keyed by card maintain sliding-window aggregates on event time and write them to the online '
                      'store. The scoring service also adds the current transaction itself, so features are never missing the transaction being scored.'),
                    py('''
                        from collections import deque
                        class CardVelocity:
                            """Sliding one-hour count and sum per card, on event time."""
                            def __init__(self, window_s=3600):
                                self.w, self.events = window_s, deque()
                            def add(self, ts, amount):
                                self.events.append((ts, amount))
                                while self.events and self.events[0][0] <= ts - self.w:
                                    self.events.popleft()
                                return len(self.events), sum(a for _, a in self.events)

                        def score(count_1h, sum_1h, amount):
                            s = 0.1 + 0.15 * max(0, count_1h - 3)                 # velocity: more than 3 in an hour
                            if count_1h > 1:
                                avg_before = (sum_1h - amount) / (count_1h - 1)
                                if amount > 3 * avg_before: s += 0.3                # amount spike against recent behaviour
                            return min(s, 0.99)

                        card = CardVelocity()
                        for ts, amt in [(0, 500), (600, 450), (1200, 520), (3000, 480), (3100, 470), (3150, 4900)]:
                            n, total = card.add(ts, amt)
                            print(f"t={ts:>5}s amount {amt:>5}: count_1h={n} sum_1h={total:>5}  score={score(n, total, amt):.2f}")
                    ''', 'A toy rule-based score for illustration, not a fraud model.'),
                    p('**Scoring:** rules (hard limits, blocklists) and a model (gradient-boosted trees are common for tabular fraud data) '
                      'run in the scoring service with features fetched in one round trip. Timeouts fall back to rules only.'),
                    p('**Training:** labels arrive weeks later; training joins each decision with the feature values as they were at '
                      'decision time (logged with the decision), avoiding leakage from later data.')],
        tech=table(('Layer', 'AWS-native', 'Databricks-based'), ('Stream', 'Kinesis Data Streams or MSK', 'Kafka with Structured Streaming'),
                   ('Feature computation', 'Amazon Managed Service for Apache Flink', 'Structured Streaming (or Flink for millisecond freshness)'),
                   ('Online features', 'DynamoDB or ElastiCache', 'Databricks online tables / feature serving, or Redis'),
                   ('Model training and serving', 'SageMaker', 'MLflow, Databricks Model Serving'), ('Lake', 'S3 + Iceberg', 'Delta Lake with Unity Catalog')),
        flow=ol('An authorisation arrives; the authorisation service calls /score with a 30 ms timeout.', 'Scoring fetches the card\'s features, adds the current transaction, applies rules and the model.',
                'It returns STEP_UP; the authorisation service asks for one-time-password verification.', 'The event and decision are published; feature jobs update the card\'s windows; the lake stores everything for training.'),
        scale=ul('Scoring is stateless and scales horizontally; the online store scales by card key.', 'Hot cards (fleet cards) are rare; cache their features locally for a second.', 'Multi-region active-active with region-local feature stores fed by the same stream.'),
        failures=table(('Failure', 'Handling'), ('Feature store slow', 'Timeout and score with rules only; alert'), ('Feature job lag', 'Features stale: monitor freshness per feature; scoring adds the current transaction itself'),
                       ('Model returns errors after deploy', 'Canary release with shadow scoring; instant rollback to the previous version'), ('Stream outage', 'Scoring continues with stale features; decisions buffered locally')),
        correctness=ul('Event-time windows so delayed events update the right window; duplicates removed by auth_id.', 'Point-in-time training data from logged features avoids leakage.', 'Every decision is reproducible from its logged inputs and model version.'),
        security=ul('Card numbers tokenized before reaching the platform; PCI DSS scope kept to the tokenization service and authorisation path.', 'Model and rules changes go through approval with audit logs.',
                    'Analyst access to case data limited and logged.'),
        observability=ul('Scoring latency and timeout rate; feature freshness; decision mix (approve/decline/step-up) by segment; fraud capture and false positive rates (delayed labels); model drift metrics.'),
        dr=p('Active-active across two regions for scoring; rules-only fallback is the last line. Lake data replicated for training continuity.'),
        cost=p('Always-on streaming and low-latency stores dominate; keep only 24 hours of state online and archive the rest to the lake.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Feature freshness', 'Flink, millisecond updates', 'Structured Streaming, seconds', 'Depends on the fraud pattern; adding the current transaction in the scorer covers the most important feature'),
                        ('On scoring failure', 'Decline (safe, angers customers)', 'Approve with rules (keeps business running)', 'Rules-only fallback with conservative limits')),
        follow=[('How do you avoid training-serving skew?', 'Use the same feature definitions for streaming and offline computation (a feature store), and train on the feature values logged at decision time.'),
                ('Labels arrive 60 days later. How do you monitor model quality now?', 'Proxy metrics (decline and step-up rates, score distribution drift, analyst early outcomes) until labels arrive.'),
                ('How do you explain a decline to a regulator or customer?', 'Log reason codes from rules and feature contributions from the model with every decision.'),
                ('What if fraudsters adapt within hours?', 'Rules can change daily without a model release; online learning or more frequent retraining for fast-moving patterns.'),
                ('How do you test a new model safely?', 'Shadow mode (score without acting), then a small canary share, comparing capture and false positives.')],
        principal=ul('Fraud, credit and AML teams share features through one governed feature store.', 'Consortium data and graph features (networks of cards, devices, merchants) for organised fraud.'),
        summary=p('The authorisation path calls a stateless scoring service with a strict timeout; it reads precomputed per-card features from an '
                  'online store, adds the current transaction, and applies rules plus a model, falling back to rules only. Streaming jobs '
                  'keep event-time window features fresh; every decision with its features and model version lands in the lake, so training '
                  'uses point-in-time data and every decision is explainable and reproducible.')))


def risk_reporting():
    return chapter('sd-case-risk-reporting', 'Case Study: Banking Risk Reporting Platform (BCBS 239 Considerations)', 'Expert', NOTE, case('risk',
        problem='A bank must produce daily credit-risk exposure reports for its risk committee by 08:00, aggregated across legal entities and source systems, and must be able to show how every figure was derived. Supervisors expect alignment with BCBS 239.',
        clarify=ul('Which risk measures and reports, at which aggregation levels (legal entity, counterparty group, industry, country)?', 'Reporting frequency in normal times and in stress?',
                   'Which source systems, and who owns them?', 'Tolerance for manual adjustments, and their approval process?', 'How long must reports be reproducible?', 'Which reports go to supervisors?'),
        functional=ul('Ingest exposures, collateral, counterparties and ratings from all sources daily.', 'Conform counterparties to a golden record; aggregate exposures by hierarchy.',
                      'Reconcile to the general ledger; quarantine and track breaks.', 'Produce reports and ad hoc views (by industry, country, scenario).', 'Reproduce any past report exactly.'),
        nonfunctional=table(('Quality', 'Target'), ('Timeliness', 'Reports by 08:00 daily; intraday in stress'), ('Accuracy', 'Reconciled to the GL within agreed tolerances; breaks explained'),
                            ('Traceability', 'Figure-to-source lineage'), ('Reproducibility', 'Any report regenerated for 7 years'), ('Security', 'Need-to-know access; full audit trail')),
        assumptions=ul('25 source systems; 40 million exposure records a day; 5 legal entities.', 'Counterparty master with 2 million counterparties.', 'Retention 7 years.'),
        capacity=py('''
            records, size = 40e6, 1_500
            daily = records * size
            print(f"daily snapshot: {daily/1e9:.0f} GB raw; ~{daily/5/1e9:.0f} GB as compressed columnar")
            years = 7
            print(f"7 years of daily snapshots compressed: {daily/5*365*years/1e12:,.0f} TB (incremental storage via table versions or SCD can cut this)")
            window_min = 120
            print(f"processing window 06:00-08:00: {window_min} minutes for ingestion checks, conformance, reconciliation and aggregation")
        '''),
        architecture=arch('Risk reporting: governed ingestion, conformance with a counterparty golden record, reconciliation gates, versioned risk mart, lineage throughout',
                          ('Sources (25 systems)', 'Loans, cards, treasury, trade, GL ~> Ingestion: CDC and files with completeness checks ~> Bronze'),
                          ('Conformance and controls', 'Bronze -> Silver: exposures, collateral -> Counterparty master: golden record, hierarchies\n'
                                                       'Silver -> Reconciliation to GL: by entity, product, currency -> Break management: owners, approvals'),
                          ('Reporting', 'Silver -> Risk mart: versioned gold, aggregation by hierarchy -> Committee reports and supervisory returns\n'
                                        'Risk mart -> Ad hoc and stress views: same governed data\nRisk mart -> Catalogue and lineage: CDEs, owners')),
        api=p('Reports are generated from the risk mart; ad hoc access is through governed SQL with row-level security by legal entity. A '
              'report manifest records the mart version, run id and adjustment ids behind each published report.'),
        data=table(('Table', 'Grain', 'Notes'), ('silver.exposure', 'one row per facility per business date', 'Source system, legal entity, counterparty id, amounts in original and reporting currency'),
                   ('silver.counterparty_master', 'one row per golden counterparty (SCD2)', 'Hierarchy (parent group), industry, country, rating'),
                   ('gold.exposure_agg', 'business date × hierarchy level × dimensions', 'Versioned; published with a manifest'), ('meta.recon_results', 'business date × entity × product × currency', 'Source, GL, difference, status, owner'),
                   ('meta.adjustments', 'one row per manual adjustment', 'Reason, approver, amount, linked report')),
        components=[p('**Completeness gates:** each source delivers a control record (row count, totals); ingestion compares and blocks '
                      'promotion of incomplete feeds.'),
                    p('**Counterparty conformance:** source counterparty ids map to golden records through master data management; unmatched '
                      'ids go to a stewardship queue, and exposures still aggregate under a provisional node so totals stay complete.'),
                    p('**Reconciliation:** aggregated exposures reconcile to the GL by entity, product and currency; differences beyond tolerance '
                      'become breaks with owners and due dates. Reports state their reconciliation status.'),
                    py('''
                        gl = {("EU", "LOANS", "EUR"): 1_250.0, ("EU", "CARDS", "EUR"): 310.0, ("IN", "LOANS", "INR"): 9_800.0}
                        risk = {("EU", "LOANS", "EUR"): 1_249.6, ("EU", "CARDS", "EUR"): 296.0, ("IN", "LOANS", "INR"): 9_800.0}
                        TOL = 0.001                                         # 0.1% tolerance agreed with finance (assumption)
                        for k in sorted(gl):
                            diff = risk.get(k, 0) - gl[k]
                            status = "OK" if abs(diff) <= TOL * abs(gl[k]) else "BREAK"
                            print(f"{'/'.join(k):16} GL {gl[k]:>9,.1f}  risk {risk.get(k, 0):>9,.1f}  diff {diff:>7,.1f}  {status}")
                    ''', 'Amounts in millions, invented for the example.'),
                    p('**Reproducibility:** the mart is a versioned table; each published report records the version it read. Regenerating a '
                      'past report reads that version (time travel within retention, or a retained snapshot for long-term needs).')],
        tech=table(('Layer', 'AWS-native', 'Databricks-based'), ('Lake and tables', 'S3 + Iceberg, Glue catalogue, Lake Formation', 'Delta Lake, Unity Catalog'),
                   ('Processing', 'EMR or Glue Spark jobs; Redshift for the mart if preferred', 'Databricks jobs and SQL warehouses'), ('Lineage', 'OpenLineage with a lineage service, or DataZone', 'Unity Catalog lineage (column level)'),
                   ('Orchestration', 'MWAA or Step Functions', 'Databricks Workflows')),
        flow=ol('Overnight, sources deliver; ingestion checks control records and lands bronze.', 'Silver conforms exposures and counterparties; unmatched records go to stewardship.',
                'Reconciliation runs; breaks are logged; material breaks escalate before 07:00.', 'The risk mart builds; a manifest captures its version and reconciliation status.', 'Reports publish at 08:00 with their status; ad hoc and stress views read the same version.'),
        scale=ul('Stress frequency (intraday): the same pipelines run on demand on incremental data; compute scales elastically.', 'New source systems onboard through the metadata-driven framework with their control records.'),
        failures=table(('Failure', 'Handling'), ('A source feed is late', 'Report with the previous day\'s data for that source, clearly flagged, or delay per policy; never silently'),
                       ('Material reconciliation break', 'Escalate; publish with status "under investigation" or hold per governance'), ('Pipeline failure near the deadline', 'Idempotent reruns; capacity headroom; runbook with decision points'),
                       ('Wrong mapping discovered later', 'Fix, rebuild affected dates from bronze, publish restated reports with lineage to the change')),
        correctness=ul('Completeness by control totals; accuracy by GL reconciliation; consistency by one counterparty master used by all reports.', 'Manual adjustments only through the adjustment table with approvals, never by editing outputs.'),
        security=ul('Row-level security by legal entity; masking of personal data in counterparty records; segregation of duties between adjusters and approvers.', 'Full audit of access and changes.'),
        observability=ul('Stage completion against the timeline to 08:00; reconciliation break counts and ages; stewardship queue size; CDE quality scores trended.'),
        dr=p('Data and metadata replicated to a second region; the platform can produce the day\'s reports there within the RTO agreed with the risk function; DR rehearsed including report reproduction.'),
        cost=p('Batch compute in a short window plus long-term storage; snapshots kept as table versions with retention policies, and long-term copies in cheaper tiers.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Reproducibility', 'Full daily snapshots', 'Versioned tables with SCD2 history', 'Versioned tables plus retained month-end snapshots'),
                        ('Late source', 'Wait (miss deadline)', 'Use previous day flagged', 'Policy per source, agreed with the risk owner')),
        follow=[('How do you show a supervisor where a number came from?', 'Report manifest to mart version to column-level lineage to source records, plus reconciliation and adjustment records for that date.'),
                ('A counterparty is mapped to the wrong group for a month. What do you do?', 'Correct the master (SCD2), rebuild the affected dates from bronze, restate reports, and document the impact and cause.'),
                ('How do you meet stress-period ad hoc requests?', 'Keep granular, conformed data with rich dimensions in the mart so new cuts are queries, not new pipelines.'),
                ('Does this architecture make the bank BCBS 239 compliant?', 'No. It supports the principles; adherence is judged by supervisors on governance, processes, controls and evidence.'),
                ('How do you keep manual adjustments under control?', 'A governed adjustment table with reasons, approvals and expiry, applied in the pipeline and visible in lineage and reports.')],
        principal=ul('Data ownership across the bank: risk, finance and source owners agree definitions and tolerances; the architecture enforces them.', 'Converge finance and risk on shared conformed data to remove reconciliation work at its root.'),
        summary=p('Governed ingestion with control-record completeness checks feeds conformed silver data and a counterparty golden record; '
                  'aggregated exposures reconcile to the general ledger with tracked breaks; a versioned risk mart publishes reports with a '
                  'manifest, so every figure is traceable through column-level lineage and reproducible. The architecture supports the '
                  'BCBS 239 principles; adherence is demonstrated through the bank\'s governance and evidence.')))


def chapters():
    return [cdc_framework(), batch_1tb(), fraud(), risk_reporting()]
