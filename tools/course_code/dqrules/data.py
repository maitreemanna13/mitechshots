"""One day's claims batch with planted problems, and the rules for it."""
POLICIES = ['P-1', 'P-2', 'P-3', 'P-4']
CLAIMS = [  # row_id, claim_id, policy_id, amount, status
    (1, 'C-301', 'P-1', 1200.0, 'OPEN'), (2, 'C-302', 'P-2', 850.0, 'OPEN'), (3, 'C-303', 'P-3', None, 'OPEN'),
    (4, 'C-304', 'P-1', 300.0, 'CLOSED'), (5, 'C-304', 'P-4', 410.0, 'OPEN'), (6, 'C-306', 'P-2', -50.0, 'OPEN'),
    (7, 'C-307', 'P-3', 980.0, 'PENDNG'), (8, 'C-308', 'P-9', 220.0, 'OPEN'), (9, 'c308x', 'P-4', 75.0, 'CLOSED'),
    (10, 'C-310', 'P-1', 640.0, 'OPEN'), (11, 'C-311', 'P-2', 1990.0, 'REJECTED'), (12, 'C-312', 'P-3', 515.0, 'OPEN'),
]
PREVIOUS_COUNT = 40

RULES = [
    dict(dataset='claims', column='claim_id', rule='unique', severity='block'),
    dict(dataset='claims', column='claim_id', rule='pattern', params={'regex': r'C-\d{3}'}, severity='block'),
    dict(dataset='claims', column='amount', rule='not_null', severity='block'),
    dict(dataset='claims', column='amount', rule='range', params={'min': 0, 'max': 250000}, severity='block'),
    dict(dataset='claims', column='status', rule='allowed', params={'values': ['OPEN', 'CLOSED', 'REJECTED']},
         severity='warn'),
    dict(dataset='claims', column='policy_id', rule='reference', params={'table': 'policies', 'column': 'policy_id'},
         severity='block', threshold=0.10),
]
