"""Trace three levels, find drift, then check a transition plan before anyone builds it.

    python states_lab.py
"""
from arch import check_plan, deployed, drift, parallel_run, trace_gaps

SERVE = ('old_invoices', 'invoices')
BIG_BANG = [
    ('1 remove old scans', {'remove': ['scanner files', 'old_scans'], 'add': {'scan stream': [], 'silver_scan': ['scan stream']}}),
    ('2 move claims and invoices', {'remove': ['claims sheet', 'old_invoices'],
                                    'add': {'claims app': [], 'silver_claim': ['claims app'],
                                            'invoices': ['silver_scan', 'silver_claim']}}),
]
STAGED = [
    ('1 add scan stream beside the files', {'add': {'scan stream': [], 'silver_scan': ['scan stream']}}),
    ('2 add claims', {'add': {'claims app': [], 'silver_claim': ['claims app']}}),
    ('3 run both invoice jobs', {'add': {'invoices': ['silver_scan', 'silver_claim']}}),
    ('4 retire the old side', {'remove': ['old_invoices', 'old_scans', 'scanner files', 'claims sheet']}),
]
OLD = {'2026-07-01': (410, 91250), '2026-07-02': (398, 88010), '2026-07-03': (405, 90115), '2026-07-04': (377, 80040),
       '2026-07-05': (391, 86500)}
NEW = {**OLD, '2026-07-01': (409, 91250 - 225), '2026-07-02': (398, 88010)}


def main():
    print('== 1. Do the levels trace? ==')
    no_entity, no_table = trace_gaps()
    print(f'concepts without a logical entity: {no_entity}')
    print(f'entities without a physical table: {no_table}')

    print('\n== 2. Documented against deployed ==')
    for line in drift(deployed()):
        print(line)

    for title, steps in (('3. Plan A: replace as you go', BIG_BANG), ('4. Plan B: add, compare, retire', STAGED)):
        print(f'\n== {title} ==')
        report, leftovers = check_plan(steps, SERVE)
        for name, problems in report:
            print(f'{name:36s} {"; ".join(problems) or "works"}')
        print(f'difference from the target at the end: {leftovers or "none"}')

    print('\n== 5. Parallel run: may the old invoices be switched off? ==')
    for upto in (3, 4, 5):
        days = sorted(OLD)[:upto]
        result, ready = parallel_run({d: OLD[d] for d in days}, NEW)
        print(f'after {upto} days: {"".join("=" if ok else "x" for *_, ok in result):5s} switch off: {ready}')


if __name__ == '__main__':
    main()
