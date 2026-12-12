"""Phases B and C in practice: find ownership problems in a matrix, then run a mapping into a shared model.

    python is_lab.py
"""
from mapping import load, reconcile, unmapped_columns
from matrix import findings


def main():
    print('== 1. What the application and data matrix shows ==')
    for f in findings():
        print(f'- {f}')

    print('\n== 2. Source columns without a decision ==')
    for s, cols in unmapped_columns().items():
        print(f"{s}: {', '.join(cols) or 'none'}")

    con, rejected = load()
    print('\n== 3. The canonical account table ==')
    for row in con.execute('SELECT * FROM account ORDER BY source DESC, local_no'):
        print('  '.join(str(v) for v in row))
    print(f'rejected: {rejected}')
    print(f"local number 10001 exists {con.execute('SELECT count(*) FROM account WHERE local_no = ?', ('10001',)).fetchone()[0]} times")

    print('\n== 4. Reconciliation in minor units ==')
    print('source   currency  in source  loaded  rejected  unexplained')
    for s, cur, n, loaded, held, diff in reconcile(con, rejected):
        print(f'{s}  {cur:8s} {n:10d} {loaded:7d} {held:9d} {diff:12d}')


if __name__ == '__main__':
    main()
