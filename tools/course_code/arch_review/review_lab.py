"""Lab: separate facts from values in an architecture disagreement, then compare review processes."""
import review as R

print(f'1. Decision: {R.OPTIONS[0]} or {R.OPTIONS[1]} for trading positions')
print('   criteria: ' + ', '.join(R.CRITERIA))
for name, (choice, margin) in R.views().items():
    print(f"   {name:<16}weights {R.PEOPLE[name]['weights']}  prefers {choice} ({margin:+.2f})")

print('\n2. Where the facts disagree (scores for the same option differ by 2 or more)')
for option, criterion, vals in R.fact_gaps():
    print(f'   {option} / {criterion}: scores {vals}')

print('\n3. After a two-week spike (measured latency, metered cost, on-call drill, skills survey)')
print(f'   agreed scores: {R.OPTIONS[0]} {R.EVIDENCE[R.OPTIONS[0]]}, {R.OPTIONS[1]} {R.EVIDENCE[R.OPTIONS[1]]}')
for name, (choice, margin) in R.views(use_evidence=True).items():
    print(f'   {name:<16}prefers {choice} ({margin:+.2f})')

lw = R.break_even_latency_weight()
print(f'\n4. What is left is a values question: streaming wins on the agreed facts once latency carries {lw}% of the weight')
print(f"   Head of Trading weights latency {R.PEOPLE['Head of Trading']['weights'][0]}%; the others 15-30%")
print('   decision owner (Head of Data) decides: what is 1 point of latency worth to the trading desk?')

arr = R.arrivals()
print(f'\n5. Review process: {len(arr)} design reviews in 26 weeks')
for label, waits in (('fortnightly board, 6 per meeting', R.board_process(arr)),
                     ('async written review, escalate 15%', R.async_process(arr))):
    med, p90, over = R.summary(waits)
    print(f'   {label:<36}median {med:>5.1f} days, p90 {p90:>5.1f} days, over 3 weeks {over:.0%}')
