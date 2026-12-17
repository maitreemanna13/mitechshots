"""Find missing and duplicate files, then duplicate records, in an hourly feed.

The card processor sends one file an hour, named cards_<YYYYMMDD>_<HH>_<seq>.csv, with a manifest giving each
file's row count and SHA-256. Over three days, Larkspur Bank's landing zone shows: a missing hour, a file
re-sent under a new name (same content), a truncated file, a late file, and an overlap where the producer's
retry re-extracted rows already sent. Within the rows are exact duplicates, corrections (same key, new version)
and genuine look-alikes: two real payments with the same amount, merchant and minute. All data is generated.
"""
import hashlib
import random
from collections import Counter, defaultdict
from datetime import datetime, timedelta

START = datetime(2026, 12, 14)
HOURS = 72


def make_rows(rng, hour_start, n, first_id):
    rows = []
    for i in range(n):
        rows.append({'txn_id': f'T{first_id + i:07d}', 'version': 1,
                     'booked': (hour_start + timedelta(minutes=rng.randrange(60))).strftime('%Y-%m-%d %H:%M'),
                     'merchant': f'M{rng.randrange(300):03d}', 'amount': f'{rng.lognormvariate(3.3, 1):.2f}'})
    return rows


def body(rows):
    return '\n'.join(f'{r["txn_id"]},{r["version"]},{r["booked"]},{r["merchant"]},{r["amount"]}' for r in rows)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def generate(seed=6):
    """Returns (manifest, landed). manifest: what the producer says it sent; landed: what arrived."""
    rng = random.Random(seed)
    manifest, landed, next_id = [], [], 1
    for h in range(HOURS):
        t = START + timedelta(hours=h)
        rows = make_rows(rng, t, rng.randrange(180, 260), next_id)
        next_id += len(rows)
        if h % 9 == 4:                                     # a genuine look-alike: same amount, merchant, minute
            twin = dict(rows[0], txn_id=f'T{next_id:07d}')
            next_id += 1
            rows.append(twin)
        if h % 11 == 7:                                    # a correction: same key, new version
            rows.append(dict(rows[3], version=2, amount=f'{float(rows[3]["amount"]) + 10:.2f}'))
        if h % 13 == 2:                                    # an exact duplicate row inside the file
            rows.append(dict(rows[5]))
        name = f'cards_{t:%Y%m%d_%H}_{h + 1:05d}.csv'
        text = body(rows)
        manifest.append({'file': name, 'seq': h + 1, 'hour': t, 'rows': len(rows), 'sha256': sha(text)})
        arrived = t + timedelta(hours=1, minutes=5)
        if h == 30:                                        # never arrives
            continue
        if h == 45:                                        # arrives late
            arrived += timedelta(hours=5)
        if h == 52:                                        # truncated in transfer
            text = body(rows[:-40])
        landed.append({'file': name, 'arrived': arrived, 'text': text})
        if h == 20:                                        # re-sent under a new name, same content
            landed.append({'file': f'cards_{t:%Y%m%d_%H}_{h + 1:05d}_resend.csv', 'arrived': arrived + timedelta(hours=2), 'text': text})
        if h == 60:                                        # producer retry re-extracts the previous hour's rows too
            prev = landed[-2]['text']
            landed[-1] = dict(landed[-1], text=prev + '\n' + text)
    return manifest, landed


def parse(text):
    out = []
    for line in text.splitlines():
        txn, ver, booked, merchant, amount = line.split(',')
        out.append({'txn_id': txn, 'version': int(ver), 'booked': booked, 'merchant': merchant, 'amount': amount})
    return out


def file_checks(manifest, landed, deadline=timedelta(hours=2)):
    """Compare landed files with the manifest and the expected schedule."""
    by_name = {f['file']: f for f in landed}
    by_hash = defaultdict(list)
    for f in landed:
        by_hash[sha(f['text'])].append(f['file'])
    findings = []
    seqs = sorted(m['seq'] for m in manifest if m['file'] in by_name)
    for a, b in zip(seqs, seqs[1:]):
        for missing in range(a + 1, b):
            findings.append(('missing', f'sequence {missing:05d} not landed'))
    for m in manifest:
        f = by_name.get(m['file'])
        if not f:
            continue
        n = len(f['text'].splitlines())
        if sha(f['text']) != m['sha256']:
            kind = 'truncated' if n < m['rows'] else 'overlap' if n > m['rows'] else 'altered'
            findings.append((kind, f'{m["file"]}: {n} rows, manifest {m["rows"]}'))
        if f['arrived'] - m['hour'] > deadline:
            findings.append(('late', f'{m["file"]}: arrived {f["arrived"]:%d %H:%M}, '
                                     f'{(f["arrived"] - m["hour"] - timedelta(hours=1)).seconds // 3600} h after due'))
    known = {m['file'] for m in manifest}
    for h, names in by_hash.items():
        if len(names) > 1:
            findings.append(('duplicate file', ' = '.join(sorted(names))))
    for f in landed:
        if f['file'] not in known and len(by_hash[sha(f['text'])]) == 1:
            findings.append(('unexpected', f['file']))
    return findings


def ingest(landed, registry=None):
    """Idempotent ingest: skip files whose content hash was already processed."""
    registry = set() if registry is None else registry
    rows, skipped = [], []
    for f in sorted(landed, key=lambda f: f['arrived']):
        h = sha(f['text'])
        if h in registry:
            skipped.append(f['file'])
            continue
        registry.add(h)
        rows.extend(parse(f['text']))
    return rows, skipped, registry


def record_checks(rows):
    """Classify duplicates: exact copies, versions of the same key, and look-alikes that are not duplicates."""
    exact = Counter(tuple(r.values()) for r in rows)
    exact_extra = sum(c - 1 for c in exact.values() if c > 1)
    by_key = defaultdict(set)
    for r in rows:
        by_key[r['txn_id']].add((r['version'], r['amount']))
    versions = sum(1 for v in by_key.values() if len({ver for ver, _ in v}) > 1)
    conflicts = sum(1 for v in by_key.values() if len({a for ver, a in v if ver == max(x for x, _ in v)}) > 1)
    lookalike = Counter((r['booked'], r['merchant'], r['amount']) for r in rows if r['version'] == 1)
    distinct_ids = defaultdict(set)
    for r in rows:
        distinct_ids[(r['booked'], r['merchant'], r['amount'])].add(r['txn_id'])
    lookalikes = sum(1 for k, ids in distinct_ids.items() if len(ids) > 1)
    return {'rows': len(rows), 'exact_extra': exact_extra, 'keys': len(by_key), 'keys_with_versions': versions,
            'version_conflicts': conflicts, 'lookalike_groups': lookalikes}


def dedupe(rows):
    """Keep the latest version of each txn_id. Look-alikes keep their own ids, so they survive."""
    best = {}
    for r in rows:
        k = r['txn_id']
        if k not in best or r['version'] > best[k]['version']:
            best[k] = r
    return list(best.values())
