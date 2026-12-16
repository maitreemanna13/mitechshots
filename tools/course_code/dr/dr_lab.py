from replication import build_table, secondary_view
from strategies import RESTORE_TB_PER_H, STRATEGIES, cheapest_meeting

print('== 1. Strategies: worst-case RPO, RTO and standby cost (assumptions; measure in drills) ==')
print(f'{"strategy":<20}{"RPO min":>9}{"RTO min":>9}{"standby cost":>14}')
for s in STRATEGIES:
    print(f'{s.name:<20}{s.rpo_min():>9,.0f}{s.rto_min(RESTORE_TB_PER_H):>9,.0f}{s.standby_cost:>13.0%}')

print('\n== 2. Cheapest strategy per data tier ==')
tiers = [('raw landing (re-fetchable)', 24 * 60, 24 * 60), ('gold reporting', 15, 120),
         ('claims serving API', 5, 60), ('fraud scoring', 1, 10)]
for tier, rpo, rto in tiers:
    s = cheapest_meeting(rpo, rto)
    print(f'{tier:<28} RPO {rpo:>5} min, RTO {rto:>5} min -> {s.name if s else "none: change the design"}')

FAIL_S = 3600
print(f'\n== 3. Unordered object replication; primary fails at {FAIL_S} s ==')
for k, v in secondary_view(build_table(FAIL_S), FAIL_S).items():
    print(f'{k:<30} {v}')

print('\n== 4. Ordered replication: a log entry ships only after its files arrive ==')
for k, v in secondary_view(build_table(FAIL_S, ordered=True), FAIL_S).items():
    print(f'{k:<30} {v}')

print('\n== 5. Replay needs source retention longer than the achieved RPO ==')
view = secondary_view(build_table(FAIL_S), FAIL_S)
print(f"achieved RPO {view['achieved RPO (s)']} s; restart the stream at offset {view['restart source at offset']:,}")
for minutes in (5, 60, 24 * 60):
    ok = minutes * 60 >= view['achieved RPO (s)']
    print(f'source retention {minutes:>5} min -> {"replay possible" if ok else "events lost for good"}')
