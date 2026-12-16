import unittest

from aws_local import clients, mock_aws
import orchestrate as O
import stream as S


class Sizing(unittest.TestCase):
    def test_write_bound(self):
        self.assertEqual(S.shards_needed(3000, 1, 1), 5)  # 3,000 records/s / 1,000 / 0.7

    def test_fan_out_removes_consumer_multiplier(self):
        self.assertLess(S.shards_needed(3000, 1, 3, fan_out=True), S.shards_needed(3000, 1, 3))


class Stream(unittest.TestCase):
    def test_hot_key_skews_one_shard(self):
        with mock_aws():
            k, d = clients('kinesis', 'dynamodb')
            S.create(k, d)
            per_shard, failed = S.produce(k, S.events(hot_share=0.3))
            self.assertEqual(failed, 0)
            self.assertGreater(max(per_shard.values()) / sum(per_shard.values()), 0.4)

    def test_crash_replays_but_state_sink_is_exact(self):
        with mock_aws():
            k, d = clients('kinesis', 'dynamodb')
            S.create(k, d)
            S.produce(k, S.events())
            append, state = S.AppendSink(), S.StateSink()
            with self.assertRaises(S.Crash):
                S.consume(k, d, [append, state], crash_at=250)
            S.consume(k, d, [append, state])
            self.assertEqual(len(append.rows), 1650)
            self.assertEqual(len(state.state), 400)
            self.assertTrue(all(v['stage'] == 'paid' for v in state.state.values()))
            self.assertEqual(S.consume(k, d, [append, state]), 0)

    def test_state_sink_ignores_older_versions(self):
        sink = S.StateSink()
        sink.write({'claim_id': 'C1', 'version': 3, 'stage': 'approved'})
        sink.write({'claim_id': 'C1', 'version': 2, 'stage': 'assessed'})
        self.assertEqual(sink.state['C1']['stage'], 'approved')
        self.assertEqual(sink.ignored, 1)


class Orchestration(unittest.TestCase):
    def test_retries_then_succeeds_with_backoff(self):
        tasks, calls = O.make_tasks(throttles=2)
        status, trace, clock = O.run(O.PIPELINE, tasks, {})
        self.assertEqual((status, calls['ingest']), ('SUCCEEDED', 3))
        self.assertEqual([e for _, _, e in trace if e.startswith('retry')], ['retry 1 after 10 s', 'retry 2 after 20 s'])

    def test_retries_exhausted_goes_to_catch(self):
        tasks, calls = O.make_tasks(throttles=4)
        status, trace, _ = O.run(O.PIPELINE, tasks, {})
        self.assertEqual((status, calls['ingest']), ('FAILED', 4))
        self.assertIn('Notify', [s for _, s, _ in trace])

    def test_choice_routes_bad_data(self):
        tasks, _ = O.make_tasks(bad_rows=7)
        status, trace, _ = O.run(O.PIPELINE, tasks, {})
        self.assertEqual(status, 'FAILED')
        self.assertIn((90, 'Gate', '-> Notify'), trace)

    def test_unmatched_error_without_catch_fails(self):
        definition = {'StartAt': 'T', 'States': {'T': {'Type': 'Task', 'Resource': 'ingest', 'End': True}}}
        tasks, _ = O.make_tasks(throttles=1)
        self.assertEqual(O.run(definition, tasks, {})[0], 'FAILED')


if __name__ == '__main__':
    unittest.main()
