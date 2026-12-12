"""Brief section 11: six end-to-end projects. Code lives in tools/streaming_code/project_* and capacity/."""
import importlib.util
import os

from ui import *
from ui import CODE_DIR
from sec_compare_a import KAF, KIN, PYF, V, link


def _plan():
    spec = importlib.util.spec_from_file_location('capacity_plan', os.path.join(CODE_DIR, 'capacity', 'plan.py'))
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules['capacity_plan'] = mod                        # dataclasses look their module up
    spec.loader.exec_module(mod)
    return mod


PLAN = _plan()


def src(rel):
    with open(os.path.join(CODE_DIR, *rel.split('/')), encoding='utf-8') as f:
        return f.read()


def head(project, name):
    sid = f'{project}-' + name.lower().split(' ')[0].strip(',')
    return (f'<h3 id="{sid}" style="font-size: 19px; margin: 32px 0 10px; scroll-margin-top: 80px;">{name}</h3>')


def flow(title, desc, caption, nodes, below=()):
    """A left-to-right pipeline. nodes: (label, sub, tone); below: (from index, label, sub) drawn under a node."""
    n, gap = len(nodes), 28
    w = (940 - 20 - gap * (n - 1)) / n
    t = []
    for i, (label, sub, tone) in enumerate(nodes):
        x = 10 + i * (w + gap)
        fill = {'store': '#fbe6d4', 'proc': '#f6d9c4', '': CARD}[tone]
        t.append(box(round(x), 30, round(w), 64, label, sub, fill=fill, size=13 if n < 7 else 12))
        if i:
            t.append(arrow(round(x - gap), 62, round(x - 2), 62))
    for i, label, sub in below:
        x = 10 + i * (w + gap)
        t.append(box(round(x), 140, round(w), 58, label, sub, size=12))
        t.append(arrow(round(x + w / 2), 94, round(x + w / 2), 138, dash=True))
    return figure(svg(940, 215 if below else 115, title, desc, ''.join(t)), caption)


def cost_table(rows, note_text):
    total = sum(v for _, v, _ in rows)
    body = [[a, f'{v:,.0f}', c] for a, v, c in rows] + [['<strong>Total</strong>', f'<strong>{total:,.0f}</strong>', 'Before tax, discounts, support and data transfer']]
    return table(['Item', 'USD a month', 'How it was calculated'], body) + note(note_text)


PRICES = (f'AWS public list prices for Asia Pacific (Mumbai), ap-south-1, read on {V}. The volumes are assumptions, and the sizes come from '
          'the planner in <a href="#capacity-planner">capacity planning</a>. Cross-zone client traffic, KMS requests, CloudWatch and people are not included.')


# ------------------------------------------------------------------ project 1

def bank_section():
    pre = 'bank'
    r = PLAN.plan(eps=2_000)
    run, output = recorded('project_bank', 'run_local.py')
    b = [p('A bank wants account activity in its reporting application within a minute, and a history that auditors can trust. '
           'The pipeline keeps a raw copy, cleans each transaction once, and publishes daily totals per account.'),
         flow('Project 1: banking pipeline', 'Applications write to Kafka; Spark writes Bronze, Silver and Gold Delta tables and then MongoDB, which serves reports.',
              'Bronze is the recovery point. Rejected records go to quarantine with a reason, and never disappear.',
              [('Bank apps', 'Avro or JSON', ''), ('Kafka', 'bank.txn.v1', 'store'), ('PySpark', 'foreachBatch', 'proc'),
               ('Silver', 'one row per txn', 'store'), ('Gold', 'daily totals', 'store'), ('MongoDB', 'upsert by _id', 'store'), ('Reports', 'API', '')],
              below=[(1, 'Schema Registry', 'BACKWARD'), (2, 'Bronze', 'raw copy'), (3, 'Quarantine', 'with reason')]),
         head(pre, 'Business requirements'),
         ul(['Show approved debits and credits per account and day within 60 seconds of the transaction.',
             'Never lose a transaction and never count one twice, even when an application retries.',
             'Include transactions that arrive hours late, and correct the totals they change.',
             'Prove every day that what was received equals what was stored or rejected.']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [
             ['Volume', '2,000 events/s on average, 3 times that at peak, about 1 KB each'],
             ['Freshness', '95% of transactions visible in under 60 seconds'],
             ['Recovery', 'No data loss for a lost broker or zone; processing back within 15 minutes'],
             ['Retention', 'Kafka 7 days; Bronze 7 years, in line with the bank\'s own policy'],
             ['Security', 'Encryption in transit and at rest; account data readable only by named roles']]),
         head(pre, 'Technology selection'),
         table(['Decision', 'Choice', 'Why'], [
             ['Partition key', '<code>account_id</code>', 'Keeps one account in order. <code>transaction_id</code> spreads load perfectly but loses order; <code>customer_id</code> is skewed by corporate customers.'],
             ['Partitions', '12', f'The planner needs {r["partitions"]} for throughput. Twelve allows growth and up to 12 parallel Spark tasks, without adding partitions and moving keys later.'],
             ['Durability', 'RF 3, <code>min.insync.<wbr>replicas=2</code>, <code>acks=all</code>', 'One broker can fail without losing an acknowledged write or stopping producers.'],
             ['Schema', 'Registry with BACKWARD', 'New optional fields are allowed; a removed required field is refused at the producer.'],
             ['Engine', 'PySpark', 'A 60-second target, heavy MERGE work and an existing Spark team.'],
             ['Serving', 'MongoDB', 'The application reads one document per account and day. Delta is not built for thousands of small lookups.']]),
         head(pre, 'Configuration'),
         code('''kafka-topics.sh --bootstrap-server "$BOOTSTRAP" --command-config client.properties --create \\
  --topic bank.txn.v1 --partitions 12 --replication-factor 3 \\
  --config min.insync.replicas=2 --config retention.ms=604800000 --config compression.type=producer

# Producer settings (librdkafka names)
enable.idempotence=true            # implies acks=all and safe retries
compression.type=zstd
linger.ms=20
delivery.timeout.ms=120000

# Schema Registry: compatibility for the topic's value schema
curl -X PUT "$REGISTRY/config/bank.txn.v1-value" -H "Content-Type: application/json" \\
  -d '{"compatibility": "BACKWARD"}' ''', 'illustrative', 'bash', 'topic and producer settings'),
         head(pre, 'Implementation'),
         p('The processing functions take a DataFrame with the Kafka source\'s columns. The same module runs in production and in the local test.'),
         code(src('project_bank/bank_pipeline.py'), 'local', 'python', 'bank_pipeline.py'),
         callout('Three decisions worth copying', ul([
             '<strong>Gold is recomputed, not incremented.</strong> The batch finds which account-days it touched and reads them again from Silver. A late or repeated transaction cannot add its amount twice.',
             '<strong>The same batch gives the same writes.</strong> Bronze and quarantine use <code>txnAppId</code> and <code>txnVersion</code>. Silver and Gold use MERGE keys. MongoDB replaces by <code>_id</code>.',
             '<strong>Currency is part of the Gold key.</strong> Adding rupees to dollars is a correct sum and a wrong answer.']), 'key'),
         p('The production entry point adds the Kafka source and the real MongoDB writer. The Avro version replaces <code>from_json</code> with the '
           'registry-aware decoder of your platform.'),
         code('''import os

from pyspark.sql import SparkSession, functions as F

from bank_pipeline import create_tables, make_processor

ROOT = 's3://bank-lake'
PATHS = {k: f'{ROOT}/{k}/transactions' for k in ('bronze', 'silver', 'quarantine', 'gold')}


def write_documents(daily):
    """Replace one document per account, day and currency. Repeating the batch changes nothing."""
    key = F.concat_ws('|', 'account_id', F.col('event_date').cast('string'), 'currency')
    (daily.withColumn('_id', key).withColumn('event_date', F.col('event_date').cast('string'))
     .write.format('mongodb').mode('append')
     .option('connection.uri', os.environ['MONGODB_URI'])
     .option('database', 'reporting').option('collection', 'account_day')
     .option('operationType', 'replace').option('idFieldList', '_id').option('upsertDocument', 'true')
     .save())


spark = SparkSession.builder.appName('bank-txn').getOrCreate()
create_tables(spark, PATHS)
kafka = (spark.readStream.format('kafka')
         .option('kafka.bootstrap.servers', os.environ['KAFKA_BOOTSTRAP'])
         .option('kafka.security.protocol', 'SASL_SSL')          # plus the mechanism of your cluster
         .option('subscribe', 'bank.txn.v1')
         .option('startingOffsets', 'earliest')                  # used only when there is no checkpoint
         .option('failOnDataLoss', 'true')
         .option('maxOffsetsPerTrigger', 300_000)                # 30 s of work at the peak, with headroom
         .load()
         .selectExpr('topic', 'partition', 'offset', 'timestamp AS kafka_ts',
                     'CAST(key AS STRING) AS key', 'CAST(value AS STRING) AS value'))
(kafka.writeStream.queryName('bank-txn').foreachBatch(make_processor(spark, PATHS, write_documents))
 .option('checkpointLocation', f'{ROOT}/checkpoints/bank-txn-v1')
 .trigger(processingTime='30 seconds').start().awaitTermination())''', 'static', 'python', 'job.py'),
         head(pre, 'Sample data'),
         p('Two micro-batches: a producer duplicate, a cut-off message, a negative amount, a declined payment, a transaction that is 30 minutes late for the previous day, and one in another currency.'),
         code(run, 'local', 'python', 'run_local.py'),
         head(pre, 'Expected output'),
         out(output, 'Recorded output'),
         p('Batch 1 wrote all its Delta tables and then failed at MongoDB. The restarted process ran batch 1 again: no Delta row count changed, and the missing document appeared. '
           'T7 arrived after midnight and still corrected the total of 1 December.'),
         head(pre, 'Security'),
         ul(['Separate Kafka principals: applications may only write <code>bank.txn.v1</code>; the Spark job may only read it and its group.',
             'Secrets come from the platform\'s secret store as environment variables or a config provider. None are in code.',
             'Customer-managed KMS keys for the lake and checkpoints. The checkpoint and quarantine hold real account data too.',
             'Mask or tokenise account numbers in Silver views for analysts. Only the fraud and audit roles read Bronze.']),
         head(pre, 'Performance tuning'),
         ul(['Partition Silver by <code>event_date</code> and put the date in the MERGE condition, so a batch reads a few days and not the table.',
             'Cap the batch with <code>maxOffsetsPerTrigger</code>. Its time must stay under the trigger interval at peak.',
             'Schedule OPTIMIZE for closed days. Small files are the usual reason that MERGE becomes slower month by month.',
             'Size the MongoDB writers by connections, not by Spark cores. Reduce partitions before the write if the cluster queues.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['Executor or driver lost', 'The batch runs again from the checkpoint.', 'None needed: every write is idempotent.'],
             ['MongoDB unavailable', 'The query fails after Delta. Kafka keeps the backlog.', 'Restart. For long outages, move the MongoDB write to its own query that reads Gold\'s change feed, so Delta is not blocked.'],
             ['Checkpoint lost', 'A new query would read from its starting offsets.', 'Start at the highest offset per partition in Bronze, plus one. The query is in <a href="Streaming%20Troubleshooting%20Reference.html#spark-checkpoint-lost">the checkpoint scenario</a>.'],
             ['Wrong logic in Silver', 'Silver and Gold are wrong; Bronze is not.', 'Fix the code, rebuild Silver and Gold from Bronze beside the live tables, compare, then switch.'],
             ['A transaction id is resent with another date', 'The MERGE key includes the date, so it would be a second row.', 'Reject it: the producer contract says the event time of an id never changes. Report ids that appear with two dates.']]),
         head(pre, 'Monitoring'),
         ul(['Consumer lag as time, not only records: alert if the newest Silver row is over 5 minutes old in business hours.',
             'Quarantine rate per reason. A jump usually means a producer release.',
             'Batch duration against the trigger interval, from <code>StreamingQueryListener</code>.',
             'The reconciliation result every hour. It is the alert that matters most to the business.']),
         head(pre, 'Alternative architecture'),
         p('Flink to MongoDB gives seconds instead of a minute, at the price of a second engine. A warehouse with streaming ingestion can replace Spark and MongoDB if reports can wait a little longer '
           'and the application can query the warehouse. For a small bank, a database read replica may be all that is needed.'),
         head(pre, 'Cost considerations'),
         cost_table([('MSK Express', r['cost_express'], f'{r["brokers"]} x {r["broker_size"]}, 7 days of compressed data'),
                     ('Spark on EMR Serverless', r['cost_spark'], f'{r["executors"]} executors and a driver, 4 vCPU and 16 GB each, all month'),
                     ('S3', r['cost_s3'], f'{r["lake_tb"]:.1f} TB of Parquet (90 days of one layer)')], PRICES + ' MongoDB is not included: its price depends on the deployment you choose.')]
    b.append(refs([('Delta Lake: idempotent writes in foreachBatch', 'https://docs.delta.io/latest/delta-streaming.html'),
                   ('Spark and Kafka integration', 'https://spark.apache.org/docs/latest/streaming/structured-streaming-kafka-integration.html'),
                   ('MongoDB Spark Connector: write options', 'https://www.mongodb.com/docs/spark-connector/current/batch-mode/batch-write-config/')], V))
    return ('project-bank', 'Project 1: Real-Time Banking Transaction Platform', b)


# ------------------------------------------------------------------ project 2

def fraud_section():
    pre = 'fraud'
    r = PLAN.plan(eps=3_000)
    run, output = recorded('project_fraud', 'run_local.py')
    _, plan_out = recorded('project_fraud', 'check_plan.py')
    app, _ = run_tested('project_fraud', 'alert_app.py')
    b = [p('Card payments must be checked against the customer\'s recent behaviour while the customer is still at the till. This project turns a transaction topic into an alert topic with PyFlink, '
           'and then delivers each alert once.'),
         flow('Project 2: fraud detection', 'A producer writes to Kafka, PyFlink deduplicates and applies three rules, then writes alerts to Kafka for an alerting application.',
              'The rules run in event time, so a delayed transaction is compared with the moment it happened.',
              [('Card systems', 'producer', ''), ('Kafka', 'bank.card.txn.v1', 'store'), ('PyFlink', 'rules and state', 'proc'),
               ('Kafka', 'fraud.alerts.v1', 'store'), ('Alerting app', 'read_committed', 'proc'), ('Case tool', 'SMS, queue', '')],
              below=[(2, 'RocksDB + S3', 'checkpoints'), (3, 'Dead letters', 'bad records')]),
         head(pre, 'Business requirements'),
         ul(['Detect bursts: five payments, or 200,000 spent, within five minutes.',
             'Detect one card used in two countries within ten minutes.',
             'Detect a payment that is far above the customer\'s normal amount.',
             'Send one alert per incident. Investigators ignore a system that repeats itself.']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [
             ['Volume', '3,000 payments/s on average, 9,000 at peak'],
             ['Latency', 'Profile rules: about one checkpoint interval (10 s) with exactly-once output. Velocity: up to one minute more, because the window must close.'],
             ['State', 'Customer profile for 30 days; transaction ids for one hour'],
             ['Accuracy', 'No alert caused by a producer retry; no alert lost on failover']]),
         head(pre, 'Technology selection'),
         table(['Decision', 'Choice', 'Why'], [
             ['Engine', 'Flink', 'Per-customer state, timers and event time are its core. Spark can do it with about a second or more of extra delay.'],
             ['Keys', 'First <code>txn_id</code>, then <code>customer_id</code>', 'Deduplication and behaviour need different keys. Each key change is a network shuffle.'],
             ['Velocity window', '5 minutes, sliding by 1 minute', 'A tumbling window misses a burst that crosses its border.'],
             ['Aggregation', '<code>AggregateFunction</code>', 'Two numbers per window, instead of every payment in five overlapping windows.'],
             ['State backend', 'RocksDB, incremental', 'Millions of profiles do not fit safely on the heap.'],
             ['Rules', 'Code first', 'Move thresholds to broadcast state when analysts must change them without a deployment.']]),
         head(pre, 'Implementation'),
         code(src('project_fraud/fraud_rules.py'), 'local-flink', 'python', 'fraud_rules.py'),
         code(src('project_fraud/fraud_job.py'), 'plan', 'python', 'fraud_job.py'),
         out(plan_out, 'Execution plan built with the real Kafka connector'),
         p('The alerting application reads only committed alerts and remembers their ids. <code>store</code> is any store with an atomic "add if absent", such as Redis or a unique index.'),
         code(app, 'tested', 'python', 'alert_app.py'),
         note('Two unit tests ran while building this page: a repeated alert is sent once, and a failed notification can be tried again. The Kafka loop in <code>main</code> needs a broker and was only compiled. '
              'If the process dies between <code>add</code> and <code>notify</code>, that alert is marked but not sent. A store with a "pending" state and a timeout closes that gap.'),
         head(pre, 'Sample data'),
         code(run, 'local-flink', 'python', 'run_local.py'),
         head(pre, 'Expected output'),
         out(output, 'Recorded output'),
         ul(['T4 was sent twice. It was counted once, so the velocity alert needed T9.',
             'The burst fell into several overlapping windows. The cooldown let one alert through.',
             'T8 happened <em>before</em> T7 but arrived after it. The rule compared event times and still saw the two countries.']),
         head(pre, 'Configuration'),
         code('''# config.yaml for a session or application cluster (Flink 1.20)
taskmanager.numberOfTaskSlots: 2
taskmanager.memory.process.size: 4g
taskmanager.memory.managed.fraction: 0.5        # RocksDB uses managed memory
state.backend.type: rocksdb
execution.checkpointing.incremental: true
execution.checkpointing.dir: s3://fraud-state/checkpoints
execution.checkpointing.savepoint-dir: s3://fraud-state/savepoints
execution.checkpointing.externalized-checkpoint-retention: RETAIN_ON_CANCELLATION
execution.checkpointing.timeout: 5min
restart-strategy.type: exponential-delay''', 'static', 'yaml', 'config.yaml'),
         head(pre, 'Security'),
         ul(['The job\'s principal may read one topic, write two, and use transactional ids that start with <code>fraud-alerts</code>.',
             'Alerts carry customer ids and reasons, not card numbers. The case tool looks up the rest.',
             'State and savepoints contain customer behaviour. Encrypt the bucket and restrict who can read it.']),
         head(pre, 'Performance tuning'),
         ul(['Parallelism up to the partition count for the source. Keyed operators may go higher, up to the maximum parallelism.',
             'A merchant that tests cards with one customer id makes a hot key. Filter known test accounts before the first <code>key_by</code>.',
             'Keep the watermark delay as small as the data allows. Twenty seconds here adds twenty seconds to every window result.',
             'Leave the Python bundle size at its default in production. The local run sets 1 only to make the demo readable.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['TaskManager lost', 'The job restarts from the last checkpoint. Uncommitted alerts are aborted and produced again.', 'Automatic.'],
             ['Checkpoints fail', 'With exactly-once output, no alert becomes visible.', 'Alert on checkpoint age. This is the price of transactional output.'],
             ['One partition is silent', 'Its watermark would hold back all windows.', '<code>with_idleness</code> takes it out after a minute.'],
             ['Outage longer than the transaction timeout', 'The broker aborts the open transaction and its alerts are lost to readers.', 'Keep <code>transaction.timeout.ms</code> above the longest expected downtime, and not above the broker\'s maximum of 15 minutes by default.'],
             ['New rule version', 'State must survive.', 'Stop with a savepoint, deploy, start from it. Every operator here has a <code>uid</code>.']]),
         head(pre, 'Alternative architecture'),
         p('Flink SQL with <code>MATCH_RECOGNIZE</code> expresses small-then-large patterns in a few lines. Spark with <code>applyInPandasWithState</code> suits a team that already runs Spark and can accept seconds. '
           'A synchronous decision that must block the payment needs a low-latency feature store and a scoring service. The stream then maintains the features.'),
         head(pre, 'Cost considerations'),
         cost_table([('MSK Express', r['cost_express'], f'{r["brokers"]} x {r["broker_size"]}'),
                     ('Managed Flink', r['cost_flink'], f'{r["kpus"]} KPUs for the load, 1 for orchestration, and running storage')],
                    PRICES + ' Managed Flink has its own checkpoint and state settings, so the configuration file above applies to clusters you run.')]
    b.append(refs([('Flink 1.20: windows', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/datastream/operators/windows/'),
                   ('Flink 1.20: state TTL', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/datastream/fault-tolerance/state/'),
                   ('Flink 1.20: Kafka connector', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/connectors/datastream/kafka/'),
                   ('Flink 1.20: configuration', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/deployment/config/')], V))
    return ('project-fraud', 'Project 2: Real-Time Fraud Detection with Flink', b)


# ------------------------------------------------------------------ project 3

def aws_section():
    pre = 'aws'
    r = PLAN.plan(eps=800)
    run, output = recorded('project_aws', 'run_local.py')
    _, plan_out = recorded('project_aws', 'check_plan.py')
    b = [p('An online retailer wants every order in its data lake a few minutes after checkout, already joined with the customer\'s tier and region. There is no platform team, so every component is managed.'),
         flow('Project 3: AWS-native analytics', 'Applications write to Kinesis, Managed Flink validates and enriches, Firehose converts to Parquet in S3, and Athena queries it through the Glue Catalog.',
              'Two delivery streams: one for good orders, one for rejected orders with a reason.',
              [('Web, mobile', 'PutRecords', ''), ('Kinesis', 'orders', 'store'), ('Managed Flink', 'SQL', 'proc'), ('Firehose', 'to Parquet', 'proc'),
               ('S3', 'region, dt', 'store'), ('Athena', 'SQL', '')],
              below=[(1, 'Kinesis', 'customer-profiles'), (3, 'Firehose', 'rejected orders'), (4, 'Glue Catalog', 'table schema')]),
         head(pre, 'Business requirements'),
         ul(['Orders queryable by region and day in under ten minutes.', 'Each order has the tier the customer had when ordering, not today\'s tier.',
             'Rejected orders are visible to support the same day.', 'Analysts use SQL and cannot run up an unlimited bill.']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [
             ['Volume', '800 orders and events/s on average, 2,400 at peak, 1 KB each'],
             ['Freshness', 'Under 10 minutes: up to 5 minutes of Firehose buffering plus processing'],
             ['Replay', '3 days in the stream; the raw lake for anything older'],
             ['Operations', 'One stack, deployed by pipeline, with three alarms']]),
         head(pre, 'Shard capacity planning'),
         p(f'Peak with headroom: 800 &times; 3 &times; 1.3 = 3,120 records/s and {r["design_mb"]:.1f} MB/s. A shard takes 1,000 records/s or 1 MiB/s, so the stream needs '
           'max(&lceil;3.12&rceil;, &lceil;2.98&rceil;) = <strong>4 shards</strong>. Flink is the only reader, and 4 shards give it 8 MB/s. '
           'The profile stream carries little traffic, so one shard is enough.'),
         head(pre, 'Technology selection'),
         table(['Decision', 'Choice', 'Why'], [
             ['Capacity mode', 'Provisioned, 4 shards', 'Traffic is predictable. On-demand is safer for a launch day; you can switch a stream between the modes.'],
             ['Enrichment', 'Event-time temporal join', 'Gives the profile that was valid when the order was placed. A lookup join would give today\'s.'],
             ['Writer', 'Firehose', 'Parquet conversion, partitions and retries without code.'],
             ['Partitions', '<code>region</code>, then <code>dt</code>', 'Both are common filters and have few values. <code>customer_id</code> would create millions of small files.'],
             ['Catalog', 'Partition projection', 'Athena calculates the partitions. No crawler runs and no partition is forgotten.']]),
         head(pre, 'Implementation'),
         code(src('project_aws/orders_sql.py'), 'local-flink-kinesis', 'python', 'orders_sql.py'),
         callout('The state setting that breaks enrichment after a day',
                 'One TTL applies to all state in a SQL job: the order ids used for deduplication and the customer profiles. With a TTL of 24 hours, a customer whose profile did not change yesterday would silently become '
                 '<code>unknown</code>. The profile producer therefore republishes every profile each night, inside the 36-hour TTL. The same snapshot also lets a new job start when the original change is no longer in the stream.', 'warn'),
         code(src('project_aws/main.py'), 'plan', 'python', 'main.py'),
         out(plan_out, 'Execution plan built with the real Kinesis and Firehose connectors'),
         head(pre, 'Sample data'),
         code(run, 'local-flink-kinesis', 'python', 'run_local.py'),
         head(pre, 'Expected output'),
         out(output, 'Recorded output'),
         p('O1 was sent twice and appears once. C-1 was silver for O1 and gold for O3, because the join used each order\'s own time. The unknown customer C-9 is kept, not dropped.'),
         head(pre, 'Configuration'),
         p('One CloudFormation stack: streams, bucket, catalog, both delivery streams, roles with only the actions they need, the Flink application, three alarms and an Athena workgroup with a scan limit.'),
         code(src('project_aws/stack.yaml'), 'lint', 'yaml', 'stack.yaml'),
         code('''SELECT region, tier, count(*) AS orders, sum(amount) AS revenue
FROM retail.orders_enriched
WHERE dt = '2026-12-01' AND region IN ('east', 'west')          -- reads two partitions
GROUP BY region, tier
ORDER BY revenue DESC;

-- A producer retry or a Flink restart can repeat an order: count distinct ids when a number must be exact
SELECT count(*) - count(DISTINCT order_id) AS duplicates
FROM retail.orders_enriched WHERE dt = '2026-12-01';''', 'illustrative', 'sql', 'Athena'),
         head(pre, 'Data quality'),
         ul(['Rules run in SQL before enrichment. A rejected order keeps its id and the reason.',
             'JSON that cannot be parsed is skipped by the connector (<code>json.ignore-parse-errors</code>), so it never reaches the rules. Compare incoming records with written rows to notice it.',
             'A daily Athena query checks duplicates, <code>unknown</code> tiers and the row count against the order system.']),
         head(pre, 'Security'),
         ul(['Three roles: producers may put to one stream; Flink may read two streams and write to two delivery streams; Firehose may write to one bucket and read one table.',
             'KMS encryption for streams and bucket, and all public access blocked.', 'The external id in the Firehose trust policy stops another account from using the role.',
             'Add VPC endpoints if producers run in private subnets.']),
         head(pre, 'Performance tuning'),
         ul(['Firehose writes Parquet files of useful size only if the buffer fills. With few orders per region, accept the 5 minutes or drop <code>region</code> from the prefix.',
             'Flink source parallelism above the shard count adds nothing.', 'In Athena, always filter on <code>dt</code>. Compact older days with a weekly CTAS or use Iceberg tables.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['Bad deployment', 'The application starts from its latest snapshot, or fails.', 'Roll back the application version and restore the snapshot taken before the update.'],
             ['Profile stream is silent', 'The temporal join waits for its watermark.', 'The source idle timeout of 60 s releases it.'],
             ['Glue schema does not match', 'Firehose writes the records to the <code>errors/</code> prefix.', 'Fix the table, then load the error files again with a small job.'],
             ['Firehose quota too low', 'In Mumbai the default Direct PUT quota is 1 MiB/s per stream; the design rate is 3 MB/s. Flink retries, then falls behind.', 'Request an increase before launch, and alert on <code>ThrottledRecords</code>.'],
             ['Producer throttled', 'Records wait in the application, then are lost if its buffer fills.', 'The alarm fires. Split shards and retry only the failed records.'],
             ['Flink down for over 3 days', 'The stream has expired orders.', 'Longer retention is cheap insurance. Reload from the order database.']]),
         head(pre, 'Alternative architecture'),
         p('Without enrichment, remove Flink: Firehose can read the stream directly and partition the data. If minutes of delay are fine and the team knows Spark, Glue Streaming can write Iceberg tables and remove Firehose. '
           'If other teams need the same events through Kafka clients, use MSK in place of Kinesis.'),
         head(pre, 'Cost considerations'),
         cost_table([('Kinesis Data Streams', 5 * 0.0175 * 730 + 5 * 0.0238 * 730 + 800 * 86_400 * 30.4 / 1e6 * 0.0185, '5 shards, retention above 24 h, one payload unit per 1 KB record'),
                     ('Managed Flink', 5 * 0.128 * 730 + 4 * 50 * 0.114, '4 KPUs and 1 for orchestration'),
                     ('Firehose', 800 * 86_400 * 30.4 * 5_120 / 1e9 * (0.034 + 0.021 + 0.029), 'Each 1 KB record billed as 5 KB; delivery, conversion and partitioning'),
                     ('S3', r['cost_s3'], '90 days of Parquet')], PRICES),
         callout('Where this design wastes money, and the fix', 'The largest line is Firehose, because the 5 KB step bills a 1 KB record five times over. If Flink writes Parquet to S3 directly with its filesystem connector, that line disappears. '
                 'In exchange you manage file sizes and the commit at each checkpoint. At this volume many teams accept the cost; at ten times the volume they should not.', 'key')]
    b.append(refs([('CloudFormation: Firehose delivery stream', 'https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-kinesisfirehose-deliverystream.html'),
                   ('Firehose dynamic partitioning', 'https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html'),
                   ('Flink SQL: temporal joins', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/sql/queries/joins/'),
                   ('Athena partition projection', 'https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html')], V))
    return ('project-aws', 'Project 3: AWS-Native Real-Time Analytics Platform', b)


# ------------------------------------------------------------------ project 4

def cdc_section():
    pre = 'cdc'
    r = PLAN.plan(eps=500)
    _, live_out = recorded('spark_kafka', 'cdc_delta.py')
    reb, reb_out = recorded('project_cdc', 'rebuild_and_serve.py')
    b = [p('The core banking database must feed the lake and a customer service application without extra load on it. Debezium reads the write-ahead log, Kafka keeps the changes, and Spark maintains the current state and the full history.'),
         flow('Project 4: CDC platform', 'PostgreSQL changes flow through Debezium and Kafka to PySpark, which maintains Bronze, SCD1 and SCD2 Delta tables and a serving store.',
              'Every step carries the log sequence number (LSN). It decides which change is newer, from the first table to the last.',
              [('PostgreSQL', 'WAL', ''), ('Debezium', 'Kafka Connect', 'proc'), ('Kafka', 'key = primary key', 'store'), ('PySpark', 'MERGE by LSN', 'proc'),
               ('Delta', 'SCD1 and SCD2', 'store'), ('Serving', 'LSN-guarded', 'store')],
              below=[(0, 'Slot', 'holds the WAL'), (3, 'Bronze', 'all changes')]),
         head(pre, 'Business requirements'),
         ul(['Current account state in the service application within a minute.', 'The full history of each account, for audit and for "as it was on that day" reports.',
             'Deletes in the source must be visible as deletes, not as missing rows.', 'The source database must not notice.']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [
             ['Volume', '40 million rows in the first snapshot, then 500 changes/s on average'],
             ['Correctness', 'The lake equals the source after every reconciliation'],
             ['Schema', 'A new column appears without stopping the pipeline; a changed type stops it loudly'],
             ['Recovery', 'Any table can be rebuilt without reading the source again']]),
         head(pre, 'Technology selection'),
         table(['Decision', 'Choice', 'Why'], [
             ['Capture', 'Debezium on the WAL', 'Sees deletes and every intermediate change. Polling by <code>updated_at</code> sees neither.'],
             ['Message key', 'Primary key', 'All changes of a row stay in one partition, in order.'],
             ['Order', '<code>source.lsn</code>', 'Timestamps can be equal or move backwards. The LSN is the order of the log itself.'],
             ['Deletes', 'Soft delete with LSN', 'A late update must not bring a deleted row back.'],
             ['History', 'SCD2 from the same batch', 'One MERGE closes the old version and adds the new ones.']]),
         head(pre, 'Configuration'),
         code('''{
  "name": "corebank-accounts-v1",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "plugin.name": "pgoutput",
    "database.hostname": "corebank-replica-source.internal",
    "database.port": "5432",
    "database.dbname": "corebank",
    "database.user": "${env:PG_USER}",
    "database.password": "${env:PG_PASSWORD}",
    "topic.prefix": "corebank",
    "table.include.list": "public.accounts",
    "slot.name": "corebank_accounts_v1",
    "publication.autocreate.mode": "filtered",
    "snapshot.mode": "initial",
    "snapshot.fetch.size": "10240",
    "tombstones.on.delete": "true",
    "heartbeat.interval.ms": "10000",
    "decimal.handling.mode": "string",
    "key.converter": "org.apache.kafka.connect.json.JsonConverter",
    "key.converter.schemas.enable": "false",
    "value.converter": "org.apache.kafka.connect.json.JsonConverter",
    "value.converter.schemas.enable": "false"
  }
}''', 'static', 'json', 'Debezium connector'),
         note('<code>${env:…}</code> needs Kafka\'s <code>EnvVarConfigProvider</code> registered under the name <code>env</code> in the worker. The role, publication and replication settings on PostgreSQL are in '
              f'{link(KAF + "#kafka-cdc", "Change Data Capture with Debezium")}.'),
         head(pre, 'Snapshot, then changes'),
         ul(['<strong>Initial snapshot.</strong> With <code>snapshot.mode=initial</code>, Debezium reads the table in one consistent transaction and emits <code>op = r</code>. Changes made meanwhile wait in the replication slot.',
             '<strong>Watch the slot.</strong> PostgreSQL keeps all WAL from the slot\'s position. A long snapshot, or a stopped connector, can fill the database disk. Set <code>max_slot_wal_keep_size</code> and alert on slot lag.',
             '<strong>Incremental snapshots.</strong> For very large tables, or to add a table later, use a Debezium incremental snapshot. It reads in chunks between changes and can resume.',
             '<strong>Same code for both.</strong> The pipeline treats <code>r</code> like an insert. The LSN rule sorts out a row that was snapshotted and changed at the same time.']),
         head(pre, 'Implementation'),
         p(f'The streaming job, <code>cdc_delta.py</code>, writes Bronze, SCD Type 1 and SCD Type 2 with MERGE. Its full source, with a line-by-line explanation, is in {link(KAF + "#spark-kafka-cdc-delta", "Kafka to Delta Lake CDC pipeline")}. '
           'This is its recorded output, with inserts, updates, a delete, an out-of-order change, a redelivered record and a new column:'),
         out(live_out, 'Recorded output of cdc_delta.py'),
         p('A CDC platform needs three more jobs that tutorials usually leave out: rebuild a table from Bronze, compare it with the live one, and feed the serving store so that old data cannot overwrite new data.'),
         code(reb, 'local', 'python', 'rebuild_and_serve.py'),
         head(pre, 'Sample data'),
         p('Both scripts use the same nine change events and one tombstone: three snapshot rows, two updates to A-1, a new account A-4, a delete of A-3, a late change to A-1 with a lower LSN, a schema change on A-2, and a repeated record.'),
         head(pre, 'Expected output'),
         out(reb_out, 'Recorded output'),
         callout('Why the rebuilt history has one more row', 'The late change (LSN 109) reached the live job after LSN 112 was already stored. The live SCD2 logic skips changes that are older than what it has, so that version is missing from the history, '
                 'while the current state is still right. The rebuild sees all changes at once and puts it in its place. If your auditors need every version, run the rebuild regularly for keys that had late changes.', 'key'),
         head(pre, 'Reconciliation'),
         ul(['Compare row counts and a checksum of key and LSN columns with a replica of the source, at the same LSN or in a quiet period.',
             'Compare live and rebuilt tables with <code>exceptAll</code> in both directions, as the script does.',
             'Check offsets per partition in Bronze for gaps. A gap means data was lost before Spark saw it.']),
         head(pre, 'Security'),
         ul(['Debezium\'s database role may replicate and read only the published tables.', 'Use column exclusion or masking in the connector for data the lake must never hold.',
             'For erasure requests, remember all copies: topic, Bronze, history and serving. Short topic retention and a documented rewrite of Bronze make this possible.']),
         head(pre, 'Performance tuning'),
         ul(['Run the snapshot with a larger cluster and <code>maxOffsetsPerTrigger</code>, then size down.', 'Cluster SCD1 and SCD2 on the key. MERGE cost follows the number of files it must open.',
             'Reduce each batch to the last change per key before the SCD1 MERGE. It also prevents the multiple-match error.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['Connector stopped for hours', 'WAL grows on the primary.', 'Restart it. If the slot was dropped or invalidated, take a new snapshot; the LSN rule makes that safe.'],
             ['Database failover', 'On older PostgreSQL versions the slot does not exist on the new primary.', 'Use failover slots where your version supports them. Otherwise create the slot and take a new snapshot.'],
             ['Column type changed', '<code>evolve()</code> raises an error and the query stops.', 'Agree on the new type, add a new column, backfill, then switch readers.'],
             ['Bug in Silver logic', 'Wrong current state and history.', 'Rebuild beside the live tables, compare, then swap the view.'],
             ['Serving store restored from backup', 'It is hours behind.', 'Send the whole current table again. The LSN guard applies only newer rows.']]),
         head(pre, 'Alternative architecture'),
         p('AWS DMS writes changes to S3 or Kinesis without Kafka Connect and suits migrations. Zero-ETL integrations, where both ends support them, remove the pipeline and most of the control. '
           'If only other services need the events, an outbox table gives them business events in place of table rows.'),
         head(pre, 'Cost considerations'),
         cost_table([('MSK Express', r['cost_express'], f'{r["brokers"]} x {r["broker_size"]}'), ('Spark on EMR Serverless', r['cost_spark'], f'{r["executors"]} executors and a driver, all month'),
                     ('S3', r['cost_s3'], '90 days of one layer')], PRICES + ' Debezium needs Kafka Connect workers as well; price them on your platform.'),
         p('At 500 changes a second the cluster is mostly idle. Running the Spark job every 10 minutes with <code>availableNow</code> keeps the same code and checkpoint and removes most of the compute cost, if the business can wait.')]
    b.append(refs([('Debezium PostgreSQL connector', 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html'),
                   ('Debezium incremental snapshots', 'https://debezium.io/documentation/reference/stable/configuration/signalling.html'),
                   ('Delta Lake MERGE', 'https://docs.delta.io/latest/delta-update.html'),
                   ('PostgreSQL replication slots', 'https://www.postgresql.org/docs/current/warm-standby.html#STREAMING-REPLICATION-SLOTS')], V))
    return ('project-cdc', 'Project 4: Database CDC Streaming Platform', b)


# ------------------------------------------------------------------ project 5

def _fanout_figure():
    rows = [('Query 1', 'Delta', 'txnVersion'), ('Query 2', 'MongoDB', 'upsert by _id'), ('Query 3', 'OpenSearch', 'versioned'), ('Query 4', 'Kafka', 'clean topic')]
    t = [box(20, 143, 190, 70, 'Kafka', 'bank.txn.v1', fill='#fbe6d4')]
    for i, (q, sink, how) in enumerate(rows):
        y = 20 + i * 82
        t += [arrow(210, 178, 358, y + 31), box(360, y, 230, 62, q, 'own checkpoint and dead letters', fill='#f6d9c4', size=13),
              arrow(590, y + 31, 688, y + 31), box(690, y, 230, 62, sink, how, fill='#fbe6d4', size=13)]
    return figure(svg(940, 350, 'Project 5: fan-out', 'Four independent queries read the same Kafka topic, each with its own checkpoint, retries and dead-letter queue, and write to Delta, '
                      'MongoDB, OpenSearch and a Kafka topic.', ''.join(t)),
                  'Each destination has its own query, position and dead-letter queue. The topic is the only thing they share.')


def fanout_section():
    pre = 'fanout'
    r = PLAN.plan(eps=2_000)
    sim, output = run_tested('project_fanout', 'fanout.py')
    b = [p('One stream of clean transactions feeds four destinations: a lake table, a document store, a search index and another Kafka topic. The hard part is not writing to four places. It is what happens when one of them is down.'),
         _fanout_figure(),
         head(pre, 'Business requirements'),
         ul(['Analysts use Delta, the mobile app uses MongoDB, support staff search in OpenSearch, and other teams read the clean topic.',
             'An outage of the search index must not delay account balances.', 'Anyone must be able to ask: up to which moment do all four agree?']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [['Freshness', 'Topic 10 s, MongoDB and OpenSearch 30 s, Delta 2 min'], ['Isolation', 'A failed sink increases only its own lag'],
                                           ['Outage', 'Any sink may be down for 24 hours without data loss: topic retention is 7 days'], ['Replay', 'Each sink can be reloaded alone']]),
         head(pre, 'Technology selection'),
         table(['Pattern', 'Good', 'Bad'], [
             ['One query, one <code>foreachBatch</code>, four writes', 'One read of Kafka; one job; fine for two sinks that fail together.', 'The slowest sink sets the pace. One failure repeats all four writes.'],
             ['<strong>Independent query per sink</strong> (used here)', 'Isolation, separate triggers, separate releases and replay.', 'Kafka is read four times, and parsing is repeated.'],
             ['Clean topic first, then one consumer per sink', 'Cleaning happens once; new consumers are easy.', 'One more hop and one more topic to secure.'],
             ['Flink with several sinks', 'One job and low latency.', 'A blocked sink causes backpressure for the whole job.']]),
         note('With more than about four sinks, or expensive cleaning, the third pattern is usually the better one.'),
         head(pre, 'Implementation'),
         code(src('project_fanout/fanout_job.py'), 'static', 'python', 'fanout_job.py'),
         ul(['<strong>Delta:</strong> a repeated batch is skipped by <code>txnAppId</code> and <code>txnVersion</code>.',
             '<strong>MongoDB:</strong> replace by <code>_id</code>. The connector cannot compare versions, so during a replay a document can briefly hold an older value. Where that matters, use a guarded update from <code>foreachPartition</code>: '
             f'{link(KAF + "#spark-kafka-sinks", "the pattern is on the Kafka page")}.',
             '<strong>OpenSearch:</strong> external versioning refuses an older version. The connector may report such a refusal as an error, so test a replay before you depend on it.',
             '<strong>Kafka:</strong> Spark\'s Kafka sink is at-least-once. Readers of the clean topic must deduplicate by <code>transaction_id</code>.']),
         head(pre, 'Sample data'),
         p('This small model has no Kafka or Spark. It exists to make the failure behaviour visible, and its tests ran while building this page.'),
         code(sim, 'tested', 'python', 'fanout.py'),
         head(pre, 'Expected output'),
         out(output),
         head(pre, 'Consistency across destinations'),
         ul(['The four stores are <strong>eventually consistent</strong>. At any moment each has its own position. A distributed transaction over them is not available, and would remove the isolation.',
             'Publish the <strong>low watermark</strong>: the smallest offset, or event time, that all sinks have passed. Reports that combine stores must stop there.',
             'A sink with items in its DLQ has passed the offset but not stored the record. The low watermark is only true when the DLQs are empty, so show both numbers together.',
             'Every hour, compare ids and amounts per 10-minute bucket between Delta and each store. Delta is the reference.']),
         head(pre, 'Configuration'),
         table(['Setting', 'Delta', 'MongoDB', 'OpenSearch', 'Kafka'], [
             ['Trigger', '1 min', '10 s', '10 s', '5 s'], ['Retry', 'Job restart', 'Driver retry, then restart', 'Bulk retry with backoff, then restart', 'Producer retry'],
             ['Permanent errors', 'Rare', 'DLQ', 'DLQ: mapping conflicts', 'Too-large records'], ['Alert on lag over', '10 min', '2 min', '5 min', '1 min']]),
         head(pre, 'Security'),
         ul(['One identity per query. The search job cannot write to the lake.', 'Send each store only the columns it needs. The search index rarely needs full account numbers.',
             'The DLQs contain rejected business data. Give them the same protection and retention rules as the topic.']),
         head(pre, 'Performance tuning'),
         ul(['Limit connections to the slow stores with <code>coalesce</code> before the write.', 'Give each query its own <code>maxOffsetsPerTrigger</code>, so a recovering sink catches up without flooding the store.',
             'Four reads of Kafka are four times the broker egress. Include them in the broker sizing.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['One sink is down', 'Its query retries and then stops. The others continue.', 'Restart policy with increasing delay. The topic holds the data.'],
             ['One document is refused for ever', 'Without isolation it blocks its partition for ever.', 'Split the failed bulk, send the bad record to the DLQ, continue. Fix the mapping and replay the DLQ.'],
             ['Crash after the write, before the commit', 'The batch is written again.', 'Harmless by design, except for duplicates in the Kafka output.'],
             ['A store is restored from backup', 'It misses hours of data.', 'New checkpoint for that query only, starting before the backup time.'],
             ['The bad data reached all four', 'All are wrong.', 'Publish corrected events with a higher version, so every sink repairs itself in the same way.']]),
         head(pre, 'Alternative architecture'),
         p('Kafka Connect sink connectors replace the MongoDB and OpenSearch queries with configuration, and support a DLQ topic. Change Data Feed from the Delta table can feed the slower stores, '
           'which makes Delta the single source of truth but adds its latency.'),
         head(pre, 'Cost considerations'),
         cost_table([('MSK Express', r['cost_express'], f'{r["brokers"]} x {r["broker_size"]}; egress for 4 readers still fits'),
                     ('Spark, 4 small jobs', 4 * (2 * 4 * 0.055328 + 2 * 16 * 0.0060515) * 730, 'Each: 1 executor and a driver, 4 vCPU and 16 GB')],
                    PRICES + ' Isolation has a price: four small clusters cost more than one shared job. Run the less urgent queries on a schedule, or put queries on one shared cluster and accept a common failure domain.')]
    b.append(refs([('Structured Streaming: foreachBatch', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
                   ('MongoDB Spark Connector', 'https://www.mongodb.com/docs/spark-connector/current/'),
                   ('OpenSearch Hadoop and Spark client', 'https://github.com/opensearch-project/opensearch-hadoop'),
                   ('OpenSearch document versioning', 'https://docs.opensearch.org/latest/api-reference/document-apis/index-document/')], V))
    return ('project-fanout', 'Project 5: Multi-Destination Streaming Architecture', b)


# ------------------------------------------------------------------ project 6

def iot_section():
    pre = 'iot'
    a = PLAN.Assumptions(event_bytes=300, consumer_groups=1, events_per_firehose_record=1)
    r = PLAN.plan(eps=20_000, a=a)
    run, output = recorded('project_iot', 'run_local.py')
    _, plan_out = recorded('project_iot', 'check_plan.py')
    part, part_out = run_tested('project_iot', 'partitioning.py')
    agg_units = 20_000 * 86_400 * 30.4 / 80 / 1e6
    shards = r['shards_bytes']
    minutes = 200_000 * 60 * 24 * 30.4
    b = [p('A company monitors 200,000 cold-storage sensors. Each sends a reading every ten seconds over unreliable networks. Operations staff need to know within minutes when a unit warms up or goes silent.'),
         flow('Project 6: IoT platform', 'Sensors send through gateways to Kinesis; Flink computes windows, anomalies and device state; Firehose writes windows to S3, and device events go to a second stream for alerts.',
              'Raw readings also go to S3 through a second Firehose that reads the stream directly. That copy is the replay source.',
              [('Sensors', '200,000', ''), ('Gateways', 'aggregate', ''), ('Kinesis', 'iot-readings', 'store'), ('Flink', 'state per device', 'proc'), ('Firehose', 'windows', 'proc'), ('S3, Athena', 'analytics', 'store')],
              below=[(2, 'Firehose', 'raw readings'), (3, 'Kinesis', 'iot-device-events')]),
         head(pre, 'Business requirements'),
         ul(['An alert within two minutes when a temperature is far outside the unit\'s own pattern.', 'An alert when a device has been silent for two minutes.',
             'One-minute averages for dashboards, corrected when delayed readings arrive.', 'Raw readings for one year, for the food-safety auditor.']),
         head(pre, 'Non-functional requirements'),
         table(['Requirement', 'Target'], [['Volume', '20,000 readings/s on average and 60,000 at peak, 300 bytes each'], ['Disorder', 'Most readings within 10 s; some gateways buffer for an hour'],
                                           ['Cost', 'A fixed monthly budget, so every price driver must be known'], ['Growth', 'Twice the devices in two years']]),
         head(pre, 'High-volume ingestion'),
         p(f'At peak with headroom the stream carries {r["design_eps"]:,.0f} readings/s and only {r["design_mb"]:.1f} MB/s. The readings are so small that the <em>record</em> limit is the problem: one record per reading needs '
           f'<strong>{r["shards_records"]} shards</strong>, while the bytes need only <strong>{shards}</strong>. Each gateway therefore sends one record of about 25 KB that holds some 80 readings as a JSON array, and the stream runs with {shards} shards.'),
         callout('Why a JSON array and not KPL aggregation', 'The KPL can pack records too, but every reader must unpack its format. KCL and Firehose do. The Flink Kinesis connector 5.1.0 does not: its new source contains no deaggregation code, '
                 'and would pass the packed bytes on as one unreadable message. An array in plain JSON works with every reader, and Flink SQL splits it with <code>CROSS JOIN UNNEST</code>.', 'warn'),
         head(pre, 'Device-based partitioning and hot shards'),
         code(part, 'tested', 'python', 'partitioning.py'),
         out(part_out),
         p('A device that connects directly uses its own id: there are many, and each is small. A gateway sends batches under its own id, and one busy gateway can exceed a shard. Splitting its key spreads the load but gives up arrival order for that gateway. '
           'Flink keys by device again and uses event time, so the results stay correct.'),
         head(pre, 'Technology selection'),
         table(['Decision', 'Choice', 'Why'], [
             ['Ingestion', 'Kinesis, provisioned', 'Steady load. AWS IoT Core in front adds device identity and MQTT when devices connect directly.'],
             ['Late data', '60 s allowed lateness, then side output', 'Most corrections arrive within a minute. Hour-old readings go to a batch correction.'],
             ['Anomaly rule', 'Moving average and deviation per device', 'Three numbers per device, and no model to train. It finds sudden changes, not slow drift.'],
             ['Silence', 'Event-time timer per device', 'No extra store and no polling.'],
             ['Delivery', 'Firehose for windows', f'One row per device and minute is {200_000 / 60:,.0f} rows/s, down from 20,000.']]),
         head(pre, 'Implementation'),
         code(src('project_iot/iot_rules.py'), 'local-flink-iot', 'python', 'iot_rules.py'),
         code(src('project_iot/iot_job.py'), 'plan', 'python', 'iot_job.py'),
         out(plan_out, 'Sinks planned with the real Kinesis and Firehose connectors'),
         head(pre, 'Sample data'),
         code(run, 'local-flink-iot', 'python', 'run_local.py'),
         head(pre, 'Expected output'),
         out(output, 'Recorded output'),
         ul(['D-2\'s reading for 10:00:40 came after its window had fired. The window was sent again as revision 2, so a reader takes the highest revision per device and minute.',
             'The 71.5 &deg;C reading is an anomaly and is not learned. Otherwise the next hot reading would look normal.',
             'The 10:00:55 reading came far too late. An earlier version of this code treated it as "device online again". The check against the watermark in <code>DeviceMonitor</code> prevents that.',
             'The two last "offline" events appear because the input ended and the final watermark fired the timers.']),
         head(pre, 'Configuration'),
         code('''aws kinesis create-stream --stream-name iot-readings --shard-count ''' + str(shards) + '''
aws kinesis increase-stream-retention-period --stream-name iot-readings --retention-period-hours 48

# Raw copy: 128 MB or 5 minutes, GZIP, a lifecycle rule moves it to a colder storage class after 30 days
# Windows:  Parquet, prefix dt=.../hour=..., 128 MB or 5 minutes''', 'illustrative', 'bash', 'stream and delivery settings'),
         head(pre, 'Security'),
         ul(['Every gateway has its own identity and may only write to this stream.', 'Validate the device id against a registry in Flink. A stolen gateway key must not create new devices.',
             'Location plus temperature can reveal business activity. Treat the raw data as confidential.']),
         head(pre, 'Performance tuning'),
         ul(['State is small: 200,000 devices with a few hundred bytes each are well under 1 GB. CPU for JSON parsing is the limit, so a binary format helps more than memory.',
             'Window timers for all devices fire at the same second. Expect a CPU peak each minute, or add a per-device window offset.',
             'Use Java or SQL operators if the Python workers dominate the profile.']),
         head(pre, 'Failure scenarios and recovery'),
         table(['Failure', 'What happens', 'Recovery'], [
             ['A gateway returns after an hour', 'A flood of old readings. Windows send them to the late output.', 'Write the late output to S3, and correct the affected hours with a daily batch job.'],
             ['All devices silent at once', 'No data means no watermark, so no "offline" events at all.', 'A separate CloudWatch alarm on <code>IncomingRecords</code>. Event-time logic cannot detect its own silence.'],
             ['Device clock is wrong', 'A reading from the future pushes the watermark forward, and normal readings become late.', 'Reject readings more than a few minutes ahead of arrival time, before watermarks are assigned.'],
             ['Flink down for a day', 'The stream keeps 48 hours.', 'Restart from the snapshot. Older gaps are recalculated from the raw files.']]),
         head(pre, 'Retention'),
         table(['Data', 'Where', 'How long'], [['Readings', 'Kinesis', '48 hours'], ['Raw readings', 'S3, then a colder class', '1 year'], ['Minute windows', 'S3 Parquet', '3 years'], ['Device state', 'Flink, TTL', '7 days after the last reading']]),
         head(pre, 'Alternative architecture'),
         p('A time-series database suits dashboards with many small queries over recent data. Spark can produce the same windows if two minutes is enough, with more work for the silence rule. '
           'Computing the averages on the gateway removes most of the traffic, but also the raw data that the auditor wants.'),
         head(pre, 'Cost estimation'),
         cost_table([('Kinesis shards', shards * (0.0175 + 0.0238) * 730, f'{shards} shards with retention above 24 h'), ('Kinesis payload units', agg_units * 0.0185, f'80 readings per 25 KB record: {agg_units:,.0f} million units'),
                     ('Managed Flink', r['cost_flink'], f'{r["kpus"]} KPUs and 1 for orchestration'),
                     ('Firehose, windows', minutes * 5_120 / 1e9 * (0.034 + 0.021), f'{minutes / 1e9:.2f} billion small rows, each billed as 5 KB'),
                     ('Firehose, raw', r['month_gb'] * 1.024 * 0.034, '25 KB records, GZIP, no conversion'),
                     ('S3, raw', r['month_gb'] * 0.2 * 12 * 0.025, '12 months, GZIP to about 20%, Standard price')], PRICES),
         callout('The surprise is the small rows', f'The windows hold about {minutes * 150 / 1e9:,.0f} GB a month if a row has 150 bytes, but they are billed as {minutes * 5_120 / 1e9:,.0f} GB. '
                 'Three ways to avoid it: join 25 or more rows in Flink into one Firehose record with newlines between them, write Parquet from Flink directly, or use a five-minute window. '
                 'Without gateway batching, the payload units alone would cost ' + f'{20_000 * 86_400 * 30.4 / 1e6 * 0.0185:,.0f} USD in place of {agg_units * 0.0185:,.0f}.', 'key')]
    b.append(refs([('Kinesis: partition keys and shards', 'https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html'),
                   ('KPL aggregation', 'https://docs.aws.amazon.com/streams/latest/dev/kinesis-kpl-concepts.html'),
                   ('Flink 1.20: allowed lateness', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/datastream/operators/windows/#allowed-lateness'),
                   ('Firehose pricing', 'https://aws.amazon.com/firehose/pricing/')], V))
    return ('project-iot', 'Project 6: IoT Streaming Platform', b)


SECTIONS = [bank_section, fraud_section, aws_section, cdc_section, fanout_section, iot_section]
