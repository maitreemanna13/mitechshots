import copy
import unittest
from checks import check_batch, compare, drift, needed_version
from contract import CONSUMERS, ORDERS_V1, batch


class Contracts(unittest.TestCase):
    def test_rows_are_split(self):
        good, quarantine, stop = check_batch(batch(), ORDERS_V1, 1)
        self.assertEqual((len(good), len(quarantine), stop), (5, 5, []))
        self.assertEqual(sum(r['amount_pence'] for r in good), 8000)

    def test_each_bad_row_has_one_problem(self):
        self.assertTrue(all(len(p) == 1 for _, p in check_batch(batch(), ORDERS_V1, 1)[1]))

    def test_late_batch_stops(self):
        self.assertIn('3 hours old, promised 2', check_batch(batch(), ORDERS_V1, 3)[2])

    def test_rename_is_breaking_and_names_finance(self):
        new = copy.deepcopy(ORDERS_V1); new['fields']['amount_minor'] = new['fields'].pop('amount_pence')
        changes = compare(ORDERS_V1, new, CONSUMERS)
        self.assertEqual(needed_version('1.0', changes), '2.0')
        self.assertIn(('amount_pence', 'breaking', 'field removed', ['finance.revenue']), changes)

    def test_optional_field_is_minor(self):
        new = copy.deepcopy(ORDERS_V1); new['fields']['x'] = {'type': 'str', 'required': False}
        self.assertEqual(needed_version('1.0', compare(ORDERS_V1, new, CONSUMERS)), '1.1')

    def test_drift(self):
        self.assertEqual(drift(9600, [8000] * 7, 10), (20.0, True))
        self.assertEqual(drift(8400, [8000] * 7, 10), (5.0, False))


if __name__ == '__main__':
    unittest.main()
