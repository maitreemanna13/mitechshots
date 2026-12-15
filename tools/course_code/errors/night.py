"""One night's failures. fails = how many attempts fail before success (99 means it never succeeds)."""
from handling import ConfigError, DataError

EVENTS = [  # minute after 02:00, dataset, error raised, fails
    (0, 'policies', TimeoutError('warehouse timeout'), 1),
    (1, 'claims', TimeoutError('warehouse timeout'), 2),
    (1, 'payments', TimeoutError('warehouse timeout'), 1),
    (2, 'quotes', TimeoutError('warehouse timeout'), 3),
    (3, 'brokers', TimeoutError('warehouse timeout'), 99),
    (12, 'claims_history', DataError('required column status missing'), 99),
    (20, 'commissions', ConfigError('credential reference vault:fin/missing not found'), 99),
    (41, 'agents', KeyError('region'), 99),
    (44, 'regions', TimeoutError('warehouse timeout'), 2),
]


def task_for(exc, fails):
    def task(attempt):
        if attempt <= fails:
            raise exc
    return task
