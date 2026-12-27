"""Chapter: Agentic RAG (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agentic_rag (Python standard library,
deterministic reader and planner stand-ins with a seeded slip rate). Framework examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agentic-rag',
    'title': 'Agentic RAG: Routing, Multi-Hop Retrieval and Abstention',
    'description': 'Compare one-shot RAG with an agent that routes to SQL, follows lineage across searches and '
                   'abstains without evidence.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Reader and planner simulated with deterministic stand-ins.',
    'lab_minutes': 35,
    'prerequisites': ['RAG and hybrid search (Module 17).', 'Agent planning patterns (this module).'],
    'objectives': [
        'Explain how agentic RAG differs from a single retrieve-then-generate call.',
        'Route questions to the right source: documents, SQL or nothing.',
        'Answer multi-hop questions by turning findings into follow-up queries.',
        'Use a sufficiency check so the system abstains instead of guessing.',
        'Weigh the extra calls and latency against the accuracy gained.',
    ],
    'why': '<p>One-shot RAG retrieves once with the user\'s words and answers from whatever comes back. That works when one passage holds the answer. It fails when the answer needs two passages linked by something only the first reveals, when the answer lives in a database rather than in documents, or when no source has it at all: vector search always returns something, and the model answers from it.</p>'
           '<p>The lab asks 22 questions about Corvane Engineering\'s data platform. One-shot RAG gets every single-hop question right but only 1 of 8 multi-hop, 0 of 4 counts and 0 of 4 unanswerable, with 15 confident wrong answers. An agent that routes counts to SQL, follows the lineage document to a second search, and checks that evidence names the right table answers 21 of 22 and abstains on the last, with no wrong answers, at 2.4 model calls per question instead of 1.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'Data Architect', 'Data Engineer'],
    'outcomes': ['An agentic RAG loop design.', 'Routing and sufficiency rules.', 'A cost and accuracy comparison.'],
    'concepts': {
        'simple': ul(
            '<strong>One-shot RAG</strong>: retrieve with the question, then generate an answer from the retrieved passages.',
            '<strong>Agentic RAG</strong>: an agent decides what to retrieve, from where, whether it has enough, and when to stop.',
            '<strong>Routing</strong>: sending a question to the right source, such as a document index, a SQL tool or an API.',
            '<strong>Multi-hop</strong>: a question whose answer needs a fact discovered in an earlier step.',
            '<strong>Abstention</strong>: answering "I could not find this" when the evidence does not support an answer.'),
        'intermediate': '''
<p><strong>Why one-shot fails on multi-hop.</strong> "Who owns the source table of gold.g02_churn?" retrieves the lineage document, which says it is built from silver.s03_accounts. The owner of silver.s03_accounts is in a different document that shares no words with the question. One-shot RAG answered with the owner of the gold table instead. The agent read the lineage, searched "Who owns silver.s03_accounts" and found network-ops.</p>
<p><strong>Routing.</strong> "How many meters are in the north region?" has no answer in documents; a FAQ mentions regions, which is enough for a one-shot model to produce a number. A router sends counts and aggregates to a SQL tool. When the router slipped in the lab, the agent found no supporting evidence and abstained instead of guessing.</p>
<p><strong>Sufficiency check.</strong> Before answering, the agent checks that retrieved evidence is about the entity asked and contains the requested fact. This single rule turned 4 confident wrong answers on unanswerable questions into 4 abstentions.</p>''',
        'advanced': '''
<p><strong>The loop.</strong> Plan (route and decompose), retrieve, read, decide: answer, follow up with a new query, switch source, or abstain. Bound it with a step budget. Common additions: query rewriting, sub-question decomposition up front, re-ranking, and citing the passage behind each claim.</p>
<p><strong>Cost and latency.</strong> The agent used 2.4 model calls and 1.2 searches per question on average: 2 for single-hop, 3 for multi-hop. Route simple questions to a fast path, cache retrieval results, and set budgets per question type.</p>
<p><strong>Evaluation by question type.</strong> Overall accuracy hides the story. Measure per type (single-hop, multi-hop, numeric, unanswerable) and count wrong answers separately from abstentions: a wrong answer is usually more costly than "I don\'t know".</p>''',
        'architect': '''
<p><strong>Sources as tools.</strong> Expose each knowledge source as a tool with a clear description: document search, lineage graph, metrics SQL, ticket search. Structured sources (lineage, metrics) often answer better than documents; agentic RAG lets the agent use both.</p>
<p><strong>Access control.</strong> Every source applies the user\'s permissions, as in Module 17. Follow-up queries must not escalate access: the agent searches as the user, not as a service account.</p>
<p><strong>When to stay one-shot.</strong> FAQ-style assistants with single-passage answers, strict latency targets and good abstention prompts do well with one-shot RAG. Move to agentic RAG when question logs show multi-hop, numeric or cross-source questions.</p>''',
    },
    'diagrams': [
        {'id': 'loop', 'title': 'Agentic RAG loop',
         'caption': 'Route, retrieve, check sufficiency, then answer, follow up or abstain.',
         'svg': '''<svg viewBox="0 0 680 170" role="img" aria-labelledby="ar-t ar-d" class="dg">
<title id="ar-t">Agentic RAG loop</title>
<desc id="ar-d">A question goes to a router that chooses SQL or document search. Document results go to a sufficiency check. If sufficient the agent answers with citations; if the evidence names a new entity it searches again; otherwise it abstains.</desc>
<rect class="dg-box" x="10" y="65" width="90" height="36"/><text class="dg-txt" x="20" y="88">question</text>
<rect class="dg-acc" x="125" y="65" width="80" height="36"/><text class="dg-txt" x="135" y="88">route</text>
<rect class="dg-box" x="235" y="15" width="110" height="36"/><text class="dg-txt" x="245" y="38">SQL tool</text>
<rect class="dg-box" x="235" y="115" width="110" height="36"/><text class="dg-txt" x="245" y="138">doc search</text>
<rect class="dg-acc" x="380" y="115" width="120" height="36"/><text class="dg-txt" x="390" y="138">sufficient?</text>
<rect class="dg-box" x="540" y="15" width="130" height="36"/><text class="dg-txt" x="550" y="38">answer + cite</text>
<rect class="dg-box" x="540" y="115" width="130" height="36"/><text class="dg-txt" x="550" y="138">abstain</text>
<line class="dg-line" x1="100" y1="83" x2="125" y2="83"/><line class="dg-line" x1="205" y1="83" x2="235" y2="33"/><line class="dg-line" x1="205" y1="83" x2="235" y2="133"/>
<line class="dg-line" x1="345" y1="133" x2="380" y2="133"/><line class="dg-line" x1="500" y1="125" x2="540" y2="35"/><line class="dg-line" x1="500" y1="133" x2="540" y2="133"/><line class="dg-line" x1="345" y1="33" x2="540" y2="33"/>
<path class="dg-line" d="M440 151 Q 400 168 300 151" fill="none"/><text class="dg-mut" x="330" y="166">new entity: search again</text></svg>'''},
        {'id': 'results', 'title': 'Accuracy by question type',
         'caption': '22 questions; the agent never answered wrongly.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">One-shot versus agentic RAG</title>
<desc id="rr-d">One-shot RAG: single-hop 100%, multi-hop 12%, numeric 0%, unanswerable 0%, 15 wrong answers, 1 call. Agentic RAG: single-hop 100%, multi-hop 100%, numeric 75%, unanswerable 100%, 0 wrong answers, 2.4 calls.</desc>
<rect class="dg-box" x="10" y="15" width="620" height="45"/><text class="dg-txt" x="20" y="35">one-shot</text><text class="dg-mut" x="20" y="52">single 100%, multi-hop 12%, numeric 0%, unanswerable 0%; 15 wrong; 1.0 call</text>
<rect class="dg-acc" x="10" y="72" width="620" height="45"/><text class="dg-txt" x="20" y="92">agentic</text><text class="dg-mut" x="20" y="109">single 100%, multi-hop 100%, numeric 75%, unanswerable 100%; 0 wrong; 2.4 calls</text></svg>'''},
    ],
    'lab': {
        'goal': 'Answer 22 questions with one-shot RAG and with an agentic loop, and compare accuracy by type, wrong answers and calls.',
        'setup': '<p>Python 3.10 or later, standard library only. Documents describe table ownership, landing times and lineage; region counts exist only in the warehouse (a dictionary standing in for SQL). Search is word overlap with an entity boost and always returns three documents, like vector search. The reader extracts facts with patterns; the planner slips 5% of the time when routing.</p>',
        'steps': [
            '<strong>Run</strong> <code>python arag_lab.py</code> and follow the two-step trace.',
            '<strong>Raise</strong> the agent\'s slip to 0.3. Do wrong answers appear, or only abstentions? Why?',
            '<strong>Add</strong> a three-hop question (owner of the source of the source) and extend the agent.',
            '<strong>Give</strong> one-shot RAG an abstention rule ("answer only if a passage names the table"). Which types improve?',
        ],
        'code': [
            tested('arag.py: knowledge base, search, one-shot and agent', 'agentic_rag/arag.py'),
            tested('arag_lab.py', 'agentic_rag/arag_lab.py', 'agentic_rag/arag_lab'),
            tested('test_arag.py', 'agentic_rag/test_arag.py'),
        ],
        'verify': ul('Multi-hop trace: two searches, answer network-ops.', 'One-shot: 32% overall, 15 wrong.',
                     'Agentic: 95% overall, 0 wrong, 2.4 calls, 1.2 searches.', 'Multi-hop costs 3 calls; others 2.'),
        'extend': ul('Add citations: return the document id behind each answer.', 'Cache searches and measure saved calls on repeated questions.'),
    },
    'scenarios': [
        {'id': 'sc-lineage', 'title': 'Who do I call?', 'industry': 'Utilities', 'kind': 'Multi-hop', 'context': 'Analysts asked an assistant who owns upstream sources of gold products.', 'architecture': 'One-shot RAG over the wiki.', 'volume': '400 questions a week.',
         'problem': 'Answers named the gold product owner, not the source owner.', 'symptoms': ul('Wrong teams paged.', 'Citations point to lineage pages.'), 'impact': 'Slow incident response.',
         'investigation': ol('Classify failing questions.', 'Inspect retrieved passages.'), 'root_cause': 'Multi-hop questions with one retrieval.', 'mitigation': 'Link owners on lineage pages.',
         'solution': 'Agentic loop with a lineage tool and an ownership tool; follow-up retrieval on discovered entities; citations.',
         'steps': ol('Lineage tool.', 'Agent loop.', 'Eval by type.'),
         'code': snippet('Follow-up retrieval on a discovered entity (untested)', '''lineage = tools.lineage(table=target)
source = lineage["upstream"][0]
owner_docs = tools.search_docs(f"owner of {source}", filter={"table": source})
answer = reader.answer(question, evidence=owner_docs, require_entity=source)''', 'python', 'untested'),
         'alternatives': ul('Denormalise owners into lineage docs.'), 'tradeoffs': 'More calls.', 'validation': 'Multi-hop accuracy.', 'monitoring': 'Hops per question.',
         'interview': '"If the first passage names the thing you need, search again for that thing."'},
        {'id': 'sc-numbers', 'title': 'Numbers from nowhere', 'industry': 'Retail', 'kind': 'Routing', 'context': 'A RAG assistant answered metric questions from documents.', 'architecture': 'Document index only.', 'volume': '1,000 users.',
         'problem': 'Plausible but invented numbers.', 'symptoms': ul('Numbers absent from any cited passage.', 'Different answers each time.'), 'impact': 'Bad decisions.',
         'investigation': ol('Check numbers against warehouse.', 'Inspect retrieval.'), 'root_cause': 'No route to the metrics source.', 'mitigation': 'Block numeric answers.',
         'solution': 'Router sends metric questions to a governed SQL or semantic-layer tool; answers include the query; documents only for definitions.',
         'steps': ol('Router.', 'Metrics tool.', 'Show query.'),
         'code': snippet('Routing by question type (untested)', '''route = router.classify(question)          # "metric", "definition", "ownership", "other"
if route == "metric":
    result = semantic_layer.query(router.to_metric_request(question))
    return answer_with_sql(result)
return rag_loop(question)''', 'python', 'untested'),
         'alternatives': ul('Text-to-SQL with review.'), 'tradeoffs': 'Router errors.', 'validation': 'Numbers match warehouse.', 'monitoring': 'Route distribution.',
         'interview': '"Counts come from the warehouse, not from paragraphs."'},
        {'id': 'sc-abstain', 'title': 'Confident about nothing', 'industry': 'Healthcare', 'kind': 'Abstention', 'context': 'A policy assistant always answered.', 'architecture': 'Top-5 vector search, answer.', 'volume': 'Clinical data staff.',
         'problem': 'Answers to questions with no policy coverage.', 'symptoms': ul('Citations unrelated to the question.', 'Users trusted the tone.'), 'impact': 'Compliance risk.',
         'investigation': ol('Sample unanswerable questions.', 'Check citations.'), 'root_cause': 'No sufficiency check; search always returns passages.', 'mitigation': 'Disclaimers.',
         'solution': 'Sufficiency check before answering: evidence must mention the entity and support the claim; otherwise abstain and suggest who to ask.',
         'steps': ol('Unanswerable test set.', 'Sufficiency rule.', 'Abstention UX.'),
         'code': snippet('Sufficiency gate (untested)', '''support = judge.supports(question=question, passages=evidence)   # entity match + claim support
if not support.sufficient:
    return {"answer": None, "message": "No policy covers this; ask the data governance office.",
            "searched": [p.id for p in evidence]}''', 'python', 'untested'),
         'alternatives': ul('Retrieval score threshold.'), 'tradeoffs': 'More "I don\'t know" answers.', 'validation': 'Abstention rate on unanswerable set.', 'monitoring': 'Abstentions over time.',
         'interview': '"Vector search always returns something; the system must decide if it is enough."'},
    ],
    'questions': [
        Q(1, 'E', 'define', 'Conceptual', 'What makes RAG "agentic"?', 'Decisions.', 'An agent decides what to retrieve, from which source, whether evidence suffices, and when to stop or abstain.', 'Foundations.', 'Using a bigger model.', 'Equating with RAG.', 'Agent controls retrieval.'),
        Q(2, 'E', 'multihop', 'Conceptual', 'What is a multi-hop question?', 'Chain.', 'One whose answer needs a fact discovered in an earlier retrieval, such as the owner of a table named in a lineage document.', 'Foundations.', 'A long question.', 'Single retrieval.', 'Follow-up needed.'),
        Q(3, 'E', 'route', 'Multiple choice', 'Where should "How many meters are in the north region?" go?', 'Source.', 'A SQL or metrics tool.', 'Routing.', 'Document index.', 'Answering from prose.', 'Warehouse.', '#lab',
          options=['A SQL or metrics tool', 'The document index', 'The model\'s memory', 'A web search'], answer=0),
        Q(4, 'E', 'abstain', 'Conceptual', 'Why is abstention valuable?', 'Cost.', 'A wrong confident answer usually costs more than "I could not find this".', 'Safety.', 'It is not.', 'Always answering.', 'Honesty.'),
        Q(5, 'I', 'vector', 'Scenario', 'Why did one-shot RAG answer unanswerable questions?', 'Always returns.', 'Search always returns top-k passages; without a sufficiency check the model answers from irrelevant ones.', 'Retrieval.', 'Bad embeddings.', 'Trusting top-k.', 'Sufficiency check.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the follow-up step that extracts a source table from a lineage passage and builds a new query.', 'Regex.', "import re\ndef follow_up(passages, want='owner'):\n    for p in passages:\n        m = re.search(r'built nightly from ([\\w.]+)', p['text'])\n        if m:\n            return f\"Who owns {m.group(1)}\" if want == 'owner' else f\"When does {m.group(1)} land\"\n    return None", 'Multi-hop.', 'Re-asking the same question.', 'No follow-up.', 'Entity to query.', '#lab',
          output='agent step 2: search "Who owns silver.s03_accounts"'),
        Q(7, 'I', 'cost', 'Scenario', 'Agentic RAG used 2.4 calls per question. How do you reduce that?', 'Fast path.', 'Route simple questions to a one-step path, cache searches, budget per type, and only loop when evidence is insufficient.', 'Cost.', 'Remove the agent.', 'Looping on everything.', 'Fast path.', '#lab'),
        Q(8, 'I', 'evaltype', 'Conceptual', 'Why evaluate per question type?', 'Hidden failures.', 'Overall accuracy hides failures on multi-hop, numeric and unanswerable questions; per-type scores show where to invest.', 'Evaluation.', 'Overall only.', 'One number.', 'Per type.'),
        Q(9, 'A', 'slip', 'Scenario', 'At a higher slip rate the agent abstains more but never answers wrongly. Why?', 'Gate.', 'The sufficiency check rejects evidence that does not name the right entity, so planning mistakes turn into abstentions instead of errors.', 'Design.', 'Luck.', 'No gate.', 'Fail safe.', '#lab'),
        Q(10, 'A', 'access', 'Architecture design', 'How do follow-up queries interact with access control?', 'As user.', 'Every hop runs with the user\'s permissions and filters; discovered entity names must not unlock sources the user cannot read.', 'Security.', 'Service account.', 'Escalation via hops.', 'User-scoped hops.', '#concepts'),
        Q(11, 'A', 'tools', 'Technology selection', 'Documents or a lineage graph for "who owns the source of X"?', 'Structured.', 'The lineage graph and ownership registry answer exactly; documents are a fallback.', 'Sources.', 'Documents only.', 'Ignoring structured sources.', 'Structured first.', '#concepts'),
        Q(12, 'A', 'cite', 'Conceptual', 'What should an agentic RAG answer include?', 'Trace.', 'The answer, the passages or queries behind each claim, and the steps taken, so users can verify.', 'Trust.', 'Answer only.', 'No citations.', 'Cite evidence.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a data-platform question assistant for 2,000 users.', 'Layers.', 'Router by type; tools for docs, lineage, ownership, metrics; agent loop with budget; sufficiency gate; citations; user-scoped access; per-type evaluation; caching; abstention UX.', 'Synthesis.', 'One-shot over wiki.', 'No routing.', 'Agentic with gates.', '#concepts'),
        Q(14, 'X', 'when', 'Technology selection', 'When is one-shot RAG the better choice?', 'Simplicity.', 'Single-passage questions, strict latency, good abstention prompt, and logs showing few multi-hop or numeric questions.', 'Selection.', 'Never.', 'Agentic everywhere.', 'Fit to question mix.', '#concepts'),
        Q(15, 'X', 'measure', 'Open-ended', 'Which metrics govern an agentic RAG system in production?', 'Scorecard.', 'Accuracy and abstention per type, wrong-answer rate, citations supported, hops and calls per question, latency, cost, and access denials.', 'Operations.', 'Thumbs up only.', 'Single metric.', 'Typed scorecard.', '#concepts'),
    ],
    'mistakes': [
        M('One retrieval for multi-hop questions', 'Simple pipeline.', 'Wrong entity answered.', 'Follow-up retrieval.', 'Denormalised docs.'),
        M('Numbers from documents', 'Single index.', 'Invented figures.', 'Route to SQL.', 'Published reports.'),
        M('No sufficiency check', 'Top-k always present.', 'Confident wrong answers.', 'Gate on entity and support.', 'None.'),
        M('Agent loop for every question', 'Uniform design.', 'Cost and latency.', 'Fast path for simple ones.', 'Low volume.'),
        M('Overall accuracy only', 'Easy metric.', 'Hidden failures.', 'Per-type evaluation.', 'Uniform questions.')],
    'decision': {'intro': 'Which RAG approach?', 'rows': [
        ('Single-passage FAQs', 'One-shot RAG with abstention', 'Fast and cheap.'),
        ('Lineage and ownership chains', 'Agentic multi-hop with structured tools', 'Follows entities.'),
        ('Metric questions', 'Route to SQL or semantic layer', 'Exact numbers.'),
        ('Questions outside coverage', 'Sufficiency gate and abstain', 'No guessing.'),
        ('Mixed question log', 'Router plus fast path plus agent loop', 'Cost where needed.')]},
    'assessment': {
        'quiz': [
            Z('One', 'One-shot overall accuracy?', ['32%', '95%', '100%', '12%'], 'Fails beyond single-hop.'),
            Z('Agent', 'Agentic overall accuracy?', ['95%', '100%', '32%', '75%'], 'One abstention.'),
            Z('Wrong', 'Wrong answers from the agent?', ['0', '15', '1', '4'], 'Gate.'),
            Z('Calls', 'Agent model calls per question?', ['2.4', '1.0', '3.0', '4.0'], 'Average.'),
            Z('Hop', 'Searches for a multi-hop question?', ['2', '1', '3', '0'], 'Follow-up.'),
            Z('Num', 'Searches for a numeric question?', ['0', '1', '2', '3'], 'SQL route.')],
        'assignment': '<p>Take 30 real questions from your team\'s chat, label each by type, and design the routing, tools, follow-up rules and sufficiency gate for an agentic RAG assistant. Estimate calls per question by type.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: labelling 2, routing and tools 3, gate 3, cost estimate 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Agentic RAG: the agent controls retrieval.', 'Route numbers to SQL.', 'Follow discovered entities.', 'Gate on sufficiency; abstain.', 'Evaluate per question type.', 'Fast path for simple questions.'],
        'terms': [('Routing', 'Choosing the source.'), ('Multi-hop', 'Answer needs chained facts.'), ('Sufficiency check', 'Evidence supports an answer.'), ('Abstention', 'Declining to answer.'), ('Fast path', 'One-step route for simple questions.')],
        'configs': [('k', 'search', 'Passages per search'), ('slip', 'agent', 'Planner error stand-in'), ('max_steps', 'agent', 'Hop budget'), ('REGIONS', 'arag.py', 'Warehouse stand-in')],
        'practices': ['Structured tools before documents.', 'Citations per claim.', 'User-scoped retrieval.', 'Unanswerable test set.'],
        'talking': ['Search always returns something.', 'Counts come from the warehouse.', 'Abstain rather than guess.']},
    'references': [
        {'title': 'Asai et al.: Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection', 'url': 'https://arxiv.org/abs/2310.11511', 'version': '2023', 'note': 'Retrieval on demand and self-critique.'},
        {'title': 'Trivedi et al.: Interleaving Retrieval with Chain-of-Thought Reasoning (IRCoT)', 'url': 'https://arxiv.org/abs/2212.10509', 'version': '2022', 'note': 'Multi-step retrieval for multi-hop questions.'},
        {'title': 'Yang et al.: HotpotQA', 'url': 'https://arxiv.org/abs/1809.09600', 'version': '2018', 'note': 'Multi-hop question answering benchmark.'},
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Routing and agent loops.'}],
}
