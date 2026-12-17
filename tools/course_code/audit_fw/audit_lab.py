"""Lab: answer an auditor's questions from a tamper-evident audit log."""
import copy

import audit as A


def main():
    log = A.simulate()
    ev = log.events
    print(f'Audit log: {len(ev)} events from {len(A.runs(ev))} runs over 30 days; chain breaks: {A.verify(ev)}')

    print('\n1. Auditor: "Prove the 16 December regulatory figure."')
    p = A.provenance(ev, 'reg_report-20261216')
    print(f'   status {p["status"]}, operator {p["operator"]}, approved by {p["approved_by"]}')
    print(f'   output {p["output"][0]} version {p["output"][1]}')
    for ds, ver in p['inputs']:
        up = next(e['run_id'] for e in ev if e['type'] == 'output' and e['version'] == ver)
        print(f'   input  {ds:<16} version {ver}  <- produced by run {up}')
    print(f'   checks ' + ', '.join(f'{c} {r}' for c, r in p['checks'].items()))

    print('\n2. Control findings over 30 days')
    for who, msg in A.control_findings(ev):
        print(f'   {who:<26} {msg}')
    held = [r for r, e in A.runs(ev).items() if A.provenance(ev, r)['status'] == 'HELD']
    print(f'   held runs (correctly not published): {held}')

    print('\n3. Someone edits a failed check to PASS after the fact')
    edited = copy.deepcopy(ev)
    target = next(e for e in edited if e['type'] == 'check' and e['result'] == 'FAIL' and e['run_id'].startswith('reg_report-20261208'))
    target['result'] = 'PASS'
    print(f'   edited event seq {target["seq"]} ({target["run_id"]} {target["check"]}); chain breaks at: {A.verify(edited)}')
    target['hash'] = A.digest(target)
    print(f'   edited and re-hashed that event too; chain breaks at: {A.verify(edited)} (the next event\'s prev link)')
    anchor = ev[-1]['hash'][:16]
    print(f'   daily anchor: publish the last hash ({anchor}...) outside the log, so re-hashing everything is caught too')


if __name__ == '__main__':
    main()
