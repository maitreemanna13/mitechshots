"""Tests for murmur2.py and kafka_model.py.  Run: python -m unittest test_kafka_model.py"""
import unittest

from kafka_model import Log, NotEnoughReplicas, OffsetOutOfRange, Partition
from murmur2 import murmur2, partition_for


class Murmur2Tests(unittest.TestCase):
    def test_matches_kafka_reference_values(self):
        # values from Kafka's UtilsTest.testMurmur2
        cases = {'21': -973932308, 'foobar': -790332482, 'a-little-bit-long-string': -985981536,
                 'a-little-bit-longer-string': -1486304829,
                 'lkjh234lh9fiuh90y23oiuhsafujhadof229phr9h19h89h8': -58897971, 'abc': 479470107}
        for k, v in cases.items():
            self.assertEqual(murmur2(k.encode()), v, k)

    def test_same_key_same_partition(self):
        self.assertEqual(partition_for('customer-17', 6), partition_for('customer-17', 6))
        self.assertTrue(all(0 <= partition_for(f'k{i}', 6) < 6 for i in range(1000)))


class LogTests(unittest.TestCase):
    def test_offsets_and_segments(self):
        log = Log(segment_records=4)
        offs = [log.append('k', str(i)) for i in range(10)]
        self.assertEqual(offs, list(range(10)))
        self.assertEqual(log.segment_bases(), [0, 4, 8])

    def test_retention_moves_log_start(self):
        log = Log(segment_records=4)
        for i in range(10):
            log.append('k', str(i))
        self.assertEqual(log.apply_retention(2), 4)
        self.assertEqual(log.log_start_offset, 4)
        with self.assertRaises(OffsetOutOfRange):
            log.read(2)

    def test_compaction_keeps_latest_and_offsets(self):
        log = Log(segment_records=4)
        for k, v in [('a', '1'), ('b', '1'), ('a', '2'), ('b', None), ('c', '1'), ('a', '3')]:
            log.append(k, v)
        log.append('d', '1')
        log.append('e', '1')                       # segments 0-3 and 4-7 are closed; offset 8 is active
        log.append('f', '1')
        log.compact()
        kept = {(r.offset, r.key) for r in log.records()}
        self.assertNotIn((0, 'a'), kept)
        self.assertIn((5, 'a'), kept)
        self.assertIn((3, 'b'), kept)              # tombstone kept until delete.retention.ms
        log.compact(remove_tombstones=True)
        self.assertNotIn((3, 'b'), {(r.offset, r.key) for r in log.records()})


class ReplicationTests(unittest.TestCase):
    def setUp(self):
        self.p = Partition(['b1', 'b2', 'b3'], min_insync=2)
        self.p.produce([('k', str(i)) for i in range(5)], acks='all')

    def test_hw_is_min_isr_leo(self):
        self.assertEqual(self.p.hw, 5)
        self.p.replicas['b2'].fetching = False
        self.p.replicas['b3'].fetching = False
        self.p.produce([('k', 'x')], acks='1')
        self.assertEqual(self.p.hw, 5)
        self.assertEqual(len(self.p.consumer_read(0)), 5)

    def test_lagging_follower_leaves_isr(self):
        self.p.replicas['b3'].fetching = False
        self.p.produce([('k', 'x')], acks='all')
        self.assertEqual(self.p.isr, ['b1', 'b2'])
        self.assertEqual(self.p.hw, 6)

    def test_acks_all_survives_clean_failover_acks_1_does_not(self):
        self.p.produce([('k', 'all')], acks='all')
        self.p.replicas['b2'].fetching = self.p.replicas['b3'].fetching = False
        self.p.produce([('k', 'one')], acks='1')
        self.p.fail('b1')
        values = [r.value for r in self.p.replicas[self.p.leader].log.records()]
        self.assertIn('all', values)
        self.assertNotIn('one', values)

    def test_min_insync_rejects_acks_all(self):
        self.p.fail('b2')
        self.p.fail('b3')
        with self.assertRaises(NotEnoughReplicas):
            self.p.produce([('k', 'x')], acks='all')

    def test_returning_leader_truncates_by_epoch(self):
        self.p.replicas['b2'].fetching = self.p.replicas['b3'].fetching = False
        self.p.produce([('k', 'lost')], acks='1')
        self.p.fail('b1')
        self.p.replicas['b3'].fetching = True
        self.p.produce([('k', 'new')], acks='all')
        self.p.restart('b1')
        self.assertEqual([r.value for r in self.p.replicas['b1'].log.records()],
                         [r.value for r in self.p.replicas[self.p.leader].log.records()])

    def test_unclean_election_loses_acknowledged_data(self):
        for allow in (False, True):
            p = Partition(['b1', 'b2', 'b3'], unclean_election=allow)
            p.produce([('k', str(i)) for i in range(5)], acks='all')
            p.replicas['b3'].fetching = False
            p.produce([('k', 'x')] * 3, acks='all')
            p.fail('b2')
            if allow:
                p.fail('b1')
                self.assertEqual(p.replicas[p.leader].log.next_offset, 5)
            else:
                with self.assertRaises(RuntimeError):
                    p.fail('b1')


if __name__ == '__main__':
    unittest.main()
