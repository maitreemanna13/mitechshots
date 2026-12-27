"""Lab: compare four multi-agent DataOps designs on one simulated month of operations events."""
import dataops as D

roots, events = D.make_month()
print(f'1. One month at Corvane Energy: {len(roots)} root causes produced {len(events)} events')
for rtype, spec in D.ROOTS.items():
    n_ev = sum(1 for e in events if roots[e['root']]['type'] == rtype)
    print(f'   {rtype:<16}{spec[4]:>4} causes {n_ev:>4} events  right action: {spec[2]}')

base = D.manual_hours()
print(f'\n2. Manual baseline: on-call handles every cause by hand: {base:.1f} hours a month')

print('\n3. Four designs, same month (graded against the known root causes)')
print(f"   {'design':<31}{'resolved':>9}{'wrong':>7}{'dupes':>7}{'escal.':>8}{'approv.':>9}{'human h':>9}{'tokens':>8}")
for name in D.DESIGNS:
    m = D.run(name)
    print(f"   {name:<31}{m['resolved'] / m['roots']:>9.0%}{m['wrong']:>7}{m['duplicates']:>7}{m['escalations']:>8}"
          f"{m['approvals']:>9}{m['human_hours']:>9.1f}{m['tokens'] / 1e6:>7.1f}M")

final = '+ verifier and risk approvals'
print('\n4. Router accuracy in the final design')
for acc in (0.95, 0.85, 0.7):
    m = D.run(final, router=acc)
    print(f"   router {acc:.0%}: resolved {m['resolved'] / m['roots']:.0%}, escalations {m['escalations']}, "
          f"wrong {m['wrong']}, human {m['human_hours']:.1f} h")

print('\n5. The cost specialist is down for a third of the month (fallback: escalate)')
m0, m1 = D.run(final), D.run(final, down=('cost',), down_share=0.33)
print(f"   escalations {m0['escalations']} -> {m1['escalations']}, wrong {m0['wrong']} -> {m1['wrong']}, "
      f"resolved {m0['resolved']} -> {m1['resolved']}")

print('\n6. Where the remaining human time goes (final design)')
parts = {'approvals': m0['approvals'] * D.MINUTES['approval'], 'escalations': m0['escalations'] * D.MINUTES['escalation'],
         'cleanup of wrong actions': m0['wrong'] * D.MINUTES['cleanup'], 'duplicate tickets': m0['duplicates'] * D.MINUTES['duplicate']}
for k, v in parts.items():
    print(f'   {k:<26}{v / 60:>6.1f} h')
print(f"   total {m0['human_hours']:.1f} h against {base:.1f} h manual ({1 - m0['human_hours'] / base:.0%} less)")
