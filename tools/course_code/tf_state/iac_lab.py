"""Lab: plan, apply, drift, replace, prevent_destroy, locking and workspaces against moto."""
from aws_local import clients, mock_aws

import iac as I


def show(steps):
    if not steps:
        print('   No changes. Infrastructure matches the configuration.')
    for action, addr, detail in steps or []:
        print(f'   {action:<8} {addr:<36} {detail}')


def main():
    with mock_aws():
        cfg = I.load()
        backend, provider = I.Backend(), I.Provider()
        print('Resources in dependency order:', I.order(I.resources(cfg, 'dev')))

        print('\n1. First plan and apply for dev')
        show(I.plan(cfg, 'dev', backend.read('dev'), provider))
        print('  ', I.apply(cfg, 'dev', backend, provider, 'ci-run-40')[1])

        print('\n2. Plan again (idempotent)')
        show(I.plan(cfg, 'dev', backend.read('dev'), provider))

        print('\n3. Someone suspends versioning in the console')
        s3, = clients('s3')
        s3.put_bucket_versioning(Bucket='kestrel-dev-raw', VersioningConfiguration={'Status': 'Suspended'})
        show(I.plan(cfg, 'dev', backend.read('dev'), provider))
        print('  ', I.apply(cfg, 'dev', backend, provider, 'ci-run-41')[1])

        print('\n4. Code changes: add a cost-centre tag, and change the table key')
        cfg2 = I.changed(cfg, lambda c: c['resource']['aws_s3_bucket']['raw']['tags'].update({'cost_centre': 'ops-analytics'}))
        cfg3 = I.changed(cfg2, lambda c: c['resource']['aws_dynamodb_table']['watermarks'].update({'hash_key': 'source_id'}))
        show(I.plan(cfg3, 'dev', backend.read('dev'), provider))
        steps, msg = I.apply(cfg3, 'dev', backend, provider, 'ci-run-42')
        print('  ', msg)
        cfg4 = I.changed(cfg3, lambda c: c['resource']['aws_dynamodb_table']['watermarks'].pop('lifecycle'))
        print('   after removing prevent_destroy in a reviewed change:')
        show(I.plan(cfg4, 'dev', backend.read('dev'), provider))
        print('  ', I.apply(cfg2, 'dev', backend, provider, 'ci-run-43')[1], '(tag change only, key change dropped)')

        print('\n5. Two applies at once')
        backend.lock('dev', 'ci-run-44')
        print('   laptop apply:', I.apply(cfg2, 'dev', backend, provider, 'laptop')[1])
        backend.unlock('dev')

        print('\n6. Workspace prod: same code, separate state')
        show(I.plan(cfg2, 'prod', backend.read('prod'), provider))
        print('  ', I.apply(cfg2, 'prod', backend, provider, 'ci-run-45')[1])
        print(f'   state versions kept in S3: dev {backend.versions("dev")}, prod {backend.versions("prod")}')
        names = sorted(b['Name'] for b in s3.list_buckets()['Buckets'])
        print(f'   buckets: {names}')


if __name__ == '__main__':
    main()
