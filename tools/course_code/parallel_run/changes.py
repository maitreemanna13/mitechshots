"""Requirements Management and Phase H: what does a change touch, and which kind of change is it?"""

REQUIREMENTS = {   # id -> (text, building blocks that satisfy it)
    'R1': ('liquidity report ready by 07:00', ['pl change capture', 'account model', 'liquidity pipeline']),
    'R2': ('one meaning of account status', ['account model']),
    'R3': ('each figure can be traced to its sources', ['liquidity pipeline', 'lineage store']),
    'R4': ('campaign segments refreshed weekly', ['customer model']),
}
PACKAGES = {       # id -> (building blocks it delivers, state)
    'WP1': (['pl change capture', 'account model'], 'done'),
    'WP2': (['liquidity pipeline', 'lineage store'], 'running'),
    'WP3': (['customer model'], 'planned'),
}
CHANGES = {        # id -> (text, requirements it alters, new building blocks it needs, only removes something)
    'C1': ('report ready by 06:30', ['R1'], [], False),
    'C2': ('retire the old currency workbook', [], [], True),
    'C3': ('add instant payments, refreshed every minute', ['R1', 'R3'], ['event stream'], False),
    'C4': ('refresh campaign segments daily', ['R4'], [], False),
}


def impact(change):
    """(requirements, building blocks, [(work package, state)]) touched by a change."""
    _, reqs, new, _ = CHANGES[change]
    blocks = sorted({b for r in reqs for b in REQUIREMENTS[r][1]} | set(new))
    return reqs, blocks, [(p, state) for p, (delivers, state) in PACKAGES.items() if set(delivers) & set(blocks)]


def classify(change):
    """Northmoor's simple rule for the three kinds of change that TOGAF describes in Phase H."""
    _, reqs, new, removes = CHANGES[change]
    if new:
        return 're-architecting'
    return 'simplification' if removes and not reqs else 'incremental'
