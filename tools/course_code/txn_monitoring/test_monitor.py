import unittest

from monitor import ARRIVALS, Monitor, checksum, open_ids, reconcile, reference, run


class Reference(unittest.TestCase):
    def test_alerts(self):
        self.assertEqual(sorted(reference(ARRIVALS)), ['BLOCKED:T08', 'OVER_LIMIT:T03', 'OVER_LIMIT:T10',
                                                       'TRAVEL:T07', 'TRAVEL:T13', 'VELOCITY:T06'])

    def test_limit_as_of_event_time(self):
        self.assertNotIn('OVER_LIMIT:T09', reference(ARRIVALS))


class Streaming(unittest.TestCase):
    def setUp(self):
        self.alerts, self.late = {}, {}
        self.m, self.pending = run(ARRIVALS, self.alerts, self.late)

    def test_late_and_pending(self):
        self.assertEqual(list(self.late), ['T13'])
        self.assertEqual(self.pending, 4)

    def test_duplicate_ignored(self):
        self.assertEqual(self.m.state['seen'].count('T05'), 1)

    def test_watermark_is_minimum_of_inputs(self):
        m = Monitor()
        for item in ARRIVALS[:17]:          # controls have reached 10:06:40, transactions 10:09:20
            m.process(item, {}, {})
        self.assertEqual(m.watermark, 400 - 60)

    def test_reconcile(self):
        added, withdrawn = reconcile(self.alerts, self.late, ARRIVALS)
        self.assertEqual((added, withdrawn), (['TRAVEL:T13'], ['TRAVEL:T10']))
        self.assertEqual(open_ids(self.alerts), sorted(reference(ARRIVALS)))


class Recovery(unittest.TestCase):
    def test_every_crash_point_same_store(self):
        base = {}
        run(ARRIVALS, base, {})
        for every in (1, 3, 5, 7):
            for crash in range(1, len(ARRIVALS) + 1):
                store = {}
                run(ARRIVALS, store, {}, checkpoint_every=every, crash_after=crash)
                self.assertEqual(checksum(store), checksum(base), (every, crash))


if __name__ == '__main__':
    unittest.main()
