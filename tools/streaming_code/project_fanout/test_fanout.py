import unittest

from fanout import build, consistent_up_to, run


def rec(i, version=1):
    return {'id': f'T{i}', 'version': version, 'amount': i}


class FanoutTest(unittest.TestCase):
    def setUp(self):
        self.log, self.w = build()
        for i in range(6):
            self.log.append(rec(i))

    def test_one_failed_sink_does_not_stop_the_others(self):
        self.w['opensearch'].sink.down = True
        run(self.w)
        self.assertEqual([x.lag for x in self.w.values()], [0, 0, 6, 0])
        self.assertEqual(consistent_up_to(self.w.values()), 0)
        self.w['opensearch'].sink.down = False
        run(self.w)
        self.assertEqual(self.w['opensearch'].lag, 0)

    def test_rejected_record_goes_to_that_sinks_dlq_only(self):
        self.w['opensearch'].sink.rejects = {'T3'}
        run(self.w)
        self.assertEqual([d['record']['id'] for d in self.w['opensearch'].dlq], ['T3'])
        self.assertEqual(len(self.w['opensearch'].sink.ids()), 5)
        self.assertEqual(len(self.w['mongodb'].sink.ids()), 6)

    def test_crash_between_write_and_commit(self):
        for x in self.w.values():
            x.crash_before_commit = True
        run(self.w)
        self.assertEqual(len(self.w['delta'].sink.rows), 6)           # repeated batch skipped
        self.assertEqual(len(self.w['mongodb'].sink.docs), 6)         # repeated upsert harmless
        self.assertEqual(len(self.w['topic'].sink.records), 8)        # plain append: one batch of two, twice

    def test_replay_never_restores_an_old_version(self):
        self.log.append(rec(0, version=2))
        run(self.w)
        self.w['mongodb'].offset = 0
        self.w['mongodb'].step()                                      # replays version 1 of T0
        self.assertEqual(self.w['mongodb'].sink.docs['T0']['version'], 2)


if __name__ == '__main__':
    unittest.main()
