"""Risk register, maturity assessment and technical debt for a data platform. Standard library only.

All items are fictional. Scores use 1-5 scales; hours and costs are illustrative.
"""
RISKS = {   # id: (description, likelihood 1-5, impact 1-5, owner)
    'R1': ('Single engineer knows the CDC pipeline', 4, 4, 'platform lead'),
    'R2': ('No tested restore of the lakehouse catalogue', 3, 5, 'platform lead'),
    'R3': ('PII copied to analyst sandboxes', 3, 5, 'data protection officer'),
    'R4': ('Orchestrator version out of support in 6 months', 5, 3, 'platform lead'),
    'R5': ('Regulatory report depends on a spreadsheet step', 4, 4, 'finance data owner'),
    'R6': ('Cloud cost overrun from unbounded queries', 3, 3, 'FinOps lead'),
    'R7': ('Upstream CRM migration changes customer keys', 2, 4, 'customer data owner'),
    'R8': ('Streaming lag at month end', 2, 2, 'platform lead'),
}

MITIGATIONS = [   # (risk, action, cost in thousands, new likelihood, new impact)
    ('R1', 'Pair a second engineer and write runbooks', 15, 2, 4),
    ('R2', 'Quarterly restore test with automation', 20, 1, 5),
    ('R3', 'Masked sandbox copies and access review', 35, 1, 5),
    ('R4', 'Upgrade orchestrator', 60, 1, 3),
    ('R5', 'Replace spreadsheet step with a tested pipeline', 45, 1, 4),
    ('R6', 'Query limits and cost alerts', 10, 1, 3),
    ('R7', 'Key mapping table and contract with CRM team', 25, 2, 2),
    ('R8', 'Autoscale consumers at month end', 15, 1, 2),
]


def score(likelihood, impact):
    return likelihood * impact


def band(s):
    return 'high' if s >= 15 else 'medium' if s >= 8 else 'low'


def register():
    return {rid: score(l, i) for rid, (_, l, i, _) in RISKS.items()}


def plan_mitigations(budget):
    """Greedy by risk reduction per thousand until the budget is spent."""
    reductions = []
    for rid, action, cost, nl, ni in MITIGATIONS:
        _, l, i, _ = RISKS[rid]
        reductions.append(((score(l, i) - score(nl, ni)) / cost, rid, action, cost, score(l, i), score(nl, ni)))
    chosen, spent = [], 0
    for ratio, rid, action, cost, before, after in sorted(reductions, reverse=True):
        if spent + cost <= budget:
            chosen.append((rid, action, cost, before, after))
            spent += cost
    residual = register()
    for rid, _, _, _, after in chosen:
        residual[rid] = after
    return chosen, spent, residual


# maturity: capability -> (self-assessed, evidence-based, target, importance 1-3)
MATURITY = {
    'data governance': (3, 2, 4, 3),
    'data quality': (3, 2, 4, 3),
    'metadata and lineage': (2, 1, 3, 2),
    'security and privacy': (4, 3, 4, 3),
    'architecture and standards': (3, 3, 4, 2),
    'platform operations': (4, 3, 4, 2),
    'data literacy': (2, 2, 3, 1),
}
EVIDENCE = {   # what a level requires, used by assessors
    1: 'ad hoc, depends on individuals',
    2: 'repeatable in some teams, documented in places',
    3: 'defined standard used by most teams, measured',
    4: 'managed with metrics and owners, exceptions tracked',
    5: 'optimised continuously, automated controls',
}


def maturity_gaps():
    rows = []
    for cap, (self_s, ev, target, imp) in MATURITY.items():
        rows.append(((target - ev) * imp, cap, self_s, ev, target))
    return sorted(rows, reverse=True)


# technical debt: item -> (interest in hours lost per month, principal in hours to fix)
DEBT = {
    'hand-written SQL copies of the same transform': (40, 120),
    'no tests on finance marts': (35, 80),
    'manual backfills via notebooks': (30, 60),
    'legacy orchestrator DAG sprawl': (25, 300),
    'undocumented CDC configuration': (12, 30),
    'hard-coded credentials in old jobs': (8, 40),
    'mixed date formats in bronze': (10, 90),
    'unused tables and views': (5, 25),
}


def simulate_debt(order, months=12, capacity=60):
    """Each month `capacity` hours go to paying principal in the given order; return hours lost to interest."""
    remaining = {k: p for k, (_, p) in DEBT.items()}
    lost, fixed_at = 0.0, {}
    for month in range(1, months + 1):
        lost += sum(DEBT[k][0] for k, p in remaining.items() if p > 0)
        budget = capacity
        for k in order:
            if remaining[k] > 0 and budget > 0:
                pay = min(budget, remaining[k])
                remaining[k] -= pay
                budget -= pay
                if remaining[k] == 0:
                    fixed_at[k] = month
    return lost, fixed_at


def orders():
    return {
        'no debt work': [],
        'biggest first': sorted(DEBT, key=lambda k: -DEBT[k][1]),
        'loudest complaint first': ['legacy orchestrator DAG sprawl', 'mixed date formats in bronze', 'hard-coded credentials in old jobs',
                                    'no tests on finance marts', 'hand-written SQL copies of the same transform', 'manual backfills via notebooks',
                                    'undocumented CDC configuration', 'unused tables and views'],
        'interest per hour first': sorted(DEBT, key=lambda k: -DEBT[k][0] / DEBT[k][1]),
    }
