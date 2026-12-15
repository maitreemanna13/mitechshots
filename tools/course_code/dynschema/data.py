"""Raw files and the metadata that describes them."""
CLAIMS_HEADER = ['claim_ref', 'amount_pence', 'status', 'loss_date']
CLAIMS = [(' C-101 ', '125000', 'open', '2026-03-02'), ('C-102', '9950', 'closed', '2025-11-30'),
          ('C-103 ', '40000', 'Open', '2026-01-15'), ('C-104', '0', 'rejected', '2026-02-01')]
BROKERS_HEADER = ['broker_code', 'broker_name', 'commission_bp']
BROKERS = [('B7 ', ' Harbour Cover ', '1250'), ('B9', 'Northgate', '875')]

MAPPINGS = {
    'claims': [
        {'target': 'claim_id', 'source': ['claim_ref'], 'func': 'trim', 'type': 'text'},
        {'target': 'amount', 'source': ['amount_pence'], 'func': 'pence_to_pounds', 'type': 'decimal'},
        {'target': 'status', 'source': ['status'], 'func': 'upper', 'type': 'text'},
        {'target': 'loss_year', 'source': ['loss_date'], 'func': 'year', 'type': 'integer'},
    ],
    'brokers': [
        {'target': 'broker_id', 'source': ['broker_code'], 'func': 'trim', 'type': 'text'},
        {'target': 'name', 'source': ['broker_name'], 'func': 'trim', 'type': 'text'},
        {'target': 'commission_pct', 'source': ['commission_bp'], 'func': 'bp_to_percent', 'type': 'decimal'},
    ],
}

REGISTERED = {'claim_ref': {'type': 'text', 'nullable': False}, 'amount_pence': {'type': 'integer', 'nullable': False},
              'status': {'type': 'text', 'nullable': False}, 'loss_date': {'type': 'date', 'nullable': True}}

H = CLAIMS_HEADER
DAYS = [
    ('day 1: as registered', H, [('C-201', '5000', 'open', '2026-04-01')]),
    ('day 2: new column channel', H + ['channel'], [('C-202', '7000', 'open', '2026-04-02', 'web')]),
    ('day 3: loss_date dropped', H[:3], [('C-203', '3000', 'open')]),
    ('day 4: status dropped', [H[0], H[1], H[3]], [('C-204', '2500', '2026-04-04')]),
    ('day 5: amount has decimals', H, [('C-205', '12.50', 'open', '2026-04-05')]),
]
