from raft import Cluster

c = Cluster(['n1', 'n2', 'n3', 'n4', 'n5'])

c.say('-- 1. normal operation')
c.election('n1')
c.append('n1', 'policy 42 active')
c.append('n1', 'claim 7 opened')

c.say('-- 2. partition {n1, n2} | {n3, n4, n5}')
c.partition({'n1', 'n2'}, {'n3', 'n4', 'n5'})
c.append('n1', 'claim 7 closed')                    # old leader on the minority side
c.election('n3')                                     # majority side elects a new leader
c.append('n3', 'claim 7 paid')

c.say('-- 3. heal')
c.heal()
c.append('n1', 'claim 7 reopened')                   # old leader still thinks it leads
c.election('n2')                                     # a node with an out-of-date log campaigns
c.election('n2')                                     # and again, in a new term
c.election('n4')                                     # an up-to-date node campaigns
c.append('n4', 'no-op')                              # new leader commits an entry of its own term

for e in c.events:
    print(e)

print('\n== Final state ==')
for n in c.nodes.values():
    print(f'  {n.name}: term {n.term}, {n.role:<9} commit {n.commit}, log {[f"{t}:{cmd}" for t, cmd in n.log]}')
committed = [(1, 'policy 42 active'), (1, 'claim 7 opened'), (2, 'claim 7 paid')]
print('all logs identical:', len({tuple(n.log) for n in c.nodes.values()}) == 1,
      '| every committed entry kept:', all(all(e in n.log for e in committed) for n in c.nodes.values()),
      '| uncommitted entries from the old leader kept:', any((1, 'claim 7 closed') in n.log for n in c.nodes.values()))
