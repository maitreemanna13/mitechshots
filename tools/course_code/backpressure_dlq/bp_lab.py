"""Backpressure, retries, dead letter queues and replay.

    python bp_lab.py

Pure Python, deterministic simulation (one tick = one minute).
"""
from sim import blocking, flow, make_messages, order_violations, overtaken, replay_into, retry_topics

ARRIVALS = [800] * 10 + [1500] * 10 + [800] * 40   # records per minute: a 10-minute peak
CAPACITY = 1000


def backpressure():
    print(f'== 1. A 10-minute peak of 1,500/min against a capacity of {CAPACITY:,}/min ==')
    for label, limit in (('no backpressure (fetch everything)', None), ('backpressure (max 2,000 in flight)', 2000)):
        trace, cleared = flow(ARRIVALS, CAPACITY, limit)
        peak_lag = max(l for l, _ in trace)
        peak_mem = max(m for _, m in trace)
        print(f'{label:36s} peak Kafka lag {peak_lag:5,d}  peak in memory {peak_mem:5,d}  backlog cleared at '
              f'minute {cleared}')
    backlog = 10 * (1500 - CAPACITY)
    print(f'backlog after the peak {backlog:,}; drain rate {CAPACITY - 800}/min -> {backlog // (CAPACITY - 800)} '
          f'minutes to catch up')


def retries():
    msgs, failures = make_messages()
    print('\n== 2. 20 messages over 4 keys; #5 fails once, #13 twice, #9 always (poison) ==')
    t, applied, dlq = blocking(msgs, failures)
    print(f'blocking retries        finished at minute {t:3d}  DLQ {dlq}  order violations {order_violations(applied)}')
    t, applied, dlq = retry_topics(msgs, failures)
    print(f'retry topics            finished at minute {t:3d}  DLQ {dlq}  order violations {order_violations(applied)}')
    print(f'  messages applied after a later message for the same key: {overtaken(applied)}')
    t, applied, dlq = retry_topics(msgs, failures, park_keys=True)
    print(f'retry topics + park key finished at minute {t:3d}  DLQ {dlq}  order violations {order_violations(applied)}')
    k1 = [i for _, i, key in applied if key == 'k1']
    print(f'  key k1 applied: {k1} (9 is in the DLQ; 13 and 17 waited behind it)')


def replay():
    print('\n== 3. Replay ==')
    msgs, failures = make_messages()
    _, applied, dlq = retry_topics(msgs, failures, park_keys=True)
    sink = {i for _, i, _ in applied}
    print(f'sink after the run: {len(sink)} of 20 messages; DLQ holds {dlq}')
    print(f'bug fixed, DLQ replayed: {replay_into(sink, dlq)} new; sink now {len(sink)}')
    print(f'repair job replays messages 0-11 again: {replay_into(sink, range(12))} new; sink still {len(sink)}')


if __name__ == '__main__':
    backpressure()
    retries()
    replay()
