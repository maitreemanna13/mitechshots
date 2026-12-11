"""Event-time windows and watermarks in Spark Structured Streaming.

    python watermark_lab.py

Needs PySpark 3.5 and Java. Five input files arrive as five micro-batches (maxFilesPerTrigger=1, availableNow), so
watermarks, emitted windows and dropped rows are the same on every run.
"""
import json
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, functions as F  # noqa: E402

from windows import sessions, sliding, tumbling  # noqa: E402

FILES = [  # (event time, card) per file; each file becomes one micro-batch
    [('10:00:10', 'a'), ('10:01:30', 'b'), ('10:04:50', 'a')],
    [('10:06:00', 'a'), ('10:05:30', 'b'), ('10:03:00', 'b')],   # 10:03:00 is late, but within the delay
    [('10:12:00', 'a'), ('10:02:00', 'a'), ('10:11:00', 'b')],   # 10:02:00 is behind the watermark, window open
    [('10:20:00', 'b'), ('10:04:00', 'a')],                      # 10:04:00: window finalised in this batch
    [('10:21:00', 'a'), ('10:01:00', 'b')],                      # 10:01:00: window state already removed
]


def session():
    spark = (SparkSession.builder.master('local[2]').appName('watermark_lab')
             .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
             .config('spark.sql.shuffle.partitions', '2')
             .config('spark.sql.session.timeZone', 'UTC').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def write_inputs(folder):
    os.makedirs(folder)
    for i, rows in enumerate(FILES):
        path = os.path.join(folder, f'events-{i}.json')
        with open(path, 'w') as f:
            for t, card in rows:
                f.write(json.dumps({'ts': f'2026-01-01 {t}', 'card': card}) + '\n')
        os.utime(path, (1_700_000_000 + i, 1_700_000_000 + i))


def run(spark, inp, ck, mode):
    events = (spark.readStream.schema('ts timestamp, card string').option('maxFilesPerTrigger', 1).json(inp))
    counts = (events.withWatermark('ts', '2 minutes')
              .groupBy(F.window('ts', '5 minutes'))
              .agg(F.count('*').alias('events')))
    emitted = []

    def capture(df, batch_id):
        # one action only, sorted in Python: an orderBy here would run the batch's plan a second time (to sample
        # the sort range), and the stateful metrics would be counted twice
        rows = df.select(F.date_format('window.start', 'HH:mm').alias('s'),
                         F.date_format('window.end', 'HH:mm').alias('e'), 'events').collect()
        emitted.append((batch_id, [f'{r.s}-{r.e}: {r.events}' for r in sorted(rows)]))

    q = (counts.writeStream.outputMode(mode).foreachBatch(capture).option('checkpointLocation', ck)
         .trigger(availableNow=True).start())
    q.awaitTermination()
    out = dict(emitted)
    print(f'\n== {mode} mode: 5-minute windows, watermark delay 2 minutes ==')
    print(f'{"batch":>5s} {"rows in":>7s} {"watermark used":>15s} {"dropped late":>12s}  emitted')
    for p in q.recentProgress:
        wm = p.get('eventTime', {}).get('watermark', '-')
        wm = 'none' if wm == '-' or wm.startswith('1970') else wm[11:19]
        dropped = sum(s.get('numRowsDroppedByWatermark', 0) for s in p.get('stateOperators', []))
        print(f'{p["batchId"]:>5d} {p["numInputRows"]:>7d} {wm:>15s} {dropped:>12d}  '
              f'{", ".join(out.get(p["batchId"], [])) or "-"}')


def python_windows():
    print('== Window assignment (seconds after 10:00) ==')
    t = 290                                              # 10:04:50
    print(f'tumbling 300 s:          {tumbling(t, 300)}')
    print(f'sliding 300 s every 60 s: {sliding(t, 300, 60)}')
    times = [10, 90, 290, 360, 330, 180, 720, 660]
    print(f'sessions, gap 120 s:     {sessions(times, 120)}')


def main():
    python_windows()
    base = tempfile.mkdtemp(prefix='watermark_lab_')
    spark = session()
    try:
        write_inputs(os.path.join(base, 'in'))
        for mode in ('append', 'update'):
            run(spark, os.path.join(base, 'in'), os.path.join(base, f'ck-{mode}'), mode)
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
