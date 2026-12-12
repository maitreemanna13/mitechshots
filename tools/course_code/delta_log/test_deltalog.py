import json
import unittest

from deltalog import (ConcurrentAppendException, ConcurrentDeleteDeleteException, ConcurrentDeleteReadException,
                      MetadataChangedException, Store, Table, name)


def table():
    t = Table(Store())
    t.create('date')
    for d in ('d1', 'd2'):
        txn = t.begin()
        txn.add(f'{d}/part-0.parquet', d)
        txn.commit()
    return t


class Log(unittest.TestCase):
    def test_file_names(self):
        self.assertEqual(name(12), '_delta_log/00000000000000000012.json')

    def test_put_if_absent(self):
        s = Store()
        self.assertTrue(s.put_if_absent('x', '1'))
        self.assertFalse(s.put_if_absent('x', '2'))
        self.assertEqual(s.files['x'], '1')

    def test_snapshot_replay(self):
        t = table()
        txn = t.begin()
        for f in txn.scan('d1'):
            txn.remove(f)
        txn.commit()
        self.assertEqual(t.snapshot()[0], {'d2/part-0.parquet': 'd2'})
        self.assertEqual(sorted(t.snapshot(2)[0]), ['d1/part-0.parquet', 'd2/part-0.parquet'])

    def test_checkpoint_equals_replay(self):
        t = table()
        for i in range(12):
            txn = t.begin()
            txn.add(f'd3/p{i}', 'd3')
            txn.commit()
        self.assertIn('_delta_log/00000000000000000010.checkpoint', t.store.files)
        files, _, read = t.snapshot()
        self.assertEqual(read, 4)                         # versions 11 to 14
        self.assertEqual(len(files), 14)

    def test_blind_append_flag(self):
        t = table()
        info = json.loads(t.store.files[name(1)])[-1]['commitInfo']
        self.assertTrue(info['isBlindAppend'])


class Conflicts(unittest.TestCase):
    def race(self, first, second, isolation='WriteSerializable'):
        t = table()
        a, b = t.begin(isolation), t.begin(isolation)
        first(a)
        second(b)
        a.commit()
        return b.commit()

    @staticmethod
    def append(txn):
        txn.add('d1/new', 'd1')

    @staticmethod
    def delete_d1(txn):
        for f in txn.scan('d1'):
            txn.remove(f)

    def test_appends_retry(self):
        self.assertEqual(self.race(self.append, self.append), (4, 1))

    def test_write_serializable_ignores_blind_append(self):
        self.assertEqual(self.race(self.append, self.delete_d1)[0], 4)

    def test_serializable_rejects(self):
        with self.assertRaises(ConcurrentAppendException):
            self.race(self.append, self.delete_d1, 'Serializable')

    def test_delete_read(self):
        with self.assertRaises(ConcurrentDeleteReadException):
            self.race(self.delete_d1, self.delete_d1)

    def test_optimize_is_not_an_append(self):
        def optimize(txn):
            for f in txn.scan('d1'):
                txn.remove(f)
            txn.add('d1/compacted', 'd1', data_change=False)
        with self.assertRaises(ConcurrentDeleteReadException):
            self.race(optimize, self.delete_d1)

    def test_optimize_ignores_concurrent_append(self):
        def optimize(txn):
            for f in txn.scan('d1'):
                txn.remove(f)
            txn.add('d1/compacted', 'd1', data_change=False)
        self.assertEqual(self.race(self.append, optimize, 'Serializable'), (4, 1))

    def test_delete_delete_without_read(self):
        def blind_remove(txn):
            txn.remove('d1/part-0.parquet')
        with self.assertRaises(ConcurrentDeleteDeleteException):
            self.race(blind_remove, blind_remove)

    def test_metadata_change(self):
        def evolve(txn):
            txn.set_metadata({'partitionColumns': ['date'], 'schema': 'id int, date string, amount double'})
        with self.assertRaises(MetadataChangedException):
            self.race(evolve, self.append)


if __name__ == '__main__':
    unittest.main()
