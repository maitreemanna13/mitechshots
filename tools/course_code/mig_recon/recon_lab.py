"""Module 12 lab: ten days of parallel runs, reconciled layer by layer."""
import recon as R


def main():
    old_rows = R.legacy()
    new_rows, planted = R.plant_defects(old_rows)
    old, new = R.load(old_rows), R.load(new_rows)
    print(f'1. Parallel run: {len(R.DAYS)} days, {len(old_rows):,} legacy rows, {len(new_rows):,} new rows')
    print('   planted in the new output:')
    for what, n, day in planted:
        print(f'   - {day}: {n} x {what}')

    report = R.reconcile(old, new)
    print(f'\n2. Which layer flags which day (hash layer: {R.BUCKETS} buckets per day)')
    print('   day          count  aggregate  hash  buckets  rows examined  verdict')
    for r in report:
        flag = lambda b: 'DIFF' if b else 'ok'
        print(f'   {r["day"]}  {flag(r["count"]):>5}  {flag(r["aggregate"]):>9}  {flag(r["hash"]):>4}  '
              f'{r["buckets"]:>7}  {r["examined"]:>13}  {"clean" if r["clean"] else "FAIL"}')

    print('\n3. Drill-down findings')
    for r in report:
        for k, kind, detail in r['findings']:
            print(f'   {r["day"]} claim {k:>5}: {kind:<22} {detail}')

    ready, streak = R.exit_ready(report)
    print(f'\n4. Exit criterion: 5 consecutive clean days. Clean streak now: {streak} -> '
          f'{"ready to cut over" if ready else "keep running in parallel"}')


if __name__ == '__main__':
    main()
