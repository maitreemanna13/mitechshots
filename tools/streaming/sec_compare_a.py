"""Brief section 10, comparisons 1-5, 9, 10 and 12: brokers, messaging services and their units of scale."""
from ui import *

V = '12 December 2026'
KIN, KAF, PYF, MSK = ('AWS%20Kinesis%20Reference.html', 'Streaming%20Kafka%20Kinesis%20Reference.html',
                      'PyFlink%20Reference.html', 'AWS%20MSK%20Reference.html')
DIMS = ['Architecture', 'Scalability', 'Ordering', 'Retention', 'Replay', 'Delivery semantics', 'Latency', 'Throughput',
        'State management', 'Security', 'Operations', 'Pricing model', 'Best use cases', 'Limitations']


def link(href, label):
    return f'<a href="{href}" style="color: {RUST};">{label}</a>'


def cmp(sid, title, cols, rows, choose, intro=''):
    """One decision matrix: 14 dimensions as rows, then the architect's selection criteria."""
    assert len(rows) == len(DIMS), f'{sid}: {len(rows)} rows'
    assert all(len(r) == len(cols) for r in rows), sid
    body = [f'<h3 id="{sid}" style="font-size: 21px; color: {RUST_DARK}; margin: 40px 0 10px; scroll-margin-top: 80px;">{title}</h3>']
    if intro:
        body.append(p(intro))
    body.append(table([''] + cols, [[f'<strong style="overflow-wrap: normal; word-break: normal;">{d}</strong>', *r] for d, r in zip(DIMS, rows)]))
    body.append(callout('How an architect chooses', ul(choose), 'key'))
    return ''.join(body)


def picker_section():
    b = []
    t = [text(470, 24, 'Start from what the data must do, not from a product name', 14, INK, weight='700')]
    rows = [('Many teams replay the same history', 'A log: Kafka, MSK or Kinesis Data Streams'),
            ('One worker should do each task once', 'A queue: SQS'),
            ('One event must reach many subscribers now', 'Publish-subscribe: SNS, or EventBridge for routing'),
            ('Only land the data in a store, no code', 'Managed delivery: Firehose or Kafka Connect'),
            ('Transform with large state or timers', 'A stream processor: Flink, Spark or Kafka Streams')]
    for i, (q, a) in enumerate(rows):
        y = 44 + i * 62
        t += [box(20, y, 380, 46, q, size=13), arrow(400, y + 23, 468, y + 23),
              box(470, y, 450, 46, a, fill='#fbe6d4', size=13)]
    b.append(figure(svg(940, 360, 'Choosing a streaming building block',
                        'Five needs mapped to a log, a queue, publish-subscribe, managed delivery or a stream processor.', ''.join(t)),
                    'Most platforms use two or three of these together. A queue behind a log is common and is not a design error.'))
    b += [p('The matrices below compare technologies that overlap. Every one of them is a good choice somewhere, so each matrix '
            'ends with the questions that decide it for your workload. Numbers are default quotas or documented limits; many can be '
            'raised, and they change. Check the linked page before you commit to one.'),
          callout('Four questions that settle most of these choices',
                  ul(['<strong>Who else will read this data, and when?</strong> Independent readers and replay point to a log.',
                      '<strong>What is the busiest key?</strong> Ordering is always per key, so one hot key limits every technology here.',
                      '<strong>What happens if it is written twice?</strong> If the answer is "nothing", at-least-once delivery is enough '
                      'and the design becomes much simpler.',
                      '<strong>Who is on call for it?</strong> A managed service often costs more per unit and less in people. Compare both.']), 'info')]
    return ('choose', 'How to Choose a Streaming Technology', b)


def brokers_section():
    b = [cmp('kafka-vs-msk', '1. Apache Kafka versus Amazon MSK', ['Apache Kafka (you run it)', 'Amazon MSK'], [
        ['Brokers plus KRaft controllers on machines you own.', 'The same open-source protocol, run by AWS across Availability Zones. Standard, Express and Serverless options.'],
        ['Add brokers, then move partitions yourself or with Cruise Control.', 'Add brokers or change size through an API. Express brokers rebalance for you; Serverless has no brokers to size.'],
        ['Per partition.', 'Per partition: the same protocol.'],
        ['Any period, limited by your disks, or tiered storage with a plugin you provide.', 'Any period. Express storage grows by itself; Standard has managed tiered storage; Serverless has no retention limit.'],
        ['By offset or timestamp.', 'By offset or timestamp.'],
        ['At-least-once or exactly-once inside Kafka, depending on producer, consumer and transaction settings.', 'The same, because clients and protocol are the same.'],
        ['Milliseconds; depends on your network, disks and <code>acks</code>.', 'Milliseconds, with replicas in other zones adding a few.'],
        ['Whatever hardware you buy and tune.', 'Published per-broker limits for Express, for example 15.6 MB/s in and 31.2 MB/s out sustained for an <code>express.m7g.large</code>.'],
        ['None in the broker. Kafka Streams keeps state in your application.', 'The same.'],
        ['TLS, mTLS, SASL, ACLs: you configure and rotate everything.', 'IAM, SCRAM or mTLS, KMS encryption at rest, security groups. ACLs work on Provisioned, not on Serverless.'],
        ['Patching, upgrades, disk, rebalancing, monitoring: yours.', 'AWS replaces failed brokers and patches. Topics, clients, lag and capacity are still yours.'],
        ['Machines, disks, cross-zone traffic and engineers.', 'Broker-hours and storage, or cluster- and partition-hours on Serverless. Replication traffic between brokers is free.'],
        ['On premises, other clouds, unusual versions or plugins, very large fleets with a platform team.', 'Teams on AWS that want Kafka APIs without running brokers.'],
        ['Needs real expertise at 3 a.m.', 'AWS only; some broker settings are locked; versions follow AWS releases.']],
        ['Do you need a broker plugin, a setting or a version that MSK does not allow? Then run it yourself or use another vendor.',
         'Price the people as well as the machines. For a small cluster, the operations work can easily outweigh the price difference.',
         'Moving between the two is possible: clients change only their bootstrap servers and authentication, and data can be replicated.'])]
    b.append(cmp('kafka-vs-kinesis', '2. Kafka versus Kinesis Data Streams', ['Kafka', 'Kinesis Data Streams'], [
        ['Brokers hold partitioned, replicated logs. Clients speak the Kafka protocol.', 'A regional AWS service. Streams are made of shards, replicated across three zones, behind an HTTPS API.'],
        ['Add partitions (never fewer) and brokers.', 'Split or merge shards, or let on-demand mode do it.'],
        ['Per partition.', 'Per shard, and per partition key. Strict order with single puts needs <code>SequenceNumberForOrdering</code>.'],
        ['Unlimited in principle; also compaction, which keeps the last value per key.', '24 hours by default, up to 365 days. No compaction.'],
        ['Any offset or timestamp, per consumer group.', 'Any sequence number or timestamp inside retention.'],
        ['At-least-once; idempotent producer and transactions available.', 'At-least-once. A producer retry can store a duplicate with a new sequence number; there are no transactions.'],
        ['Often single-digit to tens of milliseconds.', 'Typically about 200 ms with one shared consumer, and about 70 ms on average with enhanced fan-out.'],
        ['Several MB/s per partition is realistic; the cluster scales with brokers.', 'Fixed per shard: 1 MB/s and 1,000 records/s in, 2 MB/s out.'],
        ['Kafka Streams, ksqlDB, Flink, Spark.', 'Flink, Lambda, KCL, Spark.'],
        ['TLS, SASL, mTLS, ACLs (or IAM on MSK).', 'IAM on every call, KMS, VPC endpoints.'],
        ['Brokers, partitions and upgrades, or MSK.', 'No servers. You still manage shard counts, hot keys and consumer lag.'],
        ['Cluster-based: you pay for capacity whether it is used or not.', 'Shard-hours and payload units, or GB in and out.'],
        ['High fan-out, long retention, compaction, Connect ecosystem, multi-cloud.', 'AWS-only pipelines, small teams, spiky traffic, direct Lambda and Firehose integration.'],
        ['Operational weight; partitions cannot be reduced.', 'One key is limited to one shard; AWS only; smaller connector ecosystem.']],
        ['Count the readers. Five consumers on Kinesis means shared limits or enhanced fan-out charges; on Kafka it means more broker egress.',
         'At low or uneven volume, Kinesis is often the cheaper and simpler option. At high steady volume with many readers, Kafka can cost less per GB. '
         + link('#capacity-costs', 'Compare both with your own numbers') + '.',
         'If you need compaction, a schema-first ecosystem or portability, look at Kafka first. If nobody on the team wants to run Kafka, that is a valid reason to choose Kinesis.'],
        f'The Kafka page has {link(KAF + "#compare", "a shorter overview of the same pair")}.'))
    b.append(cmp('partitions-vs-shards', '9. Kafka partitions versus Kinesis shards', ['Kafka partition', 'Kinesis shard'], [
        ['An append-only log with one leader and follower replicas on named brokers.', 'A throughput unit that owns a range of the 128-bit MD5 hash space. Replicas are hidden.'],
        ['Add only. Existing keys may map to a new partition afterwards.', 'Split and merge. A child shard takes over part of the parent\'s hash range.'],
        ['Total order inside one partition.', 'Order inside one shard. After a split, consumers must finish the parent before the children.'],
        ['Set per topic.', 'Set per stream. Closed shards stay readable until their records expire.'],
        ['Seek to any offset.', 'New iterator at a sequence number or time.'],
        ['Depends on producer and consumer settings.', 'At-least-once.'],
        ['Reads are long polls; several groups do not slow each other until broker egress fills.', 'Shared fan-out allows 5 reads a second per shard, so many consumers wait for each other.'],
        ['Not fixed. Measure it; 5 to 10 MB/s is a common planning figure.', 'Fixed: 1 MB/s or 1,000 records/s in; 2 MB/s out, shared, or per consumer with enhanced fan-out.'],
        ['One consumer per partition in a group, so state is naturally split by partition.', 'One KCL lease or Flink reader per shard.'],
        ['ACLs per topic, not per partition.', 'IAM per stream or consumer, not per shard.'],
        ['Very many partitions slow failover and use broker memory.', 'Resharding takes time, and <code>UpdateShardCount</code> has limits per day.'],
        ['No direct price on brokers; it consumes capacity. MSK Serverless does charge per partition-hour.', 'Per shard-hour in provisioned mode.'],
        ['Parallelism planned ahead with room to grow.', 'Capacity that follows load.'],
        ['Cannot be reduced without a new topic.', 'One key cannot exceed one shard.']],
        ['Choose Kafka partitions for the consumer parallelism you will need in two years, because adding partitions later moves keys.',
         'Choose Kinesis shards for today\'s peak plus headroom, because you can reshard next month.',
         'In both, more units never fix one hot key. Change the key, or salt it and combine the parts later.']))
    b.append(cmp('offsets-vs-sequence', '10. Kafka offsets versus Kinesis sequence numbers', ['Kafka offset', 'Kinesis sequence number'], [
        ['A 64-bit counter per partition, assigned by the leader.', 'A large number per shard, assigned by the service when the record is stored.'],
        ['One position per group and partition.', 'One position per application and shard.'],
        ['Strictly increasing in a partition. Transaction markers and compaction leave gaps.', 'Increasing in a shard. Never consecutive.'],
        ['Expired offsets are deleted with their segments. Committed positions have their own retention, 7 days by default.', 'Expires with the record, 24 hours to 365 days.'],
        ['<code>seek()</code>, <code>offsetsForTimes()</code>, or reset the group with the CLI.', '<code>AT_<wbr>SEQUENCE_<wbr>NUMBER</code>, <code>AFTER_<wbr>SEQUENCE_<wbr>NUMBER</code>, <code>AT_<wbr>TIMESTAMP</code>.'],
        ['Commit after processing: at-least-once. Commit inside a transaction: exactly-once for Kafka output.', 'Checkpoint after processing: at-least-once.'],
        ['Commits are small records in <code>__consumer_offsets</code>.', 'KCL checkpoints are DynamoDB writes, so do not checkpoint every record.'],
        ['Lag = end offset minus committed offset, which is close to a record count.', 'No record count. Lag is time: <code>IteratorAge<wbr>Milliseconds</code>.'],
        ['Stored in Kafka, or in the engine\'s checkpoint (Spark, Flink).', 'Stored in DynamoDB (KCL), Lambda\'s mapping, or the engine\'s checkpoint.'],
        ['READ on the group is needed to commit.', 'DynamoDB permissions on the lease table are needed for KCL.'],
        ['Reset tools are built in.', 'Reset by starting a new application name at a timestamp, or by editing leases.'],
        ['Included.', 'DynamoDB reads and writes for KCL.'],
        ['Audit, gap checks, lag.', 'Resume points and ordering.'],
        ['Not unique across partitions; not stable across clusters.', 'Cannot be used to count records or find gaps.']],
        ['Use (topic, partition, offset) as a unique id of a stored record. It removes redeliveries, but not a producer\'s duplicate, which has a new offset.',
         'For Kinesis use (stream, shard, sequence number) the same way, and an event id from the producer for true duplicates.',
         'Plan for failover: neither number means the same thing in another cluster or Region. Use MSK Replicator\'s offset sync, or restart from a timestamp.'],
        f'See also {link(KAF + "#offsets", "offsets and delivery guarantees")} on the Kafka page.'))
    b.append(cmp('self-vs-msk-modes', '12. Self-managed Kafka versus MSK Provisioned versus MSK Serverless',
                 ['Self-managed', 'MSK Provisioned', 'MSK Serverless'], [
        ['Your brokers and controllers.', 'Dedicated brokers you size: Standard or Express.', 'An endpoint. Brokers are hidden.'],
        ['Manual or Cruise Control.', 'Up to 60 brokers per KRaft cluster by default. Express scales and recovers faster.', 'Automatic up to 200 MB/s in and 400 MB/s out per cluster; 5 MB/s in and 10 MB/s out per partition.'],
        ['Per partition.', 'Per partition.', 'Per partition.'],
        ['Your disks.', 'Standard: 1 GiB to 16 TiB per broker plus tiered storage. Express: no storage to manage.', 'No limit on retention.'],
        ['Offset or time.', 'Offset or time.', 'Offset or time.'],
        ['All Kafka guarantees.', 'All Kafka guarantees.', 'Set by your clients, as with any Kafka cluster.'],
        ['You tune it.', 'Milliseconds; noisy neighbours are only your own topics.', 'Milliseconds, within the published request quotas.'],
        ['Hardware-bound.', 'Published limits per Express broker size.', '15,000 requests/s and 3,000 connections per cluster.'],
        ['Application side.', 'Application side.', 'Application side.'],
        ['Everything is yours.', 'IAM, SCRAM, mTLS, ACLs.', 'IAM only; Kafka ACLs are not supported.'],
        ['Highest.', 'Medium: size, partitions, upgrades.', 'Lowest: topics, partitions and clients.'],
        ['Infrastructure and staff.', 'Broker-hour, storage, and data-in on Express.', 'Cluster-hour, partition-hour, GB in, out and stored.'],
        ['Special needs, other clouds.', 'Steady or high volume; fine control.', 'New, small or unpredictable workloads; development.'],
        ['Expertise.', 'You can under- or over-size it.', '2,400 leader partitions, 8 MiB messages, fewer settings.']],
        ['Find your peak in MB/s and your partition count first. If either is above the Serverless quotas, the choice is already made.',
         'Serverless charges per partition-hour. At the Mumbai price of 0.0016 USD, 1,000 idle partitions cost about 1,170 USD a month before any data.',
         'Inside Provisioned, start the comparison with Express, then check whether you need a setting, a version or a zone layout that only Standard has.']))
    b.append(refs([('Amazon MSK quotas', 'https://docs.aws.amazon.com/msk/latest/developerguide/limits.html'),
                   ('MSK Express brokers', 'https://docs.aws.amazon.com/msk/latest/developerguide/msk-broker-types-express.html'),
                   ('MSK Serverless', 'https://docs.aws.amazon.com/msk/latest/developerguide/serverless.html'),
                   ('Kinesis Data Streams quotas', 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html'),
                   ('Kinesis enhanced fan-out', 'https://docs.aws.amazon.com/streams/latest/dev/enhanced-consumers.html'),
                   ('Apache Kafka documentation', 'https://kafka.apache.org/documentation/')], V))
    return ('compare-brokers', 'Kafka, MSK and Kinesis Compared', b)


def messaging_section():
    b = [cmp('kafka-sqs-sns-eventbridge', '5. Kafka versus SQS versus SNS versus EventBridge', ['Kafka', 'SQS', 'SNS', 'EventBridge'], [
        ['Partitioned log that many groups read.', 'Queue. A worker deletes a message when it is done.', 'Topic that pushes a copy to each subscriber.', 'Event bus that matches rules on content and calls targets.'],
        ['Partitions and brokers.', 'Automatic.', 'Automatic.', 'Automatic, with a request quota per Region.'],
        ['Per partition.', 'Best effort; FIFO queues keep order per message group.', 'Best effort; FIFO topics keep order per message group.', 'Not guaranteed.'],
        ['Configurable, up to unlimited.', '1 minute to 14 days; 4 days by default.', 'Not stored for readers. FIFO topics can archive.', 'Not stored, unless you turn on an archive.'],
        ['Yes, any group, any time.', 'No. A dead-letter queue can be redriven.', 'From a FIFO topic\'s archive only.', 'Yes, from an archive, to the same bus.'],
        ['At-least-once; exactly-once inside Kafka.', 'At-least-once; FIFO removes duplicates sent within 5 minutes.', 'At-least-once with retries per subscriber.', 'At-least-once with retries, then a dead-letter queue.'],
        ['Milliseconds.', 'Milliseconds to seconds; depends on polling.', 'Usually well under a second.', 'Usually around a second or less.'],
        ['Very high: MB/s per partition.', 'Nearly unlimited for standard; FIFO has limits.', 'High; varies by Region.', 'PutEvents quota varies by Region and can be raised.'],
        ['Kafka Streams and others.', 'None beyond the visibility timeout.', 'None.', 'None. Pipes can filter and enrich.'],
        ['ACLs or IAM, TLS.', 'IAM and queue policies, KMS.', 'IAM and topic policies, KMS.', 'IAM and bus policies, KMS; good for cross-account events.'],
        ['Highest of the four.', 'Very low.', 'Very low.', 'Low; rules need an owner.'],
        ['Cluster capacity.', 'Per request.', 'Per publish and delivery.', 'Per event published, plus archive and replay.'],
        ['Event streams, CDC, analytics, replay.', 'Background jobs, load levelling, retries per task.', 'Fan-out to queues, functions, e-mail, mobile.', 'Reacting to AWS and SaaS events; routing between domains.'],
        ['Too much machinery for a simple task queue.', '1 MiB messages; one logical reader.', '256 KiB by default, up to 1 MiB; no replay on standard topics.', '1 MB per request; 300 rules per bus by default; costly for high-volume telemetry.']],
        ['Ask whether the message is a <em>task</em> (SQS), a <em>notification</em> (SNS), a <em>business event to route</em> (EventBridge) or a <em>fact to keep and re-read</em> (Kafka).',
         'SNS in front of several SQS queues gives each subscriber its own buffer and retries. It is often enough, with far less effort than Kafka.',
         'Look at the number of events per month. Request-priced services are very cheap at thousands of events a minute and expensive at hundreds of thousands a second.'],
        f'For the AWS services in detail, see {link("AWS%20SQS%20Reference.html", "Amazon SQS")} and {link("AWS%20SNS%20EventBridge%20Reference.html", "SNS and EventBridge")}.')]
    b.append(refs([('SQS message quotas', 'https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html'),
                   ('SNS message archiving and replay', 'https://docs.aws.amazon.com/sns/latest/dg/fifo-message-archiving-replay.html'),
                   ('EventBridge quotas', 'https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-quota.html'),
                   ('EventBridge archive and replay', 'https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-archive.html')], V))
    return ('compare-messaging', 'Kafka, SQS, SNS and EventBridge Compared', b)


def delivery_section():
    b = [cmp('kds-vs-firehose', '3. Kinesis Data Streams versus Amazon Data Firehose', ['Kinesis Data Streams', 'Amazon Data Firehose'], [
        ['A stream you read with your own consumers.', 'A delivery service: it buffers, converts and writes to one destination.'],
        ['Shards or on-demand.', 'Automatic, within quotas you can raise.'],
        ['Per shard.', 'Not guaranteed at the destination.'],
        ['24 hours to 365 days.', 'None for readers. It retries for a limited time, then backs up to S3.'],
        ['Yes.', 'No. Keep the source stream or a raw S3 backup for that.'],
        ['At-least-once.', 'At-least-once; duplicates are possible after timeouts and retries.'],
        ['Tens to hundreds of milliseconds.', 'Usually seconds to minutes: set by the buffer size and interval.'],
        ['Per shard, explicit.', 'Scales by itself; watch the stream quotas.'],
        ['In your consumers.', 'None. A Lambda transform sees one batch at a time.'],
        ['IAM, KMS.', 'IAM role per stream, KMS, VPC delivery.'],
        ['Shards, consumers, checkpoints.', 'Buffers, errors and backup prefixes. No consumers.'],
        ['Shard-hour or GB.', 'GB ingested, in 5 KB steps for most sources, plus conversion and partitioning.'],
        ['Several independent readers, real-time processing.', 'Landing data in S3, Redshift, OpenSearch or Iceberg with no code.'],
        ['You must build the writer.', 'One destination per stream; no joins or windows.']],
        ['They are often used together: the stream for replay and real-time readers, Firehose for the copy in S3.',
         'If the only consumer is a data lake and a minute of delay is fine, start with Firehose alone and remove a component.',
         'Check the average record size. With 5 KB rounding, 1 KB records cost about five times their real volume unless the producer joins them.'],
        f'More in {link(KIN + "#firehose-architecture", "Firehose architecture")}.')]
    b.append(cmp('connect-vs-firehose', '4. Kafka Connect versus Firehose', ['Kafka Connect', 'Amazon Data Firehose'], [
        ['Workers that run connector plugins, both into and out of Kafka.', 'A managed writer from Direct PUT, Kinesis or MSK to a destination.'],
        ['More tasks, up to the partition count for sinks; more workers.', 'Automatic.'],
        ['Per partition, if the sink keeps it.', 'Not guaranteed.'],
        ['Uses Kafka\'s.', 'None of its own.'],
        ['Reset the connector\'s offsets.', 'With an MSK or Kinesis source, create a new Firehose stream that starts earlier.'],
        ['At-least-once; some connectors offer exactly-once.', 'At-least-once.'],
        ['Seconds; depends on flush settings.', 'The buffer interval; some destinations allow 0 seconds.'],
        ['Scales with tasks.', 'Scales by itself.'],
        ['Offsets, configuration and status topics.', 'None.'],
        ['Connector-specific credentials; secrets through config providers.', 'IAM and Secrets Manager.'],
        ['Plugins, upgrades, failed tasks, rebalances. MSK Connect removes the servers, not the connectors.', 'Very low.'],
        ['Workers, or MSK Connect units per hour.', 'GB delivered.'],
        ['Hundreds of systems, CDC sources, on premises, database sinks.', 'AWS destinations with simple transforms.'],
        ['Single message transforms only; plugin quality varies.', 'Fixed list of destinations; little control over batching and retries.']],
        ['If data must come <em>from</em> a database, Connect with Debezium is the usual tool.',
         'If the destination is S3, Redshift, OpenSearch or Iceberg on AWS, price Firehose first. It can remove a cluster from your on-call list.',
         'Keep business logic out of both. Put it in a stream processor, where it can be tested.'],
        f'See {link(KAF + "#kafka-connect", "Kafka Connect")} on the Kafka page.'))
    b.append(refs([('What is Amazon Data Firehose', 'https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html'),
                   ('Firehose pricing (5 KB steps)', 'https://aws.amazon.com/firehose/pricing/'),
                   ('Kafka Connect', 'https://kafka.apache.org/documentation/#connect'),
                   ('MSK Connect', 'https://docs.aws.amazon.com/msk/latest/developerguide/msk-connect.html')], V))
    return ('compare-delivery', 'Streams versus Managed Delivery', b)


SECTIONS = [picker_section, brokers_section, messaging_section, delivery_section]
