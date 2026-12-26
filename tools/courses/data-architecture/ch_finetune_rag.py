"""Chapter: Fine-tuning versus RAG (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/finetune_rag (Python standard library).
The three 'models' in the lab are simple simulations, not language models. Fenwick Advisory and its facts are fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'fine-tuning-vs-rag',
    'title': 'Fine-Tuning or RAG: Where Company Knowledge Should Live',
    'description': 'Decide between fine-tuning and retrieval: freshness, citations, abstention, access control and '
                   'cost, measured on a simulated company knowledge base.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Claude citations call and fine-tuning data format shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Embeddings and semantic search (this module).', 'Prompting, structured outputs and validation (this module).'],
    'objectives': [
        'Explain what fine-tuning changes and what retrieval-augmented generation (RAG) changes.',
        'Show why facts that change belong in retrieval, and behaviour and format in prompts or fine-tuning.',
        'Design abstention and citations so users can trust and check answers.',
        'Enforce document permissions at retrieval time.',
        'Compare the cost and operating effort of both approaches honestly.',
    ],
    'why': '<p>Fenwick Advisory wants an assistant that answers questions about its own platform standards: retention periods, refresh deadlines, approved tools, who to ask about personal data. One engineer proposes fine-tuning a model on the standards; another proposes retrieving the relevant document for each question. The choice decides how fast answers update, whether users can check them, and who can see what.</p>'
           '<p>The lab compares three simulated approaches on twelve facts. The fine-tuned stand-in answers all twelve when asked with its training wording but only six with new wording, and it answers wrongly rather than saying it does not know. When four facts change, it gives four stale answers until it is retrained. Retrieval answers nine with new wording, cites its source, gives zero wrong answers and abstains on three. It answers none of four out-of-scope questions, where the fine-tuned model answers all four. A confidential fact trained into the model reaches an analyst; retrieval with a permission filter does not show it.</p>',
    'roles': ['AI Application Developer', 'Data Architect', 'ML Engineer', 'Knowledge Manager'],
    'outcomes': ['A fine-tuning or RAG decision method.', 'Abstention and citation design.', 'Permission-aware retrieval.'],
    'concepts': {
        'simple': ul(
            '<strong>Fine-tuning</strong>: further training a model on your examples, so its weights change.',
            '<strong>RAG</strong>: retrieving relevant documents at question time and giving them to the model as context.',
            '<strong>Citation</strong>: the answer points to the document it came from.',
            '<strong>Abstention</strong>: the system says it could not find the answer instead of guessing.'),
        'intermediate': '''
<p><strong>What each changes.</strong> Fine-tuning changes how a model behaves: tone, format, labels, domain wording, following a house style. It is a weak and slow way to add facts: facts learned in weights cannot be cited, cannot be removed easily, and go stale as soon as the source changes. RAG leaves the model alone and changes what it reads, so an update to the knowledge base is visible on the next question.</p>
<p><strong>Generalisation.</strong> The lab\'s fine-tuned stand-in is a deliberate caricature: it memorises its training questions. Real fine-tuned models generalise better, but the pattern holds: knowledge injected by training is less reliable on new wording than knowledge supplied in context, and the model does not know what it does not know.</p>
<p><strong>Try prompting first.</strong> A clear system prompt with a few examples (chapter 4) solves many format and style needs without training. Fine-tune when prompting cannot reach the required quality, cost or latency on a stable task with enough examples.</p>''',
        'advanced': '''
<p><strong>Abstention is a design choice.</strong> RAG can answer "not found" when retrieval scores are weak. The threshold trades coverage for safety: in the lab, a threshold of 2.0 answers 11 of 12 in-scope questions but also answers 3 of 4 questions the knowledge base cannot answer; 2.5 answers 9 and wrongly answers none. Chapter 8 adds answer checking, which can do better than a single score threshold.</p>
<p><strong>Retrieval failures.</strong> Most RAG errors are retrieval errors: "PII" does not match "personal data", "pager rota" does not match "on-call rotation". Hybrid search, synonyms, query rewriting and better chunking (Module 17) fix most of them. Measure retrieval separately from answer quality.</p>
<p><strong>Combining them.</strong> A common mature design fine-tunes (or prompts) for behaviour and format and uses RAG for facts. The fine-tuned model learns how to answer; retrieval supplies what to answer.</p>''',
        'architect': '''
<p><strong>Permissions.</strong> A model cannot forget selectively. Anything in its training data can be extracted by anyone who can query it. Keep confidential or personal data out of training sets, and enforce document permissions in retrieval before ranking, using the user\'s identity (Module 13).</p>
<p><strong>Data rights and deletion.</strong> A deletion request or a retracted document is a re-index in RAG and a retrain in fine-tuning. Record training data lineage if you fine-tune.</p>
<p><strong>Cost and operations.</strong> The lab\'s token arithmetic gives similar monthly totals (21.0 against 20.4 units): RAG pays for extra context tokens on every question; fine-tuning pays for training runs, evaluation and model hosting, and for the people who run them. Cost rarely decides this; freshness, traceability and permissions usually do.</p>''',
    },
    'diagrams': [
        {'id': 'where', 'title': 'Where knowledge lives',
         'caption': 'Fine-tuning puts knowledge in the weights; RAG keeps it in documents read at question time.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="wh-t wh-d" class="dg">
<title id="wh-t">Fine-tuning compared with RAG</title>
<desc id="wh-d">Fine-tuning: training examples change the model weights, then the model answers without sources. RAG: the question retrieves permitted documents, the model answers from them and cites them.</desc>
<text class="dg-mut" x="20" y="25">Fine-tuning</text>
<rect class="dg-box" x="20" y="35" width="150" height="45"/><text class="dg-txt" x="30" y="62">training examples</text>
<rect class="dg-box" x="240" y="35" width="150" height="45"/><text class="dg-txt" x="250" y="62">changed weights</text>
<rect class="dg-box" x="460" y="35" width="160" height="45"/><text class="dg-txt" x="470" y="62">answer, no source</text>
<text class="dg-mut" x="20" y="115">RAG</text>
<rect class="dg-box" x="20" y="125" width="150" height="45"/><text class="dg-txt" x="30" y="152">question + user</text>
<rect class="dg-acc" x="240" y="125" width="150" height="45"/><text class="dg-txt" x="250" y="152">permitted docs</text>
<rect class="dg-box" x="460" y="125" width="160" height="45"/><text class="dg-txt" x="470" y="152">answer + citation</text>
<g class="dg-line"><line x1="170" y1="57" x2="240" y2="57"/><line x1="390" y1="57" x2="460" y2="57"/><line x1="170" y1="147" x2="240" y2="147"/><line x1="390" y1="147" x2="460" y2="147"/></g></svg>'''},
        {'id': 'results', 'title': 'Lab results',
         'caption': 'Simulated: new wording, a knowledge update, out-of-scope questions and a confidential fact.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Fine-tuned against RAG results</title>
<desc id="rs-d">New wording: fine-tuned 6 of 12 correct and 6 wrong; RAG 9 correct, 0 wrong, 3 abstained. After four facts change: fine-tuned 4 stale answers; RAG current. Out of scope: fine-tuned answers 4 of 4; RAG 0 of 4. Confidential fact: fine-tuned reveals it to an analyst; RAG does not.</desc>
<text class="dg-mut" x="200" y="20">fine-tuned</text><text class="dg-mut" x="430" y="20">RAG</text>
<text class="dg-txt" x="20" y="50">new wording</text><text class="dg-txt" x="200" y="50">6 right, 6 wrong</text><text class="dg-txt" x="430" y="50">9 right, 0 wrong, 3 not found</text>
<text class="dg-txt" x="20" y="80">4 facts change</text><text class="dg-txt" x="200" y="80">4 stale answers</text><text class="dg-txt" x="430" y="80">current, cited</text>
<text class="dg-txt" x="20" y="110">out of scope</text><text class="dg-txt" x="200" y="110">answers 4 of 4</text><text class="dg-txt" x="430" y="110">answers 0 of 4</text>
<text class="dg-txt" x="20" y="140">confidential</text><text class="dg-txt" x="200" y="140">leaks to analyst</text><text class="dg-txt" x="430" y="140">filtered</text>
<line class="dg-line" x1="20" y1="30" x2="620" y2="30"/></svg>'''},
    ],
    'lab': {
        'goal': 'Compare simulated fine-tuned and retrieval approaches on freshness, wording, abstention, permissions and cost.',
        'setup': '<p>Python 3.10 or later; standard library only. The "models" are simple stand-ins that show each approach\'s failure modes, not language models. Fenwick Advisory and its facts are fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python ftrag_lab.py</code>. Which fine-tuned misses are wording problems, and which are staleness?',
            '<strong>Add</strong> "PII" to the personal-data document text. Does RAG now answer the PII question?',
            '<strong>Change</strong> the threshold to 2.0 and list the wrong answers RAG now gives.',
            '<strong>Remove</strong> the permission filter in <code>Rag.scores</code>. What does the analyst see?',
            '<strong>Change</strong> <code>changes_per_month</code> to 30 in <code>cost_model</code>. How does the comparison move?',
        ],
        'code': [
            tested('ftrag.py: facts, base, fine-tuned and RAG stand-ins, evaluation', 'finetune_rag/ftrag.py'),
            tested('ftrag_lab.py', 'finetune_rag/ftrag_lab.py', 'finetune_rag/ftrag_lab'),
            tested('test_ftrag.py', 'finetune_rag/test_ftrag.py'),
        ],
        'verify': ul('Fine-tuned: 12 of 12 with training wording, 6 of 12 with new wording.', 'Four stale answers after the update.', 'RAG: 9 correct, 0 wrong, 3 abstained; 0 of 4 out-of-scope answered.', 'Analyst cannot see Project Heron through RAG.'),
        'extend': ul('Add synonyms or query rewriting and re-measure abstentions.', 'Add a second document that contradicts the first and decide which wins.'),
    },
    'scenarios': [
        {'id': 'sc-stale', 'title': 'The assistant quoted last quarter\'s standard', 'industry': 'Consulting', 'kind': 'Freshness', 'context': 'Model fine-tuned on standards in September.', 'architecture': 'Fine-tuned model, no retrieval.', 'volume': '400 questions a day.',
         'problem': 'Answers quote the old 90-day retention.', 'symptoms': ul('Users correct the assistant.', 'No source to check.'), 'impact': 'Wrong deletions planned.',
         'investigation': ol('Compare answers with current standards.', 'Check training date.'), 'root_cause': 'Facts in weights; standards changed.', 'mitigation': 'Banner: verify with the standards site.',
         'solution': 'Move facts to retrieval with citations; keep any fine-tuning for format only.',
         'steps': ol('Index standards.', 'Answer with citations.', 'Re-index on change.'),
         'code': snippet('Claude answer with document citations (untested)', '''import anthropic

client = anthropic.Anthropic()

def ask(question, passages):
    docs = [{"type": "document",
             "source": {"type": "text", "media_type": "text/plain", "data": p["text"]},
             "title": p["id"],
             "citations": {"enabled": True}} for p in passages]       # passages already permission-filtered
    return client.messages.create(
        model="claude-opus-5-5",
        max_tokens=2000,
        system="Answer only from the documents. If they do not contain the answer, say it was not found.",
        messages=[{"role": "user", "content": docs + [{"type": "text", "text": question}]}],
    )''', 'python', 'untested'),
         'alternatives': ul('Retrain monthly.'), 'tradeoffs': 'Extra context tokens.', 'validation': 'Answers match current docs.', 'monitoring': 'Citation rate, not-found rate.',
         'interview': '"Facts that change belong in retrieval."'},
        {'id': 'sc-leak', 'title': 'Confidential project in the training set', 'industry': 'Consulting', 'kind': 'Security', 'context': 'Partner notes were included in fine-tuning data.', 'architecture': 'Fine-tuned model for all staff.', 'volume': 'Whole firm.',
         'problem': 'Analyst asks about Project Heron and gets the target company.', 'symptoms': ul('Confidential name in answers.'), 'impact': 'Insider information exposed.',
         'investigation': ol('Search training data.', 'Probe the model.'), 'root_cause': 'No permissions inside weights.', 'mitigation': 'Withdraw the model.',
         'solution': 'Exclude restricted data from training; serve it through retrieval filtered by the user\'s groups.',
         'steps': ol('Classify training data.', 'Filter retrieval by identity.', 'Test with role probes.'),
         'code': snippet('Permission filter before ranking', '''allowed = [d for d in docs if d.access == "all" or d.access in user.groups]
ranked = rank(question, allowed)''', 'python', 'illustrative'),
         'alternatives': ul('Separate model per audience.'), 'tradeoffs': 'Identity plumbing.', 'validation': 'Role-based probe tests.', 'monitoring': 'Access-denied retrievals.',
         'interview': '"A model cannot forget per user; retrieval can filter per user."'},
        {'id': 'sc-format', 'title': 'House report format', 'industry': 'Consulting', 'kind': 'Behaviour', 'context': 'Assessments must follow a fixed structure and tone.', 'architecture': 'Prompted model.', 'volume': '2,000 reports a year.',
         'problem': 'Long prompt with examples; format drift on edge cases.', 'symptoms': ul('Sections out of order.'), 'impact': 'Editing time.',
         'investigation': ol('Measure format errors.', 'Collect approved examples.'), 'root_cause': 'Behaviour learned only from a few examples.', 'mitigation': 'Validator and retry.',
         'solution': 'Try structured outputs first; if still short, fine-tune on approved reports for format; keep facts in retrieval.',
         'steps': ol('Validator.', 'Examples.', 'Evaluate before and after.'),
         'code': snippet('One fine-tuning example (chat-style JSONL line, illustrative)', '''{"messages": [{"role": "system", "content": "Write a Fenwick assessment."},
              {"role": "user", "content": "<requirements>"},
              {"role": "assistant", "content": "## Context\\n...\\n## Options\\n...\\n## Recommendation\\n..."}]}''', 'json', 'illustrative'),
         'alternatives': ul('Structured outputs with a template.'), 'tradeoffs': 'Training and hosting effort.', 'validation': 'Format error rate.', 'monitoring': 'Validator failures.',
         'interview': '"Fine-tune for how to answer; retrieve what to answer."'},
    ],
    'questions': [
        Q(1, 'E', 'diff', 'Conceptual', 'Fine-tuning versus RAG in one sentence each?', 'Weights versus context.', 'Fine-tuning changes the model\'s weights with examples; RAG gives the model retrieved documents at question time.', 'Foundations.', 'Same thing.', 'Mixing them up.', 'Weights or context.'),
        Q(2, 'E', 'fresh', 'Conceptual', 'Which approach reflects a changed fact on the next question?', 'Re-index.', 'RAG, after the document is updated and re-indexed.', 'Freshness.', 'Fine-tuning.', 'Retraining for facts.', 'Retrieval.', '#lab'),
        Q(3, 'E', 'cite', 'Multiple choice', 'Which approach can cite its source?', 'Documents.', 'RAG, because it answers from identified documents.', 'Trust.', 'Fine-tuning.', 'Uncheckable answers.', 'Citations.', '#lab',
          options=['RAG', 'Fine-tuning', 'Neither', 'Only base models'], answer=0),
        Q(4, 'E', 'abstain', 'Conceptual', 'What is abstention and why does it matter?', 'Not found.', 'Saying the answer was not found instead of guessing; it prevents confident wrong answers.', 'Trust.', 'A failure.', 'Always answering.', 'Prefer not found.', '#lab'),
        Q(5, 'I', 'stale', 'Scenario', 'Four facts changed; the fine-tuned model gives four wrong answers. Why?', 'Snapshot.', 'Its knowledge is a training-time snapshot; it needs retraining to change.', 'Freshness.', 'Bug.', 'Expecting live facts.', 'Snapshot.', '#lab'),
        Q(6, 'I', 'threshold', 'Scenario', 'Lowering the RAG threshold from 2.5 to 2.0 gains two answers. What is the cost?', 'Out of scope.', 'Three out-of-scope questions get confident wrong answers.', 'Calibration.', 'No cost.', 'Tuning for coverage only.', 'Measure both.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Filter documents by user group before ranking.', 'Filter first.', "def permitted(docs, groups):\n    return [d for d in docs if d['access'] == 'all' or d['access'] in groups]", 'Security.', 'Filter after answering.', 'Post-filtering leaks.', 'Filter before.', '#lab',
          output="analyst: Project Heron not found; partners: 'Varde Analytics'"),
        Q(8, 'I', 'coding2', 'Coding', 'Return "not found" when the best retrieval score is below a threshold.', 'Threshold.', "def answer(ranked, threshold=2.5):\n    if not ranked or ranked[0][0] < threshold:\n        return None\n    return ranked[0][1]['value']", 'Abstention.', 'Always top-1.', 'Guessing.', 'Threshold.', '#lab',
          output='out-of-scope answered: 0 of 4 at 2.5; 3 of 4 at 2.0'),
        Q(9, 'A', 'when', 'Scenario', 'When is fine-tuning the right choice?', 'Behaviour.', 'Stable tasks needing consistent format, style or labels at lower cost or latency, with enough good examples, after prompting falls short.', 'Choice.', 'To add facts.', 'Fine-tuning for knowledge.', 'Behaviour.', '#concepts'),
        Q(10, 'A', 'combine', 'Scenario', 'How would you combine both?', 'Split.', 'Fine-tune or prompt for behaviour and format; use RAG for facts with citations and permissions.', 'Design.', 'Pick one.', 'All in weights.', 'How plus what.', '#concepts'),
        Q(11, 'A', 'miss', 'Scenario', 'RAG cannot answer "Who do I ask before using customer PII?" What fixes it?', 'Vocabulary.', 'Synonyms or query rewriting (PII to personal data), hybrid search, or adding the term to the document.', 'Retrieval.', 'Fine-tune.', 'Blaming the model.', 'Fix retrieval.', '#lab'),
        Q(12, 'A', 'delete', 'Scenario', 'A document must be withdrawn. Compare the work.', 'Remove.', 'RAG: delete and re-index. Fine-tuning: remove from data and retrain, and the old model may still hold it.', 'Data rights.', 'Same.', 'Forgetting weights.', 'Re-index.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Fenwick\'s standards assistant.', 'Components.', 'Indexed standards with owners; re-index on change; permission filter by user groups; hybrid retrieval; answer with citations; abstain below threshold; evaluation set; prompts or fine-tuning only for format.', 'Synthesis.', 'Fine-tune on everything.', 'No permissions.', 'Retrieval first.', '#concepts'),
        Q(14, 'X', 'cost', 'Open-ended', 'Is fine-tuning cheaper than RAG?', 'Depends.', 'Sometimes per query, since prompts are shorter; but training, evaluation, hosting and retraining add cost and effort. In the lab totals are similar (21.0 against 20.4 units).', 'Cost.', 'Always cheaper.', 'Ignoring operations.', 'Full cost.', '#lab'),
        Q(15, 'X', 'select', 'Technology selection', 'What evidence decides fine-tuning versus RAG?', 'Evidence.', 'How often facts change, need for citations, permission needs, evaluation results on new wording, format quality with prompting, total cost and team skills.', 'Decision.', 'Preference.', 'No evaluation.', 'Measured.', '#concepts'),
    ],
    'mistakes': [
        M('Fine-tuning to add changing facts', 'Feels like teaching.', 'Stale, uncitable answers.', 'Retrieval.', 'Stable domain vocabulary.'),
        M('No abstention', 'Wants an answer.', 'Confident wrong answers.', 'Threshold and answer checks.', 'None.'),
        M('Confidential data in training', 'Convenient.', 'Anyone can extract it.', 'Exclude; filter retrieval.', 'None.'),
        M('Blaming the model for retrieval misses', 'Visible output.', 'Wrong fix.', 'Measure retrieval separately.', 'None.')],
    'decision': {'intro': 'Where should each need be met?', 'rows': [
        ('Facts that change', 'RAG', 'Fresh and citable.'),
        ('Format, tone, labels', 'Prompting, then fine-tuning', 'Behaviour.'),
        ('Restricted knowledge', 'RAG with permission filter', 'Per-user access.'),
        ('Must be checkable', 'RAG with citations', 'Traceability.')]},
    'assessment': {
        'quiz': [
            Z('Wording', 'Fine-tuned correct with new wording?', ['6 of 12', '12 of 12', '9 of 12', '0 of 12'], 'Memorised wording.'),
            Z('Stale', 'Stale answers after the update?', ['4', '0', '12', '6'], 'Four facts changed.'),
            Z('RAG', 'RAG wrong answers at threshold 2.5?', ['0', '3', '6', '1'], 'Abstains instead.'),
            Z('Scope', 'Out-of-scope answered by fine-tuned?', ['4 of 4', '0 of 4', '2 of 4', '1 of 4'], 'Never abstains.'),
            Z('Leak', 'Who sees Project Heron through fine-tuning?', ['Everyone', 'Partners only', 'No one', 'Admins'], 'No permissions in weights.'),
            Z('Use', 'Best use of fine-tuning?', ['Format and behaviour', 'Changing facts', 'Permissions', 'Citations'], 'How to answer.')],
        'assignment': '<p>For a knowledge assistant you know, list each kind of knowledge and behaviour it needs, decide fine-tuning, prompting or retrieval for each, and specify citations, abstention and permissions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: placement 4, abstention and citations 3, permissions 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Fine-tuning changes behaviour.', 'RAG changes what the model reads.', 'Facts that change belong in retrieval.', 'Abstain rather than guess.', 'Filter permissions before ranking.', 'Most RAG errors are retrieval errors.'],
        'terms': [('Fine-tuning', 'Further training on examples.'), ('RAG', 'Retrieval-augmented generation.'), ('Abstention', 'Saying not found.'), ('Citation', 'Source of an answer.'), ('LoRA', 'Low-rank adapter fine-tuning.')],
        'configs': [('FACTS', 'ftrag.py', 'Knowledge base and questions'), ('threshold', 'ftrag.py Rag', 'Abstention cut-off'), ('access', 'ftrag.py FACTS', 'Permissions'), ('cost_model', 'ftrag.py', 'Token arithmetic')],
        'practices': ['Evaluate on new wording.', 'Measure retrieval separately.', 'Keep restricted data out of training.', 'Log citations.'],
        'talking': ['Fine-tune for how; retrieve for what.', 'A model cannot forget per user.', 'Not found beats wrong.']},
    'references': [
        {'title': 'Lewis et al.: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks', 'url': 'https://arxiv.org/abs/2005.11401', 'version': '2020', 'note': 'The original RAG paper.'},
        {'title': 'Ovadia et al.: Fine-Tuning or Retrieval? Comparing Knowledge Injection in LLMs', 'url': 'https://arxiv.org/abs/2312.05934', 'version': '2023', 'note': 'Empirical comparison.'},
        {'title': 'Hu et al.: LoRA: Low-Rank Adaptation of Large Language Models', 'url': 'https://arxiv.org/abs/2106.09685', 'version': '2021', 'note': 'Efficient fine-tuning.'},
        {'title': 'Hugging Face PEFT documentation', 'url': 'https://huggingface.co/docs/peft/index', 'version': 'current', 'note': 'Parameter-efficient fine-tuning library.'}],
}
