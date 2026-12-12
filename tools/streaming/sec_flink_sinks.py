"""Group 5d: Kafka -> Flink -> eight destinations (brief section 5.4). SQL: streaming_code/flink_kafka/sql_pipelines.py."""
from ui import *
from sec_flink_arch import FD, FLINK_VERIFIED, KAFKA
from sec_flink_kafka import sql_module, sql

MVN = 'https://repo1.maven.org/maven2/org/apache'
CT = FD + '/connectors/table/'

SUMMARY = [
 ['Kafka', '<code>flink-sql-connector-kafka</code> 3.4.0-1.20', 'DataStream and SQL', 'Exactly-once (transactions)', 'Plan-checked'],
 ['Amazon S3 (files)', 'built-in filesystem connector + <code>flink-s3-fs-hadoop</code> plugin', 'DataStream (FileSink) and SQL', 'Exactly-once (files published on checkpoint)', 'Static (Parquet needs Hadoop classes)'],
 ['Apache Iceberg', '<code>iceberg-flink-runtime-1.20</code> 1.12.0 + <code>iceberg-aws-bundle</code>', 'SQL and Table API', 'Exactly-once (commit after checkpoint)', 'Static (needs a catalog)'],
 ['PostgreSQL (JDBC)', '<code>flink-connector-jdbc</code> 3.4.0-1.20 + PostgreSQL driver', 'DataStream (at-least-once) and SQL', 'At-least-once; idempotent with a primary key', 'Plan-checked'],
 ['MongoDB', '<code>flink-sql-connector-mongodb</code> 2.0.0-1.20.0', 'SQL only (no Python DataStream API)', 'At-least-once; idempotent with a primary key', 'Plan-checked'],
 ['OpenSearch', 'no connector release for Flink 1.20 or 2.x', '-', '-', 'Use the alternative below'],
 ['Kinesis Data Streams', '<code>flink-sql-connector-aws-kinesis-streams</code> 5.1.0-1.20', 'DataStream and SQL', 'At-least-once', 'Plan-checked'],
 ['Amazon Data Firehose', '<code>flink-sql-connector-aws-kinesis-firehose</code> 5.1.0-1.20', 'DataStream and SQL', 'At-least-once with checkpointing (from Flink\'s AsyncSinkBase); design for duplicates', 'Plan-checked'],
]

DETAILS = {
 'kafka': [
  ['Configuration', 'Topic, bootstrap servers, <code>format</code>; <code>sink.delivery-guarantee</code> (<code>none</code>, <code>at-least-once</code> (default), <code>exactly-once</code>) and <code>sink.transactional-id-prefix</code> for exactly-once. <code>upsert-kafka</code> writes a changelog keyed by the primary key, for compacted topics.'],
  ['Authentication', 'Any Kafka client property with the <code>properties.</code> prefix, for example <code>properties.security.protocol</code> and SASL settings; see <a href="' + KAFKA + '#kafka-security">Kafka security</a>.'],
  ['Checkpoints and guarantee', 'Exactly-once writes inside a transaction committed when the checkpoint completes. Readers need <code>isolation.level=read_committed</code>.'],
  ['Retries', 'Kafka producer retries inside the writer; on task failure, the job restarts from the checkpoint and open transactions are aborted.'],
  ['Limitations', 'Output latency is at least the checkpoint interval with exactly-once. Set <code>transaction.timeout.ms</code> within the broker\'s <code>transaction.max.timeout.ms</code> (15 minutes by default), or an expired transaction loses data.'],
 ],
 's3': [
  ['Configuration', '<code>path</code>, <code>format</code>, rolling policy (<code>sink.rolling-policy.file-size</code> 128MB and <code>rollover-interval</code> 30 min by default), partition commit (<code>sink.partition-commit.policy.kind</code>: <code>success-file</code>, <code>metastore</code> or custom).'],
  ['Dependencies', 'Copy <code>flink-s3-fs-hadoop</code> from <code>opt/</code> into <code>plugins/s3-fs-hadoop/</code>; it is the stable S3 file system that supports the file sink (the Presto one does not). Parquet needs <code>flink-sql-parquet</code>; in our plan check it also needed Hadoop classes on the job classpath, which PyFlink does not ship.'],
  ['Authentication', 'IAM roles (the recommended way); <code>s3.access-key</code> and <code>s3.secret-key</code> work but are discouraged.'],
  ['Checkpoints and guarantee', 'Part files are finalised only on successful checkpoints; without checkpointing they stay in-progress forever. Readers must ignore in-progress and pending files.'],
  ['Limitations', 'Many small files with short checkpoint intervals; compact them, or write to Iceberg instead.'],
 ],
 'iceberg': [
  ['Configuration', 'A catalog (<code>catalog-type</code> <code>glue</code>, <code>hive</code>, <code>rest</code>, <code>hadoop</code>, ...) and a table; <code>format-version</code> 2 with <code>write.upsert.enabled</code> and a primary key for upserts.'],
  ['Checkpoints and guarantee', 'Data files are written continuously; the Iceberg commit happens after a successful Flink checkpoint, so each checkpoint is one snapshot and the sink is exactly-once.'],
  ['Authentication', 'Glue and S3 through the AWS SDK default credentials chain (IAM role on the cluster).'],
  ['Limitations', 'Commit frequency equals checkpoint frequency: short intervals mean many snapshots and small files, so schedule compaction and snapshot expiry.'],
 ],
 'jdbc': [
  ['Configuration', '<code>url</code>, <code>table-name</code>, <code>username</code>, <code>password</code>; batching with <code>sink.buffer-flush.max-rows</code> (100) and <code>sink.buffer-flush.interval</code> (1s); <code>sink.max-retries</code> (3).'],
  ['Checkpoints and guarantee', 'Buffers flush on checkpoint. At-least-once; with a <code>PRIMARY KEY</code> the sink upserts (for PostgreSQL, <code>INSERT .. ON CONFLICT .. DO UPDATE</code>), so replays are idempotent. Exactly-once via XA exists only in the Java DataStream API.'],
  ['Authentication', 'Database user and password from a secret at submit time (never in the SQL file); TLS through JDBC URL parameters.'],
  ['Limitations', 'The database is usually the bottleneck: size batches and parallelism to its write capacity. Without a primary key the sink only appends and cannot apply updates.'],
 ],
 'mongo': [
  ['Configuration', '<code>uri</code>, <code>database</code>, <code>collection</code>; <code>sink.buffer-flush.max-rows</code> (1000), <code>sink.buffer-flush.interval</code> (1s), <code>sink.max-retries</code> (3), <code>sink.delivery-guarantee</code> (<code>none</code> or <code>at-least-once</code>).'],
  ['Checkpoints and guarantee', 'At-least-once with checkpointing; exactly-once is not supported. A primary key makes writes upserts, so replays are idempotent.'],
  ['Limitations', 'No PyFlink DataStream sink: use SQL or the Table API from Python, or the Java <code>MongoSink</code>.'],
 ],
 'kinesis': [
  ['Configuration', '<code>stream.arn</code>, <code>aws.region</code>, <code>format</code>. The partition key is the <code>PARTITIONED BY</code> fields joined with <code>|</code>, which keeps one customer\'s records on one shard.'],
  ['Authentication', '<code>aws.credentials.provider</code> defaults to <code>AUTO</code> (the default credentials chain: an IAM role on EMR, EKS or Managed Service for Apache Flink).'],
  ['Checkpoints and guarantee', 'At-least-once: buffered records are flushed on checkpoint; a restore can write duplicates. Failed records are retried unless <code>sink.fail-on-error</code> is true.'],
  ['Limitations', 'PutRecords does not preserve order across retries; consumers should deduplicate on a business key.'],
 ],
 'firehose': [
  ['Configuration', '<code>delivery-stream</code>, <code>aws.region</code>, <code>format</code>; the same AWS credential options as Kinesis.'],
  ['Checkpoints and guarantee', 'The Flink docs do not state a delivery guarantee. Retries and restarts can resend records, so treat it as at-least-once.'],
  ['Limitations', 'Firehose buffers before delivery (seconds to minutes), so end-to-end latency is set by the Firehose buffer, not by Flink.'],
 ],
}

OPENSEARCH = [
 '<strong>Kafka, then OpenSearch Ingestion.</strong> Flink writes results to a Kafka topic (<code>upsert-kafka</code> for '
 'latest-value documents); an Amazon OpenSearch Ingestion pipeline reads the topic and indexes it. OpenSearch Ingestion '
 'supports Amazon MSK and MSK Serverless clusters as sources.',
 '<strong>Kafka, then a Kafka Connect sink.</strong> The same topic, indexed by an OpenSearch sink connector on a Connect '
 'cluster you already run.',
 '<strong>An older Flink line.</strong> The OpenSearch connector was last released for Flink 1.19 (1.2.0-1.19 and '
 '2.0.0-1.19); pinning a job to 1.19 just for this blocks every other upgrade, so prefer one of the first two.',
]


def pipe(src, src_sub, mid, mid_sub, dst, dst_sub, exactly):
    """Kafka -> Flink -> destination, with the sink guarantee on the last arrow."""
    g = 'exactly-once' if exactly else 'at-least-once'
    return svg(760, 104, f'{src} to {mid} to {dst}',
               f'{src} ({src_sub}) is read by {mid} ({mid_sub}) and written {g} to {dst} ({dst_sub}).',
               box(10, 24, 180, 56, src, src_sub) + arrow(192, 52, 278, 52) +
               box(280, 24, 200, 56, mid, mid_sub, '#fbe6d4', '#a9471f') + arrow(482, 52, 568, 52, g) +
               box(570, 24, 180, 56, dst, dst_sub))


def detail(rows):
    return table(['', ''], [[f'<strong>{a}</strong>', b] for a, b in rows])


def sinks_section():
    q = sql_module()
    _, plan_out = recorded('flink_kafka', 'check_plans.py')
    blocks = [
     p('Flink writes to each destination through a connector. From Python, every connector below is usable through Flink '
       'SQL or the Table API, because SQL connectors run in the JVM; only some also have a Python DataStream API. Each '
       'example reads the <code>bank_txn</code> Kafka table from the previous section.'),
     table(['Destination', 'Connector (Flink 1.20)', 'From Python', 'Guarantee', 'Checked'], SUMMARY),
     p('Every SQL statement below except S3 and Iceberg was planned by Flink with the real connector jars, which makes each '
       'connector validate its options (a misspelled key such as <code>aws.regionn</code> is rejected). Nothing connected '
       'to a broker, database or AWS:'),
     out(plan_out, 'Recorded output of check_plans.py'),

     h3('1. Kafka to Flink to Kafka'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'window, dedupe', 'Kafka', 'exactly-once', True),
            'Results go back to Kafka inside transactions; read them with read_committed.'),
     code(sql(q.KAFKA_SINK), 'plan', 'sql', 'append: one row per customer per minute'),
     code(sql(q.UPSERT_KAFKA_SINK), 'plan', 'sql', 'upsert: latest totals per customer, for a compacted topic'),
     code(sql(q.INSERTS['customer_totals']), 'plan', 'sql', 'continuous update stream'),
     detail(DETAILS['kafka']),

     h3('2. Kafka to Flink to Amazon S3'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'FileSink, checkpoints', 'Amazon S3', 'Parquet by day', True),
            'Files become visible only when the checkpoint that closes them completes.'),
     code(sql(q.S3_SINK), 'static', 'sql', 'partitioned Parquet files'),
     code(sql(q.INSERTS['minute_totals_s3']), 'static', 'sql', 'continuous INSERT'),
     detail(DETAILS['s3']),

     h3('3. Kafka to Flink to Apache Iceberg'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'commit per checkpoint', 'Iceberg', 'Glue catalog, S3', True),
            'Each completed checkpoint becomes one Iceberg snapshot.'),
     code(sql(q.ICEBERG_CATALOG), 'static', 'sql', 'Glue catalog'),
     code(sql(q.ICEBERG_TABLE), 'static', 'sql', 'upsert table (format v2, primary key)'),
     code("INSERT INTO lake.bank.customer_totals " + sql(q.CUSTOMER_TOTALS).strip(), 'static', 'sql', 'continuous upsert'),
     detail(DETAILS['iceberg']),

     h3('4. Kafka to Flink to PostgreSQL (JDBC)'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'upsert by key', 'PostgreSQL', 'ON CONFLICT DO UPDATE', False),
            'With a primary key, replays after a failure rewrite the same rows.'),
     code(sql(q.JDBC_SINK), 'plan', 'sql', 'upsert sink'),
     code(sql(q.INSERTS['customer_totals_pg']), 'plan', 'sql', 'continuous INSERT'),
     detail(DETAILS['jdbc']),

     h3('5. Kafka to Flink to MongoDB'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'upsert by _id', 'MongoDB', 'customer_totals', False),
            'The primary key becomes the document _id, so writes are upserts.'),
     code(sql(q.MONGO_SINK), 'plan', 'sql', 'upsert sink'),
     code(sql(q.INSERTS['customer_totals_mongo']), 'plan', 'sql', 'continuous INSERT'),
     detail(DETAILS['mongo']),

     h3('6. Kafka to Flink to OpenSearch'),
     p('There is no Flink OpenSearch connector for Flink 1.20 or 2.x on Maven Central, so this page does not show '
       'Flink-to-OpenSearch code. The working options:'),
     ul(OPENSEARCH),
     code(sql(q.UPSERT_KAFKA_SINK), 'plan', 'sql', 'step 1: latest totals to a compacted topic (same as Kafka upsert above)'),

     h3('7. Kafka to Flink to Kinesis Data Streams'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'alerts >= 50,000', 'Kinesis', 'bank-alerts', False),
            'Partition key from the PARTITIONED BY fields keeps each customer on one shard.'),
     code(sql(q.KINESIS_SINK), 'plan', 'sql', 'Kinesis sink'),
     code(sql(q.INSERTS['alerts_kinesis']), 'plan', 'sql', 'continuous INSERT of large totals'),
     detail(DETAILS['kinesis']),

     h3('8. Kafka to Flink to Amazon Data Firehose'),
     figure(pipe('Kafka', 'bank.txn.v1', 'Flink', 'minute totals', 'Firehose', 'to S3 or Redshift', False),
            'Firehose buffers and delivers; Flink only has to hand records over.'),
     code(sql(q.FIREHOSE_SINK), 'plan', 'sql', 'Firehose sink'),
     code(sql(q.INSERTS['minute_totals_firehose']), 'plan', 'sql', 'continuous INSERT'),
     detail(DETAILS['firehose']),

     h3('Deploying these jobs'),
     ul(['Put each connector jar in <code>/opt/flink/lib</code> of the image (as with Kafka in the setup section), or list '
         'them in <code>pipeline.jars</code> for Table and SQL jobs.',
         'Submit SQL from Python with <code>table_env.execute_sql(...)</code> in a script run by <code>flink run --python</code>, '
         'or with the SQL client. Use a <code>STATEMENT SET</code> to run several INSERTs as one job that reads Kafka once.',
         'Pass secrets as environment variables or files mounted from a secret store and substitute them when the script '
         'builds the statement, as the <code>${PG_PASSWORD}</code> placeholders show; never commit them in SQL.',
         'Amazon Managed Service for Apache Flink runs the same jobs without a cluster to operate; it is covered with the '
         '<a href="AWS%20Kinesis%20Reference.html">Kinesis material</a>.']),
     refs([('Kafka SQL connector', CT + 'kafka/'), ('Upsert Kafka', CT + 'upsert-kafka/'),
           ('FileSystem SQL connector', CT + 'filesystem/'), ('Amazon S3 file systems', FD + '/deployment/filesystems/s3/'),
           ('JDBC SQL connector', CT + 'jdbc/'), ('MongoDB SQL connector', CT + 'mongodb/'),
           ('Kinesis SQL connector', CT + 'kinesis/'), ('Firehose SQL connector', CT + 'firehose/'),
           ('Iceberg with Flink', 'https://iceberg.apache.org/docs/latest/flink/'),
           ('Iceberg Flink writes', 'https://iceberg.apache.org/docs/latest/flink-writes/'),
           ('OpenSearch Ingestion with Amazon MSK',
            'https://docs.aws.amazon.com/opensearch-service/latest/developerguide/configure-client-msk.html'),
           ('Flink connector releases', 'https://flink.apache.org/downloads/')], FLINK_VERIFIED),
    ]
    return ('flink-sinks', 'Flink Streaming Destinations', blocks)
