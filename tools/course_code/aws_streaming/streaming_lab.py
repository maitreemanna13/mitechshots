"""Module 11 lab: Kinesis shards, hot keys and checkpointed consumers (boto3 on moto), then Step Functions-style
retries and catches (Python model). No AWS account is used."""
import json

from aws_local import clients, mock_aws
import orchestrate as O
import stream as S


def part1_sizing():
    print('1. Shard sizing (limits per shard: write 1 MB/s or 1,000 records/s; read 2 MB/s)')
    for eps, kb, consumers, efo in [(3000, 1, 1, False), (3000, 1, 3, False), (3000, 1, 3, True),
                                    (800, 4, 2, False)]:
        mode = 'enhanced fan-out' if efo else 'shared reads'
        print(f'   {eps:>5} events/s x {kb} KB, {consumers} consumer(s), {mode:<16}: '
              f'{S.shards_needed(eps, kb, consumers, efo)} shards')


def part2_keys():
    print('\n2. Partition keys on a 4-shard stream (1,600 events)')
    for label, share in [('claim_id keys', 0.0), ('30% on one bulk key', 0.3)]:
        with mock_aws():
            k, d = clients('kinesis', 'dynamodb')
            S.create(k, d)
            per_shard, failed = S.produce(k, S.events(hot_share=share))
            counts = [per_shard[s] for s in sorted(per_shard)]
            top = max(counts)
            print(f'   {label:<20} per shard {counts}  hottest {top / sum(counts):.0%} (even = 25%), failed {failed}')
            print(f'   {"":<20} at 3,000 events/s that shard takes {3000 * top / sum(counts):,.0f} records/s '
                  f'(limit 1,000)')


def part3_checkpoints():
    print('\n3. Consumer crash and restart (checkpoint after each batch of 100)')
    with mock_aws():
        k, d = clients('kinesis', 'dynamodb')
        S.create(k, d)
        evs = S.events()
        S.produce(k, evs)
        append, state = S.AppendSink(), S.StateSink()
        try:
            S.consume(k, d, [append, state], crash_at=250)
        except S.Crash as c:
            print(f'   first run: {c}')
        more = S.consume(k, d, [append, state])
        print(f'   restart read {more} records from the checkpoints')
        ids = [r['event_id'] for r in append.rows]
        print(f'   append sink: {len(append.rows)} rows for {len(evs)} events, {len(ids) - len(set(ids))} duplicates')
        paid = sum(1 for v in state.state.values() if v['stage'] == 'paid')
        print(f'   state sink:  {len(state.state)} claims, {paid} at "paid", {state.ignored} stale or repeated '
              f'events ignored')
        again = S.consume(k, d, [append, state])
        print(f'   third run with nothing new: {again} records read')


def part4_orchestration():
    print('\n4. Orchestration: Retry with backoff, Catch and Choice (Amazon States Language subset)')
    print('   Ingest Retry: ' + json.dumps(O.PIPELINE['States']['Ingest']['Retry'][0]))
    for label, throttles, bad in [('2 throttles, clean data', 2, 0), ('4 throttles', 4, 0),
                                  ('clean ingest, 7 bad rows', 0, 7)]:
        tasks, calls = O.make_tasks(throttles=throttles, bad_rows=bad)
        status, trace, clock = O.run(O.PIPELINE, tasks, {})
        print(f'   {label}: {status} at {clock} s, ingest called {calls["ingest"]} time{"s" if calls["ingest"] > 1 else ""}')
        for t, state, event in trace:
            print(f'      {t:>4} s  {state:<8} {event}')


if __name__ == '__main__':
    part1_sizing()
    part2_keys()
    part3_checkpoints()
    part4_orchestration()
