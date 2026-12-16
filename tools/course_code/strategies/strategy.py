"""Choosing a migration strategy per workload (the 7 Rs), and comparing paths over time against a deadline.

The rules and every cost are illustrative assumptions for Calder Mutual. The point is the method: explicit rules
with reasons, then a cumulative cost comparison that includes deadlines and double work.
"""

WORKLOADS = [
    # name, used, business value (1-5), code complexity (1-5), SaaS fits, must stay on-premises, needs change soon
    {'name': 'claims warehouse', 'used': True, 'value': 5, 'complexity': 4, 'saas': False, 'onprem': False, 'change': True},
    {'name': 'policy data mart', 'used': True, 'value': 4, 'complexity': 2, 'saas': False, 'onprem': False, 'change': False},
    {'name': 'finance reconciliation', 'used': True, 'value': 4, 'complexity': 5, 'saas': False, 'onprem': False, 'change': False},
    {'name': 'marketing campaign tool', 'used': True, 'value': 2, 'complexity': 3, 'saas': True, 'onprem': False, 'change': False},
    {'name': 'legacy fraud rules', 'used': False, 'value': 1, 'complexity': 4, 'saas': False, 'onprem': False, 'change': False},
    {'name': 'mainframe policy feed', 'used': True, 'value': 4, 'complexity': 3, 'saas': False, 'onprem': True, 'change': False},
    {'name': 'reporting VMs', 'used': True, 'value': 3, 'complexity': 1, 'saas': False, 'onprem': False, 'change': False},
    {'name': 'data science sandbox', 'used': True, 'value': 3, 'complexity': 2, 'saas': False, 'onprem': False, 'change': True},
]


def choose(w):
    """Returns (strategy, reason). Order matters: the first rule that applies wins."""
    if not w['used']:
        return 'retire', 'not used: do not migrate'
    if w['onprem']:
        return 'retain', 'must stay on-premises for now (dependency or regulation)'
    if w['saas'] and w['value'] <= 3:
        return 'repurchase', 'a SaaS product covers it and it is not differentiating'
    if w['change'] and w['value'] >= 4:
        return 'refactor', 'high value and changing: worth redesigning for the target platform'
    if w['complexity'] >= 4:
        return 'rehost', 'complex and stable: move as-is first, modernise later if it pays'
    if w['complexity'] <= 1:
        return 'rehost', 'simple servers: lift and shift (or relocate if virtualised)'
    return 'replatform', 'moderate complexity: move to managed services with limited changes'


PLANS = {  # path: list of phases (months, monthly run cost in USD k during phase, one-off cost USD k at phase start)
    'refactor directly': [(15, 120, 900), (120, 55, 0)],
    'rehost, then refactor': [(6, 120, 150), (14, 95, 900), (120, 55, 0)],
    'rehost only': [(6, 120, 150), (120, 95, 0)],
}
DC_EXIT_MONTH = 12          # data centre contract ends after month 12
DC_PENALTY_PER_MONTH = 60   # USD k for every month still on-premises after that


def on_prem_months(path):
    """Months still running on-premises: the first phase of every path is the migration itself."""
    return PLANS[path][0][0]


def cumulative(path, horizon=36, exit_month=None):
    """Monthly cumulative cost in USD k, including one-off costs and the data-centre penalty."""
    exit_month = DC_EXIT_MONTH if exit_month is None else exit_month
    total, month, out = 0.0, 0, []
    for months, run, one_off in PLANS[path]:
        total += one_off
        for _ in range(months):
            if month >= horizon:
                break
            month += 1
            total += run
            if month > exit_month and month <= on_prem_months(path):
                total += DC_PENALTY_PER_MONTH
            out.append(total)
    return out[:horizon]


def breakeven(a, b, horizon=36):
    """First month from which path a stays cheaper than path b, cumulatively, or None."""
    ca, cb = cumulative(a, horizon), cumulative(b, horizon)
    for m, (x, y) in enumerate(zip(ca, cb), start=1):
        if x < y and all(p <= q for p, q in zip(ca[m - 1:], cb[m - 1:])):
            return m
    return None
