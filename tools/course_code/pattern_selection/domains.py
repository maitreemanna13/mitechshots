"""Meridale Group's 50 business domains, described by the facts that drive architecture choices. Fictional data."""

NAMES = ['orders', 'payments', 'returns', 'loyalty', 'stock', 'pricing', 'promotions', 'suppliers', 'purchasing', 'logistics',
         'stores', 'staff-rota', 'payroll', 'ledger', 'tax', 'web-shop', 'app', 'marketing', 'crm', 'customer-service',
         'fraud', 'credit', 'insurance', 'property', 'energy', 'fleet', 'warehouse', 'quality', 'recalls', 'food-safety',
         'assortment', 'space-planning', 'forecasting', 'replenishment', 'gift-cards', 'marketplace', 'delivery', 'click-collect', 'reviews', 'search',
         'recruitment', 'learning', 'health-safety', 'legal', 'audit', 'treasury', 'investor-relations', 'sustainability', 'it-assets', 'security']

SKILLS = ['none', 'some', 'strong']

# What each domain says it needs. Everything else says 'day'.
CLAIMS_SECONDS = {'payments', 'fraud', 'stock', 'web-shop', 'app', 'delivery', 'marketing', 'pricing', 'search', 'promotions'}
CLAIMS_HOUR = {'orders', 'returns', 'loyalty', 'logistics', 'stores', 'crm', 'customer-service', 'warehouse', 'replenishment',
               'click-collect', 'gift-cards', 'marketplace', 'reviews', 'credit', 'insurance', 'security'}
# What the fastest reader of those ten really needs, found by asking the readers.
READERS_NEED = {'payments': 'seconds', 'fraud': 'seconds', 'stock': 'seconds', 'web-shop': 'hour', 'delivery': 'hour',
                'pricing': 'hour', 'search': 'hour', 'app': 'day', 'marketing': 'day', 'promotions': 'day'}
# How many other domains read each domain's data (from access logs). Others have 0 to 3.
READERS = {'orders': 12, 'stock': 11, 'crm': 10, 'payments': 9, 'pricing': 9, 'ledger': 8, 'suppliers': 7, 'stores': 7,
           'web-shop': 6, 'loyalty': 6, 'promotions': 5, 'returns': 5, 'logistics': 4, 'forecasting': 4, 'assortment': 4}
REGULATED = {'payments', 'payroll', 'ledger', 'tax', 'credit', 'insurance', 'audit', 'treasury', 'fraud', 'legal'}


def domains():
    out = []
    for i, name in enumerate(NAMES):
        latency = 'seconds' if name in CLAIMS_SECONDS else 'hour' if name in CLAIMS_HOUR else 'day'
        out.append(dict(
            name=name,
            latency=latency,
            readers_need=READERS_NEED.get(name, latency),
            skills=SKILLS[(i * 5) % 9 // 3],
            readers=READERS.get(name, (i * 7) % 4),
            partners=i % 9 == 0,                               # shares data outside the company
            regulated=name in REGULATED,
            owner=None if i % 8 == 5 else f'{name} lead',
        ))
    return out
