from collections import Counter

from guardrails import CHANGES, route
from training import RISK, as_known_join, build, fingerprint, guess_from, latest_join, refused_sources

print('== 1. Who decides about each change in this sprint? ==')
routes = {name: route(c) for name, c in CHANGES.items()}
for name, (who, why) in routes.items():
    print(f"{name:<34} {who}{': ' + '; '.join(why) if why else ''}")
print(dict(Counter(who for who, _ in routes.values())))

print('\n== 2. May the credit model use these sources? ==')
print('refused:', refused_sources('credit', ['transactions', 'risk class', 'complaint texts', 'web clicks']))

print('\n== 3. Was it known at the time? ==')
con = build()
wrong, right = latest_join(con), as_known_join(con)
for (loan, now, bad), (_, then, _) in zip(wrong, right):
    print(f"{loan}: class today {now:<7} class on the day {then:<7} {'defaulted' if bad else 'repaid'}")
print('"high means default" matches with today\'s class: %d of %d' % guess_from(wrong))
print('"high means default" matches with the class on the day: %d of %d' % guess_from(right))

print('\n== 4. Can we rebuild the training set? ==')
later = build(RISK + [('C1', 200, 'high')])
print('as known, same after new data arrives:', fingerprint(right) == fingerprint(as_known_join(later)))
print('latest, same after new data arrives:  ', fingerprint(wrong) == fingerprint(latest_join(later)))
corrected = build([r for r in RISK if r != ('C2', 105, 'medium')] + [('C2', 105, 'low')])
print('as known, same after the past is overwritten:', fingerprint(right) == fingerprint(as_known_join(corrected)))
