"""Chapter: Hallucinations and evaluation (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/llm_eval (Python standard library).
Model outputs in the lab are simulated with known failure types. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'hallucinations-evaluation',
    'title': 'Hallucinations and Evaluation: Measuring an LLM Feature Before You Trust It',
    'description': 'Build an evaluation set, detect unsupported claims, test LLM judges for bias, check whether a '
                   'difference is real and gate releases on the results.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Claude rubric judge shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['Prompting, structured outputs and validation (this module).', 'Fine-tuning or RAG (this module).'],
    'objectives': [
        'Explain the main kinds of hallucination and why fluent models produce them.',
        'Build an evaluation set with answerable and unanswerable questions.',
        'Use claim-level grounding checks and know what they miss.',
        'Use an LLM as a judge safely: rubric, reference, both orders.',
        'Decide whether a change is real with confidence intervals, and gate releases.',
    ],
    'why': '<p>Fenwick Advisory\'s assistant answers questions about pipelines from a context passage. The team rewrote the prompt and asked "is it better?". Reading ten answers felt better. The lab measures it properly on 72 questions, 12 of which cannot be answered from the context.</p>'
           '<p>The grounded prompt (v2) cuts the hallucination rate from 0.347 to 0.125, and a bootstrap interval of [-0.375, -0.083] shows the cut is real. Its gain in correct answers (+0.042) has an interval of [-0.083, +0.167], so 72 questions cannot show it. A grounding check catches 24 of 25 v1 hallucinations but misses "Users are very happy with it." and wrongly flags two correct answers written as "2 o\'clock". A judge asked only "which is better?" agrees with the truth on 6 of 36 pairs and changes its verdict when the order is swapped in 11 of them. Given the context, the reference answer and a rubric, the same judge agrees on 34 of 36.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'QA Engineer', 'Data Architect'],
    'outcomes': ['An evaluation set design.', 'Grounding checks and judge practice.', 'A release gate for LLM features.'],
    'concepts': {
        'simple': ul(
            '<strong>Hallucination</strong>: a fluent statement that is not supported by the sources or is false.',
            '<strong>Evaluation set</strong>: fixed questions with expected answers or grading rules, run on every change.',
            '<strong>Grounding check</strong>: verifying each claim in an answer against the source text.',
            '<strong>LLM-as-judge</strong>: using a model to grade outputs, guided by a rubric.'),
        'intermediate': '''
<p><strong>Kinds of hallucination.</strong> Wrong values (a number or name changed), invented answers when the information is missing, and extra claims added to a correct answer. Models predict likely text, not true text (chapter 1), so confident wording says nothing about correctness. Prompts that allow "not found", retrieval (chapter 7) and structured outputs reduce hallucinations but do not remove them.</p>
<p><strong>Build the evaluation set from real use.</strong> Include common questions, hard ones, edge cases, and questions the system should refuse or answer "not found". Label expected answers with domain experts. Keep it versioned like code and add every production failure to it.</p>
<p><strong>Grade cheaply first.</strong> Exact match, schema validation, number and name checks against the source, and citation checks are fast and deterministic. Use model judges for what they cannot check, such as relevance, completeness and tone.</p>''',
        'advanced': '''
<p><strong>Checks have errors too.</strong> The lab\'s grounding check catches claims with numbers and known names, misses vague claims ("most reliable pipeline at Fenwick"), and flags correct answers in a different format. Measure your graders against human labels before trusting their numbers.</p>
<p><strong>Judge biases.</strong> LLM judges are known to favour the first answer shown, longer answers, and answering over "not found". Give the judge the source, the reference answer and a rubric with scores; ask for reasons before the score; run both orders and treat disagreement as a tie; check agreement with human labels on a sample.</p>
<p><strong>Is the difference real?</strong> Small evaluation sets give noisy numbers. Resample the same items (paired bootstrap) to get an interval for the difference. If it includes zero, you have not shown an improvement: add items or keep the baseline.</p>''',
        'architect': '''
<p><strong>Release gates.</strong> Run the evaluation set in CI on every prompt, model or retrieval change (Module 15). Block releases that break thresholds set by risk: a public-facing financial answer needs a far lower hallucination limit than an internal draft helper. Report per task type, not just averages (chapter 6).</p>
<p><strong>Production evaluation.</strong> Offline sets miss new questions. Sample live traffic for review, collect user feedback, track not-found and citation rates, and feed failures back into the set. Store prompts, model versions, retrieved sources and outputs so any answer can be replayed.</p>
<p><strong>Ownership.</strong> Evaluation sets need owners, like data contracts (Module 14). Without them, sets go stale and gates become rubber stamps.</p>''',
    },
    'diagrams': [
        {'id': 'loop', 'title': 'The evaluation loop',
         'caption': 'Every change runs the set; every production failure joins it.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="lp-t lp-d" class="dg">
<title id="lp-t">Evaluation loop</title>
<desc id="lp-d">A change to a prompt, model or retrieval runs the evaluation set, which is graded by checks and judges, then a release gate decides; production failures are added back to the evaluation set.</desc>
<rect class="dg-box" x="10" y="40" width="110" height="45"/><text class="dg-txt" x="20" y="67">change</text>
<rect class="dg-box" x="150" y="40" width="110" height="45"/><text class="dg-txt" x="160" y="67">eval set</text>
<rect class="dg-box" x="290" y="40" width="140" height="45"/><text class="dg-txt" x="300" y="67">checks + judge</text>
<rect class="dg-acc" x="460" y="40" width="80" height="45"/><text class="dg-txt" x="472" y="67">gate</text>
<rect class="dg-box" x="560" y="40" width="70" height="45"/><text class="dg-txt" x="567" y="67">prod</text>
<g class="dg-line"><line x1="120" y1="62" x2="150" y2="62"/><line x1="260" y1="62" x2="290" y2="62"/><line x1="430" y1="62" x2="460" y2="62"/><line x1="540" y1="62" x2="560" y2="62"/>
<polyline points="595,85 595,125 205,125 205,85" fill="none"/></g>
<text class="dg-mut" x="300" y="142">failures added to the set</text></svg>'''},
        {'id': 'judge', 'title': 'Naive and rubric judges',
         'caption': 'Agreement with the true labels on 36 pairs where one answer is better.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="jd-t jd-d" class="dg">
<title id="jd-t">Judge agreement</title>
<desc id="jd-d">Naive judge agrees on 6 of 36 pairs with v1 first and 13 with v2 first; consistent across orders on 25. Rubric judge agrees on 34 in both orders.</desc>
<text class="dg-txt" x="20" y="45">naive, v1 first</text><rect class="dg-box" x="230" y="30" width="60" height="22"/><text class="dg-mut" x="300" y="46">6 / 36</text>
<text class="dg-txt" x="20" y="80">naive, v2 first</text><rect class="dg-box" x="230" y="65" width="130" height="22"/><text class="dg-mut" x="370" y="81">13 / 36</text>
<text class="dg-txt" x="20" y="115">rubric + reference</text><rect class="dg-acc" x="230" y="100" width="340" height="22"/><text class="dg-mut" x="580" y="116">34 / 36</text></svg>'''},
    ],
    'lab': {
        'goal': 'Evaluate two prompt versions on 72 questions, measure the checks and judges themselves, and gate a release.',
        'setup': '<p>Python 3.10 or later; standard library only. Model outputs are simulated with known failure types so every output has a true label. Fenwick Advisory is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python evalh_lab.py</code>. Which v1 problems does the grounding check miss, and which correct answers does it flag?',
            '<strong>Extend</strong> <code>unsupported</code> to normalise times ("2 o\'clock" to 02:00). Do the false alarms go away?',
            '<strong>Halve</strong> the evaluation set to 36 items. What happens to the bootstrap intervals?',
            '<strong>Remove</strong> the length preference from <code>naive_judge</code>. How does agreement change?',
            '<strong>Set</strong> the gate limit to 0.05. Which version passes, and what would you do next?',
        ],
        'code': [
            tested('evalh.py: items, simulated outputs, checks, bootstrap, judges, gate', 'llm_eval/evalh.py'),
            tested('evalh_lab.py', 'llm_eval/evalh_lab.py', 'llm_eval/evalh_lab'),
            tested('test_evalh.py', 'llm_eval/test_evalh.py'),
        ],
        'verify': ul('Hallucination rate 0.347 (v1) and 0.125 (v2).', 'Check: 24 caught, 1 missed, 2 false alarms on v1.', 'Naive judge 6/36; rubric judge 34/36.', 'Gate: v1 FAIL, v2 PASS.'),
        'extend': ul('Add a citation check that the cited passage contains the claim.', 'Add per-attribute results to find where v2 still fails.'),
    },
    'scenarios': [
        {'id': 'sc-vibes', 'title': 'It looks better', 'industry': 'Consulting', 'kind': 'Evaluation', 'context': 'Prompt rewritten; ten answers read by hand.', 'architecture': 'No evaluation set.', 'volume': '1,000 questions a day.',
         'problem': 'Release decided by impression.', 'symptoms': ul('Disagreement in review.', 'Complaints after release.'), 'impact': 'Regressions reach users.',
         'investigation': ol('Collect real questions.', 'Label expected answers.'), 'root_cause': 'No measurement.', 'mitigation': 'Roll back.',
         'solution': 'Versioned evaluation set, automatic checks, paired comparison with intervals, gate in CI.',
         'steps': ol('Build the set.', 'Checks.', 'Gate.'), 'code': snippet('Gate in CI', '''python run_eval.py --candidate prompts/v2.txt --baseline prompts/v1.txt --max-hallucination 0.15''', 'bash', 'illustrative'),
         'alternatives': ul('Human review on a sample.'), 'tradeoffs': 'Labelling effort.', 'validation': 'Intervals.', 'monitoring': 'Rates per release.',
         'interview': '"Ten examples are an anecdote; seventy-two with intervals are evidence."'},
        {'id': 'sc-judge', 'title': 'The judge that liked long answers', 'industry': 'Consulting', 'kind': 'Grading', 'context': 'LLM judge picks the better of two answers.', 'architecture': 'Pairwise judge, one order.', 'volume': 'Every release.',
         'problem': 'Judge favours verbose answers with invented extras.', 'symptoms': ul('Verdict flips when order swaps.'), 'impact': 'Worse prompt chosen.',
         'investigation': ol('Compare with human labels.', 'Swap orders.'), 'root_cause': 'No rubric, no reference, position and length bias.', 'mitigation': 'Human review.',
         'solution': 'Rubric judge with context and reference, structured scores, both orders, agreement checked against humans.',
         'steps': ol('Rubric.', 'Both orders.', 'Calibrate.'),
         'code': snippet('Claude rubric judge with structured output (untested)', '''import json
import anthropic

client = anthropic.Anthropic()
SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["unsupported_claims", "matches_reference", "score"],
          "properties": {"unsupported_claims": {"type": "array", "items": {"type": "string"}},
                         "matches_reference": {"type": "boolean"},
                         "score": {"type": "integer", "enum": [0, 1, 2]}}}

def grade(context, reference, answer):
    resp = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=2000,
        system="Grade the answer against the context and reference. List claims not supported by the context first, then score.",
        messages=[{"role": "user", "content": f"<context>{context}</context>\\n<reference>{reference}</reference>\\n<answer>{answer}</answer>"}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )
    return json.loads(next(b.text for b in resp.content if b.type == "text"))''', 'python', 'untested'),
         'alternatives': ul('Reference-based automatic checks only.'), 'tradeoffs': 'Judge cost.', 'validation': 'Agreement with humans.', 'monitoring': 'Order-flip rate.',
         'interview': '"Judge the judge before trusting it."'},
        {'id': 'sc-invent', 'title': 'Answers to questions with no answer', 'industry': 'Consulting', 'kind': 'Hallucination', 'context': 'Users ask for pipeline costs not in any document.', 'architecture': 'Chatty prompt.', 'volume': '5% of questions.',
         'problem': 'Assistant invents a monthly cost.', 'symptoms': ul('Numbers nobody recognises.'), 'impact': 'Budget decisions on invented data.',
         'investigation': ol('Add unanswerable questions to the set.'), 'root_cause': 'Prompt never allows "not found".', 'mitigation': 'Disable cost questions.',
         'solution': 'Grounded prompt allowing "not found", number grounding check, unanswerable items in the set.',
         'steps': ol('Prompt.', 'Check.', 'Measure abstention.'), 'code': snippet('Prompt line', '''If the context does not contain the answer, reply exactly: "The context does not say."''', 'text', 'illustrative'),
         'alternatives': ul('Retrieval with a threshold.'), 'tradeoffs': 'More not-found answers.', 'validation': 'Abstention on unanswerable items.', 'monitoring': 'Not-found rate.',
         'interview': '"Test what the system should refuse, not only what it should answer."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is a hallucination?', 'Unsupported.', 'A fluent statement not supported by the sources or not true.', 'Foundations.', 'A crash.', 'Trusting fluency.', 'Unsupported claim.'),
        Q(2, 'E', 'set', 'Conceptual', 'What is an evaluation set?', 'Fixed cases.', 'A versioned set of inputs with expected answers or grading rules, run on every change.', 'Foundations.', 'Training data.', 'Ad-hoc checks.', 'Versioned cases.'),
        Q(3, 'E', 'missing', 'Multiple choice', 'Why include unanswerable questions?', 'Refusal.', 'To measure whether the system says "not found" instead of inventing.', 'Coverage.', 'Padding.', 'Only happy paths.', 'Test refusals.', '#lab',
          options=['To test that it abstains instead of inventing', 'To increase the score', 'To train the model', 'They are not needed'], answer=0),
        Q(4, 'E', 'cheap', 'Conceptual', 'Which graders should run first?', 'Deterministic.', 'Cheap deterministic checks: schema, exact match, numbers and names against sources, citations.', 'Grading.', 'Judges for everything.', 'Expensive first.', 'Cheap first.'),
        Q(5, 'I', 'miss', 'Scenario', 'Why did the grounding check miss "Users are very happy with it."?', 'No anchors.', 'It contains no number or known name to check against the context; vague claims need a judge or human review.', 'Checks.', 'Bug.', 'Trusting one check.', 'Layered checks.', '#lab'),
        Q(6, 'I', 'fp', 'Scenario', 'Why was "runs at 2 o\'clock UTC" flagged?', 'Format.', 'The check compares literal numbers; "2" does not match "02:00". Normalise formats before comparing.', 'Checks.', 'It was wrong.', 'Literal matching.', 'Normalise.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Flag numbers in an answer that are not in the context.', 'Sets.', "import re\ndef new_numbers(answer, context):\n    nums = lambda t: set(re.findall(r'\\d+(?:[.,:]\\d+)*', t))\n    return sorted(nums(answer) - nums(context))", 'Grounding.', 'String equality.', 'Ignoring formats.', 'Set difference.', '#lab',
          output="['2023']"),
        Q(8, 'I', 'coding2', 'Coding', 'Run a pairwise judge in both orders and return a verdict or a tie.', 'Swap.', "def verdict(judge, a, b, ctx):\n    first = judge(a, b, ctx)\n    second = judge(b, a, ctx)\n    second = 'A' if second == 'B' else 'B'\n    return first if first == second else 'tie'", 'Judges.', 'One order.', 'Position bias.', 'Both orders.', '#lab',
          output='naive judge: same verdict in both orders on 25 of 36 pairs'),
        Q(9, 'A', 'ci', 'Scenario', 'Correct rate +0.042, interval [-0.083, +0.167]. Ship?', 'Interval.', 'The improvement is not shown; ship only on other grounds (the hallucination cut is real) or add items.', 'Statistics.', 'Yes, it is higher.', 'Ignoring noise.', 'Intervals.', '#lab'),
        Q(10, 'A', 'judge', 'Scenario', 'How do you make an LLM judge trustworthy?', 'Rubric.', 'Give it context, reference and a rubric; ask for reasons then a structured score; run both orders; measure agreement with human labels.', 'Judges.', 'Trust the model.', 'Unanchored judging.', 'Calibrate.', '#lab'),
        Q(11, 'A', 'threshold', 'Scenario', 'How do you set a hallucination limit for a gate?', 'Risk.', 'By use-case risk and cost of errors, with stakeholders; stricter for external or financial answers; reviewed over time.', 'Gates.', 'One number for all.', 'Arbitrary limits.', 'Risk-based.', '#concepts'),
        Q(12, 'A', 'prod', 'Scenario', 'Offline scores are good but users report errors. Why?', 'Coverage.', 'The set does not reflect live questions; sample production, collect feedback and add failures to the set.', 'Operations.', 'Users wrong.', 'Static sets.', 'Feed back.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design evaluation for Fenwick\'s assistant.', 'Components.', 'Versioned set with answerable and unanswerable items and owners; deterministic checks; rubric judge with both orders; paired bootstrap; CI gate by risk; production sampling and replay logs.', 'Synthesis.', 'Manual reading.', 'No gate.', 'End to end.', '#concepts'),
        Q(14, 'X', 'reduce', 'Open-ended', 'How do you reduce hallucinations architecturally?', 'Layers.', 'Ground in retrieved sources with citations; allow "not found"; constrain outputs with schemas; verify claims; route high-risk answers to review.', 'Design.', 'Bigger model only.', 'Single fix.', 'Layers.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Build or buy an evaluation platform?', 'Needs.', 'Start with a script and a versioned dataset in CI; adopt a platform when you need dashboards, human review workflows and tracing across teams, keeping data portable.', 'Tools.', 'Platform first.', 'Lock-in.', 'Start simple.', '#concepts'),
    ],
    'mistakes': [
        M('Judging by a few examples', 'Quick.', 'Noise looks like progress.', 'Evaluation set with intervals.', 'Early exploration.'),
        M('Trusting an uncalibrated judge', 'Scales.', 'Biased verdicts.', 'Rubric, both orders, human agreement.', 'None.'),
        M('Only answerable questions', 'Natural.', 'Invention goes unmeasured.', 'Include unanswerable items.', 'None.'),
        M('Averages only', 'Simple.', 'Hides failing task types.', 'Per-type results.', 'Single-task features.')],
    'decision': {'intro': 'Which grader for which property?', 'rows': [
        ('Format and fields', 'Schema validation', 'Exact.'),
        ('Numbers and names', 'Grounding check', 'Cheap.'),
        ('Relevance and completeness', 'Rubric judge', 'Needs judgement.'),
        ('High-stakes answers', 'Human review sample', 'Accountability.')]},
    'assessment': {
        'quiz': [
            Z('v1', 'v1 true hallucination rate?', ['0.347', '0.125', '0.733', '0.083'], 'Chatty prompt.'),
            Z('v2', 'v2 abstained when not in context?', ['0.833', '0.083', '0.100', '0.125'], 'Grounded prompt.'),
            Z('Miss', 'v1 hallucinations missed by the check?', ['1', '0', '2', '24'], 'Vague claim.'),
            Z('CI', 'Is the correct-rate gain shown?', ['No, interval includes zero', 'Yes', 'Only for v1', 'Cannot compute'], 'Noise.'),
            Z('Judge', 'Naive judge agreement with v1 first?', ['6 of 36', '34 of 36', '13 of 36', '25 of 36'], 'Biased.'),
            Z('Gate', 'Which version passes the gate?', ['v2 grounded', 'v1 chatty', 'Both', 'Neither'], 'Limit 0.15.')],
        'assignment': '<p>For an LLM feature you know, design its evaluation: set composition, graders per property, judge setup, statistics, gate thresholds and production feedback.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: set 3, graders and judge 3, statistics and gate 2, production loop 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Fluent is not true.', 'Include unanswerable questions.', 'Cheap checks first.', 'Measure your graders.', 'Judges: rubric, reference, both orders.', 'Intervals before claims.', 'Gate releases by risk.'],
        'terms': [('Hallucination', 'Unsupported statement.'), ('Grounding', 'Claims backed by sources.'), ('LLM-as-judge', 'Model grading outputs.'), ('Bootstrap', 'Resampling for intervals.'), ('Release gate', 'Thresholds blocking a release.')],
        'configs': [('PROFILES', 'evalh.py', 'Simulated behaviour'), ('unsupported', 'evalh.py', 'Grounding check'), ('rubric_judge', 'evalh.py', 'Anchored judge'), ('release_gate', 'evalh.py', 'Thresholds')],
        'practices': ['Version the evaluation set.', 'Add production failures.', 'Report per task type.', 'Store replayable traces.'],
        'talking': ['Judge the judge.', 'Not found beats invented.', 'Evidence needs intervals.']},
    'references': [
        {'title': 'Ji et al.: Survey of Hallucination in Natural Language Generation', 'url': 'https://arxiv.org/abs/2202.03629', 'version': '2022', 'note': 'Kinds and causes.'},
        {'title': 'Zheng et al.: Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena', 'url': 'https://arxiv.org/abs/2306.05685', 'version': '2023', 'note': 'Position and verbosity bias.'},
        {'title': 'Es et al.: Ragas: Automated Evaluation of Retrieval Augmented Generation', 'url': 'https://arxiv.org/abs/2309.15217', 'version': '2023', 'note': 'Faithfulness and relevance metrics.'},
        {'title': 'Claude API: define success criteria and build evaluations', 'url': 'https://platform.claude.com/docs/en/test-and-evaluate/develop-tests', 'version': 'current', 'note': 'Evaluation design.'},
        {'title': 'Claude API: reduce hallucinations', 'url': 'https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations', 'version': 'current', 'note': 'Prompt techniques.'}],
}
