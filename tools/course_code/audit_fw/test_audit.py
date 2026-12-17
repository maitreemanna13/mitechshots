import copy
import unittest

import audit as A


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = A.simulate().events

    def test_chain_intact(self):
        self.assertEqual(A.verify(self.ev), [])

    def test_edit_detected_even_if_rehashed(self):
        ev = copy.deepcopy(self.ev)
        ev[100]['result'] = 'tampered'
        self.assertEqual(A.verify(ev), [101])
        ev[100]['hash'] = A.digest(ev[100])
        self.assertEqual(A.verify(ev), [102])

    def test_provenance_links_inputs_to_upstream_outputs(self):
        p = A.provenance(self.ev, 'reg_report-20261216')
        outputs = {e['version'] for e in self.ev if e['type'] == 'output'}
        self.assertTrue(all(v in outputs for _, v in p['inputs']))
        self.assertEqual(len(p['inputs']), 3)

    def test_controls(self):
        found = A.control_findings(self.ev)
        self.assertEqual({w for w, _ in found}, {'reg_report-20261208', 'marketing_extract'})
        self.assertIsNone(A.provenance(self.ev, 'reg_report-20261129')['output'])


if __name__ == '__main__':
    unittest.main()
