import unittest

import ptest as P


class PipelineTestingTest(unittest.TestCase):
    def test_unit_and_golden(self):
        self.assertEqual(P.run_suite(P.UNIT + P.EDGE), [])
        self.assertEqual(P.golden_check()[1], {})

    def test_golden_catches_boundary_change(self):
        diff = P.golden_check(P.mutant('d <= sla_days', 'd < sla_days'))[1]
        self.assertEqual(diff, {'2026-11-04': ([3, 2, 0.667], [3, 1, 0.333])})

    def test_data_tests(self):
        bad = [P.transforms.normalise(r) for r in P.read_csv(P.bad_batch())]
        failures = {k for k, v in P.data_tests(P.load(bad, ['C01', 'C02', 'C03', 'C04'])).items() if v}
        self.assertEqual(failures, {'unique(shipment_id)', 'accepted_values(status)',
                                    'relationships(customer_id)', 'delivered_after_shipped'})

    def test_contract(self):
        breaking, additive = P.check_contract(P.FIXTURE.read_text())
        self.assertEqual((breaking, additive), ([], []))
        breaking, _ = P.check_contract('shipment_id,customer_id,status,weight,unit,shipped,delivered\n'
                                       'S1,C1,DELIVERED,heavy,kg,2026-11-01,\n')
        self.assertEqual(breaking, ["weight expected number, got 'heavy'"])

    def test_properties_and_mutation(self):
        self.assertTrue(all(P.properties(P.generate(500)).values()))
        self.assertEqual(sum(P.mutation_score(P.UNIT).values()), 4)
        self.assertTrue(all(P.mutation_score(P.UNIT + P.EDGE).values()))


if __name__ == '__main__':
    unittest.main()
