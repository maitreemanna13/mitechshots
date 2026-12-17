"""Case study: one version of the truth for "active customers" at a global bank.

Three units report active customers from the same people with different definitions, a stale snapshot and no
shared customer key. A bridge explains, step by step, how the board's summed number becomes the agreed one:
fresh data, one definition, then de-duplication across units with the master crosswalk. A roadmap then orders
the governance work by dependency. All people and figures are generated.
"""
import random
from datetime import date, timedelta

TODAY = date(2026, 12, 17)
UNITS = ['retail', 'corporate', 'wealth']
SNAPSHOT_LAG = {'retail': 9, 'corporate': 0, 'wealth': 0}    # retail reads a nine-day-old table


def generate(people=3000, seed=21):
    """Accounts per unit: (unit, unit customer key, person, open, last transaction, previous transaction)."""
    rng = random.Random(seed)
    accounts = []
    for p in range(people):
        units = [u for u, share in [('retail', 0.8), ('corporate', 0.15), ('wealth', 0.12)] if rng.random() < share]
        for u in units or ['retail']:
            open_ = rng.random() < 0.9
            last = None if rng.random() < 0.12 else TODAY - timedelta(days=int(rng.expovariate(1 / 70)))
            prev = None if last is None or rng.random() < 0.2 else last - timedelta(days=1 + int(rng.expovariate(1 / 40)))
            accounts.append((u, f'{u[0].upper()}{p:05d}', p, open_, last, prev))
    return accounts


DEFINITIONS = {   # how each unit counts today
    'retail': ('transaction in the last 90 days', lambda a, asof: a[4] is not None and (asof - a[4]).days <= 90),
    'corporate': ('any open account', lambda a, asof: a[3]),
    'wealth': ('transaction in the last 180 days', lambda a, asof: a[4] is not None and (asof - a[4]).days <= 180),
}
AGREED = ('open account and a transaction in the last 90 days',
          lambda a, asof: a[3] and a[4] is not None and (asof - a[4]).days <= 90)


def as_of(a, asof):
    """The account as a snapshot taken on asof saw it: the latest transaction on or before that date."""
    if a[4] is not None and a[4] > asof:
        a = a[:4] + (a[5] if a[5] is not None and a[5] <= asof else None,) + a[5:]
    return a


def unit_count(accounts, unit, rule, lag=0):
    """Distinct unit customer keys meeting the rule in a snapshot lag days old, judged on that day."""
    asof = TODAY - timedelta(days=lag)
    return len({a[1] for a in accounts if a[0] == unit and rule(as_of(a, asof), asof)})


def bridge(accounts):
    steps = []
    reported = {u: unit_count(accounts, u, DEFINITIONS[u][1], SNAPSHOT_LAG[u]) for u in UNITS}
    total = sum(reported.values())
    steps.append(('board pack: sum of unit numbers', total))
    fresh = {u: unit_count(accounts, u, DEFINITIONS[u][1]) for u in UNITS}
    steps.append(('use current data (retail snapshot was 9 days old)', sum(fresh.values()) - total))
    agreed = {u: unit_count(accounts, u, AGREED[1]) for u in UNITS}
    for u in UNITS:
        steps.append((f'apply agreed definition in {u}', agreed[u] - fresh[u]))
    people = len({a[2] for a in accounts if AGREED[1](a, TODAY)})
    steps.append(('count each person once across units (master crosswalk)', people - sum(agreed.values())))
    return reported, fresh, agreed, steps, people


ROADMAP = [   # work item, quarter it can start after, depends on, outcome measure
    ('council agrees the definition', [], 'one approved glossary term'),
    ('CDE: active_customer with owner and threshold', ['council agrees the definition'], 'owner named, threshold set'),
    ('freshness SLA and alerts on customer snapshots', [], 'no stale input'),
    ('customer MDM crosswalk across units', [], 'duplicates measured, false-merge rate below target'),
    ('metric in the semantic layer, one implementation', ['CDE: active_customer with owner and threshold', 'customer MDM crosswalk across units'], 'one SQL definition'),
    ('column lineage from sources to the board pack', ['metric in the semantic layer, one implementation'], 'end-to-end trace'),
    ('reconciliation bridge in every board pack', ['metric in the semantic layer, one implementation', 'freshness SLA and alerts on customer snapshots'], 'differences explained'),
    ('retire unit-level definitions', ['reconciliation bridge in every board pack', 'column lineage from sources to the board pack'], 'one number'),
]


def schedule():
    """Earliest quarter for each item: one quarter per item, after all its dependencies."""
    q = {}
    for name, deps, _ in ROADMAP:
        q[name] = 1 + max((q[d] for d in deps), default=0)
    return q
