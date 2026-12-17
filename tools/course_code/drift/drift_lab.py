"""Lab: check an hourly card feed against its contract for schema drift, data drift and freshness."""
from datetime import timedelta

import drift as D


def main():
    baseline, morning, promo, release, arrivals = D.feed()
    c = D.CONTRACT
    print(f'Contract {c["name"]} v{c["version"]} (owner {c["owner"]}): {len(c["fields"])} fields')

    print('\n1. Schema drift by batch')
    for name, rows in [('morning (normal)', morning), ('promotion', promo), ('producer release', release)]:
        found = D.schema_drift(c, rows, baseline)
        verdict = 'STOP' if any(s == 'breaking' for s, *_ in found) else 'LOAD'
        print(f'   {name:<18} {verdict}  {len(found)} finding(s)')
        for sev, f, msg in found:
            print(f'      {sev:<9} {f:<13} {msg}')

    print('\n2. Data drift against yesterday (PSI; <0.10 stable, 0.10-0.25 moderate, >0.25 major)')
    for name, rows, amt in [('morning (normal)', morning, lambda r: float(r['amount'])),
                            ('promotion', promo, lambda r: float(r['amount'])),
                            ('producer release', release, lambda r: r['amount'])]:
        d = D.data_drift(baseline, rows, amt)
        print(f'   {name:<18} ' + '  '.join(f'{k} {v:.3f} ({D.band(v)})' for k, v in d.items()))
    fixed = D.data_drift(baseline, release, lambda r: r['amount'] / 100)
    print(f'   release, pence/100  amount {fixed["amount"]:.3f} ({D.band(fixed["amount"])})')
    mob = lambda rows: sum(r['channel'] == 'mobile' for r in rows) / len(rows)
    print(f'   mobile share: yesterday {mob(baseline):.1%}, promotion {mob(promo):.1%} -> real change, not a defect')

    print('\n3. Freshness at 12:30')
    now = D.DAY + timedelta(hours=12, minutes=30)
    print(f'   files arrived: {len(arrivals)}, last at {max(a for a, _ in arrivals):%H:%M}')
    for issue in D.freshness(arrivals, now):
        print('   ' + issue)
    print(f'   at 11:00: {D.freshness(arrivals, D.DAY + timedelta(hours=11)) or "no issues"}')


if __name__ == '__main__':
    main()
