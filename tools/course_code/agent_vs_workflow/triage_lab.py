"""Lab: solve pipeline-failure triage as a workflow, a chatbot and an agent, and compare them."""
import random

import triage as T

incs = T.incidents()
novel = sum(i['kind'] in T.NOVEL for i in incs)
print(f'1. {len(incs)} failure alerts: {len(incs) - novel} of 5 known types, {novel} of 2 types nobody wrote rules for')
print(f"   e.g. {incs[0]['title']}: {[l for l in incs[0]['logs'] if l.startswith('ERROR')][0]}")

print(f"\n2. Results\n   {'design':<10}{'known right':>12}{'new right':>11}{'wrong answers':>15}{'escalated':>11}{'LLM calls':>11}{'max steps':>11}")
for name, design in (('workflow', T.workflow), ('chatbot', T.chatbot), ('agent', T.agent)):
    s = T.summary(T.evaluate(design, incs))
    print(f"   {name:<10}{s['known']:>12.0%}{s['novel']:>11.0%}{s['wrong']:>15}{s['escalated']:>11}{s['calls']:>11.1f}{s['max_steps']:>11}")
print('   the workflow is exact on what it knows and honest about the rest; the agent adapts but costs calls and errs')

print('\n3. Same alert, five agent runs: the path varies, the workflow never does')
inc = incs[0]
for seed in range(5):
    r = T.agent(inc, random.Random(seed), slip=0.3)
    print(f"   run {seed}: {r['steps']} steps, {r['llm_calls']} calls, correct {r['answer'] == inc['truth']}")

print('\n4. A hybrid: workflow first, agent only for what the rules do not cover')
rnd = random.Random(9)
rows = []
for i in incs:
    r = T.workflow(i)
    if r['escalated']:
        r = T.agent(i, rnd)
    r['correct'], r['novel'] = r['answer'] == i['truth'], i['kind'] in T.NOVEL
    rows.append(r)
s = T.summary(rows)
print(f"   known right {s['known']:.0%}, new right {s['novel']:.0%}, wrong answers {s['wrong']}, "
      f"LLM calls per alert {s['calls']:.1f}")
