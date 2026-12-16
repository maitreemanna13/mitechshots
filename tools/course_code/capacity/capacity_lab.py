from plan import ASSUMPTIONS, plan
from units import Qty

print('== Assumptions (change any of them and rerun) ==')
for k, (_, note, shown) in ASSUMPTIONS.items():
    print(f'{k:<17} {shown:<18} {note}')

print('\n== 1. Capacity plan for 10 TB a day ==')
for name, (value, unit) in plan().items():
    print(f'{name:<29} {value:>14,.1f} {unit}')

print('\n== 2. Units catch mistakes ==')
try:
    Qty(10, 'TB/day') + Qty(350, 'MB/s') + Qty(1, 'TB')
except TypeError as e:
    print(f'adding a rate to a size: {e}')
print(f"10 TB/day is {Qty(10, 'TB/day').to('MB/s'):.1f} MB/s on average")

print('\n== 3. Sensitivity: which assumption matters? (cores surviving a zone loss) ==')
base = plan()['cores surviving a zone loss'][0]
for name, value in (('peak_factor', 2), ('peak_factor', 5), ('core_rate', Qty(10, 'MB/s*core')),
                    ('event_size', Qty(0.5, 'KB/ev')), ('target_util', 0.5)):
    shown = {'core_rate': '10 MB/s per core', 'event_size': '0.5 KB'}.get(name, str(value))
    print(f'{name:<12} = {shown:<17} -> {plan({name: value})["cores surviving a zone loss"][0]:>3} cores (base {base})')
print('event size changes events/s, not bytes: it matters for per-event costs, not for byte-bound cores')
