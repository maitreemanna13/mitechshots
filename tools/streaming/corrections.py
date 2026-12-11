"""Exact-text corrections to the existing sections. Each pair is applied once; reruns are no-ops.

Why each correction is needed is recorded in CONTENT_ASSESSMENT.md ("Inaccurate or outdated items").
"""
from ui import note, callout

TD = '<sc-raw-td style="padding: 9px 14px; border-bottom: 1px solid #e3d3bd;">'

CORRECTIONS = [
 # page subtitle
 ('Streams, shards, topics, partitions, and the producer/consumer code for both platforms.</p>',
  'Kafka from first principles to architect level: internals, producers and consumers with verified defaults, '
  'delivery guarantees, sizing, plus Kinesis, Firehose, NiFi and stream-processing patterns.</p>'),

 # section 2: current service names
 (TD + 'Kinesis Data Firehose</sc-raw-td>' + TD + 'Fully managed delivery straight to S3, Redshift, OpenSearch, with optional transform</sc-raw-td>',
  TD + 'Amazon Data Firehose<br><span style="font-size: 12.5px; color: #66594a;">formerly Kinesis Data Firehose</span></sc-raw-td>'
  + TD + 'Fully managed delivery to S3, Redshift, OpenSearch, Apache Iceberg tables, Splunk and HTTP endpoints, with optional Lambda transform and format conversion</sc-raw-td>'),
 ('<sc-raw-td style="padding: 9px 14px;">Kinesis Data Analytics</sc-raw-td><sc-raw-td style="padding: 9px 14px;">SQL or Apache Flink applications running directly over a stream</sc-raw-td>',
  '<sc-raw-td style="padding: 9px 14px;">Amazon Managed Service for Apache Flink<br><span style="font-size: 12.5px; color: #66594a;">formerly Kinesis Data Analytics</span></sc-raw-td>'
  '<sc-raw-td style="padding: 9px 14px;">Managed Apache Flink applications over streams. The older Kinesis Data Analytics for SQL applications were discontinued (no new applications from 15 October 2025; deletion began 27 January 2026)</sc-raw-td>'),
 ("each providing 1MB/sec (or 1,000 records/sec) write and 2MB/sec read. A record's <strong>partition key</strong> is hashed to pick its shard — records with the same key always land on the same shard, preserving their relative order.</p>",
  "each providing 1 MB/s (or 1,000 records/s) of writes and 2 MB/s of shared reads (5 GetRecords calls/s). A record's <strong>partition key</strong> is hashed to pick its shard — records with the same key always land on the same shard, preserving their relative order.</p>"
  '<p style="font-size: 16px; line-height: 1.75;">Records are up to 1 MB by default, and a stream\'s maximum record size can be raised to 10 MiB. Streams run in <strong>On-demand Standard</strong> (the default), <strong>On-demand Advantage</strong> (an account-level mode with a minimum commitment) or <strong>Provisioned</strong> mode, where you set the shard count. Retention is 24 hours to 365 days. Enhanced fan-out gives each registered consumer its own read throughput.</p>'),

 # section 3: label the educational code
 ('\n  <h2 id="kafka" ',
  '\n  ' + note('This boto3 code is educational: it reads one shard once, ignores <code>FailedRecordCount</code> on PutRecords and does not follow <code>NextShardIterator</code> or handle resharding. Production consumers use the Kinesis Client Library, Lambda event source mappings, Spark or Flink connectors; these are covered in the Kinesis groups.')
  + '\n  <h2 id="kafka" '),

 # section 5: point to the production-shaped clients
 ('\n  <h2 id="compare" ',
  '\n  ' + note('This kafka-python sketch shows the shape of the API only: it has no delivery callbacks, error handling or clean shutdown. See "Producer Internals and Configuration" and "Consumer Internals and Configuration" below for production-shaped confluent-kafka clients with verified settings.')
  + '\n  <h2 id="compare" '),

 # section 7: separate Kafka exactly-once from sink idempotency
 ('<li><strong>Exactly-once</strong> — requires pairing at-least-once delivery with an idempotent write at the sink (a keyed upsert), the same principle covered in the Incremental Load reference doc.</li>',
  '<li><strong>Exactly-once</strong> — inside Kafka, an idempotent producer plus transactions (output records and input offsets committed atomically) and <code>read_committed</code> consumers. Into an external system, pair at-least-once delivery with an idempotent write at the sink (a keyed upsert), the same principle covered in the Incremental Load reference doc. Kafka transactions do not extend to databases. See "Delivery Semantics and Failure Timelines".</li>'),

 # section 9: current name and a real timestamp
 ('Kinesis Data Firehose can invoke a Lambda function to transform each record',
  'Amazon Data Firehose (formerly Kinesis Data Firehose) can invoke a Lambda function to transform each record'),
 ('import base64, json\n\ndef handler(event, context):',
  'import base64, json\nfrom datetime import datetime, timezone\n\ndef handler(event, context):'),
 ('payload["processed_at"] = context.aws_request_id',
  'payload["processed_at"] = datetime.now(timezone.utc).isoformat()'),
 ('Kafka\'s equivalent for lightweight stream SQL is <strong>ksqlDB</strong> — declares continuous queries over topics without writing a full consumer application:</p>',
  'Each returned record must carry its <code>recordId</code> and a <code>result</code> of <code>Ok</code>, <code>Dropped</code> or <code>ProcessingFailed</code>; failed records go to the error output prefix in S3.</p>'
  '<p style="font-size: 16px; line-height: 1.75;">Kafka\'s equivalent for lightweight stream SQL is <strong>ksqlDB</strong> — declares continuous queries over topics without writing a full consumer application. It is source-available under the Confluent Community License rather than Apache 2.0; Flink SQL is the Apache-licensed alternative:</p>'),
]


def apply(tpl):
    for old, new in CORRECTIONS:
        if new in tpl:
            continue
        n = tpl.count(old)
        if n != 1:
            raise RuntimeError(f'correction anchor found {n} times: {old[:80]!r}')
        tpl = tpl.replace(old, new)
    return tpl
