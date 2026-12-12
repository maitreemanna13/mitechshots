"""An architecture held as data: three levels that must trace to each other, a current state read from the running
system, and a transition plan whose every step must leave a working platform. Larkfield Parcels is fictional."""
import sqlite3

# conceptual: what the business talks about. logical: entities with keys. physical: deployed tables.
CONCEPTUAL = ['Parcel', 'Scan', 'Customer', 'Claim']
LOGICAL = {  # entity -> (concept, key, attributes)
    'parcel': ('Parcel', 'parcel_id', ['customer_id', 'promised_day']),
    'scan': ('Scan', 'scan_id', ['parcel_id', 'event', 'at_utc']),
    'customer': ('Customer', 'customer_id', ['name', 'segment']),
}
PHYSICAL = {  # documented table -> logical entity it stores
    'silver_parcel': 'parcel', 'silver_scan': 'scan', 'silver_customer': 'customer',
}


def deployed():
    """The system as it really is. It has moved on since the diagram was drawn."""
    con = sqlite3.connect(':memory:')
    con.executescript("""
        CREATE TABLE silver_parcel (parcel_id TEXT, customer_id TEXT, promised_day TEXT);
        CREATE TABLE silver_scan (scan_id TEXT, parcel_id TEXT, event TEXT, at_local TEXT, depot TEXT);
        CREATE TABLE tmp_claims_export (claim_id TEXT, parcel_id TEXT, amount REAL);
        CREATE TABLE run_log (job TEXT, reads TEXT, writes TEXT, day TEXT);
        INSERT INTO run_log VALUES ('load_scans', 'scanner files', 'silver_scan', '2026-07-01'),
                                   ('load_parcels', 'booking db', 'silver_parcel', '2026-07-01'),
                                   ('claims_copy', 'claims sheet', 'tmp_claims_export', '2026-07-01'),
                                   ('penalties', 'tmp_claims_export', 'invoice file', '2026-07-01');""")
    return con


def trace_gaps():
    """Concepts with no entity, and entities with no table: the design is unfinished there."""
    has_entity = {concept for concept, _, _ in LOGICAL.values()}
    return ([c for c in CONCEPTUAL if c not in has_entity], [e for e in LOGICAL if e not in PHYSICAL.values()])


def drift(con):
    """Differences between the documented physical model and what is deployed."""
    tables = [t for t, in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name <> 'run_log' ORDER BY name")]
    out = [f'documented, not deployed: {t}' for t in PHYSICAL if t not in tables]
    for t in tables:
        if t not in PHYSICAL:
            readers = [j for j, in con.execute('SELECT DISTINCT job FROM run_log WHERE reads = ?', (t,))]
            out.append(f'deployed, not documented: {t} (read by {", ".join(readers) or "nobody"})')
            continue
        _, key, attributes = LOGICAL[PHYSICAL[t]]
        have = [r[1] for r in con.execute(f'PRAGMA table_info({t})')]
        out += [f'{t}: column {c} missing' for c in [key] + attributes if c not in have]
        out += [f'{t}: column {c} not in the logical model' for c in have if c not in [key] + attributes]
    return out


# transition planning ------------------------------------------------------------------------------------
CURRENT = {  # component -> what it reads
    'scanner files': [], 'booking db': [], 'claims sheet': [],
    'old_scans': ['scanner files'], 'old_invoices': ['old_scans', 'claims sheet'],
}
TARGET = {
    'scan stream': [], 'booking db': [], 'claims app': [],
    'silver_scan': ['scan stream'], 'silver_claim': ['claims app'], 'invoices': ['silver_scan', 'silver_claim'],
}


def apply(state, step):
    """step: {'add': {component: reads}, 'remove': [component]}"""
    new = {c: list(r) for c, r in state.items() if c not in step.get('remove', [])}
    new.update(step.get('add', {}))
    return new


def broken(state):
    """Components whose input does not exist in this state."""
    return [f'{c} reads missing {r}' for c, reads in state.items() for r in reads if r not in state]


def check_plan(steps, must_serve, current=CURRENT, target=TARGET):
    """Checks every intermediate state. must_serve: at least one of these must exist at all times."""
    state, report = current, []
    for name, step in steps:
        state = apply(state, step)
        problems = broken(state)
        if not any(c in state for c in must_serve):
            problems.append(f'nobody produces {" or ".join(must_serve)}')
        report.append((name, problems))
    leftovers = sorted(set(state) ^ set(target))
    return report, leftovers


def parallel_run(old, new, days_needed=3):
    """old, new: {day: (rows, amount in pence)}. Returns day results and whether the old side may be switched off:
    the most recent days_needed days must all match."""
    days = [(d, old[d], new.get(d), old[d] == new.get(d)) for d in sorted(old)]
    return days, len(days) >= days_needed and all(ok for *_, ok in days[-days_needed:])
