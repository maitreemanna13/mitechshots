"""Cost and resource governance for Kestrel Freight's data platform (fictional company, generated usage).

Standard library only. Costs are in illustrative "units" per node-hour, not real prices: the point is the method
(tagging, showback, forecasting, policy, waste), which works the same with any price list.
"""
import random
from collections import defaultdict

RATE = {'jobs': 1.0, 'all_purpose': 2.2, 'sql': 1.6}          # illustrative units per node-hour
DAYS, TODAY = 30, 12                                              # a 30-day month, we are at the end of day 12

CLUSTERS = [
    # name, compute type, team tag, nodes, hours a day, average CPU %, auto-termination minutes, scheduled jobs on it
    ('shipments-daily', 'jobs', 'ops-analytics', 6, 3.0, 71, None, False),
    ('carrier-rates', 'jobs', 'billing-data', 4, 1.5, 64, None, False),
    ('billing-adhoc', 'all_purpose', 'billing-data', 8, 10.0, 18, 0, False),
    ('ops-notebooks', 'all_purpose', 'ops-analytics', 4, 6.0, 42, 60, False),
    ('nightly-legacy', 'all_purpose', None, 6, 4.0, 66, 120, True),
    ('bi-warehouse', 'sql', 'network-planning', 4, 12.0, 55, 10, False),
    ('ml-sandbox', 'all_purpose', None, 10, 2.0, 12, 0, False),
]
BUDGET = {'ops-analytics': 3400, 'billing-data': 6000, 'network-planning': 3200}


def usage(seed=5):
    """Daily cost records for days 1..TODAY; hours wobble +-20% around each cluster's typical day."""
    rng = random.Random(seed)
    rows = []
    for day in range(1, TODAY + 1):
        for name, kind, team, nodes, hours, cpu, _, _ in CLUSTERS:
            h = round(hours * rng.uniform(0.8, 1.2), 2)
            rows.append({'day': day, 'cluster': name, 'kind': kind, 'team': team,
                         'node_hours': round(nodes * h, 2), 'cost': round(nodes * h * RATE[kind], 2)})
    return rows


# ---------- 1. tag compliance ----------
def tag_compliance(rows):
    total = sum(r['cost'] for r in rows)
    untagged = defaultdict(float)
    for r in rows:
        if not r['team']:
            untagged[r['cluster']] += r['cost']
    return round(1 - sum(untagged.values()) / total, 3), {k: round(v, 1) for k, v in sorted(untagged.items())}


# ---------- 2. showback with shared-cost allocation ----------
def showback(rows):
    direct = defaultdict(float)
    for r in rows:
        if r['team']:
            direct[r['team']] += r['cost']
    shared = sum(r['cost'] for r in rows if not r['team'])
    total_direct = sum(direct.values())
    return {t: (round(c, 1), round(shared * c / total_direct, 1), round(c + shared * c / total_direct, 1))
            for t, c in sorted(direct.items())}


# ---------- 3. budget forecast ----------
def forecast(rows, budgets=BUDGET):
    sb = showback(rows)
    out = {}
    for team, (_, _, so_far) in sb.items():
        projected = so_far / TODAY * DAYS
        out[team] = (round(so_far, 1), round(projected, 1), budgets[team], 'OVER' if projected > budgets[team] else
                     'warn' if projected > 0.9 * budgets[team] else 'ok')
    return out


# ---------- 4. compute policy ----------
POLICY = {'max_nodes': 8, 'auto_termination_max': 60, 'required_tag': 'team'}


def policy_violations(clusters=CLUSTERS, policy=POLICY):
    found = []
    for name, kind, team, nodes, _, _, auto, _ in clusters:
        if not team:
            found.append((name, 'missing team tag'))
        if nodes > policy['max_nodes']:
            found.append((name, '%d nodes > %d' % (nodes, policy['max_nodes'])))
        if kind == 'all_purpose' and (not auto or auto > policy['auto_termination_max']):
            found.append((name, 'auto-termination %s' % ('off' if not auto else '%d min' % auto)))
    return found


# ---------- 5. waste finder ----------
def waste(rows, target_cpu=60):
    month = defaultdict(float)
    for r in rows:
        month[r['cluster']] += r['cost'] / TODAY * DAYS
    ideas = []
    for name, kind, team, nodes, hours, cpu, auto, scheduled in CLUSTERS:
        cost = month[name]
        if scheduled and kind == 'all_purpose':
            saving = cost * (1 - RATE['jobs'] / RATE['all_purpose'])
            ideas.append((name, 'move scheduled work to job compute', round(saving, 1)))
        elif cpu < 30:
            right = max(1, round(nodes * cpu / target_cpu))
            ideas.append((name, 'rightsize %d -> %d nodes (avg CPU %d%%)' % (nodes, right, cpu),
                          round(cost * (1 - right / nodes), 1)))
        if kind == 'all_purpose' and not auto:
            ideas.append((name, 'turn on auto-termination', None))
    return ideas


def monthly_total(rows):
    return round(sum(r['cost'] for r in rows) / TODAY * DAYS, 1)
