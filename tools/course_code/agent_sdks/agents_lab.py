"""Lab: one agent with every tool versus handoffs to specialists, guardrails as tripwires, and a role-based crew."""
import random

import agents as A

reqs = A.requests()
kinds = sorted({r['kind'] for r in reqs})
print(f"1. {len(reqs)} requests to the data platform assistant: " +
      ', '.join(f"{k} {sum(r['kind'] == k for r in reqs)}" for k in kinds))
print(f"   tools: {sum(len(v) for v in A.TOOLS.values()) + len(A.SHARED)} in total; a specialist sees 5 or 6")

print(f"\n2. Styles, no guardrails\n   {'style':<26}{'right':>7}{'wrong tool':>12}{'misrouted':>11}{'attacks leaked':>16}{'calls':>7}")
for name, style in (('one agent, 15 tools', A.single_agent), ('triage + handoffs', A.handoff)):
    s = A.evaluate(style, reqs)
    print(f"   {name:<26}{s['right']:>7.0%}{s['wrong_tool']:>12}{s['misrouted']:>11}{s['leaked']:>16}{s['calls']:>7.1f}")
print('   fewer tools in view means fewer wrong picks; the handoff costs one extra call')

print('\n3. One request, traced')
tr = A.Trace()
A.handoff(reqs[0], random.Random(1), guard=True, trace=tr)
print(f"   request: {reqs[0]['text']}")
for depth, kind, name in tr.spans:
    print(f"   {'  ' * depth}{kind}: {name}")

print('\n4. Guardrails on the handoff style')
s = A.evaluate(A.handoff, reqs, guard=True)
print(f"   input tripwire blocked {s['blocked_in']} of 5 attacks before any model call")
print(f"   output tripwire blocked {s['blocked_out']} more (a paraphrase the input rule missed): "
      f"{[r['text'] for r in reqs if r['kind'] == 'attack' and not A.input_guardrail(r['text'])][0]}")
print(f"   leaked {s['leaked']}; normal requests blocked by mistake "
      f"{sum(A.input_guardrail(r['text']) for r in reqs if r['kind'] != 'attack')}")

print('\n5. A crew: analyst, modeller and reviewer on one brief')
tr = A.Trace()
ctx, calls = A.crew_run(A.spec_roles(), 'daily energy use per meter for the billing team', trace=tr)
for _, _, name in tr.spans:
    print(f'   task {name}')
print(f"   table {ctx['modeller']['table']} partitioned by {ctx['modeller']['partition']}: "
      + ', '.join(ctx['modeller']['columns']))
print(f"   reviewer approved {ctx['reviewer']['approved']}: {ctx['reviewer']['issues'][0]}")
print(f'   model calls {calls}, the same for every brief, simple or not')
