import unittest

import owners as O


class Owners(unittest.TestCase):
    def test_findings(self):
        f = O.findings()
        self.assertEqual(sum(1 for x in f if x[0] == 1), 4)
        self.assertIn((1, 'liquidity', 'no accountable owner'), f)

    def test_loads(self):
        self.assertEqual(O.loads()['ben'], 14)

    def test_rebalance_respects_rules(self):
        new, moves = O.rebalance()
        owners = {r[0]: r[3] for r in O.REGISTER}
        for name, old, to in moves:
            if to:
                self.assertNotIn(to, owners[name])
                self.assertEqual(O.PEOPLE[to][0], dict((r[0], r[1]) for r in O.REGISTER)[name])
        self.assertTrue(all(l <= O.MAX_LOAD for l in O.loads(new).values()))

    def test_hiring_places_everything(self):
        O.PEOPLE['kai'] = ('retail', True)
        try:
            _, moves = O.rebalance()
            self.assertTrue(all(to for _, _, to in moves))
        finally:
            del O.PEOPLE['kai']


if __name__ == '__main__':
    unittest.main()
