"""Fit engine options to a workload: can each meet the freshness target, how big must it be, and what does a day cost?

Every option number is an assumption for illustration (throughput per node-hour, start-up time, price in cost units).
Benchmark your own jobs and use current prices before deciding anything real.
"""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Workload:
    name: str
    daily_gb: float
    freshness_min: float        # data must be queryable this soon after it arrives
    peak_factor: float = 3.0    # busiest interval over average (used when runs are shorter than a day)
    retention_days: int = 730
    compression: float = 4.0


@dataclass(frozen=True)
class Option:
    name: str
    gb_per_node_h: float
    startup_min: float
    max_nodes: int
    price_node_h: float
    ops: int                    # operational complexity rank: 1 simplest
    streaming: bool = False


OPTIONS = [
    Option('single node',       50,  2,   1,   1.0, ops=1),
    Option('serverless SQL',    100, 0.5, 32,  3.0, ops=1),
    Option('Spark job cluster', 80,  6,   100, 1.5, ops=2),
    Option('always-on stream',  80,  0,   100, 1.5, ops=3, streaming=True),
]

PROBLEMS = [
    Workload('100 GB/day, daily',        100, 1440),
    Workload('100 GB/day, 15 minutes',   100, 15),
    Workload('1 TB/day, hourly',         1000, 60),
    Workload('1 TB/day, 5 minutes',      1000, 5),
    Workload('1 TB/day, 1 minute',       1000, 1),
]


def fit(w: Workload, o: Option, util: float = 0.7) -> dict:
    """Nodes and daily cost, or a reason the option cannot meet the workload."""
    if o.streaming:
        rate = w.daily_gb / 24 * w.peak_factor                  # GB per hour at peak
        nodes = math.ceil(rate / (o.gb_per_node_h * util))
        if nodes > o.max_nodes:
            return {'ok': False, 'why': f'needs {nodes} nodes'}
        return {'ok': True, 'nodes': nodes, 'runs': 'continuous', 'cost': nodes * 24 * o.price_node_h}
    runs = 1440 / w.freshness_min
    run_gb = w.daily_gb / runs * (w.peak_factor if runs > 1 else 1)
    window_h = min(4.0, w.freshness_min / 60 / 2)              # finish within half the interval, at most 4 h
    work_h = window_h - o.startup_min / 60
    if work_h <= 0:
        return {'ok': False, 'why': f'start-up {o.startup_min:g} min leaves no time in a {window_h * 60:g}-min window'}
    nodes = math.ceil(run_gb / (o.gb_per_node_h * work_h))
    if nodes > o.max_nodes:
        return {'ok': False, 'why': f'needs {nodes} nodes (max {o.max_nodes})'}
    # sized for the peak run; average runs are shorter, but every run pays start-up
    avg_run_h = w.daily_gb / runs / (o.gb_per_node_h * nodes) + o.startup_min / 60
    return {'ok': True, 'nodes': nodes, 'runs': round(runs), 'cost': runs * nodes * avg_run_h * o.price_node_h}


def storage_tb(w: Workload) -> float:
    return w.daily_gb * w.retention_days / w.compression / 1000


def best(w: Workload, margin: float = 0.10):
    """The simplest option costing at most `margin` more than the cheapest that fits."""
    fits = [(fit(w, o)['cost'], o) for o in OPTIONS if fit(w, o)['ok']]
    if not fits:
        return None
    cheapest = min(c for c, _ in fits)
    near = [(o.ops, c, o.name) for c, o in fits if c <= cheapest * (1 + margin)]
    return min(near)[2]
