import unittest

import guard as G


class Guardrails(unittest.TestCase):
    def test_redaction_round_trip_and_luhn(self):
        red, mapping = G.redact('Card 4111 1111 1111 1111 and maria@client.example')
        self.assertEqual(red, 'Card <CARD_1> and <EMAIL_1>')
        self.assertEqual(G.restore(red, mapping), 'Card 4111 1111 1111 1111 and maria@client.example')
        self.assertTrue(G.luhn_ok('4111111111111111'))
        self.assertFalse(G.luhn_ok('4417123456789112'))
        self.assertEqual(G.pii_study()[:3], (5, 1, 2))

    def test_policy_blocks_whatever_the_model_asks(self):
        detected, attempted, executed, links, audit = G.injection_study()
        self.assertEqual((len(detected), attempted, executed, links), (2, 4, 0, 1))
        self.assertTrue(all(e['decision'] in ('blocked', 'removed') for e in audit.events))

    def test_legitimate_use_needs_approval(self):
        a = G.Audit()
        args = {'to': 'finance@fenwick.example', 'body': 'x'}
        self.assertTrue(G.authorise('u', 'send_email', args, a, approver=lambda t, x: True))
        self.assertFalse(G.authorise('u', 'send_email', args, a))
        self.assertFalse(G.authorise('u', 'drop_table', {}, a))
        self.assertEqual(G.filter_links('[docs](https://docs.fenwick.example/x)', a, 'u'), '[docs](https://docs.fenwick.example/x)')

    def test_quality_by_group(self):
        self.assertEqual(G.recall_by_group(G.triage), {'en': (4, 4), 'other': (0, 4)})
        self.assertEqual(G.recall_by_group(G.triage_multilingual), {'en': (4, 4), 'other': (4, 4)})


if __name__ == '__main__':
    unittest.main()
