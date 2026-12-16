import unittest

import equivalents as E


class Equivalents(unittest.TestCase):
    def test_every_pipeline_component_mapped(self):
        for c in E.PIPELINE:
            self.assertTrue(all(E.CATALOGUE[c][k] for k in ('aws', 'azure', 'gcp', 'differs')))

    def test_portability(self):
        share, total, top = E.portability()
        self.assertAlmostEqual(share, 0.3)
        self.assertEqual(total, 36.5)
        self.assertEqual(top[0], 'key-value store')

    def test_kafka_protocol_lowers_effort(self):
        share, total, _ = E.portability(made_open={'event stream'})
        self.assertAlmostEqual(share, 0.4)
        self.assertEqual(total, 34)
        self.assertFalse(E.CATALOGUE['event stream']['open'])  # catalogue unchanged

    def test_translate(self):
        t = E.translate('s3://calder-curated/claims/x/')
        self.assertEqual(t['azure'], 'abfss://curated@calderlake.dfs.core.windows.net/claims/x/')
        self.assertEqual(t['gcp'], 'gs://calder-curated/claims/x/')

    def test_transfer(self):
        self.assertAlmostEqual(E.transfer_days(200, 10), 2.3148, places=3)
        self.assertEqual(E.choose_transfer(200, 1, 14)[0], 'offline device or parallel links')
        self.assertEqual(E.devices_needed(200, 80), 3)


if __name__ == '__main__':
    unittest.main()
