"""Lab: compare retry policies over 30 nights, then backfill a source correction."""
from datetime import date

import recover as R


def main():
    print('1. Thirty nights, three retry policies')
    print(f'   flaky nights {sorted(R.FLAKY_NIGHTS)}, credentials expire night {R.AUTH_NIGHT}, poison records night {R.POISON_NIGHT}')
    print(f'   {"policy":<11} {"ok":>3} {"failed":>6} {"attempts":>8} {"429s":>5} {"pages":>5} {"quarantined":>11}')
    res = R.compare()
    for policy, rs in res.items():
        ok = sum(r['outcome'] == 'ok' for r in rs)
        print(f'   {policy:<11} {ok:>3} {30 - ok:>6} {sum(r["attempts"] for r in rs):>8} '
              f'{sum(r["throttles"] for r in rs):>5} {sum(r["paged_at"] is not None for r in rs):>5} '
              f'{sum(r["quarantined"] for r in rs):>11}')
    print('\n   night-by-night for the classified policy (non-trivial nights):')
    for n, r in enumerate(res['classified'], 1):
        if r['attempts'] > 1 or r['outcome'] != 'ok':
            note = 'paged at once: retry cannot fix expired credentials' if n == R.AUTH_NIGHT else \
                   f'{r["quarantined"]} records to quarantine, {r["rows"]:,} loaded' if n == R.POISON_NIGHT else \
                   'recovered' if r['outcome'] == 'ok' else 'retry budget spent: paged'
            print(f'   night {n:>2}: {r["outcome"]:<6} attempts {r["attempts"]}  {r["elapsed"] / 60:5.1f} min  {note}')
    naive_auth = res['naive'][R.AUTH_NIGHT - 1]
    print(f'   naive on night {R.AUTH_NIGHT}: {naive_auth["attempts"]} attempts at a dead credential before anyone was told')

    print('\n2. The source re-states 3 days; rebuild only what depends on them')
    changed = {date(2026, 11, 9), date(2026, 11, 10), date(2026, 11, 11)}
    old = R.daily_source()
    s = R.silver(old)
    current = {'silver': s, 'weekly': R.weekly(s), 'rolling': R.rolling7(s)}
    new = R.daily_source(corrected=changed)
    rebuilt, imp = R.backfill(current, new, changed)
    for table, parts in imp.items():
        first, last = parts[0], parts[-1]
        print(f'   {table:<19} {len(parts):>2} partitions  {first} .. {last}')
    total = sum(len(v) for v in imp.values())
    print(f'   rebuilt {total} partitions instead of {len(s) + len(current["weekly"]) + len(current["rolling"])}')
    fs = R.silver(new)
    full = {'silver': fs, 'weekly': R.weekly(fs), 'rolling': R.rolling7(fs)}
    same = all(abs(rebuilt[t][k] - full[t][k]) < 1e-6 for t in full for k in full[t])
    print(f'   targeted rebuild equals full rebuild: {same}')
    again, _ = R.backfill(rebuilt, new, changed)
    print(f'   running the backfill twice changes nothing: {again == rebuilt}')
    print(f'   week 46 total before {current["weekly"][(2026, 46)]:,.2f}, after {rebuilt["weekly"][(2026, 46)]:,.2f}')


if __name__ == '__main__':
    main()
