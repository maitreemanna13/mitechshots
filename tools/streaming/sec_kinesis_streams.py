"""Phase 5a: Kinesis Data Streams fundamentals, producers and consumers (brief sections 6.1-6.3).

Facts: streams/SOURCES.md, "Phase 5". Tested code: streaming_code/kinesis_client (fake in-memory Kinesis, unit tests).
"""
from ui import *

KD = 'https://docs.aws.amazon.com/streams/latest/dev'
API = 'https://docs.aws.amazon.com/kinesis/latest/APIReference'
LAMBDA = 'https://docs.aws.amazon.com/lambda/latest/dg'
P5_VERIFIED = '11 December 2026'
KAFKA = 'Streaming%20Kafka%20Kinesis%20Reference.html'

ARCH = svg(860, 300, 'Kinesis Data Streams architecture',
           'Producers write records with a partition key. The key is MD5-hashed and the record lands in the shard whose '
           'hash key range contains the hash. Shared-throughput consumers poll each shard with GetRecords and share '
           '2 MB/s per shard; each enhanced fan-out consumer gets its own 2 MB/s per shard pushed over HTTP/2.',
           box(20, 40, 170, 56, 'Producers', 'PutRecord / PutRecords') +
           box(20, 130, 170, 56, 'KPL, agents', 'batching, retries') +
           text(105, 220, 'partition key → MD5 → 128-bit hash', 11.5) +
           arrow(192, 68, 300, 100) + arrow(192, 158, 300, 150) +
           box(302, 30, 250, 240, '', fill='#fffdf9') +
           text(427, 52, 'Data stream (retention 24 h – 365 days)', 12.5, INK, weight='700') +
           box(320, 70, 214, 52, 'Shard 1', 'hash keys 0 … 2^127 − 1', '#fbe6d4', '#a9471f', size=13) +
           box(320, 134, 214, 52, 'Shard 2', 'hash keys 2^127 … 2^128 − 1', '#fbe6d4', '#a9471f', size=13) +
           text(427, 212, 'each shard: 1 MB/s or 1,000 records/s in', 11.5) +
           text(427, 230, '2 MB/s and 5 GetRecords/s out (shared)', 11.5) +
           arrow(554, 96, 650, 70) + arrow(554, 160, 650, 196) +
           text(600, 112, 'GetRecords', 11) + text(600, 125, '(pull)', 11) +
           text(600, 150, 'SubscribeToShard', 11) + text(600, 163, '(push)', 11) +
           box(652, 40, 190, 60, 'Shared consumers', 'share 2 MB/s per shard') +
           box(652, 166, 190, 60, 'EFO consumers', '2 MB/s per shard each', '#2f2619', '#2f2619', '#fcf8f1'))

RESHARD = svg(860, 230, 'Splitting and merging shards',
              'A split closes one parent shard and creates two children that divide its hash key range. A merge closes '
              'two adjacent parents and creates one child covering both ranges. Parents stay readable until their '
              'records expire; read a parent to its end before its children to keep per-key order.',
              box(30, 30, 180, 54, 'Shard A (OPEN)', 'keys 0 … 99') + arrow(212, 57, 318, 57, 'split at 50') +
              box(320, 10, 170, 46, 'Shard B', 'keys 0 … 49', '#fbe6d4', '#a9471f', size=13) +
              box(320, 64, 170, 46, 'Shard C', 'keys 50 … 99', '#fbe6d4', '#a9471f', size=13) +
              text(120, 110, 'A becomes CLOSED, then EXPIRED', 11.5) +
              box(30, 150, 180, 30, 'Shard D', 'keys 0 … 49', size=12) + box(30, 186, 180, 30, 'Shard E', 'keys 50 … 99', size=12) +
              arrow(212, 183, 318, 183, 'merge (adjacent)') +
              box(320, 156, 170, 54, 'Shard F', 'keys 0 … 99', '#fbe6d4', '#a9471f', size=13) +
              box(540, 40, 300, 150, '', fill='#fffdf9') +
              text(690, 66, 'Consumer rule after a reshard', 13, INK, weight='700') +
              text(690, 94, 'read the parent until GetRecords', 12) + text(690, 114, 'returns NextShardIterator = null', 12) +
              text(690, 142, 'then read the children', 12) + text(690, 166, '(ChildShards lists them)', 12))

KCL = svg(860, 250, 'Kinesis Client Library architecture',
          'Each worker runs a scheduler that takes leases on shards from a DynamoDB lease table and runs one record '
          'processor per leased shard. Checkpoints are stored in the lease table. KCL 3.x adds a worker metrics table and '
          'a coordinator state table; from KCL 3.5 they can be consolidated into the lease table.',
          box(20, 30, 250, 190, '', fill='#fffdf9') + text(145, 52, 'Worker 1', 13, INK, weight='700') +
          box(40, 66, 210, 40, 'Scheduler', size=13) + box(40, 116, 100, 44, 'Processor', 'shard 1', size=12) +
          box(150, 116, 100, 44, 'Processor', 'shard 2', size=12) +
          box(300, 30, 250, 190, '', fill='#fffdf9') + text(425, 52, 'Worker 2', 13, INK, weight='700') +
          box(320, 66, 210, 40, 'Scheduler', size=13) + box(320, 116, 100, 44, 'Processor', 'shard 3', size=12) +
          box(430, 116, 100, 44, 'Processor', 'shard 4', size=12) +
          text(285, 200, 'one lease per shard; a failed worker’s leases are taken over', 11.5) +
          box(600, 30, 240, 190, '', fill='#fbe6d4', stroke='#a9471f') + text(720, 54, 'Amazon DynamoDB', 13, INK, weight='700') +
          box(615, 68, 210, 40, 'Lease table', 'leaseKey, checkpoint, leaseOwner', size=12) +
          box(615, 116, 210, 40, 'Worker metrics table', 'KCL 3.x', size=12) +
          box(615, 164, 210, 40, 'Coordinator state table', 'KCL 3.x', size=12) +
          arrow(552, 86, 612, 86, 'leases') + arrow(552, 130, 612, 130))

CONCEPTS = [
 ['Data stream', 'A set of shards; the unit you create, secure and pay for.', '<code>bank-transactions</code>'],
 ['Record', 'Sequence number, partition key and an immutable data blob that Kinesis never inspects.', 'A JSON transaction'],
 ['Producer', 'Writes records: AWS SDK (PutRecord, PutRecords), the KPL, agents, or AWS services.', 'Payment API'],
 ['Consumer', 'Reads records. A <em>stream consumer</em> reads shards directly; a <em>queue consumer</em> reads through a queue (newer, On-demand streams only).', 'Fraud scorer'],
 ['Shard', 'An ordered sequence of records with fixed capacity: 1 MB/s or 1,000 records/s in; 2 MB/s and 5 read transactions/s out.', '<code>shardId-000000000003</code>'],
 ['Partition key', 'Unicode string up to 256 characters, chosen by the producer. MD5 maps it to a 128-bit integer.', '<code>account_id</code>'],
 ['Hash key range', 'The range of 128-bit hash values a shard owns. Open shards together cover the whole range. <code>ExplicitHashKey</code> on PutRecords overrides the key-to-shard mapping.', '0 … 2<sup>127</sup>−1'],
 ['Sequence number', 'Assigned by Kinesis on write; unique per partition key within a shard and generally increasing over time. An opaque string of up to 129 digits, not a dense counter.', '<code>4965…</code>'],
 ['Record ordering', 'Guaranteed per shard (and so per partition key). PutRecords does not guarantee order within one request; for strict order use PutRecord with <code>SequenceNumberForOrdering</code>.', 'One account, one shard'],
 ['Data retention', 'Default 24 hours, increasable to 8,760 hours (365 days). Records stay readable for the whole period, even across reshards.', '7 days for replay'],
 ['Shard iterator', 'A position in a shard, valid for 5 minutes. Types: <code>TRIM_HORIZON</code>, <code>LATEST</code>, <code>AT_SEQUENCE_NUMBER</code>, <code>AFTER_SEQUENCE_NUMBER</code>, <code>AT_TIMESTAMP</code>.', 'Resume after a checkpoint'],
 ['Consumer application', 'Your processing code, with a unique name per account and Region if it uses KCL (the name becomes its DynamoDB table).', '<code>fraud-scorer</code>'],
 ['Shared-throughput consumer', 'Polls with GetRecords; all such consumers of a shard share 2 MB/s and 5 calls/s. About 200 ms average propagation with one consumer, about 1,000 ms with five.', 'Default'],
 ['Enhanced fan-out (EFO)', 'A registered consumer that gets its own 2 MB/s per shard, pushed over HTTP/2 (SubscribeToShard); about 70 ms typical. Extra cost per consumer-shard hour and per GB.', 'Many independent readers'],
 ['Provisioned mode', 'You choose the shard count and reshard; billed per shard hour.', 'Steady, predictable load'],
 ['On-demand Standard', 'Default mode: Kinesis scales shards for you; billed for throughput used. A new stream has 4 MB/s write and 8 MB/s read.', 'Unknown or spiky load'],
 ['On-demand Advantage', 'An account-level setting for all On-demand streams in a Region: discounted pricing with a commitment, configurable warm throughput, up to 50 registered consumers.', 'Large, steady estates'],
 ['Resharding', 'Changing the shard count of a provisioned stream: <code>UpdateShardCount</code>, or pairwise <code>SplitShard</code> / <code>MergeShards</code>.', '4 → 8 shards'],
 ['Shard splitting', 'One parent becomes two children that divide its hash range at <code>NewStartingHashKey</code>.', 'Relieve a hot shard'],
 ['Shard merging', 'Two <em>adjacent</em> parents (contiguous hash ranges) become one child.', 'Cut cost after a peak'],
 ['Hot shard', 'A shard receiving more than its share because a few partition keys dominate.', 'One merchant sends 40% of traffic'],
 ['Throttling', 'Writes over 1 MB/s or 1,000 records/s per shard, or reads over 2 MB/s or 5 calls/s, fail with <code>ProvisionedThroughputExceededException</code>.', 'Retry with backoff'],
 ['Replay', 'Re-read retained records with <code>TRIM_HORIZON</code>, <code>AT_TIMESTAMP</code> or a saved sequence number.', 'Rebuild a table after a bug fix'],
 ['Consumer checkpoint', 'The last processed sequence number per shard, stored by the consumer (KCL: DynamoDB; Lambda: managed; Spark/Flink: their checkpoints).', 'Restart without loss'],
 ['Stream encryption', 'Server-side encryption with AWS KMS keys; producers and consumers need permission to use the key. KMS charges apply.', '<code>alias/aws/kinesis</code> or your own key'],
 ['Cross-account access', 'Resource-based policies on the stream (or consumer), or an IAM role in the stream\'s account that the other account assumes.', 'Analytics account reads payments'],
 ['Private connectivity', 'Interface VPC endpoints (AWS PrivateLink): traffic stays on the AWS network without an internet gateway or NAT.', '<code>aws:sourceVpce</code> condition'],
]

MODES = [
 ['Capacity', 'You set the shard count', 'Scales automatically; a new stream starts at 4 MB/s write, 8 MB/s read', 'As Standard, with configurable warm throughput'],
 ['Maximum throughput', 'No upper limit (shard quota per account: 20,000 in us-east-1, us-west-2, eu-west-1 by default; 1,000 or 6,000 elsewhere)', '10 GB/s write and 20 GB/s read in us-east-1, us-west-2 and eu-west-1; 200 MB/s and 400 MB/s elsewhere unless raised', 'Same as Standard'],
 ['Resharding', 'Yours: <code>UpdateShardCount</code>, split, merge', 'Managed', 'Managed'],
 ['Registered (EFO) consumers', 'Up to 20 per stream', 'Up to 20 per stream (shared with queues)', 'Up to 50 per stream, in listed Regions'],
 ['Billing', 'Per shard hour, plus PUT payload units', 'Per GB written and read, plus a per-stream hour', 'Discounted, with a minimum throughput commitment (25 MiB/s ingest and retrieval)'],
 ['Switching', 'Between provisioned and On-demand twice per 24 hours per stream', '', ''],
]

VPC_POLICY = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AccessFromSpecificEndpoint",
      "Action": "kinesis:*",
      "Effect": "Deny",
      "Resource": "arn:aws:kinesis:us-east-1:123456789012:stream/MyStream",
      "Condition": { "StringNotEquals": { "aws:sourceVpce": "vpce-11aa22bb" } }
    }
  ]
}'''


def fundamentals_section():
    blocks = [
     p('A Kinesis data stream is Kinesis\'s equivalent of a Kafka topic: an ordered, replayable log that many '
       'consumers read independently. The differences that matter in design are the fixed per-shard limits, the '
       'partition key hashing, and who keeps the read position. All limits below were checked against the AWS '
       'documentation on ' + P5_VERIFIED + '; older articles often quote values that have since changed.'),
     figure(ARCH, 'A record\'s partition key decides its shard. Shared consumers split each shard\'s 2 MB/s; every '
                  'enhanced fan-out consumer gets its own 2 MB/s per shard.'),
     h3('Concepts'),
     table(['Concept', 'What it is', 'Example'], CONCEPTS),
     h3('Capacity modes and quotas'),
     table(['', 'Provisioned', 'On-demand Standard (default)', 'On-demand Advantage'], MODES),
     ul(['<strong>Record size:</strong> 1 MB by default. A stream\'s maximum record size can be raised to 10 MiB '
         '(<code>MaxRecordSizeInKiB</code>); Kinesis handles occasional large records with burst capacity.',
         '<strong>PutRecords:</strong> up to 500 records and 10 MiB per request, including partition keys.',
         '<strong>GetRecords:</strong> up to 10,000 records and 10 MB per call. After a call that returns 10 MB, '
         'calls in the next 5 seconds are throttled.',
         '<strong>GetShardIterator:</strong> 5 calls per second per open shard; an iterator expires after 5 minutes.',
         '<strong>SubscribeToShard:</strong> one call per second per registered consumer per shard.',
         '<strong>Retention:</strong> 24 hours minimum, 8,760 hours (365 days) maximum.',
         '<strong>On-demand streams per account:</strong> 50 by default (raise with a support ticket).']),
     h3('Resharding, hot shards and throttling'),
     figure(RESHARD, 'Resharding is pairwise. Parent shards stay readable after a reshard until their records expire.'),
     p('On a provisioned stream you change capacity with <code>UpdateShardCount</code>, or shard by shard with '
       '<code>SplitShard</code> and <code>MergeShards</code> (On-demand streams reshard themselves). A shard moves from '
       '<code>OPEN</code> to <code>CLOSED</code> when it is split or merged, and to <code>EXPIRED</code> when its last '
       'records pass the retention period. Records written before the reshard stay in the parent, so a consumer that '
       'jumps straight to the children can read a key\'s newer records before its older ones.'),
     p('A <strong>hot shard</strong> is the usual cause of <code>WriteProvisionedThroughputExceeded</code> while the '
       'stream as a whole is far below capacity: a few partition keys carry most of the traffic. Fixes, in order of '
       'preference: a higher-cardinality key (account instead of merchant), splitting the hot shard, a key suffix '
       '(<code>merchant#0..7</code>, which spreads one merchant over eight shards but gives up its ordering), or '
       'On-demand mode. Retry throttled writes with exponential backoff and jitter (next section).'),
     h3('Security and connectivity'),
     ul(['<strong>Encryption at rest:</strong> server-side encryption with an AWS KMS key. Producers and consumers '
         'need permission to use the key, and KMS calls are billed.',
         '<strong>Encryption in transit:</strong> the AWS SDKs call the HTTPS endpoints.',
         '<strong>Access control:</strong> IAM policies scoped to the stream ARN (and the consumer ARN for EFO).',
         '<strong>Cross-account access:</strong> a resource-based policy on the stream or consumer, or a role in the '
         'stream\'s account that readers assume (the Spark and Glue connectors below take a role ARN).',
         '<strong>Private connectivity:</strong> an interface VPC endpoint keeps traffic on the AWS network. KPL and KCL '
         'also use the DynamoDB and CloudWatch endpoints available in the VPC. The policy below, from the AWS '
         'documentation, denies use of a stream except through one VPC endpoint:']),
     code(VPC_POLICY, 'static', 'json', 'deny-outside-vpc-endpoint.json'),
     note('Newer capabilities, not covered further here: <strong>queues</strong> (On-demand streams only) deliver '
          'records to stateless consumers that acknowledge each record, with redelivery and a dead-letter state; '
          '<strong>data delivery</strong> writes a stream to Amazon S3 or to Apache Iceberg streaming tables on Amazon S3 '
          'Tables without a consumer application. Both count against the registered consumer limit where noted in the '
          'AWS documentation.'),
     p(f'Coming from Kafka? The mapping of shards to partitions, sequence numbers to offsets and checkpoints to '
       f'committed offsets is in <a href="{KAFKA}#compare">Kinesis vs Kafka</a>.'),
     refs([('Terminology and concepts', KD + '/key-concepts.html'),
           ('Quotas and limits', KD + '/service-sizes-and-limits.html'),
           ('Enhanced fan-out consumers', KD + '/enhanced-consumers.html'),
           ('Reshard a stream', KD + '/kinesis-using-sdk-java-resharding.html'),
           ('Split a shard', KD + '/kinesis-using-sdk-java-resharding-split.html'),
           ('Merge two shards', KD + '/kinesis-using-sdk-java-resharding-merge.html'),
           ('Shard state after a reshard', KD + '/kinesis-using-sdk-java-after-resharding.html'),
           ('Data protection (server-side encryption)', KD + '/server-side-encryption.html'),
           ('Interface VPC endpoints', KD + '/vpc.html'),
           ('Controlling access', KD + '/controlling-access.html')], P5_VERIFIED),
    ]
    return ('kinesis-fundamentals', 'Kinesis Data Streams: Architecture and Limits', blocks)


CREATE_LAB = '''import boto3

# OPTIONAL LAB: this creates a real, billed stream in your AWS account. Delete it when you are done.
kinesis = boto3.client("kinesis", region_name="ap-south-1")

kinesis.create_stream(StreamName="bank-transactions-lab",
                      StreamModeDetails={"StreamMode": "ON_DEMAND"})      # or PROVISIONED with ShardCount=1
kinesis.get_waiter("stream_exists").wait(StreamName="bank-transactions-lab")   # polls every 10 s
print(kinesis.describe_stream_summary(StreamName="bank-transactions-lab")["StreamDescriptionSummary"]["StreamStatus"])

# ... run the producer and consumer against it ...

kinesis.delete_stream(StreamName="bank-transactions-lab", EnforceConsumerDeletion=True)
'''

PUT_ONE = '''import json

import boto3

kinesis = boto3.client("kinesis")                     # credentials from the default provider chain or IAM role
event = {"event_id": "E1", "account_id": "A-101", "amount": 250.0}
resp = kinesis.put_record(StreamName="bank-transactions",
                          Data=json.dumps(event).encode("utf-8"),
                          PartitionKey=event["account_id"])
print(resp["ShardId"], resp["SequenceNumber"])
'''

KEYS = [
 ['Account or customer id', 'Per-account order; even spread when there are many accounts', 'Very large accounts can make a shard hot'],
 ['Transaction id or random', 'Best spread', 'No ordering between a key\'s events'],
 ['Merchant or device id', 'Groups work for per-merchant processing', 'Popular merchants create hot shards'],
 ['Key with a suffix (<code>id#0..N</code>)', 'Spreads one heavy key over N shards', 'Order kept only within each suffix'],
 ['<code>ExplicitHashKey</code>', 'Exact shard placement', 'You now own the mapping, and resharding changes it'],
]

KPL = [
 ['What it is', 'The Kinesis Data Streams API in every AWS SDK', 'A Java library (with a native process) layered on the API, for high-throughput producers'],
 ['Batching', 'You build PutRecords requests', '<em>Collection</em>: PutRecords for you; <em>aggregation</em>: many user records packed into one Kinesis record'],
 ['Retries', 'Yours (as below)', 'Automatic and configurable'],
 ['Latency', 'Immediate', 'Adds up to <code>RecordMaxBufferedTime</code> of buffering'],
 ['Consumer side', 'Plain records', 'Aggregated records must be de-aggregated: KCL does it; Lambda and other readers need the de-aggregation library'],
 ['Metrics', 'Your own', 'Publishes producer metrics to CloudWatch'],
 ['Use when', 'Python, moderate volume, small fleets, simple ops', 'Very high record rates of small records, Java producers'],
]


def producers_section():
    src, out_text = run_tested('kinesis_client', 'producer.py')
    blocks = [
     p('Python producers use boto3: <code>put_record</code> for one record, <code>put_records</code> for batches. The '
       'part most examples skip is that <code>put_records</code> succeeds as a call even when some records fail: the '
       'response has <code>FailedRecordCount</code> and, for each record in request order, either a '
       '<code>SequenceNumber</code> and <code>ShardId</code> or an <code>ErrorCode</code> '
       '(<code>ProvisionedThroughputExceededException</code> or <code>InternalFailure</code>). A correct producer resends '
       'only the failed records, with backoff, and keeps the ones that still fail.'),
     h3('Optional lab: create a stream'),
     callout('Creates a billed AWS resource',
             'Run this only in your own account, and delete the stream afterwards. Nothing on this page creates AWS '
             'resources for you; every other example runs locally or is a checked configuration.', 'warn'),
     code(CREATE_LAB, 'static', 'python', 'create_stream_lab.py'),
     h3('One record with PutRecord'),
     code(PUT_ONE, 'static', 'python', 'put_one.py'),
     h3('Batches with PutRecords, partial failures and backoff'),
     p('The producer below chunks events into requests of at most 500 records and 10 MiB, resends only the records '
       'that failed, waits with exponential backoff and full jitter between attempts, and returns whatever still failed '
       'for a dead-letter store. It runs at build time against an in-memory fake of the Kinesis API that routes keys '
       'with MD5 like Kinesis does; 11 unit tests cover chunking, retries, give-up, backoff and the consumer below. '
       'With a real <code>boto3.client("kinesis")</code> the code is unchanged.'),
     code(src, 'tested', 'python', 'producer.py'),
     out(out_text),
     p('The first request throttled records 2 and 4 (E2, E4); the second attempt resent only those two and E2 was '
       'throttled again; the third attempt succeeded. The waits were 0.1 s then 0.2 s (the demo fixes the jitter '
       'factor at 1). Note the order in shard 0: E4 has a higher sequence number than E5 because it was retried, which '
       'is why PutRecords does not guarantee order.'),
     h3('Choosing the partition key'),
     table(['Partition key', 'Gives you', 'Watch for'], KEYS),
     h3('Preventing duplicate business events'),
     p('Kinesis has no idempotent producer. If a PutRecords response is lost (a timeout), the producer cannot know '
       'whether the records were stored, and a retry can store them twice, with two different sequence numbers. The AWS '
       'guidance is to embed a unique id in the record and remove duplicates when processing. In this page\'s '
       'examples that id is <code>event_id</code> (or <code>transaction_id</code>), and every consumer below either '
       'deduplicates on it or writes idempotently by it.'),
     h3('Monitoring throttling'),
     ul(['<code>WriteProvisionedThroughputExceeded</code> (stream level) and, with enhanced monitoring, per shard: '
         'which shard is hot.',
         '<code>PutRecords.ThrottledRecords</code> and <code>PutRecords.FailedRecords</code>: records rejected inside '
         'otherwise successful calls.',
         '<code>IncomingBytes</code> and <code>IncomingRecords</code> against 1 MB/s and 1,000 records/s per shard.',
         'Your producer\'s own counters (the <code>summary</code> above): attempts, throttled, internal failures, dead-lettered.']),
     h3('Kinesis Producer Library or boto3?'),
     table(['', 'AWS SDK (boto3)', 'Kinesis Producer Library (KPL)'], KPL),
     refs([('PutRecords API', API + '/API_PutRecords.html'), ('PutRecord API', API + '/API_PutRecord.html'),
           ('CreateStream API', API + '/API_CreateStream.html'),
           ('boto3 create_stream', 'https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis/client/create_stream.html'),
           ('boto3 StreamExists waiter', 'https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis/waiter/StreamExists.html'),
           ('Handle duplicate records', KD + '/kinesis-record-processor-duplicates.html'),
           ('Troubleshoot producers', KD + '/troubleshooting-producers.html'),
           ('Develop producers with the KPL', KD + '/developing-producers-with-kpl.html'),
           ('KPL key concepts', KD + '/kinesis-kpl-concepts.html'),
           ('Monitor with CloudWatch', KD + '/monitoring-with-cloudwatch.html')], P5_VERIFIED),
    ]
    return ('kinesis-producers', 'Kinesis Producers in Python', blocks)


ITERATORS = [
 ['<code>TRIM_HORIZON</code>', 'Oldest record still retained', 'Backfill, first start of a new consumer'],
 ['<code>LATEST</code>', 'Only records written after the iterator is created', 'Live dashboards that may skip history'],
 ['<code>AT_SEQUENCE_NUMBER</code>', 'The given record', 'Re-process from a known record'],
 ['<code>AFTER_SEQUENCE_NUMBER</code>', 'The record after the given one', 'Resume after a checkpoint'],
 ['<code>AT_TIMESTAMP</code>', 'First record at or after a time', 'Replay since an incident'],
]

LEASE = [
 ['<code>leaseKey</code>', 'Shard id (for multi-stream apps: account:stream:creation:shard); the partition key'],
 ['<code>checkpoint</code>', 'Last checkpointed sequence number for the shard'],
 ['<code>checkpointSubSequenceNumber</code>', 'Position inside a KPL-aggregated record'],
 ['<code>leaseOwner</code>, <code>leaseCounter</code>', 'Which worker holds the lease; the counter shows it is alive'],
 ['<code>parentShardId</code>, <code>childShardId</code>', 'Lineage, so children start only after parents are finished'],
 ['<code>startingHashKey</code>, <code>endingHashKey</code>', 'The shard\'s hash range'],
]

LAMBDA_PARAMS = [
 ['<code>StartingPosition</code>', 'Required', '<code>TRIM_HORIZON</code>, <code>LATEST</code> or <code>AT_TIMESTAMP</code>'],
 ['<code>BatchSize</code>', '100', 'Up to 10,000; a batch holds records from one shard'],
 ['<code>MaximumBatchingWindowInSeconds</code>', '0', 'Wait up to 5 minutes to fill a batch (payload limit 6 MB)'],
 ['<code>ParallelizationFactor</code>', '1', 'Up to 10 concurrent batches per shard; order kept per partition key'],
 ['<code>FunctionResponseTypes</code>', 'none', '<code>ReportBatchItemFailures</code>: return the first failed sequence number'],
 ['<code>BisectBatchOnFunctionError</code>', 'false', 'Split a failing batch in two to isolate a bad record'],
 ['<code>MaximumRetryAttempts</code>', '-1 (until the record expires)', 'Up to 10,000'],
 ['<code>MaximumRecordAgeInSeconds</code>', '-1 (no limit)', 'Up to 604,800 (7 days)'],
 ['<code>DestinationConfig</code>', 'none', 'SQS queue or SNS topic for discarded batches'],
 ['<code>TumblingWindowInSeconds</code>', 'none', '0–900: stateful aggregation across invocations'],
]

LAMBDA_HANDLER = '''import base64
import json


def handler(event, context):
    """Kinesis event source mapping with FunctionResponseTypes = ["ReportBatchItemFailures"]."""
    for record in event["Records"]:
        kinesis = record["kinesis"]
        try:
            txn = json.loads(base64.b64decode(kinesis["data"]))
            process(txn)                                   # must be idempotent: batches can be retried
        except Exception:
            # Lambda checkpoints before this record and retries from it;
            # later records in the batch are retried too
            return {"batchItemFailures": [{"itemIdentifier": kinesis["sequenceNumber"]}]}
    return {"batchItemFailures": []}


def process(txn):
    print(txn["transaction_id"], txn["transaction_amount"])
'''

EFO = [
 ['Read throughput', '2 MB/s per shard, shared by all shared consumers', '2 MB/s per shard for each registered consumer'],
 ['Delivery', 'Pull: GetRecords over HTTP', 'Push: SubscribeToShard over HTTP/2'],
 ['Typical propagation delay', 'About 200 ms with one consumer, about 1,000 ms with five', 'About 70 ms, with one or five consumers'],
 ['Cost', 'Included', 'Consumer-shard hours plus data retrieved'],
 ['Limit', '5 GetRecords calls/s per shard in total', '20 registered consumers per stream (50 with On-demand Advantage, in listed Regions)'],
]


def consumers_section():
    src, out_text = run_tested('kinesis_client', 'consumer.py')
    blocks = [
     p('A consumer has to do five things: find the shards, get an iterator for each, call GetRecords in a loop with '
       'the <code>NextShardIterator</code> from the previous call, store how far it got (a checkpoint), and cope with '
       'shards closing and new ones appearing. The basic boto3 calls are in '
       '<a href="#kinesis-boto3">the boto3 section</a> above; this section builds them into a consumer and then shows '
       'what the managed options do instead.'),
     h3('Shard iterator types'),
     table(['Type', 'Starts at', 'Use it for'], ITERATORS),
     h3('A polling consumer with checkpoints'),
     callout('Educational, not production-grade',
             'This consumer runs in one process with no leases, no load balancing between workers, no enhanced fan-out '
             'and no monitoring. It exists to show what KCL, Lambda, Spark and Flink do for you. Use one of those in '
             'production.', 'warn'),
     code(src, 'tested', 'python', 'consumer.py'),
     out(out_text),
     p('What the run shows. Three records were written to the single shard, including a producer retry of E1 '
       '(sequence 1003). The shard was then split, so later records went to the children: E3 (account A-101) to shard 1 '
       'and E4 (account A-103) to shard 2. The consumer read the parent to its end first (GetRecords returned '
       '<code>NextShardIterator</code> = null and the <code>ChildShards</code>), marked it <code>SHARD_END</code>, '
       'then read the children. The duplicate E1 was dropped by event id, not by sequence number, because the two copies '
       'have different sequence numbers.'),
     ul(['<strong>Reading from the beginning or the end:</strong> pass <code>start="TRIM_HORIZON"</code> or '
         '<code>"LATEST"</code>; with a checkpoint the consumer always resumes with <code>AFTER_SEQUENCE_NUMBER</code>.',
         '<strong>Expired iterators:</strong> an iterator is valid for 5 minutes. A consumer that pauses longer, or '
         'restarts, gets <code>ExpiredIteratorException</code>; the fix is a new iterator from the checkpoint, which '
         'is what <code>read_shard</code> does (a unit test advances a fake clock past 5 minutes).',
         '<strong>Checkpoints and recovery:</strong> the checkpoint is written after a batch is processed, so a crash '
         're-reads at most that batch (at-least-once). Writes downstream must therefore be idempotent or deduplicated.',
         '<strong>Resharding:</strong> parents before children, as above. KCL tracks this with '
         '<code>parentShardId</code> in its lease table.']),
     h3('Kinesis Client Library (KCL)'),
     figure(KCL, 'KCL spreads shards over workers with leases in DynamoDB and stores each shard\'s checkpoint there.'),
     p('KCL is a Java library (other languages use it through the MultiLangDaemon over STDIN/STDOUT). It balances '
       'leases across workers, takes over the leases of failed workers, checkpoints, follows splits and merges in '
       'parent-then-child order, publishes CloudWatch metrics and delivers at-least-once. KCL 3.x keeps its metadata in '
       'three DynamoDB tables (lease, worker metrics and coordinator state); from KCL 3.5 a single-table format is '
       'available. The tables are billed and are not deleted when you retire the application. AWS recommends KCL 2.6.1 '
       'or later.'),
     table(['Lease table field', 'Meaning'], LEASE),
     h3('AWS Lambda event source mapping'),
     p('Lambda polls the shards for you (or subscribes with enhanced fan-out), invokes your function with a batch of '
       'records from one shard, and keeps the checkpoint. By default a batch is checkpointed only if the whole batch '
       'succeeds; with <code>ReportBatchItemFailures</code> the function returns the sequence number of the first failed '
       'record and Lambda retries from there. Processing is at-least-once, so make the function idempotent.'),
     table(['Parameter', 'Default', 'Notes'], LAMBDA_PARAMS),
     code(LAMBDA_HANDLER, 'static', 'python', 'lambda_handler.py'),
     h3('Enhanced fan-out'),
     table(['', 'Shared throughput', 'Enhanced fan-out'], EFO),
     p('Use enhanced fan-out when several applications read the same stream and need their own throughput or low '
       'latency. KCL 2.x and later use it by default for all shards; Lambda, Spark and Flink have options for it (next '
       'sections). A registered consumer keeps costing until it is deregistered, so make sure applications deregister '
       'or that you clean up consumers you no longer use.'),
     refs([('GetShardIterator API', API + '/API_GetShardIterator.html'), ('GetRecords API', API + '/API_GetRecords.html'),
           ('ListShards API', API + '/API_ListShards.html'), ('SubscribeToShard API', API + '/API_SubscribeToShard.html'),
           ('Develop consumers with the SDK', KD + '/developing-consumers-with-sdk.html'),
           ('Use Kinesis Client Library', KD + '/kcl.html'), ('KCL concepts', KD + '/kcl-concepts.html'),
           ('KCL DynamoDB metadata tables', KD + '/kcl-dynamoDB.html'),
           ('Troubleshoot consumers', KD + '/troubleshooting-consumers.html'),
           ('Lambda with Kinesis', LAMBDA + '/with-kinesis.html'),
           ('Lambda Kinesis parameters', LAMBDA + '/services-kinesis-parameters.html'),
           ('Lambda partial batch response', LAMBDA + '/services-kinesis-batchfailurereporting.html'),
           ('Lambda error handling for Kinesis', LAMBDA + '/kinesis-on-failure-destination.html')], P5_VERIFIED),
    ]
    return ('kinesis-consumers', 'Kinesis Consumers: Iterators, Checkpoints, KCL and Lambda', blocks)
