"""PostgreSQL -> Debezium -> Kafka -> PySpark -> Delta Lake: bronze, SCD Type 1 and SCD Type 2 with MERGE.

Runs locally with no broker: each file line carries what a Kafka record gives you (partition, offset,
key and value as strings, value null for a tombstone). Debezium is configured with the JSON converter and
schemas disabled, so each value is the change-event envelope: before, after, source, op, ts_ms.
"""
import json
import os

from delta.tables import DeltaTable
from pyspark.sql import Window, functions as F, types as T

from common import spark_session, workdir, show

APP_ID = 'accounts-cdc-v1'          # stable per query: Delta uses it with the batch id to skip repeated writes

AFTER_V1 = 'account_id string, customer_id string, status string, balance decimal(18,2)'
AFTER_V2 = AFTER_V1 + ', branch string'                 # producer added an optional column (backward compatible)
RECORD = T.StructType([T.StructField('partition', T.IntegerType()), T.StructField('offset', T.LongType()),
                       T.StructField('key', T.StringType()), T.StructField('value', T.StringType())])


def envelope_schema(after_ddl):
    return (f'before struct<{after_ddl.replace(" string", ": string").replace(" decimal", ": decimal")}>, '
            f'after struct<{after_ddl.replace(" string", ": string").replace(" decimal", ": decimal")}>, '
            'source struct<lsn: long, ts_ms: long, snapshot: string>, op string, ts_ms long')


# ---------- the micro-batch logic ----------

def changes(batch, after_ddl):
    """Parse envelopes, drop tombstones, and keep one row per change with the fields SCD logic needs."""
    cols = [c.split()[0] for c in after_ddl.split(', ')]
    e = batch.filter(F.col('value').isNotNull()).select('offset', F.from_json('value', envelope_schema(after_ddl)).alias('e'))
    image = F.when(F.col('e.op') == 'd', F.col('e.before')).otherwise(F.col('e.after'))
    return e.select(*[image[c].alias(c) for c in cols],
                    F.col('e.op').alias('_op'), F.col('e.source.lsn').alias('_lsn'),
                    (F.col('e.source.ts_ms') / 1000).cast('timestamp').alias('_source_ts'), 'offset')


def evolve(spark, path, df, ignore=('offset',)):
    """Add new nullable columns to the table before MERGE. A changed type fails loudly instead."""
    target = {f.name: f.dataType for f in spark.read.format('delta').load(path).schema}
    for f in df.schema:
        if f.name in ignore:
            continue
        if f.name not in target:
            spark.sql(f'ALTER TABLE delta.`{path}` ADD COLUMNS ({f.name} {f.dataType.simpleString()})')
            print(f'  schema evolution: added column {f.name} to {os.path.basename(path)}')
        elif target[f.name] != f.dataType:
            raise ValueError(f'type change on {f.name}: {target[f.name]} -> {f.dataType}')


def write_bronze(batch, batch_id, path):
    """Append the raw records. txnAppId + txnVersion make a retried batch a no-op."""
    (batch.withColumn('_batch_id', F.lit(batch_id).cast('long')).write.format('delta').mode('append')
     .option('txnAppId', APP_ID + '-bronze').option('txnVersion', batch_id).save(path))


def merge_scd1(spark, ch, batch_id, path):
    """Current state. Latest change per key wins; older LSNs are ignored; deletes are soft so late updates cannot resurrect a row."""
    w = Window.partitionBy('account_id').orderBy(F.col('_lsn').desc(), F.col('offset').desc())
    latest = (ch.withColumn('rn', F.row_number().over(w)).filter('rn = 1').drop('rn', 'offset')
              .withColumn('_deleted', F.col('_op') == 'd').withColumn('_batch_id', F.lit(batch_id).cast('long')))
    evolve(spark, path, latest)
    cols = [c for c in latest.columns]
    (DeltaTable.forPath(spark, path).alias('t')
     .merge(latest.alias('s'), 't.account_id = s.account_id')
     .whenMatchedUpdate(condition='s._lsn > t._lsn', set={c: f's.{c}' for c in cols})
     .whenNotMatchedInsert(values={c: f's.{c}' for c in cols})
     .execute())


def merge_scd2(spark, ch, batch_id, path):
    """Full history. Every change in the batch becomes a version; one MERGE closes the old current row and inserts the new ones."""
    hist = spark.read.format('delta').load(path)
    seen = hist.groupBy('account_id').agg(F.max('_lsn').alias('seen_lsn'))
    fresh = (ch.join(seen, 'account_id', 'left')
             .filter(F.col('seen_lsn').isNull() | (F.col('_lsn') > F.col('seen_lsn'))).drop('seen_lsn'))
    w = Window.partitionBy('account_id').orderBy('_lsn', 'offset')
    ordered = (fresh.withColumn('valid_to', F.lead('_source_ts').over(w))
               .withColumn('is_last', F.lead('_lsn').over(w).isNull())
               .withColumn('rank', F.row_number().over(w)))
    versions = (ordered.filter("_op != 'd'")
                .select(F.lit(None).cast('string').alias('merge_key'), '*')
                .withColumn('is_current', F.col('is_last'))
                .withColumn('valid_from', F.col('_source_ts')))
    closers = (ordered.filter('rank = 1')                      # the first change per key ends the stored current row
               .select(F.col('account_id').alias('merge_key'), '*')
               .withColumn('is_current', F.lit(False)).withColumn('valid_from', F.col('_source_ts')))
    staged = versions.unionByName(closers).drop('is_last', 'rank', 'offset').withColumn('_batch_id', F.lit(batch_id).cast('long'))
    evolve(spark, path, staged.drop('merge_key'))
    cols = [c for c in staged.columns if c != 'merge_key']
    (DeltaTable.forPath(spark, path).alias('t')
     .merge(staged.alias('s'), 't.account_id = s.merge_key AND t.is_current = true')
     .whenMatchedUpdate(set={'is_current': 'false', 'valid_to': 's.valid_from'})
     .whenNotMatchedInsert(condition='s.merge_key IS NULL', values={c: f's.{c}' for c in cols})
     .execute())


def make_processor(spark, paths, after_ddl, log):
    def process(batch, batch_id):
        batch.persist()
        write_bronze(batch, batch_id, paths['bronze'])
        ch = changes(batch, after_ddl).persist()
        merge_scd1(spark, ch, batch_id, paths['scd1'])
        merge_scd2(spark, ch, batch_id, paths['scd2'])
        log.append((batch_id, batch.count(), batch.filter('value IS NULL').count(), ch.count()))
        ch.unpersist()
        batch.unpersist()
    return process


# ---------- sample change events ----------

def ev(off, op, lsn, sec, before=None, after=None, key='A-1'):
    value = None if op is None else json.dumps({
        'before': before, 'after': after, 'op': op, 'ts_ms': 1796119200000 + sec * 1000 + 50,
        'source': {'lsn': lsn, 'ts_ms': 1796119200000 + sec * 1000, 'snapshot': 'true' if op == 'r' else 'false'}})
    return json.dumps({'partition': 0, 'offset': off, 'key': json.dumps({'account_id': key}), 'value': value})


def acct(aid, cust, status, bal, **extra):
    return dict(account_id=aid, customer_id=cust, status=status, balance=bal, **extra)


A1, A2, A3 = acct('A-1', 'C-101', 'ACTIVE', 1000), acct('A-2', 'C-102', 'ACTIVE', 500), acct('A-3', 'C-103', 'ACTIVE', 50)
FILES = [
    [ev(0, 'r', 100, 0, after=A1), ev(1, 'r', 101, 0, after=A2, key='A-2'), ev(2, 'r', 102, 0, after=A3, key='A-3')],
    [ev(3, 'u', 110, 60, A1, acct('A-1', 'C-101', 'ACTIVE', 1200)),
     ev(4, 'c', 111, 65, after=acct('A-4', 'C-101', 'ACTIVE', 0), key='A-4'),
     ev(5, 'u', 112, 70, acct('A-1', 'C-101', 'ACTIVE', 1200), acct('A-1', 'C-101', 'ACTIVE', 1150)),
     ev(6, 'd', 113, 80, before=A3, key='A-3'),
     ev(7, None, None, 80, key='A-3')],                                           # tombstone after the delete
    [ev(8, 'u', 109, 55, A1, acct('A-1', 'C-101', 'ACTIVE', 1100)),               # arrives late: LSN 109 < 112
     ev(9, 'u', 120, 120, A2, acct('A-2', 'C-102', 'FROZEN', 500, branch='Pune'), key='A-2'),
     ev(4, 'c', 111, 65, after=acct('A-4', 'C-101', 'ACTIVE', 0), key='A-4')],    # redelivered duplicate
]


def expected_state():
    """Reconciliation reference: apply every event in LSN order in plain Python."""
    state, events = {}, []
    for f in FILES:
        for line in f:
            r = json.loads(line)
            if r['value']:
                events.append(json.loads(r['value']))
    for e in sorted(events, key=lambda e: e['source']['lsn']):
        key = (e['after'] or e['before'])['account_id']
        if e['op'] == 'd':
            state.pop(key, None)
        else:
            state[key] = (e['after']['status'], float(e['after']['balance']))
    return state


# ---------- the run ----------

def run(spark, src, chk, paths, after_ddl, log):
    q = (spark.readStream.schema(RECORD).option('maxFilesPerTrigger', 1).json(src)
         .writeStream.foreachBatch(make_processor(spark, paths, after_ddl, log))
         .option('checkpointLocation', chk).trigger(availableNow=True).start())
    q.awaitTermination()


def print_tables(spark, paths):
    print('  SCD Type 1 (current state, soft deletes):')
    show(spark.read.format('delta').load(paths['scd1']).orderBy('account_id').collect(),
         [c for c in ['account_id', 'status', 'balance', 'branch', '_op', '_lsn', '_deleted', '_batch_id']
          if c in spark.read.format('delta').load(paths['scd1']).columns])
    print('  SCD Type 2 (history):')
    h = spark.read.format('delta').load(paths['scd2'])
    show(h.select('account_id', 'status', 'balance', *(['branch'] if 'branch' in h.columns else []),
                  F.date_format('valid_from', 'HH:mm:ss').alias('valid_from'), F.date_format('valid_to', 'HH:mm:ss').alias('valid_to'),
                  'is_current', '_lsn').orderBy('account_id', '_lsn').collect(),
         ['account_id', 'status', 'balance'] + (['branch'] if 'branch' in h.columns else []) + ['valid_from', 'valid_to', 'is_current', '_lsn'])


def main():
    base = workdir('cdc_delta')
    src, chk = os.path.join(base, 'topic'), os.path.join(base, 'checkpoint')
    paths = {k: os.path.join(base, k) for k in ('bronze', 'scd1', 'scd2')}
    spark = spark_session('cdc-delta', delta=True)
    spark.sql(f"CREATE TABLE delta.`{paths['bronze']}` (partition INT, offset BIGINT, key STRING, value STRING, _batch_id BIGINT) USING delta")
    spark.sql(f"CREATE TABLE delta.`{paths['scd1']}` (account_id STRING, customer_id STRING, status STRING, balance DECIMAL(18,2), "
              "_op STRING, _lsn BIGINT, _source_ts TIMESTAMP, _deleted BOOLEAN, _batch_id BIGINT) USING delta")
    spark.sql(f"CREATE TABLE delta.`{paths['scd2']}` (account_id STRING, customer_id STRING, status STRING, balance DECIMAL(18,2), "
              "_op STRING, _lsn BIGINT, _source_ts TIMESTAMP, valid_from TIMESTAMP, valid_to TIMESTAMP, is_current BOOLEAN, "
              "_batch_id BIGINT) USING delta")
    os.makedirs(src)
    log = []

    print('== Run 1: snapshot and first changes (schema v1) ==')
    for i, f in enumerate(FILES[:2]):
        open(os.path.join(src, f'part-{i:03d}.json'), 'w').write('\n'.join(f) + '\n')
    run(spark, src, chk, paths, AFTER_V1, log)
    print_tables(spark, paths)

    print('\n== Run 2: restart from the same checkpoint with schema v2; a new file has arrived ==')
    open(os.path.join(src, 'part-002.json'), 'w').write('\n'.join(FILES[2]) + '\n')
    run(spark, src, chk, paths, AFTER_V2, log)
    print_tables(spark, paths)
    print('  batches (batch_id, records, tombstones, changes):', log)

    print('\n== Retry: batch 1 runs again (as if the job crashed before committing its checkpoint) ==')
    counts = lambda: tuple(spark.read.format('delta').load(paths[k]).count() for k in ('bronze', 'scd1', 'scd2'))
    before = counts()
    batch1 = spark.read.schema(RECORD).json(os.path.join(src, 'part-001.json'))
    make_processor(spark, paths, AFTER_V2, [])(batch1, 1)
    print(f'  rows (bronze, scd1, scd2) before {before} after {counts()}')

    print('\n== Reconciliation against the source, replayed in LSN order ==')
    exp = expected_state()
    got = {r.account_id: (r.status, float(r.balance)) for r in
           spark.read.format('delta').load(paths['scd1']).filter('NOT _deleted').collect()}
    cur = {r.account_id: (r.status, float(r.balance)) for r in
           spark.read.format('delta').load(paths['scd2']).filter('is_current').collect()}
    print(f'  source keys {len(exp)}, SCD1 live keys {len(got)}, SCD2 current keys {len(cur)}, '
          f'mismatches {sum(exp.get(k) != got.get(k) for k in set(exp) | set(got))} / {sum(exp.get(k) != cur.get(k) for k in set(exp) | set(cur))}')
    assert exp == got == cur
    assert before == counts()
    spark.stop()


if __name__ == '__main__':
    main()
