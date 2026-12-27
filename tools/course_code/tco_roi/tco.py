"""Estimation, five-year TCO and ROI for a Hadoop-to-lakehouse migration. Standard library only.

Figures are illustrative, in thousands of currency units. Estimation uses three-point estimates with a seeded
Monte Carlo and risk events; TCO compares staying on premises with migrating; ROI uses NPV, payback and a
one-at-a-time sensitivity (tornado).
"""
import random

# work package: (optimistic, most likely, pessimistic) in person-weeks
PACKAGES = {
    'landing zone and security': (6, 8, 14),
    'ingestion re-platform (120 feeds)': (30, 40, 70),
    'transformations (300 jobs)': (45, 60, 110),
    'reports and BI repointing': (15, 20, 35),
    'data validation and reconciliation': (12, 16, 30),
    'cut-over and decommission': (6, 8, 16),
}
RISKS = [   # (name, probability, extra person-weeks)
    ('undocumented feeds found', 0.5, 20),
    ('source schema quality worse than sampled', 0.35, 25),
    ('key engineer leaves', 0.2, 15),
]
WEEK_COST = 4.0          # thousand per person-week, blended


def pert_mean(o, m, p):
    return (o + 4 * m + p) / 6


def simulate(trials=5000, seed=12, with_risks=True):
    rnd = random.Random(seed)
    totals = []
    for _ in range(trials):
        weeks = sum(rnd.triangular(o, p, m) for o, m, p in PACKAGES.values())
        if with_risks:
            weeks += sum(extra for _, prob, extra in RISKS if rnd.random() < prob)
        totals.append(weeks)
    totals.sort()
    return totals


def percentile(sorted_xs, q):
    return sorted_xs[min(len(sorted_xs) - 1, int(q * len(sorted_xs)))]


# five-year TCO inputs, thousands per year unless noted
BASE = {
    'onprem_hw_refresh': 1400,        # one-off in year 2 if staying
    'onprem_run': 900,                # power, support, licences per year
    'onprem_people': 8 * 120,         # 8 platform FTE
    'cloud_run_y1': 650,              # compute and storage in year 1 at today's volume
    'volume_growth': 0.25,            # yearly data growth
    'cloud_efficiency': 0.10,         # yearly saving from tuning, committed use and tiering
    'cloud_people': 4 * 120,          # 4 platform FTE after migration
    'migration_weeks': None,          # filled from the estimate
    'dual_run_months': 6,
    'analyst_hours_saved': 12_000,    # per year after go-live
    'analyst_hour_value': 0.06,       # thousand per hour
    'discount_rate': 0.08,
}


def onprem_costs(b):
    out = []
    for year in range(1, 6):
        run = b['onprem_run'] * (1 + b['volume_growth'] * 0.5) ** (year - 1)    # on-prem grows by adding nodes
        out.append(run + b['onprem_people'] + (b['onprem_hw_refresh'] if year == 2 else 0))
    return out


def cloud_costs(b):
    out = []
    migration = b['migration_weeks'] * WEEK_COST
    for year in range(1, 6):
        run = b['cloud_run_y1'] * ((1 + b['volume_growth']) * (1 - b['cloud_efficiency'])) ** (year - 1)
        cost = run + b['cloud_people']
        if year == 1:
            cost += migration + (b['onprem_run'] + b['onprem_people']) * b['dual_run_months'] / 12
        out.append(cost)
    return out


def benefits(b):
    return [0 if year == 1 else b['analyst_hours_saved'] * b['analyst_hour_value'] for year in range(1, 6)]


def npv(flows, rate):
    return sum(f / (1 + rate) ** year for year, f in enumerate(flows, 1))


def business_case(b):
    stay, move, gain = onprem_costs(b), cloud_costs(b), benefits(b)
    net = [s - m + g for s, m, g in zip(stay, move, gain)]          # yearly saving from moving
    cum, payback = 0.0, None
    for year, n in enumerate(net, 1):
        before = cum
        cum += n
        if payback is None and cum >= 0 and n > 0:
            payback = year - 1 + (-before / n if before < 0 else 0)
    invest = b['migration_weeks'] * WEEK_COST + (b['onprem_run'] + b['onprem_people']) * b['dual_run_months'] / 12
    return {'stay': stay, 'move': move, 'benefit': gain, 'net': net, 'npv': npv(net, b['discount_rate']),
            'payback_years': payback, 'roi': sum(net) / max(invest, 1), 'invest': invest}


def tornado(b, swing=0.2, keys=('cloud_run_y1', 'volume_growth', 'cloud_efficiency', 'migration_weeks',
                                'analyst_hours_saved', 'onprem_hw_refresh', 'cloud_people', 'dual_run_months')):
    base = business_case(b)['npv']
    rows = []
    for k in keys:
        lo, hi = dict(b), dict(b)
        lo[k], hi[k] = b[k] * (1 - swing), b[k] * (1 + swing)
        a, c = business_case(lo)['npv'], business_case(hi)['npv']
        rows.append((abs(c - a), k, a - base, c - base))
    return sorted(rows, reverse=True)


def break_even(b, key, lo, hi, hard_only=True, steps=60):
    """Value of `key` at which NPV is zero (bisection); hard_only drops the soft analyst benefit."""
    def f(x):
        c = dict(b, **{key: x})
        if hard_only:
            c['analyst_hours_saved'] = 0
        return business_case(c)['npv']
    a, z = lo, hi
    for _ in range(steps):
        mid = (a + z) / 2
        if (f(a) > 0) == (f(mid) > 0):
            a = mid
        else:
            z = mid
    return (a + z) / 2
