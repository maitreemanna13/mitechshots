"""Capacity and monthly cost planner for a streaming platform: Kafka (MSK), Kinesis, Spark, Flink, Firehose and S3.

Every number in Assumptions is an assumption. Replace the throughput ones with your own load-test results.
Prices are AWS public list prices for Asia Pacific (Mumbai), ap-south-1, in USD, read from the AWS Price List
API on 12 December 2026, before tax, discounts and free tier. The result is a first estimate to test against,
not a guarantee of production performance or of a bill.

Units: MB and TB are decimal (10**6, 10**12); MiB is 2**20, the unit of the Kinesis shard limits.

Run:  python plan.py            # step-by-step for one workload, then a summary of all six
"""
import math
from dataclasses import dataclass

MB, GB, TB, MIB, GIB = 10**6, 10**9, 10**12, 2**20, 2**30
HOURS, DAYS = 730, 30.4                      # per month

PRICE = dict(                                # USD, ap-south-1, 12 December 2026
    express_hour={'m7g.large': 0.2916, 'm7g.xlarge': 0.5832, 'm7g.2xlarge': 1.1664, 'm7g.4xlarge': 2.3328},
    express_in_gb=0.01, msk_storage_gb_month=0.114,
    serverless_hour=0.79, serverless_partition_hour=0.0016, serverless_in_gb=0.11, serverless_out_gb=0.056,
    shard_hour=0.0175, put_unit_million=0.0185, retention_7d_shard_hour=0.0238,
    od_stream_hour=0.0517, od_in_gb=0.1023, od_out_gb=0.0517, od_retention_gb_month=0.114,
    adv_in_gb=0.0409, adv_out_gb=0.0207, adv_retention_gb_month=0.025,
    kpu_hour=0.128, kpu_storage_gb_month=0.114,
    emr_vcpu_hour=0.055328, emr_gb_hour=0.0060515,
    firehose_gb=[(500_000, 0.034), (1_500_000, 0.030), (math.inf, 0.024)], firehose_convert_gb=0.021,
    s3_gb_month=0.025)

EXPRESS_MBPS = {'m7g.large': (15.6, 31.2), 'm7g.xlarge': (31.2, 62.5),      # AWS sustained in, out per broker
                'm7g.2xlarge': (62.5, 125.0), 'm7g.4xlarge': (124.9, 249.8)}


@dataclass
class Assumptions:
    event_bytes: int = 1_000                 # average serialized event, uncompressed
    peak_factor: float = 3.0                 # busiest minute / daily average
    headroom: float = 1.3                    # run at about 77% of capacity at peak
    consumer_groups: int = 3                 # applications that each read everything
    retention_days: int = 7
    replication_factor: int = 3
    kafka_compression: float = 0.5           # compressed / raw, producer-side zstd or lz4
    partition_mb_s: float = 5.0              # what one consumer instance really processes from one partition
    events_per_put_unit: int = 25            # KPL-style aggregation of 1 KB events into 25 KB units
    events_per_firehose_record: int = 10     # newline-joined events in one Firehose record
    spark_events_per_core: int = 8_000       # parse + dedup + one aggregation + Delta write
    flink_events_per_slot: int = 10_000      # same logic as a SQL/Java job, one slot per KPU
    dedup_minutes: int = 10                  # how long a transaction id is remembered
    state_bytes_per_key: int = 150           # key, value, timer and RocksDB overhead
    checkpoints_kept: int = 3
    checkpoint_seconds: int = 60
    parquet_ratio: float = 0.25              # Parquet + Snappy size / raw JSON size
    lake_days: int = 90


def tiered(gb, tiers):
    cost = 0.0
    for width, price in tiers:
        used = min(gb, width)
        cost += used * price
        gb -= used
        if gb <= 0:
            break
    return cost


def plan(eps=None, tb_per_day=None, a=Assumptions()):
    r = {}
    # 1. traffic
    r['avg_eps'] = eps or tb_per_day * TB / 86_400 / a.event_bytes
    r['avg_mb'] = r['avg_eps'] * a.event_bytes / MB
    r['peak_eps'], r['peak_mb'] = r['avg_eps'] * a.peak_factor, r['avg_mb'] * a.peak_factor
    r['design_eps'], r['design_mb'] = r['peak_eps'] * a.headroom, r['peak_mb'] * a.headroom
    r['daily_tb'] = r['avg_mb'] * MB * 86_400 / TB
    month_gb = r['daily_tb'] * 1_000 * DAYS
    r['month_gb'] = month_gb

    # 2. Kafka on MSK Express brokers
    wire_in = r['design_mb'] * a.kafka_compression
    wire_out = wire_in * a.consumer_groups
    options = []
    for size, (cap_in, cap_out) in EXPRESS_MBPS.items():
        n = max(math.ceil(wire_in / cap_in), math.ceil(wire_out / cap_out), 3)
        n = math.ceil(n / 3) * 3                                           # even spread over three AZs
        options.append((n * PRICE['express_hour'][size], n, size))
    cheapest = min(options)[0]                                             # within 15% of it, prefer fewer, larger brokers
    r['brokers'], r['broker_size'] = min((n, size) for cost, n, size in options if cost <= cheapest * 1.15)
    r['kafka_in'], r['kafka_out'] = wire_in, wire_out
    r['partitions'] = math.ceil(max(r['design_mb'] / a.partition_mb_s, r['brokers']) / r['brokers']) * r['brokers']
    r['partitions_per_broker'] = r['partitions'] * a.replication_factor / r['brokers']
    r['kafka_logical_tb'] = r['daily_tb'] * a.kafka_compression * a.retention_days
    r['kafka_physical_tb'] = r['kafka_logical_tb'] * a.replication_factor   # what self-managed disks would hold
    r['replication_mb'] = wire_in * (a.replication_factor - 1)
    compressed_gb = month_gb * a.kafka_compression
    r['cost_express'] = (r['brokers'] * PRICE['express_hour'][r['broker_size']] * HOURS
                         + compressed_gb * PRICE['express_in_gb']
                         + r['kafka_logical_tb'] * 1_000 * PRICE['msk_storage_gb_month'])
    fits = wire_in <= 200 and wire_out <= 400 and r['partitions'] <= 2_400
    r['cost_serverless'] = (PRICE['serverless_hour'] * HOURS + r['partitions'] * PRICE['serverless_partition_hour'] * HOURS
                            + compressed_gb * PRICE['serverless_in_gb']
                            + compressed_gb * a.consumer_groups * PRICE['serverless_out_gb']
                            + r['kafka_logical_tb'] * 1_000 * PRICE['msk_storage_gb_month']) if fits else None

    # 3. Kinesis Data Streams, uncompressed events
    design_mib = r['design_mb'] * MB / MIB
    r['shards_bytes'] = math.ceil(design_mib)                                # 1 MiB/s in per shard
    r['shards_records'] = math.ceil(r['design_eps'] / 1_000)                 # 1,000 records/s if not aggregated
    r['shards_read'] = math.ceil(design_mib * a.consumer_groups / 2)         # 2 MiB/s out, shared by the consumers
    r['shards'] = max(r['shards_bytes'], r['shards_read'])
    month_events = r['avg_eps'] * 86_400 * DAYS
    r['cost_shards'] = (r['shards'] * (PRICE['shard_hour'] + PRICE['retention_7d_shard_hour'] * (a.retention_days > 1)) * HOURS
                        + month_events / a.events_per_put_unit / 1e6 * PRICE['put_unit_million'])
    r['cost_put_unaggregated'] = month_events / 1e6 * PRICE['put_unit_million']
    kb_billed = math.ceil(a.event_bytes / 1_024) * 1_024                     # on-demand ingest rounds each record up to 1 KB
    in_gib, out_gib = month_events * kb_billed / GIB, month_events * a.event_bytes / GIB * a.consumer_groups
    old_gib = month_events / DAYS * a.event_bytes / GIB * (a.retention_days - 1)          # held beyond the first 24 hours
    r['cost_on_demand'] = (PRICE['od_stream_hour'] * HOURS + in_gib * PRICE['od_in_gb'] + out_gib * PRICE['od_out_gb']
                           + old_gib * PRICE['od_retention_gb_month'])
    floor_gib = 25 / 1_024 * 86_400 * DAYS                                   # account minimum: 25 MiB/s in and out
    r['cost_advantage'] = (max(in_gib, floor_gib) * PRICE['adv_in_gb'] + max(out_gib, floor_gib) * PRICE['adv_out_gb']
                           + old_gib * PRICE['adv_retention_gb_month'])

    # 4. state: one entry per event id for the dedup window, at the peak rate
    r['state_gb'] = r['peak_eps'] * a.dedup_minutes * 60 * a.state_bytes_per_key / GB
    delta_gb = min(r['state_gb'], r['peak_eps'] * a.checkpoint_seconds * a.state_bytes_per_key / GB)
    r['checkpoint_gb'] = r['state_gb'] + delta_gb * a.checkpoints_kept       # incremental: one full set + recent changes

    # 5. Spark: cores for the peak, 4-core/16 GB executors, plus a 4-core driver
    r['spark_cores'] = math.ceil(r['design_eps'] / a.spark_events_per_core)
    state_per_executor = 8                                                   # GB of the 16 left for RocksDB block cache and state files
    r['executors'] = max(2, math.ceil(r['spark_cores'] / 4), math.ceil(r['state_gb'] / (state_per_executor * 4)))
    vcpu, mem = (r['executors'] + 1) * 4, (r['executors'] + 1) * 16
    r['cost_spark'] = (vcpu * PRICE['emr_vcpu_hour'] + mem * PRICE['emr_gb_hour']) * HOURS

    # 6. Flink: one slot per KPU (1 vCPU, 4 GB, 50 GB disk); use at most half the disk for state
    r['kpu_cpu'] = math.ceil(r['design_eps'] / a.flink_events_per_slot)
    r['kpu_state'] = math.ceil(r['state_gb'] / 25)
    r['kpus'] = max(r['kpu_cpu'], r['kpu_state'])
    r['parallelism'] = r['kpus']
    r['cost_flink'] = ((r['kpus'] + 1) * PRICE['kpu_hour'] * HOURS + r['kpus'] * 50 * PRICE['kpu_storage_gb_month'])

    # 7. Firehose to S3 as Parquet: each record is billed in 5 KB steps
    rec = a.event_bytes * a.events_per_firehose_record
    r['firehose_billing_factor'] = math.ceil(rec / 5_120) * 5_120 / rec
    r['firehose_factor_single'] = math.ceil(a.event_bytes / 5_120) * 5_120 / a.event_bytes
    billed = month_gb * r['firehose_billing_factor']
    r['cost_firehose'] = tiered(billed, PRICE['firehose_gb']) + billed * PRICE['firehose_convert_gb']
    r['lake_tb'] = r['daily_tb'] * a.parquet_ratio * a.lake_days
    r['cost_s3'] = r['lake_tb'] * 1_000 * PRICE['s3_gb_month']               # first-tier price for every GB
    r['files_per_day'] = math.ceil(r['daily_tb'] * a.parquet_ratio * TB / (128 * MB))

    # 8. recovery: a 30-minute outage at the average rate, then process at design capacity
    r['catch_up_min'] = 30 * r['avg_eps'] / (r['design_eps'] - r['avg_eps'])
    return r


WORKLOADS = [('10k events/s', dict(eps=10_000)), ('100k events/s', dict(eps=100_000)), ('1M events/s', dict(eps=1_000_000)),
             ('1 TB/day', dict(tb_per_day=1)), ('5 TB/day', dict(tb_per_day=5)), ('10 TB/day', dict(tb_per_day=10))]


def steps(name, r, a=Assumptions()):
    L = [f'{name}: step by step',
         f' 1 traffic     {r["avg_eps"]:,.0f} events/s x {a.event_bytes:,} B = {r["avg_mb"]:.1f} MB/s average, {r["daily_tb"]:.2f} TB/day',
         f'               x {a.peak_factor:g} peak = {r["peak_mb"]:.1f} MB/s; x {a.headroom:g} headroom = {r["design_mb"]:.1f} MB/s, {r["design_eps"]:,.0f} events/s (design)',
         f' 2 Kafka       {r["design_mb"]:.1f} x {a.kafka_compression:g} compression = {r["kafka_in"]:.1f} MB/s in; x {a.consumer_groups} consumers = {r["kafka_out"]:.1f} MB/s out',
         f'               {r["brokers"]} x express.{r["broker_size"]} ({EXPRESS_MBPS[r["broker_size"]][0]} in / {EXPRESS_MBPS[r["broker_size"]][1]} out MB/s each)',
         f'               partitions: {r["design_mb"]:.1f} / {a.partition_mb_s:g} MB/s per consumer, rounded to the broker count = {r["partitions"]}',
         f'               storage: {r["daily_tb"]:.2f} x {a.kafka_compression:g} x {a.retention_days} days = {r["kafka_logical_tb"]:.2f} TB, x RF {a.replication_factor} = {r["kafka_physical_tb"]:.2f} TB on disk',
         f' 3 Kinesis     shards = max(write {r["shards_bytes"]}, read {r["shards_read"]}) = {r["shards"]}; without aggregation the record limit alone needs {r["shards_records"]}',
         f' 4 state       {r["peak_eps"]:,.0f} ids/s x {a.dedup_minutes * 60} s x {a.state_bytes_per_key} B = {r["state_gb"]:.1f} GB; checkpoints in S3 about {r["checkpoint_gb"]:.1f} GB',
         f' 5 Spark       {r["design_eps"]:,.0f} / {a.spark_events_per_core:,} per core = {r["spark_cores"]} cores -> {r["executors"]} executors of 4 cores, 16 GB, plus a driver',
         f' 6 Flink       max(CPU {r["kpu_cpu"]}, state {r["kpu_state"]}) = {r["kpus"]} slots = parallelism {r["parallelism"]} = {r["kpus"]} KPUs, plus 1 for orchestration',
         f' 7 Firehose    {r["month_gb"]:,.0f} GB/month x {r["firehose_billing_factor"]:.2f} (5 KB rounding; {r["firehose_factor_single"]:.2f} if each event were its own record)',
         f'   lake        {r["lake_tb"]:.1f} TB of Parquet after {a.lake_days} days, about {r["files_per_day"]:,} files of 128 MB a day',
         f' 8 recovery    a 30-minute stop is worked off in {r["catch_up_min"]:.0f} minutes at the average rate']
    return '\n'.join(L)


def usd(x):
    return 'over quota' if x is None else f'{x:,.0f}'


def main():
    res = [(n, plan(**w)) for n, w in WORKLOADS]
    print(steps(*res[1]))
    print('\nSizing summary')
    print(f'{"workload":<15}{"design MB/s":>12}{"brokers":>16}{"partitions":>11}{"shards":>8}{"executors":>10}{"KPUs":>6}{"state GB":>9}')
    for n, r in res:
        print(f'{n:<15}{r["design_mb"]:>12,.1f}{str(r["brokers"]) + " x " + r["broker_size"][4:]:>16}{r["partitions"]:>11}'
              f'{r["shards"]:>8,}{r["executors"]:>10}{r["kpus"]:>6}{r["state_gb"]:>9.1f}')
    print('\nUSD per month, ap-south-1 list prices of 12 December 2026')
    print(f'{"workload":<15}{"Express":>9}{"Serverless":>12}{"shards":>9}{"on-demand":>11}{"advantage":>11}{"Spark":>8}{"Flink":>8}{"Firehose":>10}{"S3":>7}')
    for n, r in res:
        print(f'{n:<15}{usd(r["cost_express"]):>9}{usd(r["cost_serverless"]):>12}{usd(r["cost_shards"]):>9}{usd(r["cost_on_demand"]):>11}'
              f'{usd(r["cost_advantage"]):>11}{usd(r["cost_spark"]):>8}{usd(r["cost_flink"]):>8}{usd(r["cost_firehose"]):>10}{usd(r["cost_s3"]):>7}')


if __name__ == '__main__':
    main()
