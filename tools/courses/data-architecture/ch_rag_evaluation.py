"""Chapter: RAG evaluation: retrieval, groundedness and citations (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/rag_eval (Python standard library).
An LLM judge prompt, a Ragas configuration and a CI gate appear as untested snippets. Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'rag-evaluation',
    'title': 'RAG Evaluation: Retrieval, Groundedness, Citations and Abstention',
    'description': 'Measure each stage of a RAG pipeline, check an automatic judge against exact labels, and compare '
                   'versions with confidence intervals.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Judge prompt, Ragas and CI gate shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Hybrid search and reranking (this module).', 'LLM evaluation basics (Module 16).'],
    'objectives': [
        'Separate retrieval metrics (recall@k, MRR) from generation metrics (groundedness, citation accuracy, correctness).',
        'Score abstention on unanswerable questions as its own metric.',
        'Calibrate an automatic (LLM) judge against labelled examples with agreement and Cohen\'s kappa.',
        'Compare two versions with a paired bootstrap interval and size the test set from it.',
        'Build an evaluation set that covers question types, unanswerable questions and permission cases.',
    ],
    'why': '<p>"The answers look good" is not evidence. A RAG pipeline can fail in retrieval (the right chunk never arrives), in generation (claims not supported by the context), in citation (the source shown does not say it) or by answering when it should say "I don\'t know". One overall score hides which of these went wrong.</p>'
           '<p>The lab scores two versions of Corvane Engineering\'s pipeline on 400 questions. Version 2 lifts recall@5 from 0.856 to 0.926 and correctness from 0.830 to 0.892. Both still invent values for about half of the questions about equipment that does not exist (abstention 0.545 and 0.515). An automatic groundedness judge agrees with exact labels 94% of the time (kappa 0.721) but passes 8 of 44 unsupported answers. The first 50 questions suggest v2 gains 0.180; all 400 give 0.062 with an interval about three times tighter.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'Data Scientist', 'Data Architect'],
    'outcomes': ['A stage-by-stage evaluation suite.', 'A calibrated automatic judge.', 'A release gate with confidence intervals.'],
    'concepts': {
        'simple': ul(
            '<strong>Retrieval metrics</strong>: did the chunks that hold the answer reach the context? recall@k and MRR.',
            '<strong>Groundedness (faithfulness)</strong>: is every claim in the answer supported by the retrieved context?',
            '<strong>Citation accuracy</strong>: does the cited chunk actually contain the claim it is attached to?',
            '<strong>Correctness</strong>: does the answer match the reference answer?',
            '<strong>Abstention</strong>: does the system say it does not know when the knowledge base has no answer?'),
        'intermediate': '''
<p><strong>Score stages separately.</strong> If recall@5 is low, generation cannot help: fix retrieval. If recall is high but groundedness is low, the model adds content from its own memory: tighten the prompt or the model. If groundedness is high but citation accuracy is low, the answer is right but points to the wrong source, which breaks trust and audits.</p>
<p><strong>Claim-level groundedness.</strong> Split the answer into atomic claims and check each one against the context. An answer with one supported and one invented claim is half grounded, not "mostly fine". In the lab, claims are structured facts, so the check is exact; in production an LLM or NLI model splits and checks claims.</p>
<p><strong>Unanswerable questions belong in the set.</strong> 10% of the lab\'s questions ask about equipment that does not exist. The right answer is an abstention; a system that never abstains can still score well on answerable questions.</p>''',
        'advanced': '''
<p><strong>LLM judges need calibration.</strong> Exact checks are rarely possible on free text, so teams use a model as judge. Label a sample by hand (or exactly, as in the lab), run the judge on the same sample and report agreement and Cohen\'s kappa, which corrects for agreement by chance. Look at the errors by type: the lab\'s judge passes 18% of unsupported answers, mostly ones that mention an entity present in the context. Re-calibrate when the judge model or prompt changes.</p>
<p><strong>Compare versions with intervals.</strong> Per-question scores are noisy. Use paired comparisons (same questions, both versions) and a bootstrap interval for the difference. With 50 questions the lab\'s interval is 0.28 wide and overstates the gain; with 400 it is 0.09 wide. The width falls roughly with the square root of the number of questions, so a gate that must detect a 2-point change needs thousands of questions or a narrower metric.</p>
<p><strong>Building the set.</strong> Sample real questions from logs, stratified by type (lookup, multi-hop, identifier, unanswerable, restricted). Record the gold supporting chunks, not just the answer text, so retrieval can be scored. Freeze the set per release and add new failures to it.</p>''',
        'architect': '''
<p><strong>Evaluation as a pipeline.</strong> Run the suite in CI for every change to prompts, models, chunking or retrieval settings, and store results per version. Block a release when a stage metric falls beyond its interval. Keep the evaluation set under version control with owners, like test code.</p>
<p><strong>Online signals.</strong> Offline sets cannot cover everything. Track citation clicks, thumbs up or down, abstention rate, "no results" rate, and a sampled groundedness judge on live traffic. Feed reviewed failures back into the offline set.</p>
<p><strong>Data governance.</strong> Evaluation sets contain real questions and retrieved content: apply the source permissions and retention rules, and test permission cases explicitly (a user who must not see a document asks for it; the right result is an abstention).</p>''',
    },
    'diagrams': [
        {'id': 'stages', 'title': 'What to measure at each stage',
         'caption': 'Each stage has its own metric, so a drop points at its cause.',
         'svg': '''<svg viewBox="0 0 660 140" role="img" aria-labelledby="re-t re-d" class="dg">
<title id="re-t">Evaluation by stage</title>
<desc id="re-d">Question to retrieval, measured by recall at k and MRR; context to generation, measured by groundedness; claims to citations, measured by citation accuracy; final answer measured by correctness and abstention.</desc>
<rect class="dg-box" x="10" y="20" width="110" height="40"/><text class="dg-txt" x="20" y="45">question</text>
<rect class="dg-acc" x="150" y="20" width="140" height="40"/><text class="dg-txt" x="160" y="45">retrieval</text>
<rect class="dg-acc" x="320" y="20" width="140" height="40"/><text class="dg-txt" x="330" y="45">generation</text>
<rect class="dg-acc" x="490" y="20" width="160" height="40"/><text class="dg-txt" x="500" y="45">answer + citations</text>
<text class="dg-mut" x="150" y="85">recall@k, MRR</text><text class="dg-mut" x="320" y="85">groundedness</text><text class="dg-mut" x="490" y="85">citation accuracy</text>
<text class="dg-mut" x="490" y="105">correctness, abstention</text>
<g class="dg-line"><line x1="120" y1="40" x2="150" y2="40"/><line x1="290" y1="40" x2="320" y2="40"/><line x1="460" y1="40" x2="490" y2="40"/></g></svg>'''},
        {'id': 'versions', 'title': 'Two versions, stage by stage',
         'caption': 'v2 improves retrieval and everything downstream, but not abstention.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rv-t rv-d" class="dg">
<title id="rv-t">Version comparison</title>
<desc id="rv-d">Recall at 5: 0.856 to 0.926. Groundedness: 0.881 to 0.933. Citation: 0.823 to 0.872. Correctness: 0.830 to 0.892. Abstention: 0.545 to 0.515.</desc>
<text class="dg-txt" x="10" y="25">recall@5</text><rect class="dg-box" x="140" y="14" width="342" height="12"/><rect class="dg-acc" x="140" y="27" width="370" height="12"/><text class="dg-mut" x="520" y="36">0.856 / 0.926</text>
<text class="dg-txt" x="10" y="57">grounded</text><rect class="dg-box" x="140" y="46" width="352" height="12"/><rect class="dg-acc" x="140" y="59" width="373" height="12"/><text class="dg-mut" x="520" y="68">0.881 / 0.933</text>
<text class="dg-txt" x="10" y="89">citation</text><rect class="dg-box" x="140" y="78" width="329" height="12"/><rect class="dg-acc" x="140" y="91" width="349" height="12"/><text class="dg-mut" x="520" y="100">0.823 / 0.872</text>
<text class="dg-txt" x="10" y="121">correct</text><rect class="dg-box" x="140" y="110" width="332" height="12"/><rect class="dg-acc" x="140" y="123" width="357" height="12"/><text class="dg-mut" x="520" y="132">0.830 / 0.892</text>
<text class="dg-txt" x="10" y="153">abstain</text><rect class="dg-box" x="140" y="142" width="218" height="12"/><rect class="dg-acc" x="140" y="155" width="206" height="12"/><text class="dg-mut" x="520" y="164">0.545 / 0.515</text></svg>'''},
        {'id': 'ci', 'title': 'Interval width and sample size',
         'caption': 'Paired bootstrap 95% interval for the change in correctness.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="rc-t rc-d" class="dg">
<title id="rc-t">Bootstrap intervals</title>
<desc id="rc-d">With 50 questions the change is +0.180 with interval +0.040 to +0.320. With 400 questions it is +0.062 with interval +0.018 to +0.110.</desc>
<line class="dg-line" x1="100" y1="90" x2="620" y2="90"/><text class="dg-mut" x="100" y="105">0</text><text class="dg-mut" x="590" y="105">+0.35</text>
<text class="dg-txt" x="10" y="35">50 q</text><rect class="dg-box" x="159" y="25" width="416" height="14"/><text class="dg-mut" x="250" y="20">+0.180 [+0.040, +0.320]</text>
<text class="dg-txt" x="10" y="72">400 q</text><rect class="dg-acc" x="127" y="62" width="136" height="14"/><text class="dg-mut" x="275" y="73">+0.062 [+0.018, +0.110]</text></svg>'''},
    ],
    'lab': {
        'goal': 'Score two pipeline versions stage by stage, calibrate an automatic judge, and compare versions with bootstrap intervals.',
        'setup': '<p>Python 3.10 or later, standard library only. The knowledge base holds 600 structured facts in 200 chunks. Pipeline outputs are simulated: retrieval finds the gold chunk with a set probability, the generator answers from context, cites a chunk (sometimes the wrong one), sometimes adds an extra fact, and invents a value when context is missing about half the time. Because claims are structured, every metric is exact; the automatic judge has known error rates so its agreement can be measured.</p>',
        'steps': [
            '<strong>Run</strong> <code>python rageval_lab.py</code>. Which stage limits v1 most?',
            '<strong>Set</strong> <code>hallucinate=0.0</code> for v2. How do groundedness, correctness and abstention change?',
            '<strong>Raise</strong> the judge\'s <code>miss_rate</code> to 0.6. How do agreement and kappa respond, and which one warns you first?',
            '<strong>Find</strong> the smallest number of questions whose interval excludes zero for this v1 and v2.',
            '<strong>Add</strong> a "restricted" question type where the right answer is an abstention because of permissions.',
        ],
        'code': [
            tested('rageval.py: knowledge base, questions, simulated pipeline, metrics, judge, agreement, bootstrap', 'rag_eval/rageval.py'),
            tested('rageval_lab.py', 'rag_eval/rageval_lab.py', 'rag_eval/rageval_lab'),
            tested('test_rageval.py', 'rag_eval/test_rageval.py'),
        ],
        'verify': ul('v1 against v2: recall@5 0.856 / 0.926, groundedness 0.881 / 0.933, citation 0.823 / 0.872, correctness 0.830 / 0.892, abstention 0.545 / 0.515.',
                     'Judge: agreement 0.936, kappa 0.721, 8 of 44 unsupported answers passed.',
                     'Correctness change: +0.180 [+0.040, +0.320] on 50 questions, +0.062 [+0.018, +0.110] on 400.'),
        'extend': ul('Add per-type reporting (identifier, multi-hop, unanswerable) and a release gate per type.', 'Replace the bootstrap with a sign test on per-question wins and losses and compare conclusions.'),
    },
    'scenarios': [
        {'id': 'sc-onenumber', 'title': 'The accuracy number that hid a retrieval bug', 'industry': 'Utilities', 'kind': 'Metrics design', 'context': 'A team tracked one "answer quality" score from an LLM judge.', 'architecture': 'Judge rates answers 1 to 5.', 'volume': '200 test questions.',
         'problem': 'A chunking change dropped quality, and nobody could say why.', 'symptoms': ul('Score fell from 4.1 to 3.7.', 'No stage metrics.'), 'impact': 'Two weeks spent tuning prompts.',
         'investigation': ol('Add gold chunk ids to test questions.', 'Measure recall@5 before and after the change.'), 'root_cause': 'The new chunker split tables; recall@5 fell from 0.91 to 0.74.', 'mitigation': 'Revert the chunker.',
         'solution': 'Stage metrics: retrieval, groundedness, citation, correctness, abstention; gold chunk ids in the set; CI gate per stage.',
         'steps': ol('Gold chunk ids.', 'Stage metrics.', 'Dashboard.', 'Gate.'),
         'code': snippet('Ragas evaluation over a dataset (untested)', '''from ragas import evaluate
from ragas.metrics import context_recall, faithfulness, answer_correctness

result = evaluate(dataset,               # question, contexts, answer, ground_truth
                  metrics=[context_recall, faithfulness, answer_correctness])
print(result.to_pandas().groupby("question_type").mean(numeric_only=True))''', 'python', 'untested'),
         'alternatives': ul('Human review only.'), 'tradeoffs': 'Labelling gold chunks takes time.', 'validation': 'Stage metrics move when stages change.', 'monitoring': 'Per-stage trend.',
         'interview': '"One score tells you something broke; stage metrics tell you where."'},
        {'id': 'sc-judge', 'title': 'The judge that liked confident answers', 'industry': 'Financial services', 'kind': 'Judge calibration', 'context': 'An LLM judge scored groundedness for release decisions.', 'architecture': 'Judge prompt without calibration.', 'volume': '1,000 answers per run.',
         'problem': 'Production complaints about invented figures while the judge reported 97% grounded.', 'symptoms': ul('Unsupported numbers passed.', 'Judge favoured fluent answers.'), 'impact': 'Wrong figures sent to customers.',
         'investigation': ol('Label 300 answers by hand.', 'Compute agreement and kappa by error type.'), 'root_cause': 'The judge missed unsupported claims near supported ones.', 'mitigation': 'Human review of numeric answers.',
         'solution': 'Claim-level judging with a stricter prompt, exact checks for numbers, calibration set with kappa threshold, re-calibration on judge changes.',
         'steps': ol('Labelled sample.', 'Claim splitting.', 'Numeric exact checks.', 'Kappa threshold.'),
         'code': snippet('Claim-level groundedness judge prompt (untested)', '''You are checking an answer against its context.
1. Split the answer into atomic claims.
2. For each claim, quote the context sentence that supports it, or write NONE.
3. A claim with a number, date or identifier is supported only if the same value appears in the context.
Return JSON: [{"claim": ..., "evidence": ... or null, "supported": true|false}]''', 'text', 'untested'),
         'alternatives': ul('NLI model for entailment.'), 'tradeoffs': 'Labelling effort against judge trust.', 'validation': 'Kappa on a held-out labelled set.', 'monitoring': 'Agreement on a monthly labelled sample.',
         'interview': '"A judge is a model; I measure its agreement before I trust its numbers."'},
        {'id': 'sc-small', 'title': 'Shipping on 40 questions', 'industry': 'Retail', 'kind': 'Statistics', 'context': 'A prompt change showed +12 points on the test set.', 'architecture': '40-question evaluation set.', 'volume': '40 questions.',
         'problem': 'In production the gain disappeared.', 'symptoms': ul('No change in user ratings.', 'Re-run on new questions showed +1 point.'), 'impact': 'Credibility of the evaluation process.',
         'investigation': ol('Bootstrap the original comparison.', 'Expand the set.'), 'root_cause': 'Too few questions; interval was about 0.3 wide.', 'mitigation': 'Freeze further prompt changes.',
         'solution': 'Grow the set to several hundred stratified questions, report paired intervals, gate on the lower bound.',
         'steps': ol('Stratified sampling.', 'Paired runs.', 'Bootstrap.', 'Gate rule.'),
         'code': snippet('CI gate on the lower bound of the interval (untested)', '''diff, lo, hi = bootstrap_diff(baseline_scores, candidate_scores)
print(f"correctness change {diff:+.3f} [{lo:+.3f}, {hi:+.3f}]")
if lo < -0.01:                      # candidate may be worse by more than 1 point
    raise SystemExit("evaluation gate failed: possible regression")''', 'python', 'untested'),
         'alternatives': ul('Sequential testing on live traffic.'), 'tradeoffs': 'Larger sets cost more per run.', 'validation': 'Holdout set confirms gains.', 'monitoring': 'Interval width per run.',
         'interview': '"I report the interval, not just the difference."'},
    ],
    'questions': [
        Q(1, 'E', 'stages', 'Conceptual', 'Why measure retrieval and generation separately?', 'Cause.', 'A drop in answer quality can come from either; separate metrics show which stage to fix.', 'Foundations.', 'One score is enough.', 'Tuning prompts for retrieval bugs.', 'Stage metrics.'),
        Q(2, 'E', 'grounded', 'Conceptual', 'What is groundedness?', 'Support.', 'The share of claims in the answer that the retrieved context supports.', 'Generation.', 'Correctness.', 'Confusing with correctness.', 'Claims vs context.'),
        Q(3, 'E', 'citation', 'Multiple choice', 'An answer is correct but cites a chunk that does not contain the fact. Which metric falls?', 'Source.', 'Citation accuracy.', 'Citations.', 'Recall@k.', 'Ignoring citations.', 'Citation accuracy.', '#concepts',
          options=['Citation accuracy', 'Recall@k', 'Abstention', 'MRR'], answer=0),
        Q(4, 'E', 'abstain', 'Conceptual', 'Why include unanswerable questions in an evaluation set?', 'Honesty.', 'To measure whether the system says it does not know instead of inventing an answer; answerable questions alone cannot show this.', 'Abstention.', 'They add noise.', 'Only answerable questions.', 'Abstention rate.'),
        Q(5, 'I', 'diagnose', 'Scenario', 'Recall@5 is 0.95 but groundedness is 0.70. Where is the problem?', 'Generation.', 'The context contains the answer but the model adds unsupported claims: tighten instructions, require citations per claim, or change model; check whether long contexts dilute attention.', 'Diagnosis.', 'Retrieval.', 'Raising k.', 'Generation stage.', '#concepts'),
        Q(6, 'I', 'coding', 'Coding', 'Compute Cohen\'s kappa for two binary label lists.', 'Chance.', "def kappa(a, b):\n    n = len(a)\n    po = sum(x == y for x, y in zip(a, b)) / n\n    pa, pb = sum(a) / n, sum(b) / n\n    pe = pa * pb + (1 - pa) * (1 - pb)\n    return (po - pe) / (1 - pe)", 'Judge calibration.', 'Raw agreement only.', 'Forgetting chance agreement.', 'Observed vs expected.', '#lab',
          output='agreement 0.936, Cohen kappa 0.721'),
        Q(7, 'I', 'judge', 'Scenario', 'Agreement is 94% but kappa is 0.72. Why the difference?', 'Imbalance.', 'Most answers are grounded, so agreeing by chance is easy; kappa removes chance agreement and shows the judge is less reliable on the rare unsupported answers.', 'Judge.', 'Kappa is wrong.', 'Trusting raw agreement.', 'Chance correction.', '#lab'),
        Q(8, 'I', 'gold', 'Configuration', 'What should each evaluation record contain?', 'Fields.', 'Question, type, gold supporting chunk ids, reference answer (or "none"), user permissions for the case, and version of the corpus it was written against.', 'Data.', 'Question and answer only.', 'No gold chunks.', 'Score every stage.', '#concepts'),
        Q(9, 'A', 'bootstrap', 'Scenario', 'With 50 questions v2 gains 0.18; with 400, 0.062. Explain.', 'Noise.', 'Small samples give noisy estimates; the 50 easiest-to-move questions happened to favour v2. The paired bootstrap interval shows the uncertainty: 0.28 wide at 50, 0.09 at 400.', 'Statistics.', 'v2 got worse.', 'Reporting point estimates.', 'Intervals.', '#lab'),
        Q(10, 'A', 'size', 'Scenario', 'You need to detect a 2-point change in correctness. Roughly how does set size scale?', 'Square root.', 'Interval width falls with the square root of n: halving the width needs four times the questions. From 0.09 at 400, reaching about 0.02 needs roughly 20 times as many, about 8,000 questions, or a paired design with less variance.', 'Statistics.', 'Double the set.', 'Linear thinking.', 'Square-root law.', '#concepts'),
        Q(11, 'A', 'online', 'Architecture design', 'Which online signals complement the offline set?', 'Live.', 'Citation clicks, feedback ratings, abstention and no-result rates, latency, and a sampled groundedness judge on live answers, with failures reviewed and added to the offline set.', 'Monitoring.', 'Offline only.', 'No feedback loop.', 'Close the loop.', '#concepts'),
        Q(12, 'A', 'claims', 'Debugging', 'The judge passes answers that combine one supported and one invented figure. Fix?', 'Atomic claims.', 'Judge claim by claim, require quoted evidence per claim, and check numbers and identifiers by exact match against the context.', 'Judge design.', 'Bigger judge model only.', 'Whole-answer judging.', 'Claim level.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the evaluation system for Corvane\'s assistant.', 'Layers.', 'Stratified offline set with gold chunks and unanswerable and permission cases; stage metrics with exact checks where possible and a calibrated claim-level judge elsewhere; paired bootstrap per type; CI gate on lower bounds; online signals and sampled judging; failures fed back; versioned sets with owners.', 'Synthesis.', 'One judge score.', 'No calibration.', 'Stage, type, interval.', '#concepts'),
        Q(14, 'X', 'tradeoff', 'Open-ended', 'v2 raises correctness but lowers abstention. Ship it?', 'Risk.', 'Depends on the cost of an invented answer against a missed one. In safety-critical domains a drop in abstention can outweigh the gain; set per-metric gates that reflect that cost.', 'Decision.', 'Always ship the higher average.', 'Single objective.', 'Cost-weighted gates.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Build your own evaluation code or use a framework such as Ragas?', 'Fit.', 'Frameworks give ready metrics and judge prompts; you still need your own gold data, calibration, per-type reporting and gates. Use a framework for metrics and keep data, thresholds and calibration under your control.', 'Decision.', 'Framework scores as truth.', 'Skipping calibration.', 'Own the data and gates.', '#concepts'),
    ],
    'mistakes': [
        M('One overall quality score', 'Easy to report.', 'Cannot locate failures.', 'Stage metrics.', 'Early demos.'),
        M('No unanswerable questions', 'Test sets come from FAQs.', 'Hallucination on unknowns unseen.', 'Add 10% or more.', 'Closed-world tasks.'),
        M('Trusting an uncalibrated judge', 'Judges are convenient.', 'Unsupported answers pass.', 'Measure kappa on labels.', 'None.'),
        M('Deciding on small sets', 'Fast iterations.', 'Gains that vanish.', 'Bootstrap intervals, larger sets.', 'Huge effects.'),
        M('Answer text without gold chunks', 'Cheaper labelling.', 'Retrieval cannot be scored.', 'Record supporting chunk ids.', 'None.')],
    'decision': {'intro': 'Which evaluation method for which need?', 'rows': [
        ('Retrieval quality', 'recall@k, MRR against gold chunk ids', 'Exact and cheap.'),
        ('Unsupported claims', 'Claim-level groundedness, exact checks for numbers', 'Catches invented facts.'),
        ('Free-text quality at scale', 'Calibrated LLM judge', 'Cheap once trusted.'),
        ('Release decisions', 'Paired bootstrap per type, gate on lower bound', 'Accounts for noise.'),
        ('Unknown failure modes', 'Online signals and sampled review', 'Finds what the set misses.')]},
    'assessment': {
        'quiz': [
            Z('Recall', 'v2 recall@5 in the lab?', ['0.926', '0.856', '0.515', '0.414'], 'Better retrieval.'),
            Z('Abstain', 'v1 abstention rate on unanswerable questions?', ['0.545', '1.000', '0.892', '0.100'], 'Invents about half.'),
            Z('Kappa', 'Judge kappa against exact labels?', ['0.721', '0.936', '1.000', '0.180'], 'Chance-corrected.'),
            Z('Missed', 'Unsupported answers the judge passed?', ['8 of 44', '0 of 44', '44 of 44', '22 of 44'], 'Near-miss claims.'),
            Z('Width', 'Interval width with 400 questions?', ['0.092', '0.280', '0.020', '0.500'], 'Tighter with more data.'),
            Z('Overstate', 'Gain estimated from the first 50 questions?', ['+0.180', '+0.062', '0', '-0.050'], 'Noise.')],
        'assignment': '<p>Build a 100-question evaluation set for a RAG system you know, with gold chunk ids, at least 10 unanswerable questions and 5 permission cases. Report stage metrics, calibrate a judge on 50 labelled answers, compare two configurations with bootstrap intervals, and propose release gates.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: dataset 3, metrics 2, calibration 2, comparison and gates 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Score retrieval, generation, citation, correctness and abstention separately.', 'Gold chunk ids make retrieval measurable.', 'Include unanswerable and permission cases.', 'Calibrate judges with kappa.', 'Compare versions with paired intervals.', 'Feed online failures back into the set.'],
        'terms': [('recall@k', 'Gold chunk in top k.'), ('Groundedness', 'Claims supported by context.'), ('Citation accuracy', 'Cited chunk contains the claim.'), ('Cohen\'s kappa', 'Agreement corrected for chance.'), ('Paired bootstrap', 'Resampling per-question differences.')],
        'configs': [('retrieval_hit', 'rageval.py system', 'Chance gold chunk is retrieved'), ('hallucinate', 'rageval.py system', 'Invention rate without context'), ('miss_rate', 'rageval.py judge', 'Judge error on unsupported claims'), ('n', 'rageval.py bootstrap_diff', 'Bootstrap resamples')],
        'practices': ['Versioned evaluation sets with owners.', 'CI gate per stage.', 'Monthly judge re-calibration.', 'Per-type reporting.'],
        'talking': ['Stage metrics locate failures.', 'A judge is a model to evaluate.', 'Report intervals, not just averages.']},
    'references': [
        {'title': 'Es et al.: RAGAS: Automated Evaluation of Retrieval Augmented Generation', 'url': 'https://arxiv.org/abs/2309.15217', 'version': '2023', 'note': 'Faithfulness, answer and context metrics.'},
        {'title': 'Ragas documentation', 'url': 'https://docs.ragas.io/', 'version': 'current', 'note': 'Metrics and evaluation workflows.'},
        {'title': 'Zheng et al.: Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena', 'url': 'https://arxiv.org/abs/2306.05685', 'version': '2023', 'note': 'Judge biases and agreement.'},
        {'title': 'Efron and Tibshirani: An Introduction to the Bootstrap', 'url': 'https://www.routledge.com/An-Introduction-to-the-Bootstrap/Efron-Tibshirani/p/book/9780412042317', 'version': '1993', 'note': 'Bootstrap confidence intervals.'},
        {'title': 'Min et al.: FActScore: Fine-grained Atomic Evaluation of Factual Precision', 'url': 'https://arxiv.org/abs/2305.14251', 'version': '2023', 'note': 'Claim-level factuality.'}],
}
