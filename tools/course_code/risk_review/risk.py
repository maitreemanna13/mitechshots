"""Evidence for an architecture review: what a schema change breaks, which risks matter, and which debt costs most.
Larkfield Parcels is fictional and all amounts are invented."""

CHANGES = {  # proposal -> (table, columns before, columns after); a column is name: (type, nullable)
    'add depot to scans': ('silver.scans', {'scan_id': ('text', False), 'at_utc': ('timestamp', False)},
                           {'scan_id': ('text', False), 'at_utc': ('timestamp', False), 'depot': ('text', True)}),
    'claims in pounds': ('silver.claims', {'claim_id': ('text', False), 'pence': ('int', False)},
                         {'claim_id': ('text', False), 'pounds': ('decimal', False)}),
    'allow unknown scan time': ('silver.scans', {'scan_id': ('text', False), 'at_utc': ('timestamp', False)},
                                {'scan_id': ('text', False), 'at_utc': ('timestamp', True)}),
    'widen parcel count': ('gold.depot_day', {'depot': ('text', False), 'parcels': ('int', False)},
                           {'depot': ('text', False), 'parcels': ('bigint', False)}),
}
READERS = {  # table -> {consumer: columns it uses}
    'silver.scans': {'tracking page': ['scan_id', 'at_utc'], 'penalty job': ['at_utc'], 'depot dashboard': ['scan_id']},
    'silver.claims': {'penalty job': ['pence'], 'claims report': ['claim_id', 'pence']},
    'gold.depot_day': {'depot dashboard': ['depot', 'parcels']},
}
WIDER = {('int', 'bigint'), ('int', 'decimal'), ('date', 'timestamp')}


def compare(before, after):
    """[(column, what changed, breaks readers?)], from the reader's point of view."""
    out = [(c, 'removed', True) for c in before if c not in after]
    out += [(c, 'added', False) for c in after if c not in before]
    for c in before:
        if c in after:
            (t1, n1), (t2, n2) = before[c], after[c]
            if t1 != t2:
                out.append((c, f'{t1} to {t2}', (t1, t2) not in WIDER))
            if n2 and not n1:
                out.append((c, 'may now be empty', True))
    return out


def impact(table, changes, readers=READERS):
    broken = {c for c, _, breaks in changes if breaks}
    return sorted(r for r, cols in readers.get(table, {}).items() if broken & set(cols))


def route(changes, affected):
    if not any(b for *_, b in changes):
        return 'automatic checks only'
    return 'review: notify the one reader' if len(affected) == 1 else 'architecture review' if affected else 'owner approves'


RISKS = [  # (risk, chance in a year, loss in thousands if it happens, control, yearly cost of control, chance after control)
    ('gateway outage longer than replay', 0.10, 400, 'extend replay to 7 days', 6, 0.02),
    ('wrong penalties sent to customers', 0.30, 150, 'daily reconciliation', 10, 0.05),
    ('loss of the only engineer who knows claims', 0.25, 80, 'pairing and a runbook', 8, 0.10),
    ('cloud region lost for a day', 0.01, 300, 'second active region', 120, 0.001),
]


def assess(risks=RISKS):
    """Expected yearly loss before and after the control, and whether the control is worth its price."""
    out = []
    for name, p, loss, control, cost, after in risks:
        saved = round((p - after) * loss, 1)
        out.append((name, round(p * loss, 1), round(after * loss, 1), control, cost, saved, saved > cost))
    return sorted(out, key=lambda r: -r[1])


INCIDENTS = [  # (debt item, hours lost), one row per incident over the last 6 months
    ('claims loaded by append', 6), ('claims loaded by append', 9), ('claims loaded by append', 5), ('claims loaded by append', 8),
    ('local times in silver.scans', 3), ('local times in silver.scans', 5), ('no tests on gold.penalties', 11),
]
FIX_HOURS = {'claims loaded by append': 24, 'local times in silver.scans': 60, 'no tests on gold.penalties': 16,
             'old scheduler version': 40}


def debt():
    """[(item, hours lost a month, hours to fix, months until the fix has paid for itself)], best payback first."""
    out = []
    for item, fix in FIX_HOURS.items():
        monthly = sum(h for i, h in INCIDENTS if i == item) / 6
        out.append((item, round(monthly, 1), fix, round(fix / monthly, 1) if monthly else None))
    return sorted(out, key=lambda r: (r[3] is None, r[3] or 0))
