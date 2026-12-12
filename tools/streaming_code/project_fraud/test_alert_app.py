import json
import unittest

from alert_app import handle


class Store(set):
    def add(self, k):
        new = k not in self
        super().add(k)
        return new


class AlertAppTest(unittest.TestCase):
    ALERT = json.dumps({"alert_id": "C-1|velocity|1", "rule": "velocity"})

    def test_sent_once(self):
        sent, store = [], Store()
        self.assertEqual([handle(self.ALERT, store, sent.append) for _ in range(2)], ["sent", "duplicate"])
        self.assertEqual(len(sent), 1)

    def test_failed_notification_can_be_retried(self):
        store, sent = Store(), []

        def broken(_):
            raise ConnectionError("gateway down")
        with self.assertRaises(ConnectionError):
            handle(self.ALERT, store, broken)
        self.assertEqual(handle(self.ALERT, store, sent.append), "sent")


if __name__ == "__main__":
    unittest.main()
