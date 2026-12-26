"""Chapter: Vector indexes, HNSW and IVF (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/ann_index (numpy only).
FAISS, pgvector and OpenSearch index settings appear as untested snippets. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'vector-indexes-hnsw-ivf',
    'title': 'Vector Indexes: HNSW, IVF and the Recall versus Cost Trade-off',
    'description': 'Build IVF and HNSW indexes from scratch, measure recall against distance computations, '
                   'memory, inserts and deletes, and tune them with evidence.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-18', 'reviewed': '2026-12-18',
    'versions': 'Python 3.10, numpy 2.x. FAISS, pgvector and OpenSearch index settings shown as untested snippets.',
    'lab_minutes': 60,
    'prerequisites': ['Embedding pipelines and vector databases (this module).', 'Big-O notation and heaps.'],
    'objectives': [
        'Explain why exact nearest-neighbour search stops scaling and what approximate indexes trade away.',
        'Build an IVF index with k-means and tune nprobe against recall and cost.',
        'Build an HNSW graph and explain layers, m, ef_construction, ef and neighbour selection.',
        'Measure recall@k against exact search instead of trusting defaults or vendor benchmarks.',
        'Plan for memory, inserts, data drift and deletes in production indexes.',
    ],
    'why': '<p>Corvane Engineering\'s knowledge assistant will grow from thousands to tens of millions of chunks. Exact search compares the query with every stored vector, so its cost grows in step with the corpus. Approximate nearest-neighbour (ANN) indexes look at a small fraction of the vectors and accept that they will sometimes miss a true neighbour.</p>'
           '<p>The lab builds both index families from scratch on 3,000 clustered vectors and counts distance computations per query, a cost measure that does not depend on the machine. Exact search costs 3,000. IVF reaches recall 1.000 at nprobe 2 for 196 distances. An HNSW graph that links each node only to its closest neighbours stalls at recall 0.606 at ef 20, because searches get trapped inside one cluster; the same graph built with the diversity rule reaches 0.993 for 119 distances. HNSW pays for this with 30% extra memory for links, against 5% for IVF. New topics added to a stale IVF index drop recall on those topics to 0.727 until the centroids are retrained, and HNSW tombstones leave 91 of 100 queries short of 10 results at ef 10.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['IVF and HNSW built and tuned from first principles.', 'A recall-versus-cost measurement harness.', 'An index operations plan covering memory, drift and deletes.'],
    'concepts': {
        'simple': ul(
            '<strong>Exact (flat) search</strong>: compare the query with every vector. Always correct, cost grows with n.',
            '<strong>Approximate nearest neighbour (ANN)</strong>: look at a small, well-chosen part of the data; usually right, much cheaper.',
            '<strong>Recall@k</strong>: the share of the true k nearest neighbours that the index returned. Exact search scores 1.0.',
            '<strong>IVF (inverted file)</strong>: cluster vectors into lists with k-means; search only the lists closest to the query.',
            '<strong>HNSW</strong>: a layered graph where each vector links to nearby vectors; search walks the graph towards the query.'),
        'intermediate': '''
<p><strong>IVF in three steps.</strong> Train <code>nlist</code> centroids with k-means. Put every vector in the list of its nearest centroid. At query time, rank the centroids (nlist distances), then scan the <code>nprobe</code> closest lists. Cost is roughly nlist + nprobe &times; n / nlist. Raising nprobe raises recall and cost together; nprobe = nlist is exact search with extra steps. In the lab, nprobe 1 gives 0.946 for 135 distances, nprobe 2 gives 1.000 for 196.</p>
<p><strong>HNSW in three steps.</strong> Each vector gets a random top layer; few vectors reach high layers, all are on layer 0. Insert by searching from the entry point down to the new node's layers and linking it to up to <code>m</code> neighbours per layer (2m on layer 0). Query by walking greedily through the sparse upper layers, then a beam search of width <code>ef</code> on layer 0. Higher ef means more nodes visited, more recall and more cost.</p>
<p><strong>Measure, do not assume.</strong> Compute exact top-k for a sample of real queries, run the index, and report recall@k next to latency or distance counts. Tune one parameter at a time and pick the cheapest setting that meets your recall target.</p>''',
        'advanced': '''
<p><strong>Neighbour selection decides HNSW quality.</strong> Linking to the m closest candidates seems natural, but on clustered data all m links point into the same cluster and the graph has few bridges between clusters. Greedy search then gets stuck. The HNSW paper's heuristic keeps a candidate only if it is closer to the new node than to every neighbour already kept, which spreads links across directions. In the lab it uses fewer links (29,042 against 40,811) and lifts recall at ef 20 from 0.606 to 0.993.</p>
<p><strong>IVF list balance.</strong> k-means on real data gives uneven lists (1 to 216 vectors in the lab). A query that lands in a large list costs more; a tiny list wastes a probe. Choose nlist around the square root of n as a starting point, check the size distribution, and retrain when it skews.</p>
<p><strong>Inserts and drift.</strong> IVF assigns new vectors to existing centroids. When new topics arrive, they pile into the nearest old lists and queries on them need more probes: recall on new-topic queries falls to 0.727 at nprobe 2 until retraining restores 1.000. HNSW handles inserts natively but build cost per insert is high and insertion order affects the graph.</p>
<p><strong>Deletes.</strong> Removing an id from an IVF list is simple. Removing an HNSW node can disconnect the graph, so most implementations mark it deleted (a tombstone) and skip it in results. Tombstones still use memory and slots in the beam: with 20% deleted, ef 10 left 91 of 100 queries with fewer than 10 live results; ef 20 fixed it.</p>''',
        'architect': '''
<p><strong>Choosing an index.</strong> Under a few hundred thousand vectors, flat search on one machine is often fast enough and has perfect recall. HNSW gives the best recall per query cost in memory and handles inserts, at the price of memory for links and slow builds. IVF builds faster, uses little extra memory and combines well with compression (IVF-PQ), but needs training data that represents the corpus and periodic retraining. Disk-based graph indexes suit corpora larger than memory.</p>
<p><strong>Filters change the picture.</strong> A restrictive metadata filter (one site of three, one tenant of thousands) can starve a graph search of valid candidates. Options: partition the index by the filter key, raise ef with the filter, or fall back to exact search over the filtered subset when it is small. Test with your real filter selectivity.</p>
<p><strong>Operations.</strong> Version the index with its parameters and embedding model, rebuild in the background and switch an alias, track recall on a fixed query set after each rebuild, and compact when tombstones pass a threshold. Recall is a product requirement: agree the target (for example recall@10 of 0.95) with the application team.</p>''',
    },
    'diagrams': [
        {'id': 'ivf', 'title': 'IVF: probe the closest lists',
         'caption': 'The query is compared with every centroid, then only the vectors in the nprobe closest lists.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="iv-t iv-d" class="dg">
<title id="iv-t">IVF search</title>
<desc id="iv-d">A query is compared with 48 centroids, the two closest lists are scanned and their vectors are ranked to return the top 10.</desc>
<rect class="dg-box" x="10" y="60" width="90" height="45"/><text class="dg-txt" x="22" y="87">query</text>
<rect class="dg-box" x="130" y="60" width="140" height="45"/><text class="dg-txt" x="140" y="80">rank 48 centroids</text><text class="dg-mut" x="140" y="97">48 distances</text>
<rect class="dg-acc" x="310" y="20" width="130" height="40"/><text class="dg-txt" x="320" y="45">list 7 (scan)</text>
<rect class="dg-acc" x="310" y="70" width="130" height="40"/><text class="dg-txt" x="320" y="95">list 31 (scan)</text>
<rect class="dg-box" x="310" y="120" width="130" height="40"/><text class="dg-mut" x="320" y="145">46 lists skipped</text>
<rect class="dg-box" x="480" y="60" width="150" height="45"/><text class="dg-txt" x="490" y="80">top 10</text><text class="dg-mut" x="490" y="97">~196 distances</text>
<g class="dg-line"><line x1="100" y1="82" x2="130" y2="82"/><line x1="270" y1="82" x2="310" y2="40"/><line x1="270" y1="82" x2="310" y2="90"/><line x1="440" y1="40" x2="480" y2="82"/><line x1="440" y1="90" x2="480" y2="82"/></g></svg>'''},
        {'id': 'hnsw', 'title': 'HNSW: express lanes above, full graph below',
         'caption': 'Greedy steps through sparse upper layers find a good starting point for the beam search on layer 0.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="hn-t hn-d" class="dg">
<title id="hn-t">HNSW layers</title>
<desc id="hn-d">Layer 3 has 3 nodes, layer 2 has 50, layer 1 has 381 and layer 0 has all 3,000. Search enters at the top and descends to a beam search of width ef on layer 0.</desc>
<rect class="dg-box" x="200" y="10" width="240" height="30"/><text class="dg-txt" x="210" y="30">layer 3: 3 nodes (entry)</text>
<rect class="dg-box" x="150" y="50" width="340" height="30"/><text class="dg-txt" x="160" y="70">layer 2: 50 nodes, greedy step</text>
<rect class="dg-box" x="90" y="90" width="460" height="30"/><text class="dg-txt" x="100" y="110">layer 1: 381 nodes, greedy step</text>
<rect class="dg-acc" x="20" y="130" width="600" height="34"/><text class="dg-txt" x="30" y="152">layer 0: all 3,000 nodes, beam search of width ef, up to 16 links per node</text>
<g class="dg-line"><line x1="320" y1="40" x2="320" y2="50"/><line x1="320" y1="80" x2="320" y2="90"/><line x1="320" y1="120" x2="320" y2="130"/></g>
<text class="dg-mut" x="30" y="184">recall at ef 20: 0.606 with m-closest links, 0.993 with the diversity rule</text></svg>'''},
        {'id': 'tradeoff', 'title': 'Recall against cost',
         'caption': 'Recall@10 for the cheapest settings that reach it, out of 3,000 distances for exact search.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="tr-t tr-d" class="dg">
<title id="tr-t">Recall and cost of each method</title>
<desc id="tr-d">Exact search recall 1.000 at 3,000 distances; IVF nprobe 2 recall 1.000 at 196; HNSW heuristic ef 20 recall 0.993 at 119; HNSW simple ef 80 recall 0.774 at 188.</desc>
<text class="dg-txt" x="10" y="35">exact</text><rect class="dg-box" x="200" y="22" width="400" height="18"/><text class="dg-mut" x="205" y="36">3,000 distances, recall 1.000</text>
<text class="dg-txt" x="10" y="70">IVF nprobe 2</text><rect class="dg-acc" x="200" y="57" width="26" height="18"/><text class="dg-mut" x="235" y="71">196, recall 1.000</text>
<text class="dg-txt" x="10" y="105">HNSW diverse ef 20</text><rect class="dg-acc" x="200" y="92" width="16" height="18"/><text class="dg-mut" x="225" y="106">119, recall 0.993</text>
<text class="dg-txt" x="10" y="140">HNSW m-closest ef 80</text><rect class="dg-box" x="200" y="127" width="25" height="18"/><text class="dg-mut" x="235" y="141">188, recall 0.774</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build IVF and HNSW from scratch, sweep their search parameters and measure recall, cost, memory, drift and deletes.',
        'setup': '<p>Python 3.10 or later with numpy. The 3,000 vectors are synthetic unit vectors in 40 clusters, like embeddings of documents on a limited set of topics. Cost is counted in distance computations so results do not depend on your machine. The lab takes about 30 seconds.</p>',
        'steps': [
            '<strong>Run</strong> <code>python ann_lab.py</code>. Which setting of each index is the cheapest that reaches recall 0.99?',
            '<strong>Change</strong> IVF <code>nlist</code> to 12 and to 192. How do list sizes, recall at nprobe 1 and cost change?',
            '<strong>Raise</strong> HNSW <code>m</code> to 16 with <code>heuristic=False</code>. Does more linking fix the simple graph, and at what memory cost?',
            '<strong>Change</strong> the noise in <code>dataset()</code> from 0.35 to 1.0 so clusters overlap. Which index suffers more?',
            '<strong>Delete</strong> 50% of the vectors and find the ef that returns 10 live results for every query.',
        ],
        'code': [
            tested('ann.py: dataset, exact search, IVF, HNSW, memory and evaluation', 'ann_index/ann.py'),
            tested('ann_lab.py', 'ann_index/ann_lab.py', 'ann_index/ann_lab'),
            tested('test_ann.py', 'ann_index/test_ann.py'),
        ],
        'verify': ul('Exact search costs 3,000 distances per query.', 'IVF: recall 0.946 at nprobe 1 and 1.000 at nprobe 2.',
                     'HNSW at ef 20: 0.606 with m-closest links, 0.993 with the diversity rule.',
                     'Index memory on top of vectors: 5% for IVF, 30% for HNSW.',
                     'Stale IVF: recall 0.727 on new-topic queries, 1.000 after retraining.',
                     'HNSW with 20% tombstones: 91 short queries at ef 10, none at ef 20.'),
        'extend': ul('Add product quantisation to the IVF lists and measure recall against bytes per vector.',
                     'Add a metadata filter to HNSW search and measure recall when only 5% of nodes match.'),
    },
    'scenarios': [
        {'id': 'sc-default', 'title': 'The default ef that nobody measured', 'industry': 'Utilities', 'kind': 'Tuning', 'context': 'Assistant moved from flat search to an HNSW index.', 'architecture': 'Vector database with default index settings.', 'volume': '4 million chunks.',
         'problem': 'Answers got worse after the migration, with no errors.', 'symptoms': ul('Known documents missing from results.', 'Latency improved tenfold.'), 'impact': 'Operators stop trusting the assistant.',
         'investigation': ol('Run 500 logged queries through flat search and the index.', 'Compare recall@10.'), 'root_cause': 'Default ef too low for this data; recall@10 was 0.81.', 'mitigation': 'Raise ef at query time.',
         'solution': 'Build a recall harness, sweep ef, choose the cheapest setting with recall@10 of at least 0.95, and alert on drops.',
         'steps': ol('Ground truth sample.', 'Parameter sweep.', 'Recall SLO.', 'Monitor.'),
         'code': snippet('pgvector HNSW index and query-time ef (untested)', '''CREATE INDEX chunks_hnsw ON chunks
USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- per session or per transaction: wider beam, higher recall, more work
SET hnsw.ef_search = 100;

SELECT id FROM chunks ORDER BY embedding <=> $1 LIMIT 10;''', 'sql', 'untested'),
         'alternatives': ul('Fall back to flat search for small tenants.'), 'tradeoffs': 'Higher ef raises latency.', 'validation': 'Recall@10 on a fixed query set.', 'monitoring': 'Nightly recall check.',
         'interview': '"An ANN index has a recall number. If you have not measured it, you do not know it."'},
        {'id': 'sc-drift', 'title': 'New plant, old centroids', 'industry': 'Utilities', 'kind': 'Drift', 'context': 'A fourth plant adds a new equipment family.', 'architecture': 'IVF index trained a year ago, new vectors appended.', 'volume': '600,000 new chunks.',
         'problem': 'Questions about the new equipment return weak results.', 'symptoms': ul('A few lists grew very large.', 'Recall low only on new topics.'), 'impact': 'New plant staff get poor answers.',
         'investigation': ol('Plot list sizes over time.', 'Measure recall by document age.'), 'root_cause': 'Centroids never retrained; new topics crowded into old lists.', 'mitigation': 'Raise nprobe for now.',
         'solution': 'Retrain centroids on a sample of the current corpus, rebuild in the background and switch an alias; schedule retraining from list-size skew.',
         'steps': ol('Skew metric.', 'Retrain.', 'Alias switch.'),
         'code': snippet('FAISS IVF index with training and nprobe (untested)', '''import faiss

d, nlist = 1024, 4096
quantizer = faiss.IndexFlatIP(d)
index = faiss.IndexIVFFlat(quantizer, d, nlist, faiss.METRIC_INNER_PRODUCT)
index.train(training_sample)          # representative sample of the CURRENT corpus
index.add(vectors)
index.nprobe = 16
scores, ids = index.search(query_vectors, 10)''', 'python', 'untested'),
         'alternatives': ul('Switch to HNSW, which adapts on insert.'), 'tradeoffs': 'Rebuild cost against recall.', 'validation': 'Recall by topic.', 'monitoring': 'Largest list share.',
         'interview': '"IVF learns the data once; when the data moves, retrain."'},
        {'id': 'sc-deletes', 'title': 'The retention purge', 'industry': 'Utilities', 'kind': 'Deletes', 'context': 'A retention policy removes 40% of old tickets.', 'architecture': 'HNSW index with soft deletes.', 'volume': '8 million vectors, 3.2 million deleted.',
         'problem': 'Queries return fewer results and latency rises.', 'symptoms': ul('Fewer than k results.', 'Memory unchanged after purge.'), 'impact': 'Thin answers, wasted memory.',
         'investigation': ol('Count tombstones.', 'Measure short-result rate.'), 'root_cause': 'Tombstoned nodes still occupy the beam and memory.', 'mitigation': 'Raise ef.',
         'solution': 'Rebuild or compact the index when tombstones pass a threshold, and schedule large purges with a rebuild.',
         'steps': ol('Tombstone metric.', 'Threshold.', 'Rebuild job.'),
         'code': snippet('OpenSearch k-NN index settings (untested)', '''{
  "settings": {"index": {"knn": true, "knn.algo_param.ef_search": 100}},
  "mappings": {"properties": {"embedding": {
    "type": "knn_vector", "dimension": 1024,
    "method": {"name": "hnsw", "space_type": "cosinesimil", "engine": "faiss",
               "parameters": {"m": 16, "ef_construction": 128}}}}}
}''', 'json', 'untested'),
         'alternatives': ul('Partition by date and drop whole partitions.'), 'tradeoffs': 'Rebuild time.', 'validation': 'Short-result rate.', 'monitoring': 'Tombstone ratio.',
         'interview': '"Deleting from a graph is not free; plan compaction."'},
    ],
    'questions': [
        Q(1, 'E', 'ann', 'Conceptual', 'What does an approximate nearest-neighbour index trade away, and for what?', 'Recall.', 'It may miss some true neighbours (recall below 1.0) in exchange for examining far fewer vectors per query.', 'Foundations.', 'It loses data.', 'Assuming it is exact.', 'Recall for speed.'),
        Q(2, 'E', 'recall', 'Conceptual', 'How is recall@10 measured for an index?', 'Ground truth.', 'Compute the exact top 10 for a set of queries; recall@10 is the share of those ids the index also returned, averaged over queries.', 'Evaluation.', 'User ratings.', 'No ground truth.', 'Compare with exact.', '#lab'),
        Q(3, 'E', 'ivf', 'Multiple choice', 'What does nprobe control in an IVF index?', 'Lists.', 'How many of the closest lists are scanned per query.', 'IVF.', 'Number of centroids.', 'Confusing with nlist.', 'Probes.', '#concepts',
          options=['How many lists are scanned per query', 'How many centroids are trained', 'The vector dimension', 'Links per node'], answer=0),
        Q(4, 'E', 'flat', 'Conceptual', 'When is flat (exact) search the right choice?', 'Scale.', 'For small collections, such as a few hundred thousand vectors or a small filtered subset, where its cost is acceptable and perfect recall matters.', 'Selection.', 'Never.', 'Indexing everything.', 'Small n.'),
        Q(5, 'I', 'ef', 'Scenario', 'Raising HNSW ef from 10 to 40 raised recall from 0.930 to 1.000. What else changed?', 'Cost.', 'Distance computations rose from 97 to 141 per query; a wider beam visits more nodes, so latency rises.', 'Tuning.', 'Nothing.', 'Free recall.', 'Trade-off.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write recall@k for lists of found and true ids.', 'Sets.', "def recall(found, truth):\n    scores = [len(set(f) & set(t)) / len(t) for f, t in zip(found, truth)]\n    return sum(scores) / len(scores)", 'Evaluation.', 'Order-sensitive match.', 'Dividing by found count.', 'Set overlap.', '#lab',
          output='IVF nprobe 2: recall 1.000'),
        Q(7, 'I', 'coding2', 'Coding', 'Search an IVF index given centroids and lists.', 'Probe.', "import numpy as np\ndef ivf_search(x, centroids, lists, q, k=10, nprobe=2):\n    order = np.argsort(-(centroids @ q))[:nprobe]\n    cand = np.concatenate([lists[j] for j in order])\n    return cand[np.argsort(-(x[cand] @ q))[:k]]", 'IVF.', 'Scanning all lists.', 'Forgetting to rank centroids.', 'Probe then rank.', '#lab',
          output='nprobe 2: 196 distances per query'),
        Q(8, 'I', 'memory', 'Scenario', 'Why does HNSW use more memory than IVF here (30% against 5% on top of the vectors)?', 'Links.', 'Every node stores up to m links per layer and 2m on layer 0; IVF stores one list id per vector and the centroids.', 'Capacity.', 'Bigger vectors.', 'Ignoring links.', 'Graph edges.', '#lab'),
        Q(9, 'A', 'heuristic', 'Scenario', 'An HNSW graph on clustered data stalls at recall 0.6 however high ef goes. Why, and what fixes it?', 'Bridges.', 'Linking only to the m closest neighbours connects nodes within clusters and leaves few links between clusters, so greedy search gets trapped. The diversity heuristic keeps candidates closer to the node than to already-kept neighbours, preserving bridges.', 'Graph quality.', 'Raise ef only.', 'Blaming the data.', 'Neighbour selection.', '#lab'),
        Q(10, 'A', 'drift', 'Scenario', 'Recall dropped only for documents added this year in an IVF index. What do you check?', 'Centroids.', 'Whether centroids were trained before the new topics existed; check list-size skew and recall by topic, then retrain on a current sample.', 'Operations.', 'Re-embed everything.', 'Ignoring training data.', 'Retrain.', '#lab'),
        Q(11, 'A', 'delete', 'Scenario', 'After deleting 20% of vectors, many HNSW queries return fewer than 10 results. Why?', 'Tombstones.', 'Deleted nodes stay in the graph and take beam slots; filtering them after the beam leaves too few live results. Raise ef, and compact or rebuild past a threshold.', 'Deletes.', 'Data corruption.', 'Hard-deleting graph nodes.', 'Compaction.', '#lab'),
        Q(12, 'A', 'nlist', 'Scenario', 'How would you choose nlist for 10 million vectors?', 'Sqrt.', 'Start near the square root of n (a few thousand), check list-size distribution and the recall-cost curve over nprobe, and adjust; training needs a representative sample many times larger than nlist.', 'Tuning.', 'nlist = n.', 'Too few lists.', 'Measure.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the indexing layer for Corvane at 20 million chunks with a recall@10 target of 0.95.', 'Components.', 'Choose HNSW (or IVF-PQ if memory bound); build in the background from the chunk store; version with model and parameters; recall harness on a fixed query sample; alias switch; tombstone and skew metrics with compaction and retraining jobs; flat fallback for small filtered subsets.', 'Synthesis.', 'Defaults only.', 'No recall SLO.', 'Measured and versioned.', '#concepts'),
        Q(14, 'X', 'filter', 'Open-ended', 'A tenant filter matches 0.5% of vectors and recall collapses. Options?', 'Selectivity.', 'Partition the index by tenant, use filtered search with a larger ef, or switch to exact search over the filtered subset when it is small; choose by measuring each.', 'Filters.', 'Post-filtering.', 'Ignoring selectivity.', 'Partition or exact.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'HNSW or IVF for a corpus that receives a million updates a day?', 'Updates.', 'HNSW absorbs inserts without retraining but deletes become tombstones and builds are costly; IVF inserts cheaply but drifts and needs retraining. Compare memory, update pattern, delete rate and recall target; partitioning by time may make either work.', 'Decision.', 'Always HNSW.', 'Ignoring deletes.', 'Fit to workload.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting default index parameters', 'They work in demos.', 'Unknown, often low recall.', 'Measure recall@k against exact search.', 'None.'),
        M('Linking HNSW nodes only to their closest neighbours', 'Looks natural.', 'Trapped searches on clustered data.', 'Use the diversity heuristic.', 'None.'),
        M('Never retraining IVF centroids', 'Index still works.', 'Recall drops on new topics.', 'Monitor skew; retrain.', 'Stable corpora.'),
        M('Ignoring tombstones', 'Deletes look instant.', 'Short results, wasted memory.', 'Compact past a threshold.', 'Few deletes.'),
        M('Indexing tiny collections', 'Habit.', 'Complexity for no gain.', 'Use flat search.', 'Large n.')],
    'decision': {'intro': 'Which index for which situation?', 'rows': [
        ('Under a few hundred thousand vectors', 'Flat (exact)', 'Perfect recall, simple.'),
        ('Best recall per query cost, fits in memory', 'HNSW', 'Graph search, handles inserts.'),
        ('Memory-constrained, large, mostly static', 'IVF (with PQ)', 'Small overhead, compressible.'),
        ('Highly selective filters', 'Partitioned index or exact on subset', 'Graph search starves.')]},
    'assessment': {
        'quiz': [
            Z('Exact', 'Distances per query for exact search over 3,000 vectors?', ['3,000', '196', '48', '119'], 'Flat search.'),
            Z('IVF', 'IVF recall at nprobe 2?', ['1.000', '0.946', '0.727', '0.606'], 'Two lists suffice here.'),
            Z('Simple', 'HNSW recall at ef 20 with m-closest links?', ['0.606', '0.993', '1.000', '0.930'], 'Trapped in clusters.'),
            Z('Heur', 'HNSW recall at ef 20 with the diversity rule?', ['0.993', '0.606', '0.761', '0.500'], 'Bridges kept.'),
            Z('Mem', 'HNSW index memory on top of vectors?', ['30%', '5%', '100%', '0%'], 'Links.'),
            Z('Drift', 'Stale IVF recall on new-topic queries?', ['0.727', '1.000', '0.990', '0.300'], 'Retrain.')],
        'assignment': '<p>Take a set of embeddings you have (or the lab data with more noise) and produce a recall-versus-cost table for flat, IVF and HNSW. Recommend settings for a recall@10 target of 0.95 and write the operations plan: rebuild triggers, drift and tombstone metrics, and filter handling.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: measurement 4, recommendation 3, operations plan 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Exact search cost grows with n; ANN trades recall for speed.', 'Always measure recall@k against exact search.', 'IVF: nlist lists, scan nprobe of them.', 'HNSW: m links, ef_construction at build, ef at query.', 'Diversity heuristic keeps bridges between clusters.', 'Retrain IVF on drift; compact HNSW tombstones.'],
        'terms': [('Recall@k', 'Share of true top k returned.'), ('nlist / nprobe', 'IVF lists / lists scanned.'), ('m', 'HNSW links per node.'), ('ef', 'HNSW beam width at query.'), ('Tombstone', 'Deleted marker left in a graph.')],
        'configs': [('nlist, nprobe', 'ann.py IVF', 'List count and probes'), ('m, ef_construction', 'ann.py HNSW', 'Graph density and build effort'), ('heuristic', 'ann.py HNSW', 'Neighbour selection rule'), ('ef', 'ann.py HNSW.search', 'Query beam width')],
        'practices': ['Recall harness on a fixed query set.', 'Version index with model and parameters.', 'Alias switch for rebuilds.', 'Skew and tombstone alerts.'],
        'talking': ['Recall is a number you measure.', 'Neighbour selection matters more than more links.', 'Indexes need maintenance as data changes.']},
    'references': [
        {'title': 'Malkov and Yashunin: Efficient and robust approximate nearest neighbor search using HNSW graphs', 'url': 'https://arxiv.org/abs/1603.09320', 'version': '2016/2018', 'note': 'The HNSW paper, including the neighbour selection heuristic.'},
        {'title': 'FAISS wiki: Faiss indexes', 'url': 'https://github.com/facebookresearch/faiss/wiki/Faiss-indexes', 'version': 'current', 'note': 'Flat, IVF, HNSW and PQ index types.'},
        {'title': 'FAISS wiki: Guidelines to choose an index', 'url': 'https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index', 'version': 'current', 'note': 'Selection by size and memory.'},
        {'title': 'pgvector', 'url': 'https://github.com/pgvector/pgvector', 'version': 'current', 'note': 'HNSW and IVFFlat indexes in PostgreSQL.'},
        {'title': 'OpenSearch: vector search', 'url': 'https://docs.opensearch.org/latest/vector-search/', 'version': 'current', 'note': 'k-NN index methods and parameters.'},
        {'title': 'ANN-Benchmarks', 'url': 'https://ann-benchmarks.com/', 'version': 'current', 'note': 'Recall-versus-throughput comparisons.'}],
}
