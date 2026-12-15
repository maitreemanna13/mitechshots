import random
from bloom import Bloom, best_k, expected_fp
from colenc import bitpacked_size, delta, dictionary, plain_size, rle, rle_size, zlib_size

rnd = random.Random(11)
N = 100_000
status = [rnd.choice(['open', 'paid', 'closed', 'rejected']) for _ in range(N)]
claim_ids = list(range(5_000_000, 5_000_000 + N))
amounts = [rnd.randrange(100, 50_000) for _ in range(N)]

print('== 1. status column (4 distinct values, 100,000 rows) ==')
codes, dic, bits, dsize = dictionary(status)
print(f'plain {plain_size(status):,} bytes; dictionary of {len(dic)} values, {bits} bits per row: {dsize:,} bytes')
runs = rle(status)
print(f'run-length, load order: {len(runs):,} runs, {rle_size(runs):,} bytes')
runs_sorted = rle(sorted(status))
print(f'run-length, sorted:     {len(runs_sorted):,} runs, {rle_size(runs_sorted):,} bytes')

print('\n== 2. claim_id column (sorted integers) ==')
d = delta(claim_ids)
packed, b = bitpacked_size(d[1:])
print(f'plain {plain_size(claim_ids):,} bytes; delta: differences are all {set(d[1:])}; '
      f'bit-packed in {b} bit: {packed:,} bytes plus a start value')

print('\n== 3. amount column (random integers 100 to 49,999) ==')
packed, b = bitpacked_size(amounts)
print(f'plain {plain_size(amounts):,} bytes; bit-packed in {b} bits: {packed:,} bytes')

print('\n== 4. General compression (zlib level 6) on top ==')
for name, col in (('status', status), ('claim_id', claim_ids), ('amount', amounts)):
    print(f'{name:<9} plain {plain_size(col):>9,} -> zlib {zlib_size(col):>9,} bytes')

print('\n== 5. Bloom filter for policy ids in one file (10,000 keys) ==')
present = [f'P{i:07d}' for i in range(0, 20_000, 2)]
absent = [f'P{i:07d}' for i in range(1, 200_001, 2)][:50_000]
for bits_per_key in (4, 8, 10, 16):
    m, n = bits_per_key * len(present), len(present)
    k = best_k(m, n)
    bf = Bloom(m, k)
    for key in present:
        bf.add(key)
    assert all(bf.might_contain(key) for key in present)
    fp = sum(bf.might_contain(key) for key in absent) / len(absent)
    print(f'{bits_per_key:>2} bits per key, k={k}: {m // 8:>6,} bytes, false positives {fp:.2%} '
          f'(formula {expected_fp(m, n, k):.2%}); false negatives 0')
