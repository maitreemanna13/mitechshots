"""Governance operating models: a DAMA-DMBOK maturity assessment and a queue model of decision rights.

Part 1 scores the eleven DMBOK knowledge areas for four business units and finds the gaps to a target.
Part 2 compares centralised, federated and hybrid operating models by where decisions queue.
All figures are illustrative assumptions.
"""
AREAS = ['governance', 'architecture', 'modelling', 'storage and operations', 'security', 'integration',
         'documents and content', 'reference and master', 'warehousing and BI', 'metadata', 'quality']
# maturity 1 (initial) to 5 (optimised), one list per unit in AREAS order
UNITS = {
    'retail':    [2, 3, 3, 4, 3, 3, 2, 2, 3, 1, 2],
    'corporate': [2, 2, 3, 4, 4, 3, 2, 3, 3, 2, 3],
    'markets':   [3, 3, 4, 4, 4, 4, 2, 2, 4, 2, 3],
    'risk':      [3, 2, 3, 3, 4, 2, 2, 2, 3, 1, 2],
}
TARGET = 3
CRITICAL = {'governance', 'metadata', 'quality', 'reference and master', 'security'}


def area_scores():
    """Mean maturity per area across units, and the lowest unit score."""
    return {a: (sum(u[i] for u in UNITS.values()) / len(UNITS), min(u[i] for u in UNITS.values()))
            for i, a in enumerate(AREAS)}


def gaps(target=TARGET):
    """Areas whose weakest unit is below target, critical areas first, then by size of gap."""
    rows = [(a, mean, low, target - low) for a, (mean, low) in area_scores().items() if low < target]
    return sorted(rows, key=lambda r: (r[0] not in CRITICAL, -r[3], r[1]))


# Part 2: decisions per month that need a governance ruling
DOMAINS = {'retail': 40, 'corporate': 25, 'markets': 35, 'risk': 30}
CROSS_DOMAIN_SHARE = 0.2      # decisions that affect more than one domain
CENTRAL_CAPACITY = 140        # decisions a central office can make per month
DOMAIN_CAPACITY = 45          # decisions a domain's own stewards can make per month
COUNCIL_CAPACITY = 40         # monthly cross-domain council in a hybrid model


def wait_days(arrivals, capacity):
    """Mean days in the queue (M/M/1: rho / (mu - lambda)), months of 30 days. Infinite if overloaded."""
    if arrivals >= capacity:
        return float('inf')
    return arrivals / (capacity * (capacity - arrivals)) * 30


def model(name):
    """Return (mean wait in days weighted by decisions, worst queue, standards-conflict risk)."""
    total = sum(DOMAINS.values())
    if name == 'centralised':
        w = wait_days(total, CENTRAL_CAPACITY)
        return w, ('central office', w), 'low'
    if name == 'federated':
        waits = {d: wait_days(n, DOMAIN_CAPACITY) for d, n in DOMAINS.items()}
        mean = sum(waits[d] * n for d, n in DOMAINS.items()) / total
        worst = max(waits.items(), key=lambda kv: kv[1])
        return mean, worst, 'high'   # cross-domain decisions are made by whichever domain gets there first
    if name == 'hybrid':
        local = {d: wait_days(n * (1 - CROSS_DOMAIN_SHARE), DOMAIN_CAPACITY) for d, n in DOMAINS.items()}
        council = wait_days(total * CROSS_DOMAIN_SHARE, COUNCIL_CAPACITY)
        mean = (sum(local[d] * n * (1 - CROSS_DOMAIN_SHARE) for d, n in DOMAINS.items())
                + council * total * CROSS_DOMAIN_SHARE) / total
        worst = max(list(local.items()) + [('council', council)], key=lambda kv: kv[1])
        return mean, worst, 'low'
    raise ValueError(name)
