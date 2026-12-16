"""Case study: moving a 100 TB on-premises platform to AWS and Databricks, end to end.

Brings the module together: estate by domain, strategy per domain, network transfer time, dependency-ordered waves
with backfill, CDC catch-up and parallel runs, then timeline, cost and payback. Sizes in decimal TB and GB;
costs in USD thousands. Every figure is an illustrative assumption.
"""
DOMAINS = [
    # name, TB, strategy, depends on, changes per day (GB), build weeks
    ('customer', 9, 'refactor', [], 40, 6),
    ('policy', 22, 'refactor', ['customer'], 90, 8),
    ('claims', 38, 'refactor', ['policy'], 400, 12),
    ('finance', 14, 'replatform', ['claims'], 60, 6),
    ('marketing', 7, 'repurchase', ['customer'], 30, 4),
    ('cold archive', 10, 'retire to archive', [], 0, 2),
]
LINK_EFFICIENCY = 0.8          # protocol overhead and retries
BUSINESS_HOURS_SHARE = 0.5     # migration may use half the link 08:00-18:00 on weekdays
APPLY_GB_PER_DAY = 2000        # CDC apply capacity on the target
PARALLEL_RUN_WEEKS = 4
DECOMMISSION_WEEKS = 6
LEGACY_MONTHLY, NEW_MONTHLY, TEAM_MONTHLY = 120, 55, 90
EXTRA_LANE_MONTHLY = 45       # a second, smaller team working in parallel
WEEKS_PER_MONTH = 52 / 12


def usable_fraction():
    """Share of the link the migration gets over a week: full overnight and at weekends, throttled in business hours."""
    business = 5 * 10
    return (168 - business + business * BUSINESS_HOURS_SHARE) / 168


def transfer_days(tb, gbps):
    bits = tb * 8e12
    return bits / (gbps * 1e9 * LINK_EFFICIENCY * usable_fraction()) / 86400


def catch_up_days(backfill_days, change_gb):
    """Backlog built during the backfill, drained at the net apply rate."""
    if change_gb == 0:
        return 0.0
    net = APPLY_GB_PER_DAY - change_gb
    if net <= 0:
        raise ValueError('CDC cannot catch up: apply rate must exceed change rate')
    return backfill_days * change_gb / net


def waves(gbps, lanes=1):
    """Domains in dependency order; each starts when its dependencies have finished and a team lane is free.
    Returns rows with start and end weeks."""
    done, order = set(), []
    pending = list(DOMAINS)
    while pending:
        d = next(d for d in pending if all(x in done for x in d[3]))
        order.append(d)
        done.add(d[0])
        pending.remove(d)
    free, end_of, rows = [0.0] * lanes, {}, []
    for name, tb, strategy, deps, change, build in order:
        backfill = transfer_days(tb, gbps)
        catch = catch_up_days(backfill, change)
        parallel = PARALLEL_RUN_WEEKS if strategy in ('refactor', 'replatform') else 0
        lane = min(range(lanes), key=lambda i: free[i])
        start = max([free[lane]] + [end_of[x] for x in deps])
        end = start + build + (backfill + catch) / 7 + parallel
        free[lane], end_of[name] = end, end
        rows.append({'name': name, 'tb': tb, 'strategy': strategy, 'backfill_days': backfill, 'lane': lane + 1,
                     'catch_up_days': catch, 'parallel_weeks': parallel, 'start': start, 'end': end})
    return rows


def total_weeks(rows):
    return max(r['end'] for r in rows) + DECOMMISSION_WEEKS


def economics(weeks, lanes=1):
    """Extra cost of migrating (new platform and teams on top of legacy) and months to pay it back afterwards."""
    months = weeks / WEEKS_PER_MONTH
    extra = months * (NEW_MONTHLY + TEAM_MONTHLY + EXTRA_LANE_MONTHLY * (lanes - 1))
    saving = LEGACY_MONTHLY - NEW_MONTHLY
    return months, extra, saving, extra / saving
