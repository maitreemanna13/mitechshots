"""Chapter: Planning, ReAct and reflection (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_planning (Python standard
library, seeded model stand-in). Framework examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'planning-react-reflection',
    'title': 'Agent Planning Patterns: Plan-and-Execute, ReAct and Reflection',
    'description': 'Run one backfill task with a static plan, plan-and-execute, ReAct and a critic pass, and compare '
                   'success, calls and budgets.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Model decisions simulated with a seeded stand-in policy.',
    'lab_minutes': 40,
    'prerequisites': ['Agents, chatbots and workflows (previous chapter).', 'Tool calling basics.'],
    'objectives': [
        'Explain plan-and-execute, ReAct and reflection, and where each spends model calls.',
        'Show why replanning fixes visible errors but not silent omissions.',
        'Add a critic that checks the outcome against an explicit goal.',
        'Set step budgets from measured path lengths.',
    ],
    'why': '<p>An agent needs a way to decide what to do next. Three patterns cover most production designs. <strong>Plan-and-execute</strong> asks the model for a plan, then code runs it and asks again only when something fails. <strong>ReAct</strong> interleaves reasoning and acting: one model call per step, each seeing the last observation. <strong>Reflection</strong> adds a critic that checks the result against the goal and triggers a repair.</p>'
           '<p>The lab backfills six daily partitions for 40 jobs at Corvane Engineering. Some dates are ready, some already loaded (loading again duplicates rows), some have schema drift, some fail once with a transient error, some are missing. With a 10% slip rate, plan-and-execute succeeds on 72% of jobs with 2.5 model calls, ReAct on 70% with 12.7 calls. A critic pass lifts both to 100%; plan plus critic needs only 4.0 calls. Replanning reacted to errors it could see; the critic found the dates the plan silently skipped.</p>',
    'roles': ['AI Application Developer', 'Data Engineer', 'ML Engineer', 'Data Architect'],
    'outcomes': ['A working comparison of planning patterns.', 'A goal-checking critic.', 'A step-budget method.'],
    'concepts': {
        'simple': ul(
            '<strong>Plan-and-execute</strong>: the model writes a list of steps; code runs them; the model is asked again only on failure (replanning).',
            '<strong>ReAct</strong>: thought, action, observation, repeated. Each step is one model call that sees what happened so far.',
            '<strong>Reflection</strong>: a critic step reviews the outcome against the goal and asks for a repair if something is wrong.',
            '<strong>Goal check</strong>: an explicit, testable definition of done, such as "each available date loaded exactly once".',
            '<strong>Step budget</strong>: a maximum number of model calls or actions before the agent stops.'),
        'intermediate': '''
<p><strong>Where the calls go.</strong> Plan-and-execute spends calls on planning and replanning; execution is free. ReAct spends one call per action, so its cost grows with path length (12.7 calls for about 11 tool calls in the lab). That is the price of adapting at every step.</p>
<p><strong>Visible versus silent errors.</strong> The planner sometimes forgot a date or forgot the cast fix. Forgetting the fix caused a load error, which triggered a replan and was repaired. Forgetting a date caused no error at all, so nothing noticed: 9 dates stayed unfinished. ReAct had the same problem when it "moved on" too early.</p>
<p><strong>The critic.</strong> One call plus a few inspections compares the warehouse with the goal and lists what is left. In the lab that catches every omission and duplicate. The critic works because the goal is checkable by tools, not by the model\'s opinion of its own work.</p>''',
        'advanced': '''
<p><strong>Reflection needs ground truth.</strong> Asking a model "are you sure?" without new evidence often just changes answers. Reflection that pays off checks against tool results, tests, schemas or validators. In data work these exist: row counts, partition lists, constraint checks.</p>
<p><strong>Budgets from distributions.</strong> Measure path lengths on representative tasks and set the budget above the tail. In the lab, 8 calls left 77 dates unfinished, 12 still cut half the jobs short, and 16 matched the unlimited result. A budget below typical path length turns a working agent into a failing one.</p>
<p><strong>Slip sensitivity.</strong> As the slip rate rose to 30%, plan-and-execute fell to 45% and ReAct to 35%; plan plus critic held 92%. A single critic round has limits: repairs can slip too. More rounds or a deterministic repair path close the gap.</p>
<p><strong>Idempotent tools.</strong> The static plan duplicated all 36 already-loaded partitions. Planning patterns do not replace safe tools: make loads idempotent (overwrite by partition, MERGE) so a wrong step is harmless.</p>''',
        'architect': '''
<p><strong>Choose by task shape.</strong> Tasks with a predictable structure and cheap inspection suit plan-and-execute: few calls, clear audit trail of the plan. Tasks where each observation changes what to do next suit ReAct. Either benefits from a critic when the goal is machine-checkable.</p>
<p><strong>Make the plan an artifact.</strong> A written plan can be reviewed, approved, stored and diffed. This turns plan-and-execute into a natural human-in-the-loop point for write actions.</p>
<p><strong>Design the definition of done first.</strong> Agents fail quietly when "done" is vague. Encode it as a check the critic runs, and log the check result with every run.</p>''',
    },
    'diagrams': [
        {'id': 'patterns', 'title': 'Three planning patterns',
         'caption': 'Where model calls happen in each loop.',
         'svg': '''<svg viewBox="0 0 660 190" role="img" aria-labelledby="pp-t pp-d" class="dg">
<title id="pp-t">Planning patterns</title>
<desc id="pp-d">Plan-and-execute: plan call, then code executes steps, with a replan call on error. ReAct: a loop of thought, action and observation, one model call per step. Reflection: any pattern followed by a critic call that checks the goal and triggers a repair.</desc>
<text class="dg-txt" x="10" y="25">plan-and-execute</text>
<rect class="dg-acc" x="10" y="35" width="90" height="34"/><text class="dg-txt" x="22" y="57">plan (LLM)</text>
<rect class="dg-box" x="120" y="35" width="150" height="34"/><text class="dg-txt" x="130" y="57">execute steps (code)</text>
<rect class="dg-acc" x="290" y="35" width="120" height="34"/><text class="dg-txt" x="300" y="57">replan on error</text>
<text class="dg-txt" x="10" y="95">ReAct</text>
<rect class="dg-acc" x="10" y="105" width="90" height="34"/><text class="dg-txt" x="22" y="127">thought</text>
<rect class="dg-box" x="120" y="105" width="90" height="34"/><text class="dg-txt" x="132" y="127">action</text>
<rect class="dg-box" x="230" y="105" width="110" height="34"/><text class="dg-txt" x="240" y="127">observation</text>
<text class="dg-mut" x="350" y="127">repeat: one call per step</text>
<text class="dg-txt" x="10" y="165">reflection</text>
<rect class="dg-box" x="120" y="150" width="150" height="30"/><text class="dg-txt" x="130" y="170">any pattern</text>
<rect class="dg-acc" x="290" y="150" width="200" height="30"/><text class="dg-txt" x="300" y="170">critic checks goal, repairs</text></svg>'''},
        {'id': 'results', 'title': 'Lab results at 10% slip',
         'caption': '40 jobs, 6 dates each.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="pr-t pr-d" class="dg">
<title id="pr-t">Pattern comparison</title>
<desc id="pr-d">Static plan 8% success with 1 call. Plan-and-execute 72% with 2.5 calls. ReAct 70% with 12.7 calls. ReAct plus reflection 100% with 14.8 calls. Plan plus reflection 100% with 4.0 calls.</desc>
<text class="dg-txt" x="10" y="28">static plan</text><rect class="dg-box" x="200" y="16" width="24" height="16"/><text class="dg-mut" x="510" y="28">8%, 1.0 calls</text>
<text class="dg-txt" x="10" y="58">plan-and-execute</text><rect class="dg-box" x="200" y="46" width="216" height="16"/><text class="dg-mut" x="510" y="58">72%, 2.5 calls</text>
<text class="dg-txt" x="10" y="88">ReAct</text><rect class="dg-box" x="200" y="76" width="210" height="16"/><text class="dg-mut" x="510" y="88">70%, 12.7 calls</text>
<text class="dg-txt" x="10" y="118">ReAct + reflection</text><rect class="dg-acc" x="200" y="106" width="300" height="16"/><text class="dg-mut" x="510" y="118">100%, 14.8 calls</text>
<text class="dg-txt" x="10" y="148">plan + reflection</text><rect class="dg-acc" x="200" y="136" width="300" height="16"/><text class="dg-mut" x="510" y="148">100%, 4.0 calls</text></svg>'''},
    ],
    'lab': {
        'goal': 'Backfill six partitions for 40 jobs with four planning patterns and compare success, duplicates, unfinished dates and calls.',
        'setup': '<p>Python 3.10 or later, standard library only. The warehouse tools are inspect, load, fix_cast and dedupe. Loading is deliberately not idempotent. The model stand-in chooses correctly except with probability <code>slip</code>, when it forgets a date, skips the cast fix, reloads a loaded date or moves on too early.</p>',
        'steps': [
            '<strong>Run</strong> <code>python planner_lab.py</code> and read the ReAct trace. Which observations changed the next action?',
            '<strong>Compare</strong> plan-and-execute and plan plus reflection. Which errors did replanning miss?',
            '<strong>Raise</strong> <code>rounds</code> in <code>reflect</code> to 2 at slip 0.3. Where does success settle?',
            '<strong>Make</strong> <code>load</code> idempotent (no change if already loaded). What happens to the static plan?',
        ],
        'code': [
            tested('planner.py: tools, patterns and scoring', 'agent_planning/planner.py'),
            tested('planner_lab.py', 'agent_planning/planner_lab.py', 'agent_planning/planner_lab'),
            tested('test_planner.py', 'agent_planning/test_planner.py'),
        ],
        'verify': ul('Static plan: 8% success, 36 duplicates.', 'Plan-and-execute 72% at 2.5 calls; ReAct 70% at 12.7.',
                     'Both with reflection: 100%; plan plus reflection at 4.0 calls.', 'Budget of 8 calls: 2% success; 16 calls matches unlimited.'),
        'extend': ul('Let the critic slip too and add a second round.', 'Record path lengths and set the budget at the 99th percentile plus a margin.'),
    },
    'scenarios': [
        {'id': 'sc-silent', 'title': 'The backfill that skipped a day', 'industry': 'Retail', 'kind': 'Silent omission', 'context': 'An agent backfilled 30 days of sales after an outage.', 'architecture': 'Plan-and-execute with replanning on error.', 'volume': '30 partitions, 2 billion rows.',
         'problem': 'Finance found one day of zero sales a week later.', 'symptoms': ul('Run reported success.', 'No errors in logs.'), 'impact': 'Restated weekly report.',
         'investigation': ol('Compare plan with date range.', 'Check partition list.'), 'root_cause': 'The plan omitted one date; no error meant no replan.', 'mitigation': 'Manual load.',
         'solution': 'A critic step that checks every expected partition exists with plausible row counts before reporting success.',
         'steps': ol('Define done as a check.', 'Critic after execution.', 'Repair or escalate.'),
         'code': snippet('Goal check before declaring success (untested)', '''expected = set(date_range(start, end))
present = {r.partition for r in spark.sql(f"SHOW PARTITIONS {table}").collect()}
missing = expected - present
low = [p for p in present if row_count(table, p) < 0.5 * median_count]
if missing or low:
    agent.repair(missing=sorted(missing), suspicious=low)''', 'python', 'untested'),
         'alternatives': ul('Deterministic backfill job without an agent.'), 'tradeoffs': 'Extra checks per run.', 'validation': 'Critic catches seeded omissions in tests.', 'monitoring': 'Critic findings per run.',
         'interview': '"Replanning reacts to errors; only a goal check finds what was never attempted."'},
        {'id': 'sc-budget', 'title': 'The budget that broke the agent', 'industry': 'Fintech', 'kind': 'Budgets', 'context': 'A ReAct agent for reconciliation breaks with a 10-step cap.', 'architecture': 'ReAct with read-only tools.', 'volume': '200 breaks a day.',
         'problem': 'Half the investigations ended "incomplete".', 'symptoms': ul('Stops at step 10.', 'Long cases always incomplete.'), 'impact': 'Analysts redo the work.',
         'investigation': ol('Plot steps per completed case.', 'Compare with the cap.'), 'root_cause': 'The cap was below the typical path length.', 'mitigation': 'Raise the cap.',
         'solution': 'Set budgets from measured path lengths, add a plan step to shorten paths, and return partial findings when the budget runs out.',
         'steps': ol('Measure distribution.', 'Cap above p99.', 'Partial results.'),
         'code': snippet('Budget with partial results (untested)', '''for step in range(MAX_STEPS):
    action = model.next_action(history)
    if action.is_final:
        return action.answer
    history.append(run_tool(action))
return {"status": "budget_exhausted", "findings": summarise(history)}''', 'python', 'untested'),
         'alternatives': ul('Cost budget instead of steps.'), 'tradeoffs': 'Higher worst-case cost.', 'validation': 'Completion rate.', 'monitoring': 'Steps per case histogram.',
         'interview': '"Budgets are set from data, not round numbers."'},
        {'id': 'sc-selfcrit', 'title': 'Reflection without evidence', 'industry': 'Healthcare', 'kind': 'Critic design', 'context': 'An agent wrote SQL for analysts and "reflected" before answering.', 'architecture': 'Model asks itself to double-check.', 'volume': '500 queries a week.',
         'problem': 'Reflection changed correct queries to wrong ones as often as the reverse.', 'symptoms': ul('Accuracy unchanged.', 'Cost doubled.'), 'impact': 'No gain.',
         'investigation': ol('Compare before and after reflection.', 'Check what the critic saw.'), 'root_cause': 'The critic had no new evidence.', 'mitigation': 'Disable reflection.',
         'solution': 'Critic runs the query on a sample, checks the schema, row counts and expected columns, and only then asks for a fix with the error attached.',
         'steps': ol('Execute on sample.', 'Validate.', 'Repair with error.'),
         'code': snippet('Evidence-based critic for generated SQL (untested)', '''result = warehouse.explain_and_sample(sql, limit=100)
problems = validate(result, expected_columns=spec.columns, min_rows=1)
if problems:
    sql = model.repair(sql=sql, problems=problems)''', 'python', 'untested'),
         'alternatives': ul('Unit tests on generated SQL.'), 'tradeoffs': 'Warehouse cost for samples.', 'validation': 'Accuracy with and without critic.', 'monitoring': 'Repair rate.',
         'interview': '"A critic needs ground truth; otherwise it is a coin flip with a cost."'},
    ],
    'questions': [
        Q(1, 'E', 'react', 'Conceptual', 'What does each ReAct step contain?', 'Three parts.', 'A thought (reasoning about the situation), an action (a tool call) and an observation (the tool result).', 'Foundations.', 'One big plan.', 'Skipping observations.', 'Thought, action, observation.'),
        Q(2, 'E', 'plan', 'Conceptual', 'Why does plan-and-execute use fewer model calls than ReAct?', 'Execution.', 'Code executes the plan; the model is called again only to replan on errors.', 'Cost.', 'Smaller model.', 'Calling per step.', 'Code runs the plan.', '#lab'),
        Q(3, 'E', 'critic', 'Multiple choice', 'What makes a critic step effective?', 'Evidence.', 'It checks the outcome against a goal using tools or tests.', 'Reflection.', 'Asking "are you sure?".', 'Opinion-based critique.', 'Ground truth.', '#concepts',
          options=['It checks the outcome against a goal with tools or tests', 'It asks the model to be more careful', 'It uses a larger temperature', 'It repeats the same prompt'], answer=0),
        Q(4, 'E', 'budget', 'Conceptual', 'What is a step budget for?', 'Bound.', 'To stop runaway loops and cap cost and latency.', 'Safety.', 'Making agents faster.', 'Setting it too low.', 'Cap the tail.'),
        Q(5, 'I', 'silent', 'Scenario', 'Plan-and-execute left 9 dates unfinished but replanned on every error. Why?', 'No error.', 'Omitted dates produced no error, so the replanner was never triggered.', 'Errors.', 'Replanner failed.', 'Trusting error-driven recovery.', 'Silent omissions.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a critic that lists dates that still need work.', 'Compare with goal.', "def critic_todo(wh, reported, dates):\n    status = {d: wh.inspect(d) for d in dates}\n    return [d for d in dates if status[d] not in ('loaded', 'missing')\n            or (status[d] == 'missing' and d not in reported)]", 'Critic.', 'Checking only errors.', 'No goal definition.', 'Goal check.', '#lab',
          output='ReAct + reflection 100%, plan + reflection 100% (4.0 model calls)'),
        Q(7, 'I', 'dup', 'Debugging', 'The static plan produced 36 duplicates. Fix the tool, not the plan.', 'Idempotency.', 'Make load overwrite the partition (or MERGE on keys) so reloading is harmless.', 'Safe tools.', 'Better plan.', 'Relying on the model to avoid duplicates.', 'Idempotent tools.', '#concepts'),
        Q(8, 'I', 'budgetset', 'Scenario', 'With 8 calls ReAct succeeds 2%; with 16, 70%. How do you choose?', 'Distribution.', 'Measure path lengths on representative tasks and set the budget above the tail; 16 matched unlimited here.', 'Budgets.', 'Round number.', 'Guessing.', 'Measured.', '#lab'),
        Q(9, 'A', 'choose', 'Technology selection', 'When choose ReAct over plan-and-execute?', 'Path dependence.', 'When each observation changes the next step and inspection up front is impossible or expensive.', 'Selection.', 'Always ReAct.', 'Ignoring cost.', 'Task shape.', '#concepts'),
        Q(10, 'A', 'slip', 'Scenario', 'At slip 0.3, plan plus critic reaches 92%, not 100%. Why, and how to improve?', 'Repairs slip.', 'The repair pass can slip too; add rounds, make repairs deterministic, or escalate what remains.', 'Limits.', 'Bigger model only.', 'Assuming one round suffices.', 'Rounds or escalation.', '#lab'),
        Q(11, 'A', 'planartifact', 'Architecture design', 'How does plan-and-execute support approvals?', 'Artifact.', 'The plan is a reviewable artifact; a person approves it before write steps run; execution is logged against it.', 'Governance.', 'Approve each step.', 'Opaque loops.', 'Plan as approval point.', '#concepts'),
        Q(12, 'A', 'trace', 'Debugging', 'A ReAct agent loops inspecting the same partition. What do you check?', 'Observation use.', 'Whether observations reach the next prompt, whether the tool returns a distinguishable result, and add loop detection on repeated identical actions.', 'Debugging.', 'Raise budget.', 'Ignoring repeated actions.', 'Loop detection.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design an agent for monthly partition backfills across 200 tables.', 'Layers.', 'Inventory in code; per-table plan by model; approval for writes; code execution with idempotent loads; replan on error; critic checks partitions and counts; budgets; escalation; traces.', 'Synthesis.', 'One ReAct loop for everything.', 'No goal check.', 'Plan, execute, verify.', '#concepts'),
        Q(14, 'X', 'reflectcost', 'Open-ended', 'Is reflection always worth its cost?', 'Depends.', 'Only when the critic has evidence and errors are costly; measure gain per call. Plan plus critic added 1.5 calls for 28 points of success here; evidence-free reflection added cost and no accuracy.', 'Trade-offs.', 'Always.', 'Reflection by default.', 'Measure.', '#concepts'),
        Q(15, 'X', 'done', 'Conceptual', 'Why define "done" before choosing a planning pattern?', 'Checkability.', 'The definition enables the critic, the tests and the budgets; without it every pattern fails quietly.', 'Design.', 'Choose pattern first.', 'Vague goals.', 'Goal first.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting replanning to catch everything', 'Errors trigger recovery.', 'Silent omissions.', 'Goal-checking critic.', 'Tasks where every step errors loudly.'),
        M('Evidence-free reflection', 'Looks thoughtful.', 'Cost without accuracy.', 'Critic with tool results.', 'Writing style reviews.'),
        M('Budgets from round numbers', 'Convenient.', 'Systematic incompleteness.', 'Measure path lengths.', 'Hard cost limits.'),
        M('Non-idempotent tools', 'Default behaviour.', 'Duplicates on retries.', 'Overwrite or MERGE.', 'Append-only logs.'),
        M('ReAct for predictable tasks', 'Flexible default.', 'Five times the calls.', 'Plan-and-execute.', 'Highly variable tasks.')],
    'decision': {'intro': 'Which planning pattern?', 'rows': [
        ('Predictable structure, cheap inspection', 'Plan-and-execute', 'Few calls, reviewable plan.'),
        ('Each observation changes the next step', 'ReAct', 'Adapts per step.'),
        ('Goal is machine-checkable', 'Add a critic', 'Catches silent errors.'),
        ('Long or variable paths', 'Budgets from measured distributions', 'Avoid truncation.'),
        ('Write actions', 'Plan approval plus idempotent tools', 'Safe execution.')]},
    'assessment': {
        'quiz': [
            Z('Static', 'Static plan success?', ['8%', '72%', '100%', '0%'], 'No recovery.'),
            Z('PE', 'Plan-and-execute model calls per job?', ['2.5', '12.7', '1.0', '14.8'], 'Plan plus replans.'),
            Z('ReAct', 'ReAct success at 10% slip?', ['70%', '100%', '8%', '45%'], 'Moves on too early sometimes.'),
            Z('Critic', 'Plan plus reflection calls per job?', ['4.0', '14.8', '2.5', '1.0'], 'Cheap and accurate.'),
            Z('Budget', 'ReAct success with an 8-call budget?', ['2%', '70%', '50%', '100%'], 'Budget below path length.'),
            Z('Slip', 'Plan plus critic success at slip 0.3?', ['92%', '100%', '45%', '35%'], 'Repairs can slip.')],
        'assignment': '<p>Take an agent task from your team. Write the definition of done as a check, pick a planning pattern with justification, design the critic and its evidence, and set a budget from measured or estimated path lengths.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: goal check 3, pattern 2, critic 3, budget 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Plan-and-execute: few calls, reviewable plan.', 'ReAct: one call per step, adapts.', 'Replanning only sees errors.', 'Critics need evidence and a goal.', 'Budgets from measured paths.', 'Idempotent tools make mistakes harmless.'],
        'terms': [('ReAct', 'Reason and act loop.'), ('Replanning', 'New plan after an error.'), ('Critic', 'Goal check and repair trigger.'), ('Slip', 'Lab stand-in for model mistakes.'), ('Budget', 'Cap on calls or steps.')],
        'configs': [('slip', 'planner.py', 'Model error rate'), ('max_steps', 'react', 'Call budget'), ('max_replans', 'plan_execute', 'Replan cap'), ('rounds', 'reflect', 'Critic rounds')],
        'practices': ['Define done first.', 'Critic with tool evidence.', 'Measure path lengths.', 'Idempotent writes.'],
        'talking': ['Replanning reacts; critics verify.', 'Reflection needs ground truth.', 'Budgets from data.']},
    'references': [
        {'title': 'Yao et al.: ReAct: Synergizing Reasoning and Acting in Language Models', 'url': 'https://arxiv.org/abs/2210.03629', 'version': '2022', 'note': 'Original ReAct paper.'},
        {'title': 'Shinn et al.: Reflexion: Language Agents with Verbal Reinforcement Learning', 'url': 'https://arxiv.org/abs/2303.11366', 'version': '2023', 'note': 'Reflection with feedback.'},
        {'title': 'Wang et al.: Plan-and-Solve Prompting', 'url': 'https://arxiv.org/abs/2305.04091', 'version': '2023', 'note': 'Planning before acting.'},
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Evaluator-optimizer and orchestration patterns.'}],
}
