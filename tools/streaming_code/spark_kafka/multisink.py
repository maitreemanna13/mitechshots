"""foreachBatch fan-out to two sinks, a failure in the second, and recovery from the checkpoint.

Sink 1 is a real Delta table, written idempotently with txnAppId/txnVersion.
Sink 2 stands in for MongoDB: a local keyed document store that upserts by transaction_id. It fails
once, on batch 1, after the Delta write has already succeeded.
A third table gets a plain append with no idempotency, to show the duplicate you would otherwise get.
"""
import json
import os

from pyspark.sql import functions as F

from common import spark_session, workdir, write_batches, show
from events import BATCHES
from processing import parse, validate_and_clean

APP_ID = 'txn-fanout-v1'


class DocStore:
    """Stand-in for a document database: one JSON file per _id, so a repeated upsert replaces, never duplicates."""

    def __init__(self, folder, fail_on_batch):
        self.folder, self.fail_on_batch = folder, fail_on_batch
        os.makedirs(folder, exist_ok=True)

    def upsert(self, docs, batch_id):
        if batch_id == self.fail_on_batch:
            self.fail_on_batch = None                     # fail only on the first attempt
            raise RuntimeError('document store write failed: simulated network timeout')
        for d in docs:
            with open(os.path.join(self.folder, d['_id'] + '.json'), 'w') as f:
                json.dump(d, f)

    def count(self):
        return len(os.listdir(self.folder))


def spark_rows(df, paths):
    read = df.sparkSession.read.format('delta')
    return read.load(paths['delta']).count(), read.load(paths['naive']).count()


def make_fanout(paths, store, events):
    def fanout(batch, batch_id):
        batch.persist()                                   # both sinks reuse the same computed batch
        try:
            out = batch.select('transaction_id', 'customer_id', 'transaction_amount', 'currency', 'event_time')
            (out.write.format('delta').mode('append')
             .option('txnAppId', APP_ID).option('txnVersion', batch_id).save(paths['delta']))
            out.write.format('delta').mode('append').save(paths['naive'])
            n = spark_rows(out, paths)
            events.append(f'batch {batch_id}: Delta writes returned ({out.count()} rows offered); '
                          f'idempotent table now {n[0]} rows, plain-append table {n[1]}')
            docs = [dict(_id=r.transaction_id, customer_id=r.customer_id, amount=str(r.transaction_amount),
                         last_batch=batch_id) for r in out.collect()]
            store.upsert(docs, batch_id)
            events.append(f'batch {batch_id}: document store upsert done ({len(docs)} docs)')
        except Exception as e:
            events.append(f'batch {batch_id}: FAILED in document store: {e}')
            raise                                         # fail the query: the batch is not committed
        finally:
            batch.unpersist()
    return fanout


def start(spark, src, chk, fanout):
    valid = (validate_and_clean(parse(spark.readStream.option('maxFilesPerTrigger', 1).text(src)))
             .filter('dq_error IS NULL'))
    return (valid.writeStream.foreachBatch(fanout).option('checkpointLocation', chk)
            .trigger(availableNow=True).start())


def state(spark, paths, store):
    d = spark.read.format('delta').load(paths['delta'])
    n = spark.read.format('delta').load(paths['naive'])
    return (f"idempotent Delta rows {d.count()} (distinct ids {d.select('transaction_id').distinct().count()}), "
            f"plain-append Delta rows {n.count()}, document store docs {store.count()}")


def main():
    base = workdir('multisink')
    src, chk = os.path.join(base, 'transactions'), os.path.join(base, 'checkpoint')
    paths = {'delta': os.path.join(base, 'delta_txn'), 'naive': os.path.join(base, 'delta_naive')}
    write_batches(src, BATCHES)
    spark = spark_session('multisink', delta=True)
    store = DocStore(os.path.join(base, 'docstore'), fail_on_batch=1)
    events = []

    print('== Run 1: batch 1 fails in the document store after the Delta write succeeded ==')
    q = start(spark, src, chk, make_fanout(paths, store, events))
    try:
        q.awaitTermination()
    except Exception as e:
        print('  query stopped:', type(e).__name__)
    print('\n'.join('  ' + e for e in events))
    print('  ' + state(spark, paths, store))
    commits = sorted(os.listdir(os.path.join(chk, 'commits')))
    offsets = sorted(f for f in os.listdir(os.path.join(chk, 'offsets')) if not f.startswith('.'))
    print(f'  checkpoint: offsets logged for batches {offsets}, commits for batches {[c for c in commits if not c.startswith(".")]}')

    print('\n== Run 2: restart with the same checkpoint ==')
    events.clear()
    q = start(spark, src, chk, make_fanout(paths, store, events))
    q.awaitTermination()
    print('\n'.join('  ' + e for e in events))
    print('  ' + state(spark, paths, store))
    dup = (spark.read.format('delta').load(paths['naive']).groupBy('transaction_id').count().filter('count > 1')
           .orderBy('transaction_id').collect())
    print('  duplicated in the plain-append table:')
    show(dup, ['transaction_id', 'count'])
    d = spark.read.format('delta').load(paths['delta'])
    print('  T1 was delivered twice by the source (batches 0 and 1). txnVersion skips a replayed batch, not a')
    print('  duplicate event, so the append table holds it twice; the keyed document store holds it once.')
    assert (d.count(), d.select('transaction_id').distinct().count(), store.count()) == (8, 7, 7)
    assert spark.read.format('delta').load(paths['naive']).count() == 11
    spark.stop()


if __name__ == '__main__':
    main()
