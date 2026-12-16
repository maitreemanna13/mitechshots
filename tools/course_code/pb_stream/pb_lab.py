from stream_scale import key_skew, lifecycle, partitions, state, tiered

print('== 1. Event-log partitions for 100 TB/day (peak 3x; 10 MB/s write, 20 MB/s read per partition, assumed) ==')
for k, v in partitions(100).items():
    print(f'  {k:<22} {v:>10,.0f}')

print('\n== 2. Broker disk for 30 days of retention (3 replicas, 2x compression) ==')
for k, v in tiered(100, 30, 1).items():
    print(f'  {k:<26} {v:>8,.0f}')

print('\n== 3. Hot keys: busiest partition load over average (64 partitions) ==')
for hot, salt in ((0.0, 1), (0.01, 1), (0.10, 1), (0.10, 16), (0.10, 64)):
    label = f'hot key {hot:.0%}' + (f', salted into {salt}' if salt > 1 else '')
    print(f'  {label:<30} {key_skew(hot_share=hot, salt=salt):>6.2f}x')

print('\n== 4. Keyed state: 500 million keys x 200 bytes, 5% changed per checkpoint, 1 GB/s writes ==')
for k, v in state(500, 200, 0.05).items():
    print(f'  {k:<26} {v:>6,.0f}')

print('\n== 5. A 5 PB lake: monthly storage cost in placeholder units ==')
for k, v in lifecycle(5).items():
    print(f'  {k:<30} {v if isinstance(v, tuple) else f"{v:,.0f}"}')
