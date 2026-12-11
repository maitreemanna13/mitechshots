"""First-pass Kafka cluster sizing from workload assumptions.

Every input is an assumption to be replaced with measured numbers from a load test on your own
hardware, message format and client settings. The output is a starting point, not a guarantee.
Units are decimal: 1 MB = 1,000,000 bytes, 1 TB = 10**12 bytes.

Run:  python sizing.py
"""
import math
from dataclasses import dataclass

MB, TB = 10**6, 10**12


@dataclass
class Workload:
    name: str
    events_per_sec: float = 0          # average rate; or give tb_per_day instead
    event_bytes: int = 1_000           # average uncompressed event size
    tb_per_day: float = 0              # alternative way to state volume (uncompressed)
    peak_factor: float = 3.0           # peak / average
    compression_ratio: float = 0.5     # compressed / uncompressed (measure with your data and codec)
    replication_factor: int = 3
    consumer_groups: int = 3           # independent applications reading every record
    retention_days: int = 7
    growth: float = 2.0                # capacity for growth before the next resize
    local_retention_days: float = 0    # >0: tiered storage keeps only this much on broker disks


@dataclass
class Platform:
    """Per-broker and per-partition budgets. Replace with load-test results."""
    partition_write_mb_s: float = 10.0   # sustainable produce rate into one partition
    partition_read_mb_s: float = 5.0     # sustainable rate one consumer instance processes from one partition
    broker_network_mb_s: float = 500.0   # usable NIC budget per broker (in + out), kept well below line rate
    broker_disk_write_mb_s: float = 300.0
    broker_storage_tb: float = 8.0       # attached storage per broker
    disk_fill_target: float = 0.7        # keep disks at most 70% full


def size(w: Workload, p: Platform = Platform()):
    avg_mb_s = (w.tb_per_day * TB / 86_400 / MB) if w.tb_per_day else w.events_per_sec * w.event_bytes / MB
    eps = w.events_per_sec or (w.tb_per_day * TB / 86_400 / w.event_bytes)
    peak_mb_s = avg_mb_s * w.peak_factor
    peak_wire = peak_mb_s * w.compression_ratio                  # producers compress, so brokers see this
    daily_tb = avg_mb_s * MB * 86_400 / TB

    # partitions: enough that neither one partition's write rate nor one consumer's read rate is exceeded
    design_mb_s = peak_mb_s * w.growth
    partitions = math.ceil(max(design_mb_s / p.partition_write_mb_s, design_mb_s / p.partition_read_mb_s))

    # storage: compressed daily volume x replicas x retention, then disk-fill headroom
    local_days = w.local_retention_days or w.retention_days
    stored_tb = daily_tb * w.compression_ratio * w.replication_factor * local_days
    provisioned_tb = stored_tb / p.disk_fill_target * w.growth
    # tiered storage: the leader uploads each closed segment once; the object store provides durability
    remote_tb = daily_tb * w.compression_ratio * w.retention_days if w.local_retention_days else 0

    # cluster network at peak: in = produce + replication in; out = replication out + consumer fetches
    net_in = peak_wire * w.replication_factor
    net_out = peak_wire * (w.replication_factor - 1 + w.consumer_groups)
    disk_write = peak_wire * w.replication_factor

    brokers = {
        'storage': math.ceil(provisioned_tb / p.broker_storage_tb),
        'network': math.ceil((net_in + net_out) * w.growth / p.broker_network_mb_s),
        'disk write': math.ceil(disk_write * w.growth / p.broker_disk_write_mb_s),
        'minimum for RF': w.replication_factor,
    }
    n = max(brokers.values())
    driver = max(brokers, key=brokers.get)
    partitions = math.ceil(partitions / n) * n                    # spread evenly over brokers
    return dict(name=w.name, eps=eps, avg_mb_s=avg_mb_s, peak_mb_s=peak_mb_s, peak_wire=peak_wire,
                daily_tb=daily_tb, remote_tb=remote_tb, partitions=partitions, stored_tb=stored_tb, provisioned_tb=provisioned_tb,
                net_in=net_in, net_out=net_out, brokers=n, driver=driver, by=brokers)


SCENARIOS = [
    Workload('10k events/s, 1 KB, 7 days', events_per_sec=10_000),
    Workload('100k events/s, 1 KB, 7 days', events_per_sec=100_000),
    Workload('1M events/s, 1 KB, 7 days', events_per_sec=1_000_000),
    Workload('1 TB/day, 7 days', tb_per_day=1),
    Workload('1 TB/day, 30 days', tb_per_day=1, retention_days=30),
    Workload('5 TB/day, 7 days', tb_per_day=5),
    Workload('5 TB/day, 30 days', tb_per_day=5, retention_days=30),
    Workload('1M events/s, 7 days, tiered (1 day local)', events_per_sec=1_000_000, local_retention_days=1),
    Workload('5 TB/day, 30 days, tiered (1 day local)', tb_per_day=5, retention_days=30, local_retention_days=1),
]


def report(r):
    return (f"{r['name']}\n"
            f"  average {r['avg_mb_s']:.1f} MB/s ({r['eps']:,.0f} events/s), peak {r['peak_mb_s']:.1f} MB/s"
            f" raw = {r['peak_wire']:.1f} MB/s compressed; {r['daily_tb']:.2f} TB/day raw\n"
            f"  broker disks hold {r['stored_tb']:.1f} TB (compressed x RF x local retention);"
            f" provision {r['provisioned_tb']:.1f} TB\n"
            + (f"  object storage holds {r['remote_tb']:.1f} TB (one copy, full retention)\n" if r['remote_tb'] else '')
            + f"  cluster network at peak: in {r['net_in']:.0f} MB/s, out {r['net_out']:.0f} MB/s\n"
            f"  brokers {r['brokers']} (driven by {r['driver']}: "
            + ', '.join(f'{k} {v}' for k, v in r['by'].items()) + f"); partitions {r['partitions']}")


if __name__ == '__main__':
    for w in SCENARIOS:
        print(report(size(w)))
