"""Dataset metadata that drives both the orchestration code and the dbt project. Calder Mutual is fictional."""
GROUPS = {'nightly_core': '0 2 * * *', 'hourly_quotes': '15 * * * *'}

DATASETS = [
    dict(name='policies', group='nightly_core', depends_on=[], key='policy_id',
         columns=[('policy_id', 'trim', 'policy_ref'), ('product', 'upper', 'product_code')],
         tests={'policy_id': ['unique', 'not_null']}),
    dict(name='claims', group='nightly_core', depends_on=['policies'], key='claim_id',
         columns=[('claim_id', 'trim', 'claim_ref'), ('policy_id', 'trim', 'policy_ref'), ('status', 'upper', 'status')],
         tests={'claim_id': ['unique', 'not_null'], 'status': [('accepted_values', ['OPEN', 'CLOSED'])],
                'policy_id': [('relationships', 'policies')]}),
    dict(name='payments', group='nightly_core', depends_on=['policies'], key='payment_id',
         columns=[('payment_id', 'trim', 'payment_ref'), ('policy_id', 'trim', 'policy_ref')],
         tests={'payment_id': ['unique', 'not_null']}),
    dict(name='quotes', group='hourly_quotes', depends_on=[], key='quote_id',
         columns=[('quote_id', 'trim', 'quote_ref'), ('channel', 'upper', 'channel')],
         tests={'quote_id': ['unique', 'not_null']}),
]
