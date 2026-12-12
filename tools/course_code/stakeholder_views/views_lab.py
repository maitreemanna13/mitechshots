from model import CONCERNS, FLOWS, across_borders, build, coverage, engagement, longest_chain, owners, sources_of

con = build()
print('== 1. Who, and how closely ==')
for who in dict.fromkeys((s, p, i) for s, p, i, _, _ in CONCERNS):
    print(f'{who[0]:<24} {engagement(*who[1:])}')

print('\n== 2. Finance director: where does the liquidity figure come from? ==')
print(', '.join(sources_of(con, 'liquidity report')))

print('\n== 3. Data protection officer: which personal data leaves a country? ==')
for row in across_borders(con):
    print(' | '.join(row))

print('\n== 4. Operations: whom do I call, and what is the longest chain? ==')
for flow, owner in owners(con)[:3]:
    print(f'{flow:<36} {owner}')
print('%d minutes: %s' % longest_chain(con, 'liquidity report'))

print('\n== 5. Concerns and views ==')
open_concerns, unused = coverage()
for who, concern in open_concerns:
    print(f'no view answers: {who}, "{concern}"')
print('nobody asked for:', ', '.join(unused))

print('\n== 6. One change in the model reaches every view ==')
con = build(FLOWS + [('core DE', 'account model', 'accounts', 1, 'DE', 'UK', 120, 'DE accounts', None)])
print('sources:', ', '.join(sources_of(con, 'liquidity report')))
print('borders without approval:', sum(r[-1] == 'MISSING' for r in across_borders(con)))
print('%d minutes: %s' % longest_chain(con, 'liquidity report'))
