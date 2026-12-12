"""Match workloads to services, then compare three orders of migration.

    python waves_lab.py
"""
from waves import BY_LAYER, BY_OUTCOME, REPORTS_FIRST, WORKLOADS, evaluate, fits


def main():
    print('== 1. Phase D: which services meet each workload? ==')
    for w in WORKLOADS:
        good, short = fits(w)
        print(f"{w}: {', '.join(good)}")
        for s, gaps in short.items():
            print(f"    not {s}: {', '.join(gaps)}")

    print('\n== 2. Phase E: three plans, same target ==')
    for name, plan in (('by layer', BY_LAYER), ('reports first', REPORTS_FIRST), ('by outcome', BY_OUTCOME)):
        rows = evaluate(plan)
        print(f'-- {name} --')
        for i, b, done, value in rows:
            print(f"  after wave {i}: {len(b)} temporary feeds, value {value:2d}  {', '.join(done) or 'no report complete'}")
        print(f'  feeds to build and run, summed over waves: {sum(len(b) for _, b, _, _ in rows)};  value summed over waves: {sum(v for *_, v in rows)}')

    print('\n== 3. The temporary feeds of the plan by outcome ==')
    for i, b, *_ in evaluate(BY_OUTCOME):
        print(f"after wave {i}: {', '.join(f'{s} ({d})' for s, d in b) or 'none'}")


if __name__ == '__main__':
    main()
