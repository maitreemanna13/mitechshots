"""Lab: map manager stories to interview questions without overusing any, and find the gaps."""
import stories as S

print(f'1. {len(S.STORIES)} stories, {len(S.COMPETENCIES)} competencies in the loop')
print('   ' + f"{'competency':<16}" + ''.join(f'{k[:2]:>4}' for k in S.STORIES))
for c in S.COMPETENCIES:
    print(f'   {c:<16}' + ''.join(f"{S.STORIES[s].get(c, 0) or '.':>4}" for s in S.STORIES))

for title, plan in (('2. Best story for every question', S.best_each()),
                    (f'3. Each story used at most {S.MAX_USES} times', S.assign())):
    print(f'\n{title}')
    for q in S.COMPETENCIES:
        s = plan[q]
        print(f"   {q:<16}{(s or '- no story -'):<38}{S.STORIES[s].get(q, 0) if s else 0}")
    most = max(S.reuse(plan).items(), key=lambda kv: (kv[1], kv[0]))
    print(f"   total strength {S.strength(plan)}; most used: {most[0][:2]} x{most[1]}; weak or missing: {', '.join(S.gaps(plan))}")

print('\n4. Prepare new stories for the gaps, then re-plan')
S.STORIES['S9 made hiring panels fairer'] = {'inclusion': 3, 'hiring': 2, 'change': 1}
S.STORIES['S10 stopped a low-value project'] = {'prioritisation': 3, 'stakeholders': 2, 'failure': 1}
plan = S.assign()
print(f"   total strength {S.strength(plan)}; weak or missing: {', '.join(S.gaps(plan)) or 'none'}; "
      f"most used x{max(S.reuse(plan).values())}")
