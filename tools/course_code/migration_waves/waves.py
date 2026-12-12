"""Phases D and E with numbers: which services fit each workload, and what each order of work really costs.
Northmoor Bank is fictional. Levels and values are the team's judgements."""

# Phase D: what each workload needs, and what each candidate service offers (1 low, 2 medium, 3 high).
WORKLOADS = {
    'nightly finance reports': {'sql': 3, 'audit history': 3, 'minutes fresh': 1, 'open format': 2},
    'fraud signals': {'sql': 1, 'audit history': 1, 'minutes fresh': 3, 'open format': 1},
    'credit model training': {'sql': 1, 'audit history': 2, 'minutes fresh': 1, 'open format': 3},
}
SERVICES = {
    'warehouse': {'sql': 3, 'audit history': 3, 'minutes fresh': 1, 'open format': 2},
    'lakehouse tables': {'sql': 2, 'audit history': 3, 'minutes fresh': 2, 'open format': 3},
    'event stream': {'sql': 1, 'audit history': 1, 'minutes fresh': 3, 'open format': 1},
}


def fits(workload, services=SERVICES):
    """Services that meet every need, with the shortfalls of the others."""
    need = WORKLOADS[workload]
    short = {s: [n for n, level in need.items() if offer[n] < level] for s, offer in services.items()}
    return [s for s, gaps in short.items() if not gaps], {s: g for s, g in short.items() if g}


# Phase E: components on the old platform and what each one reads.
READS = {
    'uk accounts': [], 'pl accounts': [], 'treasury': [], 'crm': [],
    'accounts': ['uk accounts', 'pl accounts'], 'customers': ['crm', 'uk accounts', 'pl accounts'], 'positions': ['treasury'],
    'liquidity report': ['accounts', 'positions'], 'credit report': ['accounts', 'customers'], 'campaign report': ['customers'],
}
VALUE = {'liquidity report': 8, 'credit report': 5, 'campaign report': 2}
BY_LAYER = [['uk accounts', 'pl accounts', 'treasury', 'crm'], ['accounts', 'customers', 'positions'],
            ['liquidity report', 'credit report', 'campaign report']]
BY_OUTCOME = [['uk accounts', 'pl accounts', 'treasury', 'accounts', 'positions', 'liquidity report'],
              ['crm', 'customers', 'credit report'], ['campaign report']]
REPORTS_FIRST = [['liquidity report', 'credit report', 'campaign report'], ['accounts', 'customers', 'positions'],
                 ['uk accounts', 'pl accounts', 'treasury', 'crm']]


def bridges(moved, reads=READS):
    """Temporary feeds between platforms. One copy of a component serves all its readers on the other side."""
    return sorted({(src, 'old to new' if c in moved else 'new to old')
                   for c, inputs in reads.items() for src in inputs if (c in moved) != (src in moved)})


def complete(report, moved, reads=READS):
    """A report is finished when it and everything behind it run on the new platform."""
    return report in moved and all(complete(r, moved, reads) for r in reads[report])


def evaluate(plan):
    """[(wave, bridges to run after it, reports complete, their value)]"""
    if sorted(c for wave in plan for c in wave) != sorted(READS):
        raise ValueError('a plan must move every component exactly once')
    moved, out = set(), []
    for i, wave in enumerate(plan, 1):
        moved |= set(wave)
        done = [r for r in VALUE if complete(r, moved)]
        out.append((i, bridges(moved), done, sum(VALUE[r] for r in done)))
    return out
