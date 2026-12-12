"""Phase 6: Amazon Data Firehose (brief section 9).

Facts: streaming/SOURCES.md, "Phase 6". Code:
  streaming_code/firehose_client     producer, unit-tested against an in-memory fake
  streaming_code/firehose_transform  Lambda handler, unit-tested
  streaming_code/firehose_config     CreateDeliveryStream requests, checked against the AWS service model
  streaming_code/spark_firehose      foreachBatch writer and the S3 reader, recorded on local Spark
  streaming_code/flink_firehose      PyFlink job, plan-checked
"""
import os

from ui import *
from ui import CODE_DIR

P6_VERIFIED = '12 December 2026'
FH = 'https://docs.aws.amazon.com/firehose/latest/dev'
API = 'https://docs.aws.amazon.com/firehose/latest/APIReference'
BOTO = 'https://docs.aws.amazon.com/boto3/latest/reference/services/firehose'
SPARK = 'https://archive.apache.org/dist/spark/docs/3.5.0/structured-streaming-programming-guide.html'
DBX = 'https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader'
FLINK = 'https://nightlies.apache.org/flink/flink-docs-release-1.20'
PYFLINK = 'PyFlink%20Reference.html'
KAFKA = 'Streaming%20Kafka%20Kinesis%20Reference.html'


def _src(folder, name):
    with open(os.path.join(CODE_DIR, folder, name), encoding='utf-8') as f:
        return f.read()


def _cfg(name):
    return code(_src('firehose_config', name + '.json'), 'schema', 'json', name + '.json')


def _nw(s):
    return f'<span style="white-space: nowrap;">{s}</span>'


# ---------------------------------------------------------------- 9.1 architecture

def _arch_svg():
    b = ''
    for i, (t, s) in enumerate([('Direct PUT', 'SDK, agents, AWS services'), ('Kinesis Data Streams', 'starts at LATEST'),
                                ('Amazon MSK', 'one topic per stream')]):
        y = 30 + i * 78
        b += box(10, y, 190, 56, t, s) + arrow(200, y + 28, 258, 136)
    b += (f'<rect x="262" y="20" width="440" height="232" rx="14" fill="#f6ede1" stroke="{RUST}" stroke-width="1.5"/>'
          + text(482, 48, 'Firehose stream (managed by AWS)', 14, RUST_DARK, weight='700'))
    b += box(278, 108, 112, 56, 'Transform', 'Lambda, optional', '#fffdf9', size=13)
    b += box(426, 108, 112, 56, 'Convert', 'Parquet or ORC', '#fffdf9', size=13)
    b += box(574, 108, 112, 56, 'Buffer', 'size or interval', '#fffdf9', size=13)
    b += arrow(390, 136, 424, 136) + arrow(538, 136, 572, 136)
    b += text(482, 200, 'retries, encryption, scaling, CloudWatch metrics') + text(482, 222, 'no replay, no joins, no windows')
    b += box(770, 40, 180, 62, 'Destination', 'S3, Redshift, Iceberg ...') + arrow(686, 126, 768, 78)
    b += box(770, 172, 180, 62, 'S3 error prefix', 'or backup bucket', '#fbe6d4', RUST) + arrow(686, 146, 768, 200)
    b += text(740, 150, 'failed')
    return svg(960, 270, 'Amazon Data Firehose data flow',
               'Direct PUT, Kinesis Data Streams or Amazon MSK feed a Firehose stream, which can transform records with '
               'Lambda, convert them to Parquet or ORC, buffer them, and deliver them to one destination. Failed records go to '
               'an S3 error prefix or backup bucket.', b)


BUFFER = [
 [_nw('S3, Iceberg, Redshift'), '1 to 128 MB (5)', '0 to 900 s (300)'],
 ['OpenSearch Service and Serverless', '1 to 100 MB (5)', '0 to 900 s (300)'],
 ['HTTP endpoint', '1 to 64 MB (5)', '0 to 900 s (60)'],
 ['Splunk', '1 to 5 MB (5)', '0 to 60 s (60)'],
 ['Snowflake', '1 to 128 MB (1)', '0 to 900 s (0)'],
 ['Datadog', '1 to 4 MB (4)', '0 to 900 s (60)'],
 ['S3 with Parquet or ORC conversion', '64 to 128 MB (128)', '0 to 900 s (300)'],
 ['Lambda transform (a separate buffer)', '0.2 to 3 MB (1)', '0 to 900 s (60)'],
]

ROLE_POLICY = """{
  "Version": "2012-10-17",
  "Statement": [
    {"Sid": "DeliverToS3", "Effect": "Allow",
     "Action": ["s3:AbortMultipartUpload", "s3:GetBucketLocation", "s3:GetObject", "s3:ListBucket",
                "s3:ListBucketMultipartUploads", "s3:PutObject"],
     "Resource": ["arn:aws:s3:::example-bank-lake", "arn:aws:s3:::example-bank-lake/*"]},
    {"Sid": "ReadSourceStream", "Effect": "Allow",
     "Action": ["kinesis:DescribeStream", "kinesis:GetShardIterator", "kinesis:GetRecords", "kinesis:ListShards"],
     "Resource": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions"},
    {"Sid": "InvokeTransform", "Effect": "Allow",
     "Action": ["lambda:InvokeFunction", "lambda:GetFunctionConfiguration"],
     "Resource": "arn:aws:lambda:ap-south-1:123456789012:function:firehose-transform:*"},
    {"Sid": "ReadGlueSchema", "Effect": "Allow",
     "Action": ["glue:GetTable", "glue:GetTableVersion", "glue:GetTableVersions"],
     "Resource": ["arn:aws:glue:ap-south-1:123456789012:catalog", "arn:aws:glue:ap-south-1:123456789012:database/bank",
                  "arn:aws:glue:ap-south-1:123456789012:table/bank/transactions"]},
    {"Sid": "WriteErrorLogs", "Effect": "Allow", "Action": ["logs:PutLogEvents"],
     "Resource": "arn:aws:logs:ap-south-1:123456789012:log-group:/aws/kinesisfirehose/*:log-stream:*"}
  ]
}"""

PRODUCER_POLICY = """{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": ["firehose:PutRecord", "firehose:PutRecordBatch"],
                 "Resource": "arn:aws:firehose:ap-south-1:123456789012:deliverystream/bank-txn-to-s3"}]
}"""


def architecture_section():
    blocks = [
     p('Amazon Data Firehose (formerly Amazon Kinesis Data Firehose) takes streaming records, holds them in a buffer for a '
       'short time, and writes them in batches to one destination. You create a <strong>Firehose stream</strong> (the API '
       'still says <em>delivery stream</em>) and AWS runs the rest: capacity, retries and delivery. There are no shards, '
       'consumers or checkpoints to manage.'),
     figure(_arch_svg(), 'One Firehose stream has one source and one destination. Transformation and format conversion are optional.'),
     callout('Why it is a delivery service, not a processing engine',
             'Firehose looks at records one at a time, or one Lambda batch at a time. It keeps no state between batches, so it '
             'cannot join streams, compute event-time windows or deduplicate, and consumers cannot read or replay data from '
             'it. Use Flink or Spark when results depend on more than one record, and Firehose when the job is "get these '
             'records into that store".', 'key'),
     h3('Sources'),
     table(['Source', 'How data arrives', 'What to know'], [
      [_nw('Direct PUT'), '<code>PutRecord</code> and <code>PutRecordBatch</code> from your code, the Kinesis Agent, Fluent Bit, '
       'or AWS services such as CloudWatch Logs, EventBridge, SNS, IoT and WAF logs',
       'Quotas apply per stream and scale up automatically under throttling, so producers must keep retrying. Data is kept '
       'for up to 24 hours if the destination is unavailable.'],
      [_nw('Kinesis stream'), 'Firehose reads the shards itself, starting at <code>LATEST</code>',
       'It shares the 2 MB/s and 5 calls/s per shard with other standard consumers. <code>PutRecord</code> calls to this '
       'Firehose stream are rejected. KPL records are de-aggregated. Several Firehose streams can read one data stream.'],
      [_nw('Amazon MSK'), 'Firehose reads one topic, on a provisioned or Serverless cluster with IAM access control',
       'The topic cannot be changed later. Up to 10 MB/s per partition; records up to 10 MB, or 6 MB with Lambda. MSK '
       'Serverless cannot feed an Iceberg destination. For self-managed Kafka, use Spark, Flink or Kafka Connect.'],
     ]),
     note('The API also lists <code>DatabaseAsSource</code> (change data capture from a database). AWS describes it as a '
          'preview that may change, so it is not used here.'),
     h3('Buffering'),
     p('Firehose delivers when the buffer reaches its <strong>size</strong> or its <strong>interval</strong>, whichever comes '
       'first. A quiet stream is driven by the interval and a busy one by the size. With 128 MB / 300 s, a stream of 0.5 MB/s '
       'fills the buffer in 256 s, so the size wins. At 0.1 MB/s the interval wins, and each file holds about 30 MB before '
       'compression.'),
     table(['Destination', 'Size range (default)', 'Interval range (default)'], BUFFER),
     ul(['Both values are hints. If delivery falls behind, Firehose raises the buffer size on its own to catch up.',
         'An interval of 0 (zero buffering) delivers within a few seconds. It does not work with S3 backup or dynamic '
         'partitioning. On S3, intervals below 60 s use multipart uploads, which raises request costs.',
         'With a Kinesis or MSK source, the hint applies per shard or partition, so 50 shards can mean 50 small files per '
         'interval. With dynamic partitioning it applies per stream or topic.',
         'The AWS pages disagree on the lowest interval: the buffering page says 0 s and the quotas page says 60 s. Check '
         'what your Region accepts before you depend on it.']),
     h3('Transformation, format conversion and compression'),
     ul(['<strong>Lambda transformation</strong> runs first and can change, drop or reject each record. See '
         '<a href="#firehose-lambda">Firehose Lambda Transformation</a>.',
         '<strong>Record format conversion</strong> turns JSON into Parquet or ORC. It works only with the S3 destination, '
         'reads the schema from a <strong>Glue Data Catalog</strong> table, and needs a buffer of at least 64 MB. Other input '
         'such as CSV must become JSON in Lambda first, and JSON arrays are rejected.',
         '<strong>Compression</strong> for S3 is GZIP, ZIP, Snappy or Hadoop-compatible Snappy. With format conversion, set '
         '<code>CompressionFormat</code> to <code>UNCOMPRESSED</code>; the Parquet or ORC serializer compresses the data itself.']),
     callout('A conversion failure can stop delivery',
             'Records that do not fit the schema go to the error prefix. If Firehose cannot write those errors, it retries '
             'without end and the stream stops delivering. Alarm on <code>FailedConversion.Records</code> and on data freshness.', 'warn'),
     _cfg('kinesis_to_parquet'),
     h3('S3 prefixes and dynamic partitioning'),
     p('By default, objects go under <code>YYYY/MM/dd/HH/</code> using UTC <em>arrival</em> time. Set a custom prefix so query '
       'engines can skip data:'),
     table(['Expression', 'Example', 'Use'], [
      [_nw('timestamp'), '<code>dt=!{timestamp:yyyy-MM-dd}/<wbr>hour=!{timestamp:HH}/</code>', 'Hive-style partitions by arrival time. No extra charge. <code>CustomTimeZone</code> changes the zone.'],
      [_nw('jq query'), '<code>channel=<wbr>!{partitionKeyFromQuery:channel}/</code>', 'Dynamic partitioning on fields of the JSON record (jq 1.6, up to 50 keys).'],
      [_nw('Lambda keys'), '<code>event_date=<wbr>!{partitionKeyFromLambda:event_date}/</code>', 'Dynamic partitioning on keys your function returns, for example a date taken from <code>event_time</code>.'],
      [_nw('error type'), '<code>errors/<wbr>!{firehose:error-output-type}/</code>', 'Only in <code>ErrorOutputPrefix</code>, and required there as soon as that prefix contains an expression.'],
     ]),
     ul(['Dynamic partitioning must be enabled when the stream is created and cannot be turned off later. An error prefix is mandatory.',
         'The default limit is 500 active partitions (2,500 on request). Records beyond it go to the error prefix as '
         '<code>activePartitionExceeded</code>. Partition on fields with few values: a date or channel, never an account id.',
         'Each partition has its own buffer, so more partitions mean smaller files and delivery delays of up to 1.5 times the interval.',
         'One Firehose record gets one set of keys. If producers pack several JSON objects into a record, turn on the '
         '<code>RecordDeAggregation</code> processor (up to 500 objects per record).']),
     h3('Failures, retries and backup'),
     p('Firehose retries delivery itself. What happens when retries run out depends on where the failure is:'),
     table(['Failure', 'What Firehose does'], [
      [_nw('S3 unavailable'), 'Retries for up to 24 hours with Direct PUT, then the data is lost. With Kinesis or MSK it retries until the source\'s retention ends.'],
      [_nw('Lambda error'), 'Retries the invocation 3 times by default, then writes the batch to <code>processing-failed/</code>.'],
      [_nw('Conversion error'), 'Writes the record to <code>format-conversion-failed/</code>.'],
      [_nw('Other destination'), 'Retries for the configured duration, then writes the data or a manifest to the S3 bucket. See <a href="#firehose-destinations">the destinations</a>.'],
      [_nw('Backup fails too'), 'Delivery pauses.'],
     ]),
     ul(['<strong>Source record backup</strong> (<code>S3BackupMode: Enabled</code>) keeps every untransformed record under a second '
         'prefix. It is the safest way to recover from a bad transformation. It cannot be turned off once enabled, and it is available for '
         'Direct PUT and Kinesis sources.',
         'Files in an error prefix are not redelivered. Plan a re-drive job: read them, fix the cause, and send them again.',
         'Delivery is <strong>at least once</strong>. AWS says its own delivery retries can create duplicates for every '
         'destination except S3, Iceberg tables and Snowflake. Producer retries can create duplicates everywhere.']),
     h3('Encryption and IAM'),
     ul(['Data is encrypted in transit with TLS. For Direct PUT, turn on server-side encryption with an AWS owned key or your own '
         'KMS key. With a Kinesis source, encrypt the data stream; Firehose decrypts as it reads and buffers in memory.',
         'To encrypt S3 objects with your own KMS key, set <code>EncryptionConfiguration</code> and add <code>kms:Decrypt</code> and '
         '<code>kms:GenerateDataKey</code> to the role.',
         'Firehose assumes a role that trusts <code>firehose.amazonaws.com</code>. Keep only the statements your stream uses:']),
     code(ROLE_POLICY, 'static', 'json', 'firehose-role-policy.json'),
     p('Producers need only the two write actions, on one stream:'),
     code(PRODUCER_POLICY, 'static', 'json', 'producer-policy.json'),
     h3('Monitoring and delivery latency'),
     table(['Metric', 'Meaning', 'Alarm when'], [
      [_nw('<code>DeliveryToS3.DataFreshness</code>'), 'Age of the oldest record not delivered yet', 'Above your buffer interval plus a margin'],
      [_nw('<code>ThrottledRecords</code>'), 'Direct PUT records rejected because a quota was reached', 'Above 0 for several periods'],
      [_nw('<code>IncomingBytes</code>,<br><code>IncomingRecords</code>'), 'Volume arriving', 'Close to <code>BytesPerSecondLimit</code> or <code>RecordsPerSecondLimit</code>; or zero when there should be traffic'],
      [_nw('<code>ExecuteProcessing.Success</code>'), 'Lambda invocations that succeeded, compared with all invocations', 'Below 1'],
      [_nw('<code>FailedConversion.Records</code>'), 'Records that could not be converted', 'Above 0'],
      [_nw('<code>PartitionCountExceeded</code>'), 'More active partitions than the limit', 'Above 0'],
      [_nw('<code>KinesisMillisBehindLatest</code>'), 'How far Firehose is behind its Kinesis source', 'Rising'],
     ]),
     p('End-to-end latency is roughly the Lambda buffer, plus the destination buffer, plus the delivery itself. With the defaults '
       '(60 s and 300 s), a record can take about six minutes to appear in S3. If seconds matter, use Lambda or Flink on '
       'Kinesis Data Streams, or a destination that suits zero buffering.'),
     h3('Cost'),
     ul(['Direct PUT and Kinesis sources are billed per GB, with <strong>each record rounded up to 5 KB</strong>. One million '
         '200-byte events are 0.19 GB of data but are billed as 4.8 GB. Packing several newline-separated events into one record '
         'avoids this; Lambda and dynamic partitioning then see one combined record. An MSK source has no 5 KB rounding.',
         'Format conversion, dynamic partitioning (per GB, per object and per jq hour) and VPC delivery are charged on top, as are '
         'Lambda, S3 requests, KMS and CloudWatch Logs.',
         'Larger buffers mean fewer S3 requests and cheaper queries, at the price of latency. Rates differ by Region, so price '
         'your own volume on the AWS pricing page.']),
     refs([('What is Amazon Data Firehose?', FH + '/what-is-this-service.html'),
           ('Choose source and destination', FH + '/create-name.html'),
           ('Configure source settings', FH + '/configure-source.html'),
           ('Configure buffering hints', FH + '/buffering.html'),
           ('Data delivery', FH + '/basic-deliver.html'),
           ('Quotas', FH + '/limits.html'),
           ('Convert input data format', FH + '/record-format-conversion.html'),
           ('Dynamic partitioning', FH + '/dynamic-partitioning.html'),
           ('Custom prefixes for S3 objects', FH + '/s3-prefixes.html'),
           ('Data protection', FH + '/encryption.html'),
           ('Controlling access', FH + '/controlling-access.html'),
           ('Monitoring with CloudWatch metrics', FH + '/monitoring-with-cloudwatch-metrics.html'),
           ('Pricing', 'https://aws.amazon.com/firehose/pricing/')], P6_VERIFIED),
    ]
    return ('firehose-architecture', 'Firehose Architecture, Buffering and Delivery', blocks)


# ---------------------------------------------------------------- 9.2 destinations

def _redshift_svg():
    b = box(10, 40, 150, 60, 'Producers') + arrow(160, 70, 218, 70)
    b += box(220, 40, 150, 60, 'Firehose', 'buffer') + arrow(370, 70, 458, 70) + text(414, 58, '1. write')
    b += box(460, 40, 170, 60, 'S3 staging', 'objects stay there') + arrow(630, 70, 758, 70) + text(694, 58, '3. load')
    b += box(760, 40, 180, 60, 'Redshift table')
    b += (f'<path d="M295,100 L295,145 L850,145 L850,102" fill="none" stroke="{RUST_DARK}" stroke-width="1.8" '
          'marker-end="url(#ah)"/>') + text(572, 168, '2. Firehose issues COPY; failed loads are listed in a manifest under errors/')
    return svg(960, 185, 'Firehose delivery to Amazon Redshift through S3',
               'Firehose writes a buffered object to S3, then issues a COPY command and Redshift loads the object from S3 into the table.', b)


DEST = [
 [_nw('Amazon S3'), 'Writes objects directly', 'IAM role', 'Up to 24 h, or the source\'s retention', 'No'],
 [_nw('Amazon Redshift'), 'S3 object, then <code>COPY</code>', 'Database user, or Secrets Manager', '0 to 7,200 s (3,600)', 'Yes'],
 ['OpenSearch Service', 'Bulk index requests', 'IAM role', '0 to 7,200 s (300)', 'Yes'],
 ['OpenSearch Serverless', 'Bulk requests to a collection', 'IAM role and a data access policy', '0 to 7,200 s (300)', 'Yes'],
 [_nw('Iceberg tables'), 'Commits to tables in the Glue catalog', 'IAM role', '0 to 7,200 s (300)', 'No'],
 [_nw('Snowflake'), 'Loads rows into a table', 'Key pair, or Secrets Manager', '0 to 7,200 s (60)', 'No'],
 [_nw('Splunk'), 'HTTP Event Collector (HEC)', 'HEC token, or Secrets Manager', '0 to 7,200 s (set it)', 'Yes'],
 [_nw('HTTP endpoint'), 'HTTPS POST of a JSON batch', 'Access key, or Secrets Manager', '0 to 7,200 s (set it)', 'Yes'],
]


def destinations_section():
    checker, checked = recorded('firehose_config', 'check_configs.py')
    blocks = [
     p('A Firehose stream delivers to one destination. To reach two, put a Kinesis data stream in front and attach two Firehose '
       'streams to it. These are the main destinations AWS supports natively:'),
     table(['Destination', 'How data gets there', 'Authentication', 'Retry duration (default)', 'Can Firehose retries duplicate?'], DEST),
     p('Every destination other than S3 also needs an S3 bucket in its configuration, for staging (Redshift) or for failed and '
       'backup data. The API reference gives no default retry duration for Splunk and HTTP endpoints, so set one.'),
     callout('Not a Firehose destination',
             'DynamoDB, RDS, Aurora, PostgreSQL, MySQL, Kafka, MSK, Kinesis Data Streams, SQS and BigQuery are not native '
             'destinations. An HTTP endpoint in front of your own service can work, but then your service owns the writes. '
             'For databases, use Lambda, Spark or Flink.', 'warn'),
     p('The configurations on this page are complete <code>CreateDeliveryStream</code> requests. Save one to a file and run '
       '<code>aws firehose create-delivery-stream --cli-input-json file://redshift.json</code>. Account ids, buckets and '
       'names are examples, and a running stream costs money. This script checks them offline, which catches a misspelt or misplaced field '
       'before you deploy:'),
     code(checker, 'recorded', 'python', 'check_configs.py'),
     out(checked, 'Recorded output'),
     h3('Amazon S3'),
     ul(['<strong>Flow:</strong> records are concatenated into objects under your prefix, named with the stream name, version, time and a UUID.',
         '<strong>Add a newline after every record</strong>, in the producer, in Lambda, or with the '
         '<code>AppendDelimiterToRecord</code> processor. Without it, JSON objects run together on one line and Athena and Spark misread the file.',
         '<strong>Backup:</strong> raw records under a second prefix. Failed transformations and conversions go to the error prefix.',
         '<strong>Limits:</strong> no compaction and no updates. Many small files are the usual problem.',
         '<strong>Cost:</strong> ingestion plus S3 requests and storage.']),
     p('This example partitions by event date, with keys from the <a href="#firehose-lambda">Lambda function</a> (set its '
       '<code>PARTITION_KEYS</code> variable to <code>true</code>), and backs up the raw records:'),
     _cfg('s3_partitioned'),
     h3('Amazon Redshift (through S3)'),
     figure(_redshift_svg(), 'Redshift loads files in bulk far faster than it inserts single rows, so Firehose stages each batch in S3 and then runs COPY.'),
     ul(['<strong>Flow:</strong> Firehose writes an object to S3, then issues <code>COPY</code>. Provisioned clusters and Serverless workgroups are supported.',
         '<strong>Authentication:</strong> a database user with <code>INSERT</code> on the table, best kept in Secrets Manager. The role also needs access to the secret.',
         '<strong>Network:</strong> the cluster or workgroup must be publicly accessible and allow the Firehose IP range of the '
         'Region. Clusters with enhanced VPC routing are not supported.',
         '<strong>Retry:</strong> COPY is retried every 5 minutes until the retry duration ends (1 hour by default). Firehose then skips the batch and lists its '
         'files in a manifest under <code>errors/</code> for a manual load.',
         '<strong>Staging files:</strong> GZIP or uncompressed, matched by <code>GZIP</code> in the COPY options. They stay in S3, so add a lifecycle rule.',
         '<strong>Duplicates:</strong> COPY only appends. Load a staging table, then <code>MERGE</code> into the final table on <code>transaction_id</code>.',
         '<strong>Cost:</strong> Firehose, the S3 staging files and Redshift compute for each COPY. Larger buffers mean fewer COPY commands.']),
     _cfg('redshift'),
     note('If your data already arrives in a Kinesis data stream or MSK topic, compare this with Redshift streaming ingestion, which reads the '
          'stream into a materialized view without S3 staging.'),
     h3('Amazon OpenSearch Service'),
     ul(['<strong>Flow:</strong> bulk index requests. Each record must be one UTF-8 JSON object on one line.',
         '<strong>Index rotation:</strong> none, hourly, daily, weekly or monthly. Firehose appends the time to the index name, so use an index '
         'template for mappings.',
         '<strong>Document ids:</strong> generated by Firehose (the default) or by OpenSearch, which AWS recommends for write-heavy loads. '
         'There is no option to use your own field, so a resent record becomes a second document.',
         '<strong>Backup:</strong> failed documents only, or all documents. Failures go to <code>AmazonOpenSearchService_failed/</code>.',
         '<strong>Network:</strong> public or VPC domains. VPC delivery needs subnets and security groups and has its own charges.',
         '<strong>Cost:</strong> the domain usually costs more than Firehose. Keep all data in S3 and only recent data in the index.']),
     _cfg('opensearch'),
     h3('Amazon OpenSearch Serverless'),
     ul(['Same flow, but the target is a <strong>collection endpoint</strong> and there is no index rotation setting.',
         'IAM permission alone is not enough: add the Firehose role to the collection\'s <strong>data access policy</strong>, and allow '
         'access in its network policy.',
         'You pay for OpenSearch capacity as well as Firehose, so check the minimum capacity charge before you create a collection.']),
     _cfg('opensearch_serverless'),
     h3('Apache Iceberg tables'),
     ul(['<strong>Flow:</strong> Firehose commits batches to Iceberg tables registered in the Glue Data Catalog, either in your own bucket or in S3 Tables.',
         '<strong>Mapping:</strong> top-level JSON fields must match column names and types. Extra fields are skipped, and each Firehose record '
         'must hold exactly one JSON object.',
         '<strong>Updates and deletes:</strong> set <code>UniqueKeys</code> for the table and choose insert, update or delete per record '
         'with a jq expression or Lambda. The example is append-only, which lets Firehose raise throughput automatically.',
         '<strong>Backup:</strong> an S3 bucket for failed records is required.',
         '<strong>Limits:</strong> plan compaction, because frequent commits create small files. The automatic table creation and schema '
         'evolution settings are marked as preview.',
         '<strong>Cost:</strong> a higher per-GB rate than S3 delivery, plus compaction.']),
     _cfg('iceberg'),
     h3('HTTP endpoint'),
     ul(['<strong>Flow:</strong> Firehose sends <code>POST</code> requests with a JSON body: a <code>requestId</code>, a <code>timestamp</code> '
         'and base64 <code>records</code>. The key arrives in the <code>X-Amz-Firehose-Access-Key</code> header.',
         '<strong>Success</strong> is only an HTTP 200 response whose JSON body repeats the <code>requestId</code>. Other codes are retried, with one exception: '
         '<strong>413 is a permanent failure and the batch is not sent to the error bucket</strong>, so it is lost. Accept requests at least as large as your buffer size.',
         '<strong>Duplicates:</strong> <code>X-Amz-Firehose-Request-Id</code> stays the same across retries of a request, so the receiver '
         'can use it to ignore repeats.',
         '<strong>Limits:</strong> HTTPS only. Set a retry duration and monitor <code>DeliveryToHttpEndpoint.DataFreshness</code>.',
         '<strong>Cost:</strong> Firehose ingestion plus whatever the endpoint runs on.']),
     _cfg('http_endpoint'),
     h3('Third-party destinations'),
     p('Most partners are configured like an HTTP endpoint: choose the partner, its URL and an API key (or a Secrets Manager secret), and an '
       'S3 bucket for failed data.'),
     table(['Partner', 'Typical use', 'Notes'], [
      ['Splunk', 'Security and log search', 'Uses the HTTP Event Collector with acknowledgements. Raw or Event endpoint. Buffer at most 5 MB and 60 s.'],
      ['Snowflake', 'Warehouse tables', 'Key-pair authentication. Buffering defaults to 0 s. Not available in every Region.'],
      ['MongoDB Atlas', 'Documents', 'Delivered to an API Gateway URL backed by a Lambda function that writes to Atlas.'],
      ['Datadog, New Relic, Dynatrace, Splunk Observability Cloud, Grafana Cloud', 'Metrics and logs', 'Choose the endpoint for your account\'s region and data type.'],
      ['Coralogix, Elastic, Honeycomb, LogicMonitor, Logz.io, Sumo Logic', 'Logs and events', 'Buffer limits differ: Elastic uses 1 MB, Honeycomb defaults to 15 MB.'],
     ]),
     refs([('Configure destination settings', FH + '/create-destination.html'),
           ('Data delivery', FH + '/basic-deliver.html'),
           ('Handle delivery failures', FH + '/retry.html'),
           ('CreateDeliveryStream', API + '/API_CreateDeliveryStream.html'),
           ('Redshift destination (API)', API + '/API_RedshiftDestinationConfiguration.html'),
           ('OpenSearch destination (API)', API + '/API_AmazonopensearchserviceDestinationConfiguration.html'),
           ('Iceberg destination', FH + '/apache-iceberg-destination.html'),
           ('Iceberg considerations', FH + '/apache-iceberg-considerations.html'),
           ('HTTP endpoint request and response format', FH + '/httpdeliveryrequestresponse.html'),
           ('Deliver to a VPC', FH + '/vpc.html')], P6_VERIFIED),
    ]
    return ('firehose-destinations', 'Firehose Destinations', blocks)


# ---------------------------------------------------------------- 9.3 producers

PUT_ONE = '''
import json
import boto3

firehose = boto3.client("firehose", region_name="ap-south-1")       # credentials: the IAM role
event = {"transaction_id": "T1", "account_id": "A-101", "transaction_amount": 250.0, "currency": "INR"}
resp = firehose.put_record(
    DeliveryStreamName="bank-txn-to-s3",
    Record={"Data": (json.dumps(event) + "\\n").encode("utf-8")})   # newline-delimited JSON
print(resp["RecordId"])
'''

ALARMS = '''
import boto3

STREAM = "bank-txn-to-s3"
TOPIC = "arn:aws:sns:ap-south-1:123456789012:data-alerts"
cw = boto3.client("cloudwatch", region_name="ap-south-1")


def alarm(name, metric, statistic, threshold, periods):
    cw.put_metric_alarm(
        AlarmName=f"{STREAM}-{name}", Namespace="AWS/Firehose", MetricName=metric,
        Dimensions=[{"Name": "DeliveryStreamName", "Value": STREAM}],
        Statistic=statistic, Period=300, EvaluationPeriods=periods, Threshold=threshold,
        ComparisonOperator="GreaterThanThreshold", TreatMissingData="notBreaching", AlarmActions=[TOPIC])


alarm("stale", "DeliveryToS3.DataFreshness", "Maximum", 900, 2)     # oldest undelivered record over 15 min
alarm("throttled", "ThrottledRecords", "Sum", 0, 3)                 # producers are being throttled
'''


def producers_section():
    src, out_text = run_tested('firehose_client', 'producer.py')
    blocks = [
     p('For a Direct PUT stream, producers call <code>PutRecord</code> for one record or <code>PutRecordBatch</code> for up to 500. '
       'Use the batch call for anything beyond a trickle: it needs far fewer requests.'),
     code(PUT_ONE.strip('\n'), 'static', 'python', 'put_one.py'),
     table(['Limit', 'Value'], [
      ['Record size', '1,000 KiB before base64 encoding'],
      ['PutRecordBatch', '500 records or 4 MiB per request, whichever is reached first; cannot be raised'],
      ['Direct PUT in us-east-1, us-west-2, eu-west-1', '500,000 records/s, 2,000 requests/s and 5 MiB/s per stream'],
      ['Direct PUT in other Regions, including Mumbai', '100,000 records/s, 1,000 requests/s and 1 MiB/s per stream'],
     ]),
     p('The stream quotas are starting points. Firehose raises them under sustained throttling, provided producers keep retrying. You can also request an increase.'),
     callout('PutRecordBatch can return HTTP 200 with failed records',
             'boto3 raises no exception for a partial failure. Check <code>FailedPutCount</code>. <code>RequestResponses</code> is in the '
             'same order as your records, and failed entries have an <code>ErrorCode</code>. Resend only those: resending the whole '
             'batch creates duplicates.', 'warn'),
     code(src, 'tested', 'python', 'producer.py'),
     out(out_text),
     ul(['The first request had 8 records and 2 failed; the retry sent those 2 and 1 failed; the last request sent 1. That is 11 record '
         'sends for 8 events, not 24.',
         'Nothing was in S3 until the 60-second interval passed. A successful put means <em>Firehose has the record</em>, not that the destination has it.',
         'This run uses an in-memory fake that follows the documented limits, response shape and buffering. Thirteen unit tests cover the code; it has not been run against AWS.']),
     h3('Retries and duplicates'),
     p('If a request times out, the producer cannot tell whether Firehose accepted it. A retry is right, but it may duplicate data. Firehose '
       'has no idempotent put, so give every event a stable id such as <code>transaction_id</code> and deduplicate at the destination.'),
     h3('Authentication'),
     p('Create the client without keys and let boto3 find the IAM role of the EC2 instance, ECS task, EKS pod or Lambda function. The role needs '
       'only the two actions in the <a href="#firehose-architecture">producer policy</a>. If the stream is encrypted with your own KMS key, the caller '
       'needs permissions on that key as well.'),
     h3('Monitoring delivery failures'),
     p('A producer cannot see delivery problems, because they happen after its call has returned. Watch three places: CloudWatch metrics, the '
       'stream\'s error log group (turn on <code>CloudWatchLoggingOptions</code>), and the S3 error prefix.'),
     code(ALARMS.strip('\n'), 'static', 'python', 'alarms.py'),
     refs([('boto3 put_record', BOTO + '/client/put_record.html'),
           ('boto3 put_record_batch', BOTO + '/client/put_record_batch.html'),
           ('PutRecordBatch (API)', API + '/API_PutRecordBatch.html'),
           ('Writing with the AWS SDK', FH + '/writing-with-sdk.html'),
           ('Quotas', FH + '/limits.html'),
           ('CloudWatch metrics best practices', FH + '/firehose-cloudwatch-metrics-best-practices.html')], P6_VERIFIED),
    ]
    return ('firehose-producers', 'Writing to Firehose with boto3', blocks)


# ---------------------------------------------------------------- 9.4 Lambda

def lambda_section():
    src, out_text = run_tested('firehose_transform', 'transform.py')
    blocks = [
     p('Firehose can call a Lambda function to transform records before delivery, without a separate consumer. It sends a '
       'batch of base64-encoded records and expects every one of them back with a result:'),
     table(['Result', 'Meaning', 'Where the record goes'], [
      ['<code>Ok</code>', 'Transformed, or passed through', 'The destination'],
      ['<code>Dropped</code>', 'Removed on purpose, such as test traffic', 'Nowhere. Counted as processed successfully'],
      ['<span style="white-space: nowrap;"><code>ProcessingFailed</code></span>', 'Could not be processed', 'The <code>processing-failed</code> folder in S3, with the original data and the error'],
     ]),
     p('Each returned record must have the same <code>recordId</code> it arrived with, a <code>result</code>, and base64 '
       '<code>data</code>. A changed id counts as a failure. This handler decodes, parses, validates, cleans, adds '
       'derived columns and masks personal data:'),
     code(src, 'tested', 'python', 'transform.py'),
     p('The sample input is <code>SAMPLES</code> above, sent as one Firehose event: a valid record with untidy values, a valid USD record, a health '
       'check with status TEST, a record without an amount, a negative amount, and truncated JSON.'),
     out(out_text, 'Output: log lines, then the returned records'),
     ul(['<code>r1</code>: spaces are trimmed, the currency is upper case, the time is converted from IST to UTC, the card number and email are '
         'masked, and <code>event_date</code>, <code>amount_band</code> and <code>firehose_arrival_time</code> are added.',
         '<code>r3</code> is dropped. <code>r4</code>, <code>r5</code> and <code>r6</code> fail with a reason in the log. The log never contains the payload, '
         'because it may hold personal data.',
         'One bad record does not fail the batch. If the function raises an exception or times out instead, Firehose retries the <em>whole</em> batch and then '
         'writes it to <code>processing-failed</code>.']),
     callout('Masking does not reach the raw copies',
             'Source record backup and the <code>processing-failed</code> folder hold the original, unmasked data. Encrypt those prefixes, restrict '
             'access and set a short lifecycle rule.', 'warn'),
     note('This handler is for Direct PUT and Kinesis sources. With an Amazon MSK source the payload is in <code>kafkaRecordValue</code> instead of '
          '<code>data</code>, so the function must read and return that field.'),
     h3('Limits and settings'),
     ul(['Request and response are each limited to 6 MB, including base64. If the function adds many fields, lower the Lambda buffer size '
         '(0.2 to 3 MB; 1 MB by default).',
         'An invocation can run for up to 5 minutes. The default timeout of a new Lambda function is 3 seconds, which is often too short, so raise it.',
         'Firehose retries a failed invocation 3 times by default (<code>NumberOfRetries</code>).',
         'Point Firehose at a version or alias (<code>:live</code>) rather than <code>$LATEST</code>, so that a deployment is a deliberate switch.',
         'Monitor <code>ExecuteProcessing.Success</code> and <code>SucceedProcessing.Records</code> in Firehose, and errors, duration and throttles in Lambda.']),
     refs([('Transform source data in Amazon Data Firehose', FH + '/data-transformation.html'),
           ('Required parameters for data transformation', FH + '/data-transformation-status-model.html'),
           ('Handle failure in data transformation', FH + '/data-transformation-failure-handling.html'),
           ('Partitioning keys from Lambda', FH + '/dynamic-partitioning-partitioning-keys.html')], P6_VERIFIED),
    ]
    return ('firehose-lambda', 'Firehose Lambda Transformation', blocks)


# ---------------------------------------------------------------- 9.5 Spark

KINESIS_TO_FH = '''
"""Kinesis Data Streams -> Spark (EMR) -> Firehose -> S3. For Kafka, change only the source."""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = SparkSession.builder.appName("kinesis-to-firehose").getOrCreate()
spark.sparkContext.addPyFile("s3://example-bank-jobs/firehose_writer.py")
from firehose_writer import writer                                  # noqa: E402  (shipped by addPyFile)

raw = (spark.readStream.format("aws-kinesis")                       # the EMR connector
       .option("kinesis.region", "ap-south-1")
       .option("kinesis.streamName", "bank-transactions")
       .option("kinesis.endpointUrl", "https://kinesis.ap-south-1.amazonaws.com")
       .option("kinesis.startingPosition", "TRIM_HORIZON")          # only used when there is no checkpoint
       .option("kinesis.consumerType", "GetRecords")
       .load())

schema = "transaction_id STRING, account_id STRING, transaction_amount DECIMAL(18,2), currency STRING, event_time TIMESTAMP"
txn = (raw.select(F.from_json(F.col("data").cast("string"), schema).alias("t"))
       .select("t.*")
       .where("transaction_id IS NOT NULL AND transaction_amount > 0"))

query = (txn.writeStream
         .foreachBatch(writer("bank-txn-to-s3"))
         .option("checkpointLocation", "s3://example-bank-jobs/checkpoints/kinesis-to-firehose/")
         .trigger(processingTime="60 seconds")
         .start())
query.awaitTermination()
'''


def spark_section():
    src, out_text = recorded('spark_firehose', 'to_firehose_local.py')
    blocks = [
     p('The flow is Kafka or Kinesis, then Structured Streaming, then <code>foreachBatch</code>, then Firehose, then S3. '
       '<strong>Spark has no built-in Firehose sink</strong>, so your code calls <code>PutRecordBatch</code> with boto3.'),
     callout('First ask whether you need Firehose here',
             'If Spark already processes the data and the target is S3, writing Parquet, Delta or Iceberg from Spark is simpler, avoids the '
             'Firehose charge and can be exactly-once. Send to Firehose when another team owns that stream, or when the target is one '
             'Firehose manages well, such as Splunk or an HTTP endpoint.', 'key'),
     h3('The writer'),
     code(_src('spark_firehose', 'firehose_writer.py'), 'local-spark-firehose', 'python', 'firehose_writer.py'),
     table(['Concern', 'How the writer handles it'], [
      [_nw('Driver memory'), '<code>foreachPartition</code> runs on the executors. Never <code>collect()</code> a micro-batch to loop over it on the driver.'],
      [_nw('Client'), 'Created inside the partition function. A boto3 client cannot be pickled and sent from the driver.'],
      [_nw('Batching'), 'Requests are built while iterating, so a task holds at most 500 records or 4 MiB at a time.'],
      [_nw('Partial failures'), 'Only records with an <code>ErrorCode</code> are sent again.'],
      [_nw('Retries'), 'Bounded, with jitter. After the last attempt the task fails. Spark may retry the task (4 attempts by default on a cluster), then the query stops.'],
      [_nw('Throughput'), 'Every partition sends at the same time. Reduce the number of partitions if the sum exceeds the stream quota.'],
      [_nw('IAM'), 'The executor role (EMR instance profile, EMR Serverless job role or Glue job role) needs <code>firehose:PutRecordBatch</code>.'],
     ]),
     h3('Failure and restart (tested locally)'),
     p('This run uses the Kafka chapter\'s sample events and a file-backed stand-in for Firehose. A <code>!</code> marks a record the stand-in '
       'rejected. Requests carry two records so that one micro-batch needs several.'),
     code(src, 'local-spark-firehose', 'python', 'to_firehose_local.py'),
     out(out_text),
     ul(['In run 1, T2 is throttled once and sent again alone. Later Firehose is unavailable for T7, the writer gives up after three attempts, '
         'and the micro-batch fails. Only micro-batch 0 is committed.',
         'In run 2, Spark reads the checkpoint and repeats micro-batch 1 from the beginning. T6 and T1 were already delivered, so they are now delivered twice.',
         'No record was lost, but there are 10 deliveries for 7 transactions. T1 appears three times because the topic itself also contained a producer retry of T1.']),
     callout('The limits of idempotency',
             'The checkpoint guarantees that each micro-batch is processed <strong>at least once</strong>. <code>batch_id</code> does not help here, because '
             'Firehose cannot record which batches it has seen. Exactly-once from Spark into Firehose is not possible. Deduplicate on a '
             'business key after S3, as in <a href="#firehose-readers">the reader below</a>.', 'warn'),
     h3('On EMR with a Kinesis source'),
     code(KINESIS_TO_FH.strip('\n'), 'static', 'python', 'kinesis_to_firehose.py'),
     p('Operate it like any streaming query: keep the checkpoint on S3, use a new checkpoint if you change the source, and alarm on both the query\'s '
       'progress and the Firehose freshness metric. While a query is down, the source\'s retention clock keeps running.'),
     refs([('Using foreach and foreachBatch', SPARK + '#using-foreach-and-foreachbatch'),
           ('PutRecordBatch (API)', API + '/API_PutRecordBatch.html'),
           ('Spark structured streaming Kinesis connector on EMR',
            'https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-spark-structured-streaming-kinesis.html')], P6_VERIFIED),
    ]
    return ('firehose-spark', 'PySpark to Firehose', blocks)


# ---------------------------------------------------------------- 9.6 Flink

def flink_section():
    _, plan = recorded('flink_firehose', 'check_plan.py')
    blocks = [
     p('Flink has an official Firehose sink, <code>KinesisFirehoseSink</code>, from the Apache Flink project. The flow is Kafka or '
       'Kinesis, then Flink, then Firehose, then S3. Flink does the work that needs state (deduplication, event-time windows) and Firehose handles files and delivery.'),
     table(['Flink', 'Java connector', 'JAR for Python and SQL'], [
      ['1.20', '<code>flink-connector-aws-kinesis-firehose</code> 5.1.0-1.20', '<code>flink-sql-connector-aws-kinesis-firehose</code> 5.1.0-1.20'],
      ['2.x', 'the 6.0.x-2.0 releases', 'Check the connector page for your exact Flink version before you upgrade'],
     ]),
     p(f'This job reuses the processing from the <a href="{PYFLINK}">PyFlink reference</a> and sends three streams to three Firehose streams: '
       'one-minute totals, rejected records and late records.'),
     code(_src('flink_firehose', 'firehose_job.py'), 'plan', 'python', 'firehose_job.py'),
     out(plan, 'Recorded plan check'),
     p('The three <code>Sink: Writer</code> operators are the Firehose sinks. There is no committer operator, because this sink has no transactions. '
       'The same sink in SQL, with a Kinesis source, is on this page in <a href="#flink-kinesis">Apache Flink with Kinesis</a>.'),
     h3('Delivery semantics and retries'),
     ul(['The sink is <strong>at least once</strong>. It extends Flink\'s <code>AsyncSinkBase</code>, whose documentation says it is designed to take part in '
         'checkpointing to provide at-least-once semantics. The Firehose connector page itself does not state a guarantee.',
         'This holds only with <strong>checkpointing enabled</strong>. Records still in the sink\'s buffer are saved in the checkpoint.',
         'After a failure, Flink restores the last checkpoint and sends again everything after it. Records that Firehose had already accepted arrive twice. '
         'With a 60-second checkpoint interval, expect a minute or more of repeats.',
         'Setting <code>CheckpointingMode.EXACTLY_ONCE</code> covers Flink\'s own state. It does not make the Firehose output exactly-once.',
         'With <code>fail_on_error</code> false (the default), records that Firehose rejects go back into the queue and are sent again. With true, a rejected record fails the job.']),
     table(['Setting', 'Default', 'Advice'], [
      [_nw('max_batch_size'), '500', 'The PutRecordBatch limit. Do not raise it.'],
      [_nw('max_batch_size_in_bytes'), '4 MiB', 'Also the API limit.'],
      [_nw('max_record_size_in_bytes'), '1,000 KiB', 'A larger record fails the job, so filter or shorten such records first.'],
      [_nw('max_time_in_buffer_ms'), '5000', 'How long a part-filled batch waits. It adds to Firehose\'s own buffering.'],
      [_nw('max_in_flight_requests'), '50', 'Requests sent in parallel. When the limit is reached, the sink applies backpressure.'],
     ]),
     p('Add the newline yourself, as <code>lines()</code> does. To make duplicates harmless for window results, include the key and '
       '<code>window_start</code> in the output and keep one row per pair when you read it.'),
     refs([('Amazon Data Firehose sink (Flink 1.20)', FLINK + '/docs/connectors/datastream/firehose/'),
           ('Firehose SQL connector (Flink 1.20)', FLINK + '/docs/connectors/table/firehose/'),
           ('AsyncSinkBase (Javadoc)', FLINK + '/api/java/org/apache/flink/connector/base/sink/AsyncSinkBase.html')], P6_VERIFIED),
    ]
    return ('firehose-flink', 'Apache Flink to Firehose', blocks)


# ---------------------------------------------------------------- 9.7 reading the output

PARTITIONED = '''
# Firehose prefix: curated/transactions/dt=!{timestamp:yyyy-MM-dd}/hour=!{timestamp:HH}/
schema = """transaction_id STRING, customer_id STRING, transaction_amount DECIMAL(18,2), currency STRING,
            event_time TIMESTAMP, dt DATE, hour STRING"""          # dt and hour are filled from the path

txn = (spark.readStream
       .schema(schema)                                             # a streaming file source needs a schema
       .option("maxFilesPerTrigger", 500)                          # bounds each micro-batch
       .json("s3://example-bank-lake/curated/transactions/"))
'''

AUTOLOADER = '''
from pyspark.sql import functions as F

BASE = "s3://example-bank-lake"
CHK = f"{BASE}/_checkpoints/firehose_bronze"

bronze = (spark.readStream.format("cloudFiles")
          .option("cloudFiles.format", "json")
          .option("cloudFiles.schemaLocation", CHK)                 # inferred schema and its changes
          .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
          .option("cloudFiles.schemaHints", "transaction_amount DECIMAL(18,2), event_time TIMESTAMP")
          .load(f"{BASE}/raw/transactions/")
          .select("*", F.col("_metadata.file_path").alias("source_object"),
                  F.current_timestamp().alias("ingested_at")))

(bronze.writeStream
 .option("checkpointLocation", CHK)
 .option("mergeSchema", "true")                                    # let the Delta table gain columns
 .trigger(availableNow=True)
 .toTable("bank.bronze_transactions"))
'''


def readers_section():
    src, out_text = recorded('spark_firehose', 'read_firehose_local.py')
    blocks = [
     callout('Firehose is not a source you can subscribe to',
             'There is no Firehose consumer API, offset or replay. Once data is delivered, read it <strong>from the destination</strong>. For S3 that '
             'means treating new objects as the stream: Firehose, then S3, then the Spark file source or Auto Loader. If you need replay or '
             'second-level latency, read the Kinesis stream or Kafka topic in front of Firehose instead.', 'key'),
     table(['Need', 'Spark file source', 'Databricks Auto Loader'], [
      [_nw('Find new files'), 'Lists the folder for every micro-batch, which gets slower as objects pile up', 'Incremental listing or file events'],
      [_nw('Remember files'), 'In the query checkpoint', 'In the query checkpoint'],
      [_nw('Schema'), 'You supply it, except for plain text', 'Supply it, or infer and track it in <code>schemaLocation</code>'],
      [_nw('New fields'), 'Ignored until you change the schema and restart', 'With <code>addNewColumns</code> the stream stops once, then continues with the new column after a restart'],
      [_nw('Runs on'), 'Any Spark', 'Databricks only'],
     ]),
     h3('Bronze and Silver (tested locally)'),
     p('Bronze stores each line exactly as delivered, with the object it came from. Silver applies an explicit schema and merges on '
       '<code>transaction_id</code>. The files below have Firehose\'s layout: gzip objects of newline-delimited JSON under <code>YYYY/MM/dd/HH/</code>.'),
     code(src, 'local-spark-firehose', 'python', 'read_firehose_local.py'),
     out(out_text),
     ul(['<strong>Incremental:</strong> run 2 reads only the two new objects. The checkpoint remembers the first two.',
         '<strong>Duplicates:</strong> T1 arrives in three lines, in three objects. Silver has it once. Bronze keeps all eight lines.',
         '<strong>Late events:</strong> T8 happened at 10:00 but arrived in the 11:00 folder. The folder is arrival time, so always use <code>event_time</code> for business logic.',
         '<strong>Late files:</strong> the 10:20 object was added to an older folder and was still picked up. A job that reads '
         'only "the current hour" would miss it.',
         '<strong>Schema change:</strong> T10 has a new <code>channel</code> field. Silver ignores it for now, but Bronze has it, so Silver can be rebuilt after you add the column.']),
     h3('Partition discovery'),
     p('Spark turns folders into columns only when they are named <code>key=value</code>. The default Firehose layout, <code>2026/12/01/10/</code>, gives '
       'no partition columns, so queries cannot skip dates. Set a Hive-style prefix and include the partition columns in the schema:'),
     code(PARTITIONED.strip('\n'), 'static', 'python', 'read_partitioned.py'),
     note('<strong>File age:</strong> after the first batch, the Spark file source ignores files that are older than the newest file it has seen by more than '
          '<code>maxFileAge</code> (1 week by default). If you copy old files in and keep their timestamps, raise it.'),
     h3('Auto Loader on Databricks'),
     code(AUTOLOADER.strip('\n'), 'static', 'python', 'autoloader_bronze.py'),
     ul(['The first time a new field appears, the stream stops with <code>UnknownFieldException</code> after saving the new schema. Configure the job to retry, and the next run continues.',
         'When Auto Loader infers the schema, values that do not fit it are kept in the <code>_rescued_data</code> column instead of being lost. Monitor it.',
         'Keep the error prefix outside the input path. Otherwise the reader ingests Firehose\'s error records as data.',
         'Auto Loader remembers files, not rows. Duplicates arrive in different lines or files, so Silver still needs the <code>MERGE</code>.',
         'If Firehose already writes Parquet, set <code>cloudFiles.format</code> to <code>parquet</code>. The schema then follows the Glue table you gave Firehose.']),
     refs([('Structured Streaming file source', SPARK + '#input-sources'),
           ('Schema and partitions of streaming DataFrames', SPARK + '#schema-inference-and-partition-of-streaming-dataframesdatasets'),
           ('What is Auto Loader?', DBX + '/'),
           ('Auto Loader schema inference and evolution', DBX + '/schema'),
           ('S3 object names', FH + '/s3-object-name.html')], P6_VERIFIED),
     p(f'Comparing Kinesis with Kafka? See <a href="{KAFKA}#compare">Kinesis vs Kafka</a> on the Apache Kafka reference.'),
    ]
    return ('firehose-readers', 'Reading Firehose Output with Spark', blocks)


# ---------------------------------------------------------------- practice

PRACTICE = [
 ('Beginner', 'Concept', 'A stream buffers 5 MB or 300 seconds. Traffic is a steady 0.1 MB per second. How often does Firehose write to S3?',
  'About every 50 seconds: 5 MB fills before 300 seconds pass, and whichever limit is reached first triggers delivery. At 0.01 MB per second the interval would win, with about 3 MB per file.'),
 ('Beginner', 'Concept', 'Can a second consumer read the records in a Firehose stream, or replay yesterday\'s data?',
  'No. Firehose has no consumer API and no replay. Put a Kinesis data stream or Kafka topic in front if several consumers or replay are needed, or read the delivered objects in S3.'),
 ('Beginner', 'Debugging', 'A query over Firehose output finds only one event per file, although each file holds hundreds. Why?',
  'The records have no newline between them, so the whole file is one line. Firehose concatenates records as they are. Add <code>\\n</code> in the producer or Lambda, or enable '
  '<code>AppendDelimiterToRecord</code>.'),
 ('Intermediate', 'Code', '<code>put_record_batch</code> returns HTTP 200 and <code>FailedPutCount: 3</code>. What should the producer do?',
  'Match <code>RequestResponses</code> to the request by position, resend only the three entries with an <code>ErrorCode</code>, back off with jitter, and stop after a fixed number of attempts. '
  'Put what still fails in a dead-letter store.'),
 ('Intermediate', 'Concept', 'Why does Firehose write to S3 before loading Redshift?',
  'Redshift loads files in bulk with <code>COPY</code> much more efficiently than single rows. Firehose stages the batch, then issues COPY. The S3 files also allow a manual reload from the manifest when a COPY keeps failing.'),
 ('Intermediate', 'Debugging', 'A Lambda transformation filters out test data by leaving those records out of its response. What should it do instead?',
  'Return every <code>recordId</code> it received, and mark the filtered ones <code>Dropped</code>. Firehose counts <code>Dropped</code> as processed successfully. It matches results to records by id, so leaving one out is treated as a failure.'),
 ('Intermediate', 'Cost', 'Two hundred million 300-byte events a day go to Firehose, one event per record. Why is the bill so high?',
  'Each record is rounded up to 5 KB, so about 56 GB of data is billed as about 954 GB. Pack several newline-separated events into each record. If you use Lambda or dynamic partitioning, split or de-aggregate the combined records there.'),
 ('Advanced', 'Design', 'You partition the S3 output by <code>account_id</code> with 100,000 accounts. What goes wrong, and what would you do instead?',
  'Only 500 partitions can be active by default (2,500 on request), so most records go to the error prefix, and the rest land in tiny files. Partition by date and perhaps channel, and use clustering or bucketing on <code>account_id</code> in a table format.'),
 ('Advanced', 'Scenario', 'A Spark job writes to Firehose from <code>foreachBatch</code>. After a crash, S3 contains duplicate transactions. Is this a bug?',
  'No. Spark repeats the failed micro-batch, and Firehose cannot recognise records it already accepted. Delivery is at least once. Deduplicate on <code>transaction_id</code> in Silver.'),
 ('Advanced', 'Scenario', 'A Flink job with exactly-once checkpoints writes to Firehose. Does S3 receive each result exactly once?',
  'No. Exactly-once covers Flink\'s state. The Firehose sink is at least once, so results sent after the last checkpoint are sent again on recovery. Include a key such as customer and window start, and keep one row per key.'),
 ('Advanced', 'Debugging', 'Freshness for a stream with Parquet conversion keeps rising, yet there are no throttles. Where do you look?',
  'At the stream\'s error logs and the conversion setup: a deleted or changed Glue table, a missing Glue permission, or no permission to write to the error prefix. If Firehose cannot write conversion errors, it keeps retrying and delivery stops.'),
 ('Architect', 'Design', 'Payments must be archived in S3, searchable in OpenSearch within a minute or two, and checked for fraud within a second. Design the ingestion.',
  'Put Kinesis Data Streams (or MSK) first, because three consumers need the same data. Use Flink or Lambda with enhanced fan-out for fraud. Attach one Firehose stream for S3 with large buffers and Parquet, and a second for OpenSearch with a 60-second buffer. '
  'Keep S3 as the source of truth, deduplicate on <code>transaction_id</code>, and alarm on iterator age and data freshness.'),
]


def practice_section():
    from practice import questions
    from sec_practice_kinesis import FIREHOSE_EXTRA
    blocks = [p('Fifteen questions on Amazon Data Firehose, from beginner to architect level.'),
              *questions('firehose-practice', PRACTICE + FIREHOSE_EXTRA),
              go_further('compare-brokers', 'Kafka, MSK, Kinesis and Firehose', 'kinesis-scenarios', 'Kinesis and Firehose production scenarios')]
    return ('firehose-practice', 'Practice: Amazon Data Firehose', blocks)


SECTIONS = [architecture_section, destinations_section, producers_section, lambda_section, spark_section, flink_section,
            readers_section]
