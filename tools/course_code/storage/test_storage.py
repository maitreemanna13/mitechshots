import unittest
from lsm import LSM
from wal import run

UPD = [('a', 1), ('b', 2), ('c', 3), ('d', 4), ('e', 5)]


class WalTests(unittest.TestCase):
    def test_no_wal_loses_unflushed_commits(self):
        self.assertEqual(run(UPD, False, 3)[1], ['d', 'e'])

    def test_wal_recovers_every_commit(self):
        self.assertEqual(run(UPD, True, 0)[1], [])

    def test_uncommitted_change_not_redone(self):
        pages, _ = run(UPD, True, 3, uncommitted=('z', 9))
        self.assertNotIn('z', pages)


class LsmTests(unittest.TestCase):
    def test_newest_value_wins(self):
        t = LSM(2)
        for v in range(5):
            t.put('k', v)
            t.put(f'x{v}', v)
        t.flush()
        self.assertEqual(t.get('k')[0], 4)
        t.compact()
        self.assertEqual(t.get('k')[0], 4)
        self.assertEqual(len(t.runs), 1)

    def test_compaction_removes_duplicates(self):
        t = LSM(10)
        for i in range(100):
            t.put(f'k{i % 10}', i)
        t.flush()
        self.assertEqual(t.stored(), 100)
        t.compact()
        self.assertEqual(t.stored(), 10)


if __name__ == '__main__':
    unittest.main()
