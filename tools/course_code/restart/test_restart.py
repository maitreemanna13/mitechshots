import unittest
from deps import STEPS, levels, run
from writes import append, count, replace_partition, table


class Restart(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(levels(STEPS)[-1], ['report'])
        self.assertEqual(len(levels(STEPS)), 5)

    def test_cycle(self):
        with self.assertRaises(ValueError):
            levels(dict(STEPS, extract_policies=['report']))

    def test_restart_runs_only_remaining(self):
        state = {'fail': True}

        def action(step):
            if step == 'claims_fact' and state['fail']:
                state['fail'] = False
                raise RuntimeError
        cp = {}
        self.assertEqual(len(run(STEPS, cp, action, 'd')), 7)
        self.assertEqual(run(STEPS, cp, action, 'd'), ['claims_fact', 'report'])

    def test_idempotent_write(self):
        for write, expect in ((append, 10), (replace_partition, 4)):
            con = table()
            try:
                write(con, 'd', fail_after=2)
            except RuntimeError:
                pass
            write(con, 'd')
            write(con, 'd')
            self.assertEqual(count(con, 'd'), expect)


if __name__ == '__main__':
    unittest.main()
