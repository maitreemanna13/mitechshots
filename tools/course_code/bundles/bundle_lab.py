"""Lab: one bundle, three targets: resolve, check, deploy, redeploy and destroy."""
import copy

import bundle as B


def summary(r):
    job = r['resources']['jobs']['shipments_daily']
    cluster = job['job_clusters'][0]['new_cluster']
    return (f'name "{job["name"]}", schedule {job["schedule"]["pause_status"]}, catalog '
            f'{job["tasks"][0]["parameters"][1]}, workers {cluster["num_workers"]}, '
            f'alerts {job["email_notifications"]["on_failure"][0]}')


def main():
    cfg = B.load()
    print(f'Bundle {cfg["bundle"]["name"]}: targets {list(cfg["targets"])}')

    print('\n1. Resolved per target')
    resolved = {t: B.resolve(cfg, t) for t in cfg['targets']}
    for t, r in resolved.items():
        print(f'   {t:<8} {summary(r)}')
        print(f'            root {r["workspace"]["root_path"]}; run as {(r["run_as"] or {}).get("service_principal_name", "deploying user")}')

    print('\n2. Policy checks before deploy')
    for t, r in resolved.items():
        print(f'   {t:<8} {B.policy(r) or "pass"}')
    bad = copy.deepcopy(cfg)
    bad['targets']['prod']['variables']['catalog'] = 'kestrel_staging'
    del bad['targets']['prod']['run_as']
    print(f'   prod with a copied staging catalog and no run_as: {B.policy(B.resolve(bad, "prod"))}')

    print('\n3. Deploy, then deploy again')
    spaces = {t: B.Workspace(r['workspace']['host']) for t, r in resolved.items()}
    for t in ('dev', 'staging', 'prod'):
        print(f'   {t:<8} first: {spaces[t].deploy(resolved[t])}')
    print(f'   prod     again: {spaces["prod"].deploy(resolved["prod"])}')
    cfg2 = copy.deepcopy(cfg)
    cfg2['targets']['prod']['variables']['workers'] = 8
    print(f'   prod     workers 6 -> 8: {spaces["prod"].deploy(B.resolve(cfg2, "prod"))}')

    print('\n4. Two developers share the dev workspace')
    other = B.resolve(cfg, 'dev', user='tom.reyes@kestrel.example')
    print(f'   tom: {spaces["dev"].deploy(other)}')
    print(f'   jobs in dev: {sorted(j["name"] for j in spaces["dev"].jobs.values())}')
    print(f'   maya destroys her copy: {spaces["dev"].destroy(resolved["dev"]["workspace"]["root_path"])}; '
          f'left: {sorted(j["name"] for j in spaces["dev"].jobs.values())}')


if __name__ == '__main__':
    main()
