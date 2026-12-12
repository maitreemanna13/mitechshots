"""Score business capabilities from evidence in the data catalogue, not from opinion.

Larkfield Parcels is fictional. The scoring rule is this company's own choice; write yours down before you score.
"""
import sqlite3

# capability -> (importance 1-5 agreed with the business, target level, datasets it cannot work without)
CAPABILITIES = {
    'Track parcels': (5, 4, ['silver.scans', 'silver.parcels']),
    'Settle claims': (4, 3, ['silver.claims', 'silver.parcels', 'silver.scans']),
    'Price contracts': (4, 3, ['silver.customers', 'gold.cost_per_route']),
    'Plan routes': (3, 3, ['silver.scans', 'gold.cost_per_route']),
    'Report emissions': (2, 2, ['silver.vehicle_trips']),
}
WORKSHOP = {'Track parcels': 4, 'Settle claims': 3, 'Price contracts': 3, 'Plan routes': 2, 'Report emissions': 1}

CATALOGUE = [  # dataset, owner, documented
    ('silver.scans', 'Operations', 1), ('silver.parcels', None, 1), ('silver.claims', 'Finance', 1),
    ('silver.customers', 'Sales', 1), ('gold.cost_per_route', 'Finance', 1), ('gold.depot_league_table', None, 0),
]
TESTS = [  # dataset, test, passed on the last run
    ('silver.scans', 'unique scan_id', 1), ('silver.scans', 'parcel exists', 1), ('silver.parcels', 'unique parcel', 1),
    ('silver.claims', 'unique claim_id', 1), ('silver.claims', 'amount >= 0', 1), ('silver.customers', 'unique customer', 0),
    ('gold.cost_per_route', 'adds up to ledger', 1),
]
LATE_DAYS = {'silver.scans': 1, 'silver.parcels': 0, 'silver.claims': 9, 'silver.customers': 0, 'gold.cost_per_route': 0,
             'gold.depot_league_table': 0}             # of the last 30 daily loads, how many missed their deadline
LEVELS = {0: 'absent', 1: 'exists', 2: 'owned', 3: 'tested', 4: 'reliable'}


def build():
    con = sqlite3.connect(':memory:')
    con.executescript("""CREATE TABLE datasets (name TEXT PRIMARY KEY, owner TEXT, documented INT);
                         CREATE TABLE tests (dataset TEXT, test TEXT, passed INT);
                         CREATE TABLE loads (dataset TEXT, day INT, on_time INT);""")
    con.executemany('INSERT INTO datasets VALUES (?, ?, ?)', CATALOGUE)
    con.executemany('INSERT INTO tests VALUES (?, ?, ?)', TESTS)
    con.executemany('INSERT INTO loads VALUES (?, ?, ?)',
                    [(d, day, int(day >= late)) for d, late in LATE_DAYS.items() for day in range(30)])
    return con


def dataset_levels(con, slo=0.95):
    """Levels are cumulative: a dataset with perfect loads but no owner is still level 1."""
    rows = con.execute("""SELECT d.name, d.owner IS NOT NULL AND d.documented,
        (SELECT count(*) > 0 AND min(passed) = 1 FROM tests t WHERE t.dataset = d.name),
        (SELECT avg(on_time) FROM loads l WHERE l.dataset = d.name) FROM datasets d""")
    out = {}
    for name, owned, tested, on_time in rows:
        level = 1
        for ok in (owned, tested, on_time is not None and on_time >= slo):
            if not ok:
                break
            level += 1
        out[name] = level
    return out


def capability_level(needs, levels):
    """The weakest dataset sets the level. Returns (level, the datasets that hold it there)."""
    low = min(levels.get(d, 0) for d in needs)
    return low, [d for d in needs if levels.get(d, 0) == low]


def heat_map(levels, capabilities=CAPABILITIES):
    """[(capability, importance, level, target, gap, blockers)], largest importance x gap first."""
    rows = []
    for c, (importance, target, needs) in capabilities.items():
        level, blockers = capability_level(needs, levels)
        rows.append((c, importance, level, target, max(0, target - level), blockers))
    return sorted(rows, key=lambda r: (-r[1] * r[4], r[0]))


def weighted_gap(levels, capabilities=CAPABILITIES):
    return sum(r[1] * r[4] for r in heat_map(levels, capabilities))


def plan(levels, capabilities=CAPABILITIES):
    """Greedy plan: each step raises one dataset by one level, choosing the step that closes most weighted gap.
    When no single step helps (two datasets hold a capability back), raise a blocker of the worst gap."""
    levels, steps = dict(levels), []
    while weighted_gap(levels, capabilities):
        before = weighted_gap(levels, capabilities)
        blockers = sorted({d for r in heat_map(levels, capabilities) if r[4] for d in r[5]})
        gain = {d: before - weighted_gap({**levels, d: levels.get(d, 0) + 1}, capabilities) for d in blockers}
        best = max(blockers, key=lambda d: gain[d])
        if gain[best] == 0:
            best = next(r for r in heat_map(levels, capabilities) if r[4])[5][0]
        levels[best] = levels.get(best, 0) + 1
        steps.append((best, levels[best], before - weighted_gap(levels, capabilities)))
    return steps


def unmapped(con, capabilities=CAPABILITIES):
    used = {d for _, _, needs in capabilities.values() for d in needs}
    return [n for n, in con.execute('SELECT name FROM datasets ORDER BY name') if n not in used]
