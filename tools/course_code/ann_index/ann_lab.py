"""Lab: build IVF and HNSW indexes from scratch and measure recall against cost, memory, inserts and deletes."""
import numpy as np

import ann as A

x, q = A.dataset()
truth, exact_cost = A.exact(x, q)
print(f'1. Data: {len(x):,} unit vectors of {x.shape[1]} dimensions in 40 topic clusters, {len(q)} queries, k = 10')
print(f'   exact search: recall 1.000, {exact_cost:,} distance computations per query (the cost grows with n)')

print('\n2. IVF: k-means into 48 lists, scan only the nprobe closest lists')
ivf = A.IVF(nlist=48).build(x)
sizes = ivf.list_sizes()
print(f'   build cost {ivf.build_cost:,} distances; list sizes min {min(sizes)}, max {max(sizes)}, mean {np.mean(sizes):.0f}')
print(f"   {'nprobe':>7} {'recall@10':>10} {'distances':>10}")
for nprobe in (1, 2, 4, 8, 16):
    r, c = A.evaluate(ivf, x, q, truth, nprobe=nprobe)
    print(f'   {nprobe:>7} {r:>10.3f} {c:>10.0f}')

print('\n3. HNSW: layered proximity graph, m = 8 links per node (16 on layer 0), ef_construction = 40')
graphs = {}
for name, heur in (('simple (m closest)', False), ('heuristic (diverse)', True)):
    h = A.HNSW(m=8, ef_construction=40, heuristic=heur).build(x)
    graphs[name] = h
    print(f'   {name}: build cost {h.build_cost:,} distances, layers {h.layer_sizes()}, {h.edges():,} links')
print(f"   {'ef':>5} {'simple recall':>14} {'dist':>6} {'heuristic recall':>17} {'dist':>6}")
for ef in (10, 20, 40, 80):
    row = [A.evaluate(g, x, q, truth, ef=ef) for g in graphs.values()]
    print(f'   {ef:>5} {row[0][0]:>14.3f} {row[0][1]:>6.0f} {row[1][0]:>17.3f} {row[1][1]:>6.0f}')
print('   linking only the closest neighbours traps the search inside a cluster; the diversity rule keeps bridges')

hnsw = graphs['heuristic (diverse)']
print('\n4. Memory (vectors in float32, ids as 4-byte integers)')
for name, ix in (('IVF', ivf), ('HNSW', hnsw)):
    vec, extra = A.memory(ix, x)
    print(f'   {name:<5} vectors {vec:,} bytes + index {extra:,} bytes ({extra / vec:.0%} on top)')

print('\n5. Inserts after build: IVF centroids do not move when new topics arrive')
xs, qs, lab, qlab = A.dataset(seed=11, labels=True)
old, new = np.where(lab < 28)[0], np.where(lab >= 28)[0]                     # 12 topics appear only later
stale = A.IVF(nlist=48).build(xs[old])
stale.lists = [old[l] for l in stale.lists]
stale.add(xs, new)
fresh = A.IVF(nlist=48).build(xs)
t2, _ = A.exact(xs, qs)
newq = qlab >= 28
for name, ix in (('trained before new topics', stale), ('retrained on all', fresh)):
    s = ix.list_sizes()
    found = [ix.search(v, 10, nprobe=2)[0] for v in qs]
    r_new = A.recall([f for f, m in zip(found, newq) if m], t2[newq])
    _, c = A.evaluate(ix, xs, qs, t2, nprobe=2)
    print(f'   {name:<26} max list {max(s):>4}, recall@10 on new-topic queries {r_new:.3f}, {c:.0f} distances at nprobe 2')
print('   watch list sizes and recall on fresh data; retrain centroids when the data drifts')

print('\n6. Deletes: IVF removes ids, HNSW keeps tombstones')
gone = np.arange(0, len(x), 5)                                              # delete 20%
live = np.setdiff1d(np.arange(len(x)), gone)
sims = q @ x[live].T
truth_live = live[np.argsort(-sims, axis=1)[:, :10]]
ivf.delete(gone)
hnsw.delete(gone)
r, c = A.evaluate(ivf, x, q, truth_live, nprobe=2)
print(f'   IVF  nprobe 2: recall {r:.3f}, {c:.0f} distances (fewer, the lists shrank)')
for ef in (10, 20):
    found = [hnsw.search(v, 10, ef=ef)[0] for v in q]
    short = sum(len(f) < 10 for f in found)
    print(f'   HNSW ef {ef:>2}: recall {A.recall(found, truth_live):.3f}, {short} of {len(q)} queries returned fewer than 10 live results')
print(f'   tombstones still cost memory and traversal: rebuild or compact when they pass a threshold such as 20%')
