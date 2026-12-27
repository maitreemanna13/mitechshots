"""Lab: evaluate two agent versions with repeated runs, compare them honestly, audit an LLM judge, read a trace."""
import evalkit as E

tasks = E.suite()
r1, r2 = E.run_suite(tasks, 'v1'), E.run_suite(tasks, 'v2')
print(f'1. Suite of {len(tasks)} tasks in {len(E.CATEGORIES)} categories, each run 5 times per version')
print(f"   {'version':<9}{'pass@1':>8}{'pass@5':>8}{'pass^5':>8}{'steps':>7}{'tool precision':>16}{'tokens/run':>12}")
for name, r in (('v1', r1), ('v2', r2)):
    m = E.metrics(tasks, r)
    print(f"   {name:<9}{m['pass@1']:>8.0%}{m['pass@k']:>8.0%}{m['pass^k']:>8.0%}{m['steps']:>7.1f}"
          f"{m['tool_precision']:>16.0%}{m['tokens']:>12,.0f}")
print('   pass@5 says "can it ever"; pass^5 says "does it every time": what users feel')

lo, hi = E.bootstrap_delta(E.task_rates(tasks, r1), E.task_rates(tasks, r2))
print(f'\n2. Is v2 better? pass@1 change, 95% bootstrap interval over tasks: {lo:+.1%} to {hi:+.1%}')
c1, c2 = E.by_category(tasks, r1), E.by_category(tasks, r2)
for c in E.CATEGORIES:
    flag = '  <- regression' if c2[c] - c1[c] < -0.1 else ''
    print(f'   {c:<12} v1 {c1[c]:.0%}  v2 {c2[c]:.0%}  ({c2[c] - c1[c]:+.0%}){flag}')

print('\n3. One run per task: six evaluation days, six verdicts')
for s in range(6):
    a = E.metrics(tasks, E.run_suite(tasks, 'v1', k=1, seed=s))['pass@1']
    b = E.metrics(tasks, E.run_suite(tasks, 'v2', k=1, seed=s))['pass@1']
    print(f"   seed {s}: v1 {a:.0%}, v2 {b:.0%} -> {'v2 better' if b > a else 'v1 better' if a > b else 'tie'}")

print('\n4. Auditing an LLM judge against 120 human labels')
j = E.judge_report(E.judged_answers())
print(f"   agreement {j['agreement']:.0%}; wrong answers passed by the judge: long {j['false_pass_long']:.0%}, "
      f"short {j['false_pass_short']:.0%}")
print('   verbosity bias: control answer length or check claims, and keep sampling human labels')

print('\n5. One traced run (OpenTelemetry-style GenAI attributes)')
for depth, name, attrs in E.trace_run(tasks[2], 'v2')[:5] + E.trace_run(tasks[2], 'v2')[-1:]:
    print('   ' + '  ' * depth + f"{name}: " + ', '.join(f'{k}={v}' for k, v in attrs.items()))
