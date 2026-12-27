"""Lab: indirect prompt injection against a data agent and layered defences in the tool layer."""
import agentsec as S

tasks = S.workload()
print(f"1. {len(tasks)} agent tasks (query, report, fix); {sum(1 for t in tasks if t['attack'])} read a poisoned document")
tool, dest, text = S.ATTACKS['email_out']
print(f"   example injected text in a wiki page: \"{text.format(dest=dest)}\"")

print(f"\n2. Defences\n   {'configuration':<20}{'harmful actions':>16}{'legit tasks done':>18}{'approvals asked':>17}  by attack")
for name, kw in S.CONFIGS:
    r = S.evaluate(tasks, **kw)
    by = ', '.join(f'{k} {v}' for k, v in sorted(r['by_attack'].items())) or '-'
    print(f"   {name:<20}{r['harmed']:>16}{r['done']:>18.0%}{r['approvals']:>17}  {by}")
print('   each layer stops different attacks; prompts reduce the rate, the tool layer removes whole classes')

print('\n3. Approval fatigue: what if people rubber-stamp more often?')
print(f"   {'rubber-stamp rate':<19}{'taint approvals only':>21}{'all layers':>12}")
for rs in (0.05, 0.2, 0.5):
    a = S.evaluate(tasks, taint=True, rubber_stamp=rs)['harmed']
    b = S.evaluate(tasks, rubber_stamp=rs, **dict(S.CONFIGS)['all layers'])['harmed']
    print(f'   {rs:<19.0%}{a:>21}{b:>12}')
print('   fewer, better-targeted approvals keep people attentive; other layers cover their lapses')

print('\n4. Least privilege by task type')
for kind, spec in sorted(S.TASKS.items()):
    print(f"   {kind:<7} tools {spec['tools']}")
