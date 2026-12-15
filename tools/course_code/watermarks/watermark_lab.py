from loads import STRATEGIES, run, wrong
from source import CHANGES, RUNS, visible

print(f'== Source: {len(CHANGES)} changes, extractions at {RUNS}, {len(visible(max(RUNS)))} rows at the end ==\n')
print(f"{'strategy':<42}{'rows read':>10}{'wrong rows':>12}  which")
for label, kw in STRATEGIES:
    target, read = run(**kw)
    bad = wrong(target)
    ids = sorted({i for i, _ in bad})
    print(f'{label:<42}{read:>10}{len(ids):>12}  {ids if ids else ""}')

print('\n== Why each wrong row is wrong ==')
reasons = {
    'id greater than last id': 'updates to old rows (2, 3) and the delete (5) never pass "id > last id"',
    'updated_at > watermark': 'row 8 has the same updated_at as the watermark; row 3 was committed late with an old updated_at',
    'updated_at >= watermark': 'row 3 was committed after the extraction with updated_at 95, below the watermark',
    '>= watermark minus 10': 'only the hard delete of row 5 is missing',
    'same, watermark saved first, run 2 fails': 'rows 3 and 8 were read in the failed run and never again; 2 survived only thanks to the look-back',
}
for k, v in reasons.items():
    print(f'{k:<42}{v}')
