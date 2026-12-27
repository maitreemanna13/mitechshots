"""Lab: a table-onboarding agent as a state graph with conditional edges, checkpoints, interrupts and recovery."""
import onboard as O
from minigraph import MemorySaver, RecursionLimit

print('1. Happy path, auto-approved')
w = O.World()
r = O.build(w, [O.GOOD], approver=lambda s: 'approve').invoke(O.start_state())
for line in r['state']['log']:
    print('   ' + line)
print(f"   status {r['status']}, tables {w.tables}, catalog {w.catalog}")

print('\n2. Conditional edge: the first proposal fails validation and loops back')
w = O.World()
trace = []
r = O.build(w, [O.BAD, O.GOOD], approver=lambda s: 'approve').invoke(O.start_state(), trace=trace)
print('   path: ' + ' -> '.join(trace))
print(f"   attempts {r['state']['attempts']}")

print('\n3. Interrupt: pause for a person, resume on the same thread')
saver, w = MemorySaver(), O.World()
app = O.build(w, [O.GOOD], saver=saver)
r = app.invoke(O.start_state(), thread='onboard-42')
print(f"   status {r['status']} at node '{r['node']}', asking about {r['ask']['table']}")
print(f"   checkpoints saved {len(saver.history('onboard-42'))}, tables created so far {len(w.tables)}")
r = app.invoke(thread='onboard-42', resume='approve')
print(f"   resumed with 'approve': status {r['status']}, tables {w.tables}")
saver2, w2 = MemorySaver(), O.World()
app2 = O.build(w2, [O.GOOD], saver=saver2)
app2.invoke(O.start_state(), thread='onboard-43')
r = app2.invoke(thread='onboard-43', resume='reject')
print(f"   resumed with 'reject': status {r['status']}, tables {w2.tables}")

print('\n4. Crash after create: resume from the checkpoint versus start again')
for use_saver in (True, False):
    w = O.World(fail_register=1)
    saver = MemorySaver() if use_saver else None
    app = O.build(w, [O.GOOD], approver=lambda s: 'approve', saver=saver)
    try:
        app.invoke(O.start_state(), thread='onboard-44')
    except ConnectionError as e:
        first = str(e)
    r = app.invoke(None if use_saver else O.start_state(), thread='onboard-44')
    label = 'with checkpointer   ' if use_saver else 'without checkpointer'
    print(f"   {label}: first run failed ({first}); retry {r['status']}, create called {w.calls['create']}x, "
          f"tables {w.tables}")

print('\n5. Recursion limit: a proposer that never gets it right')
w = O.World()
try:
    O.build(w, [O.BAD], approver=lambda s: 'approve', limit=10).invoke(O.start_state())
except RecursionLimit as e:
    print(f'   RecursionLimit: {e}; tables created {len(w.tables)}')
