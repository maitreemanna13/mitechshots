"""Brief section 13: capacity planning. Every figure is computed at build time by streaming_code/capacity/plan.py."""
import dataclasses

from ui import *
from sec_compare_a import KAF, KIN, V, link
from sec_projects import PLAN, flow, src

A = PLAN.Assumptions()
RES = [(n, PLAN.plan(**w)) for n, w in PLAN.WORKLOADS]


def n0(x):
    return 'over quota' if x is None else f'{x:,.0f}'


def method_section():
    r = dict(RES)['100k events/s']
    b = [callout('What these numbers are', 'A first estimate from stated assumptions. They are not a promise of production performance. Measure your own message format, code and sinks, put the results into the '
                 'planner, and run a load test at peak before you order anything.', 'warn'),
         flow('Order of a sizing exercise', 'Traffic leads to broker or shard capacity, then processing cores, then state, then sinks and storage, then cost.',
              'Work from left to right. A mistake in the traffic step is multiplied by every step after it.',
              [('Traffic', 'size, peak, headroom', ''), ('Transport', 'partitions, shards', 'store'), ('Compute', 'cores, KPUs', 'proc'), ('State', 'keys x time', 'proc'), ('Sinks', 'writers, files', 'store'), ('Cost', 'region, date', '')]),
         f'<h3 id="capacity-inputs" style="font-size: 19px; margin: 32px 0 10px;">Assumptions used on this page</h3>',
         table(['Input', 'Value', 'How to replace it with a fact'], [
             ['Average event', f'{A.event_bytes:,} bytes, uncompressed', 'Sample a day of real events. Use the average for volume and the 99th percentile for limits.'],
             ['Peak factor', f'{A.peak_factor:g} times the daily average', 'Busiest minute of the busiest day, divided by that day\'s average.'],
             ['Headroom', f'{A.headroom:g}, so about {100 / A.headroom:.0f}% busy at peak', 'Covers a lost zone, catch-up after an outage, and some growth.'],
             ['Readers', f'{A.consumer_groups} applications read everything', 'Count consumer groups. Include Firehose, Connect and replication.'],
             ['Retention', f'{A.retention_days} days', 'The longest outage you must survive, plus a weekend.'],
             ['Kafka compression', f'{A.kafka_compression:g} of the raw size', 'Produce a sample with your codec and batch size. JSON often does better, encrypted fields much worse.'],
             ['Kafka consumer', f'{A.partition_mb_s:g} MB/s per partition', 'Time one consumer with the real sink.'],
             ['Spark', f'{A.spark_events_per_core:,} events/s per core', 'Run the real job on one executor and raise the rate until batches take longer than the trigger.'],
             ['Flink', f'{A.flink_events_per_slot:,} events/s per slot', 'Run with parallelism 1 and raise the rate until the busiest task is about 80% busy. Python functions are usually much slower than SQL or Java.'],
             ['State', f'{A.state_bytes_per_key} bytes per key for {A.dedup_minutes} minutes', 'State size from a checkpoint, divided by the number of keys.']]),
         f'<h3 id="capacity-formulas" style="font-size: 19px; margin: 32px 0 10px;">Formulas, with the 100,000 events/s workload</h3>',
         table(['Quantity', 'Formula', 'Worked example'], [
             ['Average volume', 'events/s &times; bytes', f'100,000 &times; 1,000 B = {r["avg_mb"]:.0f} MB/s'],
             ['Daily volume', 'average &times; 86,400 s', f'{r["daily_tb"]:.2f} TB'],
             ['Design rate', 'average &times; peak &times; headroom', f'100 &times; 3 &times; 1.3 = {r["design_mb"]:.0f} MB/s and {r["design_eps"]:,.0f} events/s'],
             ['Kafka broker in', 'design &times; compression', f'{r["design_mb"]:.0f} &times; 0.5 = {r["kafka_in"]:.0f} MB/s'],
             ['Kafka broker out', 'broker in &times; readers', f'{r["kafka_in"]:.0f} &times; 3 = {r["kafka_out"]:.0f} MB/s'],
             ['Replication traffic', 'broker in &times; (RF &minus; 1)', f'{r["kafka_in"]:.0f} &times; 2 = {r["replication_mb"]:.0f} MB/s between brokers'],
             ['Brokers', 'max(in &divide; broker limit, out &divide; broker limit, 3), as a multiple of 3 zones', f'max(195 &divide; 124.9, 585 &divide; 249.8, 3) = {r["brokers"]} of size {r["broker_size"]}'],
             ['Partitions', 'design &divide; rate per consumer, rounded up to the broker count', f'390 &divide; 5 = 78, so {r["partitions"]}'],
             ['Kafka storage', 'daily &times; compression &times; days &times; RF', f'8.64 &times; 0.5 &times; 7 &times; 3 = {r["kafka_physical_tb"]:.1f} TB on disk'],
             ['Kinesis shards', 'max(MiB/s in, records/s &divide; 1,000, MiB/s out &divide; 2)', f'max({r["shards_bytes"]}, {r["shards_records"]}, {r["shards_read"]}) without aggregation; max({r["shards_bytes"]}, {r["shards_read"]}) = {r["shards"]} with it'],
             ['Spark executors', 'design events/s &divide; rate per core &divide; 4 cores', f'390,000 &divide; 8,000 = {r["spark_cores"]} cores = {r["executors"]} executors'],
             ['Flink slots', 'design events/s &divide; rate per slot', f'390,000 &divide; 10,000 = {r["kpu_cpu"]} slots, so parallelism {r["parallelism"]}'],
             ['Keyed state', 'new keys/s at peak &times; seconds kept &times; bytes per key', f'300,000 &times; 600 &times; 150 B = {r["state_gb"]:.0f} GB'],
             ['Checkpoint storage', 'full state + changes per checkpoint &times; checkpoints kept', f'about {r["checkpoint_gb"]:.0f} GB, with incremental checkpoints'],
             ['Catch-up time', 'outage &times; average &divide; (design &minus; average)', f'30 &times; 100 &divide; 290 = {r["catch_up_min"]:.0f} minutes']]),
         h3('Choosing partitions, executors and slots'),
         ul(['<strong>Producers.</strong> One well-batched producer client often sends tens of MB/s. The number of application instances usually decides producer count, not throughput. Batches get smaller with more producers and more partitions, and compression gets worse.',
             '<strong>Spark.</strong> One Kafka partition becomes at least one task per batch. With 78 partitions and 52 cores, some cores read twice; set <code>minPartitions</code> to 2 or 3 times the core count for even work. '
             'Four or five cores per executor is a common start. Plan memory for state at no more than half of the executor.',
             '<strong>Flink.</strong> Slots &ge; the highest operator parallelism. A source parallelism above the partition or shard count leaves idle tasks, which also need <code>withIdleness</code>. On the managed service, KPUs = parallelism &divide; <code>ParallelismPerKPU</code>; use 2 or more only when tasks wait for I/O.',
             '<strong>State.</strong> A KPU has 4 GB of memory and 50 GB of disk. State larger than memory works with RocksDB, but each access may read the disk. Keep the hot part in memory.',
             '<strong>Sinks.</strong> Writers = design rate &divide; measured rate per connection. If MongoDB takes 2,000 upserts/s per writer, 390,000 raw events/s would need 195 writers. That is the signal to aggregate first, not to add writers.']),
         refs([('Kinesis quotas', 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html'),
               ('MSK quotas and Express throughput', 'https://docs.aws.amazon.com/msk/latest/developerguide/limits.html'),
               ('MSK best practices', 'https://docs.aws.amazon.com/msk/latest/developerguide/bestpractices.html'),
               ('Managed Flink scaling', 'https://docs.aws.amazon.com/managed-flink/latest/java/how-scaling.html')], V)]
    return ('capacity', 'Capacity Planning: Method and Formulas', b)


def results_section():
    plan_src, output = run_tested('capacity', 'plan.py')
    d = dict(RES)
    rows = [[f'<strong>{n}</strong>', f'{r["daily_tb"]:.2f}', f'{r["avg_mb"]:,.0f}', f'{r["design_mb"]:,.0f}', f'{r["brokers"]} &times; {r["broker_size"][4:]}', f'{r["partitions"]:,}',
             f'{r["kafka_physical_tb"]:,.0f}', f'{r["shards"]:,}', f'{r["executors"]:,}', f'{r["kpus"]:,}', f'{r["state_gb"]:,.0f}'] for n, r in RES]
    cost = [[f'<strong>{n}</strong>', n0(r['cost_express']), n0(r['cost_serverless']), n0(r['cost_shards']), n0(r['cost_on_demand']), n0(r['cost_advantage']), n0(r['cost_spark']), n0(r['cost_flink']),
             n0(r['cost_firehose']), n0(r['cost_s3'])] for n, r in RES]
    stacks = [[f'<strong>{n}</strong>', n0(r['cost_express'] + r['cost_spark'] + r['cost_s3']), n0(r['cost_express'] + r['cost_flink'] + r['cost_s3']),
               n0(r['cost_shards'] + r['cost_flink'] + r['cost_firehose'] + r['cost_s3']), n0(min(r['cost_on_demand'], r['cost_advantage']) + r['cost_flink'] + r['cost_firehose'] + r['cost_s3'])] for n, r in RES]
    ratio = []
    for pf in (1.5, 3, 5, 10, 20, 40):
        x = PLAN.plan(eps=10_000, a=dataclasses.replace(A, peak_factor=pf))
        ratio.append([f'{pf:g}', f'{x["shards"]:,}', n0(x['cost_shards']), n0(x['cost_on_demand']), 'Provisioned' if x['cost_shards'] < x['cost_on_demand'] else 'On-demand'])
    ten = d['10k events/s']
    b = [p('The planner below produced every number in this section. It is plain Python with unit tests, so you can copy it, change the assumptions and run it again.'),
         '<span id="capacity-planner"></span>' + code(plan_src, 'tested', 'python', 'plan.py'),
         out(output),
         f'<h3 id="capacity-sizes" style="font-size: 19px; margin: 32px 0 10px;">Sizes for six workloads</h3>',
         table(['Workload', 'TB/day', 'Average MB/s', 'Design MB/s', 'MSK Express', 'Partitions', 'Kafka TB (RF 3)', 'Shards', 'Spark executors', 'Flink KPUs', 'State GB'], rows),
         ul(['<strong>1 million events/s</strong> needs 390 KPUs. The default quota of the managed service is 64 per application, so request an increase, split the job by topic, or run Flink on Kubernetes.',
             '<strong>1 million events/s</strong> also needs thousands of shards. Check the shard quota and the on-demand throughput quota of your Region early. Batching events into larger records reduces the record count, but not the bytes.',
             '<strong>10,000 events/s</strong> needs three brokers because of zones and not because of load. Small workloads pay for the minimum.',
             'Kafka storage is the size on disk with three replicas, as a self-managed cluster would need it. AWS\'s pricing example for Express brokers bills the data once.']),
         f'<h3 id="capacity-costs" style="font-size: 19px; margin: 32px 0 10px; scroll-margin-top: 80px;">Monthly cost, component by component</h3>',
         callout('Region, date and workload', f'USD per month of 730 hours. AWS public list prices for Asia Pacific (Mumbai), ap-south-1, from the AWS Price List API on {V}. '
                 f'Events of 1 KB, peak {A.peak_factor:g} times the average, {A.headroom:g} headroom, {A.consumer_groups} readers, {A.retention_days} days of retention. Capacity is fixed at the design rate all month, without autoscaling. '
                 'Not included: cross-zone and cross-Region traffic, requests to S3 and KMS, monitoring, support, tax and people. Discounts and Savings Plans can change the order of the results.', 'info'),
         table(['Workload', 'MSK Express', 'MSK Serverless', 'Kinesis shards', 'Kinesis on-demand', 'Kinesis Advantage', 'Spark (EMR Serverless)', 'Managed Flink', 'Firehose', 'S3, 90 days'], cost),
         ul(['Kafka is priced on compressed data and Kinesis on raw data, because Kafka producers compress batches for you. If your application compresses before <code>PutRecord</code>, the Kinesis columns fall by about the same factor.',
             'Kinesis Advantage commits the account to at least 25 MiB/s in and out. The 10,000 events/s row shows that minimum at work.',
             'Firehose assumes ten events joined in each record. One 1 KB event per record would be billed as 5 KB and cost about five times as much.',
             'Spark and Flink differ because of the assumed rates per core, not because one engine is cheaper. Your measurements decide this column.']),
         h3('Complete pipelines'),
         table(['Workload', 'MSK + Spark + S3', 'MSK + Flink + S3', 'Shards + Flink + Firehose + S3', 'Best on-demand + Flink + Firehose + S3'], stacks),
         note('The first two write to S3 from the job, so they need no Firehose. The table compares list prices for one traffic shape. It does not show that one design is always cheaper.'),
         f'<h3 id="capacity-modes" style="font-size: 19px; margin: 32px 0 10px;">On-demand or provisioned: where the lines cross</h3>',
         p('Provisioned capacity is paid for the peak, on-demand for the volume. The same 10,000 events/s average with different peaks:'),
         table(['Peak &divide; average', 'Shards needed', 'Provisioned, USD', 'On-demand, USD', 'Lower list price'], ratio),
         p('This holds only if the shard count never changes. A schedule that scales provisioned shards twice a day moves the line further. On the other side, on-demand removes the risk of a wrong forecast, which has a value that no table shows.'),
         f'<h3 id="capacity-exercises" style="font-size: 19px; margin: 32px 0 10px;">Exercises</h3>',
         qa(1, 'Intermediate', 'Sizing', 'A topic receives 25,000 events/s of 2 KB on average, with peaks of 4 times that. Compression is 0.4, there are 4 consumer groups, and you want 1.3 headroom. Calculate the broker traffic in and out.',
            'Raw average: 25,000 &times; 2,000 B = 50 MB/s. Design: 50 &times; 4 &times; 1.3 = 260 MB/s raw. On the wire: 260 &times; 0.4 = <strong>104 MB/s in</strong>, and 104 &times; 4 = <strong>416 MB/s out</strong>. '
            'Outbound traffic decides: three express.m7g.2xlarge carry 375 MB/s out and are not enough; three 4xlarge carry 749 MB/s.'),
         qa(2, 'Intermediate', 'Sizing', 'How many shards does a stream need for 12,000 records/s of 400 bytes at peak, with two shared consumers?',
            'Records: 12,000 &divide; 1,000 = 12. Bytes in: 4.8 MB/s = 4.6 MiB/s, so 5. Bytes out: 4.6 &times; 2 &divide; 2 = 4.6, so 5. The answer is <strong>12</strong>, because of the record limit. With several events per record it would be 5, before headroom.'),
         qa(3, 'Advanced', 'State', 'A fraud job keeps 30 days of profile state, 400 bytes each, for 60 million customers, and remembers transaction ids for one hour at 9,000 per second. Which part is larger?',
            'Profiles: 60,000,000 &times; 400 B = <strong>24 GB</strong>. Ids: 9,000 &times; 3,600 &times; 150 B = 4.9 GB. Together about 29 GB before RocksDB space overhead. With at most 25 GB of state per KPU, plan two KPUs for state, even if CPU needs only one.'),
         qa(4, 'Advanced', 'Recovery', 'Your job processes at most 1.1 times the average rate. It stops for two hours. When is it up to date again, and what would you change?',
            'The spare capacity is 0.1 of the average, so it needs 2 &divide; 0.1 = <strong>20 hours</strong>, and longer if a peak falls in that time. Headroom is recovery time. Plan for at least 2 to 3 times the average, or scale out temporarily during catch-up, and check that the sink can take it.'),
         qa(5, 'Architect', 'Cost', f'In the table, Kinesis on-demand costs {n0(ten["cost_on_demand"])} USD for 10,000 events/s and MSK Express {n0(ten["cost_express"])}. A colleague concludes that Kafka is cheaper. What do you ask?',
            'Are three full-time readers really needed, as each adds egress? Is the peak steady or a few minutes a day? Would our own compression reduce the Kinesis bytes? Who operates the cluster, and what does an hour of their time cost? '
            'What happens at a tenth of this volume, where the three-broker minimum still applies? The table answers one case. The decision needs the range of cases you expect in the next two years.'),
         refs([('Kinesis Data Streams pricing', 'https://aws.amazon.com/kinesis/data-streams/pricing/'), ('Amazon MSK pricing', 'https://aws.amazon.com/msk/pricing/'),
               ('Amazon Data Firehose pricing', 'https://aws.amazon.com/firehose/pricing/'), ('Managed Service for Apache Flink pricing', 'https://aws.amazon.com/managed-service-apache-flink/pricing/'),
               ('EMR Serverless pricing', 'https://aws.amazon.com/emr/pricing/'), ('AWS Price List API', 'https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html')], V)]
    return ('capacity-results', 'Capacity Planning: Six Workloads and Their Cost', b)


SECTIONS = [method_section, results_section]
