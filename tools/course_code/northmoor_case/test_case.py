import copy
import unittest
from pipeline import build, check, run
from programme import PROGRAMME, parallel_run, phase_gates, still_reading


def nights(n, times=1):
    con = build()
    for night in range(1, n + 1):
        for _ in range(times):
            run(con, night)
    return con


class Case(unittest.TestCase):
    def test_a_lost_event_holds_the_day(self):
        con = nights(3)
        self.assertEqual([r[0] for r in con.execute('SELECT day FROM report ORDER BY day')], [1, 2])
        self.assertIn('[4]', check(con, 3))

    def test_the_held_day_is_published_when_complete(self):
        self.assertEqual(nights(4).execute('SELECT published_on FROM report WHERE day = 3').fetchone(), (4,))

    def test_running_twice_changes_nothing(self):
        q = 'SELECT * FROM report ORDER BY day'
        self.assertEqual(nights(8).execute(q).fetchall(), nights(8, 2).execute(q).fetchall())

    def test_every_difference_is_explained(self):
        days, cutover = parallel_run(nights(8), range(1, 9))
        self.assertTrue(all(rest == 0 for _, _, _, rest, _ in days))
        self.assertEqual(cutover, 8)

    def test_missing_evidence_keeps_a_gate_open(self):
        p = copy.deepcopy(PROGRAMME)
        p['definition of closed'] = ''
        self.assertFalse(dict((g[0], g[2]) for g in phase_gates(p))['B'])

    def test_readers_of_the_old_report(self):
        self.assertEqual(still_reading(9), ['branch control', 'treasury'])


if __name__ == '__main__':
    unittest.main()
