"""Production scenarios 1-12: Kafka, schemas, Debezium and bad records."""
from scenario import *
from sec_compare_a import KAF, link


def kafka_flow_section():
    b = [scenario(1, 'kafka-lag', 'Kafka consumer lag grows all day', 'Kafka',
        context='A payments company sends settlement events to a ledger service. The finance team sees balances that are an hour old by 13:00.',
        symptoms=['Lag rises from 09:00 and falls only at night.', 'No errors in the consumer log.', 'Adding two consumer instances changed nothing.'],
        logs='''GROUP          TOPIC           PARTITION  CURRENT-OFFSET  LOG-END-OFFSET  LAG     CONSUMER-ID
ledger-writer  settlement.v1   0          9120331         12097112        2976781 ledger-1
ledger-writer  settlement.v1   1          9118200         12093954        2975754 ledger-2
ledger-writer  settlement.v1   2          9121007         12098090        2977083 ledger-3
ledger-writer  -               -          -               -               -       ledger-4   (no partition)
ledger-writer  -               -          -               -               -       ledger-5   (no partition)
consumer: records-consumed-rate 610/s per instance   producer: 2,450/s   database commit avg 1.4 ms''',
        causes=['Processing is slower than the input.', 'Fewer partitions than consumers, so some consumers are idle.', 'One slow or hot partition.', 'Frequent rebalances.', 'Reading with <code>read_committed</code> behind an open transaction.'],
        steps=['Is lag equal on all partitions? Yes here, so it is capacity and not skew.', 'Compare the input rate with the consumed rate: 2,450 against 1,830 per second.', 'Count instances with no partition: two.', 'Time one record: 1.4 of 1.6 ms is a database commit, and 1 second &divide; 1.6 ms is about 610 records.'],
        root='Three partitions allow three active consumers, and each commits to the database once per record. The maximum is about 1,830 records/s.',
        now='Write to the database in batches of 500 with one commit. If the release takes time, increase the topic\'s retention first, so nothing expires while you work.',
        fix='Batch the writes and commit the offset after each batch. Then plan partitions for the peak: 12 partitions give room for four times the instances. Adding partitions changes the key mapping, so drain the topic first if order per key matters.',
        conf='max.poll.records=500\nfetch.min.bytes=65536\n# topic, after draining: kafka-topics.sh --alter --topic settlement.v1 --partitions 12',
        change='''def process(consumer, db):
    """One database transaction and one offset commit per batch, in that order."""
    msgs = [m for m in consumer.consume(num_messages=500, timeout=1.0) if not failed(m)]
    if not msgs:
        return 0
    with db.transaction() as tx:                          # all rows or none
        tx.upsert_many('ledger', [decode(m) for m in msgs], key='settlement_id')
    consumer.commit(asynchronous=False)                   # only after the data is safe
    return len(msgs)


def failed(m):
    """A broker error is raised, not skipped: nothing is committed, and the restart reads the batch again."""
    if m.error():
        raise RuntimeError(m.error())
    return False


def decode(m):
    import json
    return json.loads(m.value())''',
        prevent=['Load-test the consumer at twice the peak before launch.', 'Write down the maximum rate of each consumer next to its partition count.'],
        monitor=['Lag in seconds, not only in records.', 'Consumed rate against produced rate.', 'Number of group members without a partition.'],
        why='Lag is a symptom of a rate difference. The limit is partitions multiplied by the rate of one consumer, so look at time per record before you add machines. Adding partitions is a one-way change with consequences for order, while batching is free.',
        answer='I first check whether lag is on all partitions or a few. If it is on all, the group is too slow: I compare input rate with processing rate and measure where the time goes. Usually it is the sink. I batch the writes, commit offsets after the write, and only then scale instances, up to the partition count. I protect the data with longer retention while I fix it.')]
    b.append(scenario(2, 'kafka-skew', 'One Kafka partition gets most of the traffic', 'Kafka',
        context='A marketplace uses the seller id as the key for order events. One seller runs a flash sale.',
        symptoms=['Lag on one partition of twelve; the others are at zero.', 'One broker has far more network traffic than the others.', 'More consumers do not help.'],
        logs='''partition  records/min  bytes/min   lag
0              8,120      7.9 MB      0
5            412,300    401.2 MB   1,904,771
7              7,990      7.8 MB      0
top keys in partition 5: S-88213 97.6%, S-10422 0.4%''',
        causes=['One key has far more events than the rest.', 'A constant or null-like key, such as <code>"unknown"</code>.', 'A custom partitioner with a bug.', 'Too few distinct keys for the number of partitions.'],
        steps=['Compare end offsets per partition one minute apart.', 'Sample the busy partition and count its keys.', 'Check whether the key comes from a default value.', 'Ask which order the consumers really need: per seller, or per order?'],
        root='All events of seller S-88213 hash to partition 5. Per-seller order was never a requirement; per-order order is.',
        now='Give the partition\'s consumer more CPU and larger batches. If the topic feeds independent systems, start a second group that handles only this seller.',
        fix='Use <code>order_id</code> as the key. Order per order is kept, and the load is even. If per-seller totals are needed, calculate partial totals per (seller, part) and add them in a second step.',
        conf='Create a new topic, for example <code>orders.v2</code>, for the new key. Changing the key in place mixes old and new placement, and breaks order for events already in flight.',
        change='''def salted_key(seller_id, order_id, hot, parts=16):
    """Keep normal sellers on one partition; spread only the known hot ones."""
    import zlib
    if seller_id not in hot:
        return seller_id
    return f'{seller_id}#{zlib.crc32(order_id.encode()) % parts}'


assert salted_key('S-1', 'O-9', {'S-2'}) == 'S-1'
assert salted_key('S-2', 'O-9', {'S-2'}) == salted_key('S-2', 'O-9', {'S-2'})''',
        prevent=['Review the top 10 keys of a sample day before choosing a key.', 'Reject default values in the key field at the producer.'],
        monitor=['Bytes in per partition: alert if the largest is over 3 times the median.', 'Lag per partition, not only the group total.'],
        why='A key is a promise about order and a bet on distribution. Choose the smallest entity that needs order. Partitions divide keys, never the events of one key, so no amount of hardware fixes a hot key.',
        answer='Skew comes from the key, so I find the hot key and ask what ordering the business needs. Often a finer key, such as the order id, solves it. If not, I salt only the hot keys and combine partial results downstream. I do this in a new topic, because changing the key of a live topic breaks ordering.'))
    b.append(scenario(6, 'consumer-crash', 'A consumer crashes before it commits its offsets', 'Kafka',
        context='A notification service sends SMS messages for card payments. After a deployment, some customers get the same SMS twice.',
        symptoms=['A few hundred duplicate messages after every restart.', 'No data is lost.', 'The duplicates are always the last messages before the restart.'],
        logs='''10:14:58 INFO  processed offset 88120 partition 3
10:15:00 INFO  processed offset 88164 partition 3
10:15:01 ERROR OOMKilled (exit code 137)
10:15:31 INFO  Setting offset for partition sms.out-3 to the committed offset FetchPosition{offset=88000, ...}
10:15:31 INFO  processed offset 88000 partition 3''',
        causes=['Offsets are committed on a timer, after the side effect.', 'No record of what was already sent.', 'Graceful shutdown is missing, so even normal restarts repeat work.'],
        steps=['Compare the last processed offset with the first one after the restart: 165 records repeated.', 'Check <code>enable.auto.commit</code> and its interval: 5 seconds.', 'Check whether the send has an idempotency key.'],
        root='This is at-least-once delivery working as designed: work done after the last commit is done again. The sending step was not idempotent.',
        now='Turn on graceful shutdown: stop polling, finish the batch, commit, close. That removes the duplicates of planned restarts.',
        fix='Store each notification id before sending, and skip ids that were sent. Commit offsets after the batch. Do not commit <em>before</em> sending: that changes duplicates into lost messages.',
        conf='enable.auto.commit=false\nauto.offset.reset=earliest',
        change='''def handle(msg_id, text, sent, gateway):
    """sent.claim() is atomic, for example INSERT ... ON CONFLICT DO NOTHING. The provider gets the same key."""
    state = sent.claim(msg_id)                            # 'new', 'pending' or 'done'
    if state == 'done':
        return 'skipped'
    gateway.send(text, idempotency_key=msg_id)            # safe to repeat if the provider supports keys
    sent.mark_done(msg_id)
    return 'sent\'''',
        prevent=['Test every consumer with <code>kill -9</code> in the middle of a batch.', 'Ask of each side effect: what if it happens twice?'],
        monitor=['Rate of skipped duplicates. It should rise only at restarts.', 'Container restarts and memory.'],
        why='You can choose where the duplicate risk sits, but you cannot remove it by committing at a different moment. An external action needs an idempotency key, ideally one that the other system honours too.',
        answer='If it crashes after processing and before committing, the next consumer starts from the last commit and repeats those records. That is at-least-once. I keep the order "process, then commit", and make the processing idempotent with an event id. Committing first would give at-most-once and lose messages.'))
    b.append(scenario(7, 'kafka-rebalances', 'A consumer group rebalances every few minutes', 'Kafka',
        context='A pricing service reads market data with 20 consumer pods. Prices freeze for half a minute, several times an hour.',
        symptoms=['Throughput drops to zero for 20 to 40 seconds, again and again.', 'Pods do not crash.', 'The problem started when a slow enrichment call was added.'],
        logs='''[Consumer clientId=price-7, groupId=pricing] consumer poll timeout has expired. This means the time between subsequent
calls to poll() was longer than the configured max.poll.interval.ms, which typically implies that the poll loop is
spending too much time processing messages.
[Consumer clientId=price-7, groupId=pricing] Member price-7-... sending LeaveGroup request to coordinator
CommitFailedException: Offset commit cannot be completed since the consumer is not part of an active group ...
rebalance-rate-per-hour 14    rebalance-latency-avg 27,400 ms''',
        causes=['Processing takes longer than <code>max.poll.interval.ms</code>.', 'Long garbage-collection pauses beyond the session timeout.', 'Autoscaling that adds and removes pods all the time.', 'Rolling deployments without static membership.'],
        steps=['Find the reason in the log: poll timeout or heartbeat timeout. They have different fixes.', 'Measure the slowest batch: 500 records at 700 ms each is 350 seconds, over the 300-second limit.', 'Check the assignor: with the old eager protocol, every member stops for every change.'],
        root='The enrichment call made a batch slower than the poll limit. The slow consumer was removed and joined again, and the eager assignor stopped all 20 pods each time.',
        now='Lower <code>max.poll.records</code> to 100, so that a batch takes about 70 seconds.',
        fix='Cache the enrichment or call it in parallel with a timeout. Use cooperative assignment, or the newer consumer protocol where broker and client support it. Give pods static ids, so a restart does not cause a rebalance.',
        conf='max.poll.records=100\nmax.poll.interval.ms=300000\nsession.timeout.ms=45000\npartition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor\ngroup.instance.id=${POD_NAME}',
        prevent=['Keep the slowest batch under a third of the poll limit.', 'Put a timeout on every call inside the poll loop.', 'Scale on a smoothed lag value, with a minimum time between changes.'],
        monitor=['<code>rebalance-rate-per-hour</code> and <code>rebalance-latency-avg</code>.', '<code>time-between-poll-max</code> against the limit.'],
        why='Two clocks watch a consumer. The heartbeat shows that the process is alive, and the poll interval shows that it makes progress. Increasing the limits hides a slow loop; it does not make it faster.',
        answer='I read the log to see which timeout expired. A poll timeout means processing is too slow: smaller batches now, faster processing later. A session timeout means the process or network paused. Then I reduce the damage of each rebalance with cooperative assignment and static membership.'))
    b.append(refs([('Consumer configuration', 'https://kafka.apache.org/documentation/#consumerconfigs'),
                   ('Consumer group tools', 'https://kafka.apache.org/documentation/#basic_ops_consumer_group')], V))
    return ('kafka-consumers', 'Kafka Scenarios: Consumers and Partitions', b)


def kafka_broker_section():
    b = [scenario(3, 'broker-disk-full', 'A Kafka broker runs out of disk space', 'Kafka',
        context='A logistics company runs its own three-node cluster. At 02:10 one broker stops, and the on-call engineer sees producers fail soon after.',
        symptoms=['One broker is down and does not stay up after a restart.', 'Under-replicated partitions appear on the other brokers.', 'Disk use on those brokers grows too.'],
        logs='''ERROR Error while appending records to gps.raw.v1-14 in dir /var/lib/kafka (LogDirFailureChannel)
java.io.IOException: No space left on device
ERROR Shutdown broker because all log dirs in /var/lib/kafka have failed
/var/lib/kafka  1.8T  1.8T  0  100%      largest topic: gps.raw.v1 1.31 TB (retention.ms=-1)''',
        causes=['A topic with unlimited retention.', 'A reassignment that copies data while old copies still exist.', 'Traffic growth without new disks.', 'A compacted topic whose cleaner thread has died.'],
        steps=['Size per topic with <code>kafka-log-dirs.sh --describe</code>.', 'Compare <code>retention.ms</code> and <code>retention.bytes</code> with the plan.', 'Look for a reassignment in progress.', 'Calculate the hours left on the other brokers before you do anything slow.'],
        root='A developer had set <code>retention.ms=-1</code> on a raw GPS topic for a test. It grew for five months.',
        now='Lower the retention of the largest topic whose data is stored elsewhere, so the healthy brokers delete old segments. Extend the full volume, then start the broker. Never delete segment files by hand: it can corrupt the log.',
        fix='Size limits on every topic, checked by a policy. Larger volumes or tiered storage for long retention. Keep disks under 70%, so one broker can fail without filling the others.',
        conf='# topic\nretention.ms=259200000\nretention.bytes=50000000000          # per partition, a safety limit\n# broker default for new topics\nlog.retention.hours=72',
        prevent=['Create topics only through code review, with a maximum retention.', 'Forecast the disk per topic every week.'],
        monitor=['Disk used: warn at 70%, page at 85%.', 'Hours until full, from the growth rate.', 'Topics without a retention limit.'],
        why='Storage in Kafka is ingest rate multiplied by time and replicas, so the full date can be calculated months ahead. Set a size limit per partition as well: time-based retention does not protect you from a traffic peak.',
        answer='First I protect the surviving brokers by lowering retention on the largest replaceable topic. Then I extend the disk and restart the broker, and let it catch up. I do not delete files manually. Long term: retention limits on all topics, alerts at 70% and on predicted days to full, and tiered storage if the business needs long history.')]
    b.append(scenario(4, 'producer-timeouts', 'A producer gets acknowledgement timeouts', 'Kafka',
        context='Checkout services publish orders. During a marketing campaign, one percent of orders fail to publish.',
        symptoms=['Timeout errors in several services at the same time.', 'Broker CPU is fine, but request latency is high.', 'It happens only at peak.'],
        logs='''org.apache.kafka.common.errors.TimeoutException: Expiring 41 record(s) for orders.v1-7:120000 ms has passed since batch creation
producer:  record-queue-time-avg 48,200 ms   request-latency-avg 1,830 ms   buffer-available-bytes 0
broker 2:  Produce TotalTimeMs p99 4,900   RemoteTimeMs p99 4,600   UnderReplicatedPartitions 38''',
        causes=['Batches wait in the producer because it sends faster than the broker accepts.', 'With <code>acks=all</code>, a slow follower delays the answer.', 'The leader is overloaded or unreachable.', 'The batch is too small, so there are too many requests.'],
        steps=['Split the time: queue time in the client against request latency.', 'On the broker, see which part is slow. <code>RemoteTimeMs</code> is the wait for followers.', 'Check the disk and network of the follower that is behind.', 'Check partition leadership: is one broker leading too many?'],
        root='One broker\'s volume had used up its burst credits. As a follower it answered slowly, every <code>acks=all</code> write on its partitions waited, and the producers\' buffers filled.',
        now='Move leadership and then replicas away from the slow broker, or stop it. With three replicas and <code>min.insync.replicas=2</code>, the other two can acknowledge without it once it leaves the ISR.',
        fix='Volumes with provisioned throughput, and a disk metric in the alerts. In the application, keep the order in an outbox table until the send is confirmed, so a timeout never loses an order.',
        conf='acks=all\nenable.idempotence=true\ndelivery.timeout.ms=120000      # total time, including retries\nrequest.timeout.ms=30000\nlinger.ms=20\nbatch.size=131072',
        prevent=['Run the campaign load in a test.', 'Never use <code>acks=1</code> to hide slow replication: it risks losing acknowledged orders.'],
        monitor=['<code>record-error-rate</code> and <code>record-queue-time-max</code> in producers.', '<code>RemoteTimeMs</code> and under-replicated partitions on brokers.', 'Volume burst balance.'],
        why='A timeout means "unknown", not "failed". The record may still be in the log. The producer\'s own retries are safe with idempotence, but a retry by the application is a new record and needs a business key.',
        answer='I find where the time goes: waiting in the client buffer, or waiting for the broker. On the broker I look at the remote time, because with acks=all the slowest in-sync replica decides the latency. Then I fix or remove that replica. I keep acks=all, use idempotence, and treat a timeout as unknown, so the application needs an outbox or a business key.'))
    b.append(scenario(5, 'kafka-duplicates', 'Messages are duplicated after retries', 'Kafka',
        context='A payments API publishes a "captured" event. After a network problem, the daily report shows 212 payments twice.',
        symptoms=['Pairs of records with the same payment id and different offsets.', 'All pairs fall in the same three minutes.', 'The consumer code did not change.'],
        logs='''partition 4 offset 771204  payment_id=P-99120  CreateTime 14:02:11.480
partition 4 offset 771391  payment_id=P-99120  CreateTime 14:02:42.017
api: WARN publish timed out after 30 s, retrying (attempt 2)
producer: record-retry-total 3   enable.idempotence true''',
        causes=['The application called <code>send</code> again after a timeout.', 'An old producer without idempotence.', 'The producer restarted and sent its backlog again.', 'A consumer reprocessed after a crash: look for equal offsets in that case.'],
        steps=['Different offsets: the duplicate was produced twice. Equal offsets: it was consumed twice.', 'Different <code>CreateTime</code>: the application created a new record. Client retries keep the same one.', 'Read the application\'s retry code.'],
        root='The API gave up after 30 seconds and sent the event again, while the first send was still being retried by the client. Idempotence covers only retries inside one producer session.',
        now='Deduplicate the report by <code>payment_id</code>, and correct the affected rows.',
        fix='Let the client retry: wait for <code>delivery.timeout.ms</code> before treating it as failed. Write the event to an outbox table in the payment\'s own transaction. Every consumer deduplicates by the payment id.',
        conf='enable.idempotence=true\nacks=all\ndelivery.timeout.ms=120000      # the application must wait longer than this',
        change='''MERGE INTO payments AS t
USING (SELECT *, ROW_NUMBER() OVER (PARTITION BY payment_id ORDER BY kafka_offset) AS rn FROM batch) AS s
ON t.payment_id = s.payment_id AND s.rn = 1
WHEN NOT MATCHED AND s.rn = 1 THEN INSERT *''', change_lang='sql',
        prevent=['One retry layer, not two.', 'A unique business id in every event, set once at the source.'],
        monitor=['Duplicate rate by business id, every hour.', 'Application-level publish retries.'],
        why='Exactly-once settings protect the part between a client and Kafka. The complete path starts at the user\'s click. Put identity into the event at the start, and every later step can remove duplicates cheaply.',
        answer='I compare offsets. The same offset twice means a consumer repeat; two offsets mean a producer duplicate. If the CreateTime differs, the application sent it again, and the idempotent producer cannot help. The fix is an event id created at the source, one retry layer, an outbox for critical events, and idempotent consumers.'))
    b.append(scenario(8, 'isr-shrink', 'Kafka loses an in-sync replica', 'Kafka',
        context='A bank\'s cluster has three brokers. During patching, two brokers are unavailable together for four minutes, and all writes to critical topics stop.',
        symptoms=['Producers fail with "fewer in-sync replicas than required".', 'Reads still work.', 'Other topics accept writes.'],
        logs='''INFO  [Partition payments.v1-2 broker=1] Shrinking ISR from 1,2,3 to 1. Leader: (highWatermark: 882014, endOffset: 882090). ...
org.apache.kafka.common.errors.NotEnoughReplicasException: Messages are rejected since there are fewer in-sync replicas than required.
UnderMinIsrPartitionCount 24   UnderReplicatedPartitions 48   OfflinePartitionsCount 0''',
        causes=['A broker is down or is being restarted.', 'A follower cannot keep up: disk, network or long pauses.', 'Two brokers restarted at the same time.', '<code>min.insync.replicas</code> equal to the replication factor, so no broker may ever fail.'],
        steps=['Which brokers are missing from the ISR? Are they down or slow?', 'Compare <code>min.insync.replicas</code> with the replication factor.', 'Read the maintenance log: were two restarts too close together?'],
        root='The patching script restarted broker 3 before broker 2 had caught up. With one replica left and <code>min.insync.replicas=2</code>, Kafka refused writes to protect the data.',
        now='Bring one broker back and let it rejoin the ISR. Do not lower <code>min.insync.replicas</code> to 1 for payments: a loss of the last broker would then lose acknowledged data.',
        fix='Rolling restarts that wait until under-replicated partitions are zero. Three zones, one replica in each, so that a zone can fail and writes continue.',
        conf='default.replication.factor=3\nmin.insync.replicas=2\nunclean.leader.election.enable=false\nbroker.rack=ap-south-1a           # different per zone',
        prevent=['Automate the check between two restarts.', 'Practise the loss of one broker every quarter.'],
        monitor=['<code>UnderMinIsrPartitionCount</code> above 0: page at once.', '<code>UnderReplicatedPartitions</code> above 0 for 10 minutes: warn.', 'ISR shrink and expand rates.'],
        why='RF 3 with two in-sync replicas is a decision: the system stays writable after one failure and stops, rather than lose data, after two. For telemetry you might choose the opposite. Write the choice down per topic.',
        answer='If one of three replicas leaves the ISR, writes continue. If two leave, acks=all writes fail, and that is intended. I restore a broker, not the setting. Then I find out why two were out together. Maintenance must wait for the ISR to be complete before the next restart.'))
    b.append(scenario(9, 'offset-out-of-range', 'Committed offsets are older than the retained data', 'Kafka',
        context='A monthly risk job is paused for ten days during an audit. When it starts again, half of the figures are missing.',
        symptoms=['The job starts without an error.', 'Lag drops to zero within a minute.', 'Ten days of data are incomplete.'],
        logs='''INFO Fetch position FetchPosition{offset=1200455, ...} is out of range for partition risk.v1-4, resetting offset
INFO Resetting offset for partition risk.v1-4 to position FetchPosition{offset=9804410, ...}
topic: retention.ms=604800000 (7 days)   group: auto.offset.reset=latest''',
        causes=['The consumer was stopped for longer than the retention.', 'Lag grew beyond the retention while it was running.', 'Someone shortened the retention.', 'Committed offsets themselves expired, which is also 7 days by default.'],
        steps=['Compare the committed offset with the earliest offset of each partition.', 'Read <code>auto.offset.reset</code>: <code>latest</code> skipped everything.', 'Calculate the lost range per partition.', 'Look for another copy: Bronze table, S3 backup, source system.'],
        root='The committed offset pointed to deleted data, and <code>latest</code> sent the job to the end of the topic, silently.',
        now='Stop the job. Load the missing range from the lake\'s raw copy, then continue from the earliest offset that still exists.',
        fix='Critical consumers fail loudly. Retention covers the longest planned stop. A raw copy outside Kafka covers the rest.',
        conf='# consumer: stop with an error instead of jumping\nauto.offset.reset=none\n# Spark\nfailOnDataLoss=true\n# broker: keep committed positions for 30 days\noffsets.retention.minutes=43200',
        prevent=['Treat a pause as a change that needs a plan and an end date.', 'Alert when lag in time reaches half of the retention.'],
        monitor=['Distance between the committed and the earliest offset.', 'Any log line with "out of range".'],
        why='Kafka is a buffer with a time limit, unless you configure it as a store. The default reset behaviour values availability over completeness. For a risk report, stopping is the correct behaviour.',
        answer='The offset points to data that retention has deleted. auto.offset.reset decides what happens: earliest, latest or an exception. For important pipelines I use none, or failOnDataLoss in Spark, so a gap is an incident and not a surprise. I refill the gap from raw storage, and alert when lag reaches half of the retention.'))
    b.append(refs([('Broker configuration', 'https://kafka.apache.org/documentation/#brokerconfigs'), ('Producer configuration', 'https://kafka.apache.org/documentation/#producerconfigs'),
                   ('Kafka monitoring', 'https://kafka.apache.org/documentation/#monitoring')], V))
    return ('kafka-brokers', 'Kafka Scenarios: Brokers, Producers and Retention', b)


def data_contract_section():
    b = [scenario(10, 'schema-break', 'A schema change breaks downstream consumers', 'Schemas',
        context='The customer team renames <code>mobile</code> to <code>phone_number</code>. Within minutes, three other teams\' consumers stop.',
        symptoms=['Several consumers fail at the same offset.', 'The producer works normally.', 'Restarting does not help.'],
        logs='''org.apache.kafka.common.errors.SerializationException: Error deserializing Avro message for id 42
Caused by: org.apache.avro.AvroTypeException: Found bank.Customer, expecting bank.Customer, missing required field mobile
subject customer.v1-value: version 7 registered by customer-service, compatibility NONE''',
        causes=['Compatibility checks are turned off for the subject.', 'The producer registers schemas by itself in production.', 'A rename is a delete plus an add.', 'Plain JSON without any contract.'],
        steps=['Compare versions 6 and 7.', 'Read the compatibility setting of the subject: NONE.', 'Find out which consumers read the old field.'],
        root='Someone had set the subject to NONE during an earlier emergency and never set it back. The rename removed a field that consumers required.',
        now='Roll the producer back to version 6. For records already written with version 7, give consumers a reader schema with a default for <code>mobile</code>, or skip them to a dead-letter topic and replay later.',
        fix='Expand, migrate, contract: add <code>phone_number</code> as an optional field, fill both fields, move the consumers, then remove <code>mobile</code> in a later release.',
        conf='# producer in production\nauto.register.schemas=false\nuse.latest.version=true\n# registry subject\ncompatibility=BACKWARD_TRANSITIVE',
        change='''{
  "type": "record", "name": "Customer", "namespace": "bank",
  "fields": [
    {"name": "customer_id", "type": "string"},
    {"name": "mobile", "type": ["null", "string"], "default": null, "doc": "Deprecated, removed after 2027-03-31"},
    {"name": "phone_number", "type": ["null", "string"], "default": null}
  ]
}''', change_lang='json',
        prevent=['Check compatibility in the pull request, before the merge.', 'Only the deployment pipeline may register schemas.', 'Keep a list of consumers for each topic.'],
        monitor=['Changes of the compatibility setting.', 'Deserialization errors per group.', 'New schema versions per day.'],
        why='A topic is a public API with unknown clients and a long memory: old records stay for as long as retention allows. A registry enforces rules, but people choose the rule. NONE means there is no contract.',
        answer='I stop the damage by rolling back the producer, because one producer is easier to fix than many consumers. Then I handle the bad records that are already stored. For the future: BACKWARD compatibility, schema checks in CI, no automatic registration in production, and renames done as add, migrate, remove.')]
    b.append(scenario(11, 'cdc-out-of-order', 'Debezium change events arrive out of order', 'CDC',
        context='An insurance company copies policies to its lake. Some cancelled policies become active again.',
        symptoms=['The lake shows <code>ACTIVE</code>, the source shows <code>CANCELLED</code>.', 'Only a few policies, all changed twice within seconds.', 'It began after a topic was recreated with more partitions.'],
        logs='''partition 2 offset 5510  key={"tenant":"IN"}  policy=P-771 op=u status=ACTIVE     lsn=90112200
partition 7 offset 4121  key={"tenant":"IN"}  policy=P-771 op=u status=CANCELLED  lsn=90112344
applied to the lake: 4121 first, then 5510 -> ACTIVE   (wrong)''',
        causes=['The message key is not the primary key, or keys moved when partitions were added.', 'A transform routes by another field.', 'The consumer processes partitions in parallel and applies changes by arrival time.', 'An old range is replayed over newer data.'],
        steps=['Collect all events for one policy with partition, offset and LSN.', 'The LSN order is right and the partitions differ, so the key mapping is the problem.', 'Read the sink: does the update compare versions? It does not.'],
        root='A custom partitioner spread rows of one tenant over several partitions without using the policy id. The MERGE then accepted whatever came last.',
        now='Correct the affected rows by applying the highest LSN per policy from Bronze.',
        fix='Use the primary key as the message key. In every sink, apply a change only if its LSN is higher than the stored one. Keep deletes as soft deletes with their LSN, so that a late update cannot bring a row back.',
        conf='# Debezium: message key columns\nmessage.key.columns=public.policies:policy_id\n# remove partitioning transforms and custom partitioner classes',
        change='''MERGE INTO policies AS t
USING latest_per_policy AS s                       -- one row per policy_id: the highest lsn in the batch
ON t.policy_id = s.policy_id
WHEN MATCHED AND s.lsn > t.lsn THEN UPDATE SET status = s.status, lsn = s.lsn, deleted = s.op = 'd'
WHEN NOT MATCHED THEN INSERT (policy_id, status, lsn, deleted) VALUES (s.policy_id, s.status, s.lsn, s.op = 'd')''', change_lang='sql',
        prevent=['Do not increase the partitions of a CDC topic in place. Create a new topic and a new snapshot.', 'Test with shuffled input: the final state must be the same.'],
        monitor=['Changes ignored because of a lower LSN.', 'Daily comparison of row count and checksum with the source.'],
        why='Kafka gives order inside a partition. A correct CDC sink does not depend on it: it uses the version that the database itself assigned. Then replays, retries and repartitioning become harmless.',
        answer=f'I compare the LSN order with the arrival order for one key. Usually the key is wrong, or the partition count changed. I fix the key, but more importantly I make the sink order-independent: apply a change only when its LSN is higher, and keep soft deletes. {link(KAF + "#spark-kafka-cdc-delta", "The CDC pipeline on the Kafka page")} does exactly this.'))
    b.append(scenario(12, 'malformed-json', 'Malformed JSON stops the pipeline', 'Data quality',
        context='A travel site logs searches as JSON. One mobile release cuts long messages, and the search dashboard stops at 18:40.',
        symptoms=['The consumer restarts every 30 seconds at the same offset.', 'Lag grows on one partition.', 'Other partitions are fine.'],
        logs='''json.decoder.JSONDecodeError: Unterminated string starting at: line 1 column 4074 (char 4073)
consumer: partition 6 offset 2210934 ... restart ... partition 6 offset 2210934
value (last 37 bytes): ..."destination":"Thiruvananthapuram Int''',
        causes=['A producer bug or a size limit that cuts the message.', 'A different format on the same topic.', 'Wrong character encoding.', 'A consumer that has no plan for bad input.'],
        steps=['Read the record at that offset with a console consumer.', 'Check the length: exactly 4,096 bytes, which points to a buffer limit.', 'Count bad records per app version.'],
        root='A logging library in the app cut messages at 4,096 bytes. The consumer had no error path, so one bad record blocked its partition for ever. This is called a poison pill.',
        now='Skip past the offset, and save that record first. Then deploy a consumer with a dead-letter topic.',
        fix='Parse safely. Send failures to a dead-letter topic with the reason, the source topic, partition and offset. Commit and continue. Stop only if the failure <em>rate</em> is high, because then the problem is systematic.',
        conf='# Kafka Connect sink with the same idea\nerrors.tolerance=all\nerrors.deadletterqueue.topic.name=search.dlq\nerrors.deadletterqueue.context.headers.enable=true',
        change='''import json


def route(msg, good, dead, stats, max_bad_ratio=0.05):
    """Good records go on, bad ones to the dead-letter topic. A flood of bad records stops the consumer."""
    stats['seen'] += 1
    try:
        event = json.loads(msg.value())
        if not isinstance(event, dict) or 'search_id' not in event:
            raise ValueError('search_id is missing')
    except (ValueError, TypeError) as e:
        stats['bad'] += 1
        dead(msg.value(), headers={'error': f'{type(e).__name__}: {e}'[:200],
                                   'source': f'{msg.topic()}/{msg.partition()}/{msg.offset()}'})
        if stats['seen'] >= 200 and stats['bad'] / stats['seen'] > max_bad_ratio:
            raise RuntimeError(f"{stats['bad']} of {stats['seen']} records are bad: stopping")
        return
    good(event)''',
        prevent=['Validate in the producer, before sending.', 'Use a schema registry for topics with several teams.', 'Put a broken record in every consumer test.'],
        monitor=['Dead-letter rate by reason and app version.', 'Committed offset that does not move while lag grows.', 'Age of the oldest unhandled dead letter.'],
        why='A dead-letter topic is a promise that somebody will look at it. Without an owner, an alert and a replay tool, it is only a slower way to lose data. The stop on a high rate protects you from moving a whole day\'s data there.',
        answer='One bad record must not stop the stream, and must not disappear either. I catch the parse error, send the raw bytes with the reason and the position to a dead-letter topic, commit and continue. If the error rate passes a limit, I stop, because that is an upstream incident. After the fix, the dead letters are replayed.'))
    b.append(refs([('Confluent: compatibility types', 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html'),
                   ('Debezium PostgreSQL connector', 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html'),
                   ('Kafka Connect error reporting', 'https://kafka.apache.org/documentation/#connect_errorreporting')], V))
    return ('data-contracts', 'Schema, CDC and Bad-Record Scenarios', b)


SECTIONS = [kafka_flow_section, kafka_broker_section, data_contract_section]
