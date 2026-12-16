import unittest
from replication import build_table, secondary_view
from strategies import RESTORE_TB_PER_H, STRATEGIES, cheapest_meeting


class StrategyTests(unittest.TestCase):
    def test_backup_restore_rto_includes_restore_time(self):
        backup = STRATEGIES[0]
        self.assertEqual(backup.rto_min(RESTORE_TB_PER_H), 15 + 60 + 720 + 30 + 15)

    def test_cheapest_meeting(self):
        self.assertEqual(cheapest_meeting(24 * 60, 24 * 60).name, 'backup and restore')
        self.assertEqual(cheapest_meeting(5, 60).name, 'warm standby')
        self.assertIsNone(cheapest_meeting(0.5, 10))


class ReplicationTests(unittest.TestCase):
    def test_unordered_replication_exposes_missing_files(self):
        v = secondary_view(build_table(3600), 3600)
        self.assertTrue(v['versions with missing files'])
        self.assertLess(v['consistent version'], v['latest readable version'])

    def test_ordered_replication_is_always_consistent(self):
        for fail in (600, 1800, 3600, 7200):
            v = secondary_view(build_table(fail, ordered=True), fail)
            self.assertEqual(v['versions with missing files'], [])
            self.assertEqual(v['consistent version'], v['latest readable version'])

    def test_restart_offset_follows_consistent_version(self):
        v = secondary_view(build_table(3600), 3600)
        self.assertEqual(v['restart source at offset'], (v['consistent version'] + 1) * 1000)


if __name__ == '__main__':
    unittest.main()
