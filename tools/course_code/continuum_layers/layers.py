"""The Enterprise Continuum as layered pipeline standards: from generic to specific. A layer may add or tighten a rule, never loosen it.
Northmoor Bank is fictional."""

TIGHTER = {  # rule -> is the new value at least as strict as the old one?
    'max_retries': lambda new, old: new <= old,
    'freshness_hours': lambda new, old: new <= old,
    'retention_years': lambda new, old: new >= old,
    'table_format': lambda new, old: set(new) <= set(old),
    'checks': lambda new, old: set(new) >= set(old),
}
LAYERS = [  # (layer, rules it sets)
    ('foundation', {'max_retries': 5, 'checks': ['rerun gives the same result']}),
    ('common systems', {'table_format': ['delta', 'iceberg'], 'checks': ['rerun gives the same result', 'schema is declared']}),
    ('industry', {'retention_years': 7, 'checks': ['rerun gives the same result', 'schema is declared', 'totals reconcile']}),
    ('organisation', {'retention_years': 10, 'table_format': ['delta'], 'freshness_hours': 24}),
]


def resolve(layers):
    """({rule: (value, layer that set it)}, [refused settings])"""
    out, refused = {}, []
    for layer, rules in layers:
        for rule, value in rules.items():
            if rule in out and not TIGHTER[rule](value, out[rule][0]):
                refused.append((layer, rule, value, *out[rule]))
            else:
                out[rule] = (value, layer)
    return out, refused


def check(pipeline, rules):
    """What a real pipeline still has to change."""
    problems = []
    for rule, (value, layer) in rules.items():
        if rule not in pipeline:
            problems.append(f'{rule}: not stated (required by {layer})')
        elif not TIGHTER[rule](pipeline[rule], value):
            problems.append(f'{rule}: {pipeline[rule]}, but {layer} asks for {value}')
    return problems
