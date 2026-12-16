import unittest

from aws_local import clients, mock_aws
import cost as C


class Tags(unittest.TestCase):
    def test_inventory_includes_untagged_and_compliance(self):
        with mock_aws():
            s3, ddb, kin = clients('s3', 'dynamodb', 'kinesis')
            C.create(s3, ddb, kin)
            inv = C.inventory(s3, ddb, kin)
            self.assertEqual(inv['tmp-scratch-7'], {})
            ratio, missing = C.compliance(inv)
            self.assertAlmostEqual(ratio, 4 / 7)
            self.assertEqual(missing['poc-clicks'], ['team'])

    def test_allocation_preserves_total(self):
        inv = {name: tags for _, name, tags, _ in C.RESOURCES}
        direct, total = C.allocate(inv)
        self.assertAlmostEqual(sum(total.values()), sum(c for *_, c in C.RESOURCES) + sum(C.SHARED.values()))
        self.assertEqual(direct['unallocated'], 900 + 650)


class Money(unittest.TestCase):
    def test_best_commitment_covers_baseline(self):
        usage = C.hourly_compute()
        self.assertEqual(C.best_commitment(usage, 0.30), 28.0)  # 40 * (1 - 0.30)

    def test_over_commitment_costs_more_than_on_demand(self):
        usage = C.hourly_compute()
        self.assertGreater(C.commitment_cost(usage, 70, 0.30), sum(usage))

    def test_spot_rework(self):
        od, sp = C.spot(100, 1.0, 0.5, 1.0)
        self.assertEqual((od, sp), (100, 100))  # doubling the work cancels a 50% discount

    def test_budget_round_trip(self):
        with mock_aws():
            budgets, = clients('budgets')
            self.assertEqual(C.create_budget(budgets, 20000, 80), 20000.0)
        self.assertAlmostEqual(C.forecast(6100, 10), 18910)


if __name__ == '__main__':
    unittest.main()
