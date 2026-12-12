"""Architecture contracts, and the six levels of conformance described in the TOGAF Standard."""

CONTRACTS = {  # project -> agreed features, exceptions {feature: last day it is valid}
    'liquidity': ({'owner', 'rerun safe', 'totals reconcile', 'retention', 'lineage'}, {}),
    'credit': ({'owner', 'rerun safe', 'totals reconcile', 'retention', 'lineage'}, {'totals reconcile': 30, 'lineage': 90}),
    'campaign': ({'owner', 'rerun safe', 'retention'}, {}),
}


def level(agreed, built):
    """agreed: set of features; built: {feature: done as agreed?}"""
    common, extra, open_ = agreed & set(built), set(built) - agreed, agreed - set(built)
    if not common:
        return 'irrelevant'
    if not all(built[f] for f in common):
        return 'non-conformant'
    if extra and open_:
        return 'consistent'
    if open_:
        return 'compliant'
    return 'conformant' if extra else 'fully conformant'


def open_points(project, built, day):
    """[(feature, what is wrong, status)] with the exceptions that apply on this day."""
    agreed, exceptions = CONTRACTS[project]
    out = []
    for f in sorted(agreed):
        if built.get(f) is True:
            continue
        problem = 'not built' if f not in built else 'built differently'
        until = exceptions.get(f)
        out.append((f, problem, 'open' if until is None else f'excepted until day {until}' if day <= until else f'exception ended on day {until}'))
    return out


def may_go_live(project, built, day):
    return all(status.startswith('excepted') for _, _, status in open_points(project, built, day))
