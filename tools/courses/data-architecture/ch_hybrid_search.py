"""Chapter: Semantic and hybrid search, filtering, reranking and query rewriting (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/hybrid_search (Python standard library).
OpenSearch, pgvector and Cohere-style reranker calls appear as untested snippets. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'hybrid-search-reranking',
    'title': 'Hybrid Search: Keywords, Embeddings, Filters, Reranking and Query Rewriting',
    'description': 'Measure BM25, dense and hybrid retrieval on the same questions, tune fusion, add a reranker, '
                   'filter correctly and rewrite queries.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. OpenSearch, pgvector and a hosted reranker shown as untested snippets.',
    'lab_minutes': 50,
    'prerequisites': ['Vector indexes, HNSW and IVF (this module).', 'Precision, recall and ranking metrics at a basic level.'],
    'objectives': [
        'Explain where keyword (BM25) retrieval beats embeddings and where it loses.',
        'Combine two result lists with reciprocal rank fusion or weighted score fusion, and tune the weight with evidence.',
        'Place a reranker after retrieval and size the candidate list by cost and gain.',
        'Apply metadata filters before or during search instead of after it.',
        'Rewrite queries (abbreviations, expansion, multi-query) and measure the effect.',
    ],
    'why': '<p>Corvane Engineering\'s technicians ask two kinds of question. Some are descriptions ("bushing with shaking"), where the words in the question rarely match the words in the note. Others are identifiers ("what does fault E-6305 mean"), where only the exact string matters. Embeddings handle the first kind and struggle with the second; keyword search does the opposite.</p>'
           '<p>The lab measures both on 600 maintenance notes and 120 questions with known answers. BM25 scores nDCG@10 0.700, the embedding 0.343. Reciprocal rank fusion gives 0.671, lower than BM25 alone, because it hands the weak retriever an equal vote. A weighted fusion tuned on the same questions reaches 0.817, and reranking the top 20 lifts it to 0.920. Filtering after search leaves every harbour-site question short of 10 results (recall 0.444); filtering during search gives 0.792. Abbreviations such as "mtr temp" score 0.000 until the query is rewritten, then 0.799.</p>',
    'roles': ['AI Application Developer', 'Data Engineer', 'Search Engineer', 'Data Architect'],
    'outcomes': ['A hybrid retrieval pipeline with measured fusion settings.', 'A reranking stage sized by cost and gain.', 'Correct filtering and query rewriting.'],
    'concepts': {
        'simple': ul(
            '<strong>Keyword search (BM25)</strong>: scores documents by the query words they contain, weighting rare words more. Exact, but blind to synonyms.',
            '<strong>Semantic (dense) search</strong>: compares embedding vectors, so "bushing" can match "bearing". Weak on codes, part numbers and words the model never learned.',
            '<strong>Hybrid search</strong>: run both and merge the two result lists.',
            '<strong>Reranking</strong>: a second, slower model reads the query and each candidate together and reorders the top of the list.',
            '<strong>Query rewriting</strong>: change the question before searching, for example expanding "brg" to "bearing".'),
        'intermediate': '''
<p><strong>BM25 in one line.</strong> For each query word, add its inverse document frequency times a saturating function of how often it appears in the document, adjusted for document length (k1 controls saturation, b length normalisation). Rare words such as fault codes dominate the score, which is why BM25 finds E-6305 every time in the lab (nDCG 1.000).</p>
<p><strong>Fusion.</strong> Reciprocal rank fusion (RRF) scores each document by the sum of 1 / (k + rank) over the lists it appears in, with k usually 60. It ignores raw scores, so it needs no normalisation and no tuning. Weighted fusion normalises each list's scores (min-max or z-score) and adds them with weights. It can do better, but only if you tune the weight on representative questions: in the lab, a dense weight of 0.3 gives 0.817 and 0.7 gives 0.554.</p>
<p><strong>Measure with judged questions.</strong> Build a set of real questions with the documents that answer them. Report recall@k (did the right documents reach the context?), MRR (how high is the first right one?) and nDCG@k (are the right ones near the top?) per question type, not only overall.</p>''',
        'advanced': '''
<p><strong>Reranking.</strong> Bi-encoders embed query and document separately, which is what makes indexes possible. A cross-encoder reads both together and scores relevance more accurately, but it must run once per query-document pair at query time. So retrieve broadly (50 to 200 candidates) and rerank only the head. In the lab, reranking the top 5, 10, 20 and 50 gives nDCG 0.837, 0.868, 0.920 and 0.962 for 5, 10, 20 and 50 model calls per question. Pick the depth from your latency budget.</p>
<p><strong>Filters belong inside the search.</strong> Post-filtering takes the global top k and then removes rows that fail the filter. When the filter matches 111 of 600 notes, almost all of the top 10 are removed: every question in the lab came back short. Pre-filtering (or filtered ANN search) restricts candidates first. For very selective filters, use a partitioned index or exact search over the subset.</p>
<p><strong>Query rewriting.</strong> Expanding abbreviations and synonyms is cheap and deterministic. LLM-based rewriting generates alternative phrasings (multi-query) or a hypothetical answer to embed (HyDE); each variant is searched and the lists are fused. Rewriting adds latency and can drift from the user's intent, so log the rewritten query next to the original and evaluate both.</p>''',
        'architect': '''
<p><strong>Know your question mix.</strong> The best fusion depends on the share of identifier, paraphrase and mixed questions. Sample real logs, label a few hundred, and tune per question type. Some systems route: a regular expression detects codes and sends the question to keyword search with a higher weight.</p>
<p><strong>Where hybrid lives.</strong> OpenSearch and Elasticsearch run BM25 and k-NN in one engine with built-in score normalisation. PostgreSQL combines full-text search with pgvector in one SQL query. Managed services (Azure AI Search, Vertex AI Search, Bedrock knowledge bases) offer hybrid as an option. A single engine avoids keeping two indexes in sync.</p>
<p><strong>Latency budget.</strong> Typical split for a 1-second answer: rewriting 0 to 300 ms, retrieval 20 to 80 ms, reranking 50 to 200 ms, generation the rest. Cache rewrites and embeddings of frequent questions. Treat the reranker as a model in production: version it, monitor its latency and re-check its gain on the judged set when the corpus changes.</p>''',
    },
    'diagrams': [
        {'id': 'pipeline', 'title': 'A hybrid retrieval pipeline',
         'caption': 'Rewrite, retrieve twice with the same filter, fuse, rerank a short head, then pass the best chunks to the model.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="hp-t hp-d" class="dg">
<title id="hp-t">Hybrid retrieval pipeline</title>
<desc id="hp-d">The question is rewritten, then searched with BM25 and with dense vectors under the same metadata filter. The two top-50 lists are fused, the top 20 are reranked and the best chunks go to the model.</desc>
<rect class="dg-box" x="10" y="62" width="90" height="44"/><text class="dg-txt" x="20" y="88">question</text>
<rect class="dg-box" x="120" y="62" width="90" height="44"/><text class="dg-txt" x="130" y="82">rewrite</text><text class="dg-mut" x="130" y="98">brg to bearing</text>
<rect class="dg-acc" x="240" y="20" width="120" height="44"/><text class="dg-txt" x="250" y="40">BM25 top 50</text><text class="dg-mut" x="250" y="56">same filter</text>
<rect class="dg-acc" x="240" y="104" width="120" height="44"/><text class="dg-txt" x="250" y="124">dense top 50</text><text class="dg-mut" x="250" y="140">same filter</text>
<rect class="dg-box" x="390" y="62" width="80" height="44"/><text class="dg-txt" x="402" y="88">fuse</text>
<rect class="dg-box" x="490" y="62" width="80" height="44"/><text class="dg-txt" x="498" y="82">rerank</text><text class="dg-mut" x="498" y="98">top 20</text>
<rect class="dg-box" x="590" y="62" width="62" height="44"/><text class="dg-txt" x="598" y="88">LLM</text>
<g class="dg-line"><line x1="100" y1="84" x2="120" y2="84"/><line x1="210" y1="84" x2="240" y2="42"/><line x1="210" y1="84" x2="240" y2="126"/><line x1="360" y1="42" x2="390" y2="84"/><line x1="360" y1="126" x2="390" y2="84"/><line x1="470" y1="84" x2="490" y2="84"/><line x1="570" y1="84" x2="590" y2="84"/></g></svg>'''},
        {'id': 'strengths', 'title': 'Which retriever wins which question',
         'caption': 'nDCG@10 from the lab for each question type.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="hs-t hs-d" class="dg">
<title id="hs-t">nDCG by question type</title>
<desc id="hs-d">Paraphrase questions: BM25 0.390, dense 0.670. Fault code questions: BM25 1.000, dense 0.229. Equipment and symptom: BM25 0.710, dense 0.130. Weighted hybrid overall 0.817.</desc>
<text class="dg-txt" x="10" y="30">paraphrase</text><rect class="dg-box" x="200" y="18" width="117" height="14"/><rect class="dg-acc" x="200" y="34" width="201" height="14"/><text class="dg-mut" x="410" y="44">BM25 0.390 / dense 0.670</text>
<text class="dg-txt" x="10" y="75">fault code</text><rect class="dg-box" x="200" y="63" width="300" height="14"/><rect class="dg-acc" x="200" y="79" width="69" height="14"/><text class="dg-mut" x="510" y="89">1.000 / 0.229</text>
<text class="dg-txt" x="10" y="120">equipment + symptom</text><rect class="dg-box" x="200" y="108" width="213" height="14"/><rect class="dg-acc" x="200" y="124" width="39" height="14"/><text class="dg-mut" x="420" y="134">0.710 / 0.130</text></svg>'''},
        {'id': 'filter', 'title': 'Post-filter against pre-filter',
         'caption': 'Removing rows after the top 10 leaves short lists when the filter is selective.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="pf-t pf-d" class="dg">
<title id="pf-t">Filter placement</title>
<desc id="pf-d">Post-filter: search all 600 notes, take 10, keep the harbour ones, recall 0.444 and 30 of 30 questions short. Pre-filter: search only the 111 harbour notes, recall 0.792 and no short lists.</desc>
<rect class="dg-box" x="10" y="15" width="180" height="40"/><text class="dg-txt" x="20" y="40">search 600, take 10</text>
<rect class="dg-box" x="220" y="15" width="180" height="40"/><text class="dg-txt" x="230" y="40">keep harbour rows</text>
<text class="dg-mut" x="420" y="40">recall 0.444, 30 of 30 short</text>
<rect class="dg-acc" x="10" y="75" width="180" height="40"/><text class="dg-txt" x="20" y="100">restrict to 111 rows</text>
<rect class="dg-acc" x="220" y="75" width="180" height="40"/><text class="dg-txt" x="230" y="100">search, take 10</text>
<text class="dg-mut" x="420" y="100">recall 0.792, none short</text>
<g class="dg-line"><line x1="190" y1="35" x2="220" y2="35"/><line x1="190" y1="95" x2="220" y2="95"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure keyword, dense and hybrid retrieval on judged questions, then tune fusion, reranking depth, filter placement and query rewriting.',
        'setup': '<p>Python 3.10 or later, standard library only. The 600 notes are synthetic: each has a component, symptom, equipment id, site and unique fault code, written with varied wording. Relevance comes from those fields, not from the text, so no retriever is graded by its own rules. The dense retriever maps words to concepts through a synonym table, misses five jargon words and only sees identifiers through a few hashed features, much like a general embedding model. The reranker reads query and note together sentence by sentence, standing in for a cross-encoder. The lab runs in a few seconds.</p>',
        'steps': [
            '<strong>Run</strong> <code>python hybrid_lab.py</code>. Which retriever wins each question type, and why?',
            '<strong>Change</strong> the RRF constant <code>k</code> from 60 to 10 and to 200. How much does it matter here compared with the dense weight?',
            '<strong>Remove</strong> <code>JARGON</code> (make it empty) and re-run. How much of the dense weakness on paraphrase came from vocabulary?',
            '<strong>Raise</strong> <code>buckets</code> in <code>embed</code> from 8 to 64 so identifiers collide less. Does the best dense weight change?',
            '<strong>Add</strong> a router: send questions that contain a fault code to BM25 alone and measure the overall nDCG.',
        ],
        'code': [
            tested('hybrid.py: corpus, BM25, dense retriever, fusion, reranker, rewriting and metrics', 'hybrid_search/hybrid.py'),
            tested('hybrid_lab.py', 'hybrid_search/hybrid_lab.py', 'hybrid_search/hybrid_lab'),
            tested('test_hybrid.py', 'hybrid_search/test_hybrid.py'),
        ],
        'verify': ul('nDCG@10 overall: BM25 0.700, dense 0.343.', 'RRF 0.671; weighted fusion with dense weight 0.3 gives 0.817.',
                     'Reranking the top 20 gives 0.920 for 20 pairs per question; the top 50 gives 0.962 for 50.',
                     'Post-filter recall 0.444 with all 30 questions short; pre-filter 0.792 with none short.',
                     'Abbreviated questions: 0.000 as typed, 0.799 after expansion.'),
        'extend': ul('Implement multi-query rewriting: generate three phrasings from the synonym table, search each and fuse with RRF.',
                     'Replace min-max normalisation with z-scores and compare the best weight.'),
    },
    'scenarios': [
        {'id': 'sc-codes', 'title': 'The assistant that could not find part numbers', 'industry': 'Manufacturing', 'kind': 'Retrieval quality', 'context': 'A parts assistant moved from a keyword engine to vector search.', 'architecture': 'Embeddings only, top 5 chunks to the model.', 'volume': '1.2 million catalogue chunks.',
         'problem': 'Questions with part numbers return the wrong parts.', 'symptoms': ul('Answers cite parts with similar numbers.', 'Descriptive questions improved.'), 'impact': 'Wrong parts ordered; engineers fall back to the old search.',
         'investigation': ol('Label 300 logged questions by type.', 'Measure nDCG per type for keyword and vector search.'), 'root_cause': 'The embedding model treats rare identifiers as near-duplicates of similar strings.', 'mitigation': 'Route questions that match the part-number pattern to keyword search.',
         'solution': 'Hybrid retrieval in one engine with a fusion weight tuned per question type, plus a reranker on the top 30.',
         'steps': ol('Judged question set.', 'Hybrid query.', 'Weight sweep.', 'Reranker.', 'Per-type dashboard.'),
         'code': snippet('OpenSearch hybrid query with a normalisation pipeline (untested)', '''PUT /_search/pipeline/hybrid-norm
{"phase_results_processors": [{"normalization-processor": {
  "normalization": {"technique": "min_max"},
  "combination": {"technique": "arithmetic_mean", "parameters": {"weights": [0.7, 0.3]}}}}]}

GET /parts/_search?search_pipeline=hybrid-norm
{"query": {"hybrid": {"queries": [
  {"match": {"text": "seal kit for P-4471-B"}},
  {"knn": {"embedding": {"vector": [0.12, -0.03], "k": 50}}}]}}}''', 'json', 'untested'),
         'alternatives': ul('Keyword-only for identifier questions via a router.'), 'tradeoffs': 'Two retrievers cost more than one.', 'validation': 'nDCG@10 per question type.', 'monitoring': 'Share of questions with an identifier; per-type quality on a weekly sample.',
         'interview': '"Embeddings are poor at exact identifiers. I measure per question type and fuse with a tuned weight."'},
        {'id': 'sc-tenant', 'title': 'Empty answers for small customers', 'industry': 'SaaS', 'kind': 'Filtering', 'context': 'A multi-tenant support assistant filters by tenant.', 'architecture': 'Shared vector index; filter applied to the top 20 results.', 'volume': '9,000 tenants, 30 million chunks.',
         'problem': 'Small tenants get "I could not find anything".', 'symptoms': ul('Empty context for tenants with under 1,000 chunks.', 'Large tenants fine.'), 'impact': 'Support tickets and a data isolation review.',
         'investigation': ol('Count results before and after the filter.', 'Group by tenant size.'), 'root_cause': 'Post-filtering: the global top 20 rarely contains a small tenant\'s chunks.', 'mitigation': 'Raise k before the filter.',
         'solution': 'Filter inside the search (filtered ANN or SQL WHERE before ORDER BY), partition large tenants, exact search for small ones.',
         'steps': ol('Move filter into query.', 'Partition plan.', 'Exact search below a size threshold.'),
         'code': snippet('pgvector: filter and full-text in one query (untested)', '''-- keyword and vector candidates for one tenant, fused with RRF in SQL
WITH kw AS (
  SELECT id, row_number() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS r
  FROM chunks, plainto_tsquery('english', $2) q
  WHERE tenant_id = $1 AND tsv @@ q LIMIT 50),
vec AS (
  SELECT id, row_number() OVER (ORDER BY embedding <=> $3) AS r
  FROM chunks WHERE tenant_id = $1
  ORDER BY embedding <=> $3 LIMIT 50)
SELECT id, sum(1.0 / (60 + r)) AS score
FROM (SELECT * FROM kw UNION ALL SELECT * FROM vec) u
GROUP BY id ORDER BY score DESC LIMIT 10;''', 'sql', 'untested'),
         'alternatives': ul('One index per large tenant.'), 'tradeoffs': 'Partitions add operational work.', 'validation': 'Short-result rate by tenant size.', 'monitoring': 'Results returned per query.',
         'interview': '"A filter applied after top k is a recall bug waiting for a selective filter."'},
        {'id': 'sc-rerank', 'title': 'The reranker that doubled latency', 'industry': 'Insurance', 'kind': 'Latency', 'context': 'A claims assistant added a cross-encoder reranker.', 'architecture': 'Hybrid retrieval of 200 candidates, all reranked.', 'volume': '400 questions per minute at peak.',
         'problem': 'p95 latency went from 1.4 s to 3.1 s.', 'symptoms': ul('Reranker GPU saturated at peak.', 'Quality gain small beyond the top 30.'), 'impact': 'Users abandon answers.',
         'investigation': ol('Measure nDCG at rerank depths 10 to 200.', 'Measure latency per depth.'), 'root_cause': 'Reranking far more candidates than needed.', 'mitigation': 'Cut depth to 50.',
         'solution': 'Choose depth from a quality-latency curve on the judged set (here 30), cache reranks for frequent questions, scale the reranker on queue depth.',
         'steps': ol('Depth sweep.', 'Latency budget.', 'Cache.', 'Autoscaling.'),
         'code': snippet('Calling a hosted reranker on the head only (untested)', '''def answer_context(question, candidates, rerank_client, depth=30, keep=6):
    head = candidates[:depth]                 # cost grows with depth, gain flattens
    ranked = rerank_client.rerank(query=question,
                                  documents=[c.text for c in head], top_n=keep)
    return [head[r.index] for r in ranked.results]''', 'python', 'untested'),
         'alternatives': ul('Lighter reranker model.', 'Late-interaction retrieval.'), 'tradeoffs': 'Depth against latency and GPU cost.', 'validation': 'nDCG and p95 per depth.', 'monitoring': 'Reranker latency and queue depth.',
         'interview': '"Rerank depth is a dial: I set it from a measured curve, not by habit."'},
    ],
    'questions': [
        Q(1, 'E', 'bm25', 'Conceptual', 'Why does BM25 find exact fault codes so reliably?', 'Rare words.', 'A code appears in very few documents, so its inverse document frequency is high and it dominates the score of the one document that contains it.', 'Keyword search.', 'Embeddings.', 'Thinking BM25 understands meaning.', 'IDF.'),
        Q(2, 'E', 'dense', 'Conceptual', 'Name two kinds of question where dense retrieval is weak.', 'Vocabulary.', 'Exact identifiers (codes, part numbers, names) and domain jargon the embedding model never learned.', 'Dense limits.', 'Long questions.', 'Assuming embeddings are always better.', 'Identifiers and jargon.'),
        Q(3, 'E', 'rrf', 'Multiple choice', 'What does reciprocal rank fusion use from each result list?', 'Not scores.', 'Only the rank of each document, via 1 / (k + rank).', 'Fusion.', 'Raw scores.', 'Normalising scores for RRF.', 'Ranks.', '#concepts',
          options=['The rank of each document', 'The raw similarity score', 'The document length', 'The embedding norm'], answer=0),
        Q(4, 'E', 'rerank', 'Conceptual', 'Why do we not run a cross-encoder over the whole corpus?', 'Pairs.', 'It must run once per query-document pair at query time, so cost grows with the number of documents; it cannot use a precomputed index.', 'Reranking.', 'It is less accurate.', 'Reranking everything.', 'Rerank a head.'),
        Q(5, 'I', 'weights', 'Scenario', 'RRF scored 0.671 and BM25 alone 0.700 in the lab. Why can fusion be worse than one retriever?', 'Equal votes.', 'RRF gives each list an equal vote. When one retriever is poor on a large share of questions (dense on identifiers), its noise pulls good results down; a weight tuned to the question mix fixes it.', 'Fusion.', 'RRF is broken.', 'Assuming hybrid always wins.', 'Tune weights.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write reciprocal rank fusion for lists of (id, score).', 'Ranks.', "from collections import defaultdict\ndef rrf(*lists, k=60):\n    score = defaultdict(float)\n    for lst in lists:\n        for rank, (i, _) in enumerate(lst, 1):\n            score[i] += 1 / (k + rank)\n    return sorted(score.items(), key=lambda t: -t[1])", 'Fusion.', 'Adding raw scores.', 'Starting rank at 0 inconsistently.', 'Sum of reciprocal ranks.', '#lab',
          output='RRF (k = 60) all 0.671'),
        Q(7, 'I', 'filter', 'Debugging', 'Only 111 of 600 notes pass a site filter and every question returns fewer than 10 results. What is wrong?', 'Order.', 'The filter is applied after taking the global top 10. Apply it inside the search so the top 10 is chosen among allowed rows.', 'Filtering.', 'Increase the index size.', 'Post-filtering.', 'Pre-filter.', '#lab'),
        Q(8, 'I', 'metrics', 'Conceptual', 'What does nDCG@10 add over recall@10?', 'Position.', 'It rewards relevant documents near the top by discounting each hit by log2 of its position, normalised by the best possible ordering.', 'Evaluation.', 'Same thing.', 'Ignoring order.', 'Rank-aware.'),
        Q(9, 'A', 'depth', 'Scenario', 'Reranking top 5, 10, 20, 50 gives nDCG 0.837, 0.868, 0.920, 0.962. How do you choose?', 'Cost curve.', 'Each step doubles reranker calls. Combine the gain with the latency budget and peak load; pick the smallest depth that meets the quality target, and re-check when the corpus changes.', 'Reranking.', 'Always 50.', 'Ignoring latency.', 'Measured curve.', '#lab'),
        Q(10, 'A', 'rewrite', 'Scenario', 'Abbreviated questions score 0.000. What would you add, and how do you keep it safe?', 'Expansion.', 'A rewriting step: a curated abbreviation and synonym list, optionally LLM-generated variants fused with RRF. Log original and rewritten queries and evaluate both, because rewriting can drift from intent.', 'Rewriting.', 'Retrain the embedding model first.', 'Rewriting silently.', 'Measure both.', '#lab'),
        Q(11, 'A', 'router', 'Architecture design', 'Design a router that picks retrieval weights per question.', 'Detect type.', 'Detect identifiers with patterns (codes, part numbers), classify other questions cheaply, and map each class to a fusion weight tuned on judged questions of that class; fall back to the global weight.', 'Routing.', 'One weight for all.', 'Hand-picked weights.', 'Per-type tuning.', '#concepts'),
        Q(12, 'A', 'norm', 'Conceptual', 'Why must scores be normalised before weighted fusion?', 'Scales.', 'BM25 scores are unbounded and vary by query; cosine similarities lie in a narrow band. Without normalisation one list dominates regardless of the weight.', 'Fusion.', 'They are already comparable.', 'Adding raw scores.', 'Min-max or z-score.'),
        Q(13, 'X', 'design', 'Architecture design', 'Design retrieval for Corvane\'s assistant: 20 million chunks, codes and descriptions, five sites, 1 s budget.', 'Stages.', 'One engine with BM25 and HNSW; site filter inside both searches; rewriting with an abbreviation list; fusion weight per question type; rerank top 30; judged set of 500 questions with per-type nDCG; cache frequent rewrites and reranks; latency budget per stage.', 'Synthesis.', 'Dense only.', 'No evaluation set.', 'Measured stages.', '#concepts'),
        Q(14, 'X', 'select', 'Technology selection', 'OpenSearch hybrid, PostgreSQL with pgvector, or a managed search service?', 'Fit.', 'OpenSearch: mature BM25 and k-NN with normalisation pipelines, more to operate. PostgreSQL: one database, SQL filters and joins, suits moderate scale. Managed: least operations, less control over fusion and cost. Choose by scale, team skills and existing platforms.', 'Decision.', 'Always a vector database.', 'Two separate engines without sync plan.', 'One engine where possible.', '#concepts'),
        Q(15, 'X', 'hyde', 'Open-ended', 'When would HyDE or multi-query rewriting hurt?', 'Drift.', 'When the generated text introduces facts or terms the user did not mean (identifiers, wrong product), when latency matters, or when questions are already precise. Use them for vague questions and measure.', 'Rewriting.', 'Always helps.', 'No evaluation.', 'Use selectively.', '#concepts'),
    ],
    'mistakes': [
        M('Assuming dense retrieval replaces keyword search', 'Semantic demos look impressive.', 'Identifier questions fail.', 'Run both and measure per question type.', 'Pure paraphrase workloads.'),
        M('Applying filters after top k', 'Simple to bolt on.', 'Short or empty result lists.', 'Filter inside the search.', 'Filters that match most rows.'),
        M('Adding raw scores from different retrievers', 'Looks like fusion.', 'One retriever dominates.', 'Normalise or use RRF.', 'None.'),
        M('Reranking too many candidates', 'More seems better.', 'Latency and GPU cost explode.', 'Choose depth from a curve.', 'Offline batch jobs.'),
        M('Tuning on a handful of questions', 'Quick.', 'Weights that do not generalise.', 'Judged set by question type.', 'Early prototypes.')],
    'decision': {'intro': 'Which retrieval setup for which situation?', 'rows': [
        ('Mostly identifiers and exact terms', 'Keyword-first hybrid or a router', 'BM25 handles rare strings.'),
        ('Mostly descriptive questions', 'Dense-weighted hybrid', 'Embeddings match paraphrase.'),
        ('No judged questions yet', 'RRF with k = 60', 'Robust default, no tuning.'),
        ('Quality short of target, latency to spare', 'Add a reranker on the top 20 to 50', 'Joint reading of query and passage.'),
        ('Selective metadata filters', 'Filter inside the search or partition', 'Post-filter loses results.')]},
    'assessment': {
        'quiz': [
            Z('BM25', 'Overall nDCG@10 of BM25 in the lab?', ['0.700', '0.343', '0.817', '0.920'], 'Strong on codes and ids.'),
            Z('Dense', 'Dense nDCG@10 on fault code questions?', ['0.229', '1.000', '0.670', '0.000'], 'Identifiers blur.'),
            Z('RRF', 'What is the RRF score of a document ranked 1 in one list and 2 in another with k = 60?', ['1/61 + 1/62', '1/60 + 1/60', '3/60', '1/122'], 'Sum of reciprocal ranks.'),
            Z('Weight', 'Best dense weight in the lab sweep?', ['0.3', '0.9', '0.7', '0.1'], 'Matches the question mix.'),
            Z('Filter', 'Recall@10 with post-filtering on the harbour site?', ['0.444', '0.792', '1.000', '0.111'], 'Top 10 mostly removed.'),
            Z('Rewrite', 'nDCG@10 for abbreviated questions after expansion?', ['0.799', '0.000', '0.343', '1.000'], 'Rewriting recovers them.')],
        'assignment': '<p>Collect 100 real questions from your domain (or extend the lab corpus), label relevant documents, and report nDCG@10 per question type for BM25, dense, RRF and weighted fusion. Choose a reranking depth from a quality-latency curve and write a one-page retrieval design with filter placement and rewriting rules.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: evaluation 4, fusion and reranking choice 3, design 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['BM25 wins on identifiers; dense wins on paraphrase.', 'RRF fuses ranks; weighted fusion needs normalisation and tuning.', 'Measure per question type with nDCG, MRR and recall.', 'Rerank a short head; depth is a cost dial.', 'Filter inside the search.', 'Rewrite abbreviations; log original and rewritten queries.'],
        'terms': [('BM25', 'Keyword ranking with IDF and length normalisation.'), ('RRF', 'Sum of 1/(k + rank) over lists.'), ('Cross-encoder', 'Model that scores a query and passage together.'), ('nDCG@k', 'Rank-aware quality normalised by the ideal order.'), ('HyDE', 'Embed a hypothetical answer instead of the question.')],
        'configs': [('k1, b', 'hybrid.py BM25', 'Term saturation and length normalisation'), ('k', 'hybrid.py rrf', 'RRF damping constant'), ('alpha', 'hybrid.py weighted', 'Dense weight'), ('top', 'hybrid.py Reranker.rerank', 'Rerank depth')],
        'practices': ['Judged question set by type.', 'One engine for both retrievers when possible.', 'Same filter in both searches.', 'Latency budget per stage.'],
        'talking': ['Hybrid is the default because questions are mixed.', 'Fusion needs evidence, not a default weight.', 'Filters after top k are a recall bug.']},
    'references': [
        {'title': 'Robertson and Zaragoza: The Probabilistic Relevance Framework: BM25 and Beyond', 'url': 'https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf', 'version': '2009', 'note': 'BM25 derivation and parameters.'},
        {'title': 'Cormack, Clarke and Buettcher: Reciprocal Rank Fusion', 'url': 'https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf', 'version': 'SIGIR 2009', 'note': 'The RRF paper.'},
        {'title': 'OpenSearch: hybrid search', 'url': 'https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/index/', 'version': 'current', 'note': 'Hybrid queries and normalisation processors.'},
        {'title': 'pgvector: hybrid search', 'url': 'https://github.com/pgvector/pgvector#hybrid-search', 'version': 'current', 'note': 'Combining full-text search and vectors in PostgreSQL.'},
        {'title': 'Gao et al.: Precise Zero-Shot Dense Retrieval without Relevance Labels (HyDE)', 'url': 'https://arxiv.org/abs/2212.10496', 'version': '2022', 'note': 'Hypothetical document embeddings.'},
        {'title': 'Nogueira and Cho: Passage Re-ranking with BERT', 'url': 'https://arxiv.org/abs/1901.04085', 'version': '2019', 'note': 'Cross-encoder reranking.'}],
}
