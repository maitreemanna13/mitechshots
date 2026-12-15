from outbox import consume, dual_write, with_outbox
from saga import STEPS, run
from twopc import two_phase

P = ['policy_db', 'payments_db', 'ledger']
print('== 1. Two-phase commit ==')
for label, votes, kw in (('all vote yes', dict.fromkeys(P, True), {}),
                         ('ledger votes no', {**dict.fromkeys(P, True), 'ledger': False}, {}),
                         ('coordinator crashes after votes', dict.fromkeys(P, True), {'crash_after_votes': True}),
                         ('... and recovers after 40 ticks', dict.fromkeys(P, True), {'crash_after_votes': True, 'recover_at': 40})):
    outcome, states, held = two_phase(votes, **kw)
    held_text = 'until the coordinator returns' if held == float('inf') else f'{held} ticks'
    print(f'{label:<34}{outcome:<9}{states}  locks held {held_text}')

print('\n== 2. A payout saga ==')
for fail_at, cf in ((None, 0), (2, 0), (2, 1)):
    result, log, tries = run(fail_at, cf)
    where = 'no failure' if fail_at is None else f'{STEPS[fail_at][0]} fails' + (f', first compensation fails {cf}x' if cf else '')
    print(f'{where}: {result}; compensation attempts {tries}')
    for line in log:
        print('   ', line)

print('\n== 3. Dual write against the outbox (100 approved claims) ==')
rows, broker = dual_write()
print(f'dual write: {rows} rows, {len(broker)} events published, {rows - len(set(e for e, _, _ in broker))} lost, '
      f'consumer applied {consume(broker)}')
rows, broker = with_outbox()
print(f'outbox:     {rows} rows, {len(broker)} events published, {len(broker) - len(set(e for e, _, _ in broker))} duplicates, '
      f'consumer applied {consume(broker)}')
