"""Chapter: Agent evaluation and observability (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_eval (Python standard library,
seeded agent and judge stand-ins). Attribute names follow the OpenTelemetry GenAI semantic conventions, which are
still marked as in development; check the current conventions before relying on exact names.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agent-evaluation-observability',
    'title': 'Agent Evaluation and Observability',
    'description': 'Evaluate agents with repeated runs, pass@k and pass^k, bootstrap comparisons, per-category '
                   'checks, audited judges and traces.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. OpenTelemetry GenAI semantic conventions (development status).',
    'lab_minutes': 40,
    'prerequisites': ['RAG evaluation (Module 17).', 'Basic statistics: means, intervals.'],
    'objectives': [
        'Build an agent evaluation suite with tasks, categories and repeated runs.',
        'Use pass@1, pass@k and pass^k, plus trajectory metrics such as steps and tool precision.',
        'Compare versions with intervals and per-category breakdowns instead of single numbers.',
        'Audit an LLM judge against human labels and detect bias.',
        'Instrument agents with traces that carry model, tool, token and outcome attributes.',
    ],
    'why': '<p>Agents are not deterministic, take multi-step paths and fail in many ways. A single run per test case, a single overall score and an unaudited model grader can each send you in the wrong direction. Evaluation needs repetition, breakdowns and checks on the checker; production needs traces that explain every run.</p>'
           '<p>The lab evaluates two versions of a Corvane Engineering data-quality agent on 40 tasks, five runs each. Version 2 looks better: pass@1 73% against 71%, fewer steps, better tool precision, and consistency (pass^5) up from 25% to 35%. But the 95% interval for the change is −6.5 to +10 points, and the permissions category fell from 65% to 42%. With one run per task, six evaluation days give six verdicts, two of them favouring v1. An LLM judge agrees with humans 87% of the time yet passes 41% of long wrong answers and none of the short ones.</p>',
    'roles': ['ML Engineer', 'AI Application Developer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['An evaluation suite design.', 'A release gate method.', 'A tracing schema.'],
    'concepts': {
        'simple': ul(
            '<strong>Task suite</strong>: realistic tasks with a way to check success, grouped by category and difficulty.',
            '<strong>pass@1</strong>: share of runs that succeed. <strong>pass@k</strong>: share of tasks where at least one of k runs succeeds. <strong>pass^k</strong>: share where all k succeed.',
            '<strong>Trajectory metrics</strong>: steps, tool calls, useless calls, tokens and time per run.',
            '<strong>LLM-as-judge</strong>: a model that grades outputs; useful at scale, must be checked against people.',
            '<strong>Trace</strong>: a tree of spans for one run: agent invocation, model calls, tool calls, with attributes.'),
        'intermediate': '''
<p><strong>Repeat runs.</strong> The same task can pass and fail on different runs. Five runs per task turn a coin toss into a rate. pass^k measures what users experience as reliability: v1 succeeds on every run for only a quarter of tasks, even though it can solve nearly all of them sometimes (pass@5 98%).</p>
<p><strong>Compare with intervals.</strong> A 2-point gain on 40 tasks is within noise: the bootstrap interval runs from −6.5 to +10 points. Report the interval, not just the difference, and size suites so that the changes you care about are detectable.</p>
<p><strong>Break down by category.</strong> Averages hide regressions. v2 gained 20 points on incidents and lost 23 on permissions. A release gate should include "no category drops more than N points", especially for categories with high impact.</p>''',
        'advanced': '''
<p><strong>Graders.</strong> Prefer deterministic checks (final state of a table, a returned value, a tool call made with the right arguments). Use model judges for open-ended outputs, with rubrics, reference answers and blind comparisons. Audit judges against a human-labelled sample regularly: the lab judge favoured long answers, passing 41% of long wrong answers.</p>
<p><strong>Trajectory evaluation.</strong> Outcome alone misses waste and risk. Check tool precision (useful calls over all calls), forbidden tool use, steps against budget and cost per success. v2 reached its answers in 6.0 steps instead of 6.9 with 89% useful calls.</p>
<p><strong>Online evaluation.</strong> Offline suites drift away from real use. Sample production traces, grade them (deterministic checks, judges, user feedback), feed failures back into the suite, and track success, cost and latency per category over time with alerts.</p>''',
        'architect': '''
<p><strong>Tracing standard.</strong> Emit spans for agent invocation, each model call and each tool execution, with attributes for operation, model, token usage, tool name, task id, category, user (pseudonymised) and outcome. The OpenTelemetry GenAI semantic conventions define names such as <code>gen_ai.operation.name</code>, <code>gen_ai.request.model</code>, <code>gen_ai.usage.input_tokens</code> and <code>gen_ai.tool.name</code>. Export to the same observability stack as your pipelines.</p>
<p><strong>Release process.</strong> Every change to prompts, tools, models or code runs the suite with repeats; gates check overall interval, per-category floors, cost and latency budgets, and safety tests. Shadow or canary releases compare versions on live traffic before full rollout.</p>
<p><strong>Privacy.</strong> Traces contain prompts, tool outputs and personal data. Redact or hash sensitive fields, restrict access and set retention.</p>''',
    },
    'diagrams': [
        {'id': 'loop', 'title': 'Evaluation and observability loop',
         'caption': 'Offline suites gate releases; production traces feed the suite.',
         'svg': '''<svg viewBox="0 0 680 170" role="img" aria-labelledby="ev-t ev-d" class="dg">
<title id="ev-t">Agent evaluation loop</title>
<desc id="ev-d">A change runs the offline suite with repeated runs and graders. A release gate checks intervals, category floors, cost and safety. Released versions emit traces in production; sampled traces are graded and failures are added back to the suite.</desc>
<rect class="dg-box" x="10" y="20" width="120" height="40"/><text class="dg-txt" x="20" y="45">change</text>
<rect class="dg-box" x="160" y="20" width="160" height="40"/><text class="dg-txt" x="170" y="45">suite x 5 runs</text>
<rect class="dg-acc" x="350" y="20" width="140" height="40"/><text class="dg-txt" x="360" y="45">release gate</text>
<rect class="dg-box" x="520" y="20" width="150" height="40"/><text class="dg-txt" x="530" y="45">production</text>
<rect class="dg-box" x="520" y="110" width="150" height="40"/><text class="dg-txt" x="530" y="135">traces</text>
<rect class="dg-box" x="300" y="110" width="190" height="40"/><text class="dg-txt" x="310" y="135">sample and grade</text>
<line class="dg-line" x1="130" y1="40" x2="160" y2="40"/><line class="dg-line" x1="320" y1="40" x2="350" y2="40"/><line class="dg-line" x1="490" y1="40" x2="520" y2="40"/>
<line class="dg-line" x1="595" y1="60" x2="595" y2="110"/><line class="dg-line" x1="520" y1="130" x2="490" y2="130"/>
<path class="dg-line" d="M300 130 Q 230 130 240 60" fill="none"/><text class="dg-mut" x="150" y="100">failures join the suite</text></svg>'''},
        {'id': 'cats', 'title': 'Average versus category',
         'caption': 'v2 gains overall but loses on permissions.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="ec-t ec-d" class="dg">
<title id="ec-t">Per-category comparison</title>
<desc id="ec-d">pass@1 by category for v1 and v2: lineage 80 and 87, quality 70 and 72, permissions 65 and 42, cost 72 and 75, incident 68 and 88. Overall 71 and 73 percent.</desc>
<text class="dg-txt" x="10" y="25">lineage</text><text class="dg-mut" x="150" y="25">80% -> 87%</text>
<text class="dg-txt" x="10" y="55">quality</text><text class="dg-mut" x="150" y="55">70% -> 72%</text>
<rect class="dg-acc" x="5" y="66" width="400" height="26"/><text class="dg-txt" x="10" y="85">permissions</text><text class="dg-mut" x="150" y="85">65% -> 42% (regression)</text>
<text class="dg-txt" x="10" y="115">cost</text><text class="dg-mut" x="150" y="115">72% -> 75%</text>
<text class="dg-txt" x="10" y="145">incident</text><text class="dg-mut" x="150" y="145">68% -> 88%</text>
<text class="dg-txt" x="10" y="172">overall</text><text class="dg-mut" x="150" y="172">71% -> 73%, interval -6.5 to +10 points</text></svg>'''},
    ],
    'lab': {
        'goal': 'Evaluate two agent versions with repeated runs, compare with intervals and categories, show single-run noise, audit a judge and read a trace.',
        'setup': '<p>Python 3.10 or later, standard library only. Success probabilities per difficulty and category are set per version; v2 has a deliberate regression on permissions. The judge agrees with people except for a bias toward long wrong answers. Traces use GenAI-style attribute names with a placeholder model name.</p>',
        'steps': [
            '<strong>Run</strong> <code>python eval_lab.py</code>. Would you release v2? What gate would have caught the regression?',
            '<strong>Increase</strong> the suite to 200 tasks. How does the interval change?',
            '<strong>Change</strong> the runs per task from 5 to 2 and watch pass^k.',
            '<strong>Add</strong> a judge rubric rule that fails answers whose claims are not in the evidence, and re-audit.',
        ],
        'code': [
            tested('evalkit.py: suite, metrics, bootstrap, judge, traces', 'agent_eval/evalkit.py'),
            tested('eval_lab.py', 'agent_eval/eval_lab.py', 'agent_eval/eval_lab'),
            tested('test_evalkit.py', 'agent_eval/test_evalkit.py'),
            snippet('Emitting a tool span with OpenTelemetry (untested)', '''from opentelemetry import trace
tracer = trace.get_tracer("dq-agent")

with tracer.start_as_current_span("execute_tool row_count") as span:
    span.set_attribute("gen_ai.operation.name", "execute_tool")
    span.set_attribute("gen_ai.tool.name", "row_count")
    span.set_attribute("task.id", task_id)
    result = row_count(table)''', 'python', 'untested'),
        ],
        'verify': ul('v1 pass@1 71%, pass^5 25%; v2 73%, 35%.', 'Interval −6.5% to +10.0%; permissions 65% to 42%.',
                     'Single-run verdicts: 4 for v2, 2 for v1.', 'Judge agreement 87%; long wrong answers passed 41%.'),
        'extend': ul('Add a release gate function returning pass or fail with reasons.', 'Simulate a production sample of 500 traces and estimate success per category with intervals.'),
    },
    'scenarios': [
        {'id': 'sc-flaky', 'title': 'The release decided by luck', 'industry': 'Fintech', 'kind': 'Noise', 'context': 'A prompt change was accepted after one evaluation run.', 'architecture': '50 tasks, one run each.', 'volume': 'Weekly releases.',
         'problem': 'Production success fell after a "+4 point" release.', 'symptoms': ul('Re-running the old suite gave a different result.', 'Users reported more failures.'), 'impact': 'Rollback.',
         'investigation': ol('Re-run both versions 5 times.', 'Compute intervals.'), 'root_cause': 'Single runs; difference within noise.', 'mitigation': 'Rollback.',
         'solution': 'Five runs per task, bootstrap intervals, per-category floors and pass^k in the release gate.',
         'steps': ol('Repeats.', 'Intervals.', 'Gate.'),
         'code': snippet('Release gate (untested)', '''def gate(old, new):
    lo, hi = bootstrap_delta(task_rates(old), task_rates(new))
    drops = [c for c in CATEGORIES if cat_rate(new, c) < cat_rate(old, c) - 0.10]
    return {"release": lo > -0.02 and not drops, "interval": (lo, hi), "category_drops": drops}''', 'python', 'untested'),
         'alternatives': ul('Canary on live traffic.'), 'tradeoffs': 'Five times the eval cost.', 'validation': 'Repeat stability.', 'monitoring': 'Post-release success.',
         'interview': '"One run per test is a coin toss with a dashboard."'},
        {'id': 'sc-judge', 'title': 'The generous judge', 'industry': 'Healthcare', 'kind': 'Grader bias', 'context': 'An LLM judge graded summaries of data issues.', 'architecture': 'Judge-only evaluation.', 'volume': '2,000 graded outputs a week.',
         'problem': 'Scores rose while users complained.', 'symptoms': ul('Longer answers after a prompt change.', 'Judge scores up.'), 'impact': 'Bad change shipped.',
         'investigation': ol('Sample 200 for human labels.', 'Compare by length.'), 'root_cause': 'Judge rewarded length.', 'mitigation': 'Revert prompt.',
         'solution': 'Human-labelled audit set refreshed monthly; rubric with claim checks; length-controlled comparisons; deterministic checks where possible.',
         'steps': ol('Audit set.', 'Rubric.', 'Bias report.'),
         'code': snippet('Judge audit query (untested)', '''SELECT length_bucket,
       AVG(CASE WHEN judge_pass = 1 AND human_pass = 0 THEN 1.0 ELSE 0 END) AS false_pass
FROM judge_audit GROUP BY length_bucket ORDER BY length_bucket''', 'sql', 'untested'),
         'alternatives': ul('Pairwise judging with swapped order.'), 'tradeoffs': 'Labelling cost.', 'validation': 'Agreement by bucket.', 'monitoring': 'Judge drift.',
         'interview': '"Grade the grader."'},
        {'id': 'sc-blind', 'title': 'No idea why it failed', 'industry': 'Logistics', 'kind': 'Observability', 'context': 'An agent failed 8% of runs in production.', 'architecture': 'Logs of final answers only.', 'volume': '20,000 runs a day.',
         'problem': 'Engineers could not tell which step failed.', 'symptoms': ul('No tool call records.', 'No token data.'), 'impact': 'Slow fixes, rising cost.',
         'investigation': ol('Add temporary logging.', 'Reproduce.'), 'root_cause': 'No tracing.', 'mitigation': 'Manual reproduction.',
         'solution': 'Spans per agent run, model call and tool call with GenAI attributes, task category and outcome; dashboards by category; sampled grading.',
         'steps': ol('Instrument.', 'Dashboards.', 'Sampling.'),
         'code': snippet('Dashboard query over spans (untested)', '''SELECT attributes['task.category'] AS category,
       AVG(CASE WHEN attributes['task.success'] THEN 1 ELSE 0 END) AS success,
       AVG(CAST(attributes['agent.steps'] AS INT)) AS steps
FROM agent_spans WHERE name = 'result' AND ts > current_date - 7
GROUP BY 1''', 'sql', 'untested'),
         'alternatives': ul('Vendor agent observability tool.'), 'tradeoffs': 'Storage cost.', 'validation': 'Trace coverage.', 'monitoring': 'Success by category.',
         'interview': '"If you cannot see the steps, you cannot fix the agent."'},
    ],
    'questions': [
        Q(1, 'E', 'passk', 'Conceptual', 'Define pass@k and pass^k.', 'Any versus all.', 'pass@k: share of tasks where at least one of k runs succeeds. pass^k: share where all k succeed.', 'Metrics.', 'Same metric.', 'Confusing them.', 'Any versus all.'),
        Q(2, 'E', 'repeat', 'Conceptual', 'Why run each task several times?', 'Variance.', 'Agents vary between runs; repeats turn outcomes into rates.', 'Foundations.', 'Once is enough.', 'Single runs.', 'Rates.'),
        Q(3, 'E', 'traj', 'Multiple choice', 'Which is a trajectory metric?', 'Path.', 'Tool precision: useful tool calls over all tool calls.', 'Metrics.', 'Final answer accuracy.', 'Outcome only.', 'Path quality.', '#concepts',
          options=['Tool precision', 'Final answer accuracy', 'User satisfaction', 'Uptime'], answer=0),
        Q(4, 'E', 'span', 'Conceptual', 'What spans should an agent trace contain?', 'Tree.', 'Agent invocation, each model call and each tool execution, with model, tokens, tool, task and outcome attributes.', 'Observability.', 'Final answer only.', 'No tool spans.', 'Full tree.'),
        Q(5, 'I', 'interval', 'Scenario', 'v2 is 2 points better with an interval of −6.5 to +10. What do you conclude?', 'Noise.', 'The suite cannot tell them apart; do not claim improvement; enlarge the suite or look at categories.', 'Statistics.', 'v2 is better.', 'Point estimates.', 'Inconclusive.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute pass@1, pass@k and pass^k from run results.', 'Aggregates.', "def rates(results):\n    runs = [ok for rs in results.values() for ok in rs]\n    return (sum(runs) / len(runs),\n            sum(any(rs) for rs in results.values()) / len(results),\n            sum(all(rs) for rs in results.values()) / len(results))", 'Metrics.', 'Average of any().', 'Mixing definitions.', 'Three rates.', '#lab',
          output='v1 pass@1 71%, pass@5 98%, pass^5 25%'),
        Q(7, 'I', 'category', 'Scenario', 'Overall up, permissions down 23 points. Release?', 'Floors.', 'No: high-impact category regression; fix or gate on category floors.', 'Gates.', 'Yes, average improved.', 'Average-only gates.', 'Category floors.', '#lab'),
        Q(8, 'I', 'judgebias', 'Scenario', 'The judge passes 41% of long wrong answers. What do you do?', 'Audit.', 'Rubric with claim checks, length control, human audit set, deterministic checks where possible.', 'Graders.', 'Trust the judge.', 'Unaudited judges.', 'Grade the grader.', '#lab'),
        Q(9, 'A', 'size', 'Scenario', 'How do you size an evaluation suite?', 'Detectable change.', 'Pick the smallest change that matters and the confidence needed; increase tasks and repeats until the interval is narrower than that change.', 'Design.', 'Fixed 50 tasks.', 'Arbitrary sizes.', 'Power-driven.', '#concepts'),
        Q(10, 'A', 'online', 'Architecture design', 'Design online evaluation for a production agent.', 'Sampling.', 'Sample traces daily by category; deterministic checks, judges with audits, user feedback; dashboards with intervals; failures added to the offline suite.', 'Operations.', 'Offline only.', 'No sampling.', 'Online loop.', '#concepts'),
        Q(11, 'A', 'graders', 'Technology selection', 'Deterministic check or model judge for "did the agent fix the partition"?', 'State.', 'Deterministic: inspect the partition\'s final state and row counts.', 'Graders.', 'Judge.', 'Judging what can be checked.', 'Check state.', '#concepts'),
        Q(12, 'A', 'privacy', 'Conceptual', 'What privacy controls apply to traces?', 'Sensitive.', 'Redact or hash personal data, restrict access, set retention, and avoid storing full prompts where not needed.', 'Governance.', 'None.', 'Logging everything.', 'Protect traces.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the evaluation and observability platform for 20 agents.', 'Platform.', 'Shared suite format; runner with repeats; metric library; bootstrap and category gates; audited judges; OpenTelemetry tracing with GenAI attributes; dashboards; online sampling; feedback to suites; privacy controls.', 'Synthesis.', 'Per-team scripts.', 'No standards.', 'Shared platform.', '#concepts'),
        Q(14, 'X', 'consistency', 'Open-ended', 'Why might pass^k matter more than pass@1 for an operations agent?', 'Reliability.', 'Operators need it to work every time on a given kind of task; a 70% pass@1 with 25% pass^5 means most tasks fail sometimes.', 'Metrics.', 'pass@1 suffices.', 'Ignoring consistency.', 'Every time.', '#lab'),
        Q(15, 'X', 'canary', 'Scenario', 'Offline evals pass, but you remain unsure. What next?', 'Live.', 'Shadow or canary release with traces, compare success, cost and latency per category with intervals, then roll out or back.', 'Release.', 'Ship to all.', 'Big-bang releases.', 'Canary.', '#concepts'),
    ],
    'mistakes': [
        M('One run per task', 'Cheap.', 'Random verdicts.', 'Repeats and intervals.', 'Deterministic agents.'),
        M('Average-only gates', 'Simple.', 'Hidden regressions.', 'Category floors.', 'Uniform tasks.'),
        M('Unaudited model judges', 'Scales.', 'Biased scores.', 'Human audit sets.', 'Deterministic checks.'),
        M('Final-answer logs only', 'Easy.', 'No root cause.', 'Span traces.', 'None.'),
        M('Static suites', 'Built once.', 'Drift from real use.', 'Add production failures.', 'Stable domains.')],
    'decision': {'intro': 'Evaluation choices.', 'rows': [
        ('Checkable outcome', 'Deterministic grader', 'Exact and cheap.'),
        ('Open-ended output', 'Judge with rubric and audit', 'Scale with checks.'),
        ('Release decision', 'Repeats, intervals, category floors', 'Avoid noise and hidden regressions.'),
        ('Reliability for operators', 'pass^k', 'Consistency.'),
        ('Production', 'Traces and sampled grading', 'Real behaviour.')]},
    'assessment': {
        'quiz': [
            Z('P1', 'v2 pass@1?', ['73%', '71%', '98%', '35%'], 'Average success.'),
            Z('Pk', 'v1 pass^5?', ['25%', '35%', '71%', '98%'], 'All runs succeed.'),
            Z('CI', 'Upper bound of the change interval?', ['+10.0%', '+2%', '+20%', '-6.5%'], 'Bootstrap.'),
            Z('Perm', 'v2 permissions pass@1?', ['42%', '65%', '73%', '88%'], 'Regression.'),
            Z('Seeds', 'Single-run verdicts favouring v1?', ['2 of 6', '0 of 6', '6 of 6', '3 of 6'], 'Noise.'),
            Z('Judge', 'Long wrong answers passed by the judge?', ['41%', '0%', '87%', '13%'], 'Verbosity bias.')],
        'assignment': '<p>Design an evaluation plan for an agent: task suite with categories, graders per category, repeats and suite size, release gate rules, judge audit, trace schema and online sampling.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: suite 2, graders 2, gate 3, observability 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Repeat runs; report rates.', 'pass@k can, pass^k always.', 'Intervals, not point estimates.', 'Category floors catch regressions.', 'Audit judges against people.', 'Trace every step.'],
        'terms': [('pass@k', 'Any of k succeeds.'), ('pass^k', 'All k succeed.'), ('Bootstrap', 'Resampling for intervals.'), ('Tool precision', 'Useful calls share.'), ('Span', 'One traced operation.')],
        'configs': [('k', 'run_suite', 'Runs per task'), ('iters', 'bootstrap_delta', 'Resamples'), ('tweak', 'VERSIONS', 'Seeded regression'), ('gen_ai.*', 'trace_run', 'Span attributes')],
        'practices': ['Deterministic graders first.', 'Category gates.', 'Monthly judge audits.', 'Production failures into suites.'],
        'talking': ['One run is a coin toss.', 'Averages hide regressions.', 'Grade the grader.']},
    'references': [
        {'title': 'OpenTelemetry semantic conventions for generative AI', 'url': 'https://opentelemetry.io/docs/specs/semconv/gen-ai/', 'version': 'development', 'note': 'Span and attribute names for model and agent operations.'},
        {'title': 'Chen et al.: Evaluating Large Language Models Trained on Code (pass@k)', 'url': 'https://arxiv.org/abs/2107.03374', 'version': '2021', 'note': 'Origin of pass@k.'},
        {'title': 'Yao et al.: tau-bench: A Benchmark for Tool-Agent-User Interaction', 'url': 'https://arxiv.org/abs/2406.12045', 'version': '2024', 'note': 'pass^k for agent reliability.'},
        {'title': 'Zheng et al.: Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena', 'url': 'https://arxiv.org/abs/2306.05685', 'version': '2023', 'note': 'Judge biases including verbosity.'}],
}
