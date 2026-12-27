"""Chapter: Capstone 5, enterprise RAG and knowledge discovery (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/capstone_rag (Python standard library).
Documents, people and figures are fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-enterprise-rag',
    'title': 'Capstone 5: Enterprise RAG and Knowledge Discovery',
    'description': 'Build an enterprise knowledge assistant: access filtering before ranking, current versions only, '
                   'section chunks, citations and refusals.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only (BM25); design applies to any vector or hybrid search with an LLM.',
    'lab_minutes': 45,
    'prerequisites': ['Capstone guide.', 'RAG, retrieval evaluation and AI security modules.'],
    'objectives': [
        'Write the brief, requirements and architecture for an enterprise knowledge assistant.',
        'Measure correct, stale and missed answers, leaks and correct refusals on an evaluation set.',
        'Show why access filtering must happen before ranking, not after.',
        'Remove stale answers by indexing current document versions only.',
        'Improve retrieval with section-aware chunks, and answer with citations or refuse.',
    ],
    'why': '<p>Every large organisation wants an assistant that answers questions from its policies, standards and project documents. The hard parts are not the language model: they are permissions (the assistant must never reveal what the asker cannot open), freshness (superseded policies must not answer), and evidence (every answer must cite its source, or admit there is none).</p>'
           '<p>The lab builds the retrieval layer with BM25 and measures it on 18 questions from four users. The naive pipeline answers 6 of 15 correctly, gives 4 stale answers and leaks restricted chunks for 7 questions. Filtering by access stops the leaks; filtering after ranking starves context (Ben gets one chunk instead of three). Indexing current versions removes all stale answers. Section chunks with titles take the pipeline to 15 of 15, and all three restricted questions are refused.</p>',
    'roles': ['AI Engineer', 'Data Architect', 'Lead Data Engineer', 'Knowledge Management Lead'],
    'outcomes': ['A capstone submission with all eleven deliverables.', 'A measured retrieval pipeline.', 'A permission and freshness design you can defend.'],
    'concepts': {
        'simple': ul(
            '<strong>RAG</strong>: retrieval-augmented generation; find relevant passages, then answer from them.',
            '<strong>Chunk</strong>: a piece of a document that is indexed and retrieved.',
            '<strong>Access filter</strong>: only passages the asker may open are considered.',
            '<strong>Stale answer</strong>: an answer from a superseded version of a document.',
            '<strong>Citation and refusal</strong>: name the source of every answer; say clearly when the permitted documents do not contain one.'),
        'intermediate': '''
<p><strong>The brief.</strong> A 9,000-person company wants staff to ask questions of 40,000 policy and project documents. Security requires that no answer ever draws on a document the asker cannot open. Compliance requires answers from current versions, with citations. Success: 90% correct on an evaluation set, zero leaks, every restricted question refused.</p>
<p><strong>Evaluate first.</strong> The evaluation set holds questions per user with the gold document and answer phrase, including questions the asker must not be answered. Each change to the pipeline is measured against it.</p>
<p><strong>Stale answers.</strong> With both travel policy versions indexed, "what is the nightly hotel limit?" returned 150 pounds (version 1) instead of 180. Index current versions only, or rank them strictly first; keep history in a separate, explicitly requested index.</p>''',
        'advanced': '''
<p><strong>Filter before ranking.</strong> Filtering after ranking removed every leak, but for Ben\'s annual leave question two of the top three chunks were restricted HR casework, so only one chunk was left. With more restricted content, post-filtering returns nothing. Pre-filtering ranks only permitted chunks and returned three. Most vector databases support metadata filters inside the search; use them.</p>
<p><strong>Chunking.</strong> Fixed 18-word windows split sentences and mixed sections; four questions were missed. One chunk per section, prefixed with document title and heading, carries context into every chunk and answered all 15.</p>
<p><strong>Refusal.</strong> The final answerer requires the top chunk to share at least three query terms; otherwise it says no answer is available in the documents the asker can access. It never says the document exists.</p>''',
        'architect': '''
<p><strong>Architecture.</strong> Connectors read documents with their access lists; an ingestion pipeline keeps current versions, chunks by section and embeds; a search index stores chunks with access groups and version metadata; the query service resolves the asker\'s groups, searches with filters, assembles context and calls the model with instructions to cite or refuse; every query is logged for evaluation.</p>
<p><strong>Access freshness.</strong> Permissions change faster than documents. Sync access lists on a short schedule, resolve groups at query time, and test revocation: a user removed from a group must stop getting answers from its documents within the agreed time.</p>
<p><strong>Key decisions for the ADRs.</strong> Pre-filter in the index versus separate indexes per group; version policy; chunking strategy; refusal threshold; logging and retention of questions.</p>''',
    },
    'diagrams': [
        {'id': 'rag', 'title': 'Permission-aware RAG',
         'caption': 'Access and version filters apply inside the search.',
         'svg': '''<svg viewBox="0 0 660 150" role="img" aria-labelledby="er-t er-d" class="dg">
<title id="er-t">Enterprise RAG architecture</title>
<desc id="er-d">Connectors read documents and access lists. Ingestion keeps current versions and chunks by section into an index with access groups. A query service resolves the asker's groups, searches with access and version filters, and the model answers with citations or refuses. Queries are logged for evaluation.</desc>
<rect class="dg-box" x="10" y="20" width="110" height="50"/><text class="dg-txt" x="20" y="50">connectors</text>
<rect class="dg-box" x="140" y="20" width="120" height="50"/><text class="dg-txt" x="150" y="42">ingest: current,</text><text class="dg-txt" x="150" y="60">section chunks</text>
<rect class="dg-box" x="280" y="20" width="110" height="50"/><text class="dg-txt" x="290" y="42">index with</text><text class="dg-txt" x="290" y="60">ACL, version</text>
<rect class="dg-acc" x="410" y="20" width="110" height="50"/><text class="dg-txt" x="420" y="42">filtered</text><text class="dg-txt" x="420" y="60">search</text>
<rect class="dg-box" x="540" y="20" width="110" height="50"/><text class="dg-txt" x="550" y="42">cite or</text><text class="dg-txt" x="550" y="60">refuse</text>
<rect class="dg-box" x="410" y="95" width="110" height="40"/><text class="dg-mut" x="420" y="120">user groups</text>
<rect class="dg-box" x="540" y="95" width="110" height="40"/><text class="dg-mut" x="550" y="120">eval log</text>
<line class="dg-line" x1="120" y1="45" x2="140" y2="45"/><line class="dg-line" x1="260" y1="45" x2="280" y2="45"/><line class="dg-line" x1="390" y1="45" x2="410" y2="45"/><line class="dg-line" x1="520" y1="45" x2="540" y2="45"/><line class="dg-line" x1="465" y1="95" x2="465" y2="70"/><line class="dg-line" x1="595" y1="70" x2="595" y2="95"/></svg>'''},
        {'id': 'steps', 'title': 'Five steps to 15 of 15',
         'caption': 'Correct answers and leaks per pipeline step, from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="es-t es-d" class="dg">
<title id="es-t">Pipeline improvements</title>
<desc id="es-d">Naive: 6 of 15 correct, 7 leaks. Post-filter: 7 correct, 0 leaks. Pre-filter: 7 correct, 0 leaks, more context. Current versions: 11 correct. Section chunks: 15 correct, 0 stale, 0 leaks, 3 of 3 refusals.</desc>
<rect class="dg-box" x="10" y="20" width="118" height="90"/><text class="dg-txt" x="18" y="44">naive</text><text class="dg-mut" x="18" y="70">6/15</text><text class="dg-mut" x="18" y="92">7 leaks</text>
<rect class="dg-box" x="138" y="20" width="118" height="90"/><text class="dg-txt" x="146" y="44">post-filter</text><text class="dg-mut" x="146" y="70">7/15</text><text class="dg-mut" x="146" y="92">0 leaks</text>
<rect class="dg-box" x="266" y="20" width="118" height="90"/><text class="dg-txt" x="274" y="44">pre-filter</text><text class="dg-mut" x="274" y="70">7/15</text><text class="dg-mut" x="274" y="92">more context</text>
<rect class="dg-box" x="394" y="20" width="118" height="90"/><text class="dg-txt" x="402" y="44">current</text><text class="dg-mut" x="402" y="70">11/15</text><text class="dg-mut" x="402" y="92">0 stale</text>
<rect class="dg-acc" x="522" y="20" width="128" height="90"/><text class="dg-txt" x="530" y="44">sections</text><text class="dg-mut" x="530" y="70">15/15</text><text class="dg-mut" x="530" y="92">3/3 refused</text></svg>'''},
    ],
    'lab': {
        'goal': 'Improve an enterprise retrieval pipeline step by step and measure correct, stale and missed answers, leaks and refusals.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>kb.py</code> holds 11 fictional documents (two superseded, four restricted), four users with groups, 18 evaluation questions, two chunkers, a BM25 ranker, access and version filters, and an answerer that cites or refuses.</p>',
        'steps': [
            '<strong>Run</strong> <code>python rag_lab.py</code> and explain each step\'s change.',
            '<strong>Remove</strong> Ben from a group mid-run and show his answers change.',
            '<strong>Add</strong> five questions of your own, including two that must be refused.',
            '<strong>Replace</strong> BM25 with an embedding model in your own environment and compare on the same set.',
        ],
        'code': [
            tested('kb.py: documents, chunking, BM25, filters', 'capstone_rag/kb.py'),
            tested('rag_lab.py', 'capstone_rag/rag_lab.py', 'capstone_rag/rag_lab'),
            tested('test_kb.py', 'capstone_rag/test_kb.py'),
            snippet('Filtered vector search with an answer prompt (untested)', '''groups = directory.groups_for(user)            # resolved at query time
hits = index.search(
    vector=embed(question), top_k=5,
    filter={"acl": {"$in": list(groups)}, "current": True},
)
prompt = (
    "Answer only from the passages below and cite the document id in brackets. "
    "If they do not contain the answer, say: No answer in the documents you can access.\\n\\n"
    + "\\n\\n".join(f"[{h.doc_id}] {h.text}" for h in hits)
    + f"\\n\\nQuestion: {question}"
)''', 'python', 'untested'),
        ],
        'verify': ul('Naive: 6/15, 4 stale, 7 leaks, 1/3 refused.', 'Post-filter: Ben gets 1 chunk; pre-filter: 3.', 'Current only: 11/15, 0 stale.', 'Section chunks: 15/15, 0 leaks, 3/3 refused.'),
        'extend': ul('Add a groundedness check: every number in the answer must appear in a cited chunk.', 'Log questions with no answer and review them weekly.'),
    },
    'scenarios': [
        {'id': 'sc-leak', 'title': 'The salary band in the answer', 'industry': 'Technology', 'kind': 'Security', 'context': 'A pilot assistant indexed HR documents.', 'architecture': 'Vector search without filters.', 'volume': '9,000 staff.',
         'problem': 'An engineer received a passage from restricted salary bands.', 'symptoms': ul('Restricted chunks in context.'), 'impact': 'Confidentiality breach.',
         'investigation': ol('Replay the query with the user\'s groups.', 'Check index metadata.'), 'root_cause': 'No access metadata in the index.', 'mitigation': 'Pause the pilot.',
         'solution': 'Store access groups with chunks; filter inside the search; test leaks in evaluation.',
         'steps': ol('Add ACL metadata.', 'Pre-filter.', 'Leak tests.', 'Relaunch.'),
         'code': snippet('Leak test (untested)', '''for user, question in restricted_questions:
    hits = search(question, user)
    assert all(h.acl & groups(user) for h in hits), (user, question)''', 'python', 'untested'),
         'alternatives': ul('Separate index per group.'), 'tradeoffs': 'Index metadata upkeep.', 'validation': '0 leaks.', 'monitoring': 'Daily leak tests.',
         'interview': '"The assistant must never know more than the asker may."'},
        {'id': 'sc-stale', 'title': 'The old hotel limit', 'industry': 'Technology', 'kind': 'Freshness', 'context': 'Staff were told 150 pounds.', 'architecture': 'All versions indexed.', 'volume': '4 stale answers in 15.',
         'problem': 'Superseded policy outranked the current one.', 'symptoms': ul('Expense claims rejected.'), 'impact': 'Trust lost.',
         'investigation': ol('Compare versions in index.'), 'root_cause': 'No version policy.', 'mitigation': 'Remove old versions.',
         'solution': 'Index current versions; history only on request.',
         'steps': ol('Version metadata.', 'Filter.', 'Re-evaluate.'),
         'code': snippet('Version filter at ingestion (untested)', '''docs = [d for d in docs if d.status == "published" and d.superseded_by is None]''', 'python', 'untested'),
         'alternatives': ul('Boost current versions.'), 'tradeoffs': 'History needs another path.', 'validation': '0 stale.', 'monitoring': 'Version drift report.',
         'interview': '"An outdated answer is a wrong answer."'},
        {'id': 'sc-starve', 'title': 'Answers that got worse after the security fix', 'industry': 'Technology', 'kind': 'Retrieval', 'context': 'Post-filtering was added to stop leaks.', 'architecture': 'Top-k then filter.', 'volume': 'Some questions got no context.',
         'problem': 'Restricted chunks filled the top-k, leaving little.', 'symptoms': ul('"No answer" for public questions.'), 'impact': 'Lower usefulness.',
         'investigation': ol('Count chunks after filtering.'), 'root_cause': 'Filter after ranking.', 'mitigation': 'Larger k.',
         'solution': 'Filter inside the search, before ranking.',
         'steps': ol('Move filter.', 'Re-evaluate.'),
         'code': snippet('Context size metric (untested)', '''avg_context = sum(len(search(q, u)) for u, q in eval_set) / len(eval_set)''', 'python', 'untested'),
         'alternatives': ul('Very large k then filter.'), 'tradeoffs': 'Needs index support.', 'validation': 'Context restored.', 'monitoring': 'Context size.',
         'interview': '"Post-filtering fixes leaks and quietly breaks recall."'},
    ],
    'questions': [
        Q(1, 'E', 'rag', 'Conceptual', 'What is RAG?', 'Retrieve then answer.', 'Retrieve relevant passages, then answer from them with citations.', 'Foundations.', 'Fine-tuning.', 'Answering without sources.', 'RAG.'),
        Q(2, 'E', 'leak', 'Conceptual', 'What is a leak in enterprise RAG?', 'Permissions.', 'A passage the asker cannot open reaches the context or answer.', 'Security.', 'Slow answer.', 'Ignoring ACLs.', 'Leak.'),
        Q(3, 'E', 'filter', 'Multiple choice', 'Where should access filtering happen?', 'Before ranking.', 'Inside the search, before ranking.', 'Security.', 'After the LLM.', 'Post-filtering.', 'Pre-filter.', '#lab',
          options=['Inside the search, before ranking', 'After ranking top-k', 'In the prompt instructions', 'Only in the UI'], answer=0),
        Q(4, 'E', 'stale', 'Conceptual', 'How do you avoid stale answers?', 'Versions.', 'Index current versions only; history on explicit request.', 'Freshness.', 'Bigger model.', 'All versions.', 'Current.'),
        Q(5, 'I', 'steps', 'Scenario', 'Explain the five pipeline steps and their effects.', 'Measured.', 'Naive 6/15 with 7 leaks; filters stop leaks; current versions 11/15; section chunks 15/15.', 'Evaluation.', 'Guess.', 'Unmeasured changes.', 'Steps.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Retrieve with access and version filters before ranking.', 'Filter first.', "def retrieve(index, user, question, current_only=True, k=3):\n    groups = USERS[user]\n    def ok(c):\n        return c['acl'] & groups and (not current_only or c['current'])\n    return index.search(question, ok, k)", 'Retrieval.', 'Filter after.', 'Leaks.', 'Code.', '#lab',
          output='   + section chunks with titles         15/15       0       0      0       3/3       2.40'),
        Q(7, 'I', 'chunks', 'Conceptual', 'Why did section chunks beat fixed windows?', 'Context.', 'Whole sections with titles keep meaning; fixed windows split sentences and mix topics.', 'Chunking.', 'Smaller is better.', 'Arbitrary splits.', 'Sections.'),
        Q(8, 'I', 'refuse', 'Scenario', 'Ben asks about Project Falcon. What should he see?', 'Refuse.', '"No answer in the documents you can access", without confirming the document exists.', 'Security.', 'A summary.', 'Existence leaks.', 'Refuse.', '#lab'),
        Q(9, 'A', 'post', 'Scenario', 'Post-filtering stopped leaks but answers got worse. Why?', 'Starvation.', 'Restricted chunks filled top-k; after filtering little context remained.', 'Retrieval.', 'Model issue.', 'Post-filtering.', 'Pre-filter.', '#lab'),
        Q(10, 'A', 'revoke', 'Configuration', 'How do you handle permission revocation?', 'Freshness.', 'Resolve groups at query time, sync ACLs often, test that revoked users lose answers within the agreed time.', 'Security.', 'Rebuild monthly.', 'Stale ACLs.', 'Revocation.', '#concepts'),
        Q(11, 'A', 'eval', 'Configuration', 'Design the evaluation set.', 'Coverage.', 'Questions per user and group, gold document and phrase, stale traps, restricted questions, regular review of real queries.', 'Evaluation.', 'Ad hoc tests.', 'Only happy paths.', 'Set.', '#concepts'),
        Q(12, 'A', 'ground', 'Scenario', 'The model adds a number not in the passages. What control helps?', 'Groundedness.', 'Check every number and claim against cited chunks; refuse or flag when unsupported.', 'Quality.', 'Trust the model.', 'No checks.', 'Ground.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the assistant for 40,000 documents.', 'End to end.', 'Connectors with ACLs, current versions, section chunks, filtered hybrid search, cite or refuse, evaluation, logging, revocation tests.', 'Synthesis.', 'Chatbot on a folder.', 'No ACLs.', 'Design.', '#concepts'),
        Q(14, 'X', 'adr', 'Architecture design', 'One index with filters, or an index per group?', 'ADR.', 'One index with metadata filters scales and avoids duplication; per-group indexes isolate strictly but multiply storage and updates.', 'Decisions.', 'Either without reasons.', 'No ADR.', 'ADR.', '#scenarios'),
        Q(15, 'X', 'present', 'Open-ended', 'Present the capstone to the CISO.', 'Executive.', 'Answer first: zero leaks on tested questions, current versions only, citations; show tests; ask for ACL sync ownership.', 'Communication.', 'Model tour.', 'No ask.', 'Pitch.', '#concepts'),
    ],
    'mistakes': [
        M('No access metadata in the index', 'Fast pilot.', 'Leaks.', 'ACLs on chunks.', 'Fully public corpora.'),
        M('Filtering after ranking', 'Easy to add.', 'Starved context.', 'Filter in search.', 'None.'),
        M('Indexing every version', 'Completeness.', 'Stale answers.', 'Current only.', 'Explicit history search.'),
        M('Fixed-size chunks', 'Default.', 'Missed answers.', 'Section chunks with titles.', 'Unstructured text.'),
        M('Answers without citations', 'Clean output.', 'Unverifiable.', 'Cite or refuse.', 'None.'),
        M('No evaluation set', 'Demo works.', 'Unknown quality.', 'Gold questions per user.', 'None.')],
    'decision': {'intro': 'Key design choices for the capstone.', 'rows': [
        ('Access', 'Pre-filter by groups inside search', 'No leaks, full context.'),
        ('Versions', 'Current only in main index', 'No stale answers.'),
        ('Chunking', 'Sections with title and heading', 'Context in every chunk.'),
        ('Answering', 'Cite or refuse', 'Verifiable.')]},
    'assessment': {
        'quiz': [
            Z('Naive', 'Naive pipeline correct answers?', ['6/15', '15/15', '11/15', '7/15'], 'Baseline.'),
            Z('Leaks', 'Questions with leaks in the naive pipeline?', ['7', '0', '3', '4'], 'No filter.'),
            Z('Post', 'Chunks Ben got with post-filtering?', ['1', '3', '0', '2'], 'Starved.'),
            Z('Stale', 'Stale answers after current-only filter?', ['0', '4', '5', '1'], 'Versions.'),
            Z('Final', 'Final pipeline correct answers?', ['15/15', '11/15', '7/15', '13/15'], 'Sections.'),
            Z('Refuse', 'Restricted questions refused at the end?', ['3/3', '1/3', '0/3', '2/3'], 'Refusals.')],
        'assignment': '<p>Submit the full capstone with the eleven deliverables. Use the lab as your retrieval core; add an architecture diagram, ADRs for filtering, versioning and chunking, a security design with revocation tests, an evaluation report, a cost range (embedding, index, model calls), a runbook and a CISO presentation.</p>',
        'scoring': '<p>Use the capstone rubric (weights to 100, five gates). Quiz: 4 of 6 to pass.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Evaluate before tuning.', 'Filter by access inside the search.', 'Current versions only.', 'Section chunks with titles.', 'Cite or refuse.', 'Test revocation.'],
        'terms': [('RAG', 'Retrieve then answer.'), ('Pre-filter', 'Filter before ranking.'), ('Stale answer', 'From an old version.'), ('BM25', 'Keyword ranking.'), ('Refusal', 'Clear no-answer.')],
        'configs': [('USERS', 'kb.py', 'Groups'), ('chunk_sections', 'kb.py', 'Chunker'), ('retrieve', 'kb.py', 'Filters'), ('answer', 'kb.py', 'Cite or refuse')],
        'practices': ['Daily leak tests.', 'Review unanswered questions.', 'Sync ACLs often.', 'Re-run the evaluation on every change.'],
        'talking': ['Never know more than the asker.', 'An outdated answer is wrong.', 'Post-filtering breaks recall.']},
    'references': [
        {'title': 'OWASP Top 10 for LLM Applications', 'url': 'https://owasp.org/www-project-top-10-for-large-language-model-applications/', 'version': '2025', 'note': 'Sensitive information disclosure.'},
        {'title': 'Robertson and Zaragoza: The Probabilistic Relevance Framework: BM25 and Beyond', 'url': 'https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf', 'version': '2009', 'note': 'BM25.'},
        {'title': 'Lewis et al.: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks', 'url': 'https://arxiv.org/abs/2005.11401', 'version': '2020', 'note': 'Original RAG paper.'},
        {'title': 'Anthropic: Contextual retrieval', 'url': 'https://www.anthropic.com/news/contextual-retrieval', 'version': '2024', 'note': 'Adding context to chunks.'}],
}
