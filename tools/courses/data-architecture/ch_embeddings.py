"""Chapter: Embeddings and what they are good for (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/embeddings (numpy and the Python
standard library). All text is generated. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'embeddings',
    'title': 'Embeddings and What They Are Good For: Search, Matching and Their Limits',
    'description': 'Learn word vectors from scratch, search a data catalogue by meaning, match column names, '
                   'and see where keyword and hybrid search beat pure vectors.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with numpy 2.x. pgvector and provider embedding APIs shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Transformers, attention, tokens and context windows (this module).', 'Basic SQL.'],
    'objectives': [
        'Explain what an embedding is and how similarity between embeddings is measured.',
        'Build word and document vectors, and use them to search by meaning.',
        'Explain when keyword search beats vectors, and combine both in hybrid search.',
        'Use character-level vectors to match column names across systems.',
        'Size vector storage and judge quantisation by its effect on results.',
    ],
    'why': '<p>Fenwick Advisory\'s clients have data catalogues with thousands of tables. Analysts search for "client purchases", but the table is described as "customer order lines". Keyword search misses it. Embeddings, vectors that place similar meanings close together, are the usual answer. They also bring new ways to fail, which are easy to miss.</p>'
           '<p>The lab learns 16-dimensional word vectors from 4,000 generated sentences, with no downloaded model. "client" becomes the nearest neighbour of "customer", "delivery" of "shipment" and "staff" of "employee". On 8 catalogue questions, keyword search finds 6 tables and vector search 4. Vectors know nothing of "invoice" or "88231", and they confuse related concepts. Hybrid search finds all 8. Character trigrams match <code>cust_id</code> to <code>customer_id</code> and <code>postcode</code> to <code>postal_code</code>, and correctly find no match for <code>loyalty_tier</code>. Storing 10,000 vectors as int8 instead of float32 cuts 15.4 MB to 3.8 MB, with the same top result for 200 of 200 queries on this data.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Architect', 'Data Steward'],
    'outcomes': ['Working semantic and hybrid search.', 'Column matching for integration work.', 'Storage and quality trade-offs for vectors.'],
    'concepts': {
        'simple': ul(
            '<strong>Embedding</strong>: a list of numbers (a vector) that represents a word, sentence or document, so that similar meanings sit close together.',
            '<strong>Cosine similarity</strong>: how closely two vectors point the same way, from -1 to 1. With unit-length vectors it is just the dot product.',
            '<strong>Semantic search</strong>: embed the question and the documents, and return the nearest documents.',
            '<strong>Hybrid search</strong>: combine keyword scores and vector scores.'),
        'intermediate': '''
<p><strong>Where meaning comes from.</strong> Words used in the same contexts get similar vectors. The lab counts which words appear near each other, weights informative pairs (positive pointwise mutual information) and compresses the counts with SVD. Neural embedding models learn the same idea from huge text collections and whole sentences, so they capture far more.</p>
<p><strong>Documents.</strong> A simple document vector is the average of its words\' vectors, without stop words. Modern sentence-embedding models produce one vector per passage directly. Either way, embed queries and documents with the same model, and re-embed everything when you change models.</p>
<p><strong>Similarity is relative.</strong> In the lab, "customer" and "item" have cosine 0.94, because all data-entity words share contexts. Compare rankings, not raw scores, and set thresholds from labelled examples, not intuition.</p>''',
        'advanced': '''
<p><strong>What vectors miss.</strong> Exact identifiers, codes, numbers and rare terms ("invoice 88231") carry little meaning for a vector model, and words it never saw have no vector at all. Keyword search handles these well. Hybrid search, a weighted sum of normalised keyword and vector scores or reciprocal rank fusion, combines the strengths of both. In production, a reranker often reorders the top results (Module 17).</p>
<p><strong>Structure-level embeddings.</strong> Character n-grams compare spellings: useful for column names, abbreviations and typos. Hashing n-grams into a fixed number of buckets needs no vocabulary. For schema matching, combine name similarity with data profiles and human confirmation.</p>
<p><strong>Storage and indexes.</strong> 10,000 vectors of 384 float32 values take 15.4 MB; 100 million take about 154 GB. int8 quantisation cuts this by four, with small score changes (at most 0.003 in the lab). Approximate nearest-neighbour indexes (HNSW, IVF) trade a little recall for speed. Measure recall on your own queries.</p>''',
        'architect': '''
<p><strong>Embeddings are a derived dataset.</strong> Treat them like any pipeline output: record the source text, model name and version, and creation time. Re-embed when the text or the model changes, monitor coverage (rows without vectors), and test search quality with a fixed question set.</p>
<p><strong>Where to store them.</strong> Use a vector column in the existing database (pgvector, warehouse vector types) when volumes are moderate and joins and filters matter. Use a dedicated vector database for very large collections or heavy query loads. Keep access control consistent: a vector index can leak text that the user may not see.</p>
<p><strong>Choosing a model.</strong> Compare embedding models on your own data (and public benchmarks such as MTEB for a shortlist): quality, dimensions, cost, languages and hosting. Some LLM providers do not offer embeddings. Anthropic, for example, points users to partners such as Voyage AI. Keep the embedding model behind your own interface.</p>''',
    },
    'diagrams': [
        {'id': 'space', 'title': 'Synonyms land close together',
         'caption': 'Words used in the same contexts get similar vectors (2-D sketch of the 16-D lab vectors).',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="sp-t sp-d" class="dg">
<title id="sp-t">Embedding space sketch</title>
<desc id="sp-d">Pairs customer and client, shipment and delivery, employee and staff each sit close together, in separate areas of the space.</desc>
<circle class="dg-acc" cx="100" cy="60" r="6"/><text class="dg-txt" x="112" y="56">customer</text><circle class="dg-acc" cx="110" cy="80" r="6"/><text class="dg-txt" x="122" y="88">client</text>
<circle class="dg-box" cx="330" cy="130" r="6"/><text class="dg-txt" x="342" y="126">shipment</text><circle class="dg-box" cx="345" cy="150" r="6"/><text class="dg-txt" x="357" y="158">delivery</text>
<circle class="dg-box" cx="520" cy="50" r="6"/><text class="dg-txt" x="532" y="46">employee</text><circle class="dg-box" cx="530" cy="70" r="6"/><text class="dg-txt" x="542" y="78">staff</text>
<text class="dg-mut" x="20" y="190">cosine: customer~client 0.96, shipment~delivery 0.92, employee~staff 0.95</text></svg>'''},
        {'id': 'hybrid', 'title': 'Keyword, vector and hybrid search',
         'caption': 'Correct top results on 8 catalogue questions.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="hy-t hy-d" class="dg">
<title id="hy-t">Search results</title>
<desc id="hy-d">Keyword search 6 of 8, vector search 4 of 8, hybrid 8 of 8.</desc>
<text class="dg-txt" x="20" y="35">keyword</text><rect class="dg-box" x="120" y="22" width="300" height="16"/><text class="dg-mut" x="430" y="35">6 / 8</text>
<text class="dg-txt" x="20" y="65">vector</text><rect class="dg-box" x="120" y="52" width="200" height="16"/><text class="dg-mut" x="330" y="65">4 / 8</text>
<text class="dg-txt" x="20" y="95">hybrid</text><rect class="dg-acc" x="120" y="82" width="400" height="16"/><text class="dg-mut" x="530" y="95">8 / 8</text></svg>'''},
    ],
    'lab': {
        'goal': 'Learn word vectors, search a catalogue three ways, match column names and size vector storage.',
        'setup': '<p>Python 3.10 or later with numpy. No model downloads.</p>',
        'steps': [
            '<strong>Run</strong> <code>python emb_lab.py</code>. Which questions does each search method get wrong, and why?',
            '<strong>Reduce</strong> the corpus to 400 sentences. What happens to the nearest neighbours?',
            '<strong>Change</strong> the hybrid weight <code>alpha</code> to 0.2 and 0.8 and compare results.',
            '<strong>Add</strong> a column pair such as <code>dob</code> and <code>date_of_birth</code>. Why do trigrams struggle with it?',
            '<strong>Estimate</strong> storage for 50 million vectors of 1,024 dimensions as float32 and int8.',
        ],
        'code': [
            tested('emb.py: word vectors, search, column matching, quantisation', 'embeddings/emb.py'),
            tested('emb_lab.py', 'embeddings/emb_lab.py', 'embeddings/emb_lab'),
            tested('test_emb.py', 'embeddings/test_emb.py'),
        ],
        'verify': ul('Synonym pairs are nearest neighbours.', 'Keyword 6, vector 4, hybrid 8 of 8.', 'int8: 3.8 MB, same top result for 200 of 200.'),
        'extend': ul('Implement reciprocal rank fusion instead of a weighted sum.', 'Add data-profile similarity to column matching.'),
    },
    'scenarios': [
        {'id': 'sc-catalog', 'title': 'Analysts cannot find tables', 'industry': 'Consulting', 'kind': 'Search', 'context': 'Catalogue of 4,000 tables.', 'architecture': 'Keyword search.', 'volume': '300 searches a day.',
         'problem': 'Synonyms missed.', 'symptoms': ul('"client purchases" finds nothing.'), 'impact': 'Duplicate tables built.',
         'investigation': ol('Collect failed searches.', 'Label correct tables.'), 'root_cause': 'Exact-word matching only.', 'mitigation': 'Synonym list.',
         'solution': 'Hybrid search over descriptions and names, evaluated on labelled questions.',
         'steps': ol('Embed descriptions.', 'Add hybrid scoring.', 'Measure top-1 and top-5.'),
         'code': snippet('pgvector (untested)', '''CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE catalog_vectors (table_name text PRIMARY KEY, description text, embedding vector(384));
CREATE INDEX ON catalog_vectors USING hnsw (embedding vector_cosine_ops);
SELECT table_name FROM catalog_vectors ORDER BY embedding <=> :query_embedding LIMIT 5;''', 'sql', 'untested'),
         'alternatives': ul('Curated synonyms.'), 'tradeoffs': 'Embedding upkeep.', 'validation': 'Labelled question set.', 'monitoring': 'Searches with no click.',
         'interview': '"Vectors find meaning; keywords find identifiers; use both."'},
        {'id': 'sc-schema', 'title': 'Mapping columns in a migration', 'industry': 'Consulting', 'kind': 'Integration', 'context': 'CRM to ERP migration.', 'architecture': 'Two schemas, 900 columns.', 'volume': '900 columns.',
         'problem': 'Manual mapping is slow.', 'symptoms': ul('Weeks of spreadsheet work.'), 'impact': 'Delays.',
         'investigation': ol('Sample mappings.'), 'root_cause': 'No assistance.', 'mitigation': 'Prioritise key tables.',
         'solution': 'Suggest matches from name trigrams plus data profiles; people confirm.',
         'steps': ol('Score pairs.', 'Threshold.', 'Review queue.'), 'code': snippet('Suggest', '''best = max(erp_cols, key=lambda c: cos(trigram(crm_col), trigram(c)))''', 'python', 'illustrative'),
         'alternatives': ul('LLM-suggested mappings with review.'), 'tradeoffs': 'False matches.', 'validation': 'Precision on a labelled sample.', 'monitoring': 'Acceptance rate.',
         'interview': '"Suggest, never auto-apply, schema mappings."'},
        {'id': 'sc-model', 'title': 'Changing the embedding model', 'industry': 'Consulting', 'kind': 'Operations', 'context': 'New model is better.', 'architecture': 'Vector index.', 'volume': '2 million vectors.',
         'problem': 'Mixed vectors after partial switch.', 'symptoms': ul('Search quality collapsed.'), 'impact': 'Bad results.',
         'investigation': ol('Model version per row.'), 'root_cause': 'Queries and documents from different models.', 'mitigation': 'Roll back query model.',
         'solution': 'Version embeddings; build the new index beside the old; switch when complete (blue-green, Module 15).',
         'steps': ol('Record model.', 'Rebuild.', 'Evaluate.', 'Switch.'), 'code': snippet('Rule', '''assert query_model == index_model, 'never compare vectors from different models\'''', 'python', 'illustrative'),
         'alternatives': ul('Keep old model.'), 'tradeoffs': 'Rebuild cost.', 'validation': 'Eval set.', 'monitoring': 'Model version coverage.',
         'interview': '"Vectors from different models are not comparable."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is an embedding?', 'Vector.', 'A vector representing meaning so that similar items are close together.', 'Foundations.', 'A hash.', 'Exact matching.', 'Vector.'),
        Q(2, 'E', 'cos', 'Conceptual', 'How is similarity usually measured?', 'Angle.', 'Cosine similarity, the dot product of unit-length vectors.', 'Foundations.', 'Equality.', 'Raw distance without normalising.', 'Cosine.'),
        Q(3, 'E', 'miss', 'Multiple choice', 'Which query does pure vector search handle worst?', 'Identifiers.', 'An exact identifier such as "invoice 88231".', 'Limits.', 'Synonyms.', 'Vectors for IDs.', 'Keywords for IDs.', '#lab',
          options=['invoice 88231', 'client purchases', 'staff by department', 'items and categories'], answer=0),
        Q(4, 'E', 'same', 'Conceptual', 'Why must queries and documents use the same embedding model?', 'Space.', 'Each model has its own vector space; vectors from different models cannot be compared.', 'Operations.', 'Speed.', 'Mixing models.', 'One model per index.'),
        Q(5, 'I', 'hybrid', 'Scenario', 'Why did hybrid search get 8 of 8?', 'Complement.', 'Keywords caught identifiers and unknown words; vectors caught synonyms; combined scores cover both.', 'Search.', 'Luck only.', 'Picking one method.', 'Combine.', '#lab'),
        Q(6, 'I', 'relative', 'Scenario', '"customer" and "item" have cosine 0.94. Is that a bug?', 'Relative.', 'No; related words share contexts. Compare rankings and set thresholds from labelled data.', 'Similarity.', 'Yes.', 'Fixed thresholds.', 'Rankings.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write cosine-based top-k search over unit vectors.', 'Dot.', "import numpy as np\ndef top_k(q, V, k=5):\n    q = q / np.linalg.norm(q)\n    sims = V @ q\n    return np.argsort(-sims)[:k]", 'Search.', 'Loops.', 'Unnormalised vectors.', 'Matrix product.', '#lab',
          output='top_k(embed("client purchases"), doc_vectors, 1) -> index of sales.fct_orders'),
        Q(8, 'I', 'sql', 'SQL', 'Find the 5 nearest catalogue entries with pgvector cosine distance.', 'Operator.', 'SELECT table_name\nFROM catalog_vectors\nORDER BY embedding <=> :q\nLIMIT 5;', 'Storage.', 'WHERE equality.', 'No index.', 'ORDER BY distance.', '#concepts',
          output='5 table names, nearest first'),
        Q(9, 'A', 'quant', 'Scenario', 'Should you quantise 100 million vectors to int8?', 'Measure.', 'Usually yes for a 4x saving, but measure recall on your own queries first; the lab saw no top-1 changes.', 'Storage.', 'Never.', 'Skipping measurement.', 'Measure recall.', '#lab'),
        Q(10, 'A', 'schema', 'Scenario', 'Auto-apply column matches above 0.5 similarity?', 'Risk.', 'No; suggest them with evidence (names plus profiles) and have people confirm.', 'Integration.', 'Yes.', 'Auto-mapping.', 'Review queue.', '#lab'),
        Q(11, 'A', 'refresh', 'Scenario', 'Descriptions change daily. How do you keep vectors current?', 'Pipeline.', 'Incremental re-embedding of changed rows, with model version and timestamps; monitor coverage.', 'Operations.', 'Yearly rebuild.', 'Stale vectors.', 'Incremental.', '#concepts'),
        Q(12, 'A', 'acl', 'Scenario', 'Why can a vector index leak data?', 'Access.', 'Results return text from documents the user may not be allowed to see; apply the same access filters.', 'Security.', 'It cannot.', 'Unfiltered index.', 'Filter by permission.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design catalogue search for Fenwick\'s clients.', 'Pipeline.', 'Embedding pipeline with versioning; vector column or vector DB; hybrid scoring; reranking; access filters; labelled question set; monitoring of failed searches.', 'Synthesis.', 'Vectors only.', 'No evaluation.', 'Hybrid and measured.', '#concepts'),
        Q(14, 'X', 'store', 'Technology selection', 'pgvector or a dedicated vector database?', 'Scale.', 'pgvector or warehouse vectors when data fits and joins and filters matter; a dedicated store for very large or high-load search.', 'Choice.', 'Always dedicated.', 'New system by default.', 'Fit to scale.', '#concepts'),
        Q(15, 'X', 'model', 'Open-ended', 'How do you choose an embedding model?', 'Evaluate.', 'Shortlist from public benchmarks, then measure on your own questions: quality, dimensions, languages, cost and hosting; keep it behind an interface.', 'Selection.', 'Most popular.', 'Benchmarks only.', 'Own eval.', '#concepts'),
    ],
    'mistakes': [
        M('Vectors only', 'Modern.', 'Misses IDs and rare words.', 'Hybrid search.', 'Pure prose search.'),
        M('Mixing embedding models', 'Gradual switch.', 'Meaningless similarity.', 'Version and rebuild.', 'None.'),
        M('Fixed similarity thresholds', 'Simple.', 'Wrong cut-offs.', 'Thresholds from labels.', 'None.'),
        M('No access filters on vectors', 'Easy.', 'Data leaks.', 'Permission-aware retrieval.', 'Public data.')],
    'decision': {'intro': 'Which technique for which need?', 'rows': [
        ('Synonyms and paraphrases', 'Semantic vectors', 'Meaning.'),
        ('Identifiers and codes', 'Keyword search', 'Exact match.'),
        ('Mixed queries', 'Hybrid search', 'Both.'),
        ('Spelling variants', 'Character n-grams', 'Form.')]},
    'assessment': {
        'quiz': [
            Z('NN', 'Nearest to "customer"?', ['client', 'item', 'order', 'staff'], 'Synonym.'),
            Z('KW', 'Keyword search correct?', ['6 of 8', '4 of 8', '8 of 8', '2 of 8'], 'Misses synonyms.'),
            Z('Vec', 'Vector search correct?', ['4 of 8', '6 of 8', '8 of 8', '0 of 8'], 'Misses IDs.'),
            Z('Col', 'loyalty_tier matched to?', ['no match', 'credit_limit', 'customer_id', 'created_date'], 'Below threshold.'),
            Z('Size', 'int8 size for 10,000 × 384?', ['3.8 MB', '15.4 MB', '1 MB', '38 MB'], '1 byte per value.'),
            Z('Same', 'Top-1 agreement after int8?', ['200 of 200', '150 of 200', '100 of 200', '0 of 200'], 'Small error.')],
        'assignment': '<p>Design search over one of your catalogues or document sets: what to embed, model choice process, storage, hybrid scoring, access control and the question set you would evaluate with.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: embedding pipeline 3, search design 3, access control 2, evaluation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Similar contexts, similar vectors.', 'Compare rankings, not raw scores.', 'Hybrid beats either alone.', 'Same model for queries and documents.', 'Version embeddings like data.', 'Filter results by permission.'],
        'terms': [('Embedding', 'Meaning as a vector.'), ('Cosine similarity', 'Angle-based similarity.'), ('PPMI', 'Positive pointwise mutual information.'), ('Hybrid search', 'Keyword plus vector.'), ('Quantisation', 'Fewer bits per value.')],
        'configs': [('dim', 'emb.py', 'Vector size'), ('alpha', 'emb.py', 'Hybrid weight'), ('threshold', 'emb.py', 'Column match cut-off'), ('STOP', 'emb.py', 'Stop words')],
        'practices': ['Labelled question set.', 'Model version per vector.', 'Incremental re-embedding.', 'Permission filters.'],
        'talking': ['Vectors find meaning, keywords find IDs.', 'Embeddings are a derived dataset.', 'Measure recall.']},
    'references': [
        {'title': 'Mikolov et al.: Efficient Estimation of Word Representations (word2vec)', 'url': 'https://arxiv.org/abs/1301.3781', 'version': '2013', 'note': 'Neural word vectors.'},
        {'title': 'Reimers and Gurevych: Sentence-BERT', 'url': 'https://arxiv.org/abs/1908.10084', 'version': '2019', 'note': 'Sentence embeddings.'},
        {'title': 'Muennighoff et al.: MTEB benchmark', 'url': 'https://arxiv.org/abs/2210.07316', 'version': '2022', 'note': 'Comparing embedding models.'},
        {'title': 'pgvector', 'url': 'https://github.com/pgvector/pgvector', 'version': 'current', 'note': 'Vectors in PostgreSQL.'},
        {'title': 'Claude API: embeddings', 'url': 'https://platform.claude.com/docs/en/build-with-claude/embeddings', 'version': 'current', 'note': 'Provider guidance on embedding models.'}],
}
