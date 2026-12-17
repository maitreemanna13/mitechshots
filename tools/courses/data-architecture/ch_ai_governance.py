"""Chapter: Governance for AI applications and AI-generated data (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/ai_gov (Python standard library).
No real model is called; outputs are simulated. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'governance-for-ai',
    'title': 'Governing AI Applications and the Data They Generate',
    'description': 'Tier AI use cases by risk, stop RAG assistants leaking restricted documents, and govern '
                   'AI-generated data with provenance, gates and training exclusions.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Simulated model outputs. Risk tiers inspired by the EU AI Act; not legal advice.',
    'lab_minutes': 40,
    'prerequisites': ['RBAC, ABAC, row-level and column-level security (this module).', 'Classification, masking, tokenisation and encryption (this module).'],
    'objectives': [
        'Keep an inventory of AI use cases and tier them by risk.',
        'Attach the right controls to each tier.',
        'Make retrieval for AI assistants respect document permissions.',
        'Record provenance for AI-generated data and gate it before use.',
        'Keep unconfirmed generated data out of training sets.',
    ],
    'why': '<p>Harbour Bank has dozens of AI pilots: a staff policy assistant, a complaint summariser, an income extractor for loan applications, and a proposal to detect emotion on staff calls. Nobody knows the full list, which ones affect customers, or which data they read and write. AI is now a data governance problem: it reads governed data, and it creates data that others will trust.</p>'
           '<p>The lab tiers six use cases. The credit assistant is high risk (six controls) and emotion detection on staff calls is not allowed. A naive retriever gives a junior employee the salary-bands document and the counterparty watchlist; filtering by permission before ranking stops both leaks. An extraction model produces 500 incomes, 25 of them wrong. Range and confidence gates send 139 to underwriters and cut accepted errors to 9. Those 9 are confident and plausible, so accepted rows still need sampling. Only the 139 values confirmed by people go into the next training set.</p>',
    'roles': ['Data Architect', 'AI Risk Lead', 'ML Engineer', 'Data Governance Lead'],
    'outcomes': ['An AI inventory with tiers and controls.', 'A permission-aware retrieval design.', 'A provenance and gating pattern for generated data.'],
    'concepts': {
        'simple': ul(
            '<strong>AI inventory</strong>: a list of every AI use case, with its owner, purpose, data, model and risk tier.',
            '<strong>Risk tier</strong>: how much harm a use case could do, which decides the controls it needs.',
            '<strong>Permission-aware retrieval</strong>: an AI assistant only sees documents the user could open.',
            '<strong>Provenance</strong>: a record of where a value came from: which model, version and prompt, and how confident it was.'),
        'intermediate': '''
<p><strong>Tiering.</strong> Risk-based rules such as the EU AI Act treat some uses as prohibited (for example inferring emotions of employees at work), some as high risk (for example creditworthiness assessment of individuals), some as needing transparency, and the rest as minimal risk. Your policy, agreed with legal, maps each use case to a tier. In the lab, the credit assistant is high risk, the complaint summariser and fraud triage are limited risk, the staff policy assistant and marketing copy are minimal risk, and emotion detection on staff calls is not allowed.</p>
<p><strong>Controls per tier.</strong> High risk needs a documented risk assessment, human oversight of each decision, bias and accuracy testing, logging and traceability, model and data documentation, and an incident process. Limited risk needs disclosure, logging and evaluation. Minimal risk needs registration, so it is not forgotten.</p>
<p><strong>The data view.</strong> Each use case reads data (prompts, retrieved documents, features) and writes data (answers, extracted values, summaries). Both sides need the same governance as any pipeline: classification, access control, lineage, retention and quality.</p>''',
        'advanced': '''
<p><strong>Retrieval leaks.</strong> A RAG assistant that searches all documents and then answers will put restricted text into the prompt, and the model may repeat it. In the lab, a query about bonus pools returns the HR salary bands to a junior employee. Filter by the user\'s permissions before ranking, using the same groups as the source system, and keep the permission metadata in the vector index. Filtering the answer afterwards is too late.</p>
<p><strong>AI-generated data is data.</strong> Extracted incomes flow into affordability metrics. Tag every generated value with model, version, prompt version and confidence, so its lineage shows how much of a metric depends on generated input (72% of applications in the lab). Validate values (range checks) and send low-confidence ones to people. Gates reduce accepted errors from 25 to 9. The remaining 9 are confident and plausible, so sample accepted rows as well.</p>
<p><strong>Do not train on your own output.</strong> Generated values used as training data reinforce the model\'s own mistakes. Exclude generated rows from training sets unless a person has confirmed them, and use provenance tags to enforce that.</p>''',
        'architect': '''
<p><strong>Govern AI through the data platform.</strong> Register models and use cases in the catalogue next to the data they use (Unity Catalog can hold models, functions and vector search indexes as governed objects). Use the same tags, access policies and lineage. Log prompts and responses to governed tables with retention, masking PII where necessary.</p>
<p><strong>Evaluation as a control.</strong> Before release, and on every change of model, prompt or retrieval, run evaluation sets for accuracy, groundedness, harmful output and bias. Store results as evidence. For high-risk uses, human oversight must be real: reviewers need the information and authority to disagree.</p>
<p><strong>Ownership.</strong> Each use case has a business owner accountable for outcomes, a technical owner for the system, and a data owner for each input. The AI risk committee approves high-risk tiers and handles incidents. This fits the hybrid operating model from the first chapter.</p>''',
    },
    'diagrams': [
        {'id': 'rag', 'title': 'Filter before ranking',
         'caption': 'From the lab: the unfiltered retriever hands HR and risk documents to a junior employee.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rg2-t rg2-d" class="dg">
<title id="rg2-t">Permission-aware retrieval</title>
<desc id="rg2-d">Unfiltered: all documents are ranked and hr-101 salary bands reach the prompt. Filtered: documents are first limited to the user's groups, then ranked, so only the bonus policy reaches the prompt.</desc>
<rect class="dg-warn" x="20" y="20" width="280" height="150"/><rect class="dg-acc" x="340" y="20" width="280" height="150"/>
<g class="dg-txt"><text x="35" y="45">unfiltered</text><text x="355" y="45">filtered first</text></g>
<g class="dg-mut"><text x="35" y="75">rank all 6 documents</text><text x="35" y="100">top: hr-101 salary bands</text><text x="35" y="125">reaches ana's prompt</text><text x="35" y="150">leak</text>
<text x="355" y="75">ana's groups: all_staff</text><text x="355" y="100">rank 3 allowed documents</text><text x="355" y="125">top: pol-003 bonus policy</text><text x="355" y="150">no leak</text></g></svg>'''},
        {'id': 'gates', 'title': 'Gating AI-generated values',
         'caption': 'From the lab: 500 extracted incomes; gates send 139 to people and cut accepted errors from 25 to 9.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="gt-t gt-d" class="dg">
<title id="gt-t">Quality gates</title>
<desc id="gt-d">500 values pass a range check, which rejects 3, then a confidence check at 0.8, which sends 139 to human review and accepts 358, of which 9 are still wrong. Accepted rows carry provenance and are excluded from training.</desc>
<rect class="dg-box" x="20" y="55" width="110" height="50"/><text class="dg-txt" x="35" y="85">500 values</text>
<rect class="dg-box" x="160" y="55" width="120" height="50"/><text class="dg-txt" x="172" y="85">range check</text>
<rect class="dg-box" x="310" y="55" width="130" height="50"/><text class="dg-txt" x="322" y="85">confidence 0.8</text>
<rect class="dg-acc" x="470" y="20" width="150" height="45"/><text class="dg-txt" x="482" y="47">accept 358 (9 wrong)</text>
<rect class="dg-warn" x="470" y="95" width="150" height="45"/><text class="dg-txt" x="482" y="122">people: 139</text>
<text class="dg-mut" x="160" y="130">reject 3</text>
<line class="dg-line" x1="130" y1="80" x2="160" y2="80"/><line class="dg-line" x1="280" y1="80" x2="310" y2="80"/><line class="dg-line" x1="440" y1="75" x2="470" y2="42"/><line class="dg-line" x1="440" y1="85" x2="470" y2="117"/></svg>'''},
    ],
    'lab': {
        'goal': 'Tier AI use cases, fix a leaking retriever and gate AI-generated data with provenance.',
        'setup': '<p>Python 3.10 or later; standard library only. No model or API is called; outputs are simulated with a fixed seed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python aigov_lab.py</code>. Which use case would you review first?',
            '<strong>Add</strong> a use case "insurance pricing assistant" that affects customers. What tier does it get, and should it?',
            '<strong>Ask</strong> "litigation hold records" as ana and as a new legal user. Check the filter.',
            '<strong>Change</strong> the confidence threshold to 0.9. What happens to review volume and accepted errors?',
            '<strong>Write</strong> the provenance fields you would store with every generated value.',
        ],
        'code': [
            tested('aigov.py: tiers, retrieval, provenance and gates', 'ai_gov/aigov.py'),
            tested('aigov_lab.py', 'ai_gov/aigov_lab.py', 'ai_gov/aigov_lab'),
            tested('test_aigov.py', 'ai_gov/test_aigov.py'),
        ],
        'verify': ul('Credit assistant high (6 controls); emotion detection not allowed.', 'Unfiltered retrieval leaks hr-101 and risk-220 to ana; filtered leaks nothing.', 'Gates: 358 accepted (9 wrong), 139 to review, 3 rejected.', 'Training set: 139 human-confirmed rows only.'),
        'extend': ul('Store permission groups in a vector index on Databricks Free Edition and filter in the query.', 'Add a groundedness check: answers must cite retrieved document IDs.'),
    },
    'scenarios': [
        {'id': 'sc-leak', 'title': 'The assistant that knew the salary bands', 'industry': 'Banking', 'kind': 'Retrieval', 'context': 'Staff policy assistant indexed the whole intranet.', 'architecture': 'RAG over a shared index.', 'volume': '40,000 documents.',
         'problem': 'Junior staff got salary bands in answers.', 'symptoms': ul('Answers quoted HR documents.'), 'impact': 'Confidentiality breach.',
         'investigation': ol('Tested queries per user group.'), 'root_cause': 'No permission filter in retrieval.', 'mitigation': 'Removed HR from the index.',
         'solution': 'Store source permissions with each chunk and filter by the user\'s groups before ranking.',
         'steps': ol('Sync ACLs.', 'Filter first.', 'Test per group.'), 'code': snippet('Filter', '''docs = [d for d in DOCS if d.groups & user_groups]   # before ranking''', 'python'),
         'alternatives': ul('Separate indexes per audience.'), 'tradeoffs': 'ACL sync effort.', 'validation': 'Leak tests in CI.', 'monitoring': 'Retrieved-document audit.',
         'interview': '"If the user cannot open it, the model must not read it for them."'},
        {'id': 'sc-income', 'title': 'Confident and wrong', 'industry': 'Banking', 'kind': 'Generated data', 'context': 'Income extracted from payslips by a model.', 'architecture': 'Extraction pipeline to affordability.', 'volume': '500 applications a day.',
         'problem': 'Monthly income read as annual.', 'symptoms': ul('Some approvals with low affordability.'), 'impact': 'Credit risk.',
         'investigation': ol('Compared with underwriter checks.'), 'root_cause': 'No gates.', 'mitigation': 'Range and confidence gates.',
         'solution': 'Provenance on every value, gates, human review below threshold, and sampling of accepted values.',
         'steps': ol('Tag.', 'Gate.', 'Sample.'), 'code': snippet('Gate', '''reject if out of range; review if confidence < 0.8; else accept''', 'text'),
         'alternatives': ul('Human entry for high-value loans.'), 'tradeoffs': 'Review workload.', 'validation': 'Error rate in samples.', 'monitoring': 'Accepted error rate.',
         'interview': '"Gates catch the unsure; sampling catches the confident and wrong."'},
        {'id': 'sc-emotion', 'title': 'The emotion detector', 'industry': 'Banking', 'kind': 'Inventory', 'context': 'Contact centre proposed emotion scoring of staff.', 'architecture': 'Call analytics.', 'volume': 'All calls.',
         'problem': 'Use case in a prohibited category under the bank\'s policy.', 'symptoms': ul('Found during inventory.'), 'impact': 'Legal and trust risk.',
         'investigation': ol('Tiering.'), 'root_cause': 'No intake process.', 'mitigation': 'Stopped.',
         'solution': 'AI intake: every use case registered and tiered before building.',
         'steps': ol('Register.', 'Tier.', 'Approve or stop.'), 'code': snippet('Tier', '''domain == 'employment' and autonomy == 'decides' -> not allowed''', 'python'),
         'alternatives': ul('Call quality sampling by people.'), 'tradeoffs': 'Lost pilot.', 'validation': 'Inventory completeness.', 'monitoring': 'New use cases.',
         'interview': '"Register and tier before you build."'},
    ],
    'questions': [
        Q(1, 'E', 'inventory', 'Conceptual', 'What does an AI inventory record for each use case?', 'Fields.', 'Owner, purpose, users affected, data read and written, model and version, risk tier and controls.', 'Foundations.', 'Model list only.', 'Listing models without use cases.', 'Use case with owner, data, tier.'),
        Q(2, 'E', 'tier', 'Multiple choice', 'Which use case is high risk in the lab?', 'Credit.', 'The credit decision assistant: it affects individuals\' access to credit.', 'Tiering.', 'Marketing copy.', 'Tiering by technology.', 'Credit assistant.', '#lab',
          options=['Credit decision assistant', 'Marketing copy generator', 'Policy Q&A for staff', 'Complaint summariser'], answer=0),
        Q(3, 'E', 'prov', 'Conceptual', 'What is provenance for AI-generated data?', 'Origin.', 'A record of which model, version and prompt produced a value, when, and with what confidence.', 'Lineage.', 'Timestamp only.', 'Untagged generated values.', 'Model, version, prompt, confidence.'),
        Q(4, 'E', 'filter', 'Conceptual', 'When should a RAG assistant apply document permissions?', 'Order.', 'Before ranking and before anything reaches the prompt.', 'Security.', 'After answering.', 'Filtering answers.', 'Before retrieval ranking.'),
        Q(5, 'I', 'leak', 'Scenario', 'Why is filtering the answer after generation not enough?', 'Prompt.', 'Restricted text has already been sent to the model; it can be paraphrased, summarised or logged, and filters miss it.', 'Security.', 'Redaction.', 'Trusting output filters.', 'Too late.', '#concepts'),
        Q(6, 'I', 'gates', 'Scenario', 'Gates cut accepted errors from 25 to 9. What about the 9?', 'Sampling.', 'They are confident and plausible, so gates cannot see them; sample accepted rows against source documents and track the error rate.', 'Quality.', 'Lower threshold.', 'Assuming gates catch everything.', 'Sample accepted rows.', '#lab'),
        Q(7, 'I', 'training', 'Scenario', 'Why exclude AI-generated values from the next training set?', 'Feedback loop.', 'Training on the model\'s own unconfirmed output reinforces its mistakes; include only values confirmed by people.', 'ML.', 'Weight them lower.', 'Training on everything.', 'Avoid feedback loops.', '#concepts'),
        Q(8, 'I', 'coding', 'Coding', 'Write a retriever that filters by user groups before ranking by shared words.', 'Filter first.', "def retrieve(query, groups, docs, k=2):\n    allowed = [d for d in docs if d['groups'] & groups]\n    q = set(query.lower().split())\n    ranked = sorted(allowed, key=lambda d: -len(q & set(d['text'].lower().split())))\n    return [d['id'] for d in ranked[:k]]", 'Retrieval.', 'Vector search with filters.', 'Ranking before filtering.', 'Filter, then rank.', '#lab',
          output="retrieve('bonus pool and salary bands', {'all_staff'}, DOCS) -> ['pol-003', ...]"),
        Q(9, 'A', 'controls', 'Scenario', 'What controls does the credit assistant need?', 'High tier.', 'Risk assessment, human oversight of each decision, bias and accuracy testing, logging and traceability, model and data documentation, incident process.', 'Controls.', 'Disclosure only.', 'Treating it as a chatbot.', 'High-risk controls.', '#lab'),
        Q(10, 'A', 'metric', 'Scenario', 'An affordability metric uses 72% AI-generated incomes. What should its consumers know?', 'Lineage.', 'The share of generated input, the model and version, the gate settings and the sampled error rate, shown with the metric.', 'Transparency.', 'Nothing.', 'Hiding provenance.', 'Show provenance.', '#lab'),
        Q(11, 'A', 'logs', 'Configuration', 'How should prompts and responses be logged?', 'Governed tables.', 'To governed tables with retention, access control and PII masking, linked to model version and retrieved document IDs.', 'Operations.', 'Vendor logs only.', 'Logging raw PII forever.', 'Governed logs.', '#concepts'),
        Q(12, 'A', 'eval', 'Scenario', 'A new prompt version is ready. What must happen before release?', 'Evaluation.', 'Run the evaluation sets (accuracy, groundedness, harmful output, bias, leak tests), compare with the current version, store results as evidence, and get approval for high-risk use cases.', 'Release.', 'Spot checks.', 'Shipping prompt changes untested.', 'Evaluate and record.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s AI governance on its data platform.', 'Components.', 'AI intake and inventory with tiers; owners per use case; models, functions and vector indexes registered in Unity Catalog; permission-aware retrieval; provenance on generated data; gates and sampling; training exclusions; governed prompt logs; evaluation pipeline with evidence; AI risk committee in the hybrid operating model.', 'Synthesis.', 'Separate AI platform.', 'Governing models but not data.', 'AI governed as data.', '#concepts'),
        Q(14, 'X', 'oversight', 'Open-ended', 'What makes human oversight real rather than a rubber stamp?', 'Authority.', 'Reviewers see the inputs, model output, confidence and reasons; they have time and authority to disagree; disagreement rates are monitored; and automation bias is tested.', 'Judgement.', 'Sign-off box.', 'Approving everything.', 'Information and authority.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which platform features support AI governance on Databricks and AWS?', 'Stack.', 'Unity Catalog for models, functions and vector indexes with access control and lineage; inference tables or logging for requests; evaluation tooling; Bedrock Guardrails or similar for content filters; tags for provenance.', 'Tooling.', 'Separate AI tools.', 'Governance outside the platform.', 'Platform-native controls.', '#concepts'),
    ],
    'mistakes': [
        M('No AI inventory', 'Pilots move fast.', 'Unknown risk.', 'Intake and tiering.', 'None.'),
        M('Filtering answers instead of retrieval', 'Easier.', 'Leaks into prompts.', 'Filter before ranking.', 'None.'),
        M('Untagged generated data', 'Simpler pipeline.', 'Errors spread unseen.', 'Provenance on every value.', 'None.'),
        M('Training on own output', 'More data.', 'Reinforced mistakes.', 'Human-confirmed only.', 'None.')],
    'decision': {'intro': 'Which controls by tier?', 'rows': [
        ('Not allowed', 'Do not build', 'Policy.'),
        ('High risk', 'Assessment, oversight, testing, logs, documentation', 'Affects people materially.'),
        ('Limited risk', 'Disclosure, logging, evaluation', 'Transparency.'),
        ('Minimal risk', 'Register', 'Know it exists.')]},
    'assessment': {
        'quiz': [
            Z('Tier', 'Tier of emotion detection on staff calls?', ['Not allowed', 'High', 'Limited', 'Minimal'], 'Policy.'),
            Z('Leak', 'Which document leaks to ana?', ['hr-101', 'pol-003', 'pol-001', 'legal-9'], 'Salary bands.'),
            Z('Wrong', 'Wrong extracted incomes?', ['25', '9', '139', '3'], 'Of 500.'),
            Z('Rev', 'Sent to human review?', ['139', '358', '25', '3'], 'Below 0.8.'),
            Z('Acc', 'Wrong values accepted after gates?', ['9', '0', '25', '22'], 'Confident and plausible.'),
            Z('Train', 'Rows in the next training set?', ['139', '500', '358', '0'], 'Human-confirmed.')],
        'assignment': '<p>For one AI use case you know, write the inventory entry, tier it with reasons, list its controls, design permission-aware retrieval or input controls, and define provenance, gates and training rules for its outputs.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: inventory and tier 3, controls 2, retrieval or input design 2, output governance 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Inventory every use case.', 'Tier by harm.', 'Controls follow tier.', 'Filter before ranking.', 'Provenance on generated values.', 'Gate, sample, exclude from training.'],
        'terms': [('AI inventory', 'Register of AI use cases.'), ('Risk tier', 'Level of potential harm.'), ('RAG', 'Retrieval-augmented generation.'), ('Provenance', 'Origin of a value.'), ('Human oversight', 'People able to review and override.')],
        'configs': [('USE_CASES', 'aigov.py', 'Inventory'), ('DOCS', 'aigov.py', 'Documents and groups'), ('min_conf', 'aigov.gate', 'Confidence threshold')],
        'practices': ['Intake before build.', 'Leak tests in CI.', 'Sample accepted outputs.', 'Governed prompt logs.'],
        'talking': ['If the user cannot open it, the model must not read it for them.', 'Gates catch the unsure; sampling catches the confident and wrong.', 'Register and tier before you build.']},
    'references': [
        {'title': 'EU AI Act (Regulation (EU) 2024/1689), official text', 'url': 'https://eur-lex.europa.eu/eli/reg/2024/1689/oj', 'version': '2024', 'note': 'Risk-based rules; not legal advice.'},
        {'title': 'NIST AI Risk Management Framework', 'url': 'https://www.nist.gov/itl/ai-risk-management-framework', 'version': 'AI RMF 1.0', 'note': 'Govern, map, measure, manage.'},
        {'title': 'Databricks: manage model lifecycle in Unity Catalog', 'url': 'https://docs.databricks.com/aws/en/machine-learning/manage-model-lifecycle/', 'version': 'current', 'note': 'Models in Unity Catalog.'}],
}
