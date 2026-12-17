"""Module 14 lab: reconcile every hop, classify breaks, and age them over two days."""
from collections import Counter, defaultdict
from decimal import Decimal

import recon as R


def main():
    src = R.generate()
    print(f'1. Counts and totals by currency at each hop, run day {R.D}')
    prev = None
    for name, rows in R.hops(src):
        t = R.totals(rows)
        cells = '  '.join(f'{c} {t.get(c, [0, 0])[0]:>4} {t.get(c, [0, Decimal(0)])[1]:>11,.2f}' for c in R.FX)
        diff = '' if prev is None else f'   lost here: {len(prev) - len(rows)} rows'
        print(f'   {name:<14} {cells}{diff}')
        prev = rows

    rep = R.hops(src)[-1][1]
    expected_gbp = sum(r['amount'] * R.FX[r['currency']] for r in src)
    reported = sum(r['gbp'] for r in rep)
    print(f'\n2. Report total {reported:,.2f} GBP against source {expected_gbp:,.2f} GBP: '
          f'difference {reported - expected_gbp:,.2f}')
    unrounded = sum(r['amount'] * R.FX[r['currency']] for r in rep)
    print(f'   of which rounding each row to pence: {reported - unrounded:,.4f} GBP (within tolerance, not a break)')

    b1 = R.breaks(src, rep)
    print(f'\n3. Key-level breaks on day 1: {len(b1)}')
    by = defaultdict(lambda: [0, Decimal(0)])
    for _, kind, v in b1:
        by[kind][0] += 1
        by[kind][1] += v
    for kind, (n, v) in sorted(by.items(), key=lambda kv: -kv[1][0]):
        print(f'   {kind:<28} {n:>4} rows  {v:>11,.2f} GBP')

    rep2 = R.hops(src, day_offset=1)[-1][1]
    b2 = R.breaks(src, rep2, day_offset=1)
    open1, open2 = {k for k, *_ in b1}, {k for k, *_ in b2}
    print(f'\n4. Day 2: late bookings arrive in the next extract')
    print(f'   cleared: {len(open1 - open2)} (all timing)   still open: {len(open1 & open2)}   new: {len(open2 - open1)}')
    ages = Counter(kind for k, kind, _ in b2)
    print('   ageing breaks: ' + ', '.join(f'{k} {n}' for k, n in ages.items()) + ' -> owners must act; these will not clear by themselves')


if __name__ == '__main__':
    main()
