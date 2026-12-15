import unittest
from bloom import Bloom, expected_fp
from colenc import bitpacked_size, delta, dictionary, rle


class EncodingTests(unittest.TestCase):
    def test_dictionary_round_trip(self):
        vals = ['a', 'b', 'a', 'c', 'a']
        codes, dic, bits, _ = dictionary(vals)
        inv = {i: v for v, i in dic.items()}
        self.assertEqual([inv[c] for c in codes], vals)
        self.assertEqual(bits, 2)

    def test_rle_round_trip(self):
        vals = list('aaabccdddd')
        runs = rle(vals)
        self.assertEqual(runs, [('a', 3), ('b', 1), ('c', 2), ('d', 4)])
        self.assertEqual([v for v, n in runs for _ in range(n)], vals)

    def test_delta_round_trip(self):
        vals = [100, 103, 103, 110]
        d = delta(vals)
        out = [d[0]]
        for x in d[1:]:
            out.append(out[-1] + x)
        self.assertEqual(out, vals)

    def test_bitpacking(self):
        self.assertEqual(bitpacked_size([0, 1, 7]), (2, 3))


class BloomTests(unittest.TestCase):
    def test_no_false_negatives(self):
        bf = Bloom(1_000, 5)
        keys = [f'k{i}' for i in range(100)]
        for k in keys:
            bf.add(k)
        self.assertTrue(all(bf.might_contain(k) for k in keys))

    def test_formula_falls_with_more_bits(self):
        self.assertLess(expected_fp(2000, 100, 7), expected_fp(1000, 100, 7))


if __name__ == '__main__':
    unittest.main()
