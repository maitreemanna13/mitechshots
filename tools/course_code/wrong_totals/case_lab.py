"""Lab: investigate a green run with wrong totals, then rerun with controls."""
import case as C


def main():
    files, manifest = C.generate()
    gl = C.gl_totals(files)
    landed, fx = C.landing(files, '02:00')
    v1 = C.run_v1(landed, fx)
    print(f'02:00 run v1: {v1["status"]}, {v1["rows"]:,} rows, FX date {v1["fx_date"]}, report {v1["gbp"]:,.2f} GBP')
    print(f'General ledger for {C.DAY}: {sum(m["rows"] for m in manifest):,} transactions, {C.gl_gbp(gl):,.2f} GBP')
    print(f'Difference: {v1["gbp"] - C.gl_gbp(gl):+,.2f} GBP')

    print('\n1. Reconcile by currency (native amounts, so FX cannot hide anything)')
    for c in ('GBP', 'EUR', 'USD'):
        print(f'   {c}: report {v1["native"][c]:>12,.2f}  GL {gl[c]:>12,.2f}  diff {v1["native"][c] - gl[c]:>+10,.2f}')

    print('\n2. Localise: files against the manifest, and the FX date used')
    names = {m['file'] for m in manifest}
    print(f'   missing: {[m["file"] for m in manifest if m["file"] not in landed]}')
    print(f'   not in manifest: {[k for k in landed if k not in names]} '
          f'(same hash as cards_20261216_09.csv: {C.sha(landed["cards_20261216_09_resend.csv"]) == C.sha(files["cards_20261216_09.csv"])})')
    print(f'   FX: job used {v1["fx_date"]} because the {C.DAY} file arrived at 02:10, and the job fell back without saying so')

    print('\n3. Attribute the whole difference')
    target, got, parts = C.attribute(files, landed, fx)
    for cause, amount in parts:
        print(f'   {cause:<34} {amount:>+11,.2f} GBP')
    print(f'   {"total":<34} {sum(a for _, a in parts):>+11,.2f} GBP  (= report - GL: {sum(a for _, a in parts) == got - target})')

    print('\n4. Rerun with controls')
    for at in ('02:00', '03:00'):
        landed, fx = C.landing(files, at)
        v2 = C.run_v2(landed, fx, manifest, gl)
        print(f'   {at}: {v2["status"]}  skipped {v2["skipped"]}')
        for r in v2['reasons']:
            print(f'      {r}')
        if v2['gbp'] is not None and v2['status'] == 'PUBLISHED':
            print(f'      {v2["rows"]:,} rows, {v2["gbp"]:,.2f} GBP, GL {C.gl_gbp(gl):,.2f} GBP, '
                  f'difference {v2["gbp"] - C.gl_gbp(gl):+,.2f} (tolerance {C.TOLERANCE_GBP})')


if __name__ == '__main__':
    main()
