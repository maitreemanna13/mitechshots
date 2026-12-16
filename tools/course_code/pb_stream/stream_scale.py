"""Sizing decisions for 100 TB a day of events and a petabyte-scale lake.

All per-partition rates, compression ratios, state sizes and storage prices are assumptions for illustration.
Measure your own event log and engine, and use current prices.
"""
import math
import zlib

DAY_S = 86_400


def partitions(daily_tb, peak=3.0, write_mb_s=10, read_mb_s=20, consumer_groups=3, headroom=1.5):
    """Partitions needed so each one stays under assumed per-partition write and read rates at peak."""
    peak_mb_s = daily_tb * 1e6 / DAY_S * peak
    for_write = peak_mb_s / write_mb_s
    for_read = peak_mb_s / read_mb_s                 # each group reads every partition in parallel
    need = math.ceil(max(for_write, for_read) * headroom)
    return {'peak MB/s': peak_mb_s, 'for writes': math.ceil(for_write), 'for reads per group': math.ceil(for_read),
            'with headroom': need, 'consumer egress MB/s': peak_mb_s * consumer_groups}


def broker_disk_tb(daily_tb, local_days, replicas=3, compression=2.0):
    return daily_tb * local_days * replicas / compression


def tiered(daily_tb, retention_days, local_days, replicas=3, compression=2.0):
    """Broker disk with all retention local, against tiered storage keeping only local_days on brokers.
    The remote tier holds one copy in object storage (which keeps its own redundancy)."""
    return {'all local TB': broker_disk_tb(daily_tb, retention_days, replicas, compression),
            'tiered: broker TB': broker_disk_tb(daily_tb, local_days, replicas, compression),
            'tiered: object storage TB': daily_tb * retention_days / compression}


def key_skew(n_events=200_000, n_partitions=64, hot_share=0.0, salt=1):
    """Max partition load over average when one key carries hot_share of events, optionally salted."""
    load = [0] * n_partitions
    hot_n = int(n_events * hot_share)
    for i in range(n_events - hot_n):
        load[zlib.crc32(f'device-{i % 50_000}'.encode()) % n_partitions] += 1
    for i in range(hot_n):
        key = f'device-hot#{i % salt}' if salt > 1 else 'device-hot'
        load[zlib.crc32(key.encode()) % n_partitions] += 1
    return max(load) / (n_events / n_partitions)


def state(keys_m, bytes_per_key, changed_share, write_gb_s=1.0):
    """Keyed state size and checkpoint seconds, full against incremental (only changed keys written)."""
    gb = keys_m * 1e6 * bytes_per_key / 1e9
    return {'state GB': gb, 'full checkpoint s': gb / write_gb_s, 'incremental checkpoint s': gb * changed_share / write_gb_s}


TIERS = {'hot': 1.0, 'infrequent': 0.5, 'archive': 0.1}   # placeholder price units per TB-month


def lifecycle(total_pb, hot_days=30, infrequent_days=365, retention_days=1825):
    """Monthly storage cost: everything hot against hot, then infrequent, then archive, for steady-state data."""
    tb = total_pb * 1000
    per_day = tb / retention_days
    hot = per_day * hot_days
    infrequent = per_day * (infrequent_days - hot_days)
    archive = tb - hot - infrequent
    tiered_cost = hot * TIERS['hot'] + infrequent * TIERS['infrequent'] + archive * TIERS['archive']
    return {'all hot': tb * TIERS['hot'], 'lifecycle': tiered_cost,
            'TB hot / infrequent / archive': (round(hot), round(infrequent), round(archive))}
