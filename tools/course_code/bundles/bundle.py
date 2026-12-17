"""A local model of deploying a Databricks Asset Bundle to several targets.

It reads databricks.yml, merges a target's overrides, substitutes ${var.*}, ${bundle.*} and
${workspace.current_user.*}, applies development-mode behaviour (a [dev <user>] name prefix and paused
schedules), runs Kestrel Freight's own pre-deployment policy checks, and deploys to an in-memory workspace that
tracks resource ids, so a second deploy updates rather than duplicates. The real Databricks CLI commands
(bundle validate, deploy, run, destroy) appear in the chapter as untested snippets.
"""
import copy
import json
import os
import re

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = re.compile(r'\$\{([a-z_]+)\.([a-z_.]+)\}')


def load(path=os.path.join(HERE, 'databricks.yml')):
    with open(path) as f:
        return yaml.safe_load(f)


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = merge(out.get(k, {}), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def resolve(cfg, target, user='maya.okoro@kestrel.example'):
    t = cfg['targets'][target]
    values = {k: v['default'] for k, v in cfg['variables'].items()}
    values.update(t.get('variables', {}))
    short = user.split('@')[0].replace('.', '_')
    ctx = {'var': values, 'bundle': {'name': cfg['bundle']['name'], 'target': target},
           'workspace': {'current_user': {'userName': user, 'short_name': short}}}
    res = copy.deepcopy(cfg['resources'])
    res = merge(res, t.get('resources'))

    def sub(text):
        def rep(m):
            v = ctx[m.group(1)]
            for part in m.group(2).split('.'):
                v = v[part]
            return str(v)
        return VAR.sub(rep, text)

    res = json.loads(sub(json.dumps(res)))
    ws = {k: sub(v) for k, v in t.get('workspace', {}).items()}
    ws.setdefault('root_path', f'/Workspace/Users/{user}/.bundle/{cfg["bundle"]["name"]}/{target}')
    mode = t.get('mode')
    if mode == 'development':
        for job in res.get('jobs', {}).values():
            job['name'] = f'[dev {short}] {job["name"]}'
            if 'schedule' in job:
                job['schedule']['pause_status'] = 'PAUSED'
    for job in res.get('jobs', {}).values():
        for jc in job.get('job_clusters', []):
            jc['new_cluster']['num_workers'] = int(jc['new_cluster']['num_workers'])
    return {'target': target, 'mode': mode, 'workspace': ws, 'run_as': t.get('run_as'), 'resources': res}


def policy(resolved):
    """Kestrel Freight's pre-deployment checks (an organisation policy, not the CLI's built-in validation)."""
    errors = []
    tgt, ws = resolved['target'], resolved['workspace']
    if resolved['mode'] != 'development':
        if not resolved['run_as']:
            errors.append('shared targets must run as a service principal')
        if '/Users/' in ws['root_path']:
            errors.append('shared targets must deploy to a shared root_path, not a personal folder')
    for key, job in resolved['resources'].get('jobs', {}).items():
        cat = [p for t in job['tasks'] for p in t.get('parameters', [])]
        if tgt == 'prod' and any(c.startswith('kestrel_') and c != 'kestrel_prod' for c in cat):
            errors.append(f'{key}: prod job reads a non-prod catalog')
        if tgt != 'prod' and 'kestrel_prod' in cat:
            errors.append(f'{key}: non-prod job reads the prod catalog')
        if resolved['mode'] == 'production' and job.get('schedule', {}).get('pause_status') == 'PAUSED':
            errors.append(f'{key}: production schedule is paused')
        if not job.get('email_notifications', {}).get('on_failure'):
            errors.append(f'{key}: no failure notification')
    return errors


class Workspace:
    """An in-memory workspace: jobs by id, plus bundle state mapping resource keys to ids."""
    def __init__(self, host):
        self.host, self.jobs, self.state, self.next_id = host, {}, {}, 1000

    def deploy(self, resolved):
        actions = []
        for key, job in resolved['resources'].get('jobs', {}).items():
            sid = self.state.get((resolved['workspace']['root_path'], key))
            if sid is None:
                sid = self.next_id = self.next_id + 1
                self.state[(resolved['workspace']['root_path'], key)] = sid
                self.jobs[sid] = job
                actions.append(('create', key, sid))
            elif self.jobs[sid] != job:
                self.jobs[sid] = job
                actions.append(('update', key, sid))
            else:
                actions.append(('unchanged', key, sid))
        return actions

    def destroy(self, root_path):
        gone = [(k, i) for (r, k), i in self.state.items() if r == root_path]
        for k, i in gone:
            del self.jobs[i]
            del self.state[(root_path, k)]
        return gone
