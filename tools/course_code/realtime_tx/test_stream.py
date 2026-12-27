import unittest

import stream as S


def ev(tx, card, amount, t, arrival):
    return dict(tx_id=tx, card=card, amount=amount, event_time=t, arrival=arrival)


class StreamTests(unittest.TestCase):
    def test_dedupe_ignores_redelivery(self):
        events = [ev('a', 'C1', 10.0, 5, 5), ev('a', 'C1', 10.0, 5, 6), ev('b', 'C1', 1.0, 200, 200)]
        _, emitted = S.run(events, True, 0)
        self.assertEqual(emitted[0][:2], (0, 10.0))
        _, emitted = S.run(events, False, 0)
        self.assertEqual(emitted[0][:2], (0, 20.0))

    def test_late_event_dropped_without_lateness(self):
        events = [ev('a', 'C1', 1.0, 10, 10), ev('b', 'C1', 1.0, 70, 70), ev('c', 'C1', 5.0, 20, 75)]
        p, emitted = S.run(events, True, 0)
        self.assertEqual(p.late, 1)
        self.assertEqual({w: t for w, t, _, _ in emitted}[0], 1.0)

    def test_lateness_keeps_window_open(self):
        events = [ev('a', 'C1', 1.0, 10, 10), ev('b', 'C1', 1.0, 70, 70), ev('c', 'C1', 5.0, 20, 75)]
        p, emitted = S.run(events, True, 30)
        self.assertEqual(p.late, 0)
        self.assertEqual({w: t for w, t, _, _ in emitted}[0], 6.0)

    def test_corrections_fix_closed_window(self):
        events = [ev('a', 'C1', 1.0, 10, 10), ev('b', 'C1', 1.0, 70, 70), ev('c', 'C1', 5.0, 20, 75)]
        p, emitted = S.run(events, True, 0, True)
        self.assertEqual(p.corrected, 1)
        self.assertEqual({w: t for w, t, _, _ in emitted}[0], 6.0)

    def test_full_run_matches_truth_with_corrections(self):
        events = S.generate()
        totals, alerts = S.truth(events)
        p, emitted = S.run(events, True, 10, True)
        self.assertEqual(S.score(emitted, totals)[0], len(totals))
        self.assertEqual(p.alerts, alerts)

    def test_upsert_sink_survives_replay(self):
        events = S.generate()
        totals, _ = S.truth(events)
        repeated, _, upsert = S.crash_and_replay(events, 10, 3000, 4000)
        self.assertGreater(repeated, 0)
        self.assertAlmostEqual(upsert, sum(totals.values()), places=2)


if __name__ == '__main__':
    unittest.main()
