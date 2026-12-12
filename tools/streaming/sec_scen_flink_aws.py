"""Production scenarios 21-35: Flink, Kinesis, Firehose and platform incidents."""
from scenario import *
from sec_compare_a import KIN, PYF, link


def flink_section():
    b = [scenario(21, 'flink-backpressure', 'A Flink job is under constant backpressure', 'Flink',
        context='A ride-hailing company enriches trips with driver data. Since the morning peak, driver positions are 12 minutes old.',
        symptoms=['The source reads slowly, and Kafka lag grows.', 'The web UI shows high backpressure on the first operators.', 'CPU on the TaskManagers is only 30%.'],
        logs='''operator            backPressuredTimeMsPerSecond   busyTimeMsPerSecond   idleTimeMsPerSecond
source              960                            40                    0
parse               940                            60                    0
enrich (HTTP call)  0                              1000                  0
sink                0                              35                    965''',
        causes=['One operator is slower than the input.', 'A blocking call to another system.', 'A hot key, if only one subtask is busy.', 'A slow sink.', 'State access from disk.'],
        steps=['Read the operators from source to sink. The last one that is not backpressured but is 100% busy is the cause: <code>enrich</code>.', 'Are all its subtasks busy? Yes, so it is not a hot key.', 'CPU is low while it is busy, so it waits: an HTTP call of 40 ms per record.'],
        root='Each subtask makes one blocking call per record, so it can handle 25 records per second at most, whatever the CPU.',
        now='Increase the parallelism of this operator only. Waiting tasks need little CPU.',
        fix='Make the calls asynchronous with many in flight (the async operator of Flink 1.20 is for Java and Scala), and cache drivers in state for some minutes. Better still, read driver changes as a stream and join them, so no call is needed.',
        conf='# per operator, not for the whole job\nenrich.parallelism=48\n# see the cause faster\nrest.flamegraph.enabled=true',
        change='''from pyflink.common import Time, Types
from pyflink.datastream.functions import KeyedCoProcessFunction
from pyflink.datastream.state import StateTtlConfig, ValueStateDescriptor


class JoinDriver(KeyedCoProcessFunction):
    """trips.connect(driver_changes), both keyed by driver_id. The profile is local, so there is no remote call."""

    def open(self, ctx):
        d = ValueStateDescriptor('driver', Types.STRING())
        d.enable_time_to_live(StateTtlConfig.new_builder(Time.days(30)).build())
        self.driver = ctx.get_state(d)

    def process_element1(self, trip, ctx):
        yield trip, self.driver.value() or 'unknown'

    def process_element2(self, change, ctx):
        self.driver.update(change[1])
        yield from ()''',
        prevent=['No blocking call in a processing function without an async operator.', 'Load-test with the real latency of the other system.'],
        monitor=['Busy and backpressured time per operator.', '<code>pendingRecords</code> of the source, or lag in seconds.', 'Latency of every external call.'],
        why='Backpressure is a protection and not the fault. It moves the waiting back to Kafka, where it is safe. Adding slots to the whole job wastes money when one operator waits for a network. Find the bottleneck first, and scale or remove only that.',
        answer=f'I follow the job from the source to the sink, and look for the first operator that is not backpressured but fully busy. Then I ask if all subtasks are busy or only one, which means skew, and if it uses CPU or waits. Here it waits for HTTP, so I use async I/O, a cache, or a join with a changelog stream. {link(PYF + "#flink-architecture", "More on Flink internals")}.')]
    b.append(scenario(22, 'flink-checkpoint-timeout', 'Flink checkpoints time out again and again', 'Flink',
        context='A trading firm writes orders to Kafka with exactly-once. Downstream systems stop receiving data, although the job is running.',
        symptoms=['The job is RUNNING, and the output topic is silent for readers with <code>read_committed</code>.', 'The last completed checkpoint is 50 minutes old.', 'Then the job restarts and repeats the work.'],
        logs='''Checkpoint 1187 of job 5d2c... expired before completing.
Checkpoint 1188 of job 5d2c... expired before completing.
org.apache.flink.util.FlinkRuntimeException: Exceeded checkpoint tolerable failure threshold.
subtask 14:  alignment 9 m 40 s   sync 80 ms   async 12 s   checkpointed size 210 MB''',
        causes=['Barriers wait behind buffered records, because of backpressure.', 'A large state, or slow storage.', 'A hot key that makes one subtask late.', 'A timeout that is too short for the state size.'],
        steps=['In the checkpoint history, see which part is long: alignment, sync or async.', 'A long alignment points to backpressure, not to storage.', 'Find the slow subtask, and compare its records with the others.'],
        root='A backpressured join delayed the barriers. No checkpoint completed, so the Kafka transactions were never committed, and readers saw nothing.',
        now='Turn on unaligned checkpoints: barriers then pass the buffered records. Raise the timeout to 20 minutes for the recovery.',
        fix='Remove the backpressure. Use incremental RocksDB checkpoints, a minimum pause, and buffer debloating. Keep the Kafka transaction timeout longer than the longest possible checkpoint gap.',
        conf='execution.checkpointing.interval=60s\nexecution.checkpointing.timeout=20min\nexecution.checkpointing.min-pause=30s\nexecution.checkpointing.unaligned.enabled=true\nexecution.checkpointing.incremental=true\nexecution.checkpointing.tolerable-failed-checkpoints=3\ntaskmanager.network.memory.buffer-debloat.enabled=true',
        prevent=['Test checkpoints at peak load and with full-size state.', 'Watch the trend of duration and size after each release.'],
        monitor=['Time since the last completed checkpoint: page after 3 intervals.', '<code>lastCheckpointDuration</code> and <code>lastCheckpointSize</code>.', 'Failed checkpoints in a row.'],
        why='With transactional sinks, a checkpoint is not only insurance. It is the moment at which results become visible, so checkpoint health is a business metric. Unaligned checkpoints treat the symptom: they store the buffered records, which makes checkpoints larger.',
        answer='I look at the checkpoint details. A long alignment means backpressure; a long async phase means large state or slow storage. Unaligned checkpoints help right away in the first case, and incremental checkpoints in the second. Then I remove the bottleneck. With an exactly-once Kafka sink I also check the transaction timeout, because an expired transaction loses output.'))
    b.append(scenario(23, 'flink-state-growth', 'Flink state grows past memory and disk', 'Flink',
        context='A streaming service keeps watch sessions per device. After two months the TaskManagers run out of disk.',
        symptoms=['The checkpoint size rises every day.', 'TaskManagers stop with "no space left on device".', 'Restarts take 25 minutes, because the state must be downloaded.'],
        logs='''java.io.IOException: No space left on device
  at org.rocksdb.RocksDB.put ...
lastCheckpointSize 1.9 TB (30 days ago: 0.8 TB)     active devices: 11 million     keys in state: 148 million
operator "session-join": table.exec.state.ttl = 0 (never)''',
        causes=['State without a TTL or a clean-up timer.', 'A regular SQL join, which keeps both sides for ever.', 'Keys that are used only once, such as random session ids.', 'Large values: lists of events in place of totals.'],
        steps=['Compare active keys with keys in state: 11 against 148 million.', 'Find the operator with the largest state in the checkpoint view.', 'Read its code or plan: a regular join without TTL.'],
        root='A regular join kept every device and every session since the start. Nothing ever removed old keys.',
        now='Add disk, or scale out from a savepoint, to win time.',
        fix='Replace the regular join with an interval join, which forgets rows after the time range. Set a TTL for the rest. State that is already there is not cleaned at once when you change the TTL, and a changed SQL plan may not accept the old savepoint, so plan a new start with replay.',
        conf='table.exec.state.ttl=48 h\nstate.backend.type=rocksdb\nexecution.checkpointing.incremental=true\nstate.backend.local-recovery=true',
        change='''SELECT s.device_id, s.title_id, d.plan
FROM sessions AS s
JOIN device_status AS d
  ON s.device_id = d.device_id
 AND d.status_ts BETWEEN s.start_ts - INTERVAL '2' HOUR AND s.start_ts + INTERVAL '10' MINUTE   -- both sides expire''', change_lang='sql',
        prevent=['Write the expected state size in the design: keys &times; bytes &times; time.', 'Every state descriptor has a TTL or a timer. Check it in review.'],
        monitor=['Checkpoint size against the forecast.', 'RocksDB disk use per TaskManager.', 'Restore time, measured in a test every month.'],
        why='Unlimited state is a leak that needs weeks to appear, so tests do not find it. It also makes recovery slower every day, long before the disk is full. A TTL is a business decision: after it, the job behaves as if the event never happened.',
        answer='I compare active keys with stored keys to prove the leak, then find the operator. The usual causes are missing TTLs and regular joins in SQL. The fix is a time limit: TTL, timers, or an interval join. I also keep totals and not lists of events. RocksDB and more disk only buy time.'))
    b.append(scenario(24, 'flink-upgrade', 'Upgrade a Flink job without losing its state', 'Flink',
        context='An insurer must add a rule to a job that has collected 60 days of driving behaviour. Reading the history again is impossible, because Kafka keeps 7 days.',
        symptoms=['The new version does not start from the savepoint.', 'The team thinks about starting with empty state.'],
        logs='''java.lang.IllegalStateException: Failed to rollback to checkpoint/savepoint s3://flink/savepoints/sp-21ab. Cannot map
checkpoint/savepoint state for operator 8f1c2d... to the new program, because the operator is not available in the new
program. If you want to allow to skip this, you can set the --allowNonRestoredState option on the CLI.''',
        causes=['Operators without a <code>uid</code>: the generated ids change when the graph changes.', 'An operator was removed or renamed.', 'The state type or serializer changed.', 'The maximum parallelism changed.'],
        steps=['Compare the list of operators of both versions.', 'Find the one without a <code>uid</code>: the new filter moved all generated ids.', 'Do not use <code>--allowNonRestoredState</code> yet. It would drop this state without a question.'],
        root='The stateful operator never had a <code>uid</code>. Adding a step changed its generated id, so Flink could not match it to the old state.',
        now='Keep the old version running from its savepoint; nothing is lost. Start the new version from the savepoint with <code>set_uid_hash</code> equal to the old id in the error message, and give the operator a real <code>uid</code> in a later step.',
        fix='A <code>uid</code> on each operator that has state, and an upgrade procedure: stop with a savepoint, start the new version from it, compare, and keep the old savepoint until the new job is stable.',
        conf='flink stop --savepointPath s3://flink/savepoints <job-id>\nflink run -d -s s3://flink/savepoints/sp-... --python job.py\n# rollback: start the old version with the same savepoint',
        lang='bash',
        prevent=['A CI test that restores the last production savepoint with the new code.', 'Set the maximum parallelism once, at the first deployment.', 'Use a schema with evolution rules, such as Avro, for large state types.'],
        monitor=['Records and state size after the start, against the values before.', 'Age and number of savepoints.'],
        why='State is a database without a migration tool, so the operator id is its table name. Decide the ids on the first day. For SQL jobs the planner creates the operators; a changed query often needs new state, so plan a parallel run that builds it up again.',
        answer='I stop the job with a savepoint and start the new version from it. That works if every stateful operator has a fixed uid, the state types can evolve, and the maximum parallelism is the same. If the ids were never set, I can map the old hash once with setUidHash. I use allowNonRestoredState only if I really want to drop that state. And I test the restore in CI.'))
    b.append(refs([('Flink 1.20: monitoring back pressure', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ops/monitoring/back_pressure/'),
                   ('Flink 1.20: checkpointing under backpressure', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ops/state/checkpointing_under_backpressure/'),
                   ('Flink 1.20: upgrading applications', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ops/upgrading/'),
                   ('Flink 1.20: savepoints', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ops/state/savepoints/')], V))
    return ('flink-scenarios', 'Flink Scenarios', b)


def kinesis_section():
    b = [scenario(25, 'kinesis-throttling', 'Kinesis rejects writes because of throughput limits', 'Kinesis',
        context='A ticket site puts sale events on a stream with 4 shards. A popular concert goes on sale at 10:00.',
        symptoms=['Write errors during the first minutes.', 'Some events are missing later, although the producer "has retries".', 'CPU and network of the application are fine.'],
        logs='''put_records response: FailedRecordCount 280 of 500
  ErrorCode: ProvisionedThroughputExceededException
  ErrorMessage: Rate exceeded for shard shardId-000000000002 in stream orders under account 123456789012.
WriteProvisionedThroughputExceeded (Sum, 1 min): 302,400    IncomingRecords: 3,960 per second''',
        causes=['The total is above the capacity: 1,000 records/s or 1 MB/s per shard.', 'One hot shard, with the total below the capacity.', 'Short bursts inside one second, which minute averages do not show.', 'Retries without backoff, which add more load.'],
        steps=['Compare incoming records with 4 &times; 1,000: at the limit.', 'Check the split over shards to exclude a hot key.', 'Read the code: it checks for exceptions, but not for <code>FailedRecordCount</code>.'],
        root='The sale needed about 9,000 records per second. The producer ignored partial failures: <code>PutRecords</code> answers with HTTP 200 even when some records were refused.',
        now='Double the shards twice, or switch the stream to on-demand. Retry only the failed records.',
        fix='Scale before known events, or use on-demand mode for traffic that cannot be planned. Join small events into larger records to avoid the record limit.',
        conf='aws kinesis update-shard-count --stream-name orders --target-shard-count 8 --scaling-type UNIFORM_SCALING\naws kinesis update-stream-mode --stream-arn "$ARN" --stream-mode-details StreamMode=ON_DEMAND',
        lang='bash',
        change='''import random
import time


def put_all(client, stream, records, attempts=6):
    """Send up to 500 records, and retry only the refused ones with exponential backoff and jitter."""
    for attempt in range(attempts):
        res = client.put_records(StreamName=stream, Records=records)
        if res['FailedRecordCount'] == 0:
            return []
        records = [r for r, out in zip(records, res['Records']) if 'ErrorCode' in out]
        time.sleep(random.uniform(0, min(5, 0.1 * 2 ** attempt)))
    return records                                        # the caller must store these, not drop them''',
        prevent=['Include on-sale events in the capacity calendar.', 'A unit test with a partial failure.'],
        monitor=['<code>WriteProvisioned<wbr>ThroughputExceeded</code> above 0.', '<code>PutRecords.ThrottledRecords</code> and <code>PutRecords.FailedRecords</code>.', 'Records left after the last retry.'],
        why='Throttling is the service keeping its contract. The data loss came from the client. A stream with headroom and a producer that handles partial failure are both needed. On-demand also has limits: it follows up to twice the earlier peak, and a single key is still limited to one shard.',
        answer=f'First I check whether the whole stream or one shard is at its limit. For the whole stream I add shards or use on-demand. In the producer I handle FailedRecordCount: retry only the failed records, with backoff and jitter, and store what still fails. {link(KIN + "#kinesis-producers", "Tested producer code is on the Kinesis page")}.')]
    b.append(scenario(26, 'kinesis-hot-shard', 'One hot shard, although the stream has enough capacity', 'Kinesis',
        context='A game sends player events with the partition key <code>game_region</code>. The stream has 20 shards and uses 30% of them.',
        symptoms=['Throttling, although the stream metrics look healthy.', 'Doubling the shards did not help.'],
        logs='''stream total: 6,100 records/s of 20,000 (30%)
shard-level IncomingRecords (per second):  shardId-...07  1,000   shardId-...12  1,000   others  0 to 680
distinct partition keys in a sample: 9''',
        causes=['Few distinct keys.', 'One key with much more traffic than the others.', 'An uneven hash range after a manual split.'],
        steps=['Turn on shard-level metrics, or sample the keys.', 'Count the distinct keys: 9 regions for 20 shards. At least 11 shards must be empty.', 'Ask which consumer needs the order per region: none.'],
        root='The partition key has only nine values, and two regions each need more than one shard can give.',
        now='Add a random suffix to the two busy keys in the producer.',
        fix='Use <code>player_id</code> as the key. Order per player is what the consumers need. Splitting the shard does not help here, because one key always hashes to one shard.',
        conf='aws kinesis enable-enhanced-monitoring --stream-name game-events --shard-level-metrics IncomingRecords IncomingBytes WriteProvisionedThroughputExceeded',
        lang='bash',
        change='''import hashlib
from collections import Counter


def shard_share(keys, shards):
    """Estimate how a sample of keys spreads over equal hash ranges. Run it before choosing a key."""
    hits = Counter(int(hashlib.md5(k.encode()).hexdigest(), 16) * shards // 2 ** 128 for k in keys)
    return max(hits.values()) / len(keys) * shards       # 1.0 is perfectly even


assert shard_share(['IN'] * 100, 10) == 10.0''',
        prevent=['Choose a key with many more values than shards.', 'Run <code>shard_share</code> on a sample of production data in the design review.'],
        monitor=['Largest shard divided by the average shard.', 'Throttled records while the total is below 70%.'],
        why='Capacity in Kinesis is per shard, and a key cannot be divided. So the stream total says little. The number of distinct keys, and the share of the largest one, decide how much of the capacity you can really use.',
        answer='If the total is low but writes are throttled, the key distribution is the problem. I confirm it with shard-level metrics and by counting keys. Splitting only helps when several busy keys share a shard, not when one key is too big. I move to a key with high cardinality, such as the player id, or salt the hot key when order is not required.'))
    b.append(scenario(27, 'kinesis-retention', 'A Kinesis consumer falls behind the retention', 'Kinesis',
        context='A weather service runs a Lambda consumer. On Friday evening one weather station starts to send records without a wind speed. On Monday the reports for that shard are a full day behind, and some batches are lost.',
        symptoms=['<code>IteratorAge</code> climbs in a straight line for one shard.', 'It stops climbing at 24 hours. That is not a recovery: batches now expire while the function still retries them.', 'Lambda errors repeat with the same batch.'],
        logs='''GetRecords.IteratorAgeMilliseconds (Maximum):  Fri 18:00  900   Sat 06:00  43,200,000   Sat 18:00  86,400,000   Sun  86,400,000
Lambda: KeyError: 'wind_speed'   batch 100   shardId-000000000001   retried 1,912 times''',
        causes=['A poison record that blocks its shard.', 'A consumer that is too slow.', 'The consumer was stopped.', 'Too many consumers share the 5 reads per second.'],
        steps=['All shards or one? One, so it is bad data and not capacity.', 'Read the function\'s error log for the batch.', 'Check the event source mapping: no maximum age, no retry limit, no failure destination.'],
        root='By default, Lambda retries a failed batch until the records expire. Each bad record blocked the shard until its batch was 24 hours old and expired. The batch was lost with its good records, and everything behind it waited. The next bad record then did the same.',
        now='Increase the retention to 7 days at once. It protects the records that still exist. Then limit the retries, and let the function skip the bad record.',
        fix='Return partial batch failures, divide the batch on error, limit retries and age, and send failures to a queue. Retention must cover a long weekend.',
        conf='''{
  "FunctionResponseTypes": ["ReportBatchItemFailures"],
  "BisectBatchOnFunctionError": true,
  "MaximumRetryAttempts": 5,
  "MaximumRecordAgeInSeconds": 21600,
  "DestinationConfig": {"OnFailure": {"Destination": "arn:aws:sqs:ap-south-1:123456789012:weather-failed"}}
}''', lang='json',
        change='''import base64
import json


def handler(event, context):
    """Report the first failed record: Lambda goes on from there and not from the start of the batch."""
    for record in event['Records']:
        try:
            store(json.loads(base64.b64decode(record['kinesis']['data'])))
        except Exception as e:
            print(json.dumps({'error': repr(e), 'sequence': record['kinesis']['sequenceNumber']}))
            return {'batchItemFailures': [{'itemIdentifier': record['kinesis']['sequenceNumber']}]}
    return {'batchItemFailures': []}


def store(reading):
    if 'wind_speed' not in reading:
        raise ValueError('wind_speed is missing')         # then write the reading to the database''',
        prevent=['Retention of at least 72 hours for every stream that matters.', 'A test with one bad record in the middle of a batch.'],
        monitor=['Iterator age: warn at 10% and page at 50% of the retention.', 'Messages in the failure queue.', 'Throttles and errors of the function.'],
        why='The retention is the time you have to notice and repair. 24 hours is less than a weekend. The failure queue receives only metadata: shard and sequence numbers, not the data. So someone must handle it while the records still exist in the stream.',
        answer='I raise the retention first, because that stops the loss. Then I see if all shards are late, which means capacity, or only one, which means a poison record. For Lambda I set bisect, a retry limit, a maximum age and a failure destination, and return partial failures. The alarm is on iterator age as a share of the retention.'))
    b.append(scenario(28, 'kinesis-resharding', 'Resharding disturbs the consumers', 'Kinesis',
        context='A bank doubles the shards of its card stream at noon. For some accounts, the balance shows an older transaction last.',
        symptoms=['Wrong order for some accounts, for a few minutes after the change.', 'A peak in iterator age.', 'Duplicates in the output of a custom consumer.'],
        logs='''ListShards: shardId-...02 (CLOSED)  children: shardId-...05, shardId-...06 (parent shardId-...02)
custom consumer: started shardId-...05 at 12:00:41, finished shardId-...02 at 12:06:10
account A-77: seq 496...120 (parent) processed at 12:05:58, after seq 496...901 (child) at 12:01:12''',
        causes=['A consumer that reads child shards before the parent is finished.', 'A consumer that reads the shard list only at the start.', 'Changes of leases that repeat the last records.', 'A connector with a known problem during resharding.'],
        steps=['Compare the processing times of parent and child records for one key.', 'Read how the consumer finds new shards.', 'Check the version notes of the connector.'],
        root='A self-written consumer started the new shards at once. The closed parent still had five minutes of backlog for the same keys.',
        now='Recalculate the affected accounts in event-time order.',
        fix='Use KCL or an engine that reads a parent to its end before the children. Let the sink accept only newer versions, so that order in the consumer is no longer critical.',
        conf='Reshard at a quiet time, when the backlog is near zero. <code>UpdateShardCount</code> can at most double or halve the count in one call, and the number of calls per 24 hours is limited.',
        change='''def ready_shards(shards, finished):
    """Shards that may be read now: every parent that still exists must be finished first."""
    known = {s['ShardId'] for s in shards}
    ready = []
    for s in shards:
        parents = {s.get('ParentShardId'), s.get('AdjacentParentShardId')} - {None}
        if s['ShardId'] not in finished and all(q in finished or q not in known for q in parents):
            ready.append(s['ShardId'])
    return ready


tree = [{'ShardId': '2'}, {'ShardId': '5', 'ParentShardId': '2'}, {'ShardId': '6', 'ParentShardId': '2'}]
assert ready_shards(tree, set()) == ['2'] and ready_shards(tree, {'2'}) == ['5', '6']''',
        prevent=['Do not write your own shard management.', 'Test a reshard under load before you need it.'],
        monitor=['Iterator age per shard during the change.', 'Open shards against shards with an active reader.', 'Updates refused because they were older.'],
        why='Resharding changes which shard owns a key, so the order of a key goes from the parent to the child. The libraries handle this rule. It is another reason to put a version in the data: infrastructure changes then cannot change the result.',
        answer='After a split, older records of a key are in the closed parent and new ones in the child. A correct consumer finishes the parent first. KCL does that. I reshard when the lag is small, I expect a short peak and some duplicates, and I keep the sink idempotent and version-aware.'))
    b.append(refs([('Kinesis quotas', 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html'),
                   ('Kinesis: resharding', 'https://docs.aws.amazon.com/streams/latest/dev/kinesis-using-sdk-java-resharding.html'),
                   ('Lambda with Kinesis: error handling', 'https://docs.aws.amazon.com/lambda/latest/dg/kinesis-on-failure-destination.html'),
                   ('Kinesis monitoring', 'https://docs.aws.amazon.com/streams/latest/dev/monitoring-with-cloudwatch.html')], V))
    return ('kinesis-scenarios', 'Kinesis Scenarios', b)


def firehose_section():
    b = [scenario(29, 'firehose-s3-fails', 'Firehose cannot deliver to S3', 'Firehose',
        context='A health-app team turns on encryption with its own KMS key for the data lake bucket. The next morning, no new files are there.',
        symptoms=['<code>DeliveryToS3.DataFreshness</code> grows.', 'Producers still get successful answers.', 'No error files either, because they go to the same bucket.'],
        logs='''DeliveryToS3.Success  0     DeliveryToS3.DataFreshness  31,440 s     IncomingRecords  normal
{"deliveryStreamARN":"arn:aws:firehose:ap-south-1:123456789012:deliverystream/health-events","destination":"arn:aws:s3:::health-lake",
 "message":"Access was denied. Ensure that the trust policy for the provided IAM role allows Firehose to assume the role,
 and the access policy allows access to the S3 bucket.","errorCode":"S3.AccessDenied"}''',
        causes=['The role lacks permission for the bucket or the KMS key.', 'A bucket policy or an organisation policy blocks the role.', 'The bucket was deleted or renamed.', 'The KMS key is disabled.'],
        steps=['Read the delivery error log. It must be turned on.', 'Compare the time of the first failure with the change log: the encryption change.', 'Check the key policy and the role: <code>kms:GenerateDataKey</code> and <code>kms:Decrypt</code> are missing.'],
        root='The bucket uses a new customer-managed key, and the Firehose role may not use it.',
        now='Add the KMS permission today. With Direct PUT, Firehose keeps the data for 24 hours only. After that it is lost.',
        fix='Manage the bucket, key, role and delivery stream in one template. A change of the key is then tested with a delivery.',
        conf='''{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:AbortMultipartUpload", "s3:GetBucketLocation", "s3:GetObject", "s3:ListBucket", "s3:ListBucketMultipartUploads", "s3:PutObject"],
     "Resource": ["arn:aws:s3:::health-lake", "arn:aws:s3:::health-lake/*"]},
    {"Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"], "Resource": "arn:aws:kms:ap-south-1:123456789012:key/KEY-ID",
     "Condition": {"StringEquals": {"kms:ViaService": "s3.ap-south-1.amazonaws.com"}}}
  ]
}''', lang='json',
        prevent=['Alarm on freshness, not only on errors.', 'For important data, put a Kinesis stream with longer retention in front.'],
        monitor=['<code>DeliveryToS3.DataFreshness</code>: alert at 3 times the buffer interval.', '<code>DeliveryToS3.Success</code> below 1.', 'Entries in the delivery error log.'],
        why='Firehose separates the producer from the destination, so producers see success while nothing arrives. Freshness is the only metric that measures the promise you made to users. The 24-hour limit makes this a same-day incident.',
        answer='I look at data freshness and the error log of the stream. S3.AccessDenied usually means the role, the bucket policy or the KMS key. I have 24 hours with Direct PUT before data is lost, so I fix the permission first. Later I put everything in one template, alarm on freshness, and consider a Kinesis stream as source for longer protection.')]
    b.append(scenario(30, 'firehose-lambda-fails', 'The Firehose Lambda transformation fails', 'Firehose',
        context='A payments team masks card numbers in a Lambda function. After a release, the search index receives 60% of the usual records.',
        symptoms=['Objects appear under the <code>processing-failed</code> prefix.', 'The function has no errors in its own metrics.', 'Only some records are affected.'],
        logs='''errorCode: Lambda.MissingRecordId   "One or more record Ids were not returned. Ensure that the Lambda function returns all received record Ids."
ExecuteProcessing.Success 0.61     ExecuteProcessing.Duration p99 41,000 ms
s3://pay-backup/errors/processing-failed/2026/12/08/...''',
        causes=['The function does not return each <code>recordId</code> exactly once.', 'Time-out.', 'The answer is over the Lambda limit of 6 MB.', 'Firehose may not invoke the function.'],
        steps=['Read the error code in the log: it names the contract that was broken.', 'Compare input and output of one test event.', 'Find the change: the new version skips test cards with <code>continue</code>.'],
        root='The function left out the records it did not want. Firehose treats a missing id as a failure of the whole batch, retries it, and then writes the batch to the error prefix.',
        now='Roll back the function. Process the files in the error prefix again after the fix: they hold the original data in Base64.',
        fix='Return <code>Dropped</code> for records that you do not want, and <code>ProcessingFailed</code> for broken ones. Catch errors per record, so one record cannot fail the batch.',
        conf='Function timeout 5 minutes at most. Transform buffer 1 MB, so that the answer stays under 6 MB. Keep the source backup turned on.',
        change='''import base64
import json


def handler(event, context):
    return {'records': [one(r) for r in event['records']]}       # the same ids, once each


def one(r):
    try:
        e = json.loads(base64.b64decode(r['data']))
        if e.get('test_card'):
            return {'recordId': r['recordId'], 'result': 'Dropped', 'data': r['data']}
        e['card'] = '*' * 12 + e['card'][-4:]
        data = base64.b64encode((json.dumps(e) + '\\n').encode()).decode()
        return {'recordId': r['recordId'], 'result': 'Ok', 'data': data}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {'recordId': r['recordId'], 'result': 'ProcessingFailed', 'data': r['data']}''',
        prevent=['Unit test: ids out = ids in, with a bad record and an unwanted one.', 'Release with a Lambda alias and shift the traffic slowly.'],
        monitor=['<code>ExecuteProcessing.Success</code> below 1.', 'Objects in <code>processing-failed</code>.', 'Function duration against its limit.'],
        why='The function is part of a protocol: every record must have an answer. The error prefix also receives the unmasked original data, so it needs the same protection as the source, and that is easy to forget.',
        answer='The error code tells me which rule was broken: missing ids, time-out or access. Every input record must come back exactly once as Ok, Dropped or ProcessingFailed. I handle errors per record, replay the error prefix after the fix, and protect that prefix, because it contains the untransformed data.'))
    b.append(scenario(31, 'firehose-small-files', 'Dynamic partitioning creates thousands of small files', 'Firehose',
        context='A delivery company partitions scans by <code>depot</code> and <code>hour</code> for 900 depots. Athena becomes slow, and part of the data goes to the error prefix.',
        symptoms=['Files of 20 to 60 KB.', 'Athena queries read few bytes, but take minutes.', 'Errors about active partitions at the start of each hour.'],
        logs='''PartitionCount 900     PartitionCountExceeded 1
errors/partitioning-failed/ ... "The number of active partitions exceeds the limit"
objects written: 86,400 a day     average size 41 KB     3.5 GB a day''',
        causes=['A partition key with many values.', 'A buffer interval that ends before the buffer is full.', 'Little traffic per partition.', 'Two hours are open at the same time around the change of the hour.'],
        steps=['Calculate bytes per file: 900 depots &times; 96 intervals of 15 minutes = 86,400 files, and 3.5 GB &divide; 86,400 = 41 KB.', 'Compare the active partitions with the limit of 500.', 'Ask which filters the analysts use: the date always, the depot sometimes.'],
        root='Each depot and hour has its own buffer, and each buffer is written after at most 15 minutes, however small it is.',
        now='Request a higher partition limit to stop the errors. Compact the last days with an Athena CTAS query or a Spark job.',
        fix='Partition only by date, and keep the depot as a column. In Parquet, sorting by depot during a daily compaction gives most of the speed. An Iceberg table with compaction is a good alternative.',
        conf='Prefix: <code>scans/dt=!{partitionKeyFromQuery:dt}/</code>, buffer 128 MB and 900 seconds, Parquet. The partitioning of an existing delivery stream has limits on changes, so create a new stream and switch producers.',
        change='''INSERT INTO scans_compact                          -- partitioned by dt, sorted by depot
SELECT scan_id, parcel_id, status, scanned_at, depot, dt
FROM scans_raw
WHERE dt = '2026-12-01'
ORDER BY depot''', change_lang='sql',
        prevent=['Calculate before you choose: daily bytes &divide; partitions &divide; flushes per day. Under 64 MB is too small.', 'Never partition by an id.'],
        monitor=['Average object size per prefix and day.', '<code>PartitionCount</code> against the limit, <code>PartitionCountExceeded</code>.'],
        why='Dynamic partitioning gives each value its own buffer, so it divides your traffic. It is worth it for a few large groups. Partitioning and dynamic partitioning fees per object also rise with the number of files.',
        answer='Each combination of partition values has its own buffer, and the interval writes it even if it is nearly empty. I calculate the bytes per partition per flush. If that is small, I partition by date only, use columnar files, and compact each day. The partition limit can be raised, but that treats the error and not the small files.'))
    b.append(scenario(32, 'firehose-redshift-fails', 'Firehose cannot load into Redshift', 'Firehose',
        context='A subscription business loads events into Redshift through Firehose. An engineer adds a column to the JSON, and the morning report has no data.',
        symptoms=['Files arrive in the intermediate S3 bucket.', 'The Redshift table gets no new rows.', 'Objects appear under <code>errors/manifests</code>.'],
        logs='''DeliveryToRedshift.Success 0     DeliveryToS3.Success 1
errorCode: Redshift.DataLoadFailed   "Failed to load data. Check the STL_LOAD_ERRORS table for details."
stl_load_errors: colname plan_code  type varchar(8)  raw_field_value "ANNUAL_PREMIUM"  err_reason "String length exceeds DDL length"''',
        causes=['The data does not fit the table: length, type or missing column.', 'Wrong COPY options.', 'Firehose cannot reach the cluster, or the password changed.', 'The cluster is paused, read-only or full.'],
        steps=['S3 is fine, so the problem is the COPY step.', 'Read <code>stl_load_errors</code>, or <code>sys_load_error_detail</code> on Serverless.', 'Compare the table with the new JSON.'],
        root='A new plan name was longer than the column. COPY rejected the file, Firehose retried for the configured time, and then skipped the batch.',
        now='Widen the column, then load the skipped files again with COPY and the manifest files from the error prefix.',
        fix='Load into a staging table with wide columns, then validate and MERGE into the reporting table. Agree on changes of the event schema before the release.',
        conf='COPY options: <code>FORMAT AS JSON \'auto\' TIMEFORMAT \'auto\' TRUNCATECOLUMNS</code>. Truncation is fine for free text, not for codes: there it hides the error. Set the retry duration to 7,200 seconds, the maximum.',
        change='''ALTER TABLE events_staging ALTER COLUMN plan_code TYPE varchar(64);

COPY events_staging
FROM 's3://sub-intermediate/errors/manifests/2026/12/08/manifest-file'
IAM_ROLE 'arn:aws:iam::123456789012:role/redshift-copy'
MANIFEST FORMAT AS JSON 'auto' TIMEFORMAT 'auto';

BEGIN;                                             -- a reload can repeat rows, so replace by event_id
DELETE FROM events USING events_staging s WHERE events.event_id = s.event_id;
INSERT INTO events SELECT DISTINCT * FROM events_staging;
DELETE FROM events_staging;
COMMIT;''', change_lang='sql',
        prevent=['A schema check in the producer\'s release.', 'A rehearsal of the manifest reload.'],
        monitor=['<code>DeliveryToRedshift.Success</code> and data freshness.', 'New rows per hour in the target table.', 'Objects in the manifest error prefix.'],
        why='There are two steps with different failures: S3 delivery and COPY. The files stay in S3, so the data is safe, but nobody loads the skipped manifests for you. Treat the reload as a normal procedure and not as a rescue.',
        answer='I look at which step fails. If S3 succeeds and Redshift does not, I read stl_load_errors for the column and the reason. I fix the table, then COPY the skipped files with their manifests. A staging table with wide types and a keyed merge make the pipeline accept small changes and make reloads safe.'))
    b.append(scenario(33, 'firehose-duplicates', 'Duplicate records after producer retries to Firehose', 'Firehose',
        context='A factory sends machine events straight to Firehose. The monthly count of produced items is 0.8% too high.',
        symptoms=['Equal event ids in different files.', 'Most duplicates come from times with a bad network.', 'Firehose metrics look normal.'],
        logs='''put_record_batch: ReadTimeoutError after 60 s, retrying (attempt 2)
event M4-88120 in  .../2026/12/05/10/items-1-...-a1.parquet   and  .../2026/12/05/10/items-1-...-b7.parquet
count(*) 4,120,551     count(DISTINCT event_id) 4,087,850''',
        causes=['A time-out, although the service had stored the records. The retry stores them again.', 'A retry of the complete batch after a partial failure.', 'A producer that starts again and reads its local file again.', 'Delivery retries, for destinations where AWS documents possible duplicates.'],
        steps=['Compare the times of the duplicates with the time-outs in the producer log.', 'Read the retry code: it repeats all 500 records, not only the failed ones.', 'Check that an id exists in the event: yes.'],
        root='The answer was lost on the network, not the request. Firehose has no idempotency key, so it cannot recognise the second request.',
        now='Correct the report with <code>count(DISTINCT event_id)</code>.',
        fix='Retry only the failed records, and accept that time-outs can repeat data. Remove duplicates where the data is read: a daily job that keeps one row per id, or an Iceberg table that is updated by key.',
        conf='Firehose can write to Iceberg tables with unique keys and an update operation per record. That changes "append twice" into "write the same row twice".',
        change='''CREATE TABLE items_clean
WITH (format = 'PARQUET', partitioned_by = ARRAY['dt'], external_location = 's3://factory-lake/items_clean/') AS
SELECT event_id, machine_id, item_count, event_time, dt
FROM (SELECT *, row_number() OVER (PARTITION BY event_id ORDER BY arrived_at) AS rn
      FROM items_raw WHERE dt BETWEEN '2026-12-01' AND '2026-12-07')
WHERE rn = 1''', change_lang='sql',
        prevent=['An id in each event, made at the machine and not at the sender.', 'Reports read the clean table, never the raw one.'],
        monitor=['Duplicate rate per day.', 'Producer time-outs and retries.'],
        why='A client that gets no answer can only choose between a possible loss and a possible duplicate. Choose the duplicate, because it can be repaired. The place for the repair is the first table that people use.',
        answer='A time-out does not say whether the record was stored, so a retry can create a duplicate, and Firehose has no deduplication. I retry only failed records, carry an event id from the source, and deduplicate in the silver table or use an Iceberg table with a key. Reports use that table.'))
    b.append(refs([('Firehose: data delivery', 'https://docs.aws.amazon.com/firehose/latest/dev/basic-deliver.html'),
                   ('Firehose: CloudWatch Logs error codes', 'https://docs.aws.amazon.com/firehose/latest/dev/monitoring-with-cloudwatch-logs.html'),
                   ('Firehose: data transformation', 'https://docs.aws.amazon.com/firehose/latest/dev/data-transformation.html'),
                   ('Firehose: dynamic partitioning', 'https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html')], V))
    return ('firehose-scenarios', 'Firehose Scenarios', b)


def platform_section():
    b = [scenario(34, 'cross-account-access', 'Cross-account access to Kafka or Kinesis fails', 'Security',
        context='A holding company moves analytics into its own AWS account. The job there cannot read the payment stream in the production account.',
        symptoms=['The role in the analytics account has the permission, and access is still denied.', 'Kinesis says "not authorized"; MSK says only "Access denied".', 'The same code works inside the production account.'],
        logs='''AccessDeniedException: User: arn:aws:sts::222222222222:assumed-role/analytics-job/s1 is not authorized to perform: kinesis:GetRecords
on resource: arn:aws:kinesis:ap-south-1:111111111111:stream/payments because no resource-based policy allows the kinesis:GetRecords action
after adding the policy: KMS AccessDeniedException ... kms:Decrypt
MSK: org.apache.kafka.common.errors.SaslAuthenticationException: [5e2f...]: Access denied''',
        causes=['Only one side allows the access. Both accounts must allow it.', 'The stream uses the AWS managed key <code>alias/aws/kinesis</code>, which cannot be shared.', 'The client uses the stream name and not the ARN.', 'For MSK: no network path, or no cluster policy.'],
        steps=['Read the message: "no resource-based policy" means the production side.', 'Fix it, and read the next message: KMS.', 'For MSK test in this order: DNS, port 9098 or the multi-VPC port, authentication, then authorization.'],
        root='The production account had no policy on the stream, and the stream was encrypted with the AWS managed key.',
        now='Let the job assume a role in the production account. This works with both key types, because the caller is then inside that account.',
        fix='Choose one pattern for the company: a resource policy plus a customer-managed key, or a reader role per consumer. For MSK use multi-VPC private connectivity with a cluster policy.',
        conf='''{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "AnalyticsMayRead", "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::222222222222:role/analytics-job"},
    "Action": ["kinesis:DescribeStreamSummary", "kinesis:ListShards", "kinesis:GetShardIterator", "kinesis:GetRecords"],
    "Resource": "arn:aws:kinesis:ap-south-1:111111111111:stream/payments"
  }]
}''', lang='json',
        change='''import boto3


def reader_client(role_arn, external_id, region='ap-south-1'):
    """Short-lived credentials of a reader role in the account that owns the stream."""
    c = boto3.client('sts').assume_role(RoleArn=role_arn, RoleSessionName='payments-reader',
                                        ExternalId=external_id, DurationSeconds=3600)['Credentials']
    return boto3.client('kinesis', region_name=region, aws_access_key_id=c['AccessKeyId'],
                        aws_secret_access_key=c['SecretAccessKey'], aws_session_token=c['SessionToken'])''',
        prevent=['Policies as code, reviewed by the owner of the data.', 'Use customer-managed keys for every stream that may be shared.', 'A connection test in the onboarding of each consumer.'],
        monitor=['<code>AccessDenied</code> events in CloudTrail, by principal.', 'A yearly review of all cross-account principals.'],
        why='Cross-account access is an agreement between two owners, so it needs a yes on both sides, and a third yes from the key. A role in the owner\'s account keeps control in one place. A resource policy is easier for services that cannot assume roles.',
        answer='I check three layers: the identity policy of the caller, the resource policy of the stream or cluster, and the KMS key policy. An AWS managed key cannot be used from another account, so I need a customer-managed key, or a role in the owning account. For MSK I also need the network path, usually multi-VPC connectivity. The error text tells which layer refused.')]
    b.append(scenario(35, 'regional-outage', 'The streaming platform must survive a regional outage', 'Disaster recovery',
        context='A payment processor runs in Mumbai. The regulator asks for a tested recovery in Hyderabad: at most 5 minutes of data loss (RPO), and service again within 60 minutes (RTO).',
        symptoms=['Exercise scenario: producers get time-outs from all zones at 11:20.', 'The replica cluster in Hyderabad has data, but nobody is sure how complete it is.', 'Consumers do not know where to start.'],
        logs='''11:20  Mumbai: all brokers unreachable
11:24  MSK Replicator: ReplicationLatency (Maximum, last value) 38 s     MessageLag 11,204
11:41  decision to fail over            <- 21 minutes: nobody was allowed to decide
11:52  producers on the Hyderabad cluster
12:03  consumers started, 1.9 million records repeated, reconciliation running''',
        causes=['Streams, checkpoints and tables all live in one Region.', 'Replication is asynchronous, so the last seconds are missing.', 'The failover was never practised from start to end.'],
        steps=['List each component with its state: topics, offsets, schemas, checkpoints, tables, secrets, quotas.', 'For each, write the RPO that its replication can give.', 'Measure the decision time. Here it was the longest step.'],
        root='The technology was able to meet the target. The plan was missing: no decision rule, no start order, and no idea how consumers find their position.',
        now='Fail over in a fixed order: stop writers in the failed Region if you can reach them, move producers, start stream jobs, then the sinks. Reconcile before you tell partners that the data is complete.',
        fix='Choose the pattern by the cost of an hour of downtime, as in the table below. Make consumers idempotent, so they can start earlier than needed. Practise twice a year, and also practise the way back.',
        conf='# consumer after failover: start at a safe time before the outage, duplicates are removed by key\nkafka-consumer-groups.sh --bootstrap-server "$HYD" --command-config client.properties --group ledger-writer \\\n  --topic payments.v1 --reset-offsets --to-datetime 2026-12-08T11:10:00.000 --execute',
        lang='bash',
        prevent=['Producers keep recent events in an outbox, so the missing seconds can be sent again.', 'Schemas, topics, roles and quotas exist in both Regions, from the same code.', 'One named person, and a deputy, may decide the failover.'],
        monitor=['Replication latency against the RPO, all the time.', 'A test record every minute, from a producer in Region A to a consumer in Region B.', 'Date and result of the last exercise.'],
        why='RPO comes from asynchronous replication, and RTO mostly from people and procedures. Kinesis has no built-in replication to another Region, so you need a consumer that copies, or producers that write to both. Flink and Spark checkpoints are tied to the offsets of one cluster, so after a failover jobs start from a time, not from a checkpoint.',
        answer='I start with RPO and RTO, not with tools. For Kafka on AWS I replicate topics and group offsets with MSK Replicator, and tables with storage replication. Because replication is asynchronous, I expect to lose or repeat some seconds: producers send again from an outbox, and consumers start a few minutes earlier and remove duplicates by key. The decision rule and regular exercises matter more than the technology.'))
    b += [h3('Choosing a disaster-recovery pattern for streams'),
          table(['Pattern', 'How it works', 'Data loss', 'Time to recover', 'Relative cost'], [
              ['Backup and restore', 'Raw data copied to a bucket in another Region; everything else from code', 'Minutes to hours', 'Hours', 'Lowest'],
              ['Pilot light', 'Cluster and topics replicate; jobs are deployed but stopped', 'Seconds to minutes', 'Under an hour', 'Medium'],
              ['Warm standby', 'Jobs run in both Regions at small size; scale at failover', 'Seconds', 'Minutes', 'High'],
              ['Active-active', 'Both Regions take writes; each customer has a home Region', 'Seconds', 'Near zero for unaffected customers', 'Highest, with conflict rules']]),
          note('These are typical ranges for planning. Your own exercise gives the real values.'),
          refs([('Kinesis: cross-account access with resource policies', 'https://docs.aws.amazon.com/streams/latest/dev/controlling-access.html'),
                ('MSK: multi-VPC private connectivity', 'https://docs.aws.amazon.com/msk/latest/developerguide/aws-access-mult-vpc.html'),
                ('MSK Replicator', 'https://docs.aws.amazon.com/msk/latest/developerguide/msk-replicator.html'),
                ('AWS: disaster recovery options', 'https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html')], V)]
    return ('platform-scenarios', 'Security and Disaster-Recovery Scenarios', b)


SECTIONS = [flink_section, kinesis_section, firehose_section, platform_section]
