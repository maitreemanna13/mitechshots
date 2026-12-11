import base64
import json
import unittest
from transform import handler, sample_event


class FirehoseTransform(unittest.TestCase):
    def setUp(self):
        self.out = handler(sample_event(['{"amount": 5}', '{"amount": -1}', 'oops']), None)["records"]

    def test_every_record_returned_with_its_id(self):
        self.assertEqual([r["recordId"] for r in self.out], ["r1", "r2", "r3"])

    def test_results(self):
        self.assertEqual([r["result"] for r in self.out], ["Ok", "Dropped", "ProcessingFailed"])

    def test_ok_data_is_base64_json_with_timestamp(self):
        body = json.loads(base64.b64decode(self.out[0]["data"]))
        self.assertEqual(body["amount"], 5)
        self.assertTrue(body["processed_at"].endswith("+00:00"))


if __name__ == "__main__":
    unittest.main()
