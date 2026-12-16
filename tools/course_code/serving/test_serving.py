import unittest
from publish import alias_swap, cache_aside, in_place
from stores import Columnar, Document, customers


class StoreTests(unittest.TestCase):
    def test_index_turns_scan_into_lookup(self):
        rows = customers(1_000)
        plain, indexed = Document(), Document(indexes=['email'])
        for r in rows:
            plain.upsert(r)
            indexed.upsert(r)
        self.assertEqual(plain.find('email', 'c7@example.com'), indexed.find('email', 'c7@example.com'))
        self.assertEqual((plain.touched, indexed.touched), (1_000, 1))

    def test_top_spend_is_sorted_and_in_region(self):
        col = Columnar(customers(1_000))
        top = col.top_spend('east', 5)
        self.assertEqual(top, sorted(top, reverse=True))
        self.assertTrue(all(cid % 4 == 2 for _, cid in top))


class PublishTests(unittest.TestCase):
    def test_in_place_mixes_versions(self):
        mixed, reads = in_place()
        self.assertGreater(mixed, 0)

    def test_alias_swap_never_mixes_and_validates(self):
        self.assertEqual(alias_swap()[0], 0)
        self.assertEqual(alias_swap()[2], 'gold_v2')
        self.assertEqual(alias_swap(expected=10_001)[2], 'gold_v1')

    def test_longer_ttl_more_hits_more_staleness(self):
        short, long_ = cache_aside(10), cache_aside(3600)
        self.assertLess(short[0], long_[0])
        self.assertLess(short[1], long_[1])
        self.assertEqual(cache_aside(0), (0.0, 0.0))


if __name__ == '__main__':
    unittest.main()
