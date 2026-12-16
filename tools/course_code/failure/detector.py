"""Heartbeat failure detectors on a seeded, simulated network. Times are model milliseconds."""
import random
import statistics


def heartbeat_gaps(n, seed, crash_at=None):
    """Gaps between heartbeats sent every 100 ms: usually 100 ms plus jitter; occasionally a long pause
    (garbage collection, a busy network). After crash_at heartbeats, none arrive."""
    rnd = random.Random(seed)
    gaps = []
    for i in range(n):
        if crash_at is not None and i >= crash_at:
            break
        g = 100 + rnd.gauss(0, 10)
        if rnd.random() < 0.01:
            g += rnd.uniform(200, 600)                    # a pause: the node is slow, not dead
        gaps.append(max(1.0, g))
    return gaps


class FixedTimeout:
    def __init__(self, timeout):
        self.timeout = timeout

    def limit(self, history):
        return self.timeout


class Adaptive:
    """Suspect when the silence is far beyond what this node usually shows: mean + z standard deviations of recent
    gaps, with a floor. A simplified relative of the phi accrual detector."""

    def __init__(self, window=200, z=8.0, floor=150):
        self.window, self.z, self.floor = window, z, floor

    def limit(self, history):
        recent = history[-self.window:]
        if len(recent) < 10:
            return 1_000
        return max(self.floor, statistics.mean(recent) + self.z * statistics.pstdev(recent))


def run(detector, gaps, crashed):
    """Count false suspicions (a gap longer than the limit on a live node) and, if crashed, the time from the last
    heartbeat until the detector notices."""
    history, false_alarms = [], 0
    for g in gaps:
        if g > detector.limit(history):
            false_alarms += 1
        history.append(g)
    detect_after = detector.limit(history) if crashed else None
    return false_alarms, detect_after
