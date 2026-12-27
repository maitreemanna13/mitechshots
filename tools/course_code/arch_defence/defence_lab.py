"""Lab: find the weak points of an architecture proposal before the review, and fix them within a preparation budget."""
import defence as D

print('1. Claims in the proposal and their evidence')
for cat, claim, ev in D.CLAIMS:
    print(f'   {cat:<12}{ev:<10}({D.STRENGTH[ev]})  {claim}')

print(f'\n2. Likely challenges, risk = likelihood x severity x shortfall below a reference (total {D.total_risk()})')
for risk, persona, q, cat, s in D.challenge_risk():
    print(f'   {risk:>3}  {persona:<21}{q}')

print('\n3. Preparation budget: greedy by risk removed per hour')
for hours in (0, 5, 10, 20):
    claims, used, done = D.prepare(hours)
    acts = ', '.join(f'{c} {e}' for c, e, _ in done) or 'none'
    print(f'   {hours:>2} h budget: used {used:>2} h, remaining risk {D.total_risk(claims):>2}  [{acts}]')

print('\n4. Deck order: where does the recommendation appear?')
print(f'   chronological deck: slide {D.answer_first(D.OUTLINE_BAD)} of {len(D.OUTLINE_BAD)}')
print(f'   answer-first deck:  slide {D.answer_first(D.OUTLINE_GOOD)} of {len(D.OUTLINE_GOOD)}: '
      + ' | '.join(D.OUTLINE_GOOD[:4]) + ' | ...')

print('\n5. Still open after 10 hours (prepare an honest answer and a follow-up)')
claims, _, _ = D.prepare(10)
for risk, persona, q, cat, s in D.challenge_risk(claims):
    if risk:
        print(f'   {persona}: "{q}" -> say what is known, what is not, and when you will have a {cat} benchmark')
