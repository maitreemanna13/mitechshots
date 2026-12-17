"""Incident management and root cause analysis for a data incident.

Larkspur Bank's finance team says the 8 December report total is wrong. The lab works the incident the way a
good on-call engineer would: classify severity, contain the damage (blast radius from lineage), list what
changed upstream between the last good run and the first bad run, bisect the candidate commits by replaying a
fixed sample, and measure the timeline (time to detect, mitigate and resolve). All data is generated.
"""
import random
from collections import deque
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

LINEAGE = {                         # asset -> upstream assets
    'bronze.cards': ['src.cards'], 'silver.cards': ['bronze.cards'],
    'silver.fx_rates': ['src.fx'], 'silver.txn_fx': ['silver.cards', 'silver.fx_rates'],
    'gold.daily_totals': ['silver.txn_fx'], 'reg_report': ['gold.daily_totals'],
    'finance_dashboard': ['gold.daily_totals'], 'ml.fraud_features': ['silver.txn_fx'],
    'silver.customers': ['src.crm'], 'gold.customer_360': ['silver.customers', 'silver.cards'],
}
ASSETS = {                          # asset -> (owner, tier)
    'reg_report': ('reg-reporting', 1), 'finance_dashboard': ('finance-analytics', 2),
    'gold.daily_totals': ('data-platform', 1), 'ml.fraud_features': ('fraud-ml', 2),
    'silver.txn_fx': ('data-platform', 1), 'gold.customer_360': ('crm-data', 3),
}
LAST_GOOD = datetime(2026, 12, 7, 2, 0)
FIRST_BAD = datetime(2026, 12, 8, 2, 0)
CHANGES = [
    (datetime(2026, 12, 6, 15, 10), 'silver.txn_fx', 'deploy', 'refactor: rename columns'),
    (datetime(2026, 12, 7, 9, 30), 'gold.customer_360', 'deploy', 'add loyalty tier'),
    (datetime(2026, 12, 7, 11, 0), 'bronze.cards', 'schema', 'additive column device'),
    (datetime(2026, 12, 7, 14, 5), 'platform', 'infra', 'runtime upgrade on shared job cluster'),
    (datetime(2026, 12, 7, 16, 40), 'silver.txn_fx', 'deploy', 'release r42: 8 commits'),
    (datetime(2026, 12, 7, 18, 20), 'finance_dashboard', 'deploy', 'new chart'),
    (datetime(2026, 12, 7, 22, 0), 'src.fx', 'data', 'provider sent rates 1 hour late (on time for 02:00 run)'),
    (datetime(2026, 12, 8, 9, 0), 'silver.txn_fx', 'deploy', 'logging only'),
]
TIMELINE = [                         # what happened, as it was recorded
    (datetime(2026, 12, 7, 16, 40), 'change', 'release r42 deployed to silver.txn_fx'),
    (datetime(2026, 12, 8, 2, 0), 'impact', 'first run with r42 writes gold.daily_totals'),
    (datetime(2026, 12, 8, 7, 0), 'impact', 'reg_report for 7 Dec submitted'),
    (datetime(2026, 12, 9, 10, 15), 'detect', 'finance analyst reports totals about 15% high'),
    (datetime(2026, 12, 9, 10, 40), 'triage', 'SEV1 declared; incident commander assigned'),
    (datetime(2026, 12, 9, 11, 30), 'mitigate', 'gold.daily_totals restored to 6 Dec version; r42 rolled back; ML team told'),
    (datetime(2026, 12, 9, 15, 20), 'cause', 'bisect finds commit c5'),
    (datetime(2026, 12, 9, 17, 5), 'resolve', 'fix deployed; 7-8 Dec backfilled and reconciled; resubmission filed'),
]


def severity(impact, urgency):
    """Impact and urgency each 1 (high) to 3 (low)."""
    return {2: 'SEV1', 3: 'SEV2', 4: 'SEV2', 5: 'SEV3'}.get(impact + urgency, 'SEV4')


def ancestors(asset):
    seen, todo = set(), deque(LINEAGE.get(asset, []))
    while todo:
        a = todo.popleft()
        if a not in seen:
            seen.add(a)
            todo.extend(LINEAGE.get(a, []))
    return seen


def descendants(asset):
    down = {}
    for a, ups in LINEAGE.items():
        for u in ups:
            down.setdefault(u, []).append(a)
    seen, todo = set(), deque(down.get(asset, []))
    while todo:
        a = todo.popleft()
        if a not in seen:
            seen.add(a)
            todo.extend(down.get(a, []))
    return seen


def candidates(first_bad_asset, changes=CHANGES, start=LAST_GOOD, end=FIRST_BAD):
    """Changes inside the window that touch the failing asset, an ancestor, or shared infrastructure."""
    scope = ancestors(first_bad_asset) | {first_bad_asset}
    out = []
    for t, asset, kind, desc in changes:
        if not (start <= t < end):
            reason = 'outside window'
        elif asset in scope or asset == 'platform':
            reason = 'CANDIDATE'
        else:
            reason = 'not upstream'
        out.append((t, asset, kind, desc, reason))
    return out


# ------------- bisecting the release by replay -------------

FX = {(date(2026, 12, 6), 'EUR'): Decimal('0.8480'), (date(2026, 12, 7), 'EUR'): Decimal('0.8473'),
      (date(2026, 12, 6), 'USD'): Decimal('0.7880'), (date(2026, 12, 7), 'USD'): Decimal('0.7871'),
      (date(2026, 12, 6), 'GBP'): Decimal('1'), (date(2026, 12, 7), 'GBP'): Decimal('1')}

COMMITS = [                          # r42, oldest first; each commit's effect on the transform
    ('c1', 'format code', {}),
    ('c2', 'add unit tests', {}),
    ('c3', 'rate lookup via broadcast join', {}),
    ('c4', 'cache rates per batch', {}),
    ('c5', 'join refunds and payments in one pass', {'refund_sign': False}),
    ('c6', 'tidy imports', {}),
    ('c7', 'add metrics', {}),
    ('c8', 'docstrings', {}),
]


def sample(seed=21, n=4000):
    rng = random.Random(seed)
    return [{'booked': date(2026, 12, 7), 'currency': rng.choices(['GBP', 'EUR', 'USD'], [75, 18, 7])[0],
             'kind': 'REFUND' if rng.random() < 0.07 else 'PAYMENT',
             'amount': Decimal(str(round(rng.lognormvariate(3.4, 1.0), 2)))} for _ in range(n)]


def transform(rows, refund_sign=True):
    total = Decimal(0)
    for r in rows:
        sign = -1 if (r['kind'] == 'REFUND' and refund_sign) else 1
        total += (sign * r['amount'] * FX[(r['booked'], r['currency'])]).quantize(Decimal('0.01'), ROUND_HALF_UP)
    return total


def config_at(i):
    cfg = {}
    for _, _, change in COMMITS[:i + 1]:
        cfg.update(change)
    return cfg


def bisect(rows, expected, tolerance=Decimal('0.01')):
    """First commit whose replay differs from the expected total. Returns (commit, replays used, log)."""
    lo, hi, log = 0, len(COMMITS) - 1, []
    while lo < hi:
        mid = (lo + hi) // 2
        got = transform(rows, **config_at(mid))
        good = abs(got - expected) <= tolerance
        log.append((COMMITS[mid][0], got, 'good' if good else 'bad'))
        if good:
            lo = mid + 1
        else:
            hi = mid
    return COMMITS[lo], len(log), log


def durations(timeline=TIMELINE):
    first = lambda kind: next(t for t, k, _ in timeline if k == kind)
    start = first('impact')
    return {'time to detect': first('detect') - start, 'time to mitigate': first('mitigate') - first('detect'),
            'time to resolve': first('resolve') - first('detect'), 'total impact window': first('mitigate') - start}
