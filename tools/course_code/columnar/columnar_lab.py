import random
from colstore import ColumnFile, RowFile, make_claims

rows = make_claims(100_000)
row_file, col_file = RowFile(rows), ColumnFile(rows, 10_000)
total = row_file.bytes_read([])

print('== 1. Total amount by region: reads 2 of 8 columns ==')
_, col_bytes, _, _ = col_file.scan(['region', 'amount'])
print(f'row layout reads    {total:>10,} bytes')
print(f'column layout reads {col_bytes:>10,} bytes ({col_bytes / total:.0%} of the row layout)')

print('\n== 2. Claims in March: min/max statistics per row group (10 groups of 10,000) ==')
march = ('claim_date', '2026-03-01', '2026-03-31')
found, b, read, skipped = col_file.scan(['claim_id', 'amount'], march)
print(f'data loaded in date order: {len(found):,} rows found, groups read {read}, skipped {skipped}, bytes {b:,}')
shuffled = rows[:]
random.Random(1).shuffle(shuffled)
found2, b2, read2, skipped2 = ColumnFile(shuffled, 10_000).scan(['claim_id', 'amount'], march)
print(f'data loaded shuffled:      {len(found2):,} rows found, groups read {read2}, skipped {skipped2}, bytes {b2:,}')

print('\n== 3. Filter on region = east ==')
east = ('region', 'east', 'east')
_, b3, r3, s3 = col_file.scan(['amount'], east)
by_region = ColumnFile(sorted(rows, key=lambda r: r['region']), 10_000)
_, b4, r4, s4 = by_region.scan(['amount'], east)
print(f'date order:   groups read {r3}, skipped {s3}, bytes {b3:,}')
print(f'region order: groups read {r4}, skipped {s4}, bytes {b4:,}')
print('sorting helps the filters that match the sort order; it cannot help every filter at once')
