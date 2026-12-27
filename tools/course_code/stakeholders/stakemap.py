"""Stakeholder mapping and alignment for a data platform programme. Standard library only.

A register of stakeholders (power, interest, support, concerns) and their requirements (value, effort, must-have)
is turned into a power-interest grid, an engagement plan, and a comparison of two release plans: one chosen by
technical appeal and one aligned to stakeholder value and must-haves.
"""
STAKEHOLDERS = {
    # name: (role, power 1-5, interest 1-5, support -2..2, main concern)
    'CFO': ('Chief Financial Officer', 5, 2, 0, 'cost'),
    'CRO': ('Chief Risk Officer', 5, 4, -1, 'regulatory risk'),
    'Head of Trading Analytics': ('Business owner', 4, 5, 1, 'speed of insight'),
    'CISO': ('Security', 4, 3, -1, 'data exposure'),
    'Data Engineering Lead': ('Delivery', 3, 5, 2, 'maintainability'),
    'Finance Reporting Manager': ('Consumer', 2, 5, 0, 'report accuracy'),
    'Procurement': ('Vendor contracts', 2, 1, 0, 'contract terms'),
    'Branch Analysts': ('End users', 1, 4, 0, 'ease of use'),
}

REQUIREMENTS = [
    # id, owner, business value 1-10, effort points, must-have, technical appeal 1-10
    ('R1', 'CRO', 9, 8, True, 3, 'Lineage from source to regulatory report'),
    ('R2', 'CISO', 8, 5, True, 2, 'Column masking for customer identifiers'),
    ('R3', 'Head of Trading Analytics', 9, 8, True, 6, 'Intraday positions table, 15-minute freshness'),
    ('R4', 'CFO', 7, 3, True, 2, 'Monthly cost report by domain'),
    ('R5', 'Finance Reporting Manager', 6, 5, False, 3, 'Reconciliation checks for the ledger feed'),
    ('R6', 'Data Engineering Lead', 5, 8, False, 10, 'Migrate orchestration to a new engine'),
    ('R6a', 'Data Engineering Lead', 3, 3, False, 8, 'Pilot the new engine on new pipelines only (split of R6)'),
    ('R7', 'Data Engineering Lead', 4, 6, False, 9, 'Streaming rewrite of the batch ingestion'),
    ('R8', 'Branch Analysts', 5, 4, False, 4, 'Self-service dashboard templates'),
    ('R9', 'Head of Trading Analytics', 6, 5, False, 8, 'Feature store for pricing models'),
]
SPLITS = {'R6a': 'R6'}     # a smaller first phase of a larger requirement; ship one or the other
CAPACITY = 32          # effort points in the release


def quadrant(power, interest):
    if power >= 3:
        return 'manage closely' if interest >= 3 else 'keep satisfied'
    return 'keep informed' if interest >= 3 else 'monitor'


CADENCE = {'manage closely': 'fortnightly 1:1 and steering', 'keep satisfied': 'monthly summary on their concern',
           'keep informed': 'fortnightly update and demos', 'monitor': 'quarterly note'}


def grid():
    return {name: quadrant(p, i) for name, (_, p, i, _, _) in STAKEHOLDERS.items()}


def plan_by(key, capacity=CAPACITY, musts_first=False):
    reqs = list(REQUIREMENTS)
    if musts_first:
        reqs.sort(key=lambda r: (not r[4], -STAKEHOLDERS[r[1]][1], -r[2] / r[3]))
    else:
        reqs.sort(key=key)
    chosen, used = [], 0
    for r in reqs:
        ids = {c[0] for c in chosen}
        if SPLITS.get(r[0]) in ids or any(SPLITS.get(c) == r[0] for c in ids):
            continue
        if used + r[3] <= capacity:
            chosen.append(r)
            used += r[3]
    return chosen, used


def projected_support(chosen):
    """+1 if every must-have and at least half the stakeholder's requirements ship; -1 if a must-have is missing or nothing ships."""
    ids = {r[0] for r in chosen}
    out = {}
    for name, (_, _, _, support, _) in STAKEHOLDERS.items():
        mine = [r for r in REQUIREMENTS if r[1] == name]
        if not mine:
            out[name] = support
            continue
        musts_ok = all(r[0] in ids for r in mine if r[4])
        shipped = sum(r[0] in ids for r in mine)
        delta = -1 if not musts_ok or shipped == 0 else (1 if shipped * 2 >= len(mine) else 0)
        out[name] = max(-2, min(2, support + delta))
    return out


def approval(support):
    """Steering approves when weighted support of high-power stakeholders is positive and none of them is at -2."""
    high = {n: s for n, s in support.items() if STAKEHOLDERS[n][1] >= 4}
    weighted = sum(STAKEHOLDERS[n][1] * s for n, s in high.items())
    blocked = [n for n, s in high.items() if s <= -2]
    return weighted > 0 and not blocked, weighted, blocked


def framing(name):
    concern = STAKEHOLDERS[name][4]
    lines = {'cost': 'cost per report and the monthly run rate, with the savings plan',
             'regulatory risk': 'lineage coverage of regulatory reports and audit evidence',
             'speed of insight': 'freshness of positions data and time to a new metric',
             'data exposure': 'which columns are masked, who can see what, and access reviews',
             'maintainability': 'fewer bespoke jobs and clear ownership',
             'report accuracy': 'reconciliation results and incident counts',
             'contract terms': 'licence and contract timelines',
             'ease of use': 'ready-made templates and training'}
    return lines[concern]
