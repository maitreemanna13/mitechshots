"""The Kafka -> Flink -> MongoDB pipeline, run locally without Docker.

    python stack_lab.py

Prints what the Flink SQL job should write to MongoDB for the lab's events, then shows duplicates, late data and a
crash with replay against three kinds of sink.
"""
from pipeline import EVENTS, Collection, checksum, run, to_json


def show(docs, indent='  '):
    for d in docs:
        print(f'{indent}{d["_id"]:26s} total {d["total"]:>6s}  n {d["n"]}')


def main():
    records = [to_json(e) for e in EVENTS]
    print('== 1. Records the producer sends to topic "payments" (first two) ==')
    for r in records[:2]:
        print(f'  {r}')
    print(f'  ... {len(records)} records in all')

    print('\n== 2. Window results, written as each window closes (watermark = max event time - 30 s) ==')
    coll = Collection()
    job, emitted = run(records, lambda d: coll.replace_one({'_id': d['_id']}, d, upsert=True))
    show(emitted)
    print(f'duplicates skipped: {job.state["dups"]}   late rows dropped: {job.state["late"]}')
    open_w = sorted(f'{a} {s // 3600:02d}:{s % 3600 // 60:02d}' for a, s in job.state['windows'])
    print(f'windows still open (streaming never ends): {open_w}')
    reference = coll.find()
    print(f'documents in the collection: {len(reference)}   checksum {checksum(reference)}')

    print('\n== 3. Without deduplication ==')
    raw = Collection()
    run(records, lambda d: raw.replace_one({'_id': d['_id']}, d, upsert=True), dedup=False)
    changed = [d for d, r in zip(raw.find(), reference) if d != r]
    for d in changed:
        print(f'  {d["_id"]:26s} total {d["total"]:>6s}  n {d["n"]}   (with dedup: '
              f'{next(r["total"] for r in reference if r["_id"] == d["_id"])})')

    print('\n== 4. Crash after record 10, restart from the checkpoint taken after record 8 ==')
    sinks = {
        'upsert by _id (replace_one)': Collection(),
        'insert with the same _id (insert_one)': Collection(),
        'insert with a generated id': Collection(),
    }
    counter = iter(range(1000))
    writers = {
        'upsert by _id (replace_one)': lambda c: lambda d: c.replace_one({'_id': d['_id']}, d, upsert=True),
        'insert with the same _id (insert_one)': lambda c: lambda d: c.insert_one(d),
        'insert with a generated id': lambda c: lambda d: c.insert_one(dict(d, _id=f'gen-{next(counter)}')),
    }
    for name, coll2 in sinks.items():
        try:
            run(records, writers[name](coll2), checkpoint_every=4, crash_after=10)
            docs = coll2.find()
            same = sorted((d['account'], d['window_start'], d['total']) for d in docs) == \
                sorted((d['account'], d['window_start'], d['total']) for d in reference)
            print(f'  {name:40s} writes {coll2.writes}  documents {len(docs)}  matches reference: {same}')
        except KeyError as exc:
            print(f'  {name:40s} failed on replay: {exc}')
    up = sinks['upsert by _id (replace_one)'].find()
    print(f'upsert checksum after crash and replay: {checksum(up)}  (reference {checksum(reference)})')


if __name__ == '__main__':
    main()
