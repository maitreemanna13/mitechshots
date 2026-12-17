"""Case study: the regulatory report run succeeded and the totals were wrong.

16 December 2026 at Larkspur Bank. The 02:00 report run finishes green. The general ledger (GL), an independent
record, disagrees. Three faults combine: the 14:00 card file is still missing at 02:00, the 09:00 file was
re-sent under a new name and loaded twice, and the 16 December FX file arrived at 02:10, so the job silently fell
back to 15 December rates. The lab reconciles against the GL, localises each fault, attributes the whole
difference to causes, then reruns with four controls: a manifest gate, a content-hash registry, an FX freshness
check and a reconciliation gate. At 02:00 the controlled run is HELD with reasons; at 03:00 it publishes and
matches the GL. All data is generated.
"""
import hashlib
import random
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

FX = {'2026-12-15': {'GBP': Decimal('1'), 'EUR': Decimal('0.8492'), 'USD': Decimal('0.7905')},
      '2026-12-16': {'GBP': Decimal('1'), 'EUR': Decimal('0.8473'), 'USD': Decimal('0.7871')}}
DAY = '2026-12-16'
CENT = Decimal('0.01')
TOLERANCE_GBP = Decimal('1.00')


def generate(seed=16):
    """Hourly files for the day and the producer's manifest."""
    rng = random.Random(seed)
    files, manifest, n = {}, [], 0
    for h in range(24):
        rows = []
        for _ in range(rng.randrange(220, 300)):
            n += 1
            cur = rng.choices(['GBP', 'EUR', 'USD'], [74, 19, 7])[0]
            sign = -1 if rng.random() < 0.06 else 1
            rows.append((f'T{n:06d}', cur, sign * Decimal(str(round(rng.lognormvariate(3.4, 1.0), 2)))))
        name = f'cards_20261216_{h:02d}.csv'
        text = '\n'.join(f'{t},{c},{a}' for t, c, a in rows)
        files[name] = text
        manifest.append({'file': name, 'rows': len(rows), 'sha256': sha(text)})
    return files, manifest


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def parse(text):
    return [(t, c, Decimal(a)) for t, c, a in (line.split(',') for line in text.splitlines())]


def gl_totals(files):
    """The general ledger: native totals per currency, booked independently of the data platform."""
    tot = defaultdict(Decimal)
    for text in files.values():
        for _, c, a in parse(text):
            tot[c] += a
    return dict(tot)


def landing(files, at):
    """What is in the landing folder at a given time ('02:00' or '03:00')."""
    landed = {k: v for k, v in files.items() if not (k.endswith('_14.csv') and at == '02:00')}
    landed['cards_20261216_09_resend.csv'] = files['cards_20261216_09.csv']
    fx_available = ['2026-12-15'] + (['2026-12-16'] if at >= '02:10' else [])
    return landed, fx_available


def to_gbp(rows, rates):
    return sum(((a * rates[c]).quantize(CENT, ROUND_HALF_UP) for _, c, a in rows), Decimal(0))


def gl_gbp(gl):
    return sum(((v * FX[DAY][c]).quantize(CENT, ROUND_HALF_UP) for c, v in gl.items()), Decimal(0))


def run_v1(landed, fx_available):
    """The original job: load everything, use the latest FX file available. Always 'succeeds'."""
    rows = [r for text in landed.values() for r in parse(text)]
    fx_date = max(fx_available)
    native = defaultdict(Decimal)
    for _, c, a in rows:
        native[c] += a
    return {'status': 'SUCCESS', 'rows': len(rows), 'fx_date': fx_date, 'native': dict(native),
            'gbp': to_gbp(rows, FX[fx_date])}


def run_v2(landed, fx_available, manifest, gl):
    """The controlled job: four gates before publishing."""
    reasons = []
    names = {m['file'] for m in manifest}
    missing = [m['file'] for m in manifest if m['file'] not in landed]
    if missing:
        reasons.append(f'manifest gate: missing {missing}')
    seen, rows, skipped = set(), [], []
    for name in sorted(landed):
        h = sha(landed[name])
        if h in seen:
            skipped.append(name)
            continue
        seen.add(h)
        if name in names:
            rows.extend(parse(landed[name]))
        else:
            skipped.append(name)
    if DAY not in fx_available:
        reasons.append(f'FX freshness: rates for {DAY} not available (latest {max(fx_available)})')
    gbp = to_gbp(rows, FX[DAY]) if DAY in fx_available else None
    if gbp is not None and abs(gbp - gl_gbp(gl)) > TOLERANCE_GBP:
        reasons.append(f'reconciliation gate: {gbp - gl_gbp(gl):+,.2f} GBP against GL')
    return {'status': 'HELD' if reasons else 'PUBLISHED', 'reasons': reasons, 'skipped': skipped,
            'rows': len(rows), 'gbp': gbp}


def attribute(files, landed, fx_available):
    """Split the v1 difference against the GL into causes, applying fixes one at a time."""
    gl = gl_totals(files)
    target = gl_gbp(gl)
    all_rows = [r for t in files.values() for r in parse(t)]
    v1 = run_v1(landed, fx_available)['gbp']
    no_dup = {k: v for k, v in landed.items() if not k.endswith('_resend.csv')}
    step1 = run_v1(no_dup, fx_available)['gbp']                       # remove the duplicate file
    step2 = to_gbp([r for t in files.values() for r in parse(t)], FX[max(fx_available)])  # add the missing file
    step3 = to_gbp(all_rows, FX[DAY])                                 # use the right FX date
    return target, v1, [('duplicate 09:00 file', v1 - step1), ('missing 14:00 file', step1 - step2),
                        ('stale FX rates (15 Dec)', step2 - step3), ('rounding per row vs per currency', step3 - target)]
