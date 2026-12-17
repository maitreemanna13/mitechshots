"""Lab: three days of an hourly feed. Find missing and duplicate files, then duplicate records."""
from decimal import Decimal

import files as F


def main():
    manifest, landed = F.generate()
    print(f'Manifest: {len(manifest)} files, {sum(m["rows"] for m in manifest):,} rows.  Landed: {len(landed)} files')

    print('\n1. File checks against the manifest and schedule')
    for kind, msg in F.file_checks(manifest, landed):
        print(f'   {kind:<15} {msg}')

    print('\n2. Naive ingest (load every landed file)')
    naive = [r for f in landed for r in F.parse(f['text'])]
    print(f'   rows {len(naive):,}  ' + '  '.join(f'{k} {v}' for k, v in F.record_checks(naive).items() if k != 'rows'))

    print('\n3. Idempotent ingest (skip content already processed)')
    rows, skipped, reg = F.ingest(landed)
    print(f'   skipped: {skipped}')
    again, skipped2, _ = F.ingest(landed, reg)
    print(f'   re-run with same registry: {len(again)} rows loaded, {len(skipped2)} files skipped')
    rc = F.record_checks(rows)
    print(f'   rows {len(rows):,}  ' + '  '.join(f'{k} {v}' for k, v in rc.items() if k != 'rows'))

    print('\n4. Record de-duplication (latest version per txn_id)')
    clean = F.dedupe(rows)
    total = lambda rs: sum(Decimal(r['amount']) for r in rs)
    print(f'   {len(rows):,} -> {len(clean):,} rows; total {total(rows):,.2f} -> {total(clean):,.2f}')
    print(f'   look-alike groups kept: {F.record_checks(clean)["lookalike_groups"]} (different txn_id: real payments, not duplicates)')
    names = {f['file'] for f in landed}
    gone = [m for m in manifest if m['file'] not in names]
    short = sum(m['rows'] - len(f['text'].splitlines()) for m in manifest for f in landed
                if f['file'] == m['file'] and len(f['text'].splitlines()) < m['rows'])
    lost = ', '.join(f"{m['hour']:%d %b %H:00} file ({m['rows']} rows)" for m in gone)
    print(f'   still missing: {lost} and {short} truncated rows -> ask the producer to re-send')

if __name__ == '__main__':
    main()
