"""Models of the container behaviour that matters for data workloads.

Part 1 models Docker's build cache: each layer's key is a hash of its parent's key, its instruction and the
files it copies, so one changed file rebuilds that layer and every layer after it. Part 2 models a Kubernetes
scheduler and kubelet for Kestrel Freight's nightly batch: pods are placed by their resource requests, are
OOM-killed when memory use passes their limit, are throttled when CPU use passes their limit, and are evicted
in QoS order (BestEffort, then Burstable, then Guaranteed) when a node runs short of memory. A simple cluster
autoscaler adds nodes for pending pods. These are teaching models; real manifests appear as untested snippets.
"""
import hashlib
import math

# ---------------- Part 1: image layer cache ----------------

STEP_SECONDS = {'FROM': 0, 'RUN apt-get': 40, 'RUN pip install': 95, 'COPY': 1, 'RUN python -m compileall': 4}


def cost(instr):
    for k, v in STEP_SECONDS.items():
        if instr.startswith(k):
            return v
    return 1


def build(dockerfile, files, cache):
    """Return (rebuilt layers, seconds). Cache maps layer key -> True and is updated in place."""
    key, rebuilt, seconds = 'root', [], 0
    for instr in dockerfile:
        h = hashlib.sha256((key + instr).encode())
        if instr.startswith('COPY'):
            src = instr.split()[1]
            for name in sorted(files):
                if src == '.' or name == src or name.startswith(src.rstrip('/') + '/'):
                    h.update(name.encode() + files[name].encode())
        key = h.hexdigest()
        if key not in cache:
            cache[key] = True
            rebuilt.append(instr)
            seconds += cost(instr)
    return rebuilt, seconds


BAD = ['FROM python:3.12-slim', 'COPY . /app', 'RUN pip install -r /app/requirements.txt',
       'RUN python -m compileall /app/src']
GOOD = ['FROM python:3.12-slim', 'COPY requirements.txt /app/', 'RUN pip install -r /app/requirements.txt',
        'COPY src /app/src', 'RUN python -m compileall /app/src']


def commits():
    files = {'requirements.txt': 'pyspark==3.5.3\nboto3==1.35.0\n', 'src/load.py': 'v1', 'src/transform.py': 'v1'}
    out = [dict(files)]
    for i in range(2, 6):
        files = dict(files)
        files['src/transform.py'] = f'v{i}'
        if i == 4:
            files['requirements.txt'] += 'pyarrow==17.0.0\n'
        out.append(files)
    return out


# ---------------- Part 2: scheduling, limits, QoS ----------------

def qos(pod):
    req, lim = pod.get('requests', {}), pod.get('limits', {})
    if not req and not lim:
        return 'BestEffort'
    if lim and req == lim and set(lim) == {'cpu', 'memory'}:
        return 'Guaranteed'
    return 'Burstable'


def schedule(pods, nodes):
    """First-fit decreasing by memory request. Returns {pod: node or None}."""
    free = {n['name']: {'cpu': n['cpu'], 'memory': n['memory']} for n in nodes}
    placed = {}
    for p in sorted(pods, key=lambda p: -p.get('requests', {}).get('memory', 0)):
        r = p.get('requests', {})
        for n in free:
            if free[n]['cpu'] >= r.get('cpu', 0) and free[n]['memory'] >= r.get('memory', 0):
                free[n]['cpu'] -= r.get('cpu', 0)
                free[n]['memory'] -= r.get('memory', 0)
                placed[p['name']] = n
                break
        else:
            placed[p['name']] = None
    return placed, free


def run(pod):
    """Outcome of running a pod given its actual usage."""
    lim, use = pod.get('limits', {}), pod['usage']
    if 'memory' in lim and use['memory'] > lim['memory']:
        return 'OOMKilled', pod['work_min']
    minutes = pod['work_min']
    if 'cpu' in lim and use['cpu'] > lim['cpu']:
        minutes = pod['work_min'] * use['cpu'] / lim['cpu']        # throttled: same CPU work, less CPU per second
        return f'throttled ({minutes:.0f} min instead of {pod["work_min"]})', minutes
    return 'Completed', minutes


def evict(pods_on_node, node_memory):
    """When actual memory use exceeds the node, evict BestEffort first, then Burstable using most over request."""
    order = {'BestEffort': 0, 'Burstable': 1, 'Guaranteed': 2}
    running = list(pods_on_node)
    evicted = []
    while sum(p['usage']['memory'] for p in running) > node_memory:
        victim = min(running, key=lambda p: (order[qos(p)],
                                             -(p['usage']['memory'] - p.get('requests', {}).get('memory', 0))))
        running.remove(victim)
        evicted.append(victim['name'])
    return evicted


def autoscale(pods, nodes, node_shape, max_nodes):
    added = 0
    while True:
        placed, _ = schedule(pods, nodes)
        pending = [p for p, n in placed.items() if n is None]
        if not pending or len(nodes) >= max_nodes:
            return placed, added, pending
        nodes.append(dict(node_shape, name=f'node-{len(nodes) + 1}'))
        added += 1
