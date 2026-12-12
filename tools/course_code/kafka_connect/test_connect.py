"""Tests for compat.py and connect_model.py.  Run: python -m unittest test_connect.py"""
import unittest

from compat import can_read, check, frame, unframe
from connect_model import TaskFailed, insert_field, mask_field, replace_field, run_sink

V1 = [{'name': 'id', 'type': 'string'}, {'name': 'amount', 'type': 'double'}]


class CompatTests(unittest.TestCase):
    def test_add_with_default_is_full(self):
        new = V1 + [{'name': 'x', 'type': 'string', 'default': ''}]
        self.assertEqual(check('FULL', new, [V1]), [])

    def test_add_without_default_is_forward_only(self):
        new = V1 + [{'name': 'x', 'type': 'string'}]
        self.assertTrue(check('BACKWARD', new, [V1]))
        self.assertEqual(check('FORWARD', new, [V1]), [])

    def test_remove_without_default_is_backward_only(self):
        self.assertEqual(check('BACKWARD', V1[:1], [V1]), [])
        self.assertTrue(check('FORWARD', V1[:1], [V1]))

    def test_promotion(self):
        self.assertEqual(can_read([{'name': 'n', 'type': 'long'}], [{'name': 'n', 'type': 'int'}]), [])
        self.assertTrue(can_read([{'name': 'n', 'type': 'int'}], [{'name': 'n', 'type': 'long'}]))
        self.assertTrue(can_read([{'name': 'n', 'type': 'string'}], [{'name': 'n', 'type': 'double'}]))

    def test_transitive_checks_all_versions(self):
        v2 = V1 + [{'name': 'x', 'type': 'string', 'default': ''}]
        v3 = V1 + [{'name': 'x', 'type': 'string'}]
        self.assertEqual(check('BACKWARD', v3, [V1, v2]), [])
        self.assertTrue(check('BACKWARD_TRANSITIVE', v3, [V1, v2]))

    def test_wire_format_round_trip(self):
        self.assertEqual(unframe(frame(7, b'abc')), (7, b'abc'))
        self.assertEqual(len(frame(7, b'')), 5)
        with self.assertRaises(ValueError):
            unframe(b'{}')


class SinkTests(unittest.TestCase):
    MSGS = ['{"a": 1, "card": "4111", "s": "x"}', 'bad', '{"a": 2, "card": "5500", "s": "y"}']

    def test_transforms(self):
        chain = [mask_field(['card']), replace_field(exclude=['a'], renames={'s': 'src'}), insert_field('p', 'v1')]
        rows = run_sink([self.MSGS[0]], chain)
        self.assertEqual(rows, [{'card': '', 'src': 'x', 'p': 'v1'}])

    def test_tolerance_none_fails(self):
        with self.assertRaises(TaskFailed):
            run_sink(self.MSGS, [])

    def test_dlq_keeps_bad_records(self):
        dlq = []
        rows = run_sink(self.MSGS, [], tolerance='all', dlq=dlq)
        self.assertEqual((len(rows), len(dlq), dlq[0]['offset']), (2, 1, 1))


if __name__ == '__main__':
    unittest.main()
