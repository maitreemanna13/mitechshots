from collections import Counter

from support import BUDGET_999, MODELS, alert_precision, business_hours, incidents, run, tco

events = incidents()
sev = Counter(s for _, s in events)
print(f'{len(events)} incidents a year: sev 1 {sev[1]}, sev 2 {sev[2]}, sev 3 {sev[3]}; '
      f'{sum(business_hours(m) for m, _ in events)} start in business hours')

print('\n== 1. Minutes from start to resolution, by support model ==')
print(f'{"model":<22}{"sev 1":>8}{"sev 2":>8}{"sev 3":>8}{"pages":>7}{"cost":>7}')
for m in MODELS:
    r = run(m)
    print(f'{m.name:<22}{r["sev 1 minutes"]:>8,}{r["sev 2 minutes"]:>8,}{r["sev 3 minutes"]:>8,}'
          f'{r["out-of-hours pages"]:>7}{r["yearly cost"]:>7.1f}')

print(f'\n== 2. Sev 1 outage against a 99.9% objective ({BUDGET_999:.1f} minutes a year) ==')
for label, fix in (('fix takes 90 min', None), ('automated rollback: 30 min', {1: 30})):
    for m in MODELS[1:3]:
        mins = run(m, fix=fix)['sev 1 minutes']
        print(f'{label:<28} {m.name:<16} {mins:>5} min  {"within" if mins <= BUDGET_999 else "over"} budget')

print('\n== 3. Alert quality: pages a week and the share that needed action ==')
for label, alerts, actionable in (('before tuning', 900, 180), ('after removing noisy rules', 260, 170)):
    print(f'{label:<28} {alerts:>4} a year = {alerts / 52:>4.1f} a week, '
          f'{actionable} actionable, precision {alert_precision(alerts, actionable):.0%}')

print('\n== 4. Self-managed or managed event log (own placeholder units: people at 0.1 per hour) ==')
self_run = tco(infra_month=8, ops_hours_month=120, hour_cost=0.1)
managed = tco(infra_month=12, ops_hours_month=15, hour_cost=0.1)
print(f'self-managed: infra 8/month + 120 ops hours/month -> {self_run:,.0f} a year')
print(f'managed:      infra 12/month + 15 ops hours/month -> {managed:,.0f} a year')
for hours in (60, 30):
    print(f'self-managed with {hours} ops hours/month -> {tco(8, hours, 0.1):,.0f} a year')
