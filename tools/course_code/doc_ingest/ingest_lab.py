"""Lab: parse, clean, structure and chunk three Corvane Engineering documents, then compare chunking strategies."""
import re
from collections import Counter

import ingest as I

print('1. PDF text as extracted, around the page break')
tail = I.PDF_PAGES[0].splitlines()[-2:] + I.PDF_PAGES[1].splitlines()[:2]
for line in tail:
    print(f'   | {line}')

print('\n2. Cleaning the PDF text')
first = Counter(p.splitlines()[0] for p in I.PDF_PAGES)
print(f'   repeated first line on {max(first.values())} of {len(I.PDF_PAGES)} pages -> removed as a header: "{max(first, key=first.get)}"')
print('   "Page n of 3" lines removed as footers; "back-" + "wash" joined; the rinse sentence rejoined across pages:')
rinse = next(e for e in I.clean_pdf(I.PDF_PAGES) if 'final rinse' in e['text'])
print('   ' + re.search(r'The final rinse[^.]*\.', rinse['text']).group())

print('\n3. Structured elements from all three sources')
els = I.all_elements()
for doc in ('man-fb200', 'rb-headloss', 'arch-filter-telemetry'):
    kinds = Counter(e['kind'] for e in els if e['doc'] == doc)
    print(f'   {doc:<22} ' + ', '.join(f'{k} {v}' for k, v in sorted(kinds.items())))
html_text = ' '.join(e['text'] for e in els if e['doc'] == 'rb-headloss')
for label, marker in (('navigation', 'Contact'), ('cookie banner', 'cookies'), ('footer', 'Copyright'), ('script', 'track()')):
    print(f"   HTML {label:<13} in parsed elements: {'yes' if marker in html_text else 'no'}")
table = next(e for e in els if e['kind'] == 'table' and e['doc'] == 'man-fb200')
print('   alarm table rows keep their column names:')
for row in table['text'].splitlines():
    print(f'     {row}')

print('\n4. Chunking strategies compared on 10 questions (all phrases needed must sit in one chunk)')
print(f"   {'strategy':<30} {'chunks':>6} {'avg words':>9} {'intact':>7} {'in top 3':>9} {'boilerplate':>12}")
for s in I.STRATEGIES:
    r = I.evaluate(s)
    print(f"   {s:<30} {r['chunks']:>6} {r['avg words']:>9.1f} {r['answers intact in a chunk']:>5}/10 "
          f"{r['intact answer in top 3']:>7}/10 {r['chunks with boilerplate']:>12}")

print('\n5. Where fixed-size chunks go wrong')
fixed = I.make_chunks('fixed 40 words')
for q, phrases in I.QUESTIONS:
    if not any(I.intact(c, phrases) for c in fixed):
        print(f'   lost: {q}')
broken = next(c for c in fixed if 'Page 1 of 3' in c['text'])
print('   a chunk spanning the page break:')
print('   "' + ' '.join(broken['text'].split()[-22:]) + '"')

print('\n6. A structure-aware chunk carries its heading path as context')
c = next(c for c in I.make_chunks('structure-aware') if 'Checks' in c['path'])
for line in c['text'].splitlines():
    print(f'   {line}')
