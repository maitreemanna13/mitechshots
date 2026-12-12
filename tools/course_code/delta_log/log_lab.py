"""Delta's transaction log and optimistic concurrency, modelled in plain Python.

    python log_lab.py
"""
from deltalog import ConflictError, Store, Table


def fresh():
    t = Table(Store())
    t.create('date')
    for d in ('d1', 'd2'):
        txn = t.begin()
        txn.add(f'{d}/part-0.parquet', d)
        txn.operation = 'WRITE'
        txn.commit()
    return t


def race(label, first, second, isolation='WriteSerializable'):
    """Both transactions start from the same snapshot; first commits, then second tries."""
    t = fresh()
    a, b = t.begin(isolation), t.begin(isolation)
    first(a)
    second(b)
    va, _ = a.commit()
    try:
        vb, retries = b.commit()
        result = f'second commits as version {vb}'
    except ConflictError as exc:
        result = f'second fails: {type(exc).__name__}'
    print(f'{label:44s} v{va}; {result}')


def append(partition, n):
    def go(txn):
        txn.add(f'{partition}/part-{n}.parquet', partition)
        txn.operation = 'WRITE (append)'
    return go


def delete_partition(partition):
    def go(txn):
        for f in txn.scan(partition):
            txn.remove(f)
        txn.operation = 'DELETE'
    return go


def update_partition(partition, n):
    def go(txn):
        for f in txn.scan(partition):
            txn.remove(f)
        txn.add(f'{partition}/part-u{n}.parquet', partition)
        txn.operation = 'UPDATE'
    return go


def compact(partition):
    def go(txn):
        files = txn.scan(partition)
        for f in files:
            txn.remove(f)
        txn.add(f'{partition}/part-compacted.parquet', partition, data_change=False)
        txn.operation = 'OPTIMIZE'
    return go


def main():
    print('== 1. What a commit looks like ==')
    t = fresh()
    for v in range(3):
        acts = t.actions(v)
        print(f'version {v}: ' + ', '.join(next(iter(a)) for a in acts) +
              f'  ({acts[-1]["commitInfo"]["operation"]})')
    files, _, _ = t.snapshot()
    print(f'live files: {sorted(files)}')

    print('\n== 2. Two writers start from the same version ==')
    print('(first transaction commits, then the second tries; isolation is WriteSerializable, the Databricks')
    print(' default, unless marked Serializable, the open-source Delta Lake 3.2 default)')
    race('append d1, then append d1', append('d1', 1), append('d1', 2))
    race('append d2, then DELETE d1', append('d2', 1), delete_partition('d1'))
    race('append d1, then DELETE d1', append('d1', 1), delete_partition('d1'))
    race('append d1, then DELETE d1 (Serializable)', append('d1', 1), delete_partition('d1'), 'Serializable')
    race('UPDATE d1, then DELETE d1', update_partition('d1', 1), delete_partition('d1'))
    race('DELETE d1, then DELETE d1', delete_partition('d1'), delete_partition('d1'))
    race('OPTIMIZE d1, then UPDATE d1', compact('d1'), update_partition('d1', 1))
    race('UPDATE d2, then OPTIMIZE d1', update_partition('d2', 1), compact('d1'))
    race('append d1, then OPTIMIZE d1 (Serializable)', append('d1', 1), compact('d1'), 'Serializable')

    print('\n== 3. Checkpoints: how many JSON commits a reader replays ==')
    t = fresh()
    for i in range(20):
        txn = t.begin()
        txn.add(f'd3/part-{i}.parquet', 'd3')
        txn.commit()
    latest = t.store.latest_version()
    cps = sorted(int(p[11:31]) for p in t.store.files if p.endswith('.checkpoint'))
    files, _, read = t.snapshot()
    print(f'latest version {latest}, checkpoints at {cps}, _last_checkpoint {t.store.files["_delta_log/_last_checkpoint"]}')
    print(f'reader loads checkpoint {cps[-1]} and replays {read} JSON commits; live files {len(files)}')
    _, _, read5 = t.snapshot(5)
    print(f'time travel to version 5 replays {read5} JSON commits (no checkpoint at or below 5)')


if __name__ == '__main__':
    main()
