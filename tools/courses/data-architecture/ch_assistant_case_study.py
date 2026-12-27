"""Chapter: Case study: an enterprise knowledge assistant (Module 17).

Original case study. Tested code: tools/course_code/knowledge_assistant, which reuses tools/course_code/hybrid_search
(Python standard library). Architecture decision records and infrastructure excerpts appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'knowledge-assistant-case-study',
    'title': 'Case Study: Building Corvane Engineering\'s Knowledge Assistant',
    'description': 'Take a knowledge assistant from prototype to go-live in measured releases: retrieval, permissions, '
                   'abstention, gates and operations.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Decision records and infrastructure excerpts shown as untested snippets.',
    'lab_minutes': 60,
    'prerequisites': ['All earlier chapters of this module, in particular hybrid search, permission-aware retrieval and RAG evaluation.'],
    'objectives': [
        'Frame a knowledge assistant as a data product with users, sources, owners and service levels.',
        'Plan releases so that each one changes one thing and is judged by a scorecard.',
        'Set go-live gates for quality, safety (leaks, abstention) and cost.',
        'Write architecture decisions with options, evidence and consequences.',
        'Plan operations after go-live: sync, evaluation, monitoring and ownership.',
    ],
    'why': '<p>Corvane Engineering wants one assistant for runbooks, maintenance notes and manuals across five sites. Technicians need fast, correct answers with citations, and they must not see notes restricted to other sites. Leadership wants evidence before go-live, not a demo.</p>'
           '<p>The case study builds the assistant release by release on 600 notes and 127 questions, including 20 about fault codes that do not exist. Dense retrieval alone scores nDCG@10 0.295 and returns 437 notes users may not read. Adding keyword search lifts nDCG to 0.681 and reranking to 0.775, but leaks continue. The permission filter removes every leak (nDCG 0.894 on readable notes), and an abstention threshold of 1.0 refuses all 20 unknown codes without refusing any answerable question. Only that fifth release passes all four go-live gates. A threshold of 1.5 would refuse 37% of answerable questions.</p>',
    'roles': ['Data Architect', 'AI Application Developer', 'Engineering Manager', 'Product Owner'],
    'outcomes': ['A release plan with a scorecard per release.', 'Go-live gates and decision records.', 'An operating model after launch.'],
    'concepts': {
        'simple': ul(
            '<strong>Data product</strong>: the assistant has users, sources, an owner, service levels and a roadmap, like any data product.',
            '<strong>Release scorecard</strong>: the same measurements for every release: quality, leaks, abstention, cost.',
            '<strong>Go-live gate</strong>: a threshold a release must meet before users see it.',
            '<strong>Architecture decision record (ADR)</strong>: a short note of a decision, the options, the evidence and the consequences.',
            '<strong>Abstention threshold</strong>: the evidence level below which the assistant says it does not know.'),
        'intermediate': '''
<p><strong>Discovery first.</strong> Interview technicians, list their top questions by type (lookups by code, symptoms, procedures), list sources and their owners, and capture permission rules per source. Turn this into an evaluation set before writing pipeline code: 127 questions with readable relevant notes per user and 20 unanswerable ones.</p>
<p><strong>One change per release.</strong> v0 dense retrieval, v1 adds keyword search, v2 adds reranking, v3 adds the permission filter, v4 adds abstention. Each change has a hypothesis and a measured effect, so a regression points at its cause.</p>
<p><strong>Gates.</strong> Corvane\'s gates are leaks = 0, correct abstention at least 90%, false abstention at most 5% and nDCG@10 at least 0.85. Safety gates are absolute; quality gates are set with the users from what the evaluation set shows is achievable.</p>''',
        'advanced': '''
<p><strong>Order of work.</strong> In the lab, v3 (permissions) is what makes v0 to v2 shippable at all. In real projects, put permissions and the evaluation set into the first release even if retrieval is basic: retrofitting access control after users have seen restricted content is far more expensive than building it in.</p>
<p><strong>Thresholds from evidence.</strong> The abstention threshold sweep shows a cliff: 1.0 is safe, 1.5 refuses 37% of answerable questions. The lab\'s unanswerable questions (made-up fault codes) are easy to recognise; real ones are not, so tune on logged questions and review abstentions weekly.</p>
<p><strong>Decision records.</strong> Record why hybrid retrieval (identifier questions are 23% of traffic and dense fails them), why reranking depth 20 (quality against latency), why pre-filtering (post-filtering starved small sites), and what would make you revisit each decision.</p>''',
        'architect': '''
<p><strong>Reference architecture.</strong> Source connectors with ACL capture, a chunk store with hashes and versions, keyword and vector indexes in one engine, a retrieval service that verifies identity and applies filters, a reranker, a generation step behind an LLM gateway, an evaluation pipeline in CI, and observability with traces, drift alerts and cost reports. Each part has an owner.</p>
<p><strong>Operating model.</strong> Source owners keep documents current; the platform team runs sync, indexes and the gateway; the product owner runs the evaluation set and feedback triage; security reviews permission tests each release. A weekly review covers abstentions, feedback, drift alerts and cost.</p>
<p><strong>What to say to leadership.</strong> Report the scorecard, not anecdotes: quality per question type, zero leaks with the test method, abstention behaviour, latency and cost per 1,000 questions, and the risks still open with their mitigations.</p>''',
    },
    'diagrams': [
        {'id': 'releases', 'title': 'Five releases, one change each',
         'caption': 'nDCG@10 and leaks per release; only v4 passes all gates.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="ka-t ka-d" class="dg">
<title id="ka-t">Release progression</title>
<desc id="ka-d">v0 dense only: nDCG 0.295, 437 leaks. v1 hybrid: 0.681, 421 leaks. v2 rerank: 0.775, 422 leaks. v3 permission filter: 0.894, 0 leaks. v4 abstention: 0.894, 0 leaks, all unknown codes refused, go-live.</desc>
<rect class="dg-box" x="10" y="40" width="115" height="70"/><text class="dg-txt" x="20" y="62">v0 dense</text><text class="dg-mut" x="20" y="82">nDCG 0.295</text><text class="dg-mut" x="20" y="98">437 leaks</text>
<rect class="dg-box" x="140" y="40" width="115" height="70"/><text class="dg-txt" x="150" y="62">v1 hybrid</text><text class="dg-mut" x="150" y="82">0.681</text><text class="dg-mut" x="150" y="98">421 leaks</text>
<rect class="dg-box" x="270" y="40" width="115" height="70"/><text class="dg-txt" x="280" y="62">v2 rerank</text><text class="dg-mut" x="280" y="82">0.775</text><text class="dg-mut" x="280" y="98">422 leaks</text>
<rect class="dg-box" x="400" y="40" width="115" height="70"/><text class="dg-txt" x="410" y="62">v3 ACL filter</text><text class="dg-mut" x="410" y="82">0.894</text><text class="dg-mut" x="410" y="98">0 leaks</text>
<rect class="dg-acc" x="530" y="40" width="120" height="70"/><text class="dg-txt" x="540" y="62">v4 abstain</text><text class="dg-mut" x="540" y="82">0.894, 0 leaks</text><text class="dg-mut" x="540" y="98">GO</text>
<g class="dg-line"><line x1="125" y1="75" x2="140" y2="75"/><line x1="255" y1="75" x2="270" y2="75"/><line x1="385" y1="75" x2="400" y2="75"/><line x1="515" y1="75" x2="530" y2="75"/></g></svg>'''},
        {'id': 'reference', 'title': 'Reference architecture',
         'caption': 'Every box has an owner and a measurement.',
         'svg': '''<svg viewBox="0 0 660 200" role="img" aria-labelledby="kr-t kr-d" class="dg">
<title id="kr-t">Knowledge assistant reference architecture</title>
<desc id="kr-d">Sources with ACLs feed connectors and a chunk store with hashes. Keyword and vector indexes are built from it. A retrieval service verifies identity, filters by permissions, fuses and reranks. A gateway calls the model. Evaluation in CI and observability with drift and cost reports surround the system.</desc>
<rect class="dg-box" x="10" y="20" width="120" height="44"/><text class="dg-txt" x="20" y="40">sources + ACLs</text><text class="dg-mut" x="20" y="56">owners</text>
<rect class="dg-box" x="150" y="20" width="120" height="44"/><text class="dg-txt" x="160" y="40">chunk store</text><text class="dg-mut" x="160" y="56">hashes, versions</text>
<rect class="dg-box" x="290" y="20" width="120" height="44"/><text class="dg-txt" x="300" y="40">indexes</text><text class="dg-mut" x="300" y="56">keyword + vector</text>
<rect class="dg-acc" x="290" y="90" width="160" height="44"/><text class="dg-txt" x="300" y="110">retrieval service</text><text class="dg-mut" x="300" y="126">identity, filter, rerank</text>
<rect class="dg-box" x="470" y="90" width="80" height="44"/><text class="dg-txt" x="478" y="116">gateway</text>
<rect class="dg-box" x="570" y="90" width="80" height="44"/><text class="dg-txt" x="580" y="116">model</text>
<rect class="dg-box" x="10" y="150" width="300" height="40"/><text class="dg-txt" x="20" y="175">evaluation set + CI gates</text>
<rect class="dg-box" x="330" y="150" width="320" height="40"/><text class="dg-txt" x="340" y="175">traces, drift alerts, cost reports</text>
<g class="dg-line"><line x1="130" y1="42" x2="150" y2="42"/><line x1="270" y1="42" x2="290" y2="42"/><line x1="350" y1="64" x2="350" y2="90"/><line x1="450" y1="112" x2="470" y2="112"/><line x1="550" y1="112" x2="570" y2="112"/></g></svg>'''},
        {'id': 'threshold', 'title': 'The abstention cliff',
         'caption': 'False abstention on answerable questions by threshold.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="kt-t kt-d" class="dg">
<title id="kt-t">Abstention threshold sweep</title>
<desc id="kt-d">Thresholds 0.25, 0.5 and 1.0 refuse no answerable questions and all unknown codes. Thresholds 1.5 and 2.0 refuse 37.4% of answerable questions.</desc>
<text class="dg-txt" x="10" y="30">0.25 to 1.0</text><rect class="dg-acc" x="160" y="18" width="3" height="16"/><text class="dg-mut" x="170" y="31">0% false abstention, 100% unknowns refused</text>
<text class="dg-txt" x="10" y="75">1.5 to 2.0</text><rect class="dg-box" x="160" y="63" width="187" height="16"/><text class="dg-mut" x="355" y="76">37.4% false abstention</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build the assistant in five releases, score each one, sweep the abstention threshold and apply go-live gates.',
        'setup': '<p>Python 3.10 or later, standard library only. The lab reuses <code>hybrid.py</code> from the hybrid search chapter (corpus, BM25, dense retriever, fusion, reranker) and adds site-based ACLs, technicians from each site, unanswerable questions, an abstention rule and a scorecard. Relevance is judged only on notes the asking technician may read.</p>',
        'steps': [
            '<strong>Run</strong> <code>python assistant_lab.py</code>. Which release first passes the safety gates, and which the quality gate?',
            '<strong>Swap</strong> the order: add the permission filter to v0. How does the story for leadership change?',
            '<strong>Make</strong> 60% of notes site-restricted instead of 40%. Which metrics move?',
            '<strong>Add</strong> harder unanswerable questions (real pump ids with a symptom no note mentions). Re-tune the threshold.',
            '<strong>Add</strong> a cost column using the LLMOps chapter\'s prices and set a cost gate.',
        ],
        'code': [
            tested('assistant.py: ACLs, users, questions, releases and scorecard', 'knowledge_assistant/assistant.py'),
            tested('assistant_lab.py', 'knowledge_assistant/assistant_lab.py', 'knowledge_assistant/assistant_lab'),
            tested('test_assistant.py', 'knowledge_assistant/test_assistant.py'),
        ],
        'verify': ul('nDCG@10: 0.295, 0.681, 0.775, 0.894, 0.894 for v0 to v4.', 'Leaks: 437, 421, 422, 0, 0.',
                     'v4 abstains on 100% of unknown codes with 0% false abstention; threshold 1.5 gives 37.4% false abstention.', 'Only v4 passes all four gates.'),
        'extend': ul('Write the scorecard to a JSON file per release and fail CI when a gate regresses.', 'Add per-site reporting and a gate that no site falls below 0.8 nDCG.'),
    },
    'scenarios': [
        {'id': 'sc-discovery', 'title': 'Phase 1: discovery and the evaluation set', 'industry': 'Utilities', 'kind': 'Planning', 'context': 'Five sites, three document systems, 2,000 staff.', 'architecture': 'None yet; a vendor demo impressed leadership.', 'volume': '600,000 documents.',
         'problem': 'No agreed definition of "good answers".', 'symptoms': ul('Stakeholders cite different demo questions.', 'No list of sources or owners.'), 'impact': 'Risk of building for the demo, not the work.',
         'investigation': ol('Interview technicians at each site.', 'Sample help-desk tickets.', 'Inventory sources and permissions.'), 'root_cause': 'Requirements never written as measurable questions.', 'mitigation': 'Pause tool selection.',
         'solution': 'An evaluation set of real questions by type with relevant notes per user, unanswerable and restricted cases; gates agreed with users and security.',
         'steps': ol('Question collection.', 'Labelling.', 'Gate agreement.', 'Source inventory.'),
         'code': snippet('Evaluation record format (untested)', '''{"id": "q-0142", "type": "fault code", "asked_by_group": "site-harbour",
 "question": "what does fault E-6305 mean",
 "relevant_chunks": ["d214#2"], "reference_answer": "Bearing over-temperature on P-106",
 "must_abstain": false, "corpus_version": "2026-12-01"}''', 'json', 'untested'),
         'alternatives': ul('Start with a pilot site only.'), 'tradeoffs': 'Weeks of labelling before code.', 'validation': 'Users agree the set represents their work.', 'monitoring': 'Set refreshed monthly.',
         'interview': '"The evaluation set is the requirements document for an AI system."'},
        {'id': 'sc-release', 'title': 'Phase 2: releases and the leak review', 'industry': 'Utilities', 'kind': 'Delivery', 'context': 'v2 looked good in demos.', 'architecture': 'Hybrid retrieval with reranking, no permission filter.', 'volume': '127 test questions.',
         'problem': 'Security review found restricted harbour notes in answers to north staff.', 'symptoms': ul('422 leaked notes in the scorecard.', 'Demo users all had broad access.'), 'impact': 'Go-live blocked.',
         'investigation': ol('Run the scorecard with users from each site.', 'Trace leaked chunks to ACLs.'), 'root_cause': 'Permissions planned for later.', 'mitigation': 'Restrict pilot to shared documents.',
         'solution': 'Permission filter in the retrieval service from verified identity, leak tests per site in CI, and a rule that safety gates are built first in future projects.',
         'steps': ol('ACL capture.', 'Filter in search.', 'Leak tests.', 'Process change.'),
         'code': snippet('Architecture decision record (untested)', '''# ADR-007: Enforce document permissions in the retrieval service
Status: accepted (2026-11-14)
Context: v2 returned 422 notes users may not read; prompts are not a control.
Decision: retrieval service verifies the user's identity, expands groups, and pre-filters
          keyword and vector search by chunk ACLs. Live check on final candidates.
Consequences: +15 ms p95; ACL sync becomes a tier-1 job; leak tests gate every release.
Revisit if: a source cannot expose ACLs, or group counts exceed 500 per user.''', 'markdown', 'untested'),
         'alternatives': ul('Separate indexes per site.'), 'tradeoffs': 'Filter cost and ACL sync work.', 'validation': 'Leaks = 0 for users of every site.', 'monitoring': 'Daily ACL reconciliation.',
         'interview': '"Safety gates go in the first release, not the last."'},
        {'id': 'sc-operate', 'title': 'Phase 3: the first month live', 'industry': 'Utilities', 'kind': 'Operations', 'context': 'v4 live for all sites.', 'architecture': 'Reference architecture with gateway and monitoring.', 'volume': '600 questions a day.',
         'problem': 'Abstentions rose at one site in week three.', 'symptoms': ul('No-answer rate 6% at harbour, 1% elsewhere.', 'Feedback: "it never knows our pumps".'), 'impact': 'Harbour usage falling.',
         'investigation': ol('Group abstentions by topic.', 'Check source coverage.'), 'root_cause': 'Harbour\'s new manuals sat in a share not connected to sync.', 'mitigation': 'Manual upload of manuals.',
         'solution': 'Connect the share, add per-site coverage checks to onboarding, and alert on no-answer rate by site.',
         'steps': ol('Connector.', 'Coverage checklist.', 'Per-site alert.'),
         'code': snippet('Weekly review agenda (untested)', '''Weekly assistant review (30 min)
1. Scorecard on the frozen set: quality per type, leaks, abstention, latency, cost
2. Abstentions and thumbs-down sampled per site (10 each): cause and owner
3. Drift and sync alerts: open items
4. Source changes: new or retired systems, permission changes
5. Decisions to record as ADRs''', 'markdown', 'untested'),
         'alternatives': ul('Monthly review only.'), 'tradeoffs': 'Team time each week.', 'validation': 'Harbour no-answer rate back to baseline.', 'monitoring': 'Per-site dashboards.',
         'interview': '"Go-live starts the operating model; it does not end the project."'},
    ],
    'questions': [
        Q(1, 'E', 'product', 'Conceptual', 'Why treat a knowledge assistant as a data product?', 'Ownership.', 'It has users, sources, owners, service levels and a lifecycle; without ownership, sources go stale and quality decays.', 'Framing.', 'It is a chatbot.', 'Project mindset.', 'Owned product.'),
        Q(2, 'E', 'scorecard', 'Conceptual', 'What belongs on a release scorecard?', 'Dimensions.', 'Quality per question type, leaks, correct and false abstention, latency and cost.', 'Gates.', 'Demo feedback.', 'Quality only.', 'Quality, safety, cost.'),
        Q(3, 'E', 'onechange', 'Multiple choice', 'Why change one thing per release?', 'Attribution.', 'So each change in the scorecard can be attributed to its cause.', 'Delivery.', 'Faster delivery.', 'Bundling changes.', 'Attribution.', '#concepts',
          options=['To attribute scorecard changes to causes', 'Because tools require it', 'To reduce cost', 'To avoid testing'], answer=0),
        Q(4, 'E', 'adr', 'Conceptual', 'What does an architecture decision record contain?', 'Parts.', 'Context, the decision, options considered, evidence, consequences and when to revisit it.', 'Governance.', 'Only the decision.', 'No evidence.', 'Decision with reasons.'),
        Q(5, 'I', 'gates', 'Scenario', 'v3 has nDCG 0.894 and zero leaks but fails one gate. Which, and why does it matter?', 'Abstention.', 'Correct abstention is 0%: it answers questions about fault codes that do not exist, inventing explanations. v4 adds an abstention threshold.', 'Gates.', 'Ship v3.', 'Ignoring unknowns.', 'Abstention gate.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a go-live check from a scorecard dict.', 'Gates.', "def go_live(s):\n    gates = [s['leaks'] == 0, s['abstain_ok'] >= 0.9,\n             s['false_abstain'] <= 0.05, s['ndcg'] >= 0.85]\n    return all(gates), sum(gates)", 'Gates.', 'Averaging gates.', 'Soft safety gates.', 'All must pass.', '#lab',
          output='v4 + abstain below 1.0       GO  (4 of 4 gates)'),
        Q(7, 'I', 'threshold', 'Scenario', 'Why not set the abstention threshold at 2.0 to be safe?', 'Cliff.', 'It refuses 37.4% of answerable questions; users stop trusting a tool that says "I don\'t know" too often. Pick the threshold from the sweep with both error types.', 'Tuning.', 'Safer is always better.', 'One-sided tuning.', 'Both errors.', '#lab'),
        Q(8, 'I', 'order', 'Scenario', 'Your plan puts permissions in release 4. What do you change?', 'Safety first.', 'Move permissions and the evaluation set into the first release; demos with broad-access users hide leaks, and retrofitting costs more.', 'Planning.', 'Keep the plan.', 'Late safety.', 'Safety first.', '#concepts'),
        Q(9, 'A', 'leadership', 'Open-ended', 'How do you report readiness to leadership?', 'Evidence.', 'The scorecard against agreed gates, the test method for leaks, abstention behaviour, latency and cost per 1,000 questions, open risks with mitigations, and the operating model.', 'Communication.', 'Live demo.', 'Anecdotes.', 'Scorecard.', '#concepts'),
        Q(10, 'A', 'unknowns', 'Scenario', 'Real unanswerable questions are harder than made-up codes. How do you build them into the set?', 'Realism.', 'Take logged questions the knowledge base cannot answer (checked by reviewers), questions about retired equipment, and near-miss identifiers; re-tune the threshold on them.', 'Evaluation.', 'Synthetic only.', 'Easy negatives.', 'Logged negatives.', '#lab'),
        Q(11, 'A', 'owners', 'Architecture design', 'Assign owners for the assistant\'s parts.', 'RACI.', 'Source owners for content and ACLs; platform team for connectors, indexes, gateway; product owner for evaluation set, gates and feedback; security for permission tests; SRE for SLOs and incidents.', 'Operating model.', 'One team owns all.', 'No source owners.', 'Clear owners.', '#concepts'),
        Q(12, 'A', 'site', 'Debugging', 'One site\'s no-answer rate is six times the others. First steps?', 'Coverage.', 'Group abstentions by topic and source, check whether that site\'s documents are connected and synced, and check its ACL groups.', 'Operations.', 'Lower the threshold.', 'Global fixes.', 'Segment and check coverage.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the full assistant for Corvane with build plan and gates.', 'Plan.', 'Discovery and evaluation set; release 1 with connectors, ACL capture, hybrid retrieval, permission filter, abstention and scorecard; then reranking, multimodal sources and graph queries as measured releases; gates for leaks, abstention, quality, latency and cost; reference architecture with owners; weekly review and monthly set refresh.', 'Synthesis.', 'Big-bang launch.', 'No gates.', 'Measured releases.', '#concepts'),
        Q(14, 'X', 'buy', 'Technology selection', 'Build on components or buy a managed assistant product?', 'Fit.', 'Buy when sources, permissions and evaluation needs match the product\'s connectors and you can export evidence for the gates; build on components when you need custom permissions, identifiers, ranking or evaluation. Either way, own the evaluation set and gates.', 'Decision.', 'Always build.', 'Buying without evaluation.', 'Own the gates.', '#concepts'),
        Q(15, 'X', 'risk', 'Open-ended', 'List the top risks after go-live and their controls.', 'Register.', 'Stale or missing sources (sync and coverage alerts), permission drift (reconciliation, live check), invented answers (abstention and groundedness sampling), cost growth (routing, caching, reports), model changes (evaluation in CI, blue-green), loss of ownership (named owners, weekly review).', 'Risk.', 'None after launch.', 'No owners.', 'Controls per risk.', '#concepts'),
    ],
    'mistakes': [
        M('Building for the demo', 'Leadership enthusiasm.', 'Fails on real questions.', 'Evaluation set from real work.', 'None.'),
        M('Permissions late', 'Feels like plumbing.', 'Leaks, blocked go-live.', 'Safety gates in release 1.', 'Fully public content.'),
        M('Many changes per release', 'Speed.', 'Cannot attribute regressions.', 'One change, one scorecard.', 'Hotfixes.'),
        M('One-sided abstention tuning', 'Fear of wrong answers.', 'Refuses too much.', 'Sweep both error types.', 'Safety-critical answers.'),
        M('No operating model', 'Launch is the goal.', 'Quality decays.', 'Owners and weekly review.', 'Short pilots.')],
    'decision': {'intro': 'Which step next, given the scorecard?', 'rows': [
        ('Leaks above zero', 'Permission filter and leak tests', 'Safety gate first.'),
        ('Identifier questions fail', 'Add keyword search (hybrid)', 'Dense misses codes.'),
        ('Right notes ranked low', 'Rerank a short head', 'Joint reading of query and passage.'),
        ('Answers to unknown questions', 'Abstention threshold from a sweep', 'Both error types.'),
        ('Site-specific gaps after launch', 'Coverage checks and per-site alerts', 'Segmented monitoring.')]},
    'assessment': {
        'quiz': [
            Z('v0', 'Leaks in v0 (dense only, no filter)?', ['437', '0', '127', '20'], 'No permission filter.'),
            Z('v2', 'nDCG@10 after adding reranking?', ['0.775', '0.295', '0.894', '0.681'], 'Rerank top 20.'),
            Z('v3', 'Leaks after the permission filter?', ['0', '422', '20', '1'], 'Filter in search.'),
            Z('v4', 'Correct abstention in v4?', ['100%', '0%', '37%', '50%'], 'Threshold 1.0.'),
            Z('Cliff', 'False abstention at threshold 1.5?', ['37.4%', '0%', '5%', '100%'], 'Too strict.'),
            Z('Go', 'How many releases pass all four gates?', ['One (v4)', 'All', 'None', 'Two'], 'Only the last.')],
        'assignment': '<p>Write a delivery plan for a knowledge assistant in your organisation: discovery, evaluation set, release plan with one change each, gates, three ADRs, reference architecture with owners, and the first month\'s operating rhythm. Include the scorecard template you would use.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: evaluation and gates 3, releases and ADRs 3, architecture and owners 2, operations 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Evaluation set first: it is the requirements.', 'One change per release, one scorecard.', 'Safety gates (leaks, abstention) are absolute.', 'Tune thresholds with both error types.', 'Record decisions as ADRs.', 'Go-live starts the operating model.'],
        'terms': [('Scorecard', 'Fixed measurements per release.'), ('Gate', 'Threshold for go-live.'), ('ADR', 'Architecture decision record.'), ('False abstention', 'Refusing an answerable question.'), ('Operating model', 'Owners and rhythm after launch.')],
        'configs': [('retrieval', 'assistant.py Assistant', 'dense or hybrid'), ('rerank', 'assistant.py Assistant', 'Rerank depth'), ('acl', 'assistant.py Assistant', 'Permission filter'), ('abstain', 'assistant.py Assistant', 'Abstention threshold')],
        'practices': ['Scorecard in CI.', 'ADRs for key choices.', 'Weekly review with samples.', 'Per-site monitoring.'],
        'talking': ['The evaluation set is the specification.', 'Safety first, then quality.', 'Report evidence, not demos.']},
    'references': [
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'The ADR format.'},
        {'title': 'NIST AI Risk Management Framework', 'url': 'https://www.nist.gov/itl/ai-risk-management-framework', 'version': '1.0', 'note': 'Govern, map, measure, manage.'},
        {'title': 'OWASP Top 10 for Large Language Model Applications', 'url': 'https://owasp.org/www-project-top-10-for-large-language-model-applications/', 'version': '2025', 'note': 'Risks to test before go-live.'},
        {'title': 'Google SRE Workbook: Implementing SLOs', 'url': 'https://sre.google/workbook/implementing-slos/', 'version': '2018', 'note': 'SLOs and error budgets in practice.'},
        {'title': 'Zhamak Dehghani: Data Mesh principles', 'url': 'https://martinfowler.com/articles/data-mesh-principles.html', 'version': '2020', 'note': 'Data as a product with owners.'}],
}
