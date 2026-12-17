"""Quality scorecards, error budgets and burn-rate alerts for Larkspur Bank's data products.

Eight datasets run every hour for 28 days (672 runs each). A run is 'good' when it is on time and its checks
pass: that is the service level indicator (SLI). Each dataset has an SLO target by tier. The scorecard shows
the SLI, the error budget left, a weighted quality score, and the trend against the week before. Two alerting
schemes are compared on the same history: alert on every bad run, or alert on error-budget burn rate over a
short and a long window. A single company-wide average hides the tier-1 dataset that is failing.
All data is generated.
"""
import random

DATASETS = {      # name -> (owner, tier, SLO target)
    'gold.daily_totals': ('data-platform', 1, 0.99),
    'reg_report': ('reg-reporting', 1, 0.99),
    'silver.txn_fx': ('data-platform', 1, 0.99),
    'silver.cards': ('cards-team', 2, 0.98),
    'gold.customer_360': ('crm-data', 2, 0.98),
    'ml.fraud_features': ('fraud-ml', 2, 0.98),
    'finance_dashboard': ('finance-analytics', 3, 0.95),
    'marketing_extract': ('marketing-data', 3, 0.95),
}
HOURS = 28 * 24
WEIGHTS = {'completeness': 0.3, 'validity': 0.3, 'timeliness': 0.2, 'reconciliation': 0.2}


def simulate(seed=10):
    """runs[name] = list of dicts per hour: good flag and dimension scores."""
    rng = random.Random(seed)
    runs = {}
    for name in DATASETS:
        rs = []
        for h in range(HOURS):
            day = h // 24
            bad_p = 0.004
            if name == 'marketing_extract':
                bad_p = 0.045                                   # noisy but within its looser SLO
            if name == 'gold.daily_totals' and 21 * 24 + 6 <= h < 21 * 24 + 20:
                bad_p = 1.0                                     # reconciliation fails for 14 hours on day 22
            if name == 'gold.customer_360' and day >= 14:
                bad_p = 0.035                                   # slow degradation after a source change
            good = rng.random() >= bad_p
            rs.append({'good': good,
                       'completeness': 1.0 if good else rng.uniform(0.95, 0.99),
                       'validity': (0.97 if name == 'gold.customer_360' else 0.999) if good else rng.uniform(0.9, 0.98),
                       'timeliness': 1.0 if good else 0.0 if rng.random() < 0.5 else 1.0,
                       'reconciliation': 1.0 if good else 0.0 if rng.random() < 0.5 else 1.0})
        runs[name] = rs
    return runs


def sli(rs):
    return sum(r['good'] for r in rs) / len(rs)


def budget_left(rs, target):
    allowed = (1 - target) * len(rs)
    used = sum(not r['good'] for r in rs)
    return 1 - used / allowed


def quality(rs):
    return sum(w * sum(r[d] for r in rs) / len(rs) for d, w in WEIGHTS.items())


def status(sli_v, target, left):
    return 'RED' if sli_v < target else 'AMBER' if left < 0.5 else 'GREEN'


def scorecard(runs, until=HOURS):
    rows = []
    for name, (owner, tier, target) in DATASETS.items():
        rs = runs[name][:until]
        this_week, last_week = rs[-168:], rs[-336:-168]
        s = sli(rs)
        left = budget_left(rs, target)
        rows.append({'dataset': name, 'owner': owner, 'tier': tier, 'target': target, 'sli': s,
                     'budget_left': left, 'quality': quality(rs),
                     'trend': sli(this_week) - sli(last_week), 'status': status(s, target, left)})
    return sorted(rows, key=lambda r: (r['tier'], r['sli']))


def burn(rs, end, window, target):
    w = rs[max(0, end - window):end]
    return (sum(not r['good'] for r in w) / len(w)) / (1 - target)


def alerts_naive(runs):
    return [(name, h) for name, rs in runs.items() for h, r in enumerate(rs) if not r['good']]


def alerts_burn(runs, fast=(12, 14.4), slow=(168, 2.0)):
    """Page when the short window burns fast; open a ticket when the long window burns steadily.
    One alert per dataset per kind until the condition clears."""
    out = []
    for name, rs in runs.items():
        target = DATASETS[name][2]
        active = {'page': False, 'ticket': False}
        for h in range(24, len(rs) + 1):
            conds = {'page': h >= fast[0] and burn(rs, h, fast[0], target) >= fast[1],      # full windows only
                     'ticket': h >= slow[0] and burn(rs, h, slow[0], target) >= slow[1]}
            for kind, on in conds.items():
                if on and not active[kind]:
                    out.append((name, h - 1, kind))
                active[kind] = on
    return out


def overall(rows):
    return sum(r['sli'] for r in rows) / len(rows)
