"""A deterministic model of when results appear under scheduled batch, micro-batch and per-record processing.

This is arithmetic on stated assumptions, not a benchmark: every cost is a parameter you choose. Times are seconds
from midnight; latency means from an event's arrival to the end of the run that includes it.
"""
import math
from bisect import bisect_left


def day_arrivals(per_second=1, peak=(10 * 3600, 11 * 3600, 15)):
    """Arrival times over one day: per_second events every second, and peak[2] per second in [peak[0], peak[1])."""
    out = []
    for s in range(86_400):
        out += [s] * (peak[2] if peak[0] <= s < peak[1] else per_second)
    return out


def run_batches(arrivals, interval, overhead, per_record):
    """Runs triggered every `interval` seconds (as Spark's processing-time trigger does): a run starts at the next
    trigger time, or immediately when the previous run overran it, and takes every event that arrived before it
    started. A run costs overhead + per_record * events. Times with no new events are skipped.

    Returns dict(latencies, runs, busy, end, largest)."""
    lat, runs, busy, largest = [], 0, 0.0, 0
    i, n, end = 0, len(arrivals), 0.0
    trigger = interval
    while i < n:
        start = max(trigger, end)
        j = bisect_left(arrivals, start, i)            # arrivals strictly before start
        if j == i:                                     # nothing waiting: jump to the trigger after the next event
            trigger = (arrivals[i] // interval + 1) * interval
            continue
        duration = overhead + per_record * (j - i)
        end = start + duration
        lat.extend(end - a for a in arrivals[i:j])
        runs, busy, largest, i = runs + 1, busy + duration, max(largest, j - i), j
        trigger = (start // interval + 1) * interval
    return {'latencies': lat, 'runs': runs, 'busy': busy, 'end': end, 'largest': largest}


def run_per_record(arrivals, per_record):
    """Each event processed on its own, in arrival order, by one worker that costs per_record seconds per event."""
    lat, free = [], 0.0
    for a in arrivals:
        free = max(a, free) + per_record
        lat.append(free - a)
    return {'latencies': lat, 'runs': len(arrivals), 'busy': per_record * len(arrivals), 'end': free,
            'largest': 1}


def percentile(values, p):
    """Nearest-rank percentile."""
    s = sorted(values)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def fmt(seconds):
    if seconds < 120:
        return f'{seconds:.1f} s'
    if seconds < 7200:
        return f'{seconds / 60:.1f} min'
    return f'{seconds / 3600:.1f} h'
