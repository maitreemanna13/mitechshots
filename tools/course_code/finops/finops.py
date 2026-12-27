"""FinOps for a data platform facing a 30% cost-reduction mandate. Standard library only.

A seeded month of platform costs (compute workloads, warehouse queries, table storage) is allocated to teams,
scanned for savings levers, and the levers are applied in sequence so that savings are not double counted.
Prices and volumes are illustrative, in currency units per month.
"""
import random

DUPLICATE_OF = {14: 3, 22: 7, 25: 11}     # three prod jobs ingest a source another team already ingests
TEAMS = ['finance', 'marketing', 'risk', 'supply-chain', 'data-platform']


def make_month(seed=21):
    rnd = random.Random(seed)
    compute = []
    for i in range(40):
        env = 'prod' if i < 26 else 'non-prod'
        cost = round(rnd.lognormvariate(8.0, 0.7))
        compute.append({'name': f'job-{i:02d}', 'team': rnd.choice(TEAMS), 'env': env, 'cost': cost,
                        'cpu': rnd.uniform(0.15, 0.85), 'idle': rnd.uniform(0.0, 0.35) if rnd.random() < 0.4 else 0.02,
                        'always_on': env == 'non-prod' and rnd.random() < 0.7,
                        'tagged': rnd.random() > 0.18, 'source': f'src-{DUPLICATE_OF.get(i, i)}'})
    queries = sorted((round(rnd.paretovariate(1.6) * 120) for _ in range(400)), reverse=True)
    tables = []
    for i in range(300):
        days = rnd.choice([3, 10, 30, 60, 120, 200, 400, 800])
        tables.append({'name': f't{i:03d}', 'tb': round(rnd.lognormvariate(1.0, 1.0), 2), 'days_since_read': days,
                       'tier': 'hot', 'owner': rnd.random() > 0.15})
    return {'compute': compute, 'queries': queries, 'tables': tables}


HOT, COLD = 23.0, 7.0            # per TB-month
COMMIT_DISCOUNT = 0.30           # one-year commitment on steady prod compute
QUERY_TUNING = 0.5               # saving on tuned top queries


def costs(m):
    compute = sum(w['cost'] for w in m['compute'])
    queries = sum(m['queries'])
    storage = sum(t['tb'] * (HOT if t['tier'] == 'hot' else COLD) for t in m['tables'] if not t.get('deleted'))
    return {'compute': compute, 'warehouse queries': queries, 'storage': storage}


def total(m):
    return sum(costs(m).values())


def allocation(m):
    out = {t: 0.0 for t in TEAMS}
    out['untagged'] = 0.0
    for w in m['compute']:
        out[w['team'] if w['tagged'] else 'untagged'] += w['cost']
    return out


# levers: each mutates a copy of the month; order matters (rightsize before committing, delete before tiering)
def lever_idle(m):
    for w in m['compute']:
        if w['idle'] > 0.05:
            w['cost'] *= 1 - w['idle']
            w['idle'] = 0.02


def lever_schedules(m):
    for w in m['compute']:
        if w['always_on']:
            w['cost'] *= 0.35            # office hours only: 58 of 168 hours
            w['always_on'] = False


def lever_delete_unused(m):
    for t in m['tables']:
        if t['days_since_read'] >= 365 and not t['owner']:
            t['deleted'] = True


def lever_tiering(m):
    for t in m['tables']:
        if t['days_since_read'] >= 90 and not t.get('deleted'):
            t['tier'] = 'cold'


def lever_rightsize(m):
    for w in m['compute']:
        if w['cpu'] < 0.35:
            w['cost'] = max(w['cost'] * 0.6, w.get('commit_floor', 0))   # committed spend is paid anyway
            w['cpu'] = min(0.85, w['cpu'] / 0.6)


def lever_duplicates(m):
    seen = set()
    for w in m['compute']:
        key = (w['source'], w['env'])
        if key in seen and w['env'] == 'prod':
            w['cost'] *= 0.1             # keep a thin consumer of the shared feed
        seen.add(key)


def lever_query_tuning(m, top=20):
    q = m['queries']
    m['queries'] = [c * (1 - QUERY_TUNING) if i < top else c for i, c in enumerate(q)]


def lever_commit(m):
    for w in m['compute']:
        if w['env'] == 'prod':
            w['commit_floor'] = w['cost'] * 0.8 * (1 - COMMIT_DISCOUNT)   # 80% of today's usage, discounted
            w['cost'] *= 1 - COMMIT_DISCOUNT * 0.8


LEVERS = [   # name, function, effort in days, risk
    ('auto-terminate idle compute', lever_idle, 5, 'low'),
    ('non-prod office-hours schedules', lever_schedules, 4, 'low'),
    ('delete unread, unowned tables', lever_delete_unused, 6, 'medium'),
    ('cold tier for tables unread 90+ days', lever_tiering, 3, 'low'),
    ('rightsize under-used clusters', lever_rightsize, 10, 'medium'),
    ('merge duplicate ingestion', lever_duplicates, 20, 'medium'),
    ('tune top 20 queries', lever_query_tuning, 15, 'low'),
    ('one-year commitment on prod compute', lever_commit, 2, 'medium'),
]


def copy_month(m):
    return {'compute': [dict(w) for w in m['compute']], 'queries': list(m['queries']), 'tables': [dict(t) for t in m['tables']]}


def standalone(m):
    """Saving of each lever applied alone to the original month (the naive view)."""
    base = total(m)
    out = []
    for name, fn, days, risk in LEVERS:
        c = copy_month(m)
        fn(c)
        out.append((name, base - total(c), days, risk))
    return out


def sequential(m, order=None):
    """Apply levers one after another; each saving is measured on what is left."""
    c = copy_month(m)
    steps, prev = [], total(c)
    for name, fn, days, risk in (order or LEVERS):
        fn(c)
        now = total(c)
        steps.append((name, prev - now, now, days, risk))
        prev = now
    return steps, c


WAVES = [
    ('wave 1, days 1-30: quick wins', ['auto-terminate idle compute', 'non-prod office-hours schedules',
                                       'cold tier for tables unread 90+ days']),
    ('wave 2, days 31-60: rightsize, then commit', ['rightsize under-used clusters', 'one-year commitment on prod compute']),
    ('wave 3, days 61-120: engineering changes', ['tune top 20 queries', 'merge duplicate ingestion',
                                                  'delete unread, unowned tables']),
]


def by_name(names):
    index = {lv[0]: lv for lv in LEVERS}
    return [index[n] for n in names]
