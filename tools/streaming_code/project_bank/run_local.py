"""Run the banking pipeline locally: two micro-batches, a failure after Delta but before MongoDB, then a new process.

A file source stands in for Kafka and a dictionary stands in for MongoDB, with replace-by-_id semantics.
"""
import json
import os
import subprocess
import sys

from pyspark.errors import StreamingQueryException

from bank_pipeline import create_tables, make_processor, reconcile
from common import show, spark_session, workdir

KAFKA = 'topic string, partition int, offset bigint, kafka_ts timestamp, key string, value string'


def rec(part, off, at, tid, acct, amount, when, kind='DEBIT', ccy='INR', status='APPROVED', raw=None):
    value = raw or json.dumps(dict(transaction_id=tid, customer_id='C-' + acct[2:], account_id=acct, transaction_amount=amount,
                                   currency=ccy, transaction_type=kind, transaction_status=status, event_time=f'2026-12-{when}Z'))
    return json.dumps(dict(topic='bank.txn.v1', partition=part, offset=off, kafka_ts=f'2026-12-{at}Z', key=acct, value=value))


BATCH_0 = [
    rec(0, 0, '01T10:00:01', 'T1', 'A-101', 250.00, '01T10:00:00'),
    rec(0, 1, '01T10:00:03', 'T2', 'A-101', 5000.00, '01T10:00:02', kind='CREDIT'),
    rec(1, 0, '01T10:00:04', 'T3', 'A-102', 900.00, '01T10:00:03'),
    rec(1, 1, '01T10:00:05', None, 'A-102', None, None, raw='{"transaction_id": "T4", "account_id": '),   # cut off
    rec(1, 2, '01T10:00:06', 'T5', 'A-102', -20.00, '01T10:00:05'),                                       # bad amount
]
BATCH_1 = [
    rec(0, 2, '01T10:05:00', 'T1', 'A-101', 250.00, '01T10:00:00'),                       # producer sent T1 again
    rec(0, 3, '01T10:05:02', 'T6', 'A-101', 100.00, '01T10:05:01', status='DECLINED'),    # kept, but not in Gold totals
    rec(1, 3, '02T00:20:00', 'T7', 'A-102', 60.00, '01T23:50:00'),                        # 30 minutes late, previous day
    rec(1, 4, '02T00:20:05', 'T8', 'A-102', 40.00, '02T00:20:04', ccy='usd'),
]


class DocumentStore:
    """Stand-in for a MongoDB collection, kept in a file: replace by _id, so repeating a write changes nothing."""

    def __init__(self, path, fail_next=False):
        self.path, self.fail_next = path, fail_next
        self.docs = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}

    def write(self, daily):
        rows = daily.collect()                                # small here; production uses the MongoDB Spark connector
        if self.fail_next:
            raise ConnectionError('simulated MongoDB primary election')
        for r in rows:
            self.docs[f'{r.account_id}|{r.event_date}|{r.currency}'] = dict(txns=r.txns, debit=str(r.debit), credit=str(r.credit))
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(self.docs, f)


def run(spark, src, chk, paths, store):
    q = (spark.readStream.schema(KAFKA).option('maxFilesPerTrigger', 1).json(src)
         .writeStream.foreachBatch(make_processor(spark, paths, store.write))
         .option('checkpointLocation', chk).trigger(availableNow=True).start())
    q.awaitTermination()


def first_process(spark, base, src, chk, paths, count, land):
    create_tables(spark, paths)
    land(0, BATCH_0)
    store = DocumentStore(os.path.join(base, 'documents.json'))
    run(spark, src, chk, paths, store)
    print('batch 0        rows', count(), '| documents', len(store.docs))
    land(1, BATCH_1)
    store.fail_next = True
    try:
        run(spark, src, chk, paths, store)
    except StreamingQueryException as e:
        if 'simulated MongoDB primary election' not in str(e):
            raise
        print('batch 1 FAILED simulated MongoDB primary election')
    print('after failure  rows', count(), '| documents', len(store.docs))


def restarted_process(spark, base, src, chk, paths, count, land):
    store = DocumentStore(os.path.join(base, 'documents.json'))
    run(spark, src, chk, paths, store)                       # same checkpoint, so batch 1 runs again
    print('after restart  rows', count(), '| documents', len(store.docs))
    print('\nQuarantine')
    show(spark.read.format('delta').load(paths['quarantine']).orderBy('partition', 'offset').collect(),
         ['partition', 'offset', 'dq_error', 'value'])
    print('\nGold: account totals per day')
    show(spark.read.format('delta').load(paths['gold']).orderBy('account_id', 'event_date', 'currency').collect(),
         ['account_id', 'event_date', 'currency', 'txns', 'debit', 'credit', 'updated_by_batch'])
    print('\nDocuments for the reporting application')
    for k in sorted(store.docs):
        print(' ', k, store.docs[k])
    r = reconcile(spark, paths)
    print('\nReconciliation')
    for k, v in r.items():
        print(f'  {k:<12} {v}')
    assert r['bronze'] == r['silver'] + r['quarantined'] + r['duplicates']
    assert r['missing'] == 0 and r['offset_gaps'] == 0 and r['silver_net'] == r['gold_net']
    print('  balanced: bronze = silver + quarantined + duplicates, and Gold net = Silver net')


def main():
    if len(sys.argv) == 1:                                   # parent: a clean folder, then two separate processes
        base = workdir('bank')
        for phase in ('first', 'restarted'):
            subprocess.run([sys.executable, '-u', os.path.abspath(__file__), phase, base], check=True)
        return
    phase, base = sys.argv[1:]
    src, chk = os.path.join(base, 'topic'), os.path.join(base, 'checkpoint')
    paths = {k: os.path.join(base, k) for k in ('bronze', 'silver', 'quarantine', 'gold')}
    os.makedirs(src, exist_ok=True)
    spark = spark_session('bank-project')

    def count():
        return {k: spark.read.format('delta').load(p).count() for k, p in paths.items()}

    def land(i, lines):
        with open(os.path.join(src, f'part-{i:03d}.json'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')

    (first_process if phase == 'first' else restarted_process)(spark, base, src, chk, paths, count, land)
    spark.stop()


if __name__ == '__main__':
    main()
