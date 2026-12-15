"""Bounded contexts at Meridale: the same words mean different things in sales, billing and support. Fictional data."""

TODAY = 400          # day number

# One row per person, with the facts each context cares about.
CUSTOMERS = [
    # id,    last_order_day, open_account, balance_pence, last_ticket_day
    ('P01', 390, True, 0, None),
    ('P02', 350, True, 1200, 395),
    ('P03', 200, True, 0, None),
    ('P04', None, True, 5000, 380),
    ('P05', 320, False, 0, 100),
    ('P06', 399, False, 0, None),
    ('P07', None, True, 0, None),
    ('P08', 150, True, 300, 60),
    ('P09', 330, False, 0, 398),
    ('P10', None, False, 0, None),
]


def active(context):
    """Each context's own, correct definition of an active customer."""
    rules = {
        'sales':   lambda c: c[1] is not None and TODAY - c[1] <= 90,
        'billing': lambda c: c[2] and (c[3] > 0 or c[1] is not None and TODAY - c[1] <= 365),
        'support': lambda c: c[4] is not None and TODAY - c[4] <= 30,
    }
    return sorted(c[0] for c in CUSTOMERS if rules[context](c))


GLOSSARY = {
    'sales':   {'customer', 'order', 'basket', 'promotion', 'channel'},
    'billing': {'account', 'invoice', 'balance', 'dunning', 'payment'},
    'support': {'ticket', 'case', 'agent', 'resolution', 'contact'},
}


def contexts_in(columns):
    """Which contexts' words does a table use? More than one usually means unclear ownership."""
    found = {}
    for col in columns:
        for ctx, words in GLOSSARY.items():
            if any(w in col for w in words):
                found.setdefault(ctx, []).append(col)
    return found


LEGACY_STATUS = {'1': 'prospect', '2': 'customer', '3': 'lapsed'}
LEGACY_TYPE = {'B1': 'person', 'B2': 'business'}


def translate(record):
    """Anti-corruption layer: legacy CRM codes become the sales context's own language, or are refused."""
    fields = dict(part.split('=') for part in record.split(';'))
    status, kind = LEGACY_STATUS.get(fields['ST']), LEGACY_TYPE.get(fields['CUSTTYP'])
    if status is None or kind is None:
        raise ValueError(f'unknown code in {record}')
    return {'customer_id': 'P' + fields['ID'].zfill(2), 'status': status, 'kind': kind}


# Upstream -> downstream, and how the downstream protects itself.
CONTEXT_MAP = [
    ('billing', 'sales', 'anti-corruption layer'),
    ('billing', 'support', 'conformist'),
    ('billing', 'finance reporting', 'conformist'),
    ('legacy crm', 'sales', 'anti-corruption layer'),
    ('sales', 'support', 'published language'),
]


def change_impact(upstream, context_map):
    """Where must code change when an upstream context changes its model?"""
    places = []
    for up, down, kind in context_map:
        if up == upstream:
            places.append(f'{down}: ' + ('only its translation layer' if kind == 'anti-corruption layer' else 'its own model and everything built on it'))
    return places
