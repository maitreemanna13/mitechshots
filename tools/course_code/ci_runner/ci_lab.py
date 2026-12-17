"""Lab: run one workflow against five events and watch what runs, fails, waits and deploys."""
import ci as C

BUG = C.PROJECT['src/transform.py'].replace('max(cost, min_charge)', 'cost')


def show(title, wf, event, **kw):
    ok, reason, results, envs = C.run(wf, event, **kw)
    print(f'\n{title}')
    print(f'   {event["type"]} {event["ref"]}  changed {event["changed"]}')
    if not ok:
        print(f'   workflow not run: {reason}')
        return envs
    for job, status, note in results:
        print(f'   {job:<26} {status:<8} {note[:70]}')
    return envs


def main():
    wf = C.load_workflow()
    print(f'Workflow {wf["name"]}: jobs in order {C.order(wf["jobs"])}')
    envs = {}
    show('1. Pull request that only changes docs', wf,
         {'type': 'pull_request', 'ref': 'refs/heads/docs-update', 'changed': ['docs/README.md']})
    show('2. Pull request with a bug: minimum charge removed', wf,
         {'type': 'pull_request', 'ref': 'refs/heads/feature/rates', 'changed': ['src/transform.py']},
         changes={'src/transform.py': BUG})
    show('3. Pull request, fixed', wf,
         {'type': 'pull_request', 'ref': 'refs/heads/feature/rates', 'changed': ['src/transform.py']})
    envs = show('4. Merge to main', wf,
                {'type': 'push', 'ref': 'refs/heads/main', 'changed': ['src/transform.py']}, environments=envs)
    envs = show('5. Tag v2.3.0, before approval', wf,
                {'type': 'push', 'ref': 'refs/tags/v2.3.0', 'changed': []}, environments=envs)
    envs = show('6. Tag v2.3.0, approved', wf,
                {'type': 'push', 'ref': 'refs/tags/v2.3.0', 'changed': []}, approvals=('production',), environments=envs)
    print(f'\nDeployed artefacts: {envs}')
    print(f'Same artefact in dev and production: {envs.get("dev") == envs.get("production")}')


if __name__ == '__main__':
    main()
