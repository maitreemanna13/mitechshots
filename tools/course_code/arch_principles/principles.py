"""Architecture principles as checks over pipeline manifests, with exceptions that expire. Larkfield Parcels is fictional."""
from datetime import date

PIPELINES = {
    'scans_to_silver': dict(owner='Operations', key=['scan_id'], load='upsert', raw_kept=True, personal=[], masked=[],
                            reads=['landing.scans'], writes='silver.scans', template='standard-ingest@2'),
    'customers_to_silver': dict(owner='Sales', key=['customer_id'], load='upsert', raw_kept=True, personal=['email', 'phone'],
                                masked=['email'], reads=['landing.customers'], writes='silver.customers',
                                template='standard-ingest@2'),
    'claims_to_silver': dict(owner='Finance', key=['claim_id'], load='append', raw_kept=True, personal=[], masked=[],
                             reads=['landing.claims'], writes='silver.claims', template='standard-ingest@1'),
    'penalty_report': dict(owner='Finance', key=['parcel_id'], load='replace', raw_kept=False, personal=[], masked=[],
                           reads=['landing.scans', 'silver.claims'], writes='gold.penalties', template=None),
    'depot_dashboard': dict(owner=None, key=['depot', 'day'], load='replace', raw_kept=False, personal=[], masked=[],
                            reads=['silver.scans'], writes='gold.depot_day', template=None),
}

# id -> (statement, the check that shows it is followed). A check returns a problem, or None.
PRINCIPLES = {
    'P1': ('Every dataset has one accountable owner',
           lambda p: None if p['owner'] else 'no owner'),
    'P2': ('A rerun never changes the result',
           lambda p: 'append load' if p['load'] == 'append' else None),
    'P3': ('Raw input is kept so that anything can be rebuilt',
           lambda p: 'reads landing but keeps no raw copy' if any(r.startswith('landing.') for r in p['reads'])
           and not p['raw_kept'] else None),
    'P4': ('Personal data is masked by default',
           lambda p: 'unmasked: ' + ', '.join(m) if (m := [c for c in p['personal'] if c not in p['masked']]) else None),
    'P5': ('Consumers read governed layers, never landing',
           lambda p: 'gold reads landing' if p['writes'].startswith('gold.')
           and any(r.startswith('landing.') for r in p['reads']) else None),
}
EXCEPTIONS = [  # (pipeline, principle, reason, agreed until)
    ('claims_to_silver', 'P2', 'claims app sends each claim once; move to upsert with template v2', date(2026, 9, 30)),
    ('customers_to_silver', 'P4', 'call centre needs phone numbers until the dialler changes', date(2027, 3, 31)),
]


def review(today, pipelines=PIPELINES, exceptions=EXCEPTIONS):
    """[(pipeline, principle, problem, verdict)] where verdict is 'violation', 'exception until ...' or 'exception EXPIRED'."""
    until = {(p, r): d for p, r, _, d in exceptions}
    out = []
    for name, p in pipelines.items():
        for rid, (_, check) in PRINCIPLES.items():
            problem = check(p)
            if problem:
                end = until.get((name, rid))
                verdict = 'violation' if end is None else f'exception until {end}' if today <= end else 'exception EXPIRED'
                out.append((name, rid, problem, verdict))
    return out


def unused_exceptions(today, pipelines=PIPELINES, exceptions=EXCEPTIONS):
    """Exceptions for problems that no longer exist: close them."""
    found = {(n, r) for n, r, *_ in review(today, pipelines, exceptions)}
    return [(p, r) for p, r, *_ in exceptions if (p, r) not in found]


def template_use(current='standard-ingest@2', pipelines=PIPELINES):
    ingest = {n: p for n, p in pipelines.items() if p['writes'].startswith('silver.')}
    return {n: 'current' if p['template'] == current else f"behind ({p['template'] or 'none'})" for n, p in ingest.items()}
