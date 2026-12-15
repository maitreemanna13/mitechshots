import copy
import difflib
from pathlib import Path
from contract import CHECKS
from generate import META, onboarding_doc, select_sql
from readers import PLUGINS

HERE = Path(__file__).parent

print('== 1. One contract, four plug-ins ==')
print(f"{'plug-in':<12}" + ''.join(f'{c.__name__:<20}' for c in CHECKS))
for name, cls in PLUGINS.items():
    print(f'{name:<12}' + ''.join(f"{'pass' if c(cls) else 'FAIL':<20}" for c in CHECKS))

print('\n== 2. Golden file: generated SQL against the approved version ==')
golden = (HERE / 'golden' / 'claims_select.sql').read_text()
print('current generator matches golden:', select_sql(META) == golden)
changed = select_sql(META, keyword='select distinct')       # someone "improves" the template
print('after a template change:', changed == golden)
print(''.join(difflib.unified_diff(golden.splitlines(True), changed.splitlines(True), 'golden', 'generated')), end='')

print('\n== 3. Onboarding document from metadata ==')
doc = onboarding_doc(META)
print(doc, end='')

print('\n== 4. Is the committed document stale? ==')
older = copy.deepcopy(META)
older['columns'] = older['columns'][:3]                       # the doc was generated before claimant_email was added
committed = onboarding_doc(older)
stale = [l[2:] for l in difflib.ndiff(committed.splitlines(), doc.splitlines()) if l.startswith('+ ')]
print('stale:', bool(stale), '| missing lines:', stale)
