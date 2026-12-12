import json
import unittest

from autoloader import Stream, UnknownFieldException, run

F1 = ('a.json', [{'id': 1, 'v': 1.5}])
F2 = ('b.json', [{'id': 2, 'v': 'bad'}])
F3 = ('c.json', [{'id': 3, 'v': 2.0, 'new': 'x'}])


class Modes(unittest.TestCase):
    def test_default_infers_strings(self):
        s = Stream()
        run([F1, F2], s)
        self.assertEqual(s.schema, {'id': 'string', 'v': 'string'})
        self.assertIsNone(s.rows[1]['_rescued_data'])

    def test_add_new_columns_stops_once(self):
        s = Stream(infer_types=True)
        with self.assertRaises(UnknownFieldException):
            s.process(*F1) or s.process(*F3)
        self.assertIn('new', s.schema)
        s.process(*F3)
        self.assertEqual(s.rows[-1]['new'], 'x')

    def test_type_mismatch_rescued_with_path(self):
        s = Stream(infer_types=True)
        run([F1, F2], s)
        self.assertEqual(json.loads(s.rows[1]['_rescued_data']), {'v': 'bad', '_file_path': 'b.json'})

    def test_rescue_never_stops(self):
        s = Stream(mode='rescue', infer_types=True)
        self.assertEqual(run([F1, F3], s), [])
        self.assertEqual(s.stops, 0)
        self.assertNotIn('new', s.schema)

    def test_fail_on_new_columns_stays_stopped(self):
        s = Stream(mode='failOnNewColumns', infer_types=True)
        self.assertEqual(run([F1, F3], s), ['c.json'])

    def test_given_schema_defaults_to_none(self):
        s = Stream(schema={'id': 'int', 'v': 'double'})
        run([F1, F3], s)
        self.assertEqual(s.mode, 'none')
        self.assertNotIn('_rescued_data', s.rows[0])

    def test_files_read_once(self):
        s = Stream(infer_types=True)
        run([F1, F2], s)
        run([F1, F2], s)
        self.assertEqual(len(s.rows), 2)


if __name__ == '__main__':
    unittest.main()
