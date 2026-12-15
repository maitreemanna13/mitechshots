from handling import ROUTE, classify, group, run_with_retries
from night import EVENTS, task_for
import plugins

print('== 1. Each failure: class, attempts, outcome ==')
print(f"{'dataset':<16}{'error':<14}{'class':<11}{'tries':>5}  {'waits (s)':<15}outcome")
alerts, every_attempt = [], 0
for minute, ds, exc, fails in EVENTS:
    outcome, cls, tries, waits = run_with_retries(task_for(exc, fails))
    every_attempt += min(tries, fails)
    print(f"{ds:<16}{type(exc).__name__:<14}{classify(exc):<11}{tries:>5}  {str(waits):<15}{outcome}")
    if outcome == 'failed':
        alerts.append((minute, ROUTE[cls], type(exc).__name__ if cls == 'transient' else str(exc), ds))

print(f'\n== 2. Alerts: one per failed attempt would be {every_attempt}; final failures only: {len(alerts)} ==')
for a in alerts:
    print(f'  02:{a[0]:02d}  {a[1]:<17}{a[3]:<16}{a[2]}')

print('\n== 3. Grouping repeated causes within 30 minutes ==')
retried = [(m, ROUTE['transient'], 'TimeoutError', ds) for m, ds, exc, f in EVENTS if isinstance(exc, TimeoutError)]
print(f'if every timeout were reported: {len(retried)} alerts ->', len(group(retried)), 'grouped messages')
for g in group(retried):
    print(f"  02:{g['first']:02d}  {g['route']}: {g['cause']} on {', '.join(g['datasets'])}")

print('\n== 4. A new notifier as a plug-in ==')
try:
    @plugins.notifier('broken')
    class Broken:
        pass
except TypeError as e:
    print('refused:', e)


@plugins.notifier('pager')
class Pager:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


plugins.CHANNELS['high'] = ['chat', 'pager']           # a metadata change, no framework change
for minute, route, cause, ds in alerts:
    plugins.notify('high' if route == 'platform on-call' else 'low', f'{ds}: {cause} -> {route}')
print('chat received', len(plugins.NOTIFIERS['chat'].sent), '| pager received', len(plugins.NOTIFIERS['pager'].sent),
      '| registered:', sorted(plugins.NOTIFIERS))
