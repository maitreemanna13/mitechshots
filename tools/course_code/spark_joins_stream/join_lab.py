"""Stream-stream join with watermarks, and the progress metrics used to monitor it.

    python join_lab.py

Needs PySpark 3.5 and Java. Authorisations and captures arrive as two file streams, one file of each per
micro-batch (maxFilesPerTrigger=1, availableNow), so matches, unmatched rows and state sizes repeat exactly.
"""
import json
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, functions as F  # noqa: E402

from reference import left_outer  # noqa: E402

AUTHS = [  # one list per file / micro-batch: (auth_id, card, time)
    [('A1', 'c1', '10:00'), ('A2', 'c2', '10:01'), ('A3', 'c3', '10:02')],
    [('A4', 'c1', '10:08'), ('A5', 'c4', '10:09')],
    [('A6', 'c2', '10:30')],
    [('A7', 'c3', '10:50')],
]
CAPTURES = [  # (auth_id, amount, time)
    [('A1', 20, '10:03')],
    [('A2', 75, '10:07'), ('A4', 12, '10:10'), ('A3', 40, '10:20')],   # A3 captured 18 minutes later: no match
    [('A5', 9, '10:12'), ('A9', 30, '10:31')],                         # A9 has no authorisation
    [('A6', 55, '10:33')],
]


def session():
    spark = (SparkSession.builder.master('local[2]').appName('join_lab')
             .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
             .config('spark.sql.shuffle.partitions', '2')
             .config('spark.sql.session.timeZone', 'UTC').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def write(folder, batches, fields):
    os.makedirs(folder)
    for i, rows in enumerate(batches):
        path = os.path.join(folder, f'part-{i}.json')
        with open(path, 'w') as f:
            for r in rows:
                rec = dict(zip(fields, r))
                rec[fields[-1]] = f'2026-01-01 {rec[fields[-1]]}:00'
                f.write(json.dumps(rec) + '\n')
        os.utime(path, (1_700_000_000 + i, 1_700_000_000 + i))


def main():
    base = tempfile.mkdtemp(prefix='join_lab_')
    spark = session()
    try:
        write(os.path.join(base, 'auths'), AUTHS, ('auth_id', 'card', 'auth_ts'))
        write(os.path.join(base, 'caps'), CAPTURES, ('cap_id', 'amount', 'cap_ts'))
        auths = (spark.readStream.schema('auth_id string, card string, auth_ts timestamp')
                 .option('maxFilesPerTrigger', 1).json(os.path.join(base, 'auths'))
                 .withWatermark('auth_ts', '5 minutes'))
        caps = (spark.readStream.schema('cap_id string, amount int, cap_ts timestamp')
                .option('maxFilesPerTrigger', 1).json(os.path.join(base, 'caps'))
                .withWatermark('cap_ts', '5 minutes'))
        joined = auths.join(
            caps,
            F.expr('auth_id = cap_id AND cap_ts >= auth_ts AND cap_ts <= auth_ts + interval 10 minutes'),
            'leftOuter')
        emitted = {}

        def capture(df, batch_id):
            rows = df.select('auth_id', 'card', F.date_format('auth_ts', 'HH:mm').alias('at'), 'amount',
                             F.date_format('cap_ts', 'HH:mm').alias('ct')).collect()      # one action only
            emitted[batch_id] = sorted(f'{r.auth_id} {r.at} -> ' + (f'captured {r.amount} at {r.ct}'
                                                                     if r.amount is not None else 'NO CAPTURE')
                                       for r in rows)

        q = (joined.writeStream.foreachBatch(capture).option('checkpointLocation', os.path.join(base, 'ck'))
             .trigger(availableNow=True).start())
        q.awaitTermination()
        print('== Left outer join: authorisations to captures within 10 minutes (watermarks 5 minutes) ==')
        print(f'{"batch":>5s} {"rows in":>7s} {"watermark":>9s} {"state rows":>10s}  output')
        for p in q.recentProgress:
            wm = p.get('eventTime', {}).get('watermark', '')
            wm = 'none' if not wm or wm.startswith('1970') else wm[11:16]
            state = sum(s['numRowsTotal'] for s in p.get('stateOperators', []))
            out = emitted.get(p['batchId'], [])
            print(f'{p["batchId"]:>5d} {p["numInputRows"]:>7d} {wm:>9s} {state:>10d}  {out[0] if out else "-"}')
            for line in out[1:]:
                print(f'{"":>36s}{line}')
        streamed = sorted(line for lines in emitted.values() for line in lines)
        batch = left_outer([r for f in AUTHS for r in f], [r for f in CAPTURES for r in f])
        missing = [line for line in batch if line not in streamed]
        print(f'\nbatch reference rows not yet emitted by the stream: {missing}')
        print("  the join's watermark is the minimum of the two inputs (captures reach only 10:33 - 5 min), "
              "so A7 waits")
        print(f'every streamed row is in the batch reference: {all(line in batch for line in streamed)}')
        last = q.lastProgress
        print('\nwhat the last progress report contains (selected fields):')
        print(f'  sources: {len(last["sources"])}, each with startOffset/endOffset and numInputRows')
        print(f'  stateOperators[0]: operatorName={last["stateOperators"][0]["operatorName"]}, '
              f'numRowsTotal, numRowsUpdated, numRowsRemoved, numRowsDroppedByWatermark')
        print('  eventTime: watermark;  durationMs: per phase (varies run to run, not printed)')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
