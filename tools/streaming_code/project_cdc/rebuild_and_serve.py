"""Project 4: rebuild Silver from Bronze, compare it with the live tables, and feed a serving store by LSN.

The streaming part (Bronze, SCD1 and SCD2 with MERGE) is ../spark_kafka/cdc_delta.py. This script runs it on
the sample changes, then does the three jobs that keep a CDC platform trustworthy.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spark_kafka'))

from pyspark.sql import functions as F

import cdc_delta as cdc
from common import show, spark_session, workdir

SCD1 = ('account_id STRING, customer_id STRING, status STRING, balance DECIMAL(18,2), branch STRING, _op STRING, _lsn BIGINT, '
        '_source_ts TIMESTAMP, _deleted BOOLEAN, _batch_id BIGINT')
SCD2 = ('account_id STRING, customer_id STRING, status STRING, balance DECIMAL(18,2), branch STRING, _op STRING, _lsn BIGINT, '
        '_source_ts TIMESTAMP, valid_from TIMESTAMP, valid_to TIMESTAMP, is_current BOOLEAN, _batch_id BIGINT')


def create(spark, base, suffix):
    paths = {k: os.path.join(base, k + suffix) for k in ('bronze', 'scd1', 'scd2')}
    if not suffix:
        spark.sql(f"CREATE TABLE delta.`{paths['bronze']}` (partition INT, offset BIGINT, key STRING, value STRING, _batch_id BIGINT) USING delta")
    spark.sql(f"CREATE TABLE delta.`{paths['scd1']}` ({SCD1}) USING delta")
    spark.sql(f"CREATE TABLE delta.`{paths['scd2']}` ({SCD2}) USING delta")
    return paths


def rebuild(spark, bronze_path, target):
    """Apply all of Bronze as one batch to empty tables. The live tables keep serving until the result is checked."""
    raw = (spark.read.format('delta').load(bronze_path).drop('_batch_id')
           .dropDuplicates(['partition', 'offset']))                        # Kafka coordinates remove redeliveries
    ch = cdc.changes(raw, cdc.AFTER_V2).persist()
    cdc.merge_scd1(spark, ch, 0, target['scd1'])
    cdc.merge_scd2(spark, ch, 0, target['scd2'])


def compare(spark, live, rebuilt):
    cols = ['account_id', 'status', 'balance', 'branch', '_lsn', '_deleted']
    a = spark.read.format('delta').load(live).select(cols)
    b = spark.read.format('delta').load(rebuilt).select(cols)
    return a.exceptAll(b).count(), b.exceptAll(a).count()


class ServingStore:
    """A key-value store that accepts a row only if its LSN is newer. MongoDB, DynamoDB and PostgreSQL can all do this."""

    def __init__(self):
        self.rows = {}

    def upsert(self, rows):
        applied = 0
        for r in rows:
            if r._lsn > self.rows.get(r.account_id, {'lsn': -1})['lsn']:
                self.rows[r.account_id] = dict(lsn=r._lsn, deleted=r._deleted, status=r.status, balance=str(r.balance))
                applied += 1
        return applied


def main():
    base = workdir('cdc_project')
    src = os.path.join(base, 'topic')
    os.makedirs(src)
    spark = spark_session('cdc-project', delta=True)
    live = create(spark, base, '')
    for i, lines in enumerate(cdc.FILES):
        with open(os.path.join(src, f'part-{i:03d}.json'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    cdc.run(spark, src, os.path.join(base, 'checkpoint'), live, cdc.AFTER_V2, [])
    count = lambda p: spark.read.format('delta').load(p).count()
    print('live      ', {k: count(p) for k, p in live.items()})

    target = create(spark, base, '_rebuilt')
    rebuild(spark, live['bronze'], target)
    print('rebuilt   ', {k: count(target[k]) for k in ('scd1', 'scd2')})
    print('SCD1 rows only in live, only in rebuilt:', compare(spark, live['scd1'], target['scd1']))

    print('\nHistory of A-1, live (the late change, LSN 109, was skipped)')
    cols = ['balance', 'valid_from', 'valid_to', 'is_current', '_lsn']
    history = lambda p: (spark.read.format('delta').load(p).filter("account_id = 'A-1'")
                         .select('balance', F.date_format('valid_from', 'HH:mm:ss').alias('valid_from'),
                                 F.date_format('valid_to', 'HH:mm:ss').alias('valid_to'), 'is_current', '_lsn')
                         .orderBy('_lsn').collect())
    show(history(live['scd2']), cols)
    print('History of A-1, rebuilt (every change in LSN order)')
    show(history(target['scd2']), cols)

    store = ServingStore()
    current = spark.read.format('delta').load(live['scd1']).orderBy('account_id').collect()
    print('\nserving   applied', store.upsert(current), 'of', len(current))
    print('serving   applied', store.upsert(current), 'of', len(current), '(same rows sent again)')
    for k in sorted(store.rows):
        print('  ', k, store.rows[k])
    spark.stop()


if __name__ == '__main__':
    main()
