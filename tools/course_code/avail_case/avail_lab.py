from avail import budget_left, downtime_minutes, parallel, rpo_rto, series

print('ASSUMED availabilities, for illustration only: load balancer 99.99%, one API instance 99.5%,')
print('one database node 99.9%, object storage 99.99%, one stream broker 99.5%.\n')

print('== 1. Claims intake path: load balancer -> API -> database -> object storage ==')
single = series(0.9999, 0.995, 0.999, 0.9999)
print(f'one API, one database:            {single:.4%}  about {downtime_minutes(single):,.1f} min down per 30 days')
api3 = parallel(0.995, 3)
db2 = parallel(0.999, 2)
redundant = series(0.9999, api3, db2, 0.9999)
print(f'3 API instances, 2 database nodes: {redundant:.4%}  about {downtime_minutes(redundant):,.1f} min down per 30 days')
print('the parts you cannot duplicate (load balancer, storage) now set the ceiling')

print('\n== 2. Adding a dependency in series always lowers availability ==')
with_broker = series(redundant, 0.995)
print(f'add one stream broker in the request path: {with_broker:.4%}  about {downtime_minutes(with_broker):,.1f} min')
with_cluster = series(redundant, parallel(0.995, 3))
print(f'add a 3-broker cluster instead:            {with_cluster:.4%}  about {downtime_minutes(with_cluster):,.1f} min')

print(f'or publish asynchronously from an outbox:  {redundant:.4%}  about {downtime_minutes(redundant):,.1f} min '
      '(a broker outage delays events, not intake)')

print('\n== 3. Error budget for a 99.9% objective over 30 days ==')
incidents = [('bad deploy rolled back', 18), ('zone network fault', 12), ('slow queries over threshold', 9)]
used = 0
for name, mins in incidents:
    used += mins
    print(f'{name:<28} {mins:>3} min; budget left {budget_left(0.999, used):5.1f} of {budget_left(0.999, 0):.1f} min')

print('\n== 4. Recovery strategies (assumed restore times) ==')
for s in ('nightly backup', 'backup + log shipping every 5 min', 'async replica in another zone', 'sync replica in another zone'):
    rpo, rto = rpo_rto(s)
    print(f'{s:<35} worst data loss {rpo:>5,} min   restore {rto:>4} min')
print('replicas copy mistakes too: a bad DELETE reaches every replica, so keep point-in-time recovery as well')
