"""Three cost questions over usage records shaped like system.billing.usage.

    python billing_lab.py

The records, SKU names and prices are invented for the exercise.
"""
from billing import by_tag, jobs_on_all_purpose, total

PRICES = {  # assumed price per DBU, for the exercise only
    'EXAMPLE_ALL_PURPOSE_COMPUTE': 0.55,
    'EXAMPLE_JOBS_COMPUTE': 0.15,
    'EXAMPLE_SQL_COMPUTE': 0.22,
}


def rec(day, sku, qty, tags=None, meta=None, rtype='ORIGINAL'):
    return {'usage_date': day, 'sku_name': sku, 'usage_quantity': qty, 'usage_unit': 'DBU',
            'custom_tags': tags or {}, 'usage_metadata': meta or {}, 'record_type': rtype}


USAGE = [
    rec('2026-03-01', 'EXAMPLE_JOBS_COMPUTE', 400, {'team': 'payments'}, {'job_id': 'j-101'}),
    rec('2026-03-01', 'EXAMPLE_ALL_PURPOSE_COMPUTE', 120, {'team': 'payments'}, {'cluster_id': 'c-dev'}),
    rec('2026-03-01', 'EXAMPLE_ALL_PURPOSE_COMPUTE', 300, {'team': 'risk'}, {'job_id': 'j-207', 'cluster_id': 'c-shared'}),
    rec('2026-03-01', 'EXAMPLE_SQL_COMPUTE', 250, {'team': 'risk'}, {'warehouse_id': 'w-bi'}),
    rec('2026-03-01', 'EXAMPLE_ALL_PURPOSE_COMPUTE', 180, {}, {'cluster_id': 'c-adhoc'}),
    rec('2026-03-02', 'EXAMPLE_JOBS_COMPUTE', 410, {'team': 'payments'}, {'job_id': 'j-101'}),
    # a correction to 2 March's j-101 usage: retract 410, restate 380
    rec('2026-03-02', 'EXAMPLE_JOBS_COMPUTE', -410, {'team': 'payments'}, {'job_id': 'j-101'}, 'RETRACTION'),
    rec('2026-03-02', 'EXAMPLE_JOBS_COMPUTE', 380, {'team': 'payments'}, {'job_id': 'j-101'}, 'RESTATEMENT'),
    rec('2026-03-02', 'EXAMPLE_ALL_PURPOSE_COMPUTE', 320, {'team': 'risk'}, {'job_id': 'j-207', 'cluster_id': 'c-shared'}),
]


def main():
    print('== 1. Total cost: add every record, including retractions and restatements ==')
    print(f'all records         : {total(USAGE, PRICES):8.2f}')
    print(f'ORIGINAL rows only  : {total(USAGE, PRICES, only_original=True):8.2f}   (misses the correction)')

    print('\n== 2. Cost by custom tag "team" ==')
    costs = by_tag(USAGE, PRICES, 'team')
    whole = sum(costs.values())
    for team, c in costs.items():
        print(f'{team:12s} {c:8.2f}  {100 * c / whole:5.1f}%')

    print('\n== 3. Scheduled jobs running on all-purpose compute ==')
    for job, c in jobs_on_all_purpose(USAGE, PRICES).items():
        dbus = sum(r['usage_quantity'] for r in USAGE if r['usage_metadata'].get('job_id') == job)
        as_jobs = dbus * PRICES['EXAMPLE_JOBS_COMPUTE']
        print(f'{job}: {dbus} DBU cost {c:.2f} on all-purpose; {as_jobs:.2f} at the jobs compute price')


if __name__ == '__main__':
    main()
