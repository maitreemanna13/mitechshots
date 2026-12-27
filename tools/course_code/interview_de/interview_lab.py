"""Lab: score four answers to one behavioural-technical question and see what moves an answer up a level."""
import signals as S

print('1. Question: ' + S.QUESTION)
names = list(S.SIGNALS)
print('\n2. Signals found in each answer')
print('   ' + f"{'signal':<11}" + ''.join(f'{k:>4}' for k in S.ANSWERS))
have = {k: S.found(a) for k, a in S.ANSWERS.items()}
for n in names:
    print(f'   {n:<11}' + ''.join(f"{'x' if n in have[k] else '.':>4}" for k in S.ANSWERS))

print('\n3. Level reached and what is missing for the next level')
for k, a in S.ANSWERS.items():
    lvl, need = S.level(a)
    we, i = S.we_ratio(a)
    vague = S.vague_words(a)
    print(f"   {k}: {lvl:<13} words {len(a.split()):>3}  we/I {we}/{i}  next needs: {', '.join(need) or '-'}"
          + (f"  vague: {', '.join(vague)}" if vague else ''))

print('\n4. From B to C: the sentences that add the lead signals')
extra = [s.strip() for s in S.ANSWERS['C'].split('. ') if s.strip() and s.strip() not in S.ANSWERS['B']]
for s in extra:
    gained = sorted(S.found(s) - have['B'])
    if gained:
        print(f"   + {', '.join(gained)}: {s.rstrip('.')}.")
