"""Chapter: Knowledge graphs and GraphRAG (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/graph_rag (Python standard library).
Neo4j Cypher, an LLM extraction prompt and Microsoft GraphRAG settings appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'knowledge-graphs-graphrag',
    'title': 'Knowledge Graphs and GraphRAG: Multi-hop and Global Questions',
    'description': 'Extract a knowledge graph from documents, resolve entities, answer multi-hop questions by traversal '
                   'and global ones from community summaries.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Neo4j Cypher, an extraction prompt and GraphRAG settings shown as untested snippets.',
    'lab_minutes': 60,
    'prerequisites': ['Hybrid search and reranking (this module).', 'Basic graph ideas: nodes, edges, traversal.'],
    'objectives': [
        'Explain which questions chunk retrieval cannot answer: multi-hop joins and whole-corpus summaries.',
        'Extract subject-relation-object triples from text with provenance, and measure what extraction misses.',
        'Resolve entity aliases and show their effect on answers.',
        'Answer multi-hop questions by graph traversal and global questions with community summaries (map-reduce).',
        'Decide when a graph is worth its indexing cost and how to keep it in step with the documents.',
    ],
    'why': '<p>Corvane Engineering\'s safety team asks "which sites run equipment of the recalled model HX-200?". The recall notice names the model; the equipment register names the sites; no single document contains both. Chunk retrieval finds the notice and maybe a few register entries, and the model then answers from an incomplete picture, confidently.</p>'
           '<p>The lab builds a graph from 212 documents and compares. With a perfect reader that can only use what was retrieved, chunk retrieval reaches answer F1 0.055 at top 5 and 0.498 at top 40. Graph traversal reaches 0.982. Without entity resolution, 14 spellings of 5 suppliers cut supplier questions from 0.974 to 0.515. For "what are the three most common failure modes?", ten retrieved chunks get the third one wrong; map-reduce over 7 community summaries gets all three, at the price of 212 extraction calls at indexing time.</p>',
    'roles': ['AI Application Developer', 'Data Architect', 'Knowledge Engineer', 'Data Engineer'],
    'outcomes': ['A triple extraction pipeline with provenance and miss reporting.', 'An entity resolution step measured by answer quality.', 'A design for combining graph and vector retrieval.'],
    'concepts': {
        'simple': ul(
            '<strong>Knowledge graph</strong>: facts stored as nodes (equipment, models, sites) and typed edges (IS_MODEL, LOCATED_AT).',
            '<strong>Triple</strong>: one fact as subject, relation, object, for example (P-528, IS_MODEL, VP-75).',
            '<strong>Multi-hop question</strong>: needs several facts joined, often from different documents.',
            '<strong>Entity resolution</strong>: deciding that "Hydra", "Hydra Ltd" and "Hydra Limited" are one supplier.',
            '<strong>GraphRAG</strong>: build a graph from documents with an LLM, group it into communities, summarise each, and use the summaries for broad questions.'),
        'intermediate': '''
<p><strong>Why chunks fail multi-hop questions.</strong> Retrieval ranks chunks by similarity to the question. The register entry "P-528 is a VP-75 supplied by Vortex Pumps" shares almost no words with "which sites run a recalled model?", so it ranks low even though the answer depends on it. In the lab, the evidence a question needs is 16% retrieved at top 5 and 70% at top 40.</p>
<p><strong>Extraction.</strong> An LLM (patterns in the lab) reads each document and emits triples against a fixed schema of entity and relation types. Keep the source document id on every triple, so an answer can cite its evidence. Count documents that produce nothing: in the lab 2 of 212 used an unfamiliar phrasing and their facts are missing from the graph.</p>
<p><strong>Traversal.</strong> A question becomes a path query: recall notice to model, model to equipment, equipment to site. In production an LLM writes the query (Cypher, SPARQL or SQL) from the question and the schema, and the database runs it exactly.</p>''',
        'advanced': '''
<p><strong>Entity resolution decides answer quality.</strong> Text names one thing many ways. Normalise (case, legal suffixes), block candidates by a key, compare with rules or embeddings, and keep a mapping table that people can correct. Without it, the lab\'s supplier questions fall from 0.974 to 0.515 because facts are split across alias nodes.</p>
<p><strong>Global questions and communities.</strong> "What are the main failure themes?" has no single relevant chunk; the answer is spread over all 150 incidents. GraphRAG partitions the graph into communities (Leiden in the original work, label propagation in the lab), writes a summary per community at indexing time, and answers by map-reduce: each summary gives a partial answer, a final call combines them. The lab finds 7 communities and gets the top three failure modes right; 10 chunks see only 10 incidents and get the third wrong.</p>
<p><strong>Cost and freshness.</strong> Extraction is one LLM call per chunk, summaries one per community, and global queries one call per community. Incremental updates need re-extraction of changed documents, merging into the graph, and re-summarising the communities they touch. Budget this before choosing GraphRAG for a fast-changing corpus.</p>''',
        'architect': '''
<p><strong>Combine, do not replace.</strong> Most enterprise assistants use vector or hybrid search for descriptive questions and a graph for relationships: entity lookups, impact analysis, lineage, ownership. A router (or the LLM with tools) chooses. The graph can also enrich retrieval: find entities in the question, expand to their neighbours, and add the linked chunks to the context.</p>
<p><strong>Source of truth.</strong> If the facts already exist in structured systems (asset register, CMDB, ERP), load them directly into the graph rather than extracting them from text. Extract only what lives only in documents. This cuts cost and removes extraction errors where they matter most.</p>
<p><strong>Governance.</strong> The graph is a derived data product: version the schema, record model and prompt versions for extracted edges, keep provenance for every edge, apply the source documents\' access rules to the facts derived from them, and measure extraction quality on a labelled sample each release.</p>''',
    },
    'diagrams': [
        {'id': 'hops', 'title': 'A three-hop question',
         'caption': 'The recall notice and the six register entries are seven different documents; the graph joins them.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="gh-t gh-d" class="dg">
<title id="gh-t">Multi-hop traversal</title>
<desc id="gh-d">A recall notice links supplier Hydra Ltd to model HX-200. Six equipment items have model HX-200, among them P-258 at North and P-564 at Harbour; the full answer is North, South and Harbour.</desc>
<rect class="dg-box" x="10" y="55" width="110" height="40"/><text class="dg-txt" x="20" y="80">Hydra Ltd</text>
<rect class="dg-acc" x="170" y="55" width="100" height="40"/><text class="dg-txt" x="180" y="80">HX-200</text>
<rect class="dg-box" x="330" y="15" width="100" height="40"/><text class="dg-txt" x="345" y="40">P-258</text>
<rect class="dg-box" x="330" y="95" width="100" height="40"/><text class="dg-txt" x="345" y="120">P-564</text>
<rect class="dg-acc" x="500" y="15" width="100" height="40"/><text class="dg-txt" x="515" y="40">North</text>
<rect class="dg-acc" x="500" y="95" width="100" height="40"/><text class="dg-txt" x="515" y="120">Harbour</text>
<g class="dg-line"><line x1="120" y1="75" x2="170" y2="75"/><line x1="270" y1="75" x2="330" y2="35"/><line x1="270" y1="75" x2="330" y2="115"/><line x1="430" y1="35" x2="500" y2="35"/><line x1="430" y1="115" x2="500" y2="115"/></g>
<text class="dg-mut" x="125" y="70">RECALLED</text><text class="dg-mut" x="330" y="148">+4 more HX-200 units</text><text class="dg-mut" x="272" y="50">IS_MODEL</text><text class="dg-mut" x="435" y="30">LOCATED_AT</text></svg>'''},
        {'id': 'pipeline', 'title': 'The GraphRAG indexing and query paths',
         'caption': 'Indexing pays LLM calls per document and per community; global questions map over summaries.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="gp-t gp-d" class="dg">
<title id="gp-t">GraphRAG pipeline</title>
<desc id="gp-d">Documents go through extraction to triples, entity resolution to a graph, community detection and community summaries. A local question traverses the graph; a global question maps over community summaries and reduces the partial answers.</desc>
<rect class="dg-box" x="10" y="20" width="100" height="40"/><text class="dg-txt" x="20" y="45">documents</text>
<rect class="dg-box" x="130" y="20" width="100" height="40"/><text class="dg-txt" x="140" y="45">extract</text>
<rect class="dg-box" x="250" y="20" width="100" height="40"/><text class="dg-txt" x="260" y="45">resolve</text>
<rect class="dg-acc" x="370" y="20" width="100" height="40"/><text class="dg-txt" x="380" y="45">graph</text>
<rect class="dg-box" x="490" y="20" width="150" height="40"/><text class="dg-txt" x="500" y="45">communities</text>
<rect class="dg-box" x="370" y="110" width="120" height="40"/><text class="dg-txt" x="380" y="135">local: traverse</text>
<rect class="dg-box" x="510" y="110" width="140" height="40"/><text class="dg-txt" x="518" y="135">global: map-reduce</text>
<g class="dg-line"><line x1="110" y1="40" x2="130" y2="40"/><line x1="230" y1="40" x2="250" y2="40"/><line x1="350" y1="40" x2="370" y2="40"/><line x1="470" y1="40" x2="490" y2="40"/><line x1="420" y1="60" x2="420" y2="110"/><line x1="565" y1="60" x2="565" y2="110"/></g>
<text class="dg-mut" x="130" y="85">212 extraction calls, 7 summary calls (lab)</text></svg>'''},
        {'id': 'evidence', 'title': 'Evidence reached by chunk retrieval',
         'caption': 'Share of the documents each multi-hop question needs that reach the context, by top k.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ge-t ge-d" class="dg">
<title id="ge-t">Evidence recall by top k</title>
<desc id="ge-d">Evidence recall 0.161 at top 5, 0.301 at top 10, 0.452 at top 20 and 0.704 at top 40; graph traversal answer F1 0.982.</desc>
<text class="dg-txt" x="10" y="28">top 5</text><rect class="dg-box" x="100" y="16" width="64" height="16"/><text class="dg-mut" x="172" y="29">0.161</text>
<text class="dg-txt" x="10" y="58">top 10</text><rect class="dg-box" x="100" y="46" width="120" height="16"/><text class="dg-mut" x="228" y="59">0.301</text>
<text class="dg-txt" x="10" y="88">top 20</text><rect class="dg-box" x="100" y="76" width="181" height="16"/><text class="dg-mut" x="289" y="89">0.452</text>
<text class="dg-txt" x="10" y="118">top 40</text><rect class="dg-box" x="100" y="106" width="282" height="16"/><text class="dg-mut" x="390" y="119">0.704</text>
<text class="dg-mut" x="420" y="60">graph traversal: answer F1 0.982</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a knowledge graph from 212 documents, measure extraction and entity resolution, and compare traversal and community summaries with chunk retrieval.',
        'setup': '<p>Python 3.10 or later, standard library only. A generator creates the ground truth (60 equipment items, 150 incidents, 2 recalls) and writes it as short documents in three phrasings with supplier aliases. Regular expressions stand in for an LLM extraction prompt; one phrasing is deliberately unknown to them. The chunk baseline uses a perfect reader that extracts and reasons over the retrieved chunks, so it shows the limit of retrieval rather than of the model.</p>',
        'steps': [
            '<strong>Run</strong> <code>python graphrag_lab.py</code>. Which questions does chunk retrieval answer worst, and why?',
            '<strong>Add</strong> a pattern for the "took delivery of" phrasing. How many triples and incidents does the global answer gain?',
            '<strong>Break</strong> <code>resolve</code> so it only strips "Ltd". Which question type suffers?',
            '<strong>Raise</strong> the chunk top k to 80. What does it cost in context, and does F1 reach the graph?',
            '<strong>Add</strong> a question "which suppliers have a model with more than five incidents?" as a traversal.',
        ],
        'code': [
            tested('graphrag.py: world, documents, extraction, resolution, graph, traversals, communities', 'graph_rag/graphrag.py'),
            tested('graphrag_lab.py', 'graph_rag/graphrag_lab.py', 'graph_rag/graphrag_lab'),
            tested('test_graphrag.py', 'graph_rag/test_graphrag.py'),
        ],
        'verify': ul('478 triples from 210 of 212 documents; 14 supplier strings for 5 suppliers.',
                     'Supplier questions: F1 0.515 without resolution, 0.974 with it.',
                     'Chunk retrieval F1 0.055, 0.084, 0.176, 0.498 at top 5, 10, 20, 40; graph 0.982.',
                     'Global question: chunks miss the third failure mode; 7 community summaries get all three.'),
        'extend': ul('Hybrid: find entities in the question, expand one hop in the graph and add linked chunks to keyword retrieval.',
                     'Make the graph incremental: re-extract one changed document and update only its edges.'),
    },
    'scenarios': [
        {'id': 'sc-recall', 'title': 'The recall that the assistant under-reported', 'industry': 'Manufacturing', 'kind': 'Multi-hop', 'context': 'A safety assistant answers questions about recalls.', 'architecture': 'Vector RAG over notices, registers and manuals.', 'volume': '80,000 documents, 12,000 assets.',
         'problem': 'Asked which plants run a recalled part, it lists two of six.', 'symptoms': ul('Answers cite only the recall notice and one register page.', 'No error or low-confidence flag.'), 'impact': 'Recalled parts stay in service.',
         'investigation': ol('List documents needed for the answer.', 'Check which reached the context.'), 'root_cause': 'The answer needs a join across documents that similarity ranking does not retrieve.', 'mitigation': 'Answer recall questions from the asset database directly.',
         'solution': 'Load the asset register into a graph from the source system, extract recall facts from notices, and give the assistant a graph query tool for relationship questions.',
         'steps': ol('Graph schema.', 'Load structured facts.', 'Extract notices.', 'Query tool.', 'Router.'),
         'code': snippet('Cypher for the recall question (untested)', '''MATCH (s:Supplier)-[:RECALLED]->(m:Model {name: $model})
MATCH (e:Equipment)-[:IS_MODEL]->(m)
MATCH (e)-[:LOCATED_AT]->(site:Site)
RETURN site.name AS site, collect(e.id) AS equipment
ORDER BY site''', 'text', 'untested'),
         'alternatives': ul('SQL joins over the asset database.'), 'tradeoffs': 'A graph adds a store to operate.', 'validation': 'Known recalls answered against the register.', 'monitoring': 'Graph freshness against the source.',
         'interview': '"When the answer is a join, I give the model a query tool, not more chunks."'},
        {'id': 'sc-aliases', 'title': 'Five suppliers, fourteen names', 'industry': 'Utilities', 'kind': 'Entity resolution', 'context': 'A graph built by LLM extraction from purchase notes and reports.', 'architecture': 'Extracted triples loaded as written.', 'volume': '30,000 documents.',
         'problem': 'Supplier risk reports undercount incidents.', 'symptoms': ul('Several nodes for one supplier.', 'Counts differ from finance data.'), 'impact': 'A high-risk supplier looks average.',
         'investigation': ol('Group supplier nodes by normalised name.', 'Compare counts with the vendor master.'), 'root_cause': 'No entity resolution; aliases became separate nodes.', 'mitigation': 'Manual merge of top suppliers.',
         'solution': 'Resolve against the vendor master: normalise, block, match, and keep a reviewed alias table; re-run on each load.',
         'steps': ol('Vendor master link.', 'Alias table.', 'Merge job.', 'Review queue.'),
         'code': snippet('LLM extraction prompt with a fixed schema (untested)', '''Extract facts from the document as JSON lines:
{"subject": ..., "relation": ..., "object": ...}
Allowed relations: IS_MODEL, SUPPLIED_BY, LOCATED_AT, AFFECTED, FAILURE, RECALLED.
Use supplier names exactly as listed: Hydra Ltd, Vortex Pumps, Kestrel Valves,
Nordic Sensors, Atlas Motors. If a supplier is not in the list, output it as written.
Only output facts stated in the document.''', 'text', 'untested'),
         'alternatives': ul('Embedding similarity for fuzzy matches.'), 'tradeoffs': 'Over-merging joins distinct entities.', 'validation': 'Precision and recall of merges on a labelled sample.', 'monitoring': 'New unmatched names per load.',
         'interview': '"Entity resolution is where graph projects succeed or fail."'},
        {'id': 'sc-global', 'title': 'What are customers complaining about?', 'industry': 'Telecommunications', 'kind': 'Global question', 'context': 'Leaders ask the assistant for themes across complaints.', 'architecture': 'Vector RAG, top 10 chunks.', 'volume': '400,000 complaint notes per quarter.',
         'problem': 'Each run gives different themes.', 'symptoms': ul('Themes follow the wording of the question.', 'Large themes missing.'), 'impact': 'Decisions based on a sample of ten.',
         'investigation': ol('Compare themes with labelled counts.', 'Count notes in context.'), 'root_cause': 'Global questions need the whole corpus; top k sees a tiny sample.', 'mitigation': 'Answer from the analytics warehouse.',
         'solution': 'Classify notes into themes in a batch pipeline (or build GraphRAG communities with summaries) and answer from aggregates; cite counts.',
         'steps': ol('Theme taxonomy.', 'Batch classification.', 'Aggregates.', 'Summaries.'),
         'code': snippet('Microsoft GraphRAG settings excerpt (untested)', '''# settings.yaml (excerpt)
chunks:
  size: 1200
  overlap: 100
extract_graph:
  entity_types: [supplier, model, equipment, site, failure]
  max_gleanings: 1
cluster_graph:
  max_cluster_size: 10
community_reports:
  max_length: 2000''', 'yaml', 'untested'),
         'alternatives': ul('Plain batch classification without a graph.'), 'tradeoffs': 'Indexing cost against answer quality.', 'validation': 'Theme ranking against labelled counts.', 'monitoring': 'Re-summarise when communities change.',
         'interview': '"Top k is a sample. For global questions, aggregate first."'},
    ],
    'questions': [
        Q(1, 'E', 'triple', 'Conceptual', 'What is a triple, and why keep its source document?', 'Fact.', 'A fact as subject, relation, object. Keeping the source lets answers cite evidence and lets you delete or re-extract facts when the document changes.', 'Foundations.', 'Only for speed.', 'Dropping provenance.', 'Cite and maintain.'),
        Q(2, 'E', 'multihop', 'Conceptual', 'Why does chunk retrieval struggle with "which sites run a recalled model"?', 'Join.', 'The answer joins facts from a recall notice and many register entries; the register entries do not resemble the question, so they rank low.', 'Retrieval limits.', 'The model is too small.', 'Blaming the LLM.', 'Join across documents.'),
        Q(3, 'E', 'er', 'Multiple choice', 'What does entity resolution do?', 'Aliases.', 'Decides which names refer to the same real-world entity and merges them.', 'Graph quality.', 'Removes duplicate documents.', 'Confusing with deduplication of chunks.', 'Same entity.', '#concepts',
          options=['Merges different names for the same entity', 'Removes duplicate chunks', 'Encrypts entity names', 'Splits long documents'], answer=0),
        Q(4, 'E', 'global', 'Conceptual', 'What is a global question, and why do top-k chunks answer it badly?', 'Whole corpus.', 'A question about the whole corpus, such as main themes; top k sees only a small sample, so the answer follows the sample.', 'GraphRAG.', 'Raise k to 10.', 'Trusting a sample.', 'Aggregate.'),
        Q(5, 'I', 'miss', 'Scenario', 'Two of 212 documents produced no triples. Why does it matter, and how do you detect it?', 'Silent gaps.', 'Their facts are missing from every answer without any error. Count documents with no output, sample them, and improve the prompt or patterns; alert when the rate rises.', 'Extraction.', 'Ignore small numbers.', 'No miss metric.', 'Count misses.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the traversal for "which sites run equipment of model m" given subjs(o, r) and objs(s, r).', 'Two hops.', "def sites_with_model(g, m):\n    return {site for e in g.subjs(m, 'IS_MODEL') for site in g.objs(e, 'LOCATED_AT')}", 'Traversal.', 'Searching text.', 'Wrong edge direction.', 'Reverse then forward.', '#lab',
          output='recall exposure 1.000'),
        Q(7, 'I', 'resolve', 'Debugging', 'Supplier questions score 0.515 while other types score 1.000. What do you check first?', 'Nodes.', 'Whether the same supplier appears as several nodes; count distinct supplier strings (14 for 5 here) and add resolution.', 'Resolution.', 'Re-embed documents.', 'Checking the model first.', 'Aliases.', '#lab'),
        Q(8, 'I', 'k', 'Scenario', 'Raising top k from 5 to 40 lifts chunk F1 from 0.055 to 0.498. Why not raise it further?', 'Context.', 'Context grows with k (cost, latency, lost-in-the-middle effects) and evidence recall still lags; a join is better answered by a query.', 'Trade-off.', 'Unlimited context.', 'Brute-forcing with k.', 'Query tool.', '#lab'),
        Q(9, 'A', 'communities', 'Conceptual', 'How does GraphRAG answer a global question?', 'Map-reduce.', 'At indexing time it partitions the graph into communities and summarises each. At query time each summary gives a partial answer (map) and a final call combines them (reduce).', 'GraphRAG.', 'One retrieval call.', 'Summarising at query time.', 'Precomputed summaries.', '#concepts'),
        Q(10, 'A', 'cost', 'Scenario', 'Estimate GraphRAG indexing cost for 200,000 chunks and 3,000 communities.', 'Calls.', 'About 200,000 extraction calls (more with gleaning passes) plus 3,000 summary calls; global queries cost about 3,000 map calls unless you use a higher community level. Compare with near zero LLM calls for vector indexing.', 'Cost.', 'Free once built.', 'Ignoring re-indexing.', 'Count calls.', '#concepts'),
        Q(11, 'A', 'fresh', 'Architecture design', 'How do you keep an extracted graph in step with changing documents?', 'Provenance.', 'Use the source id on every edge: when a document changes or is deleted, remove its edges, re-extract it, merge, and re-summarise the communities it touched; run on change events.', 'Operations.', 'Full rebuild nightly.', 'No provenance.', 'Incremental.', '#concepts'),
        Q(12, 'A', 'structured', 'Technology selection', 'Facts already live in an asset database. Extract them from documents anyway?', 'Source.', 'No: load them from the source system, which is complete and correct; extract only facts that exist only in text.', 'Design.', 'Extract everything for consistency.', 'Duplicating sources.', 'Load the source.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s assistant to answer descriptive, multi-hop and global questions.', 'Router.', 'Hybrid search for descriptive questions; a graph loaded from the asset register plus extracted recall and incident facts with provenance, queried through a tool; batch aggregates or community summaries for global questions; a router; evaluation per question type; access rules propagated to derived facts.', 'Synthesis.', 'One retriever for all.', 'No per-type evaluation.', 'Right tool per type.', '#concepts'),
        Q(14, 'X', 'security', 'Open-ended', 'A fact extracted from a restricted document appears in an answer to a user who cannot read it. How do you prevent this?', 'Lineage.', 'Carry the source document\'s access labels onto every derived edge and community summary, filter traversals by the user\'s rights, and do not share summaries across permission groups.', 'Governance.', 'Trust the prompt.', 'Ignoring derived data.', 'Propagate labels.', '#concepts'),
        Q(15, 'X', 'when', 'Technology selection', 'When is GraphRAG not worth it?', 'Fit.', 'When questions are mostly descriptive lookups, the corpus changes fast, budgets are tight, or the relationships already exist in a database. Measure on your question mix first.', 'Decision.', 'Always use it.', 'Following trends.', 'Question mix.', '#concepts'),
    ],
    'mistakes': [
        M('Expecting more chunks to answer join questions', 'Bigger k is easy.', 'Low evidence recall, confident partial answers.', 'Query a graph or database.', 'Single-document questions.'),
        M('Skipping entity resolution', 'Extraction looks clean.', 'Split nodes, undercounts.', 'Resolve against a master list.', 'Closed vocabularies.'),
        M('Dropping provenance', 'Triples look self-contained.', 'No citations, no deletes.', 'Keep source ids on edges.', 'None.'),
        M('Extracting facts that already exist in databases', 'One pipeline for all.', 'Errors and cost.', 'Load structured sources.', 'No structured source.'),
        M('Ignoring indexing cost', 'Demos are small.', 'Large LLM bills on re-index.', 'Count calls; index incrementally.', 'Static corpora.')],
    'decision': {'intro': 'Which retrieval approach for which question?', 'rows': [
        ('Descriptive lookup in one document', 'Hybrid search', 'Similarity works.'),
        ('Relationship or multi-hop question', 'Graph query tool', 'Exact joins.'),
        ('Whole-corpus themes or counts', 'Aggregates or community summaries', 'Top k is a sample.'),
        ('Facts already in a database', 'Load from source', 'Complete and correct.'),
        ('Fast-changing corpus, tight budget', 'Hybrid search plus targeted extraction', 'Indexing cost.')]},
    'assessment': {
        'quiz': [
            Z('Triples', 'How many triples did the lab extract?', ['478', '212', '150', '60'], 'From 210 documents.'),
            Z('Aliases', 'How many supplier strings for five suppliers?', ['14', '5', '10', '25'], 'Aliases.'),
            Z('Resolution', 'Supplier question F1 without resolution?', ['0.515', '0.974', '1.000', '0.055'], 'Split nodes.'),
            Z('Chunks', 'Chunk retrieval answer F1 at top 40?', ['0.498', '0.982', '0.055', '0.704'], 'Still far from the graph.'),
            Z('Global', 'What did ten chunks get wrong in the global question?', ['The third most common failure mode', 'Nothing', 'All three', 'The first'], 'A sample of ten.'),
            Z('Cost', 'Extraction calls at indexing time in the lab?', ['212', '7', '0', '1'], 'One per document.')],
        'assignment': '<p>Pick a domain with relationship questions (assets and suppliers, services and owners, tables and lineage). Define a graph schema, extract triples from 50 documents with provenance, resolve entities, and compare traversal against hybrid retrieval on 20 multi-hop questions. Write a recommendation covering cost, freshness and access control.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: schema and extraction 3, resolution 2, evaluation 3, recommendation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Chunks answer lookups; graphs answer joins.', 'Keep provenance on every edge.', 'Count documents that yield no triples.', 'Entity resolution decides answer quality.', 'Global questions need aggregates or community summaries.', 'Load facts from structured sources when they exist.'],
        'terms': [('Triple', 'Subject, relation, object.'), ('Entity resolution', 'Merging aliases of one entity.'), ('Community', 'A densely linked group of nodes.'), ('Map-reduce answer', 'Partial answers per summary, combined.'), ('Provenance', 'The source of a fact.')],
        'configs': [('PATTERNS', 'graphrag.py', 'Extraction rules (prompt stand-in)'), ('resolve', 'graphrag.py', 'Alias rules'), ('rounds', 'graphrag.py communities', 'Label propagation iterations'), ('k', 'graphrag.py chunk_answer', 'Chunk retrieval depth')],
        'practices': ['Fixed schema for extraction.', 'Alias table with review.', 'Incremental re-extraction by source id.', 'Access labels on derived facts.'],
        'talking': ['Similarity is not a join.', 'Top k is a sample.', 'Graphs are derived data products with lineage.']},
    'references': [
        {'title': 'Edge et al.: From Local to Global: A Graph RAG Approach to Query-Focused Summarization', 'url': 'https://arxiv.org/abs/2404.16130', 'version': '2024', 'note': 'The GraphRAG paper: communities and map-reduce answers.'},
        {'title': 'Microsoft GraphRAG documentation', 'url': 'https://microsoft.github.io/graphrag/', 'version': 'current', 'note': 'Indexing pipeline and query modes.'},
        {'title': 'Neo4j Cypher manual', 'url': 'https://neo4j.com/docs/cypher-manual/current/', 'version': 'current', 'note': 'Graph pattern queries.'},
        {'title': 'Traag, Waltman and van Eck: From Louvain to Leiden', 'url': 'https://arxiv.org/abs/1810.08473', 'version': '2019', 'note': 'Community detection used by GraphRAG.'},
        {'title': 'W3C RDF 1.1 Concepts', 'url': 'https://www.w3.org/TR/rdf11-concepts/', 'version': '2014', 'note': 'Triples and graph data model.'}],
}
