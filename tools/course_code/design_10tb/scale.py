"""Calculations that decide designs at 5 to 10 TB a day: layout, incremental processing, joins and skew.

All inputs are assumptions for illustration. Measure your data (compression, late arrival, key skew) before use.
"""
import math

GB, TB = 1, 1000


def layout(daily_tb, compression=4.0, file_mb=512, regions=20, days=730):
    """Files per day and bytes a query for one day of one region scans, by partitioning scheme."""
    day_gb = daily_tb * TB / compression
    files_day = math.ceil(day_gb * 1024 / file_mb)
    region_gb = day_gb / regions
    return {
        'compressed GB/day': day_gb,
        'files/day': files_day,
        'files over retention': files_day * days,
        'scan GB: no partitioning': day_gb * days,
        'scan GB: by date': day_gb,
        'scan GB: by date, clustered by region': region_gb * 1.25,    # assumed 25% overlap of file ranges
        'scan GB: by date and region': region_gb,
        'files per date+region partition': math.ceil(files_day / regions),
    }


LATE = [(0, 0.90), (1, 0.09), (7, 0.01)]     # share of a day's events arriving 0, 1 and up to 7 days late


def recompute(daily_tb, days=730, compression=4.0):
    """Compressed GB read per day by a gold job under three strategies, with late data as in LATE."""
    day_gb = daily_tb * TB / compression
    touched = 1 + max(d for d, _ in LATE)          # today plus every day that can still receive late rows
    return {
        'full recompute': day_gb * days,
        'reprocess touched partitions': day_gb * touched,
        'new rows only, merged into gold': day_gb,  # a day's arrivals, whatever event dates they carry
    }


def join_plan(fact_gb, dim_gb, broadcast_limit_gb=1, partition_mb=256, top_key_share=0.05):
    """Broadcast if the dimension is under a practical limit (an assumption set by executor memory; Spark refuses
    to broadcast over 8 GB); otherwise shuffle. Reports partitions and the hot key's task size."""
    if dim_gb <= broadcast_limit_gb:
        return {'strategy': 'broadcast', 'shuffle GB': 0}
    shuffle = fact_gb + dim_gb
    parts = math.ceil(shuffle * 1024 / partition_mb)
    hot_gb = fact_gb * top_key_share
    salt = math.ceil(hot_gb * 1024 / partition_mb)
    return {'strategy': 'shuffle', 'shuffle GB': shuffle, 'partitions': parts,
            'typical task MB': partition_mb, 'hot key task GB': hot_gb, 'salt buckets for hot key': salt}


def backfill_hours(daily_tb, days, gb_per_node_h=80, nodes=50, compression=4.0):
    """Hours to reprocess `days` of history from compressed bronze."""
    return daily_tb * TB / compression * days / (gb_per_node_h * nodes)
