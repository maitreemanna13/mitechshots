import unittest

import reg as G


class Reg(unittest.TestCase):
    def test_flows(self):
        self.assertEqual(G.check_flow('sg_customers', 'eu-west-2', None)[0], 'BLOCK')
        self.assertEqual(G.check_flow('eu_customers', 'us-east-1', None)[0], 'REVIEW')
        self.assertEqual(G.check_flow('eu_customers', 'us-east-1', 'SCCs')[0], 'OK')
        self.assertEqual(G.check_flow('uk_customers', 'eu-west-1', None)[0], 'OK')

    def test_scope_shrinks(self):
        before = sum(map(len, G.pci_scope(G.SYSTEMS)))
        after = sum(map(len, G.pci_scope(G.tokenised(G.SYSTEMS), segmented={('card_txns_db', 'bronze_lake')})))
        self.assertEqual((before, after), (6, 4))

    def test_segmentation_matters(self):
        _, conn = G.pci_scope(G.tokenised(G.SYSTEMS))
        self.assertIn('bronze_lake', conn)      # without segmentation the lake stays a connected system

    def test_coverage(self):
        reqs = G.coverage()
        self.assertEqual(len(reqs), 13)
        self.assertFalse(any(ev for _, ev in reqs['GDPR Art 17 erasure']))


if __name__ == '__main__':
    unittest.main()
