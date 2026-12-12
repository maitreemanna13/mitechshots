"""Turn vague requirements into checks, then let the checks judge two pipeline designs.

    python nfr_lab.py
"""
from requirements_model import AGREED, DRAFT, capacity, evaluate, lint
from scans import run


def main():
    print('== 1. Can the draft requirements be tested? ==')
    for r in DRAFT:
        print(f"{r['id']}  {'; '.join(lint(r)) or 'testable':48s} {r['text']}")

    print('\n== 2. After the workshop ==')
    for r in AGREED:
        print(f"{r['id']}  {'; '.join(lint(r)) or 'testable':9s} {r['text']} ({r['owner']})")

    print('\n== 3. Two designs, the same requirements ==')
    for design in ('event-time', 'arrival-time'):
        con = run(design)
        runs = dict(con.execute('SELECT status, count(*) FROM run_log GROUP BY status'))
        print(f"-- loader that tracks {design}: {runs['ok']} loads, {runs['failed']} failed --")
        for rid, value, limit, met in evaluate(con, AGREED):
            print(f"  {rid}: measured {value:>4}, limit {limit:>3}  {'met' if met else 'NOT MET'}")

    print('\n== 4. Volumes from the business, numbers for the design ==')
    print('400,000 parcels a day, 9 scans each, 60% of scans in 4 evening hours, 350 bytes, kept 400 days')
    for k, v in capacity(400_000 * 9, 0.6, 4, 350, 400).items():
        print(f'  {k:17s} {v}')


if __name__ == '__main__':
    main()
