"""A nightly lakehouse job: task dependencies, retries, Run if conditions, a repair run, and expectations.

    python ops_lab.py
"""
from ops import ExpectationFailed, apply_expectations, run_job

TASKS = [  # (name, dependencies, Run if, max retries)
    ('ingest_bronze', [], 'All succeeded', 2),
    ('build_silver', ['ingest_bronze'], 'All succeeded', 2),
    ('gold_sales', ['build_silver'], 'All succeeded', 0),
    ('gold_stock', ['build_silver'], 'All succeeded', 0),
    ('publish_dashboards', ['gold_sales', 'gold_stock'], 'All succeeded', 0),
    ('alert_on_call', ['gold_sales', 'gold_stock'], 'At least one failed', 0),
    ('write_run_log', ['gold_sales', 'gold_stock'], 'All done', 0),
]

ORDERS = [
    {'id': 1, 'amount': 20.0, 'country': 'GB'},
    {'id': 2, 'amount': -5.0, 'country': 'GB'},
    {'id': None, 'amount': 12.0, 'country': 'FR'},
    {'id': 4, 'amount': 8.0, 'country': None},
]


def main():
    print('== 1. Nightly run: build_silver fails once (transient), gold_stock fails (bad code) ==')
    first = run_job(TASKS, lambda t, n: not ((t == 'build_silver' and n == 1) or t == 'gold_stock'))
    for name, _, run_if, _ in TASKS:
        att = first[1].get(name)
        print(f'{name:20s} {run_if:22s} {first[0][name]:16s} attempts {att if att else "-"}')

    print('\n== 2. Fix gold_stock, then repair the run ==')
    repaired = run_job(TASKS, lambda t, n: True, previous=first[0])
    for name, *_ in TASKS:
        n = repaired[1].get(name)
        ran = 'kept from the first run' if n is None else ('ran again' if n else 'condition checked again')
        print(f'{name:20s} {repaired[0][name]:16s} {ran}')

    print('\n== 3. Expectations on build_silver ==')
    rules = [('valid_id', lambda r: r['id'] is not None, 'drop'),
             ('positive_amount', lambda r: r['amount'] > 0, 'warn'),
             ('has_country', lambda r: r['country'] is not None, 'warn')]
    rows, metrics = apply_expectations(ORDERS, rules)
    print(f'written {len(rows)} of {len(ORDERS)} rows: ids {[r["id"] for r in rows]}')
    print(f'failing records per expectation: {metrics}')
    try:
        apply_expectations(ORDERS, [('positive_amount', lambda r: r['amount'] > 0, 'fail')])
    except ExpectationFailed as exc:
        print(f'with positive_amount set to fail: update stopped - {exc}')


if __name__ == '__main__':
    main()
