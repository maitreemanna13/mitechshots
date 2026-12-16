import math
from lsm import LSM
from wal import run

print('== 1. Crash after 3 of 5 committed updates reached the data file ==')
updates = [('policy_1', 'active'), ('policy_2', 'lapsed'), ('policy_3', 'active'), ('policy_4', 'renewed'), ('policy_5', 'cancelled')]
for use in (False, True):
    pages, lost = run(updates, use, 3, uncommitted=('policy_6', 'active'))
    print(f'{"with WAL" if use else "no WAL":<9} recovered {len(pages)} pages; committed changes lost: {lost or "none"}; '
          f'uncommitted policy_6 applied: {"policy_6" in pages}')

print('\n== 2. LSM tree: 1,000 writes to 400 keys, memory table of 100 ==')
t = LSM(100)
for i in range(1000):
    t.put(f'k{(i * 7) % 400:03d}', i)
t.flush()
keys = [f'k{i:03d}' for i in range(400)]
probes = [t.get(k)[1] for k in keys]
print(f'runs on disk {len(t.runs)}, entries stored {t.stored()} for 400 keys; average runs probed per read '
      f'{sum(probes) / len(probes):.2f}, worst {max(probes)}')
t.compact()
probes = [t.get(k)[1] for k in keys]
print(f'after compaction: runs {len(t.runs)}, entries stored {t.stored()}; average runs probed {sum(probes) / len(probes):.2f}')
print(f'entries written to disk {t.written} for 1,000 logical writes: write amplification {t.written / 1000:.1f}')

print('\n== 3. B-tree: pages read per lookup (model page of 4 KB, 100-byte rows, 400 keys per inner page) ==')
for rows in (10_000, 1_000_000, 100_000_000):
    leaves = math.ceil(rows / 40)
    height = 1 + max(0, math.ceil(math.log(leaves, 400)))
    print(f'{rows:>12,} rows: {leaves:>9,} leaf pages, height {height}: about {height} page reads per lookup')
print('updating one 100-byte row in place rewrites a 4,096-byte page: 41 times the bytes changed')
