import unittest

import a2a as A


class A2ATests(unittest.TestCase):
    def setUp(self):
        self.remote = A.DQAgent()
        self.client = A.Client(self.remote)

    def test_card_has_skill_and_interface(self):
        self.assertEqual(self.client.card['skills'][0]['id'], 'dq-check')
        self.assertEqual(self.client.interface['protocolVersion'], A.VERSION)

    def test_input_required_then_complete_keeps_context(self):
        _, r = self.client.send([{'text': 'check silver.meter_reads'}])
        t = r['result']
        self.assertEqual(t['status']['state'], 'TASK_STATE_INPUT_REQUIRED')
        _, r = self.client.send([{'text': '2026-11-04'}], task=t)
        self.assertEqual(r['result']['status']['state'], 'TASK_STATE_COMPLETED')
        self.assertEqual(r['result']['contextId'], t['contextId'])

    def test_auth_and_version(self):
        self.assertEqual(A.Client(self.remote, token='bad').send([{'text': 'x'}])[0], 401)
        self.assertEqual(A.Client(self.remote, version='0.3').send([{'text': 'x'}])[0], 400)

    def test_cancel_terminal_task_refused(self):
        _, r = self.client.send([{'text': 'check silver.meter_reads for 2026-11-03'}])
        _, c = self.client.call('CancelTask', {'id': r['result']['id']})
        self.assertIn('cannot cancel', c['result']['error'])

    def test_unknown_method(self):
        _, r = self.client.call('ListEverything', {})
        self.assertEqual(r['error']['code'], -32601)


if __name__ == '__main__':
    unittest.main()
