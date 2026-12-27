"""Lab: index tables, diagrams and scanned pages two ways and measure what a strict reader can answer."""
from statistics import mean

import mmrag as M

print('1. Sources: 24 pump specification rows, 30 piping diagrams (images), 30 scanned work orders')
naive, structured = M.build('naive'), M.build('structured')
print(f'   naive pipeline: {len(naive)} chunks; structure-aware pipeline: {len(structured)} chunks')
for kind in ('table', 'image', 'scan'):
    a = next(c for c in naive if c['kind'] == kind)
    b = next(c for c in structured if c['kind'] == kind)
    print(f"\n   {kind}, naive:      {a['text'][:110]}")
    print(f"   {kind}, structured: {b['text'][:110]}")

print('\n2. 36 questions, 12 per source type: retrieve top 3, then a strict reader answers or abstains')
print(f"   {'pipeline':<12}{'source':<8}{'correct':>8}{'abstain':>8}{'context chars':>14}")
for p in ('naive', 'structured'):
    out, _ = M.evaluate(p)
    for kind, rows in out.items():
        print(f'   {p:<12}{kind:<8}{sum(r[0] for r in rows):>5}/12{sum(r[1] for r in rows):>8}{mean(r[2] for r in rows):>14.0f}')
print('   table cells without headers cannot be read; an image file name says nothing; OCR breaks identifiers')

print('\n3. Where the structure-aware pipeline still fails')
out, chunks = M.evaluate('structured')
figs = {d['id']: d for d in M.diagrams()}
missed = [c for c in chunks if c['kind'] == 'image' and figs[c['id']]['feature'] not in c['text']]
print(f'   the captioner missed the small feature label on {len(missed)} of {len(figs)} diagrams, e.g. {missed[0]["text"]!r}')
print(f"   ({missed[0]['id']} actually shows a {figs[missed[0]['id']]['feature']}); vision calls at indexing: {len(figs)}, one per image")

print('\n4. OCR error rate against answers on scanned work orders (12 questions)')
print(f"   {'misread rate':>12}{'naive':>8}{'with identifier fix':>21}")
for rate in (0.0, 0.1, 0.35, 0.6):
    n = sum(r[0] for r in M.evaluate('naive', ocr_rate=rate)[0]['scan'])
    s = sum(r[0] for r in M.evaluate('structured', ocr_rate=rate)[0]['scan'])
    print(f'   {rate:>12.2f}{n:>8}{s:>21}')
print('   the fix maps look-alike letters back to digits only inside identifier-shaped tokens, never in words')
