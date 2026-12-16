"""Benchmarking a migration fairly: real workload, cold and warm runs, percentiles, weighting and uncertainty.

Timings are simulated deterministically (no real engines run) so the method, not the numbers, is the lesson. Each
query has a daily frequency from the query logs, a legacy median, a speed-up on the new platform (below 1 means
slower), and an SLA on the 95th percentile where users wait for it.
"""
import math

QUERIES = [
    # name, runs per day, legacy median seconds, speed-up on new platform, p95 SLA seconds (None = batch)
    ('claims daily summary', 400, 12.0, 4.0, None),
    ('policy lookup by id', 20000, 0.05, 0.25, 0.5),
    ('month-end reserves', 2, 1800.0, 6.0, None),
    ('fraud features', 24, 240.0, 5.0, None),
    ('customer 360 page', 600, 3.0, 1.5, 5.0),
    ('broker report', 50, 45.0, 3.0, None),
    ('actuarial extract', 4, 900.0, 8.0, None),
    ('dashboard tiles', 5000, 0.8, 0.8, 1.0),
]
WARM_RUNS = 10
COLD_PENALTY = {'legacy': 1.5, 'new': 3.0}   # first run: caches empty, compute starting
NOISE = 0.15                                 # spread of run times (log scale)


class Rng:
    def __init__(self, seed):
        self.x = seed

    def uniform(self):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return ((self.x >> 8) + 0.5) / 2 ** 23

    def normal(self):
        """Box-Muller from two uniforms, so results do not depend on the random module's implementation."""
        return math.sqrt(-2 * math.log(self.uniform())) * math.cos(2 * math.pi * self.uniform())

    def index(self, n):
        return int(self.uniform() * n)


def runs(seed=21):
    """{(query, platform): [cold, warm1..warmN]} simulated seconds."""
    r, out = Rng(seed), {}
    for name, _, legacy, speedup, _ in QUERIES:
        for platform, median in (('legacy', legacy), ('new', legacy / speedup)):
            times = [median * math.exp(NOISE * r.normal()) for _ in range(WARM_RUNS + 1)]
            times[0] *= COLD_PENALTY[platform]
            out[(name, platform)] = times
    return out


def pct(values, p):
    """Percentile with linear interpolation between closest ranks."""
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def summary(t):
    """Per query and platform: cold run, warm p50 and p95 (warm runs only)."""
    return {key: (times[0], pct(times[1:], 50), pct(times[1:], 95)) for key, times in t.items()}


def weighted_hours(t, platform, stat=50):
    """Daily hours of work: warm median per query times runs per day."""
    return sum(freq * pct(t[(name, platform)][1:], stat) for name, freq, *_ in QUERIES) / 3600


def mean_of_speedups(t):
    return sum(pct(t[(q[0], 'legacy')][1:], 50) / pct(t[(q[0], 'new')][1:], 50) for q in QUERIES) / len(QUERIES)


def bootstrap(t, n=1000, seed=99):
    """95% interval for the workload-weighted speed-up, resampling warm runs per query."""
    r, ratios = Rng(seed), []
    for _ in range(n):
        tot = {'legacy': 0.0, 'new': 0.0}
        for name, freq, *_ in QUERIES:
            for platform in tot:
                warm = t[(name, platform)][1:]
                sample = [warm[r.index(len(warm))] for _ in warm]
                tot[platform] += freq * pct(sample, 50)
        ratios.append(tot['legacy'] / tot['new'])
    return pct(ratios, 2.5), pct(ratios, 97.5)


def sla_failures(t):
    """Interactive queries whose warm p95 on the new platform exceeds the SLA."""
    return [(name, pct(t[(name, 'new')][1:], 95), sla) for name, _, _, _, sla in QUERIES
            if sla is not None and pct(t[(name, 'new')][1:], 95) > sla]
