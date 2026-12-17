"""A small infrastructure-as-code engine: plan and apply a Terraform-JSON-style config against moto.

The config (main.tf.json) declares two S3 buckets, bucket versioning and a DynamoDB table for Kestrel Freight's
pipelines. The engine resolves variables and references, orders resources by dependency, refreshes what really
exists through boto3, compares it with the config, and plans create, update, replace or delete. State lives in
an S3 backend bucket, one key per workspace, guarded by a lock item in DynamoDB. Everything runs against moto's
in-memory AWS. Real Terraform HCL appears in the chapter as untested snippets.
"""
import copy
import json
import os
import re

from aws_local import REGION, clients

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND_BUCKET, LOCK_TABLE = 'kestrel-tf-state', 'kestrel-tf-locks'
FORCE_NEW = {'aws_s3_bucket': {'bucket'}, 'aws_s3_bucket_versioning': {'bucket'},
             'aws_dynamodb_table': {'name', 'hash_key'}}
REF = re.compile(r'\$\{([a-z0-9_]+)\.([a-z0-9_]+)\.([a-z0-9_]+)\}')


def load(path=os.path.join(HERE, 'main.tf.json')):
    with open(path) as f:
        return json.load(f)


def resources(cfg, env):
    """address -> (type, attrs, lifecycle, deps) with ${var.env} substituted; references kept for apply time."""
    out = {}
    for rtype, items in cfg['resource'].items():
        for name, body in items.items():
            body = json.loads(json.dumps(body).replace('${var.env}', env))
            life = body.pop('lifecycle', {})
            deps = {f'{t}.{n}' for t, n, _ in REF.findall(json.dumps(body))}
            out[f'{rtype}.{name}'] = (rtype, body, life, deps)
    return out


def order(res):
    done, out = set(), []
    while len(out) < len(res):
        ready = sorted(a for a in res if a not in done and res[a][3] <= done)
        if not ready:
            raise ValueError('dependency cycle')
        out += ready
        done.update(ready)
    return out


def resolve(attrs, state):
    text = json.dumps(attrs)
    for t, n, a in set(REF.findall(text)):
        text = text.replace('${%s.%s.%s}' % (t, n, a), state[f'{t}.{n}']['attrs'][a])
    return json.loads(text)


# ---------------- provider: read, create, update, delete through boto3 ----------------

class Provider:
    def __init__(self):
        self.s3, self.ddb = clients('s3', 'dynamodb')

    def read(self, rtype, attrs):
        try:
            if rtype == 'aws_s3_bucket':
                self.s3.head_bucket(Bucket=attrs['bucket'])
                try:
                    tags = {t['Key']: t['Value'] for t in self.s3.get_bucket_tagging(Bucket=attrs['bucket'])['TagSet']}
                except self.s3.exceptions.ClientError:
                    tags = {}
                return {'bucket': attrs['bucket'], 'tags': tags}
            if rtype == 'aws_s3_bucket_versioning':
                v = self.s3.get_bucket_versioning(Bucket=attrs['bucket'])
                return {'bucket': attrs['bucket'], 'status': v.get('Status', 'Disabled')}
            if rtype == 'aws_dynamodb_table':
                t = self.ddb.describe_table(TableName=attrs['name'])['Table']
                tags = {x['Key']: x['Value'] for x in self.ddb.list_tags_of_resource(ResourceArn=t['TableArn'])['Tags']}
                return {'name': t['TableName'], 'hash_key': t['KeySchema'][0]['AttributeName'], 'tags': tags}
        except Exception:
            return None

    def create(self, rtype, a):
        if rtype == 'aws_s3_bucket':
            self.s3.create_bucket(Bucket=a['bucket'], CreateBucketConfiguration={'LocationConstraint': REGION})
            self.s3.put_bucket_tagging(Bucket=a['bucket'], Tagging={'TagSet': [{'Key': k, 'Value': v} for k, v in a['tags'].items()]})
        elif rtype == 'aws_s3_bucket_versioning':
            self.update(rtype, a)
        elif rtype == 'aws_dynamodb_table':
            self.ddb.create_table(TableName=a['name'], BillingMode='PAY_PER_REQUEST',
                                  KeySchema=[{'AttributeName': a['hash_key'], 'KeyType': 'HASH'}],
                                  AttributeDefinitions=[{'AttributeName': a['hash_key'], 'AttributeType': 'S'}],
                                  Tags=[{'Key': k, 'Value': v} for k, v in a['tags'].items()])

    def update(self, rtype, a):
        if rtype == 'aws_s3_bucket':
            self.s3.put_bucket_tagging(Bucket=a['bucket'], Tagging={'TagSet': [{'Key': k, 'Value': v} for k, v in a['tags'].items()]})
        elif rtype == 'aws_s3_bucket_versioning':
            self.s3.put_bucket_versioning(Bucket=a['bucket'], VersioningConfiguration={'Status': a['status']})
        elif rtype == 'aws_dynamodb_table':
            arn = self.ddb.describe_table(TableName=a['name'])['Table']['TableArn']
            self.ddb.tag_resource(ResourceArn=arn, Tags=[{'Key': k, 'Value': v} for k, v in a['tags'].items()])

    def delete(self, rtype, a):
        if rtype == 'aws_s3_bucket':
            self.s3.delete_bucket(Bucket=a['bucket'])
        elif rtype == 'aws_s3_bucket_versioning':
            self.s3.put_bucket_versioning(Bucket=a['bucket'], VersioningConfiguration={'Status': 'Suspended'})
        elif rtype == 'aws_dynamodb_table':
            self.ddb.delete_table(TableName=a['name'])


# ---------------- backend: state in S3, lock in DynamoDB ----------------

class Backend:
    def __init__(self):
        self.s3, self.ddb = clients('s3', 'dynamodb')
        try:
            self.s3.create_bucket(Bucket=BACKEND_BUCKET, CreateBucketConfiguration={'LocationConstraint': REGION})
            self.s3.put_bucket_versioning(Bucket=BACKEND_BUCKET, VersioningConfiguration={'Status': 'Enabled'})
            self.ddb.create_table(TableName=LOCK_TABLE, BillingMode='PAY_PER_REQUEST',
                                  KeySchema=[{'AttributeName': 'LockID', 'KeyType': 'HASH'}],
                                  AttributeDefinitions=[{'AttributeName': 'LockID', 'AttributeType': 'S'}])
        except self.s3.exceptions.BucketAlreadyOwnedByYou:
            pass

    def key(self, ws):
        return f'env:/{ws}/pipelines/terraform.tfstate'

    def read(self, ws):
        try:
            return json.loads(self.s3.get_object(Bucket=BACKEND_BUCKET, Key=self.key(ws))['Body'].read())
        except self.s3.exceptions.NoSuchKey:
            return {'serial': 0, 'resources': {}}

    def write(self, ws, state):
        state['serial'] += 1
        self.s3.put_object(Bucket=BACKEND_BUCKET, Key=self.key(ws), Body=json.dumps(state, sort_keys=True).encode())

    def versions(self, ws):
        return len(self.s3.list_object_versions(Bucket=BACKEND_BUCKET, Prefix=self.key(ws)).get('Versions', []))

    def lock(self, ws, who):
        try:
            self.ddb.put_item(TableName=LOCK_TABLE, Item={'LockID': {'S': self.key(ws)}, 'Who': {'S': who}},
                              ConditionExpression='attribute_not_exists(LockID)')
            return True, None
        except self.ddb.exceptions.ConditionalCheckFailedException:
            item = self.ddb.get_item(TableName=LOCK_TABLE, Key={'LockID': {'S': self.key(ws)}})['Item']
            return False, item['Who']['S']

    def unlock(self, ws):
        self.ddb.delete_item(TableName=LOCK_TABLE, Key={'LockID': {'S': self.key(ws)}})


# ---------------- plan and apply ----------------

def diff(old, new):
    if isinstance(old, dict) and isinstance(new, dict):
        parts = [f'+{k}={v}' for k, v in new.items() if old.get(k) != v] + [f'-{k}' for k in old if k not in new]
        return ' '.join(parts)
    return f'{old} -> {new}'


def plan(cfg, env, state, provider):
    """List of (action, address, detail). Refresh compares config with what really exists, so drift shows up."""
    res = resources(cfg, env)
    steps = []
    for addr in order(res):
        rtype, attrs, life, deps = res[addr]
        if addr not in state['resources']:
            steps.append(('create', addr, ''))
            continue
        want = resolve(attrs, state['resources'])
        real = provider.read(rtype, state['resources'][addr]['attrs'])
        if real is None:
            steps.append(('create', addr, 'in state but missing in AWS'))
            continue
        changed = sorted(k for k in want if want[k] != real.get(k))
        if not changed:
            continue
        old = state['resources'][addr]['attrs']
        if any(k in FORCE_NEW[rtype] for k in changed):
            if life.get('prevent_destroy'):
                steps.append(('error', addr, f'replace needed ({", ".join(changed)}) but prevent_destroy is set'))
            else:
                steps.append(('replace', addr, ', '.join(f'{k}: {diff(real.get(k), want[k])}' for k in changed)))
        else:
            drift = any(real.get(k) != old.get(k) for k in changed)
            steps.append(('update', addr, ', '.join(f'{k}: {diff(real.get(k), want[k])}' for k in changed)
                          + ('  (drift: changed outside IaC)' if drift else '')))
    for addr in sorted(set(state['resources']) - set(res), reverse=True):
        steps.append(('delete', addr, ''))
    return steps


def apply(cfg, env, backend, provider, who, ws=None):
    ws = ws or env
    ok, holder = backend.lock(ws, who)
    if not ok:
        return None, f'state locked by {holder}'
    try:
        state = backend.read(ws)
        steps = plan(cfg, env, state, provider)
        if any(a == 'error' for a, _, _ in steps):
            return steps, 'refused: plan has errors'
        res = resources(cfg, env)
        for action, addr, _ in steps:
            if action == 'delete':
                provider.delete(state['resources'][addr]['type'], state['resources'][addr]['attrs'])
                del state['resources'][addr]
                continue
            rtype, attrs, _, _ = res[addr]
            want = resolve(attrs, state['resources'])
            if action == 'replace':
                provider.delete(rtype, state['resources'][addr]['attrs'])
                provider.create(rtype, want)
            elif action == 'create':
                provider.create(rtype, want)
            else:
                provider.update(rtype, want)
            state['resources'][addr] = {'type': rtype, 'attrs': want}
        if steps:
            backend.write(ws, state)
        return steps, f'applied {len(steps)} change(s); state serial {state["serial"]}'
    finally:
        backend.unlock(ws)


def changed(cfg, edit):
    c = copy.deepcopy(cfg)
    edit(c)
    return c
