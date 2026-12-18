"""Chapter: RAG fundamentals and when to use it (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/rag_basics (numpy).
The generator in the lab is extractive, so no model or API is needed. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'rag-fundamentals',
    'title': 'RAG Fundamentals: Retrieval-Augmented Generation as a Data Pipeline',
    'description': 'Build a minimal RAG pipeline: chunk, embed, retrieve, answer with citations, abstain when unsure, '
                   'and know which questions need SQL or live tools instead.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-18', 'reviewed': '2026-12-18',
    'versions': 'Python 3.10, numpy 2.x. Claude answer generation shown as an untested snippet.',
    'lab_minutes': 35,
    'prerequisites': ['Embeddings and semantic search (Module 16).', 'Fine-tuning or RAG (Module 16).'],
    'objectives': [
        'Describe the stages of a RAG system: ingest, chunk, embed, index, retrieve, generate, cite.',
        'Build a working pipeline and trace an answer back to its source.',
        'Choose how much context to send, and explain why more is not always better.',
        'Make the system abstain when the documents do not hold the answer.',
        'Recognise questions that need SQL, metadata queries or live tools rather than retrieval.',
    ],
    'why': '<p>Corvane Engineering runs water treatment plants. Its operators work from runbooks, equipment manuals, architecture documents and policies spread across file shares. At 3 a.m., with a pump alarm sounding, nobody wants to search five folders. The firm wants an assistant that answers from those documents and shows where each answer came from.</p>'
           '<p>The lab builds that assistant in about 150 lines of Python. Twelve documents become twelve chunks, embedded as vectors. For ten operator questions, the top-3 chunks hold the right document every time, and the extractive answerer returns the right sentence with a citation. Sending every document instead uses 518 tokens per question against 147, with no gain. Two questions the documents cannot answer get "not found". "How many runbooks mention P-101?" exposes a limit: counting the top 3 retrieved chunks says 3, a metadata query says 2.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Architect', 'Knowledge Manager'],
    'outcomes': ['A working RAG pipeline.', 'Context-size and abstention decisions.', 'A question-routing rule.'],
    'concepts': {
        'simple': ul(
            '<strong>Retrieval-augmented generation (RAG)</strong>: find relevant passages, then have a model answer from them.',
            '<strong>Chunk</strong>: a piece of a document, small enough to retrieve and send to a model.',
            '<strong>Index</strong>: a structure that finds the chunks closest to a question quickly.',
            '<strong>Citation</strong>: a pointer from an answer to the chunk it came from.'),
        'intermediate': '''
<p><strong>RAG is a data pipeline.</strong> Most of the work is data engineering: collecting documents, parsing them, splitting them into chunks, attaching metadata (type, owner, date, permissions), computing embeddings, loading an index and keeping it current. The model call at the end is one step. The rest of this module covers each stage.</p>
<p><strong>Retrieval then generation.</strong> The question is embedded the same way as the chunks; the index returns the nearest chunks; the model is told to answer only from them and cite them. In the lab, TF-IDF vectors stand in for an embedding model and an extractive answerer stands in for the model, so every step is visible and testable.</p>
<p><strong>How much context.</strong> Retrieving more chunks raises the chance the right one is included, but costs tokens and time (Module 16) and gives the model more distractors. Research has shown models use information in the middle of long contexts less reliably. Start with a small k, measure, and increase only if recall needs it.</p>''',
        'advanced': '''
<p><strong>Abstention.</strong> Use two signals: retrieval strength (is anything close?) and answer coverage (does the passage actually address the question?). In the lab, the electricity-cost question still retrieves something (score 0.356), but no sentence covers its key words, so the system says "not found".</p>
<p><strong>Question routing.</strong> RAG retrieves a few passages; it cannot count, total or list everything. "How many runbooks mention P-101?" needs a query over metadata. "Is P-101 running right now?" needs a live system, not a document. Route these to SQL or tools (Module 16, chapter 5) and keep RAG for questions answered by text.</p>
<p><strong>When not to use RAG.</strong> Small, stable knowledge fits in a prompt. Structured data belongs in a database query. Behaviour and format belong in prompts or fine-tuning. Use RAG for large, changing text collections where answers must cite sources and respect permissions.</p>''',
        'architect': '''
<p><strong>Reference architecture.</strong> Sources, ingestion and parsing, chunking with metadata, embedding service, vector and keyword indexes, retrieval service with permission filters, generation through the LLM gateway, citations, evaluation and monitoring. Each is a component with owners, SLAs and tests.</p>
<p><strong>Ownership.</strong> Document owners remain responsible for content; the platform team owns the pipeline; a product owner decides what the assistant should answer. Bad answers are often bad or stale documents, so feedback must reach content owners.</p>
<p><strong>Design for change.</strong> Embedding models, chunking rules and indexes will change. Keep raw documents and chunk text so you can rebuild indexes (chapter 9), and version every stage.</p>''',
    },
    'diagrams': [
        {'id': 'pipeline', 'title': 'RAG as a pipeline',
         'caption': 'Offline: build the index. Online: retrieve, answer, cite, or abstain.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rg-t rg-d" class="dg">
<title id="rg-t">RAG pipeline</title>
<desc id="rg-d">Offline, documents are parsed, chunked, embedded and indexed. Online, a question is embedded, the index returns the top chunks, and the generator answers with citations or abstains.</desc>
<text class="dg-mut" x="10" y="20">offline</text>
<rect class="dg-box" x="10" y="30" width="100" height="40"/><text class="dg-txt" x="20" y="55">documents</text>
<rect class="dg-box" x="135" y="30" width="100" height="40"/><text class="dg-txt" x="145" y="55">parse, chunk</text>
<rect class="dg-box" x="260" y="30" width="100" height="40"/><text class="dg-txt" x="275" y="55">embed</text>
<rect class="dg-acc" x="385" y="30" width="100" height="40"/><text class="dg-txt" x="405" y="55">index</text>
<text class="dg-mut" x="10" y="115">online</text>
<rect class="dg-box" x="10" y="125" width="100" height="40"/><text class="dg-txt" x="20" y="150">question</text>
<rect class="dg-box" x="135" y="125" width="100" height="40"/><text class="dg-txt" x="150" y="150">embed</text>
<rect class="dg-acc" x="385" y="125" width="100" height="40"/><text class="dg-txt" x="395" y="150">top-k chunks</text>
<rect class="dg-box" x="510" y="125" width="120" height="40"/><text class="dg-txt" x="518" y="142">answer + cite</text><text class="dg-mut" x="518" y="158">or abstain</text>
<g class="dg-line"><line x1="110" y1="50" x2="135" y2="50"/><line x1="235" y1="50" x2="260" y2="50"/><line x1="360" y1="50" x2="385" y2="50"/>
<line x1="110" y1="145" x2="135" y2="145"/><line x1="235" y1="145" x2="385" y2="145"/><line x1="485" y1="145" x2="510" y2="145"/><line x1="435" y1="70" x2="435" y2="125"/></g></svg>'''},
        {'id': 'routing', 'title': 'Route questions to the right tool',
         'caption': 'Text questions go to retrieval; counts go to metadata queries; live state goes to systems.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ro-t ro-d" class="dg">
<title id="ro-t">Question routing</title>
<desc id="ro-d">A router sends "how often are bearings greased" to retrieval, "how many runbooks mention P-101" to a metadata query, and "is P-101 running right now" to a live system tool.</desc>
<rect class="dg-acc" x="20" y="55" width="110" height="40"/><text class="dg-txt" x="40" y="80">router</text>
<rect class="dg-box" x="220" y="10" width="200" height="35"/><text class="dg-txt" x="230" y="32">retrieval (RAG)</text>
<rect class="dg-box" x="220" y="57" width="200" height="35"/><text class="dg-txt" x="230" y="79">metadata or SQL query</text>
<rect class="dg-box" x="220" y="104" width="200" height="35"/><text class="dg-txt" x="230" y="126">live system tool</text>
<text class="dg-mut" x="430" y="32">how often are bearings greased?</text>
<text class="dg-mut" x="430" y="79">how many runbooks mention P-101?</text>
<text class="dg-mut" x="430" y="126">is P-101 running right now?</text>
<g class="dg-line"><line x1="130" y1="75" x2="220" y2="27"/><line x1="130" y1="75" x2="220" y2="75"/><line x1="130" y1="75" x2="220" y2="121"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build and test a minimal RAG pipeline with citations, abstention and question routing.',
        'setup': '<p>Python 3.10 or later with numpy. TF-IDF vectors stand in for an embedding model and an extractive answerer for the language model, so the lab needs no API. Corvane Engineering is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python rag_lab.py</code>. Trace one answer from the question to its citation.',
            '<strong>Add</strong> a document that contradicts the P-101 greasing interval. Which one does retrieval return, and how should the system handle conflicts?',
            '<strong>Ask</strong> "What should I do if P-101 trips again within an hour?" and explain why the answerer picks the wrong sentence.',
            '<strong>Set</strong> <code>min_coverage</code> to 0 and find the wrong answer that appears.',
            '<strong>Extend</strong> <code>route</code> with a rule for questions about dates ("When was the UV manual last updated?").',
        ],
        'code': [
            tested('rag.py: documents, chunking, index, answerer, routing', 'rag_basics/rag.py'),
            tested('rag_lab.py', 'rag_basics/rag_lab.py', 'rag_basics/rag_lab'),
            tested('test_rag.py', 'rag_basics/test_rag.py'),
        ],
        'verify': ul('10 of 10 correct with citations from the top 3 chunks.', '147 tokens per question for top 3 against 518 for all documents.', 'Both out-of-scope questions return "not found".', 'Metadata query counts 2 runbooks; top-3 retrieval suggests 3.'),
        'extend': ul('Split documents into sentences and compare retrieval (chapter 2).', 'Replace TF-IDF with learned embeddings (chapter 3).'),
    },
    'scenarios': [
        {'id': 'sc-search', 'title': 'Five folders at 3 a.m.', 'industry': 'Utilities', 'kind': 'Adoption', 'context': 'Operators search file shares for runbooks during alarms.', 'architecture': 'File shares, no search.', 'volume': '1,200 documents.',
         'problem': 'Slow answers during incidents.', 'symptoms': ul('Long alarm response times.', 'Calls to senior staff.'), 'impact': 'Longer outages.',
         'investigation': ol('Log questions operators ask.', 'Check where answers live.'), 'root_cause': 'Knowledge scattered and unsearchable.', 'mitigation': 'Printed binders.',
         'solution': 'RAG assistant with citations over runbooks and manuals, abstaining when unsure.',
         'steps': ol('Ingest.', 'Index.', 'Answer with citations.'),
         'code': snippet('Answer from retrieved chunks with Claude (untested)', '''import anthropic

client = anthropic.Anthropic()

def answer(question, passages):
    context = "\\n\\n".join(f"<doc id='{c['id']}'>{c['text']}</doc>" for _, c in passages)
    resp = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=1000,
        system=("Answer only from the documents. Cite the doc id in brackets after each claim. "
                "If the documents do not contain the answer, reply: Not found in the knowledge base."),
        messages=[{"role": "user", "content": f"{context}\\n\\nQuestion: {question}"}],
    )
    return "".join(b.text for b in resp.content if b.type == "text")''', 'python', 'untested'),
         'alternatives': ul('Enterprise search without generation.'), 'tradeoffs': 'Pipeline to maintain.', 'validation': 'Golden questions.', 'monitoring': 'Not-found rate.',
         'interview': '"RAG is mostly a data pipeline with a model at the end."'},
        {'id': 'sc-count', 'title': 'The assistant that could not count', 'industry': 'Utilities', 'kind': 'Design', 'context': 'Managers ask counting questions.', 'architecture': 'RAG only.', 'volume': 'Daily.',
         'problem': 'Counts are wrong.', 'symptoms': ul('Totals vary by phrasing.'), 'impact': 'Wrong reports.',
         'investigation': ol('Compare with metadata.'), 'root_cause': 'Top-k retrieval sees a sample, not everything.', 'mitigation': 'Disclaimer.',
         'solution': 'Route counting and listing questions to metadata queries.',
         'steps': ol('Classify questions.', 'Metadata store.', 'Route.'), 'code': snippet('Metadata query', '''SELECT count(*) FROM documents WHERE kind = 'runbook' AND body LIKE '%P-101%';''', 'sql', 'illustrative'),
         'alternatives': ul('Text-to-SQL with validation.'), 'tradeoffs': 'Router upkeep.', 'validation': 'Count tests.', 'monitoring': 'Route mix.',
         'interview': '"RAG reads a few passages; it cannot total the library."'},
        {'id': 'sc-stuff', 'title': 'Send everything', 'industry': 'Utilities', 'kind': 'Cost', 'context': 'Team sends all documents in every prompt.', 'architecture': 'Long context.', 'volume': 'Growing library.',
         'problem': 'Cost and latency rise as documents grow.', 'symptoms': ul('Slow answers.', 'Bills rising.'), 'impact': 'Unscalable.',
         'investigation': ol('Tokens per question.'), 'root_cause': 'No retrieval.', 'mitigation': 'Limit library.',
         'solution': 'Retrieve top-k, measure recall, keep context small.',
         'steps': ol('Index.', 'Measure k.', 'Cap context.'), 'code': snippet('Measure k', '''for k in (1, 3, 5): print(k, recall_at_k(questions, k), tokens(k))''', 'python', 'illustrative'),
         'alternatives': ul('Long context for small libraries.'), 'tradeoffs': 'Retrieval misses.', 'validation': 'Recall at k.', 'monitoring': 'Tokens per answer.',
         'interview': '"Long context is a tool, not an index."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is RAG?', 'Two steps.', 'Retrieve relevant passages, then have a model answer from them, citing sources.', 'Foundations.', 'A model type.', 'Ignoring retrieval.', 'Retrieve then generate.'),
        Q(2, 'E', 'stages', 'Conceptual', 'List the stages of a RAG pipeline.', 'Pipeline.', 'Ingest, parse, chunk, embed, index, retrieve, generate, cite, evaluate.', 'Architecture.', 'Just a prompt.', 'Missing stages.', 'Data pipeline.'),
        Q(3, 'E', 'cite', 'Multiple choice', 'Why cite sources in RAG answers?', 'Trust.', 'So users can check answers and owners can fix wrong documents.', 'Trust.', 'Style.', 'Uncheckable answers.', 'Citations.', '#lab',
          options=['Users can verify answers and fix sources', 'It reduces tokens', 'It speeds retrieval', 'It is required by the index'], answer=0),
        Q(4, 'E', 'route', 'Conceptual', 'Which question is not for RAG: "how often are bearings greased" or "is P-101 running right now"?', 'Live data.', 'The live-state question; it needs a system tool.', 'Routing.', 'Both RAG.', 'Stale answers.', 'Route.', '#lab'),
        Q(5, 'I', 'k', 'Scenario', 'Top 3 and all documents give the same accuracy. Which do you choose?', 'Cost.', 'Top 3: same accuracy at about a quarter of the tokens, and fewer distractors as the library grows.', 'Context.', 'All documents.', 'Paying for nothing.', 'Small k.', '#lab'),
        Q(6, 'I', 'abstain', 'Scenario', 'The electricity question retrieves something with score 0.356. Why does the system still abstain?', 'Coverage.', 'No sentence covers the question\'s key words, so the answer check fails.', 'Abstention.', 'Bug.', 'Score-only thresholds.', 'Two signals.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Return the top-k chunks by cosine similarity with numpy.', 'Dot product.', "import numpy as np\ndef top_k(matrix, qvec, k=3):\n    scores = matrix @ qvec          # rows and qvec are unit length\n    order = np.argsort(-scores)[:k]\n    return [(float(scores[i]), int(i)) for i in order]", 'Retrieval.', 'Loop in Python.', 'Unnormalised vectors.', 'Normalise.', '#lab',
          output='10 of 10 gold documents in the top 3'),
        Q(8, 'I', 'coding2', 'Coding', 'Count runbooks that mention a term from metadata.', 'Filter.', "def count_by_metadata(docs, kind, term):\n    return sorted(d for d, k, t, body in docs if k == kind and term in f'{t} {body}')", 'Routing.', 'Top-k count.', 'Sampling.', 'Full scan.', '#lab',
          output="['rb-p101-vibration', 'rb-pump-trip']"),
        Q(9, 'A', 'when', 'Scenario', 'When would you not use RAG?', 'Fit.', 'Small stable knowledge that fits in a prompt; structured data (use SQL); live state (use tools); behaviour and format (prompts or fine-tuning).', 'Choice.', 'Always RAG.', 'Over-engineering.', 'Fit.', '#concepts'),
        Q(10, 'A', 'middle', 'Scenario', 'Why can more context reduce answer quality?', 'Distractors.', 'More irrelevant passages and weaker use of information in the middle of long contexts.', 'Context.', 'It cannot.', 'Stuffing.', 'Measure.', '#concepts'),
        Q(11, 'A', 'bad', 'Scenario', 'An answer is wrong but correctly cited. Whose problem is it?', 'Content.', 'Often the document is wrong or stale; route feedback to the content owner and fix the source.', 'Ownership.', 'The model.', 'Fixing prompts for bad data.', 'Owners.', '#concepts'),
        Q(12, 'A', 'conflict', 'Scenario', 'Two documents disagree on a greasing interval. What should the system do?', 'Conflicts.', 'Prefer the authoritative or newest source by metadata, show both if unclear, and flag the conflict to owners.', 'Quality.', 'Pick randomly.', 'Silent conflicts.', 'Metadata.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s knowledge assistant at a high level.', 'Components.', 'Sources and ingestion; parsing and chunking with metadata; embeddings; vector and keyword indexes; permission-aware retrieval; generation through a gateway with citations and abstention; routing to SQL and live tools; evaluation and monitoring; content ownership.', 'Synthesis.', 'Chatbot only.', 'No ownership.', 'Pipeline.', '#concepts'),
        Q(14, 'X', 'value', 'Open-ended', 'How would you measure the value of the assistant?', 'Outcomes.', 'Time to answer during alarms, escalations avoided, answer accuracy on golden questions, usage and feedback.', 'Value.', 'Number of chats.', 'Vanity metrics.', 'Outcomes.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Managed RAG service or build your own?', 'Control.', 'Managed services speed up delivery; building gives control over parsing, chunking, permissions and evaluation. Either way keep raw documents and an evaluation set as your own (chapter 11).', 'Decision.', 'Always build.', 'Lock-in.', 'Own the data.', '#concepts'),
    ],
    'mistakes': [
        M('Treating RAG as a prompt', 'Demos are easy.', 'Pipeline problems surface in production.', 'Engineer the pipeline.', 'Prototypes.'),
        M('Sending everything', 'Simple.', 'Cost and distractors.', 'Top-k with measured recall.', 'Tiny libraries.'),
        M('Answering every question', 'Helpful.', 'Invented answers.', 'Abstain on weak evidence.', 'None.'),
        M('Counting with retrieval', 'One interface.', 'Wrong totals.', 'Route to metadata queries.', 'None.')],
    'decision': {'intro': 'Where should each question go?', 'rows': [
        ('Answer is in text', 'RAG with citations', 'Grounded.'),
        ('Counts, totals, lists', 'Metadata or SQL query', 'Complete.'),
        ('Current state', 'Live system tool', 'Fresh.'),
        ('Small fixed knowledge', 'In the prompt', 'Simple.')]},
    'assessment': {
        'quiz': [
            Z('Hit', 'Gold documents found in the top 3?', ['10 of 10', '8 of 10', '5 of 10', '3 of 10'], 'Retrieval.'),
            Z('Tok', 'Tokens per question with all documents?', ['518', '147', '47', '1,000'], 'Context cost.'),
            Z('Out', 'Out-of-scope questions answered at coverage 0.4?', ['0 of 2', '1 of 2', '2 of 2', 'Not tested'], 'Abstention.'),
            Z('Zero', 'Out-of-scope answered with coverage 0?', ['1 of 2', '0 of 2', '2 of 2', 'None'], 'Weak evidence.'),
            Z('Cnt', 'Runbooks mentioning P-101 by metadata?', ['2', '3', '1', '5'], 'Complete query.'),
            Z('Live', 'Route for "Is P-101 running right now?"', ['Live system tool', 'Retrieval', 'Metadata query', 'Fine-tuning'], 'Fresh state.')],
        'assignment': '<p>Pick a document collection you know. List 15 real questions, mark which are retrieval, metadata or live-system questions, and sketch the RAG pipeline with owners for each stage.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: questions and routes 4, pipeline 4, ownership 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['RAG is a data pipeline.', 'Retrieve, then answer from the passages.', 'Cite every answer.', 'Keep context small and measured.', 'Abstain on weak evidence.', 'Route counts and live state elsewhere.'],
        'terms': [('RAG', 'Retrieval-augmented generation.'), ('Chunk', 'Retrievable piece of a document.'), ('Top-k', 'Number of chunks retrieved.'), ('Abstention', 'Saying not found.'), ('Router', 'Sends questions to the right tool.')],
        'configs': [('k', 'rag.py run', 'Chunks retrieved'), ('min_score', 'rag.py answer', 'Retrieval threshold'), ('min_coverage', 'rag.py answer', 'Answer threshold'), ('route', 'rag.py', 'Question routing')],
        'practices': ['Golden question set.', 'Feedback to content owners.', 'Version every stage.', 'Log citations.'],
        'talking': ['Mostly data engineering.', 'Not found beats wrong.', 'RAG cannot count.']},
    'references': [
        {'title': 'Lewis et al.: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks', 'url': 'https://arxiv.org/abs/2005.11401', 'version': '2020', 'note': 'The original RAG paper.'},
        {'title': 'Gao et al.: Retrieval-Augmented Generation for Large Language Models: A Survey', 'url': 'https://arxiv.org/abs/2312.10997', 'version': '2023', 'note': 'Survey of RAG designs.'},
        {'title': 'Liu et al.: Lost in the Middle: How Language Models Use Long Contexts', 'url': 'https://arxiv.org/abs/2307.03172', 'version': '2023', 'note': 'Why more context is not always better.'},
        {'title': 'Anthropic: Contextual retrieval', 'url': 'https://www.anthropic.com/news/contextual-retrieval', 'version': '2024', 'note': 'Improving retrieval for RAG.'}],
}
