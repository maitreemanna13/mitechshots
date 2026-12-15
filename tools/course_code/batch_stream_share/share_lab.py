from logic import SALES, DayTable, Export, Share, batch_average, clean, stream_average_right, stream_average_wrong

print('== 1. Average sale, batch and stream, with the same cleaning code ==')
print('batch, whole day:                ', batch_average(SALES))
print('stream, averages of averages:    ', stream_average_wrong(SALES, 3))
print('stream, running sum and count:   ', stream_average_right(SALES, 3))

print('\n== 2. One table, written by stream, corrected by batch ==')
day = DayTable()
for hour, _, _, pence in SALES[:7]:
    day.stream_write(hour, pence)
print('at 11:30, from the stream:', day.read())
refund = {10: -600}                                         # the 10:00 tea sale was refunded, found in the nightly file
totals = {}
for hour, _, _, pence in clean(SALES):
    totals[hour] = totals.get(hour, 0) + pence + refund.pop(hour, 0)
day.batch_replace(totals)
print('next morning, after batch:', day.read())

print('\n== 3. Supplier S1 receives its sales: a file, or a live share ==')
source = list(SALES)
export = Export([r for r in source if r[2] == 'S1'])
share = Share(source, 'S1')
print(f'rows today: file {len(export.read())}, share {len(share.read())} (of {len(source)} rows; the share filters by supplier)')
source[5] = (10, 'tea', 'S1', 0)                           # a correction in the source
print(f"after a correction: file still shows {sum(r[3] for r in export.read())} pence, share shows {sum(r[3] for r in share.read())}")
share.active = False
print(f'after the contract ends: file {len(export.read())} rows remain with the supplier, share {len(share.read())}')
print('reads recorded by the share:', share.log, ' reads recorded for the file: none after sending')
