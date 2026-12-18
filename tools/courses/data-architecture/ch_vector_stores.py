"""Chapter: Embedding pipelines and vector databases (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/vector_store (numpy + sqlite3).
FAISS, pgvector and OpenSearch appear as untested snippets. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'embeddings-vector-stores',
    'title': 'Embedding Pipelines and Vector Databases: FAISS, pgvector and OpenSearch',
    'description': 'Build an embedding pipeline with batching, retries and caching, store vectors with metadata, '
                   'filter before ranking, and never mix embedding model versions.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-18', 'reviewed': '2026-12-18',
    'versions': 'Python 3.10, numpy 2.x, sqlite3. FAISS, pgvector and OpenSearch shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Unstructured data pipelines (this module).', 'Embeddings and semantic search (Module 16).'],
    'objectives': [
        'Build an embedding pipeline that batches, retries and caches by content hash.',
        'Store vectors with metadata and the model that produced them.',
        'Apply metadata filters before ranking and explain why post-filtering fails.',
        'Prevent mixing vectors from different embedding models.',
        'Compare FAISS, pgvector and OpenSearch for different needs.',
    ],
    'why': '<p>Corvane Engineering runs three plants with the same equipment. A maintenance note for UV unit U-3 exists for each site, and the three notes read almost the same. An operator at Harlow Bay asks "how many seal kits for UV unit U-3?" without naming the site, and gets Millford\'s answer.</p>'
           '<p>The lab builds the embedding pipeline and store properly. The first run embeds 150 chunks in 5 batches and recovers from one transient error. After one chunk is edited, a rerun embeds 1 chunk and takes 149 from the cache. Searching without a site filter finds the right chunk first only 27% of the time; filtering by the user\'s site first gives 98%. Filtering after taking the top 3 leaves 0.97 results on average. A query embedded with a different model version than the index finds the right chunk 17% of the time, so the store refuses such queries. Storing float16 halves storage with the same top result for 60 of 60 questions.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A robust embedding pipeline.', 'A filtered, versioned vector store.', 'A vector database selection method.'],
    'concepts': {
        'simple': ul(
            '<strong>Embedding pipeline</strong>: the job that turns chunks into vectors and loads them into an index.',
            '<strong>Vector store</strong>: a system that stores vectors with metadata and finds the nearest ones to a query.',
            '<strong>Metadata filter</strong>: a condition such as site = Harlow Bay applied during the search.',
            '<strong>Model version</strong>: the exact embedding model that produced a vector; vectors from different models are not comparable.'),
        'intermediate': '''
<p><strong>Pipeline mechanics.</strong> Embedding services have rate limits, batch limits and transient errors. Send batches, retry with backoff, and cache results by the pair (model, hash of chunk text). Re-runs then embed only new or changed chunks, which saves money and time. Record failures for replay rather than silently skipping chunks.</p>
<p><strong>What to store per vector.</strong> Chunk id, document id, text or a pointer to it, metadata for filters (site, type, date, permissions), the model name and version, dimension, content hash and pipeline version. Without the model and hash you cannot safely update or audit the index.</p>
<p><strong>Filter before ranking.</strong> When users can only see some documents, or only care about their site, apply the filter inside the search. Taking the top k and then dropping rows leaves too few results (0.97 instead of 3 in the lab) and loses relevant ones further down the list.</p>''',
        'advanced': '''
<p><strong>Never mix models.</strong> Each model has its own vector space. A query from model B against vectors from model A returns near-random neighbours, with no error message. Store the model name with every vector, check it at query time, and switch models by building a new index and moving an alias (chapter 9).</p>
<p><strong>Precision and size.</strong> Vectors dominate storage: 1 million chunks at 256 dimensions are about 1 GB in float32. float16 halves it; int8 quantisation quarters it (Module 16); product quantisation goes further at some accuracy cost. Always check retrieval quality after compressing.</p>
<p><strong>Exact versus approximate.</strong> Brute-force search over a few hundred thousand vectors is fast enough on one machine. Beyond that, approximate indexes such as HNSW and IVF trade a little recall for large speed gains (chapter 4).</p>''',
        'architect': '''
<p><strong>Choosing a store.</strong> FAISS is a library: very fast, in-process, but you manage persistence, filtering and updates yourself. pgvector adds vector columns and indexes to PostgreSQL: transactions, SQL filters, joins and existing operations skills, suited to millions of vectors. OpenSearch and similar search engines combine vector and keyword search, filters and distribution across nodes, suited to large hybrid search (chapter 5). Managed vector databases trade control for convenience.</p>
<p><strong>Operational needs.</strong> Backups and restores, replication, index build time, update and delete support, filter performance, security integration and cost at your scale. Test with your data volume and filter selectivity, not a vendor benchmark.</p>
<p><strong>Keep the source of truth outside the index.</strong> Chunks and metadata live in your own store; the vector index is derived and rebuildable.</p>''',
    },
    'diagrams': [
        {'id': 'pipeline', 'title': 'Embedding pipeline',
         'caption': 'Only new or changed chunks are embedded; every vector records its model.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ep-t ep-d" class="dg">
<title id="ep-t">Embedding pipeline with cache</title>
<desc id="ep-d">Chunks are hashed; cached vectors are reused; the rest are embedded in batches with retries; vectors are stored with metadata, model name and hash; queries are checked against the model and filtered before ranking.</desc>
<rect class="dg-box" x="10" y="40" width="90" height="45"/><text class="dg-txt" x="20" y="67">chunks</text>
<rect class="dg-box" x="120" y="40" width="110" height="45"/><text class="dg-txt" x="130" y="60">hash, cache</text><text class="dg-mut" x="130" y="77">149 hits</text>
<rect class="dg-box" x="250" y="40" width="120" height="45"/><text class="dg-txt" x="260" y="60">embed batches</text><text class="dg-mut" x="260" y="77">retry on error</text>
<rect class="dg-acc" x="390" y="40" width="120" height="45"/><text class="dg-txt" x="400" y="60">store</text><text class="dg-mut" x="400" y="77">meta, model, hash</text>
<rect class="dg-box" x="530" y="40" width="100" height="45"/><text class="dg-txt" x="540" y="60">search</text><text class="dg-mut" x="540" y="77">filter first</text>
<g class="dg-line"><line x1="100" y1="62" x2="120" y2="62"/><line x1="230" y1="62" x2="250" y2="62"/><line x1="370" y1="62" x2="390" y2="62"/><line x1="510" y1="62" x2="530" y2="62"/></g>
<text class="dg-mut" x="390" y="120">query model must match stored model</text></svg>'''},
        {'id': 'filter', 'title': 'Filter before ranking',
         'caption': 'Recall of the right chunk on 60 questions that do not name a site.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="fb-t fb-d" class="dg">
<title id="fb-t">Effect of metadata filtering</title>
<desc id="fb-d">Top-1 without filter 0.27; with site filter 0.98. Top 3 then filter leaves 0.97 results on average with recall 0.92; filter then top 3 gives recall 1.00.</desc>
<text class="dg-txt" x="10" y="35">top 1, no filter</text><rect class="dg-box" x="250" y="22" width="81" height="18"/><text class="dg-mut" x="340" y="36">0.27</text>
<text class="dg-txt" x="10" y="65">top 1, site filter</text><rect class="dg-acc" x="250" y="52" width="294" height="18"/><text class="dg-mut" x="550" y="66">0.98</text>
<text class="dg-txt" x="10" y="95">top 3 then filter</text><rect class="dg-box" x="250" y="82" width="276" height="18"/><text class="dg-mut" x="535" y="96">0.92</text>
<text class="dg-txt" x="10" y="125">filter then top 3</text><rect class="dg-acc" x="250" y="112" width="300" height="18"/><text class="dg-mut" x="555" y="126">1.00</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run an embedding pipeline with caching and retries, then search a sqlite-backed vector store with filters and model checks.',
        'setup': '<p>Python 3.10 or later with numpy; sqlite3 is in the standard library. A character-trigram hashing model stands in for a learned embedding model so the lab runs offline. Corvane Engineering is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python vstore_lab.py</code>. Why does top-1 recall jump from 0.27 to 0.98 with the site filter?',
            '<strong>Change</strong> the batch size to 8 and <code>fail_every</code> to 3. How many batches and retries now?',
            '<strong>Edit</strong> ten chunks and confirm only ten are re-embedded.',
            '<strong>Set</strong> the model dimension to 64. What happens to recall?',
            '<strong>Write</strong> a migration plan to move the store from model v1 to v2 without downtime.',
        ],
        'code': [
            tested('vstore.py: corpus, model, pipeline, store, queries', 'vector_store/vstore.py'),
            tested('vstore_lab.py', 'vector_store/vstore_lab.py', 'vector_store/vstore_lab'),
            tested('test_vstore.py', 'vector_store/test_vstore.py'),
        ],
        'verify': ul('150 embedded with 1 retry; 1 re-embedded after one edit.', 'Top-1 recall 0.27 without filter, 0.98 with.', 'Mixed models: recall@3 0.17, and the guard raises an error.', 'float16: half the bytes, same top result for 60 of 60.'),
        'extend': ul('Persist the store to a file and reload it.', 'Add a date filter and a permission filter (chapter 8).'),
    },
    'scenarios': [
        {'id': 'sc-site', 'title': 'Millford\'s answer for Harlow Bay', 'industry': 'Utilities', 'kind': 'Retrieval', 'context': 'Three plants with near-identical documents.', 'architecture': 'Vector search without filters.', 'volume': '1,500 chunks per site.',
         'problem': 'Operators get other sites\' figures.', 'symptoms': ul('Wrong spare counts.', 'Citations from other sites.'), 'impact': 'Wrong maintenance actions.',
         'investigation': ol('Check top results by site.'), 'root_cause': 'No metadata filter.', 'mitigation': 'Ask users to name the site.',
         'solution': 'Store site metadata; filter by the user\'s site inside the search.',
         'steps': ol('Metadata.', 'Filter.', 'Test.'),
         'code': snippet('pgvector with a filter (untested)', '''CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (id text PRIMARY KEY, site text, model text, body text, embedding vector(256));
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);

SELECT id, body
FROM chunks
WHERE site = 'Harlow Bay' AND model = 'tri-256-v1'
ORDER BY embedding <=> $1
LIMIT 3;''', 'sql', 'untested'),
         'alternatives': ul('Separate index per site.'), 'tradeoffs': 'Filter selectivity affects speed.', 'validation': 'Recall by site.', 'monitoring': 'Cross-site citations.',
         'interview': '"Near-identical documents need metadata, not better embeddings."'},
        {'id': 'sc-mixed', 'title': 'The silent model upgrade', 'industry': 'Utilities', 'kind': 'Versioning', 'context': 'Query service upgraded to a new embedding model.', 'architecture': 'Index not rebuilt.', 'volume': 'All queries.',
         'problem': 'Results become nonsense without errors.', 'symptoms': ul('Recall collapses.', 'No exceptions.'), 'impact': 'Assistant useless for a day.',
         'investigation': ol('Compare model ids.'), 'root_cause': 'Query and index from different models.', 'mitigation': 'Roll back query model.',
         'solution': 'Store model per vector; refuse mismatches; build a new index and switch an alias.',
         'steps': ol('Model column.', 'Guard.', 'Blue/green index.'),
         'code': snippet('In-process exact search with FAISS (untested)', '''import faiss
import numpy as np

index = faiss.IndexFlatIP(256)                   # inner product on unit vectors = cosine
index.add(np.asarray(vectors, dtype="float32"))
scores, ids = index.search(np.asarray(query_vectors, dtype="float32"), 3)''', 'python', 'untested'),
         'alternatives': ul('Re-embed in place during a window.'), 'tradeoffs': 'Double storage while switching.', 'validation': 'Recall before switch.', 'monitoring': 'Model mismatch errors.',
         'interview': '"Vectors from different models are different languages."'},
        {'id': 'sc-scale', 'title': 'Hybrid search at scale', 'industry': 'Utilities', 'kind': 'Selection', 'context': '20 million chunks across all documents and tickets.', 'architecture': 'Single PostgreSQL instance.', 'volume': '50 queries per second.',
         'problem': 'Latency and keyword needs grow.', 'symptoms': ul('Slow filtered queries.', 'Users search part numbers.'), 'impact': 'Poor experience.',
         'investigation': ol('Profile queries.', 'Check keyword needs.'), 'root_cause': 'Workload outgrew the store.', 'mitigation': 'Read replicas.',
         'solution': 'Move to a search engine with vector and keyword search, filters and sharding.',
         'steps': ol('Bake-off.', 'Dual-write.', 'Switch.'),
         'code': snippet('OpenSearch k-NN query with a filter (untested)', '''from opensearchpy import OpenSearch

client = OpenSearch(hosts=[{"host": "localhost", "port": 9200}])
body = {"size": 3,
        "query": {"knn": {"embedding": {"vector": query_vector, "k": 3,
                                        "filter": {"term": {"site": "Harlow Bay"}}}}}}
hits = client.search(index="chunks", body=body)["hits"]["hits"]''', 'python', 'untested'),
         'alternatives': ul('Managed vector database.'), 'tradeoffs': 'New system to operate.', 'validation': 'Recall and latency at load.', 'monitoring': 'p95 latency.',
         'interview': '"Pick the store for your filters, scale and keyword needs."'},
    ],
    'questions': [
        Q(1, 'E', 'store', 'Conceptual', 'What does a vector store do?', 'Nearest.', 'Stores vectors with metadata and returns the nearest vectors to a query, usually with filters.', 'Foundations.', 'Stores files.', 'No metadata.', 'Nearest neighbours.'),
        Q(2, 'E', 'cache', 'Conceptual', 'Why cache embeddings by content hash?', 'Re-runs.', 'Unchanged chunks are not re-embedded, saving cost and time.', 'Pipeline.', 'Security.', 'Re-embedding everything.', 'Hash cache.', '#lab'),
        Q(3, 'E', 'model', 'Multiple choice', 'Why store the model name with each vector?', 'Compatibility.', 'Vectors from different models are not comparable; the store must refuse mismatched queries.', 'Versioning.', 'For display.', 'Mixed spaces.', 'Guard.', '#lab',
          options=['To refuse queries from a different model', 'To compress vectors', 'For billing', 'It is not needed'], answer=0),
        Q(4, 'E', 'meta', 'Conceptual', 'Name four metadata fields to store per chunk.', 'Fields.', 'Document id, site or tenant, type, date, permissions, model, content hash.', 'Design.', 'None.', 'Vector only.', 'Rich metadata.'),
        Q(5, 'I', 'filter', 'Scenario', 'Why did top-1 recall rise from 0.27 to 0.98 with a site filter?', 'Near duplicates.', 'Three sites have almost identical chunks; the filter removes the other sites\' copies.', 'Retrieval.', 'Better model.', 'Ignoring metadata.', 'Filter.', '#lab'),
        Q(6, 'I', 'post', 'Scenario', 'What goes wrong with filtering after taking the top 3?', 'Too few.', 'Results from other sites are dropped, leaving under one result on average, and relevant chunks beyond the top 3 are never seen.', 'Filtering.', 'Nothing.', 'Post-filtering.', 'Pre-filter.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Search with a metadata mask in numpy.', 'Mask.', "import numpy as np\ndef search(matrix, meta, qvec, site, k=3):\n    scores = matrix @ qvec\n    mask = np.array([m['site'] == site for m in meta])\n    scores[~mask] = -np.inf\n    return np.argsort(-scores)[:k]", 'Filtering.', 'Filter after.', 'Few results.', 'Mask first.', '#lab',
          output='top-1 recall with site filter: 0.98'),
        Q(8, 'I', 'coding2', 'Coding', 'Cache key for an embedding.', 'Hash.', "import hashlib\ndef cache_key(model_name, text):\n    return (model_name, hashlib.sha256(text.encode()).hexdigest()[:16])", 'Caching.', 'Chunk id only.', 'Stale vectors after edits.', 'Model + content.', '#lab',
          output='after one edit: embedded 1, cache hits 149'),
        Q(9, 'A', 'mixed', 'Scenario', 'Recall fell to 0.17 overnight with no errors. First suspect?', 'Model.', 'The query embedding model changed while the index did not; compare model ids.', 'Operations.', 'Data loss.', 'Silent mismatch.', 'Guard.', '#lab'),
        Q(10, 'A', 'size', 'Scenario', 'Estimate vector storage for 10 million chunks at 1,024 dimensions in float32.', 'Arithmetic.', 'About 41 GB (10M x 1,024 x 4 bytes), plus index overhead; float16 halves it.', 'Capacity.', '4 GB.', 'Ignoring dimensions.', 'Compute.', '#lab'),
        Q(11, 'A', 'retry', 'Scenario', 'The embedding service returns errors on some batches. What should the pipeline do?', 'Resilience.', 'Retry with backoff, cap retries, record failed chunks for replay, and alert; never silently skip.', 'Pipeline.', 'Skip them.', 'Silent gaps.', 'Replay.', '#lab'),
        Q(12, 'A', 'pgvector', 'Scenario', 'When is pgvector a good choice?', 'Fit.', 'Millions of vectors, PostgreSQL skills, need for transactions, joins and SQL filters with existing data.', 'Selection.', 'Billions of vectors.', 'Ignoring scale.', 'Fit.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s embedding and vector storage layer.', 'Components.', 'Chunk store as source of truth; embedding pipeline with batching, retries, hash cache and failure queue; vector store with metadata, model and hash; pre-filtering by site and permissions; model guard; alias-based index switching; backups.', 'Synthesis.', 'Vectors only.', 'No versioning.', 'Layered.', '#concepts'),
        Q(14, 'X', 'switch', 'Open-ended', 'How do you change embedding model without downtime?', 'Blue/green.', 'Build a new index with the new model alongside, evaluate recall, switch an alias, keep the old one for rollback, then remove it.', 'Operations.', 'Re-embed in place.', 'Mixed index.', 'Alias switch.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'FAISS, pgvector or OpenSearch for Corvane?', 'Needs.', 'Compare scale, filters, keyword needs, updates and deletes, operations skills and cost; likely pgvector for a few million chunks, a search engine if hybrid search at large scale is needed.', 'Decision.', 'Most popular.', 'Benchmark-only choice.', 'Fit to needs.', '#concepts'),
    ],
    'mistakes': [
        M('Re-embedding everything on each run', 'Simple.', 'Cost and time.', 'Hash cache.', 'Model changes.'),
        M('Filtering after ranking', 'Easy to add.', 'Too few, wrong results.', 'Filter inside search.', 'Unfiltered search.'),
        M('Mixing embedding models', 'Upgrades in place.', 'Silent nonsense.', 'Model column and guard.', 'None.'),
        M('Index as the only copy', 'Convenient.', 'Cannot rebuild.', 'Chunk store as truth.', 'None.')],
    'decision': {'intro': 'Which store for which need?', 'rows': [
        ('In-process, batch analysis', 'FAISS', 'Fast library.'),
        ('Millions of vectors with SQL data', 'pgvector', 'Transactions and joins.'),
        ('Large hybrid search', 'OpenSearch or similar', 'Keyword + vector at scale.'),
        ('Small prototype', 'numpy + sqlite', 'Simple.')]},
    'assessment': {
        'quiz': [
            Z('Hits', 'Cache hits after one edit?', ['149', '150', '0', '1'], 'Hash cache.'),
            Z('NoF', 'Top-1 recall without site filter?', ['0.27', '0.98', '0.92', '1.00'], 'Near duplicates.'),
            Z('F', 'Top-1 recall with site filter?', ['0.98', '0.27', '0.17', '0.50'], 'Filter.'),
            Z('Post', 'Results left after top 3 then filter?', ['0.97 on average', '3', '2', '0'], 'Post-filtering.'),
            Z('Mix', 'Recall@3 with mixed model versions?', ['0.17', '1.00', '0.92', '0.50'], 'Different spaces.'),
            Z('F16', 'Same top result with float16?', ['60 of 60', '30 of 60', '0 of 60', '45 of 60'], 'Small loss.')],
        'assignment': '<p>Design the embedding pipeline and vector store for a collection you know: metadata, cache key, failure handling, model versioning, filters and the store you would choose, with reasons and a capacity estimate.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: pipeline 3, metadata and filters 3, versioning 2, selection 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Batch, retry, cache by content hash.', 'Store model and hash per vector.', 'Filter inside the search.', 'Never mix models.', 'float16 halves storage.', 'Index is derived; chunks are the truth.'],
        'terms': [('Content hash', 'Fingerprint of chunk text.'), ('Pre-filter', 'Filter inside search.'), ('Post-filter', 'Filter after top-k.'), ('Model guard', 'Refuse mismatched queries.'), ('pgvector', 'Vectors in PostgreSQL.')],
        'configs': [('batch_size', 'vstore.py', 'Embedding batches'), ('fail_every', 'vstore.py', 'Simulated errors'), ('where', 'vstore.py search', 'Metadata filter'), ('dtype', 'vstore.py', 'Storage precision')],
        'practices': ['Failure queue for embeddings.', 'Recall checks after changes.', 'Alias-based switches.', 'Backups of chunk store.'],
        'talking': ['Metadata beats a better model for near duplicates.', 'Different models, different spaces.', 'Filter first.']},
    'references': [
        {'title': 'FAISS wiki', 'url': 'https://github.com/facebookresearch/faiss/wiki', 'version': 'current', 'note': 'Vector search library.'},
        {'title': 'pgvector', 'url': 'https://github.com/pgvector/pgvector', 'version': 'current', 'note': 'Vector similarity search for PostgreSQL.'},
        {'title': 'OpenSearch: vector search', 'url': 'https://docs.opensearch.org/latest/vector-search/', 'version': 'current', 'note': 'k-NN with filters.'},
        {'title': 'Voyage AI: text embeddings', 'url': 'https://docs.voyageai.com/docs/embeddings', 'version': 'current', 'note': 'An embedding API.'},
        {'title': 'SQLite: CREATE TABLE', 'url': 'https://www.sqlite.org/lang_createtable.html', 'version': '3.x', 'note': 'Storage used in the lab.'}],
}
