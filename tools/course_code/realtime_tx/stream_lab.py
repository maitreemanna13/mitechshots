"""Lab: event time, duplicates, watermarks, velocity alerts and exactly-once results after a crash."""
import stream as S

events = S.generate()
totals, true_alerts = S.truth(events)
unique = len({e['tx_id'] for e in events})
late_arrivals = sum(1 for e in events if e['arrival'] - e['event_time'] > 10)
print(f'1. {len(events)} deliveries, {unique} unique transactions, {len(events) - unique} redeliveries')
print(f'   {late_arrivals} deliveries arrive more than 10 s after their event time; {len(totals)} one-minute windows')
print(f'   true total {sum(totals.values()):,.2f}; true velocity alerts: {len(true_alerts)}')

print('\n2. Processor settings')
print(f"   {'setting':<28}{'correct windows':>16}{'abs error':>11}{'late dropped':>14}{'emit delay s':>14}{'alerts':>8}")
configs = [('no dedupe, lateness 0 s', False, 0), ('dedupe, lateness 0 s', True, 0),
           ('dedupe, lateness 10 s', True, 10), ('dedupe, lateness 60 s', True, 60),
           ('dedupe, lateness 150 s', True, 150)]
configs = [(n, d, l, False) for n, d, l in configs] + [('dedupe, 10 s + corrections', True, 10, True)]
for name, dedupe, lateness, corr in configs:
    p, emitted = S.run(events, dedupe, lateness, corr)
    correct, err, delay = S.score(emitted, totals)
    false_alerts = len(p.alerts - true_alerts)
    print(f"   {name:<28}{correct:>9}/{len(totals):<6}{err:>11,.2f}{p.late:>14}{delay:>14.1f}{len(p.alerts):>5} ({false_alerts} false)")
p, emitted = S.run(events, True, 10, True)
print(f'   corrections: {p.corrected} late transactions became {sum(1 for x in emitted if x[3])} updates to closed windows')

print('\n3. Velocity alerts (dedupe, 10 s + corrections); 4 or more transactions by one card in one minute')
p, _ = S.run(events, True, 10, True)
for card, w in sorted(p.alerts, key=lambda k: (k[1], k[0])):
    print(f'   {card} minute {w:>2}')

print('\n4. Crash after 4,000 deliveries; replay from the checkpoint at 3,000 (dedupe, 10 s + corrections)')
dup_rows, dup_amount, upsert_total = S.crash_and_replay(events, 10, 3000, 4000)
clean = round(sum(totals.values()), 2)
print(f'   true total: {clean:,.2f}')
print(f'   append sink: the replay wrote {dup_rows} window results twice, repeating {dup_amount:,.2f} of totals')
print(f"   upsert sink: {upsert_total:,.2f} -> {'matches' if upsert_total == clean else 'DIFFERS'}")
