"""Deliverables contain artifacts, and artifacts describe building blocks. The checks find content that serves nobody."""

BLOCKS = {'history store', 'change capture', 'account model', 'liquidity pipeline', 'lineage store'}
ARTIFACTS = {  # name -> (kind, building blocks it describes)
    'application catalogue': ('catalogue', {'change capture', 'liquidity pipeline'}),
    'application and data matrix': ('matrix', {'account model', 'liquidity pipeline'}),
    'data lifecycle diagram': ('diagram', {'history store', 'account model'}),
    'network diagram 2019': ('diagram', set()),
}
DELIVERABLES = {  # name -> (who signs it, artifacts inside)
    'architecture definition': ('Architecture Board', ['application and data matrix', 'data lifecycle diagram']),
    'statement of architecture work': ('sponsor', []),
    'architecture roadmap': (None, ['application catalogue']),
}


def findings():
    used = {a for _, arts in DELIVERABLES.values() for a in arts}
    described = set().union(*(blocks for _, blocks in ARTIFACTS.values()))
    return ([f'building block without a description: {b}' for b in sorted(BLOCKS - described)]
            + [f'artifact that describes nothing: {a}' for a, (_, b) in ARTIFACTS.items() if not b]
            + [f'artifact in no deliverable: {a}' for a in ARTIFACTS if a not in used]
            + [f'deliverable nobody signs: {d}' for d, (who, _) in DELIVERABLES.items() if not who])
