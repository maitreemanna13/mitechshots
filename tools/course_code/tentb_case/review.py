"""Design review: trace every requirement to the component that meets it, and add up the cost."""
from platform_data import OPS, REQUIREMENTS


def cost(design):
    return sum(c.get('cost', 0) for c in design.values())


def review(design):
    """Returns rows of (id, requirement, status, value, target, component)."""
    rows = []
    for rid, (text, measure, op, target) in REQUIREMENTS.items():
        if measure == 'monthly cost units':
            value, where = cost(design), 'all components'
        else:
            hits = [(name, c[measure]) for name, c in design.items() if measure in c]
            if not hits:
                rows.append((rid, text, 'MISSING', None, target, '-'))
                continue
            where, value = hits[0]
        status = 'PASS' if OPS[op](value, target) else 'FAIL'
        rows.append((rid, text, status, value, target, where))
    return rows


def summary(design):
    rows = review(design)
    return {s: sum(1 for r in rows if r[2] == s) for s in ('PASS', 'FAIL', 'MISSING')}
