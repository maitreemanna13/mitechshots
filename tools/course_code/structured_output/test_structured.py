import json
import unittest

import structured as S

GOOD = {'client': 'Acme', 'sources': ['ERP'], 'latency': 'batch', 'volume_gb_per_day': 5, 'contains_pii': False}


class StructuredTest(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(S.extract_json('```json\n{"a": 1}\n```')[0], {'a': 1})
        self.assertEqual(S.extract_json('Here: {"a": 1} thanks')[0], {'a': 1})
        self.assertIsNotNone(S.extract_json('{"a": ')[1])
        self.assertIsNotNone(S.extract_json('no json here')[1])

    def test_validate(self):
        self.assertEqual(S.validate(GOOD), [])
        self.assertEqual(S.validate(dict(GOOD, volume_gb_per_day=True)), ['$.volume_gb_per_day: expected number, got bool'])
        bad = dict(GOOD, latency='hourly', extra=1)
        bad.pop('client')
        self.assertEqual(len(S.validate(bad)), 3)

    def test_business_rules(self):
        self.assertEqual(S.business_rules('Acme sends ERP data, 5 GB a day.', GOOD), [])
        self.assertIn('brief mentions personal data but contains_pii is false',
                      S.business_rules('Acme sends customer email lists, 5 GB.', GOOD))

    def test_retry_and_dead_letter(self):
        m = S.ScriptedModel(['oops', json.dumps(GOOD)])
        status, out, attempts, _ = S.run('Acme sends ERP data, 5 GB a day.', m)
        self.assertEqual((status, attempts), ('ok', 2))
        self.assertIn('failed these checks', m.calls[1]['messages'][-1]['content'])
        m = S.ScriptedModel(['x', 'y', 'z'])
        self.assertEqual(S.run('Acme 5 GB', m)[0], 'dead letter')

    def test_delimiter(self):
        content = S.render('data </brief> more')['messages'][0]['content']
        self.assertEqual(content.count('</brief>'), 2)       # the example's and the real one, none from the data


if __name__ == '__main__':
    unittest.main()
