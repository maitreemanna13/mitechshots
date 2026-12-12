"""Turn "modernise our data platform" into a vision with a scope, a baseline and a target that can be reached.

    python vision_lab.py
"""
from scope import JOBS, clock, critical_path, finish_times, needed_for, with_change, work_statement_gaps

TARGET = 'liquidity_report'


def main():
    scope = needed_for(TARGET)
    print(f'== 1. Scope for one outcome: {TARGET} ==')
    print(f'in scope, {len(scope)} of {len(JOBS)} jobs: {", ".join(sorted(scope))}')
    print(f'out of scope: {", ".join(sorted(set(JOBS) - scope))}')

    print('\n== 2. Baseline: when is it ready, and what decides that? ==')
    print(f'ready at {clock(finish_times()[TARGET])}')
    for j in critical_path(TARGET):
        print(f'  {j:17s} {JOBS[j][0]:3d} min, done {clock(finish_times()[j])}')

    print('\n== 3. Which idea reaches the target of 07:00? ==')
    for idea, change in {
        'faster calculation (45 to 10 min)': dict(liquidity_calc=10),
        'faster UK extract (40 to 5 min)': dict(extract_uk=5),
        'no manual fix': dict(manual_fix=0),
        'no manual fix, PL by change capture (95 to 10)': dict(manual_fix=0, extract_pl=10),
    }.items():
        t = finish_times(with_change(**change))[TARGET]
        print(f"{idea:47s} {clock(t)}  {'target met' if t <= 180 else 'too late'}")

    print('\n== 4. Is the statement of architecture work complete? ==')
    draft = {'sponsor': 'Chief Financial Officer', 'problem': 'The liquidity report is late and needs a manual fix',
             'in scope': ['liquidity report', 'customer data'], 'out of scope': ['marketing', 'customer data'],
             'measure': 'time the report is ready', 'target': '07:00'}
    print('draft:', '; '.join(work_statement_gaps(draft)))
    final = {**draft, 'in scope': ['liquidity report and its 9 jobs'], 'baseline': '08:20', 'decision date': '2027-01-29'}
    print('final:', '; '.join(work_statement_gaps(final)) or 'complete')


if __name__ == '__main__':
    main()
