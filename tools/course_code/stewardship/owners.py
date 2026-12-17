"""Data ownership and stewardship: check an ownership register and rebalance stewards.

A register records, for each dataset, its domain, criticality, owner, steward and deputy. Checks find datasets
with no owner, owners or stewards who have left (from an HR feed), missing deputies, more than one accountable
owner, and stewards whose weighted load is too high. Then orphaned work is reassigned within the domain.
All names and figures are illustrative.
"""
WEIGHT = {'critical': 3, 'high': 2, 'standard': 1}
MAX_LOAD = 12            # weighted datasets one steward can look after part-time

PEOPLE = {               # person: (domain, still employed)
    'amara': ('retail', True), 'ben': ('retail', True), 'chen': ('retail', False),
    'dana': ('corporate', True), 'eli': ('corporate', True),
    'farah': ('markets', True), 'goran': ('markets', True),
    'hana': ('risk', True), 'ivo': ('risk', False), 'jo': ('risk', True),
}

REGISTER = [
    # dataset, domain, criticality, owners (accountable), steward, deputy
    ('customer_master', 'retail', 'critical', ['amara'], 'ben', 'amara'),
    ('accounts', 'retail', 'critical', ['amara'], 'ben', None),
    ('cards', 'retail', 'high', ['amara'], 'chen', None),
    ('mortgages', 'retail', 'critical', ['amara'], 'ben', 'chen'),
    ('savings', 'retail', 'high', [], 'ben', None),
    ('branch_visits', 'retail', 'standard', ['amara'], 'ben', None),
    ('digital_events', 'retail', 'standard', ['amara'], 'chen', None),
    ('complaints', 'retail', 'high', ['amara'], 'ben', None),
    ('corp_clients', 'corporate', 'critical', ['dana'], 'eli', 'dana'),
    ('loans', 'corporate', 'critical', ['dana', 'farah'], 'eli', None),
    ('trade_finance', 'corporate', 'high', ['dana'], 'eli', 'dana'),
    ('trades', 'markets', 'critical', ['farah'], 'goran', 'farah'),
    ('positions', 'markets', 'critical', ['farah'], 'goran', None),
    ('prices', 'markets', 'high', ['farah'], 'goran', 'farah'),
    ('credit_risk', 'risk', 'critical', ['ivo'], 'jo', 'hana'),
    ('market_risk', 'risk', 'critical', ['hana'], 'ivo', None),
    ('liquidity', 'risk', 'critical', [], 'jo', None),
    ('stress_tests', 'risk', 'high', ['hana'], 'jo', None),
]


def employed(p):
    return p is not None and PEOPLE.get(p, (None, False))[1]


def findings(register=REGISTER):
    """Return a list of (severity, dataset, issue). Severity 1 is the most serious."""
    out = []
    for name, domain, crit, owners, steward, deputy in register:
        live_owners = [o for o in owners if employed(o)]
        if not owners:
            out.append((1, name, 'no accountable owner'))
        elif len(owners) > 1:
            out.append((2, name, f'{len(owners)} accountable owners: {", ".join(owners)}'))
        if owners and not live_owners:
            out.append((1, name, f'owner has left: {", ".join(owners)}'))
        if not employed(steward):
            out.append((1 if crit == 'critical' else 2, name, f'steward has left: {steward}'))
        if crit == 'critical' and not employed(deputy):
            out.append((2, name, 'critical dataset without a working deputy'))
        for o in live_owners:
            if PEOPLE[o][0] != domain:
                out.append((3, name, f'owner {o} is outside the {domain} domain'))
    return sorted(out)


def loads(register=REGISTER):
    """Weighted steward load for employed stewards."""
    load = {p: 0 for p, (_, live) in PEOPLE.items() if live}
    for _, _, crit, _, steward, _ in register:
        if employed(steward):
            load[steward] += WEIGHT[crit]
    return load


def rebalance(register=REGISTER, max_load=MAX_LOAD):
    """Reassign work within each domain, never to the dataset's owner (separation of duties).

    Pass 1: datasets whose steward has left, heaviest first. Pass 2: overloaded stewards give away their lightest
    datasets until they are within the limit. Each goes to the least-loaded employed person in the domain who has
    room. Returns (new register, moves); a move to None means nobody has room and the owner must escalate."""
    reg = [list(r) for r in register]
    load = loads(register)
    moves = []

    def give(r, from_live):
        name, domain, crit, owners, steward, _ = r
        w = WEIGHT[crit]
        options = sorted((load[p], p) for p, (d, live) in PEOPLE.items()
                         if live and d == domain and p not in owners and p != steward and load[p] + w <= max_load)
        if not options:
            moves.append((name, steward, None))
            return False
        new = options[0][1]
        if from_live:
            load[steward] -= w
        load[new] += w
        r[4] = new
        moves.append((name, steward, new))
        return True

    for r in sorted(reg, key=lambda r: -WEIGHT[r[2]]):
        if not employed(r[4]):
            give(r, False)
    for p in sorted(load, key=lambda p: -load[p]):
        for r in sorted((r for r in reg if r[4] == p), key=lambda r: WEIGHT[r[2]]):
            if load[p] <= max_load:
                break
            give(r, True)
    return [tuple(r) for r in reg], moves
