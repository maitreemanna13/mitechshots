"""System Design track 5: Data Engineering Design (modules 25 to 29 here; 30 to 34 in data_eng_b.py; case studies in data_eng_cases.py)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)

TRACK = {
    'title': 'Data Engineering', 'accent': 'System Design',
    'lead': 'Designing data platforms for correctness, freshness, scale, governance and cost: architectures, ingestion and CDC, '
            'distributed processing, streaming, lakehouse table formats, modelling, orchestration, quality, security, recovery and '
            'cost, then complete enterprise case studies.',
    'desc': 'Data engineering system design: lakehouse and medallion architecture, CDC, Spark tuning and sizing, streaming with '
            'watermarks, Delta Lake, Iceberg and Hudi, SCD2, orchestration, data quality, BCBS 239, disaster recovery and cost per TB.',
    'when': 'after Distributed Systems. This is the track for data engineers and data architects; it links to the Spark, Databricks, '
            'Kafka and AWS guides for reference detail rather than repeating it.',
}

SPARK = 'https://spark.apache.org/docs/latest/'
DELTA = 'https://docs.delta.io/latest/'
ICEBERG = 'https://iceberg.apache.org/docs/latest/'
HUDI = 'https://hudi.apache.org/docs/overview'
DBX = 'https://docs.databricks.com/aws/en/'


def platform():
    return chapter('sd-de-platform', 'Data Platform Architecture', 'Intermediate',
        table(('Architecture', 'What it is', 'Strength', 'Limitation'),
              ('Data warehouse', 'Structured, modelled data in a database optimised for SQL analytics', 'Fast governed SQL, mature tooling', 'Costly for raw and semi-structured data; closed storage formats'),
              ('Data lake', 'Raw files of any format in object storage', 'Cheap, flexible, any engine', 'Without transactions and governance it degrades into a "swamp"'),
              ('Lakehouse', 'Open table formats (Delta, Iceberg, Hudi) on object storage, with warehouse features', 'ACID tables, one copy for BI and ML, open formats', 'More moving parts to run than a managed warehouse; maturity varies by engine')),
        h3('Medallion layers'),
        table(('Layer', 'Contents', 'Rules'),
              ('Landing', 'Files exactly as received', 'Immutable; short retention once loaded'),
              ('Bronze', 'Raw data in a table format, with ingestion metadata (source file, load time, batch id)', 'Append-only; keep everything, including bad rows'),
              ('Silver', 'Cleaned, typed, deduplicated, conformed entities; history (SCD2) where needed', 'Data quality enforced; quarantined rows kept aside'),
              ('Gold', 'Business-level aggregates, dimensional models, data products', 'Modelled for consumers; documented; access-controlled'),
              ('Serving', 'Copies optimised for a consumer: warehouse, OLAP store, key-value cache, search index, feature store', 'Derived and rebuildable from gold')),
        p('Medallion is a convention, not a law: some platforms add a quarantine layer, merge bronze and silver for simple sources, or '
          'publish several gold models per domain. The principle that matters is a reproducible path from raw data to every published number.'),
        h3('Lambda and Kappa'),
        table(('', 'Lambda', 'Kappa'),
              ('Idea', 'A batch layer computes accurate views; a speed layer covers recent data; a serving layer merges them', 'One streaming pipeline; reprocess by replaying the log'),
              ('Strength', 'Batch corrects streaming approximations', 'One code path, one set of semantics'),
              ('Weakness', 'Two code bases that must agree', 'Needs a replayable log with long retention and a stream engine that reprocesses history efficiently'),
              ('Today', 'Often replaced by a lakehouse where the same table serves streaming and batch', 'Common with Kafka plus Flink or Structured Streaming into table formats')),
        h3('Data mesh, data fabric and data products'),
        defs(('Data mesh', 'An organisational approach: domain teams own their data as products, on a self-serve platform, under federated computational governance. It is about ownership and operating model more than technology.'),
             ('Data fabric', 'An architecture that integrates data across systems through metadata, catalogues, virtualisation and automation, often vendor-led. Technology-centric.'),
             ('Data product', 'A dataset published for others with an owner, documentation, a contract (schema, freshness, quality), access rules and support.'),
             ('Data mart', 'A subject-oriented subset of the warehouse for one team or function.'),
             ('Semantic layer', 'Shared definitions of metrics and dimensions (revenue, active customer) used by every BI tool, so numbers agree.')),
        table(('Choose', 'When'),
              ('Centralised platform team', 'Few domains, small data team, strong need for consistency'),
              ('Data mesh / domain ownership', 'Many domains, central team is the bottleneck, domains have engineering capacity'),
              ('Batch', 'Freshness of hours is acceptable; heavy transformations; lowest cost'),
              ('Streaming', 'Decisions within seconds or minutes (fraud, operations, personalisation)'),
              ('Both on one lakehouse', 'Streaming bronze and silver with batch-built gold, sharing the same tables')),
        arch('A lakehouse platform: landing and bronze keep raw history; silver and gold are reproducible from bronze; serving copies are derived',
             ('Sources', 'Operational DBs ~> CDC: Debezium or DMS ~> Kafka / Kinesis\nFiles and APIs -> Landing: object storage'),
             ('Lakehouse (object storage + table format + catalogue)', 'Kafka / Kinesis ~> Bronze: append-only raw tables\nLanding -> Bronze -> Silver: clean, conformed, SCD2 -> Gold: models and data products'),
             ('Serving', 'Gold -> BI and SQL warehouse\nGold -> Feature store and ML\nGold ~> Reverse ETL: CRM, apps\nGold -> Low-latency store: Redis, DynamoDB')),
        answer('I design a lakehouse with medallion layers: immutable raw history in bronze, cleaned and conformed entities in silver, '
               'consumer models in gold, and derived serving copies for low-latency or tool-specific needs. Batch or streaming is chosen per '
               'use case by freshness requirements, often both on the same tables. Ownership is centralised or domain-based (data mesh) '
               'depending on the organisation, with a semantic layer so metrics agree.'),
        mistakes('Skipping bronze, so bad transformations cannot be replayed from raw data.', 'Treating data mesh as a technology purchase.',
                 'Streaming everything when daily freshness is enough.', 'Gold tables built directly from sources with no reproducible lineage.'),
        followups(('When would you still choose a cloud data warehouse over a lakehouse?', 'When workloads are mostly SQL BI, the team is small, '
                   'and a managed service with strong concurrency and governance matters more than open formats; many platforms combine both.'),
                  ('What makes a dataset a data product?', 'An owner, a published contract (schema, freshness, quality SLOs), documentation, '
                   'discoverability in the catalogue, controlled access and a support path.')),
        see(('de-design', 'Data Engineering System Design (one-page guide)'), ('arch', 'Data Architecture Patterns guide'), ('architect', 'Data Architect guide'),
            ('lake', 'Data Lake guide'), ('warehouse', 'Data Warehouse guide')),
        refs(('Armbrust et al. 2021: Lakehouse (CIDR)', 'https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf'),
             ('Databricks: medallion architecture', DBX + 'lakehouse/medallion'),
             ('Zhamak Dehghani: Data Mesh principles', 'https://martinfowler.com/articles/data-mesh-principles.html'),
             ('Jay Kreps: Questioning the Lambda Architecture', 'https://www.oreilly.com/radar/questioning-the-lambda-architecture/')),
    )


def ingestion():
    return chapter('sd-de-ingestion', 'Data Ingestion Architecture', 'Advanced',
        table(('Pattern', 'How', 'Use when', 'Watch out for'),
              ('Full load', 'Copy the whole source every run', 'Small tables, sources without change tracking', 'Cost and load on the source grow with size'),
              ('Incremental by timestamp or id', 'Read rows changed since the last watermark', 'Sources with a reliable updated_at', 'Misses hard deletes; clock and same-timestamp issues; needs an index'),
              ('Log-based CDC', 'Read the database transaction log (binlog, WAL, redo)', 'Large or busy OLTP sources; deletes needed; low latency', 'Log retention, schema changes, initial snapshot, ordering per key'),
              ('Snapshot + CDC', 'Consistent initial snapshot, then stream changes from the log position of the snapshot', 'Onboarding any large table', 'Getting the hand-over point exactly right'),
              ('API ingestion', 'Paginated pulls or webhooks', 'SaaS sources', 'Rate limits, pagination drift, retries'),
              ('File ingestion', 'Files dropped in object storage', 'Partner feeds, exports', 'Duplicate files, partial files, schema drift'),
              ('Streaming ingestion', 'Producers write events to Kafka or Kinesis', 'Clickstream, IoT, application events', 'Ordering per key, schema governance, late events')),
        h3('Why timestamp-based incremental loads miss changes'),
        py('''
            source = {1: ("alice", 100), 2: ("bob", 100), 3: ("carol", 105)}     # id -> (name, updated_at)
            watermark = 104                                                       # last run read rows with updated_at > 99 ... up to 104
            def incremental(src, since):
                return {k: v for k, v in src.items() if v[1] > since}

            # between runs: bob is updated by a transaction that started at 104 but committed after our read (long transaction)
            source[2] = ("bob v2", 104)
            # carol is hard-deleted
            del source[3]
            print("incremental read since 104:", incremental(source, watermark))
            print("missed: bob's update (timestamp not greater than the watermark) and carol's delete (row is gone)")
            print("log-based CDC would emit: UPDATE id=2, DELETE id=3, in commit order")
        '''),
        p('Mitigations for timestamp-based loads: overlap each read by a lookback window and deduplicate, use a database-maintained '
          'commit sequence instead of an application timestamp, and run periodic full reconciliations to catch deletes. Log-based CDC '
          '(Debezium, AWS DMS, Oracle GoldenGate, database-native change streams) avoids these problems at the cost of operating the CDC pipeline.'),
        h3('CDC event handling'),
        ul('**Ordering:** key the stream by primary key so all changes of one row stay in order on one partition.',
           '**Applying changes:** MERGE into the silver table using the source log position (LSN, SCN) to discard out-of-order or duplicate events.',
           '**Deletes:** carry them as tombstone events; apply as deletes or soft deletes.',
           '**Schema changes:** the CDC tool emits schema-change events; the pipeline must evolve the target or stop safely.',
           '**Initial load:** snapshot at a known log position, then stream from exactly that position.'),
        untested('''
            -- apply a batch of CDC events to a Delta table, keeping only the latest event per key and ignoring stale ones
            MERGE INTO silver.customers AS t
            USING (
              SELECT * FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY source_lsn DESC) AS rn
                FROM bronze.customers_cdc WHERE batch_id = :batch_id
              ) WHERE rn = 1
            ) AS s
            ON t.customer_id = s.customer_id
            WHEN MATCHED AND s.op = 'D' AND s.source_lsn > t.source_lsn THEN DELETE
            WHEN MATCHED AND s.op IN ('U', 'I') AND s.source_lsn > t.source_lsn THEN UPDATE SET *
            WHEN NOT MATCHED AND s.op IN ('I', 'U') THEN INSERT *;
        ''', 'SQL', 'Databricks SQL / Delta Lake MERGE syntax; needs a Delta table and a CDC bronze table, so it was not executed here.'),
        h3('Idempotency, replay and deduplication'),
        p('Every ingestion step should be safe to rerun: write bronze with a batch id and overwrite or skip a batch that already exists, '
          'MERGE silver on keys, and keep the raw data long enough to replay. Deduplicate on a stable event id (or a hash of the row plus '
          'source position) within a bounded window, because unbounded deduplication state grows forever.'),
        h3('Source-to-target reconciliation'),
        py('''
            import hashlib
            def fingerprint(rows, key, cols):
                """Count, sum of amounts and an order-independent hash of key+columns: cheap to compute on both sides."""
                h = 0
                for r in rows:
                    h ^= int(hashlib.sha256("|".join(str(r[c]) for c in [key] + cols).encode()).hexdigest()[:16], 16)
                return len(rows), round(sum(r["amount"] for r in rows), 2), f"{h:016x}"

            source = [{"txn": i, "amount": 10.0 + i, "ccy": "INR"} for i in range(1, 1001)]
            target = [dict(r) for r in source]
            target[500]["amount"] += 0.01                     # one corrupted value
            s, t = fingerprint(source, "txn", ["amount", "ccy"]), fingerprint(target, "txn", ["amount", "ccy"])
            print("source:", s); print("target:", t)
            print("counts match:", s[0] == t[0], "| sums match:", s[1] == t[1], "| hashes match:", s[2] == t[2])
        '''),
        p('Reconcile at several levels: row counts per partition, control totals (sum of amounts, per currency), and hashes for exact '
          'comparison of critical data. Store results in a reconciliation table and alert on breaks; for regulated reporting, keep the '
          'evidence.'),
        h3('Late-arriving and out-of-order data'),
        p('Partition by **event date**, not load date, when consumers query by event time, and allow late data to update recent '
          'partitions (idempotent MERGE or partition overwrite for a rolling window). Keep load time as a column for auditing. In '
          'streaming, watermarks bound how late data can be and still update aggregates (next chapters).'),
        h3('Source onboarding'),
        ol('Register the source in the metadata store: owner, connection, tables, keys, load pattern, schedule, classification.',
           'Agree a contract: schema, freshness, expected volumes, quality rules.',
           'Run the generic ingestion job driven by that configuration (see the metadata-driven ETL problem in the Low-Level Design track).',
           'Verify with reconciliation and quality reports before downstream teams consume it.'),
        table(('Tool', 'Use for', 'Notes'),
              ('Debezium (Kafka Connect)', 'Log-based CDC from MySQL, PostgreSQL, SQL Server, Oracle, MongoDB and others into Kafka', 'Open source; you run Kafka Connect'),
              ('AWS DMS', 'Full load and CDC from many databases into S3, Kinesis, Redshift and others', 'Managed; size replication instances; validate data'),
              ('Kinesis Data Streams / Firehose', 'Streaming ingestion; Firehose delivers to S3 and others with buffering', 'Firehose adds buffering latency (configurable)'),
              ('Databricks Auto Loader', 'Incremental file ingestion from cloud storage with exactly-once file tracking and schema evolution', 'Directory listing or file notification mode'),
              ('Kafka Connect sinks', 'Moving topics into object storage or databases', 'Idempotent or exactly-once sinks depend on the connector')),
        untested('''
            (spark.readStream.format("cloudFiles")
                 .option("cloudFiles.format", "json")
                 .option("cloudFiles.schemaLocation", "s3://lake/_schemas/orders")
                 .option("cloudFiles.schemaEvolutionMode", "addNewColumns")     # unknown fields go to _rescued_data otherwise
                 .load("s3://landing/orders/")
                 .withColumn("_ingested_at", F.current_timestamp())
                 .withColumn("_source_file", F.col("_metadata.file_path"))
                 .writeStream.option("checkpointLocation", "s3://lake/_checkpoints/bronze_orders")
                 .trigger(availableNow=True)                                     # process what is there, then stop: batch-style cost
                 .toTable("bronze.orders"))
        ''', 'PySpark', 'Databricks Auto Loader runs only on Databricks with cloud storage; not executed here.'),
        answer('I prefer log-based CDC for operational databases because timestamp-based loads miss deletes and late commits; I snapshot at a '
               'known log position, stream changes keyed by primary key, and MERGE into silver using the source log position so duplicates '
               'and stale events are ignored. Every step is idempotent and replayable from bronze, and source-to-target reconciliation '
               'with counts, control totals and hashes proves completeness.'),
        mistakes('Incremental loads on application timestamps with no lookback or delete handling.', 'Partitioning by load date when queries filter by event date.',
                 'No reconciliation, so silent data loss is found by business users.', 'CDC streams keyed randomly, losing per-row order.'),
        followups(('Debezium stopped for two days and the binlog was purged. What now?', 'The stream cannot resume from its offset: take a new '
                   'snapshot (incremental snapshots in Debezium can do this without locking), MERGE it, and reconcile. Prevent it with log '
                   'retention longer than the longest plausible outage and alerts on connector lag.'),
                  ('How do you onboard 300 tables without 300 pipelines?', 'One generic, configuration-driven ingestion job, parameterised '
                   'per table from a metadata store, with per-table overrides only where needed.')),
        see(('incremental', 'Incremental Load guide'), ('dms', 'AWS DMS guide'), ('kafka', 'Streaming: Kafka and Kinesis guide'),
            ('databricks', 'Databricks and Delta Lake guide (Auto Loader)')),
        refs(('Debezium documentation', 'https://debezium.io/documentation/reference/stable/'),
             ('AWS DMS: change data capture', 'https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html'),
             ('Databricks Auto Loader', DBX + 'ingestion/cloud-object-storage/auto-loader/'),
             ('Delta Lake: MERGE', DELTA + 'delta-update.html#upsert-into-a-table-using-merge')),
    )


def processing():
    return chapter('sd-de-processing', 'Distributed Data Processing', 'Advanced',
        p('This chapter is about the design decisions; the ' + link('spark', 'Apache Spark guide') + ' has the full reference on the '
          'engine, configuration and the UI.'),
        h3('How a Spark job runs'),
        ol('The **driver** builds a logical plan from your DataFrame or SQL code; the Catalyst optimiser turns it into a physical plan.',
           'The plan is split into **stages** at every **wide transformation** (one that needs data from many partitions: groupBy, join on unaligned keys, distinct, repartition). A stage boundary means a **shuffle**: data is written to local disk and fetched over the network by the next stage.',
           'Each stage runs as **tasks**, one per partition, on **executor** cores. **Narrow transformations** (filter, select, map) stay inside a stage.',
           '**Adaptive Query Execution** (on by default since Spark 3.2) re-optimises at stage boundaries using real statistics: it coalesces small shuffle partitions, switches to broadcast joins and splits skewed partitions.'),
        h3('Joins'),
        table(('Join strategy', 'When Spark uses it', 'Cost'),
              ('Broadcast hash join', 'One side is small (below `spark.sql.autoBroadcastJoinThreshold`, 10 MB by default, or chosen by AQE or a hint)', 'No shuffle of the large side; the small side is copied to every executor'),
              ('Sort-merge join', 'Default for two large inputs', 'Both sides shuffled and sorted by the key'),
              ('Shuffle hash join', 'One side much smaller per partition and hashing is preferred', 'Shuffle both, build a hash table per partition; memory-sensitive')),
        h3('Data skew and salting'),
        p('When a few keys hold most of the rows, their tasks run far longer than the others, and the stage waits for the slowest task. '
          'AQE can split skewed partitions in sort-merge joins; for aggregations or stubborn cases, **salt** the hot key: add a random '
          'suffix to spread it over N partitions, aggregate partially, then combine.'),
        py('''
            import random, zlib
            from collections import Counter
            random.seed(9)
            rows = ["merchant_big"] * 600_000 + [f"m{random.randrange(5000)}" for _ in range(400_000)]
            P = 200
            def busiest(keys):
                load = Counter(zlib.crc32(k.encode()) % P for k in keys)      # stands in for Spark's hash partitioner
                return max(load.values()), len(keys) / P
            worst, fair = busiest(rows)
            print(f"no salting: slowest task gets {worst:,} rows vs fair share {fair:,.0f} ({worst/fair:.0f}x)")
            SALTS = 64
            salted = [f"{k}#{random.randrange(SALTS)}" if k == "merchant_big" else k for k in rows]
            worst, fair = busiest(salted)
            print(f"salting the hot key {SALTS} ways: slowest task {worst:,} rows ({worst/fair:.1f}x the fair share)")
            # stage 2: combine the 64 partial sums of merchant_big into one row: a tiny second aggregation
        '''),
        h3('Sizing executors and clusters'),
        p('Sizing follows the workload, not a formula: how much data is read after pruning, how much is shuffled, whether joins broadcast, '
          'and the deadline. A reasonable starting point, then tuned with the Spark UI:'),
        py('''
            import math
            def plan(input_gb, shuffle_ratio, deadline_min, mb_per_core_s=20, cores_per_exec=5, node_cores=16, node_mem_gb=64):
                """Starting estimate only. mb_per_core_s: measured processing rate per core for this job (assumption here)."""
                work_core_s = input_gb * 1024 / mb_per_core_s * (1 + shuffle_ratio)
                cores = math.ceil(work_core_s / (deadline_min * 60) * 1.4)          # 40% headroom: skew, retries, stragglers
                execs = math.ceil(cores / cores_per_exec)
                execs_per_node = node_cores // cores_per_exec                        # leave a core for OS and daemons
                nodes = math.ceil(execs / execs_per_node)
                mem = (node_mem_gb - 4) / execs_per_node                             # leave memory for the OS
                heap = mem / 1.1                                                     # ~10% memory overhead off-heap
                shuffle_parts = max(200, math.ceil(input_gb * shuffle_ratio * 1024 / 128))   # ~128 MB per shuffle partition
                return cores, execs, nodes, round(heap, 1), shuffle_parts

            for gb, ratio, minutes in ((100, 0.5, 30), (1024, 0.6, 60), (5 * 1024, 0.6, 180), (10 * 1024, 0.8, 120)):
                c, e, n, heap, sp = plan(gb, ratio, minutes)
                print(f"{gb/1024:5.1f} TB in {minutes:3} min: {c:4} cores = {e:3} executors x 5 cores on {n:3} nodes, "
                      f"~{heap} GB heap each, ~{sp:,} shuffle partitions")
        ''', 'An estimate under stated assumptions (20 MB/s per core, 16-core 64 GB nodes); measure your job\'s real rate on a sample and adjust.'),
        warn('Spark cluster sizing must come from workload characteristics. Doubling executors does not halve runtime when a stage is '
             'skewed, the driver is the bottleneck, the source cannot be read faster, or shuffle saturates the network.'),
        h3('Memory, spill and garbage collection'),
        p('Executor memory is split into execution (shuffles, joins, sorts) and storage (cache), sharing a unified region. When execution '
          'needs more than it has, data **spills** to disk: correct but slow. Spill and long GC pauses usually mean partitions are too '
          'large (increase shuffle partitions or let AQE size them), a skewed key, or caching data that is not reused. Prefer more, '
          'smaller tasks over a few huge ones; avoid Python UDFs on hot paths (data crosses the JVM-Python boundary row by row).'),
        h3('Files, pruning and pushdown'),
        table(('Technique', 'What it does', 'Requirement'),
              ('Partition pruning', 'Skips whole directories that cannot match a filter', 'Filter on the partition column; partitions not too fine-grained'),
              ('Predicate pushdown', 'Pushes filters into the Parquet or ORC reader, skipping row groups by min/max statistics', 'Columnar files with statistics; filters on plain columns'),
              ('Dynamic partition pruning', 'Uses the filtered dimension side of a join to prune the fact table\'s partitions at runtime', 'Fact partitioned on the join key; Spark 3.0+'),
              ('Data skipping and clustering', 'File-level statistics plus clustering (Z-order, liquid clustering) so filters skip most files', 'Table format support (Delta, Iceberg)'),
              ('Compaction', 'Rewrites many small files into fewer large ones (Delta OPTIMIZE, Iceberg rewrite_data_files)', 'Scheduled maintenance or auto-compaction')),
        p('**Small files** hurt every engine: more files to list and open, more tasks, poor compression. Aim for files in the ~128 MB to '
          '1 GB range, coalesce or repartition before writing, and schedule compaction for streaming tables that write small batches.'),
        untested('''
            # broadcast the small dimension explicitly, salt-free; let AQE handle the rest
            orders = spark.read.table("silver.orders").where("order_date >= '2026-12-01'")   # partition pruning
            stores = spark.read.table("silver.stores")                                       # ~5 MB
            daily = (orders.join(F.broadcast(stores), "store_id")
                           .groupBy("order_date", "region").agg(F.sum("amount").alias("revenue")))
            daily.explain(mode="formatted")      # check for BroadcastHashJoin and PartitionFilters in the plan
        ''', 'PySpark', 'needs a Spark session with these tables; run explain() on your own cluster to confirm the plan.'),
        answer('I reason about a Spark job as stages separated by shuffles: minimise data read with partition pruning, pushdown and '
               'clustering, minimise shuffled data with broadcast joins and early aggregation, and keep tasks evenly sized by handling '
               'skew with AQE or salting. I size the cluster from measured throughput per core, the shuffle volume and the deadline, '
               'with headroom, and I fix small files with compaction.'),
        mistakes('Adding executors to a skewed job.', 'Collecting large results to the driver.', 'Partitioning by a high-cardinality column (one directory per customer).',
                 'Caching everything "for speed".', 'Python UDFs where built-in functions exist.'),
        followups(('A job got slower after the data doubled, but the cluster also doubled. Why might that be?', 'Shuffle volume grew faster than '
                   'the data (wider joins), a key became skewed, the number of shuffle partitions stayed fixed so partitions doubled in size and '
                   'spill started, or the output now writes many more small files.'),
                  ('How do you choose spark.sql.shuffle.partitions?', 'Aim for shuffle partitions of roughly 100–200 MB; with AQE, set a higher '
                   'starting value and let it coalesce.')),
        see(('spark', 'Apache Spark guide (internals, tuning, troubleshooting)'), ('sizing', 'Spark cluster sizing calculator'),
            ('dbx-adv', 'Databricks Advanced guide (performance)')),
        refs(('Spark: performance tuning and AQE', SPARK + 'sql-performance-tuning.html'), ('Spark: tuning guide', SPARK + 'tuning.html'),
             ('Delta Lake: optimizations', DELTA + 'optimizations-oss.html'), ('Iceberg: maintenance', ICEBERG + 'maintenance/')),
    )


def streaming():
    return chapter('sd-de-streaming', 'Streaming Architecture', 'Advanced',
        defs(('Event time', 'When the event happened (in the payload). Use it for correct business results.'),
             ('Processing time', 'When the engine sees the event. Easy but results change if processing is delayed or replayed.'),
             ('Tumbling window', 'Fixed, non-overlapping windows (every 5 minutes).'),
             ('Sliding (hopping) window', 'Fixed-size windows that overlap (10-minute windows every minute).'),
             ('Session window', 'Windows per key that close after a gap of inactivity.'),
             ('Watermark', 'The engine\'s estimate of event-time progress: "events older than max event time seen minus the allowed lateness are not expected". It decides when a window can be finalised and its state dropped.'),
             ('State store', 'Where the engine keeps per-key state (aggregates, deduplication keys, join buffers) between batches or events, backed by checkpoints.'),
             ('Checkpoint', 'Durable record of source positions and state, so a restarted query resumes without loss or double counting.')),
        h3('Windows and watermarks, simulated'),
        py('''
            from collections import defaultdict
            WINDOW, LATENESS = 60, 30                      # 1-minute tumbling windows; allow events up to 30 s behind the newest
            events = [("card-1", 5), ("card-1", 42), ("card-2", 61),
                      ("card-1", 58),                        # out of order, but within the allowed lateness: counted
                      ("card-1", 95), ("card-2", 130),
                      ("card-1", 20),                        # 110 s behind the newest event: too late
                      ("card-2", 185)]
            counts, final, dropped, newest = defaultdict(int), {}, [], 0

            for key, ts in events:
                window = ts // WINDOW * WINDOW
                if ts < newest - LATENESS or (key, window) in final:
                    dropped.append((key, ts)); continue
                counts[(key, window)] += 1
                newest = max(newest, ts)
                watermark = newest - LATENESS
                for (k, w), n in sorted(counts.items()):    # windows that end at or before the watermark are final
                    if w + WINDOW <= watermark and (k, w) not in final:
                        final[(k, w)] = n                   # emit the result and free the state

            print("final windows (key, start) -> count:", final)
            print("dropped as too late:", dropped)
            print("still open:", {k: n for k, n in counts.items() if k not in final})
        ''', 'A teaching model of one common policy. Engines differ: Spark may still accept some events older than the watermark until state is cleaned; Flink can route late events to a side output.'),
        warn('A watermark does not guarantee that every late event is accepted, nor that every event older than it is dropped. It is a '
             'threshold that bounds state and decides when results are final; events later than the allowed lateness may be dropped or '
             'handled separately, depending on the engine and configuration. If late data matters (finance), land everything in bronze '
             'and reconcile with a batch correction.'),
        h3('Spark Structured Streaming and Apache Flink'),
        table(('Aspect', 'Spark Structured Streaming', 'Apache Flink'),
              ('Processing model', 'Micro-batches by default (a continuous mode exists but is limited)', 'Record-at-a-time streaming'),
              ('Typical latency', 'Sub-second to seconds, depending on trigger and batch size', 'Milliseconds to sub-second'),
              ('State', 'State stores per operator (RocksDB provider available); checkpointed per micro-batch', 'Keyed state in heap or RocksDB backends; asynchronous distributed snapshots'),
              ('Event time and lateness', 'Watermarks with withWatermark; late events beyond it are not guaranteed to be processed', 'Watermarks, allowed lateness, side outputs for late data'),
              ('Exactly-once', 'With replayable sources and idempotent or transactional sinks (Delta)', 'Checkpoint barriers plus two-phase-commit sinks (Kafka transactions)'),
              ('Operations', 'Same engine and team skills as batch Spark; one code base for batch and streaming', 'Separate cluster and expertise; savepoints for upgrades'),
              ('Choose when', 'Lakehouse pipelines, seconds of latency are fine, team already runs Spark', 'Very low latency, complex event-time logic, large state, CEP')),
        h3('Exactly-once, end to end'),
        p('End-to-end exactly-once needs three things: a **replayable source** (Kafka offsets, Kinesis sequence numbers, files tracked by '
          'name), **checkpointed progress and state**, and an **idempotent or transactional sink**. Writing to Delta Lake from Structured '
          'Streaming is exactly-once because each micro-batch commit records the batch id. Writing to an external API or database needs '
          'idempotent writes keyed by event id, or `foreachBatch` with a MERGE keyed by the batch and record ids.'),
        h3('Stateful operations to design carefully'),
        table(('Operation', 'State grows with', 'Bound it by'),
              ('Windowed aggregation', 'Open windows × keys', 'Watermark'),
              ('Deduplication', 'Distinct event ids seen', 'Watermark on event time (dropDuplicatesWithinWatermark in Spark 3.5+), or a time-bounded key store'),
              ('Stream-stream join', 'Buffered rows of both sides', 'Watermarks on both sides plus a time-range join condition'),
              ('Arbitrary stateful processing', 'Whatever you store', 'Explicit timeouts and TTLs')),
        h3('Operations: lag, backpressure, recovery and backfill'),
        ul('**Consumer lag** in time is the key SLI: alert when the oldest unprocessed event is older than the freshness SLO.',
           '**Backpressure:** limit input per batch (`maxOffsetsPerTrigger`, `maxFilesPerTrigger`) so a backlog does not create giant batches; Flink propagates backpressure through its network buffers.',
           '**Recovery:** restarting from the checkpoint resumes exactly; a changed query may be incompatible with the old checkpoint (state schema), so plan upgrades: some changes need a new checkpoint and a replay.',
           '**Replay and backfill:** replay from the log if retention allows; otherwise backfill from bronze with a batch job writing the same idempotent way, then resume streaming from a known offset.'),
        arch('Streaming into a lakehouse: Kafka events land in bronze with exactly-once commits; silver deduplicates within a watermark; gold aggregates',
             ('', 'Producers ~> Kafka: keyed by entity ~> Streaming job: checkpointed ~> Bronze Delta table\n'
                  'Bronze Delta table ~> Silver job: parse, dedup within watermark ~> Silver table ~> Gold aggregates: windowed\n'
                  'Gold aggregates -> Dashboard / alerting')),
        answer('I compute on event time with watermarks sized from observed lateness, keep every raw event in bronze so very late data can '
               'be reconciled in batch, bound all state (windows, deduplication, joins) with watermarks or TTLs, and get end-to-end '
               'exactly-once from a replayable source, checkpoints and an idempotent or transactional sink. I pick Structured Streaming '
               'for lakehouse pipelines with seconds of latency and Flink for millisecond latency or complex event-time logic.'),
        mistakes('Aggregating on processing time for business metrics.', 'Deduplication without a watermark (state grows forever).',
                 'Changing a stateful query and reusing the old checkpoint without checking compatibility.', 'Assuming a watermark means no data is ever lost.'),
        followups(('Your watermark is 10 minutes but 2% of events arrive hours late from mobile devices. What do you do?', 'Keep the streaming '
                   'result for freshness, land all events in bronze, and run a periodic batch job that recomputes affected windows from '
                   'bronze and MERGEs corrections into gold; expose both the provisional and the final figure if needed.'),
                  ('How do you join a stream with a slowly changing dimension?', 'A stream-static join against the latest dimension snapshot '
                   '(refreshed each micro-batch in Spark), or a temporal join on versioned dimension rows in Flink when you need the version valid at event time.')),
        see(('stream-arch', 'Streaming Architecture guide'), ('stream-trouble', 'Streaming Troubleshooting guide'), ('kafka', 'Streaming: Kafka and Kinesis guide'),
            ('dsa-internals', 'DSA Platform Internals track (watermarks and state in code)')),
        refs(('Spark Structured Streaming programming guide', SPARK + 'structured-streaming-programming-guide.html'),
             ('Apache Flink: timely stream processing', 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/'),
             ('Akidau et al. 2015: The Dataflow Model', 'https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/'),
             ('Carbone et al. 2015: Lightweight Asynchronous Snapshots for Distributed Dataflows', 'https://arxiv.org/abs/1506.08603')),
    )


def lakehouse():
    return chapter('sd-de-lakehouse', 'Data Storage and Lakehouse Internals', 'Expert',
        table(('File format', 'Layout', 'Best for'),
              ('Parquet', 'Columnar, row groups with column chunks and statistics', 'Analytics; the default under Delta, Iceberg and Hudi'),
              ('ORC', 'Columnar with stripes, indexes and statistics', 'Hive-centric ecosystems'),
              ('Avro', 'Row-oriented with an embedded schema', 'Streaming messages, CDC events, schema evolution in transit')),
        h3('How table formats add transactions to object storage'),
        p('All three formats keep **metadata that lists exactly which data files make up each table version**. A writer creates new data '
          'files, then commits by atomically adding a new metadata entry. Readers read a consistent snapshot by following the metadata, '
          'never by listing directories. Concurrent writers use **optimistic concurrency**: each tries to commit, and if another commit '
          'landed first, it checks whether the two conflict (touched the same files or partitions); if not, it retries on top; if so, it fails.'),
        py('''
            class Table:
                """A toy transaction log: version n lists the files of the table; commits are optimistic."""
                def __init__(self):
                    self.log = [{"files": set(), "op": "create"}]
                def snapshot(self, v=None):
                    return self.log[-1 if v is None else v]["files"]
                def commit(self, read_version, removes, adds, op):
                    for v in range(read_version + 1, len(self.log)):        # commits that landed since we read
                        if self.log[v]["removed"] & removes:
                            raise RuntimeError(f"{op}: conflict with version {v} ({self.log[v]['op']}), retry from the new version")
                    files = (self.snapshot() - removes) | adds
                    self.log.append({"files": files, "removed": removes, "op": op})
                    return len(self.log) - 1

            t = Table()
            t.log[0]["removed"] = set()
            v1 = t.commit(0, set(), {"a.parquet", "b.parquet"}, "insert")
            # two writers start from version 1
            v2 = t.commit(1, {"a.parquet"}, {"a2.parquet"}, "update rows in a")          # rewrites file a
            v3 = t.commit(1, set(), {"c.parquet"}, "append")                             # touches nothing removed: no conflict
            try:
                t.commit(1, {"a.parquet"}, {"a3.parquet"}, "delete rows in a")          # also rewrites a: conflict
            except RuntimeError as e:
                print(e)
            print("current files:", sorted(t.snapshot()))
            print("time travel to version 1:", sorted(t.snapshot(1)))
        '''),
        h3('Delta Lake, Apache Iceberg and Apache Hudi'),
        table(('Aspect', 'Delta Lake', 'Apache Iceberg', 'Apache Hudi'),
              ('Metadata', '`_delta_log`: ordered JSON commit files plus periodic Parquet checkpoints', 'Tree: table metadata file → manifest list (per snapshot) → manifests → data files; a catalogue points at the current metadata file', 'Timeline of instants (commits, compactions, cleans) in `.hoodie`, plus a metadata table'),
              ('Row-level changes', 'Copy-on-write rewrites; deletion vectors mark deleted rows without rewriting files', 'Copy-on-write, or merge-on-read with delete files (position and equality deletes; deletion vectors in format v3)', 'Copy-on-Write or Merge-on-Read tables; record keys with indexes for fast upserts'),
              ('Partitioning', 'Explicit partition columns; liquid clustering as an alternative', 'Hidden partitioning by transforms (days(ts), bucket(16, id)); partition evolution without rewriting data', 'Explicit partition paths'),
              ('Layout optimisation', 'OPTIMIZE with Z-ORDER, or liquid clustering', 'rewrite_data_files with sort or z-order strategies', 'Clustering service'),
              ('Incremental reads', 'Change Data Feed (row-level changes between versions)', 'Incremental scans between snapshots; changelog views', 'Incremental queries are a core feature'),
              ('Maintenance', 'VACUUM removes unreferenced files older than the retention (7 days by default)', 'expire_snapshots, remove_orphan_files, rewrite_manifests', 'Cleaning, compaction (for MoR), archival'),
              ('Strong fit', 'Databricks and Spark-centric lakehouses', 'Multi-engine platforms (Spark, Trino, Flink, Snowflake, Athena) with a shared catalogue', 'Upsert-heavy CDC and incremental pipelines')),
        p('Feature availability depends on the format version, the engine and its version (for example, deletion vectors and liquid '
          'clustering need recent Delta and Databricks Runtime versions; Iceberg v3 features need engines that support v3). Check the '
          'documentation for the exact versions you run before relying on a feature.'),
        h3('Operating a lakehouse table'),
        table(('Task', 'Why', 'Delta', 'Iceberg'),
              ('Compaction', 'Small files from streaming and frequent writes', 'OPTIMIZE (and auto compaction on Databricks)', 'rewrite_data_files'),
              ('Clustering', 'Data skipping for common filters', 'ZORDER BY or CLUSTER BY (liquid)', 'Sort order, rewrite with sort or z-order'),
              ('Remove old files', 'Storage cost; deleted data must eventually be physically removed (privacy requests)', 'VACUUM', 'expire_snapshots + remove_orphan_files'),
              ('Statistics', 'Query planning and skipping', 'Collected on write for the first columns (configurable)', 'Column metrics in manifests'),
              ('Schema enforcement and evolution', 'Reject bad writes; add columns safely', 'Enforced by default; mergeSchema or ALTER TABLE', 'Schema evolution by column id (rename safe)')),
        warn('Time travel is limited by retention: once old files are vacuumed or snapshots expired, earlier versions cannot be read. Set '
             'retention from your recovery and audit needs, and remember that a deletion request is fulfilled only after physical cleanup.',
             'Time travel limits'),
        answer('Table formats add a metadata layer that lists the files of each version, giving atomic commits, snapshot isolation and time '
               'travel on object storage, with optimistic concurrency between writers. I choose Delta for Databricks-centric platforms, '
               'Iceberg when several engines share tables through a catalogue, and Hudi for upsert-heavy incremental pipelines, and I '
               'schedule compaction, clustering and retention cleanup as part of the design.'),
        followups(('Two jobs MERGE into the same Delta table and one keeps failing with a concurrent modification error. What do you do?',
                   'Make them touch disjoint files: partition or cluster so each job\'s MERGE condition includes the partition it owns; or '
                   'serialise the writers through the orchestrator; or combine them into one MERGE.'),
                  ('Why does Iceberg\'s hidden partitioning help?', 'Queries filter on the natural column (event timestamp) and Iceberg maps it to '
                   'partitions through the transform, so users cannot forget the partition filter, and the partition scheme can change later.')),
        see(('delta', 'Delta Lake guide'), ('iceberg', 'Apache Iceberg guide'), ('hudi', 'Apache Hudi guide'), ('dbx-adv', 'Databricks Advanced guide (Delta internals)')),
        refs(('Delta Lake: transaction log protocol', 'https://github.com/delta-io/delta/blob/master/PROTOCOL.md'), ('Delta Lake: concurrency control', DELTA + 'concurrency-control.html'),
             ('Apache Iceberg: table spec', 'https://iceberg.apache.org/spec/'), ('Apache Iceberg: partitioning', ICEBERG + 'partitioning/'),
             ('Apache Hudi: table types', 'https://hudi.apache.org/docs/table_types'), ('Apache Parquet documentation', 'https://parquet.apache.org/docs/')),
    )


def chapters():
    from sysdesign import data_eng_b, data_eng_cases
    return [platform(), ingestion(), processing(), streaming(), lakehouse()] + data_eng_b.chapters() + data_eng_cases.chapters()
