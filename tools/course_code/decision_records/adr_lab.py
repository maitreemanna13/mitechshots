"""Check a decision log, gather evidence for one decision, and watch its assumptions.

    python adr_lab.py
"""
from adr import RECORDS, due, lint, parse
from matrix import choose, simulate


def main():
    print('== 1. The log ==')
    for k, t in RECORDS.items():
        r = parse(t)
        print(f"{k}  {r['date']}  {r['status']:10s} {r['title']}")
    print('\n== 2. Problems in the log ==')
    print('\n'.join(lint(RECORDS)) or 'none')

    print('\n== 3. Evidence for ADR-004: five nights, 1,000 rows, 10 changes a night, one not announced ==')
    evidence = {s: simulate(s) for s in ('full reload', 'merge', 'merge + weekly compare')}
    for s, (written, wrong) in evidence.items():
        print(f'{s:23s} rows written {written:5d}   wrong rows at the end {wrong}')

    print('\n== 4. Matrix: a hard limit first, then scores ==')
    judged = {'full reload': (5, 1), 'merge': (4, 5), 'merge + weekly compare': (3, 5)}       # simplicity, cost at scale
    options = {s: {'wrong rows': evidence[s][1], 'simplicity': a, 'cost at scale': b} for s, (a, b) in judged.items()}
    weights = {'simplicity': 2, 'cost at scale': 3}
    print(f'scores without the limit: {choose(options, {}, weights)[1]}')
    removed, scores = choose(options, {'wrong rows': 0}, weights)
    print(f'removed by the limit:     {removed}')
    print(f'scores with the limit:    {scores}')

    print('\n== 5. Which accepted decisions are due for review? ==')
    for month, metrics in {'November 2026': {'raw_tb': 0.1, 'nightly_change_share': 0.01},
                           'March 2027': {'raw_tb': 0.5, 'nightly_change_share': 0.42}}.items():
        print(f'{month}: {due(RECORDS, metrics) or "none"}')


if __name__ == '__main__':
    main()
