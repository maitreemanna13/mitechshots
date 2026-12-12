"""Copy-on-write against merge-on-read: rows written and read for the same update workload.

    python rowlevel_lab.py

Assumed table: 100 files of 1,000,000 rows. Counts only; no engine timings. Worst case over the run for the read columns.
"""
from rowlevel import simulate

FILES, ROWS = 100, 1_000_000


def show(title, updates, batches):
    print(f'== {title}: {updates:,} updated rows per batch, {batches} batches ==')
    print(f'{"approach":34s} {"rows written":>14s} {"files per read":>15s} {"rows to merge per read":>23s}')
    cases = [('copy-on-write', 'cow', None), ('merge-on-read, compact every 4', 'mor', 4),
             ('merge-on-read, compact every 12', 'mor', 12), ('merge-on-read, never compact', 'mor', None)]
    for label, mode, every in cases:
        r = simulate(FILES, ROWS, updates, batches, mode, every)
        print(f'{label:34s} {r["written"]:>14,d} {r["files_per_read"]:>15,d} {r["merged_rows_per_read"]:>23,d}')
    print()


def main():
    show('A trickle of updates (CDC)', 10, 24)
    show('Many scattered updates', 50_000, 24)
    print('Worst case over the run; "files per read" and "rows to merge" are what queries pay between compactions.')


if __name__ == '__main__':
    main()
