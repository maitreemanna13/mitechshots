"""Compare processing models on one day of events, under assumptions you can change.

    python models_lab.py

All costs below are assumptions for illustration, not measurements of any engine. Change them and rerun.
"""
from models import day_arrivals, fmt, percentile, run_batches, run_per_record

WORK = 0.05          # seconds of work per event (assumed)
RUN_OVERHEAD = 3.0   # fixed seconds per micro-batch: planning, offsets, commit (assumed)
JOB_START = 240.0    # fixed seconds per scheduled batch job, including starting a cluster (assumed)
PER_RECORD_EXTRA = 0.03   # extra seconds per event when every event is committed on its own (assumed)

MODELS = [  # (name, kind, interval, overhead, per_record, cluster always on?)
    ('daily batch', 'batch', 86_400, JOB_START, WORK, False),
    ('hourly batch', 'batch', 3_600, JOB_START, WORK, False),
    ('micro-batch, 60 s trigger', 'batch', 60, RUN_OVERHEAD, WORK, True),
    ('micro-batch, 5 s trigger', 'batch', 5, RUN_OVERHEAD, WORK, True),
    ('per-record', 'record', None, None, WORK + PER_RECORD_EXTRA, True),
]


def main():
    arrivals = day_arrivals()
    print(f'== One day: {len(arrivals):,} events, 1 per second, 15 per second from 10:00 to 11:00 ==')
    print(f'assumed: work {WORK} s/event, micro-batch overhead {RUN_OVERHEAD} s, job start {JOB_START:.0f} s, '
          f'per-record extra {PER_RECORD_EXTRA} s/event\n')
    print(f'{"model":27s} {"runs":>6s} {"p50":>9s} {"p99":>9s} {"max":>9s} {"busy":>7s} {"cluster up":>10s}')
    results = {}
    for name, kind, interval, overhead, per_record, always_on in MODELS:
        r = (run_batches(arrivals, interval, overhead, per_record) if kind == 'batch'
             else run_per_record(arrivals, per_record))
        results[name] = r
        up = max(86_400, r['end']) if always_on else r['busy']
        print(f'{name:27s} {r["runs"]:>6,d} {fmt(percentile(r["latencies"], 50)):>9s} '
              f'{fmt(percentile(r["latencies"], 99)):>9s} {fmt(max(r["latencies"])):>9s} '
              f'{r["busy"] / 3600:>6.1f}h {up / 3600:>9.1f}h')

    print('\n== Where the worst latency happens ==')
    for name in ('micro-batch, 60 s trigger', 'micro-batch, 5 s trigger', 'per-record'):
        lat = results[name]['latencies']
        worst = max(range(len(lat)), key=lat.__getitem__)
        a = arrivals[worst]
        print(f'{name:27s} event arriving {a // 3600:02d}:{a % 3600 // 60:02d}:{a % 60:02d} waits {fmt(lat[worst])}')

    print('\n== Peak hour, 5 s trigger: runs overrun the trigger and settle at a longer cycle ==')
    r = run_batches([s for s in arrivals if 36_000 <= s < 39_600], 5, RUN_OVERHEAD, WORK)
    print(f'runs {r["runs"]}, largest run {r["largest"]} events, '
          f'average cycle {3_600 / r["runs"]:.1f} s instead of 5 s')
    print(f'per-record at peak: work needed per second {15 * (WORK + PER_RECORD_EXTRA):.2f} s > 1 s, '
          'so a backlog builds until the peak ends')


if __name__ == '__main__':
    main()
