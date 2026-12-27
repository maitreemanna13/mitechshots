"""Lab: score three mock system design interviews and turn the scores into the next practice focus."""
import mock as K

print('1. Time plan for a 45-minute round')
print('   ' + ', '.join(f'{p} {t}' for p, t in K.PLAN))

dims = list(K.rubric(next(iter(K.MOCKS.values()))))
print('\n2. Three mocks, same candidate')
print('   ' + f"{'mock':<14}{'plan %':>7}" + ''.join(f'{d[:6]:>8}' for d in dims) + '   verdict')
for name, m in K.MOCKS.items():
    cov, _ = K.timing(m)
    s = K.rubric(m)
    print(f'   {name:<14}{cov:>7}' + ''.join(f'{s[d]:>8}' for d in dims) + f'   {K.verdict(s)}')

print('\n3. Feedback after each mock')
for name, m in K.MOCKS.items():
    _, flags = K.timing(m)
    print(f"   {name}: {'; '.join(flags) or 'timing on plan'}")
    for d, tip in K.feedback(K.rubric(m)):
        print(f'      practise {d}: {tip}')

print('\n4. Prompt bank with the probes interviewers tend to ask')
for prompt, probes in K.PROMPTS.items():
    print(f'   {prompt:<22}{len(probes)} probes, e.g. "{probes[0]}"')
