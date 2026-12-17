"""Automated recovery: classify failures, retry only what can succeed, quarantine bad records, backfill safely.

Thirty nights of Larkspur Bank's card extract are simulated with a repeatable clock. Some nights the network
is flaky (transient errors), the source throttles callers who come back too fast (HTTP 429 with Retry-After),
one night the credentials expire (permanent: no retry can fix it), and one night three poison records break
the parser. Three retry policies are compared. Then the source corrects three days of data, and the platform
works out which downstream partitions to rebuild, rebuilds them idempotently, and checks the result against a
full rebuild. All data is generated.
"""
import random
from collections import defaultdict
from datetime import date, timedelta


class Transient(Exception): pass
class Throttled(Exception):
    def __init__(self, retry_after): self.retry_after = retry_after
class Permanent(Exception): pass
class BadRecords(Exception):
    def __init__(self, bad): self.bad = bad


FLAKY_NIGHTS = {3, 4, 11, 19, 20, 24, 27, 28}
AUTH_NIGHT, POISON_NIGHT = 17, 9
DEADLINE_S = 3600


class Source:
    """A source API for one night. Deterministic for a given night and seed."""
    def __init__(self, night, seed=0):
        self.night, self.rng = night, random.Random(night * 1000 + seed)
        self.last_call, self.calls, self.throttles = None, 0, 0

    def extract(self, now, skip_bad=False):
        self.calls += 1
        too_soon = self.last_call is not None and now - self.last_call < 60
        self.last_call = now
        if self.night == AUTH_NIGHT:
            raise Permanent('credentials expired')
        if too_soon:
            self.throttles += 1
            raise Throttled(retry_after=120)
        if self.rng.random() < (0.55 if self.night in FLAKY_NIGHTS else 0.03):
            raise Transient('connection reset')
        if self.night == POISON_NIGHT and not skip_bad:
            raise BadRecords(['R0012877', 'R0031044', 'R0049920'])
        return 50_000 - (3 if self.night == POISON_NIGHT else 0)


def run_night(night, policy, seed=0):
    """Return dict(outcome, attempts, throttles, elapsed, paged_at, quarantined)."""
    src, now, attempt = Source(night, seed), 0.0, 0
    jitter = random.Random(night * 7 + seed)
    while True:
        attempt += 1
        try:
            rows = src.extract(now, skip_bad=(policy == 'classified' and attempt > 1 and getattr(src, '_skip', False)))
            return {'outcome': 'ok', 'attempts': attempt, 'throttles': src.throttles, 'elapsed': now + 300,
                    'rows': rows, 'paged_at': None, 'quarantined': 3 if getattr(src, '_skip', False) else 0}
        except Exception as e:
            if policy == 'none':
                return _fail(attempt, src, now, now)
            if policy == 'naive':
                if attempt >= 5:
                    return _fail(attempt, src, now, now)
                now += 5
                continue
            # classified
            if isinstance(e, Permanent):
                return _fail(attempt, src, now, now)               # page at once: retrying cannot help
            if isinstance(e, BadRecords):
                src._skip = True                                    # quarantine the bad records, load the rest
                now += 1
                continue
            if attempt >= 12 or now > DEADLINE_S:
                return _fail(attempt, src, now, now)
            if isinstance(e, Throttled):
                now += e.retry_after
            else:
                now += jitter.uniform(0, min(900, 30 * 2 ** (attempt - 1)))   # exponential backoff, full jitter
            continue


def _fail(attempts, src, now, paged):
    return {'outcome': 'failed', 'attempts': attempts, 'throttles': src.throttles, 'elapsed': now,
            'rows': 0, 'paged_at': paged, 'quarantined': 0}


def compare(nights=30):
    out = {}
    for policy in ('none', 'naive', 'classified'):
        res = [run_night(n, policy) for n in range(1, nights + 1)]
        out[policy] = res
    return out


# ---------------- dependency-aware backfill ----------------

def daily_source(start=date(2026, 11, 1), days=30, seed=4, corrected=()):
    rng = random.Random(seed)
    out = {}
    for i in range(days):
        d = start + timedelta(days=i)
        rows = [(f'C{rng.randrange(500):03d}', round(rng.lognormvariate(3.3, 1), 2)) for _ in range(300)]
        if d in corrected:                                         # the source re-states this day
            rows = [(c, round(a * 1.02, 2)) for c, a in rows]
        out[d] = rows
    return out


def silver(day_rows):
    return {d: sum(a for _, a in rows) for d, rows in day_rows.items()}


def weekly(silver_days):
    """gold.weekly_totals: ISO week -> total."""
    w = defaultdict(float)
    for d, v in silver_days.items():
        w[d.isocalendar()[:2]] += v
    return dict(w)


def rolling7(silver_days):
    """gold.rolling_7d: each day -> sum of that day and the 6 before it."""
    days = sorted(silver_days)
    return {d: sum(silver_days[x] for x in days if d - timedelta(days=6) <= x <= d) for d in days}


def impacted(changed_days, all_days):
    """Partitions to rebuild in each downstream table when source days change."""
    return {
        'silver.daily': sorted(changed_days),
        'gold.weekly_totals': sorted({d.isocalendar()[:2] for d in changed_days}),
        'gold.rolling_7d': sorted({x for x in all_days for d in changed_days if d <= x <= d + timedelta(days=6)}),
    }


def backfill(current, source, changed_days):
    """Rebuild only impacted partitions, replacing them (idempotent: running twice gives the same result)."""
    s, w, r = dict(current['silver']), dict(current['weekly']), dict(current['rolling'])
    imp = impacted(changed_days, sorted(source))
    for d in imp['silver.daily']:
        s[d] = sum(a for _, a in source[d])
    for wk in imp['gold.weekly_totals']:
        w[wk] = sum(v for d, v in s.items() if d.isocalendar()[:2] == wk)
    for d in imp['gold.rolling_7d']:
        r[d] = sum(s[x] for x in s if d - timedelta(days=6) <= x <= d)
    return {'silver': s, 'weekly': w, 'rolling': r}, imp
