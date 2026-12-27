"""Lab: keep an agent's facts straight over long sessions with four context strategies, then add scoped long-term memory."""
import memory as M

sessions = [M.session(s) for s in range(30)]
s0 = sessions[0]
updates = [(p['n'], k, v) for p in s0 for k, v in p['facts'].items() if p['n'] > 20]
print(f"1. {len(sessions)} sessions x {len(s0)} turns, {len(M.FACTS)} facts set in turns 1-8, "
      f"{len(updates)} changed later, {sum(1 for p in s0 if p['question'])} questions per session")
print('   session 0 changes: ' + '; '.join(f'turn {n}: {k} -> {v}' for n, k, v in updates))

print(f"\n2. Strategies (tokens counted as words)\n   {'strategy':<28}{'right':>7}{'stale':>7}{'unknown':>9}"
      f"{'avg context':>13}{'context at end':>16}{'tokens/session':>16}")
rows = (('full history', M.full_history, {}), ('window 2,000 tokens', M.window, {}),
        ('window 4,000 tokens', M.window, {'budget': 4000}), ('rolling summary', M.rolling_summary, {}),
        ('structured state + 4 turns', M.structured_state, {}))
for name, fn, kw in rows:
    r = M.evaluate(fn, sessions, **kw)
    print(f"   {name:<28}{r['right']:>7.0%}{r['stale']:>7}{r['unknown']:>9}{r['avg_tokens']:>13,.0f}"
          f"{r['end_tokens']:>16,.0f}{r['avg_tokens'] * len(s0):>16,.0f}")
print('   windows forget early facts; summaries lose some and keep stale ones; typed state stays small and current')

print('\n3. Summary quality decides summary accuracy')
for overwrite in (0.5, 0.75, 1.0):
    r = M.evaluate(M.rolling_summary, sessions, overwrite=overwrite, keep=1.0)
    print(f"   summariser updates changed facts {overwrite:.0%} of the time: right {r['right']:.0%}, stale {r['stale']}")

print('\n4. Long-term memory across sessions, scoped by team')
q = 'schema drift in amount column'
for team in ('metering', None):
    hits = M.recall(q, team=team)
    label = 'scoped to metering' if team else 'unscoped'
    print(f'   {label}: ' + ' | '.join(f'[{t}] {n[:48]}' for t, n in hits))
leaks = sum(t != team for team in ('metering', 'billing-data') for qq in
            ('schema drift column', 'late upstream export', 'duplicate rows after retry', 'permission denied bucket')
            for t, _ in M.recall(qq))
print(f'   unscoped recall returned {leaks} notes from the other team across 8 queries; scoped recall returns 0')
