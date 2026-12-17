"""Module 13 lab: choose critical data elements and rate reports by their weakest CDE."""
import cde as C


def main():
    ranked, cdes = C.select_cdes()
    print(f'1. Candidate elements scored (3 x regulatory reports + other reports + consumers/10 + materiality)')
    for e in ranked:
        print(f'   {e:<16} {C.score(e):5.1f}{"  CDE" if e in cdes else ""}')
    print(f'   {len(cdes)} of {len(C.ELEMENTS)} elements are CDEs (score >= {C.CDE_SCORE})')

    rows = C.generate()
    q = C.quality(rows)
    print(f'\n2. Quality on {len(rows):,} loan records (CDE threshold {C.THRESHOLD_CDE:.1%}, others {C.THRESHOLD_OTHER:.0%})')
    for e, v in sorted(q.items(), key=lambda kv: kv[1]):
        limit = C.THRESHOLD_CDE if e in cdes else C.THRESHOLD_OTHER
        print(f'   {e:<16} {v:7.2%}  {"CDE" if e in cdes else "   "}  {"FAIL" if v < limit else "pass"}')

    print('\n3. Reports rated by their weakest element')
    for rep, (fails, (v, e)) in C.report_status(q, cdes).items():
        reg = 'regulatory' if C.REPORTS[rep][0] else 'internal  '
        print(f'   {rep:<20} {reg}  weakest {e} {v:.2%}  ' + (f'AT RISK: {", ".join(fails)}' if fails else 'ok'))

    print('\n4. Same data, but treating every element alike at 95%')
    for rep, (fails, _) in C.report_status(q, set()).items():
        print(f'   {rep:<20} ' + (f'AT RISK: {", ".join(fails)}' if fails else 'ok'))


if __name__ == '__main__':
    main()
