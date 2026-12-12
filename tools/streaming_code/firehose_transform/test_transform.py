import base64
import json
import os
import unittest

from transform import SAMPLES, handler, mask_card, mask_email, sample_event


def decode(r):
    return json.loads(base64.b64decode(r["data"]))


class FirehoseTransform(unittest.TestCase):
    def setUp(self):
        os.environ.pop("PARTITION_KEYS", None)
        self.event = sample_event(SAMPLES)
        self.out = handler(self.event, None)["records"]

    def test_every_record_returned_once_with_its_id_in_order(self):
        self.assertEqual([r["recordId"] for r in self.out], [r["recordId"] for r in self.event["records"]])

    def test_results(self):
        self.assertEqual([r["result"] for r in self.out],
                         ["Ok", "Ok", "Dropped", "ProcessingFailed", "ProcessingFailed", "ProcessingFailed"])

    def test_cleansing_and_derived_columns(self):
        t1 = decode(self.out[0])
        self.assertEqual((t1["transaction_id"], t1["transaction_amount"], t1["currency"]), ("T1", 250.5, "INR"))
        self.assertEqual((t1["event_time"], t1["event_date"], t1["amount_band"]),
                         ("2026-12-01T10:00:10Z", "2026-12-01", "small"))
        self.assertEqual(t1["firehose_arrival_time"], "2026-12-01T10:01:00Z")
        self.assertEqual(decode(self.out[1])["amount_band"], "large")

    def test_personal_data_is_masked(self):
        t1 = decode(self.out[0])
        self.assertEqual((t1["card_number"], t1["customer_email"]), ("************1234", "a***@example.com"))
        self.assertNotIn("asha", json.dumps(t1))

    def test_ok_records_are_newline_terminated(self):
        self.assertTrue(base64.b64decode(self.out[0]["data"]).endswith(b"\n"))

    def test_failed_records_return_original_data(self):
        for out, src in zip(self.out[3:], self.event["records"][3:]):
            self.assertEqual(out["data"], src["data"])

    def test_partition_keys_only_when_enabled(self):
        self.assertNotIn("metadata", self.out[0])
        os.environ["PARTITION_KEYS"] = "true"
        try:
            out = handler(self.event, None)["records"]
        finally:
            os.environ.pop("PARTITION_KEYS")
        self.assertEqual(out[0]["metadata"], {"partitionKeys": {"event_date": "2026-12-01"}})

    def test_masks(self):
        self.assertEqual((mask_card("12"), mask_email("nobody")), ("****", "***"))

    def test_logs_summary_without_payload(self):
        with self.assertLogs(level="INFO") as logs:
            handler(self.event, None)
        text = "\n".join(logs.output)
        self.assertIn('"Ok": 2, "Dropped": 1, "ProcessingFailed": 3', text)
        self.assertNotIn("asha", text)


if __name__ == "__main__":
    unittest.main()
