"""Chapter: Model selection, routing, open and proprietary models (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/model_routing (Python standard library).
Model profiles and outcomes in the lab are illustrative and simulated. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'model-selection-routing',
    'title': 'Model Selection and Routing: Open and Proprietary Models, Measured on Your Own Tasks',
    'description': 'Compare models by cost per correct answer and latency on an evaluation set, then route by '
                   'rules or cascades, fail over in outages and catch version regressions.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Model profiles are illustrative; provider fallback shown as an untested snippet.',
    'lab_minutes': 40,
    'prerequisites': ['Prompting, structured outputs and validation (this module).', 'Function and tool calling (this module).'],
    'objectives': [
        'Compare models on an evaluation set by accuracy, cost per correct answer and latency.',
        'Weigh open-weight against proprietary models: quality, cost, control, privacy and operations.',
        'Route by task type, or cascade from cheap to capable models using validation.',
        'Design failover for provider outages, and pin model versions.',
        'Check a new model version for regressions before switching.',
    ],
    'why': '<p>Fenwick Advisory runs four kinds of LLM task: classifying failure messages, extracting requirements, writing SQL and drafting architecture designs. Some engineers want the most capable model for everything; finance wants the cheapest. Both are guessing. The answer depends on the task mix, and only measurement on your own tasks settles it.</p>'
           '<p>The lab uses three illustrative model profiles (a small self-hosted open model, a medium API model and a large API model) and 160 evaluation tasks. Always-small costs 0.42 units per 1,000 tasks but is right only 48.7% of the time. Always-large is right 93.1% of the time at 18.75. Routing by task type reaches 85.0% at 13.20. A cascade (try small, escalate when validation fails, send design straight to large) reaches 87.5% at 13.28, but 9 wrong answers pass validation and stay on cheaper models. During a 30-request outage, failing over from large to medium keeps 146 correct answers instead of 120. A new version of the medium model improves SQL from 0.72 to 0.88 but drops extraction from 0.97 to 0.75, a regression an eval set catches before users do.</p>',
    'roles': ['AI Application Developer', 'Data Architect', 'ML Engineer', 'Engineering Manager'],
    'outcomes': ['A model comparison method.', 'Routing and cascade designs.', 'Failover and version-pinning practice.'],
    'concepts': {
        'simple': ul(
            '<strong>Proprietary model</strong>: used through a vendor API; you do not get the weights.',
            '<strong>Open-weight model</strong>: weights can be downloaded and run on your own infrastructure (licences vary).',
            '<strong>Routing</strong>: choosing which model handles each request.',
            '<strong>Cascade</strong>: try a cheaper model first, and escalate to a stronger one when the answer fails checks.'),
        'intermediate': '''
<p><strong>Measure, do not guess.</strong> Build an evaluation set of real tasks with expected answers or grading rules (chapter 8). Run each candidate model and record accuracy per task type, cost per task, cost per correct answer and latency percentiles. Public leaderboards help to shortlist; your own tasks decide.</p>
<p><strong>Cost per correct answer.</strong> A cheap model that is often wrong can cost more once retries, reviews and failures are counted. In the lab, the large model costs 45 times more per task than the small one but is right almost twice as often. For design work, where small is right 3% of the time, it is the only real choice.</p>
<p><strong>Open against proprietary.</strong> Open-weight models give control, data locality, fixed versions and no per-token fees, but you pay for GPUs, operations, scaling and safety work. API models give top quality, scale and new features, at per-token cost and with your data sent to a vendor under contract. Many platforms use both.</p>''',
        'advanced': '''
<p><strong>Routing strategies.</strong> Rules by task type are simple and predictable. A cascade spends extra only on hard cases, but it depends on validation: a wrong answer that passes the checks is never escalated. Learned routers predict which model will succeed from the request. Whatever the strategy, measure it on the same evaluation set.</p>
<p><strong>Latency.</strong> Bigger models are usually slower, and output length dominates time. A cascade adds the time of every model it tries. Use streaming for user-facing replies (chapter 9). For p95 targets, measure the whole route, not just one model.</p>
<p><strong>Failover.</strong> APIs have outages and rate limits. A fallback model or provider keeps the service up with lower quality, which is better than errors. Keep prompts portable behind one interface (chapter 11), test the fallback path regularly, and record which model served each request.</p>''',
        'architect': '''
<p><strong>Pin and test versions.</strong> Use exact model identifiers, not "latest" aliases, in production. Treat a model upgrade like a dependency upgrade: run the evaluation set, compare per task type, roll out gradually, and keep rollback possible. The lab\'s candidate improves SQL but would quietly break extraction.</p>
<p><strong>Effort and size are both levers.</strong> Many current models let you trade reasoning effort for cost and latency within one model. Test lower effort on the strongest model before building a multi-model cascade. One model is simpler to operate, and may match a cascade at similar cost.</p>
<p><strong>Governance.</strong> Record approved models per use case and data class (Module 13): which models may see personal data, which regions they run in, and who approved them. Routing must respect those rules, not just cost.</p>''',
    },
    'diagrams': [
        {'id': 'frontier', 'title': 'Accuracy against cost',
         'caption': 'Illustrative profiles on 160 tasks: routing and cascades sit between the extremes.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="fr-t fr-d" class="dg">
<title id="fr-t">Accuracy and cost per policy</title>
<desc id="fr-d">Always small 0.487 at 0.42 units. Always medium 0.738 at 4.69. Rules 0.850 at 13.20. Cascade 0.875 at 13.28. Always large 0.931 at 18.75.</desc>
<line class="dg-line" x1="50" y1="190" x2="620" y2="190"/><line class="dg-line" x1="50" y1="190" x2="50" y2="20"/>
<text class="dg-mut" x="520" y="210">cost per 1k tasks</text><text class="dg-mut" x="55" y="30">accuracy</text>
<circle class="dg-box" cx="60" cy="140" r="6"/><text class="dg-txt" x="70" y="145">small 0.487</text>
<circle class="dg-box" cx="190" cy="95" r="6"/><text class="dg-txt" x="200" y="100">medium 0.738</text>
<circle class="dg-box" cx="400" cy="75" r="6"/><text class="dg-txt" x="330" y="95">rules 0.850</text>
<circle class="dg-acc" cx="402" cy="68" r="6"/><text class="dg-txt" x="412" y="62">cascade 0.875</text>
<circle class="dg-box" cx="580" cy="55" r="6"/><text class="dg-txt" x="500" y="45">large 0.931</text></svg>'''},
        {'id': 'cascade', 'title': 'A validation cascade',
         'caption': 'Escalate only when checks fail; answers that pass checks but are wrong stay put.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="ca-t ca-d" class="dg">
<title id="ca-t">Cascade routing</title>
<desc id="ca-d">Request goes to the small model; if validation fails it goes to medium; if that fails it goes to large. Design tasks go straight to large.</desc>
<rect class="dg-box" x="20" y="40" width="130" height="45"/><text class="dg-txt" x="30" y="67">small-open</text>
<rect class="dg-box" x="230" y="40" width="130" height="45"/><text class="dg-txt" x="240" y="67">medium</text>
<rect class="dg-acc" x="440" y="40" width="130" height="45"/><text class="dg-txt" x="450" y="67">large</text>
<g class="dg-line"><line x1="150" y1="62" x2="230" y2="62"/><line x1="360" y1="62" x2="440" y2="62"/></g>
<text class="dg-mut" x="160" y="55">check fails</text><text class="dg-mut" x="370" y="55">check fails</text>
<text class="dg-mut" x="20" y="115">design tasks skip straight to large; 9 wrong answers passed checks</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare models and routing policies on an evaluation set, then test failover and a version change.',
        'setup': '<p>Python 3.10 or later; standard library only. Model profiles and outcomes are illustrative simulations. Replace them with measurements from your own evaluation runs.</p>',
        'steps': [
            '<strong>Run</strong> <code>python router_lab.py</code>. Which policy would you choose for a fixed budget of 10 units per 1,000 tasks?',
            '<strong>Change</strong> the SQL <code>checkable</code> rate to 0.95. How do cascade accuracy and cost move?',
            '<strong>Add</strong> a routing rule that sends SQL tasks with difficulty over 3.5 straight to large.',
            '<strong>Double</strong> the large model\'s price. Which policy wins on cost per correct answer now?',
            '<strong>Explain</strong> why the 9 escaped wrong answers matter more than the average accuracy.',
        ],
        'code': [
            tested('router.py: profiles, evaluation set, policies, failover, regression', 'model_routing/router.py'),
            tested('router_lab.py', 'model_routing/router_lab.py', 'model_routing/router_lab'),
            tested('test_router.py', 'model_routing/test_router.py'),
        ],
        'verify': ul('Large 0.931 at 18.75; cascade 0.875 at 13.28.', 'Failover: 146 correct instead of 120.', 'Candidate version: extraction 0.97 -> 0.75 flagged.'),
        'extend': ul('Add a per-request token budget and drop to medium when exceeded.', 'Replace simulated outcomes with real graded runs.'),
    },
    'scenarios': [
        {'id': 'sc-bill', 'title': 'Large model for everything', 'industry': 'Consulting', 'kind': 'Cost', 'context': 'One model for all tasks.', 'architecture': 'Single API model.', 'volume': '50,000 tasks a month.',
         'problem': 'Bill too high.', 'symptoms': ul('Classification costs as much as design.'), 'impact': 'Budget pressure.',
         'investigation': ol('Cost by task type.', 'Eval each model per type.'), 'root_cause': 'No routing.', 'mitigation': 'Cap usage.',
         'solution': 'Route easy, checkable tasks to cheaper models; keep hard ones on the strongest.',
         'steps': ol('Eval per type.', 'Rules.', 'Monitor accuracy.'), 'code': snippet('Rules', '''ROUTE = {'classify': 'small', 'extract': 'medium', 'sql': 'medium', 'design': 'large'}''', 'python', 'illustrative'),
         'alternatives': ul('Lower effort on one model.'), 'tradeoffs': 'More moving parts.', 'validation': 'Eval set per type.', 'monitoring': 'Cost per correct answer.',
         'interview': '"Choose by cost per correct answer, per task type."'},
        {'id': 'sc-outage', 'title': 'Provider outage', 'industry': 'Consulting', 'kind': 'Resilience', 'context': 'Primary API down 40 minutes.', 'architecture': 'Single provider.', 'volume': 'All requests.',
         'problem': 'Assistant unavailable.', 'symptoms': ul('5xx errors.'), 'impact': 'Users blocked.',
         'investigation': ol('Error logs.'), 'root_cause': 'No fallback.', 'mitigation': 'Status page.',
         'solution': 'Fallback model behind the same interface; tested regularly; served-by logged.',
         'steps': ol('Interface.', 'Fallback.', 'Drill.'),
         'code': snippet('Fallback on server errors (untested)', '''import anthropic

client = anthropic.Anthropic()

def complete(messages):
    for model in ("claude-opus-5-5", "claude-sonnet-5-5"):       # primary, then fallback
        try:
            resp = client.messages.create(model=model, max_tokens=16000, messages=messages)
            log_served_by(model)
            return resp
        except anthropic.APIStatusError as e:
            if e.status_code < 500 and e.status_code != 429:
                raise                                             # a bad request will fail on any model
        except anthropic.APIConnectionError:
            pass
    raise RuntimeError("all models unavailable")''', 'python', 'untested'),
         'alternatives': ul('Second provider.'), 'tradeoffs': 'Prompt portability work.', 'validation': 'Failover drill.', 'monitoring': 'Served-by share.',
         'interview': '"Degraded answers beat no answers, if you log which model served them."'},
        {'id': 'sc-upgrade', 'title': 'The upgrade that broke extraction', 'industry': 'Consulting', 'kind': 'Versioning', 'context': 'Switched to a new model version.', 'architecture': '"latest" alias.', 'volume': 'All extraction.',
         'problem': 'Extraction quality fell.', 'symptoms': ul('More dead letters.'), 'impact': 'Manual work.',
         'investigation': ol('Compare versions on eval set.'), 'root_cause': 'Unpinned version; no regression test.', 'mitigation': 'Pin old version.',
         'solution': 'Pin exact versions; run eval per task type before switching; gradual rollout.',
         'steps': ol('Pin.', 'Eval.', 'Canary.'), 'code': snippet('Gate', '''if any(new[t] < old[t] - 0.02 for t in task_types): block_upgrade()''', 'python', 'illustrative'),
         'alternatives': ul('Route only improved task types to the new version.'), 'tradeoffs': 'Slower adoption.', 'validation': 'Eval gate.', 'monitoring': 'Accuracy by version.',
         'interview': '"A model upgrade is a dependency upgrade: test it."'},
    ],
    'questions': [
        Q(1, 'E', 'open', 'Conceptual', 'Open-weight versus proprietary model?', 'Weights.', 'Open-weight models can be downloaded and self-hosted; proprietary ones are used through a vendor API.', 'Foundations.', 'Open means free.', 'Ignoring licences.', 'Weights access.'),
        Q(2, 'E', 'route', 'Conceptual', 'What is routing?', 'Choice.', 'Choosing which model handles each request.', 'Foundations.', 'Networking.', 'One model always.', 'Per-request choice.'),
        Q(3, 'E', 'metric', 'Multiple choice', 'Which metric best compares models for a task?', 'Outcome.', 'Cost per correct answer on your own evaluation set.', 'Selection.', 'Price per token.', 'Leaderboards only.', 'Own eval.', '#lab',
          options=['Cost per correct answer on your tasks', 'Price per token', 'Parameter count', 'Leaderboard rank'], answer=0),
        Q(4, 'E', 'pin', 'Conceptual', 'Why pin model versions?', 'Stability.', 'Behaviour changes between versions; pinning makes upgrades deliberate and testable.', 'Operations.', 'Cost.', '"latest" aliases.', 'Pin and test.'),
        Q(5, 'I', 'cascade', 'Scenario', 'Why did 9 wrong answers stay on cheaper models in the cascade?', 'Validation.', 'They passed validation, so nothing triggered escalation; a cascade is only as good as its checks.', 'Routing.', 'Bug.', 'Trusting cascades blindly.', 'Strong checks.', '#lab'),
        Q(6, 'I', 'design', 'Scenario', 'Why send design tasks straight to the large model?', 'Checkability.', 'Design answers are hard to validate and small models rarely succeed (3%), so a cascade would waste calls and miss errors.', 'Routing.', 'Habit.', 'Cascading uncheckable tasks.', 'Route by checkability.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Compute cost per correct answer from results.', 'Ratio.', "def cost_per_correct(results):\n    correct = sum(r['correct'] for r in results)\n    return sum(r['cost'] for r in results) / max(correct, 1)", 'Metrics.', 'Average cost.', 'Ignoring wrong answers.', 'Divide by correct.', '#lab',
          output='large: 20.134 per 1,000 correct; small-open: 0.855'),
        Q(8, 'I', 'p95', 'Coding', 'Compute p95 latency of a list of latencies.', 'Percentile.', "from statistics import quantiles\ndef p95(xs):\n    return quantiles(sorted(xs), n=20)[18]", 'Latency.', 'Average.', 'Mean hides tails.', 'Percentiles.', '#lab',
          output='always large: 11.70 s'),
        Q(9, 'A', 'fallback', 'Scenario', 'What must be true for failover to work?', 'Portability.', 'Prompts and parsing work on the fallback model, it is tested regularly, limits are known, and served-by is logged.', 'Resilience.', 'Just a second key.', 'Untested fallback.', 'Drill it.', '#lab'),
        Q(10, 'A', 'selfhost', 'Scenario', 'When would you self-host an open model?', 'Constraints.', 'Strict data locality or offline needs, high steady volume, need for fixed versions or fine-tuning; with GPU and operations skills.', 'Choice.', 'Always cheaper.', 'Ignoring ops cost.', 'Fit and skills.', '#concepts'),
        Q(11, 'A', 'effort', 'Scenario', 'Before building a cascade, what simpler option should you test?', 'One model.', 'The strongest model at lower effort or a single mid-tier model; one model is simpler and may match at similar cost.', 'Design.', 'More models.', 'Premature complexity.', 'Measure simple first.', '#concepts'),
        Q(12, 'A', 'regress', 'Scenario', 'A new version is better overall but worse on extraction. What now?', 'Per type.', 'Do not switch extraction; route only improved task types, or fix prompts and re-test.', 'Versioning.', 'Switch all.', 'Average-only view.', 'Per-type decision.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design model routing for Fenwick.', 'Components.', 'One client interface; approved models per data class; evaluation set per task type; rules or cascade with validators; pinned versions; failover; metrics: accuracy, cost per correct, p95, served-by.', 'Synthesis.', 'Single model.', 'No eval.', 'Measured routing.', '#concepts'),
        Q(14, 'X', 'gov', 'Open-ended', 'How do data rules affect routing?', 'Policy.', 'Some data may only go to approved models or regions; routing must check data class before cost.', 'Governance.', 'Cost first.', 'Routing personal data anywhere.', 'Policy first.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'What evidence would you show leadership for a model choice?', 'Evidence.', 'Eval results per task type, cost per correct answer, latency percentiles, risk and data-handling review, operations plan and exit path.', 'Decision.', 'Vendor claims.', 'Benchmarks only.', 'Own evidence.', '#concepts'),
    ],
    'mistakes': [
        M('Choosing by leaderboard', 'Easy.', 'Wrong for your tasks.', 'Own evaluation set.', 'Shortlisting.'),
        M('Price per token only', 'Visible.', 'Ignores errors and retries.', 'Cost per correct answer.', 'None.'),
        M('Unpinned "latest" models', 'Auto-upgrades.', 'Silent regressions.', 'Pin and test.', 'Prototypes.'),
        M('No fallback', 'Simple.', 'Outages stop service.', 'Tested failover.', 'Non-critical tools.')],
    'decision': {'intro': 'Which routing approach for which situation?', 'rows': [
        ('Clear task types', 'Rules by type', 'Predictable.'),
        ('Checkable outputs, mixed difficulty', 'Cascade with validation', 'Saves cost.'),
        ('Hard to validate', 'Strongest model directly', 'Quality.'),
        ('Outages', 'Fallback behind one interface', 'Availability.')]},
    'assessment': {
        'quiz': [
            Z('Small', 'Always-small accuracy?', ['0.487', '0.738', '0.931', '0.875'], 'Cheap, often wrong.'),
            Z('Large', 'Always-large cost per 1k tasks?', ['18.75', '4.69', '0.42', '13.28'], 'Most capable.'),
            Z('Cas', 'Cascade accuracy?', ['0.875', '0.850', '0.931', '0.738'], 'Between.'),
            Z('Esc', 'Wrong answers that passed validation?', ['9', '0', '20', '40'], 'Unchecked errors.'),
            Z('Fail', 'Correct with failover?', ['146', '120', '160', '30'], 'Medium covers outage.'),
            Z('Reg', 'Candidate extraction accuracy?', ['0.75', '0.97', '0.88', '0.25'], 'Regression.')],
        'assignment': '<p>For an LLM feature you know, write the model selection plan: evaluation set, candidates (open and proprietary), metrics, routing approach, failover, version policy and data rules.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: eval and metrics 3, routing 3, failover and versions 2, governance 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Measure on your own tasks.', 'Cost per correct answer.', 'Cascades depend on checks.', 'Route uncheckable work to strong models.', 'Pin versions; test upgrades.', 'Fail over behind one interface.'],
        'terms': [('Open-weight', 'Downloadable weights.'), ('Routing', 'Per-request model choice.'), ('Cascade', 'Cheap first, escalate.'), ('Failover', 'Switch when primary fails.'), ('Version pinning', 'Exact model identifier.')],
        'configs': [('MODELS', 'router.py', 'Profiles'), ('TASK_TYPES', 'router.py', 'Difficulty and checkability'), ('policy_rules', 'router.py', 'Routing table'), ('outage', 'router.py', 'Failover window')],
        'practices': ['Eval set per task type.', 'Log served-by model.', 'Failover drills.', 'Approved models per data class.'],
        'talking': ['Measure, do not guess.', 'Cheap and wrong is expensive.', 'Upgrades need tests.']},
    'references': [
        {'title': 'Chen et al.: FrugalGPT', 'url': 'https://arxiv.org/abs/2305.05176', 'version': '2023', 'note': 'Cascades to cut LLM cost.'},
        {'title': 'Ong et al.: RouteLLM', 'url': 'https://arxiv.org/abs/2406.18665', 'version': '2024', 'note': 'Learned routing between models.'},
        {'title': 'Claude API: models overview', 'url': 'https://platform.claude.com/docs/en/about-claude/models/overview', 'version': 'current', 'note': 'Model identifiers and capabilities.'},
        {'title': 'Claude API: choosing a model', 'url': 'https://platform.claude.com/docs/en/about-claude/models/choosing-a-model', 'version': 'current', 'note': 'Selection guidance.'},
        {'title': 'Hugging Face Hub: models', 'url': 'https://huggingface.co/docs/hub/models', 'version': 'current', 'note': 'Open-weight models and model cards.'}],
}
