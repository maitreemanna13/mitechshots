from bus import story
from consumers import Reserver, Screen, history, who_listens

print('== 1. The warehouse reads an hour later ==')
for style in ('thin', 'state', 'business'):
    log, orders = story(style)
    steps = history(log.read(), orders if style == 'thin' else None)
    print(f"{style:<9} {', '.join(f'{o} {s}' for o, s in steps)}; calls to the owner: {orders.calls}")

print('\n== 2. What is inside one event? ==')
for style in ('thin', 'state', 'business'):
    print(f"{style:<9} {story(style)[0].events[2]}")

print('\n== 3. Events arrive twice and in the wrong order ==')
log, _ = story('state')
arrival = [log.events[i] for i in (0, 1, 3, 2, 3)]           # shipped before paid, then shipped again
for check in (True, False):
    screen = Screen(check)
    for e in arrival[:4]:
        screen.handle(e)
    print(f"{'compares versions' if check else 'takes the last one':<19} A1 is {screen.orders['A1']['status']}")
for remember in (True, False):
    r = Reserver(remember)
    for e in log.events + log.events[:2]:
        r.handle(e)
    print(f"{'remembers events' if remember else 'does not remember':<19} reserved {r.reserved} items")

print('\n== 4. A new reader joins after a year ==')
print('whole log:     ', history(log.read()))
print('compacted log: ', history(log.compacted()))
print('business events, compacted:', history(story('business')[0].compacted()), '- the amount is', story('business')[0].compacted()[-1].get('pence', 'gone'))

print('\n== 5. Who would notice if OrderPaid changed? ==')
subscriptions = {'warehouse': {'OrderPlaced', 'OrderPaid', 'OrderShipped'}, 'fraud': {'OrderPlaced', 'OrderPaid'}, 'mail': {'OrderShipped'}}
print(who_listens(subscriptions, 'OrderPaid'))
