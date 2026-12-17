import unittest

import engine as E


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = E.generate()
        cls.ge = E.from_ge(open('suite.json').read())
        cls.soda = E.from_soda(open('checks.yml').read())

    def test_parsers_agree(self):
        self.assertEqual(len(self.ge), len(self.soda))
        for g, s in zip(self.ge, self.soda):
            self.assertEqual((g.column, g.kind, g.params, round(g.mostly, 6), g.severity),
                             (s.column, s.kind, s.params, round(s.mostly, 6), s.severity))

    def test_mostly(self):
        c = E.Check('x', 'a', 'not_null', mostly=0.5)
        self.assertTrue(E.run(c, [{'a': 1}, {'a': None}])[0])
        self.assertFalse(E.run(E.Check('x', 'a', 'not_null'), [{'a': 1}, {'a': None}])[0])

    def test_nulls_ignored_by_value_checks(self):
        c = E.Check('x', 'a', 'in_set', {'values': {'A'}})
        self.assertTrue(E.run(c, [{'a': None}, {'a': 'A'}])[0])

    def test_gate_and_quarantine(self):
        results = [(c, E.run(c, self.rows)) for c in self.ge]
        self.assertEqual(E.gate(results)[0], 'STOP')
        good, held = E.quarantine(self.rows, self.ge)
        self.assertEqual(E.gate([(c, E.run(c, good)) for c in self.ge])[0], 'PUBLISH')
        self.assertEqual(len({r['txn_id'] for r in self.rows}), len({r['txn_id'] for r in good}) +
                         len({r['txn_id'] for r in held} - {r['txn_id'] for r in good}))

    def test_unsupported_soda(self):
        with self.assertRaises(ValueError):
            E.from_soda('checks for t:\n  - freshness(ts) < 1d\n')


if __name__ == '__main__':
    unittest.main()
