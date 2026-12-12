"""Measure quality attributes instead of claiming them.

    python quality_lab.py
"""
from pipeline import crash_test, mark_first, rows_first, rows_first_by_key
from quality_math import catch_up, in_parallel, in_series, minutes_down, speed_up


def main():
    print('== 1. Reliability: kill the job before each write, restart, compare ==')
    for job in (mark_first, rows_first, rows_first_by_key):
        print(f"{job.__name__:18s} {'   '.join(f'{k}: {v}' for k, v in crash_test(job).items())}")

    print('\n== 2. Availability: a chain is weaker than its parts ==')
    parts = {'gateway': 0.999, 'queue': 0.999, 'loader': 0.995, 'warehouse': 0.999}
    chain = in_series(*parts.values())
    print(f'four parts in series: {chain:.4f}, about {minutes_down(chain)} minutes down in 30 days')
    better = in_series(0.999, 0.999, in_parallel(0.995, 2), 0.999)
    print(f'with two loaders:     {better:.4f}, about {minutes_down(better)} minutes')

    print('\n== 3. Recoverability: minutes to catch up after a 150-minute outage at 150 events/s ==')
    for capacity in (150, 180, 300, 600):
        t = catch_up(150, capacity, 150)
        print(f"capacity {capacity}: {'never' if t is None else t}")

    print('\n== 4. Scalability: partitions help until one key dominates ==')
    even = {f'depot{i:02d}': 100 for i in range(64)}
    skewed = {**even, 'depot00': 2000}
    for n in (4, 16, 64):
        print(f'{n:2d} partitions: even keys x{speed_up(even, n)}, one busy depot x{speed_up(skewed, n)}')
    parcels = {f'parcel{i}': 1 for i in range(8300)}
    print(f'64 partitions keyed by parcel: x{speed_up(parcels, 64)}')


if __name__ == '__main__':
    main()
