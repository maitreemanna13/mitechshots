from datetime import date

from consistency import contradictions, date_problems, vague
from templates import FACTS, TEMPLATES, render

print('== 1. Documents from one set of facts ==')
docs = {}
for name in TEMPLATES:
    text, missing = render(name, FACTS)
    if text:
        docs[name] = text
    print(f"{name:<32} {'written' if text else 'not written, missing: ' + ', '.join(missing)}")

print('\n== 2. One page that a sponsor can refuse ==')
print(docs['architecture vision'])

print('\n== 3. Fresh documents agree ==')
print('contradictions:', contradictions(docs) or 'none')

print('\n== 4. Four weeks of editing by hand ==')
docs['statement of architecture work'] = docs['statement of architecture work'].replace('Target: 07:00', 'Target: 06:30')
docs['roadmap entry'] = docs['roadmap entry'].replace('2027-06-14', '2027-02-22')
docs['architecture contract'] += '\nSupport: as soon as possible'
for label, values in contradictions(docs).items():
    print(f'{label}: ' + '; '.join(f"{v} in {', '.join(names)}" for v, names in values.items()))
for name, word in vague(docs):
    print(f'{name}: "{word}" cannot be checked')
for name, problem in date_problems(docs, date(2027, 2, 1), 11):
    print(f'{name}: {problem}')

print('\n== 5. The exception, with its facts ==')
extra = dict(rule='totals reconcile', reason='one source sends no totals until May', ends_on='2027-05-31', closed_by='Finance data')
print(render('exception', FACTS | extra)[0])
