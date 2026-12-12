"""Phase 5c: Apache Flink with Kinesis and Amazon Managed Service for Apache Flink (brief section 8),
plus the Kinesis practice questions.

Facts: streams/SOURCES.md, "Phase 5". Code: streaming_code/flink_kinesis (plan-checked and recorded output).
"""
import importlib.util
import os

from ui import *
from ui import CODE_DIR
from sec_kinesis_streams import P5_VERIFIED

FD = 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs'
MSF = 'https://docs.aws.amazon.com/managed-flink/latest/java'
MSF_API = 'https://docs.aws.amazon.com/managed-flink/latest/apiv2'
PYFLINK = 'PyFlink%20Reference.html'


def _src(name):
    with open(os.path.join(CODE_DIR, 'flink_kinesis', name), encoding='utf-8') as f:
        return f.read()


def _sql():
    spec = importlib.util.spec_from_file_location('kinesis_sql_pipelines',
                                                  os.path.join(CODE_DIR, 'flink_kinesis', 'sql_pipelines.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CONNECTORS = [
 ['<code>KinesisStreamsSource</code> (FLIP-27)', 'flink-connector-aws-kinesis-streams', '5.1.0-1.20; 6.0.1-2.0', 'Source', 'Exactly-once (positions in checkpoints)', 'Current source. Java DataStream API; SQL/Table <code>\'kinesis\'</code>. Polling or EFO.'],
 ['<code>KinesisStreamsSink</code>', 'flink-connector-aws-kinesis-streams', '5.1.0-1.20; 6.0.1-2.0', 'Sink', 'At-least-once', 'Uses PutRecords, so order within a batch is not guaranteed; no KPL aggregation.'],
 ['<code>FlinkKinesisConsumer</code> (legacy)', 'flink-connector-kinesis', '5.1.0-1.20', 'Source', 'Exactly-once', 'Deprecated; the only Kinesis source PyFlink 1.20 wraps. SQL identifier <code>\'kinesis-legacy\'</code>. Its state cannot be restored by the new source.'],
 ['<code>KinesisFirehoseSink</code>', 'flink-connector-aws-kinesis-firehose', '5.1.0-1.20; 6.0.x-2.0', 'Sink', 'At-least-once', 'PutRecordBatch into a Firehose stream; SQL <code>\'firehose\'</code>.'],
 ['<code>DynamoDbSink</code>', 'flink-connector-dynamodb', '5.1.0-1.20; 6.0.x-2.0', 'Sink (SQL)', 'At-least-once; idempotent by key', 'SQL <code>\'dynamodb\'</code> is sink-only. <code>PARTITIONED BY</code> keeps the latest row per key within a batch.'],
 ['OpenSearch sink', 'flink-connector-opensearch', '1.2.0-1.19 (no 1.20 or 2.x release)', 'Sink', 'At-least-once; upsert with a primary key', 'AWS lists the 1.19 build for Managed Flink 1.20; it planned cleanly on 1.20.6 here, but it is not an official 1.20 release.'],
]

SOURCE_OPTIONS = [
 ['<code>stream.arn</code>', 'The stream ARN (required). The new source takes ARNs; the legacy one took names.'],
 ['<code>aws.region</code>', 'Region of the stream.'],
 ['<code>source.init.position</code>', '<code>LATEST</code> (default), <code>TRIM_HORIZON</code> or <code>AT_TIMESTAMP</code> (with <code>source.init.timestamp</code>). Used only when there is no checkpoint or savepoint to restore from.'],
 ['<code>source.reader.type</code>', '<code>POLLING</code> (default, GetRecords, shares the shard\'s 2 MB/s) or <code>EFO</code> (SubscribeToShard, dedicated 2 MB/s).'],
 ['<code>source.efo.consumer.name</code>', 'Name of the registered consumer when the reader type is EFO.'],
 ['<code>source.shard.discovery.interval</code>', 'How often new shards are looked for (10 s by default). New child shards are read only after their parents are fully read.'],
 ['<code>sink.partitioner-field-delimiter</code>', 'With <code>PARTITIONED BY</code> on a sink table, the partition key is the partition columns joined by this (<code>|</code> by default).'],
 ['<code>sink.batch.max-size</code>', 'Records per PutRecords call (500 by default, the API limit).'],
]

PIPELINES = [
 ('txn_console', 'CONSOLE_SINK', 'Console (print)', 'Debugging; prints each deduplicated transaction.'),
 ('txn_clean_kinesis', 'KINESIS_SINK', 'Kinesis output stream', 'Clean transactions keyed by <code>account_id</code>; at-least-once.'),
 ('txn_raw_s3', 'S3_SINK', 'Amazon S3 (filesystem)', 'JSON files partitioned by day, rolled every 5 minutes; exactly-once (files commit on checkpoint).'),
 ('txn_clean_kafka', 'KAFKA_SINK', 'Kafka or Amazon MSK', 'Keyed by <code>account_id</code>; at-least-once (exactly-once needs transactions, see the Kafka chapter).'),
 ('minute_totals_ddb', 'DYNAMODB_SINK', 'DynamoDB', 'Per-customer one-minute totals; a replay rewrites the same item.'),
 ('txn_search', 'OPENSEARCH_SINK', 'OpenSearch', 'Upsert by <code>transaction_id</code>; a replay overwrites the same document.'),
 ('minute_totals_firehose', 'FIREHOSE_SINK', 'Amazon Data Firehose', 'One-minute totals handed to Firehose for buffered delivery to S3, Redshift or others.'),
]

JAVA_SOURCE = '''// Java: the current source (flink-connector-aws-kinesis-streams 5.1.0-1.20)
Configuration sourceConfig = new Configuration();
sourceConfig.set(KinesisSourceConfigOptions.STREAM_INITIAL_POSITION,
                 KinesisSourceConfigOptions.InitialPosition.TRIM_HORIZON);   // only without a checkpoint
// For EFO:
// sourceConfig.set(KinesisSourceConfigOptions.READER_TYPE, KinesisSourceConfigOptions.ReaderType.EFO);
// sourceConfig.set(KinesisSourceConfigOptions.EFO_CONSUMER_NAME, "bank-flink");

KinesisStreamsSource<String> source = KinesisStreamsSource.<String>builder()
        .setStreamArn("arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions")
        .setSourceConfig(sourceConfig)
        .setDeserializationSchema(new SimpleStringSchema())
        .build();

DataStream<String> raw = env.fromSource(source,
        WatermarkStrategy.<String>forBoundedOutOfOrderness(Duration.ofSeconds(30)).withIdleness(Duration.ofMinutes(1)),
        "kinesis-source")
    .uid("kinesis-source");          // a stable uid keeps the shard positions across upgrades
'''

FAILURES = [
 ['TaskManager or task failure', 'The job restarts from the last completed checkpoint: shard positions, deduplication state and open windows are restored together, then reading resumes after the checkpointed sequence numbers.'],
 ['Resharding (split or merge)', 'The source discovers the children, finishes the parents first, then reads the children, so per-key order is kept. The legacy consumer can process out of order around a reshard.'],
 ['Read throttling', 'The polling reader backs off and retries; more consumers on the same stream share the shard\'s 2 MB/s and 5 calls/s. Use EFO when several applications read the stream.'],
 ['Job down longer than retention', 'The checkpointed position has expired. The new source then starts from TRIM_HORIZON of the shard, and the gap is lost: alarm on <code>millisBehindLatest</code> and keep retention well above your recovery time.'],
 ['Sink failure', 'Records stay in the sink\'s buffer and are retried; a checkpoint cannot complete until they are flushed, so a failing sink stops progress rather than losing data.'],
 ['Code or schema change', 'Stop with a snapshot (savepoint), deploy, restore from it. Keep operator uids stable; <code>AllowNonRestoredState</code> lets you drop a removed operator\'s state.'],
]

MSF_PROPS = '''[
  {
    "PropertyGroupId": "kinesis.analytics.flink.run.options",
    "PropertyMap": {
      "python": "main.py",
      "jarfile": "lib/pyflink-dependencies.jar"
    }
  },
  {
    "PropertyGroupId": "bank.pipeline",
    "PropertyMap": {
      "input.stream.arn": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions",
      "output.stream.arn": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions-clean",
      "aws.region": "ap-south-1"
    }
  }
]'''

MSF_MAIN = '''"""main.py: Kinesis -> deduplicate -> Kinesis, as a Managed Service for Apache Flink Python application.
Locally, put application_properties.json next to this file and run it with the dependencies jar."""
import json
import os

from pyflink.table import EnvironmentSettings, TableEnvironment

HERE = os.path.dirname(os.path.realpath(__file__))
ON_AWS = os.path.isfile("/etc/flink/application_properties.json")
PROPS_FILE = "/etc/flink/application_properties.json" if ON_AWS else os.path.join(HERE, "application_properties.json")


def properties(group_id):
    with open(PROPS_FILE, encoding="utf-8") as f:
        for group in json.load(f):
            if group["PropertyGroupId"] == group_id:
                return group["PropertyMap"]
    raise KeyError(group_id)


def main():
    t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
    if not ON_AWS:                       # on AWS the jarfile run option adds the jar
        t_env.get_config().set("pipeline.jars", "file:///" + HERE + "/lib/pyflink-dependencies.jar")
    t_env.get_config().set("table.exec.state.ttl", "24 h")
    p = properties("bank.pipeline")

    t_env.execute_sql(f"""
        CREATE TABLE bank_txn (
          transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
          currency STRING, event_time STRING,
          event_ts AS TO_TIMESTAMP(REPLACE(REPLACE(event_time, 'T', ' '), 'Z', '')),
          proc_ts AS PROCTIME(),
          WATERMARK FOR event_ts AS event_ts - INTERVAL '30' SECOND
        ) WITH ('connector' = 'kinesis', 'stream.arn' = '{p['input.stream.arn']}',
                'aws.region' = '{p['aws.region']}', 'source.init.position' = 'TRIM_HORIZON',
                'format' = 'json', 'json.ignore-parse-errors' = 'true')""")
    t_env.execute_sql(f"""
        CREATE TABLE txn_clean (
          transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
          currency STRING, event_ts TIMESTAMP(3)
        ) PARTITIONED BY (account_id) WITH ('connector' = 'kinesis', 'stream.arn' = '{p['output.stream.arn']}',
                                           'aws.region' = '{p['aws.region']}', 'format' = 'json')""")
    result = t_env.execute_sql("""
        INSERT INTO txn_clean
        SELECT transaction_id, customer_id, account_id, transaction_amount, currency, event_ts FROM (
          SELECT *, ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY proc_ts) AS rn
          FROM bank_txn WHERE transaction_id IS NOT NULL AND transaction_amount > 0)
        WHERE rn = 1""")
    if not ON_AWS:
        result.wait()                    # locally, keep the script alive; on AWS the service runs the job


if __name__ == "__main__":
    main()
'''

MSF_LAYOUT = '''bank-flink-app.zip
├── main.py                          # the "python" run option
├── application_properties.json      # local runs only; on AWS the properties come from the application
└── lib/
    └── pyflink-dependencies.jar     # the "jarfile" run option: the Kinesis SQL connector, shaded'''

MSF_POM = '''<!-- pom.xml (dependencies only): mvn package builds target/pyflink-dependencies.jar with the shade plugin -->
<dependencies>
  <dependency>
    <groupId>org.apache.flink</groupId>
    <artifactId>flink-sql-connector-aws-kinesis-streams</artifactId>
    <version>5.1.0-1.20</version>
  </dependency>
</dependencies>
<build>
  <finalName>pyflink-dependencies</finalName>
  <!-- maven-shade-plugin: package goal, as in the AWS getting-started project -->
</build>'''

MSF_CREATE = '''{
  "ApplicationName": "bank-txn-dedup",
  "RuntimeEnvironment": "FLINK-1_20",
  "ServiceExecutionRole": "arn:aws:iam::123456789012:role/bank-flink-app",
  "ApplicationConfiguration": {
    "ApplicationCodeConfiguration": {
      "CodeContent": {
        "S3ContentLocation": {
          "BucketARN": "arn:aws:s3:::example-bank-flink-code",
          "FileKey": "bank-flink-app.zip"
        }
      },
      "CodeContentType": "ZIPFILE"
    },
    "EnvironmentProperties": {
      "PropertyGroups": [
        {
          "PropertyGroupId": "kinesis.analytics.flink.run.options",
          "PropertyMap": {"python": "main.py", "jarfile": "lib/pyflink-dependencies.jar"}
        },
        {
          "PropertyGroupId": "bank.pipeline",
          "PropertyMap": {
            "input.stream.arn": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions",
            "output.stream.arn": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions-clean",
            "aws.region": "ap-south-1"
          }
        }
      ]
    },
    "FlinkApplicationConfiguration": {
      "CheckpointConfiguration": {
        "ConfigurationType": "CUSTOM",
        "CheckpointingEnabled": true,
        "CheckpointInterval": 60000,
        "MinPauseBetweenCheckpoints": 5000
      },
      "MonitoringConfiguration": {
        "ConfigurationType": "CUSTOM",
        "MetricsLevel": "APPLICATION",
        "LogLevel": "INFO"
      },
      "ParallelismConfiguration": {
        "ConfigurationType": "CUSTOM",
        "Parallelism": 2,
        "ParallelismPerKPU": 1,
        "AutoScalingEnabled": true
      }
    },
    "ApplicationSnapshotConfiguration": {"SnapshotsEnabled": true}
  },
  "CloudWatchLoggingOptions": [
    {"LogStreamARN": "arn:aws:logs:ap-south-1:123456789012:log-group:/aws/kinesis-analytics/bank-txn-dedup:log-stream:kinesis-analytics-log-stream"}
  ]
}'''

MSF_CLI = '''# 1. Package and upload (the bucket and the log group/stream must already exist)
mvn package                                      # builds target/pyflink-dependencies.jar
mkdir -p build/lib && cp main.py build/ && cp target/pyflink-dependencies.jar build/lib/
(cd build && zip -r ../bank-flink-app.zip .)
aws s3 cp bank-flink-app.zip s3://example-bank-flink-code/bank-flink-app.zip

# 2. Create the application (starts in READY; you pay only while it runs)
aws kinesisanalyticsv2 create-application --cli-input-json file://create-application.json

# 3. Start it; on later starts, restore the latest snapshot
aws kinesisanalyticsv2 start-application --application-name bank-txn-dedup \\
    --run-configuration '{"ApplicationRestoreConfiguration": {"ApplicationRestoreType": "RESTORE_FROM_LATEST_SNAPSHOT"}}'

# 4. Check status: STARTING -> RUNNING (AUTOSCALING while it rescales)
aws kinesisanalyticsv2 describe-application --application-name bank-txn-dedup \\
    --query 'ApplicationDetail.ApplicationStatus'

# 5. Stop: a snapshot is taken unless --force is given (force may cause loss or duplicates)
aws kinesisanalyticsv2 stop-application --application-name bank-txn-dedup'''

MSF_IAM = '''{
  "Version": "2012-10-17",
  "Statement": [
    {"Sid": "ReadCode", "Effect": "Allow", "Action": ["s3:GetObject", "s3:GetObjectVersion"],
     "Resource": "arn:aws:s3:::example-bank-flink-code/bank-flink-app.zip"},
    {"Sid": "ReadInput", "Effect": "Allow",
     "Action": ["kinesis:DescribeStream", "kinesis:DescribeStreamSummary", "kinesis:ListShards",
                "kinesis:GetShardIterator", "kinesis:GetRecords"],
     "Resource": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions"},
    {"Sid": "WriteOutput", "Effect": "Allow",
     "Action": ["kinesis:DescribeStreamSummary", "kinesis:ListShards", "kinesis:PutRecord", "kinesis:PutRecords"],
     "Resource": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions-clean"},
    {"Sid": "Logs", "Effect": "Allow",
     "Action": ["logs:DescribeLogGroups", "logs:DescribeLogStreams", "logs:PutLogEvents"],
     "Resource": "arn:aws:logs:ap-south-1:123456789012:log-group:/aws/kinesis-analytics/bank-txn-dedup:*"},
    {"Sid": "VPCReadOnlyPermissions", "Effect": "Allow",
     "Action": ["ec2:DescribeVpcs", "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeDhcpOptions"],
     "Resource": "*"},
    {"Sid": "ENIReadWritePermissions", "Effect": "Allow",
     "Action": ["ec2:CreateNetworkInterface", "ec2:CreateNetworkInterfacePermission",
                "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface"],
     "Resource": "*"}
  ]
}'''

MSF_TRUST = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"Service": "kinesisanalytics.amazonaws.com"},
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringEquals": {"aws:SourceAccount": "123456789012"},
        "ArnEquals": {"aws:SourceArn": "arn:aws:kinesisanalytics:ap-south-1:123456789012:application/bank-txn-dedup"}
      }
    }
  ]
}'''

RUNTIMES = [
 ['2.3.0', 'FLINK-2_3', 'Java 17, Python 3.12', 'Kinesis 6.0.1-2.0. Newest; check connector availability first.'],
 ['2.2.1', 'FLINK-2_2', 'Java 17', 'Kinesis 6.0.1-2.0.'],
 ['1.20.5', 'FLINK-1_20', 'Java 11, Python 3.11', 'The examples here. Enhanced snapshots need 1.20 or later.'],
 ['1.19.1, 1.18.1, 1.15.2', 'FLINK-1_19 …', '', 'Still supported; plan upgrades.'],
 ['1.13, 1.11', '', '', 'Being deprecated.'],
]

SCALING = [
 ['Parallelism', 'Number of parallel tasks. Default 1; up to 256 by default (quota).'],
 ['ParallelismPerKPU', 'Tasks per KPU, 1 by default, up to 8. Raise it for I/O-bound jobs that leave CPU idle.'],
 ['KPUs', 'Parallelism ÷ ParallelismPerKPU (rounded up), plus 1 orchestration KPU per application. One KPU is 1 vCPU, 4 GB of memory and 50 GB of running application storage. Up to 64 KPUs per application by default.'],
 ['Automatic scaling', 'On by default. Scales up (doubling parallelism) when <code>containerCPUUtilization</code> stays at or above 75% for 15 minutes, and down (halving) when it stays under 10% for 6 hours. Each scaling restarts the job from a snapshot; status shows AUTOSCALING.'],
 ['Kinesis sources', 'A shard is read by one subtask, so parallelism above the shard count leaves subtasks idle. Scale the stream and the application together.'],
]

METRICS = [
 ['<code>millisBehindLatest</code>', 'How far the Kinesis source is behind the stream\'s tip. The main lag alarm.'],
 ['<code>containerCPUUtilization</code>, <code>containerMemoryUtilization</code>', 'Drive automatic scaling; sustained high values mean too few KPUs.'],
 ['<code>uptime</code>, <code>downtime</code>, <code>fullRestarts</code>', 'Restart loops: <code>fullRestarts</code> increasing is the first sign of a failing job.'],
 ['<code>lastCheckpointDuration</code>, <code>lastCheckpointSize</code>, <code>numberOfFailedCheckpoints</code>', 'Checkpoint health. Slow or failing checkpoints mean slow recovery and, for transactional sinks, delayed output.'],
 ['<code>KPUs</code>', 'KPUs in use, which is what you are billed for.'],
]

STEPS = [
 'Create the input and output streams (On-demand, or provisioned with enough shards for the parallelism you want).',
 'Build <code>pyflink-dependencies.jar</code> with <code>mvn package</code>, then zip <code>main.py</code> and <code>lib/</code>, and upload the zip to S3.',
 'Create a CloudWatch log group <code>/aws/kinesis-analytics/&lt;app&gt;</code> and a log stream.',
 'Create the service execution role: the trust policy below, plus permissions to read the code, read the input stream, write the output stream and write logs (and the VPC permissions if the application runs in your VPC).',
 'Create the application with runtime <code>FLINK-1_20</code>, the S3 code location, the run options (<code>python</code>, <code>jarfile</code>) and your own property group. The console does the same through a form.',
 'Start it with <code>SKIP_RESTORE_FROM_SNAPSHOT</code> or <code>RESTORE_FROM_LATEST_SNAPSHOT</code>. Watch the status reach RUNNING, then open the Flink dashboard from the console.',
 'Put a few test records into the input stream and read the output stream; check <code>millisBehindLatest</code> and the logs.',
 'For a change: upload a new zip, call <code>update-application</code> (the job restarts from a snapshot) and confirm it is RUNNING again.',
 'When you are done, stop the application, then delete it and its snapshots, the streams, the log group and the S3 object. Enhanced snapshots remain after the application is deleted and are billed until you delete them.',
]


def flink_section():
    q = _sql()
    sql_src = _src('sql_pipelines.py')
    _, plans_out = recorded('flink_kinesis', 'check_plans.py')
    local_src, local_out = recorded('flink_kinesis', 'sql_local.py')
    ds_src = _src('datastream_job.py')
    _, ds_out = recorded('flink_kinesis', 'check_datastream_plan.py')
    blocks = [
     p('Flink reads a Kinesis stream with exactly-once state: the source stores the sequence number it reached in each '
       'shard in every checkpoint, and restores them with the rest of the job\'s state. This section uses Flink 1.20, '
       f'the line the <a href="{PYFLINK}">PyFlink reference</a> installs, and the same banking events as the other chapters.'),
     h3('Connectors and versions'),
     table(['Connector', 'Maven artifact', 'Versions', 'Role', 'Guarantee', 'Notes'], CONNECTORS),
     callout('From Python, use SQL or the Table API for the source',
             'PyFlink 1.20\'s DataStream API wraps only the deprecated <code>FlinkKinesisConsumer</code>. The current '
             '<code>KinesisStreamsSource</code> has no Python wrapper, but its SQL table (<code>\'connector\' = '
             '\'kinesis\'</code> from <code>flink-sql-connector-aws-kinesis-streams</code>) works from PyFlink\'s Table '
             'API. Do not put the legacy <code>flink-sql-connector-kinesis</code> jar on the same classpath: both register '
             'a <code>kinesis</code> factory.', 'key'),
     h3('The Kinesis source table'),
     table(['Option', 'Meaning'], SOURCE_OPTIONS),
     code(q.KINESIS_SOURCE.strip('\n'), 'plan', 'sql', 'Kinesis source table with event time and watermark'),
     ul(['<strong>Starting position.</strong> <code>source.init.position</code> applies only to a fresh start. On a restart '
         'from a checkpoint or savepoint the source resumes from the stored sequence numbers; if a stored position has '
         'already expired, it starts that shard from TRIM_HORIZON.',
         '<strong>Shard assignment.</strong> Shards are spread evenly over the source subtasks (the uniform shard assigner). '
         'With more subtasks than shards, some stay idle.',
         '<strong>Watermarks.</strong> The watermark is the minimum across shards. An idle shard would hold it back, so '
         'the DataStream API needs <code>withIdleness</code>; in SQL set <code>table.exec.source.idle-timeout</code>.',
         '<strong>Metadata columns.</strong> The new SQL source does not yet expose <code>VIRTUAL</code> metadata such as '
         'the arrival timestamp (a known issue), so the event time here comes from the payload.']),
     h3('Deduplication and the one-minute window'),
     p('Producer retries put the same transaction into the stream twice with different sequence numbers. The view keeps '
       'the first row per <code>transaction_id</code> in arrival order. Ordering by processing time keeps the result '
       'append-only, which the Kinesis, S3 and Kafka sinks require; ordering by <code>event_ts</code> instead produces '
       'updates that those sinks reject. <code>table.exec.state.ttl</code> stops the id state from growing forever.'),
     code(q.DEDUP.strip('\n'), 'plan', 'sql', 'Deduplication view'),
     code(q.MINUTE_TOTALS.strip('\n'), 'plan', 'sql', 'Per-customer totals, one-minute tumbling windows on event time'),
     p('Run locally on the ten sample events (the source table read from a JSON file, everything else unchanged):'),
     code(local_src, 'local-flink-kinesis', 'python', 'sql_local.py'),
     out(local_out),
     ul(['C-101 has one transaction of 250.0 in 10:00-10:01: the redelivered T1 was removed by the deduplication view. '
         '(The Kafka chapter\'s SQL, without that view, counts it twice.)',
         'T3 (cut off) is skipped by <code>json.ignore-parse-errors</code>; T4 (no amount) fails <code>transaction_amount &gt; 0</code>.',
         'T8 (C-103, event time 10:00:20) arrives after the watermark has passed 10:01, so its window had already closed '
         'and SQL drops it. Only the DataStream API has a late-data side output.']),
     h3('Seven pipelines from one source'),
     table(['Sink table', 'Destination', 'Behaviour'], [[f'<code>{n}</code>', d, b] for n, _, d, b in PIPELINES]),
     p('Every sink table and its <code>INSERT</code> is in one module. Secrets never appear in it: '
       '<code>${OPENSEARCH_USER}</code> and <code>${OPENSEARCH_PASSWORD}</code> are filled from a secret store at '
       'deploy time.'),
     code(sql_src, 'plan', 'python', 'sql_pipelines.py'),
     p('Each pipeline was planned with the real connector jars (Kinesis, Firehose and DynamoDB 5.1.0-1.20, Kafka '
       '3.4.0-1.20, OpenSearch 1.2.0-1.19). Planning creates the source and the sink and so validates every option, '
       'without connecting to AWS:'),
     out(plans_out, 'Recorded output of check_plans.py'),
     h3('DataStream API (legacy consumer)'),
     p('If you need the DataStream API from Python (for side outputs or custom state), the legacy consumer works. The job '
       'reuses the Kafka chapter\'s <code>pipeline.build()</code>: parse, validate, event time, keyed deduplication, '
       'one-minute totals and a late-data output.'),
     code(ds_src, 'plan', 'python', 'datastream_job.py'),
     out(ds_out, 'Execution plan built with flink-sql-connector-kinesis-5.1.0-1.20.jar'),
     h3('Java: the current source'),
     code(JAVA_SOURCE, 'illustrative', 'java', 'KinesisStreamsSource'),
     h3('Failure and recovery'),
     table(['What happens', 'What Flink does'], FAILURES),
     callout('Known issues with EFO (December 2026)',
             'AWS lists two open Flink issues: the EFO reader of <code>KinesisStreamsSource</code> can fail when the stream '
             'is resharded (FLINK-37648), and an EFO source combined with a Kinesis sink can deadlock under backpressure '
             '(FLINK-34071). Use the polling reader unless you need EFO\'s dedicated throughput, and test resharding '
             'before production.', 'warn'),
     refs([('Amazon Kinesis Data Streams connector', FD + '/connectors/datastream/kinesis/'),
           ('Kinesis SQL connector', FD + '/connectors/table/kinesis/'),
           ('Firehose SQL connector', FD + '/connectors/table/firehose/'),
           ('DynamoDB SQL connector', FD + '/connectors/table/dynamodb/'),
           ('OpenSearch SQL connector', FD + '/connectors/table/opensearch/'),
           ('Deduplication in SQL', FD + '/dev/table/sql/queries/deduplication/'),
           ('Managed Flink: Kinesis connector troubleshooting',
            MSF + '/troubleshooting-unsupported-kinesis-connectors.html'),
           ('Managed Flink: out-of-order processing during resharding',
            MSF + '/troubleshooting-kinesis-data-streams-processing-out-of-order.html')], P5_VERIFIED),
    ]
    return ('flink-kinesis', 'Apache Flink with Kinesis', blocks)


def managed_flink_section():
    blocks = [
     p('Amazon Managed Service for Apache Flink (formerly Kinesis Data Analytics) runs your Flink job for you: it '
       'provides the cluster, takes checkpoints and snapshots, restarts failed jobs, scales, and sends logs and metrics '
       'to CloudWatch. You upload the code (a JAR for Java, a zip for Python), set properties, and start the application.'),
     h3('Architecture'),
     ul(['<strong>Application</strong>: your code plus configuration, created with a runtime version. It is in READY when '
         'stopped and RUNNING when the job is up; you pay only while it runs.',
         '<strong>Service execution role</strong>: the IAM role the job uses for every AWS call (streams, S3, DynamoDB, logs). '
         'No access keys go into the code or properties.',
         '<strong>Networking</strong>: by default the application reaches public AWS endpoints. With a VPC configuration '
         'it gets network interfaces in your subnets, so it can reach MSK, RDS or OpenSearch in the VPC; it then needs a '
         'NAT gateway or VPC endpoints to reach Kinesis and S3.',
         '<strong>Storage</strong>: state lives on the KPUs\' running application storage (RocksDB) and in checkpoints '
         'managed by the service; snapshots are durable backups you can restore from.']),
     h3('Runtimes'),
     table(['Flink', 'RuntimeEnvironment', 'Languages', 'Notes'], RUNTIMES),
     p('An application can be upgraded in place to a newer Flink version: update the code and runtime together and '
       'restore from a snapshot. If the new version fails to start, system rollback (opt-in) can return it to the '
       'previous version.'),
     h3('Packaging a Python application'),
     p('A Python application is a zip in S3. The run options in the property group '
       '<code>kinesis.analytics.flink.run.options</code> tell the service what to start: <code>python</code> (the main '
       'file), <code>jarfile</code> (one JAR with all Java dependencies), and optionally <code>pyFiles</code> and '
       '<code>pyArchives</code>. There is no pip install at start-up, so Python libraries must be inside the zip.'),
     code(MSF_LAYOUT, 'illustrative', 'text', 'zip layout'),
     code(MSF_POM, 'illustrative', 'xml', 'pom.xml (dependency section)'),
     p('The program reads its own settings from <code>/etc/flink/application_properties.json</code>, which the service '
       'writes from the application\'s property groups:'),
     code(MSF_PROPS, 'static', 'json', 'application_properties.json (for local runs)'),
     code(MSF_MAIN, 'static', 'python', 'main.py'),
     h3('IAM'),
     p('The trust policy lets the service assume the role, limited to your application:'),
     code(MSF_TRUST, 'static', 'json', 'trust policy'),
     p('The permissions policy. The two EC2 statements are needed only for a VPC application (the console adds them for '
       'you when it creates the role):'),
     code(MSF_IAM, 'static', 'json', 'service execution role permissions'),
     h3('Creating and running it with the AWS CLI'),
     code(MSF_CREATE, 'static', 'json', 'create-application.json'),
     code(MSF_CLI, 'illustrative', 'bash', 'deploy.sh'),
     callout('Costs money', 'Creating the application is free; running it is billed per KPU per second (10-minute '
             'minimum) from the moment it starts. Stop it when you are not using it, and delete snapshots you no '
             'longer need.', 'warn'),
     h3('Checkpoints, snapshots and recovery'),
     ul(['<strong>Checkpoints</strong> are on by default every 60 seconds with a 5-second minimum pause. With '
         '<code>ConfigurationType</code> DEFAULT the service\'s values override what your code sets; use CUSTOM to change them.',
         '<strong>Snapshots</strong> are savepoints the service manages. With snapshots enabled, stopping or updating the '
         'application takes one, and starting can restore from the latest or a named snapshot '
         '(<code>RESTORE_FROM_LATEST_SNAPSHOT</code>, <code>RESTORE_FROM_CUSTOM_SNAPSHOT</code> or '
         '<code>SKIP_RESTORE_FROM_SNAPSHOT</code>).',
         '<strong>Enhanced snapshots</strong> (Flink 1.20 and later) add system snapshots and keep snapshots after the '
         'application is deleted.',
         '<strong>Recovery</strong>: a failed job is restarted from its last checkpoint automatically; '
         '<code>fullRestarts</code> counts these restarts. A job that keeps failing stays in a restart loop until you fix '
         'and update it.',
         '<strong>State changes</strong>: if the new code drops an operator, start with '
         '<code>AllowNonRestoredState</code> true; it defaults to false and is reset to false on every update unless set.']),
     h3('Scaling and KPUs'),
     table(['Setting', 'Meaning'], SCALING),
     h3('Monitoring'),
     table(['CloudWatch metric', 'What it tells you'], METRICS),
     p('Logs go to the log stream you configure; <code>MetricsLevel</code> can be APPLICATION, TASK, OPERATOR or '
       'PARALLELISM (the last is not recommended above parallelism 64 because of cost).'),
     h3('Cost example'),
     p('With the us-east-1 rates on the pricing page ($0.11 per KPU-hour, 50 GB of running storage per KPU at $0.10 per '
       'GB-month), an application at parallelism 4 with one task per KPU, running all month (730 hours):'),
     table(['Item', 'Calculation', 'Per month'],
           [['Application KPUs', '4 × 730 h × $0.11', '$321.20'],
            ['Orchestration KPU', '1 × 730 h × $0.11', '$80.30'],
            ['Running application storage', '4 × 50 GB × $0.10', '$20.00'],
            ['Total, before snapshots and data transfer', '', '<strong>$421.50</strong>']]),
     note('Snapshot storage (durable application backups) is billed per GB-month on top of this, and the Kinesis streams '
          'are billed separately. Prices differ by Region; check the pricing page before estimating.'),
     h3('Step-by-step deployment'),
     '<ol style="font-size: 16px; line-height: 1.75; padding-left: 22px;">' + ''.join(f'<li>{s}</li>' for s in STEPS) + '</ol>',
     refs([('What is Managed Service for Apache Flink', MSF + '/what-is.html'),
           ('How it works', MSF + '/how-it-works.html'),
           ('Supported Flink versions', MSF + '/release-version-list.html'),
           ('Flink 1.20 on Managed Flink', MSF + '/flink-1-20.html'),
           ('Connectors per version', MSF + '/how-flink-connectors.html'),
           ('Python applications', MSF + '/how-python.html'),
           ('Programming a Python application', MSF + '/how-python-programming.html'),
           ('Creating a Python application', MSF + '/how-python-creating.html'),
           ('Getting started with Python', MSF + '/gs-python.html'),
           ('Runtime properties', MSF + '/how-properties.html'),
           ('Fault tolerance (checkpoints)', MSF + '/how-fault.html'),
           ('Snapshots', MSF + '/how-snapshots.html'),
           ('Scaling', MSF + '/how-scaling.html'),
           ('Automatic scaling', MSF + '/how-scaling-auto.html'),
           ('In-place version upgrades', MSF + '/how-in-place-version-upgrades.html'),
           ('System rollbacks', MSF + '/how-system-rollbacks.html'),
           ('VPC permissions', MSF + '/vpc-permissions.html'),
           ('Cross-service confused deputy prevention (trust policy)', MSF + '/iam-cross-service-confused-deputy-prevention.html'),
           ('Metrics and dimensions', MSF + '/metrics-dimensions.html'),
           ('Quotas', MSF + '/limits.html'),
           ('CreateApplication API', MSF_API + '/API_CreateApplication.html'),
           ('ApplicationRestoreConfiguration API', MSF_API + '/API_ApplicationRestoreConfiguration.html'),
           ('aws kinesisanalyticsv2 stop-application', 'https://docs.aws.amazon.com/cli/latest/reference/kinesisanalyticsv2/stop-application.html'),
           ('Pricing', 'https://aws.amazon.com/managed-service-apache-flink/pricing/')], P5_VERIFIED),
    ]
    return ('managed-flink', 'Amazon Managed Service for Apache Flink', blocks)


PRACTICE = [
 ('Beginner', 'Concept', 'A stream has 4 shards. What are its maximum write and shared read rates?',
  '4 MB/s or 4,000 records/s in, and 8 MB/s out shared by all standard consumers (2 MB/s per shard), with at most 5 '
  'GetRecords calls per second per shard. Each EFO consumer gets another 2 MB/s per shard.'),
 ('Beginner', 'Concept', 'Why do records with the same partition key stay in order, and when can they lose order?',
  'The key\'s MD5 hash maps it to exactly one shard, and a shard is ordered by sequence number. Order can be lost when '
  'PutRecords is used (a batch is not ordered and failed entries are retried later), and across a reshard if the '
  'consumer reads a child before its parent is finished.'),
 ('Beginner', 'Code', '<code>put_records</code> returns <code>FailedRecordCount: 2</code>. What should the producer do?',
  'Retry only the failed entries (those with an <code>ErrorCode</code>), with exponential backoff and jitter, and give up '
  'after a limit. Resending the whole batch duplicates the records that succeeded.'),
 ('Beginner', 'Concept', 'What is the difference between TRIM_HORIZON and LATEST?',
  'TRIM_HORIZON starts at the oldest record still retained; LATEST starts after the newest record, so it reads only '
  'records written from then on. Both apply only when the consumer has no checkpoint.'),
 ('Intermediate', 'Debugging', 'A consumer gets <code>ExpiredIteratorException</code> after a long pause. Why, and how do you recover without losing data?',
  'Shard iterators expire after 5 minutes. Get a new iterator with <code>AFTER_SEQUENCE_NUMBER</code> and the last '
  'checkpointed sequence number, so reading resumes just after the last processed record.'),
 ('Intermediate', 'Scenario', 'One shard shows <code>WriteProvisionedThroughputExceeded</code> while the others are idle. What is wrong?',
  'A hot partition key: too many records hash to that shard. Use a key with more distinct values (for example account id '
  'rather than branch), add a random suffix where order is not needed, or split the hot shard.'),
 ('Intermediate', 'Concept', 'Why does a Lambda function reading Kinesis need <code>ReportBatchItemFailures</code>?',
  'Without it, one failing record makes Lambda retry the whole batch, and the shard is blocked until the batch succeeds or '
  'the records expire. With it, the function returns the sequence number of the first failed record, and Lambda '
  'checkpoints everything before it.'),
 ('Intermediate', 'Concept', 'Why can\'t you compute consumer lag from Kinesis sequence numbers like Kafka offsets?',
  'Sequence numbers are large, increasing but not consecutive strings, and are comparable only within a shard. Use '
  '<code>GetRecords.IteratorAgeMilliseconds</code> or <code>millisBehindLatest</code>, which measure lag in time.'),
 ('Intermediate', 'Platform', 'A Spark job written for Databricks with <code>format("kinesis")</code> fails on EMR. Why?',
  'Each platform ships its own connector. EMR uses the awslabs connector with <code>format("aws-kinesis")</code> and '
  'options prefixed <code>kinesis.</code> (with <code>kinesis.endpointUrl</code> required); Glue uses '
  '<code>create_data_frame.from_options(connection_type="kinesis")</code>. Only the reader needs to change.'),
 ('Advanced', 'Scenario', 'After a Spark restart, the Delta table has duplicate transactions. The stream contains producer retries. What do you change?',
  'Two kinds of duplicates. Replays of the last micro-batch: write with <code>txnAppId</code>/<code>txnVersion</code> '
  '(or MERGE). Producer retries (same event, new sequence number): deduplicate on the event\'s own id with '
  '<code>dropDuplicatesWithinWatermark</code>, whose state is restored from the checkpoint.'),
 ('Advanced', 'Design', 'A DynamoDB table holds the latest state per account, written by a stream job. How do you stop an old replayed event overwriting a newer one?',
  'Use a conditional write on the event\'s own time or version (<code>attribute_not_exists(...) OR event_time &lt; '
  ':t</code>). Do not compare Kinesis sequence numbers: they are only ordered within a shard and can be up to 129 digits.'),
 ('Advanced', 'Concept', 'A Flink job using <code>KinesisStreamsSource</code> was down for 3 days on a stream with 24-hour retention. What happens when it restarts from its checkpoint?',
  'The checkpointed positions have expired. The source starts those shards from TRIM_HORIZON, so about two days of '
  'records are lost. Prevent it with longer retention, alarms on <code>millisBehindLatest</code> and a recovery runbook.'),
 ('Advanced', 'Platform', 'From PyFlink, how do you read Kinesis with the non-deprecated source?',
  'Use the Table API or SQL with <code>\'connector\' = \'kinesis\'</code> from '
  '<code>flink-sql-connector-aws-kinesis-streams</code>, which is the FLIP-27 source. The DataStream '
  '<code>FlinkKinesisConsumer</code> is the legacy source.'),
 ('Architect', 'Design', 'A Managed Flink application keeps scaling up and down every few hours. What do you look at?',
  'Automatic scaling doubles at 75% CPU for 15 minutes and halves under 10% for 6 hours, and each change restarts from a '
  'snapshot. Check whether CPU is spiky (a skewed key or a slow sink), whether parallelism exceeds the shard count, and '
  'consider fixed parallelism with automatic scaling off.'),
 ('Architect', 'Design', 'Five applications read the same stream with polling and all fall behind. What are the options?',
  'They share 2 MB/s and 5 GetRecords calls per second per shard. Register EFO consumers (each gets 2 MB/s per shard, '
  'pushed), add shards, or fan out once to Firehose or a second stream. Up to 20 consumers can be registered per stream '
  '(50 in some Regions with On-demand Advantage).'),
]


def practice_section():
    from practice import questions
    from sec_practice_kinesis import KINESIS_EXTRA
    blocks = [p('Sixteen questions, mostly on Kinesis Data Streams, from beginner to architect level. Open an answer after '
                'you have thought about it. Spark and Flink have their own sets below.'),
              *questions('kinesis-practice', PRACTICE + [KINESIS_EXTRA])]
    return ('kinesis-practice', 'Practice: Kinesis Data Streams', blocks)
