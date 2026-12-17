"""Lab: image layer caching, then scheduling, limits and QoS for a nightly batch."""
import k8s as K

GiB = 1024


def main():
    print('1. Five commits, two Dockerfiles (only src changes, except commit 4 adds a dependency)')
    for name, df in (('COPY . first', K.BAD), ('requirements first', K.GOOD)):
        cache, total = {}, 0
        line = []
        for i, files in enumerate(K.commits(), 1):
            rebuilt, secs = K.build(df, files, cache)
            if i > 1:
                total += secs
            line.append(f'c{i}:{secs:>3}s')
        print(f'   {name:<19} ' + '  '.join(line) + f'   rebuild time for c2-c5: {total} s')

    nodes = [{'name': f'node-{i}', 'cpu': 8, 'memory': 32 * GiB} for i in (1, 2)]
    pods = [
        {'name': 'spark-exec-1', 'requests': {'cpu': 4, 'memory': 14 * GiB}, 'limits': {'cpu': 4, 'memory': 14 * GiB},
         'usage': {'cpu': 4, 'memory': 12 * GiB}, 'work_min': 30},
        {'name': 'spark-exec-2', 'requests': {'cpu': 4, 'memory': 14 * GiB}, 'limits': {'cpu': 4, 'memory': 14 * GiB},
         'usage': {'cpu': 4, 'memory': 12 * GiB}, 'work_min': 30},
        {'name': 'load-shipments', 'requests': {'cpu': 1, 'memory': 4 * GiB}, 'limits': {'cpu': 1, 'memory': 6 * GiB},
         'usage': {'cpu': 2, 'memory': 5 * GiB}, 'work_min': 20},
        {'name': 'dedupe-events', 'requests': {'cpu': 1, 'memory': 2 * GiB}, 'limits': {'cpu': 2, 'memory': 3 * GiB},
         'usage': {'cpu': 1, 'memory': 5 * GiB}, 'work_min': 15},
        {'name': 'ad-hoc-notebook', 'usage': {'cpu': 1, 'memory': 9 * GiB}, 'work_min': 60},
        {'name': 'spark-exec-3', 'requests': {'cpu': 4, 'memory': 14 * GiB}, 'limits': {'cpu': 4, 'memory': 14 * GiB},
         'usage': {'cpu': 4, 'memory': 12 * GiB}, 'work_min': 30},
    ]

    pods.append({'name': 'spark-exec-4', 'requests': {'cpu': 4, 'memory': 14 * GiB}, 'limits': {'cpu': 4, 'memory': 14 * GiB},
                 'usage': {'cpu': 4, 'memory': 12 * GiB}, 'work_min': 30})

    print('\n2. Scheduling by requests on 2 nodes (8 CPU, 32 GiB each)')
    placed, free = K.schedule(pods, nodes)
    for p in pods:
        print(f'   {p["name"]:<16} {K.qos(p):<11} -> {placed[p["name"]] or "Pending (no node has room)"}')
    print('   free after placement: ' + ', '.join(f'{n} {f["cpu"]} CPU {f["memory"] // GiB} GiB' for n, f in free.items()))

    print('\n3. Cluster autoscaler adds nodes for pending pods (max 4 nodes)')
    nodes = [dict(n) for n in nodes]
    placed, added, pending = K.autoscale(pods, nodes, {'cpu': 8, 'memory': 32 * GiB}, 4)
    print(f'   nodes added: {added}; still pending: {pending}')
    for name in ('load-shipments', 'dedupe-events'):
        print(f'   {name:<16} -> {placed[name]}')

    print('\n4. Running: limits decide the outcome')
    for p in pods:
        outcome = K.run(p)[0] if p.get('limits') else 'no requests or limits: first to go under memory pressure (step 5)'
        print(f'   {p["name"]:<16} {outcome}')

    print('\n5. Memory pressure on node-1')
    on1 = [p for p in pods if placed[p['name']] == 'node-1']
    use = sum(p['usage']['memory'] for p in on1) // GiB
    print(f'   pods on node-1: {[p["name"] for p in on1]}')
    print(f'   requested {sum(p.get("requests", {}).get("memory", 0) for p in on1) // GiB} GiB, actually using {use} GiB of 32')
    print(f'   evicted: {K.evict(on1, 32 * GiB)} (BestEffort goes first; Guaranteed executors keep running)')

if __name__ == '__main__':
    main()
