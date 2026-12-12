"""Run one acceptance suite against three candidates, then compare the cost of those that pass.

    python buy_lab.py
"""
from connectors import CANDIDATES, acceptance
from tco import OPTIONS, break_even, tco


def main():
    results = {name: acceptance(make) for name, make in CANDIDATES.items()}
    print('== 1. Proof of concept: the same checks for everyone ==')
    print(f"{'':30s}" + ''.join(f'{n:20s}' for n in results).rstrip())
    for check in next(iter(results.values())):
        print(f'{check:30s}' + ''.join(f"{'pass' if r[check] else 'FAIL':20s}" for r in results.values()).rstrip())

    print('\n== 2. Three-year cost, thousands of pounds (fictional figures) ==')
    a, b = OPTIONS.values()
    for label, rows in {'steady, 110 million rows a month': [110] * 3, 'growing, 110 then 300 then 600': [110, 300, 600]}.items():
        print(f'{label:34s} ' + '   '.join(f'{n}: {tco(o, rows):6.1f}' for n, o in OPTIONS.items()))
    print(f'in-house stops being dearer at {break_even(a, b)} million rows a month')

    print('\n== 3. What if the estimate of in-house effort is wrong? ==')
    for days in (6, 8, 10, 12):
        print(f'{days:2d} engineer days a month: break-even at {break_even(a, dict(b, days_month=days))} million rows a month')


if __name__ == '__main__':
    main()
