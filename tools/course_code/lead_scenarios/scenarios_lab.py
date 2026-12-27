"""Lab: score responses to six leadership scenarios, then play three response styles through one programme."""
import scenarios as S

print('1. Six scenarios; each option scored 0-2 on: ' + ', '.join(S.RUBRIC))
for sc in S.SCENARIOS:
    print(f"\n   {sc['id']} {sc['title']}")
    best = S.pick(sc, 'balanced')
    for k in sorted(sc['options']):
        text, scores, _ = sc['options'][k]
        mark = '  <- best on the rubric' if k == best else ''
        print(f'      {k}) {S.rubric_total(sc["options"][k]):>2}/10  {text}{mark}')

print('\n2. Three styles played through all six scenarios')
print(f"   {'style':<10}{'choices':<14}{'exec':>6}{'business':>9}{'team':>6}{'risk':>6}{'weeks':>7}{'cost k':>8}{'rubric':>8}{'health':>8}")
for style in ('pleaser', 'purist', 'balanced'):
    choices, st = S.play(style)
    rub = sum(S.rubric_total(sc['options'][k]) for sc, k in zip(S.SCENARIOS, choices))
    print(f"   {style:<10}{' '.join(choices):<14}{st['exec']:>+6}{st['business']:>+9}{st['team']:>+6}{st['risk']:>6}"
          f"{st['weeks']:>7}{st['cost']:>+8}{rub:>8}{S.outcome(st):>8.1f}")

_, bal = S.play('balanced')
_, ple = S.play('pleaser')
print(f"\n3. What the balanced style paid: {bal['weeks']} weeks of delay and {bal['cost'] - ple['cost']}k less saving than the pleaser;")
print(f"   what it avoided: {ple['risk'] - bal['risk']} risk points and a team trust swing of {bal['team'] - ple['team']:+}")
