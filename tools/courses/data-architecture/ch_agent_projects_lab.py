"""Chapter: Agent projects lab, a pipeline doctor end to end (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/pipeline_doctor (Python standard library, sqlite3).
The "model" in the lab is a seeded rule-based stand-in so the project runs offline; framework and model API versions appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agent-projects-lab',
    'title': 'Agent Projects Lab: Build a Pipeline Doctor End to End',
    'description': 'Build a complete data-engineering agent with typed tools, approvals, checkpoints, traces and an '
                   'evaluation suite.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only (sqlite3). The model is a seeded rule-based stand-in; swap in a real model behind the same policy interface.',
    'lab_minutes': 60,
    'prerequisites': ['Tool calling, planning and memory (earlier Module 18 chapters).', 'Human-in-the-loop and agent evaluation chapters.'],
    'objectives': [
        'Assemble an agent from parts: a typed tool registry, a bounded loop, approvals, checkpoints and traces.',
        'Handle failed-job incidents of four kinds with the right outcome for each: fix, wait or escalate.',
        'Make rejection and crash paths safe: hand over after a rejection, resume without repeating writes.',
        'Grade outcomes from the database, not from the agent\'s own report, and measure pass@1 and pass^k.',
        'Scope a first agent project: one workflow, measured value, clear boundaries and an exit plan.',
    ],
    'why': '<p>The earlier chapters each covered one part of an agent. Real projects fail where the parts meet: a tool returns an error the loop ignores, an approval rejection turns into a retry storm, a crash repeats a write, or an agent reports success that the database does not show. This chapter puts the parts together in one small project you can run, break and extend.</p>'
           '<p>The project is a pipeline doctor for Corvane Utilities. Twelve nightly jobs failed in four ways: schema drift, duplicate keys, late upstream data and missing permissions. The right outcome differs by kind: fix and rerun, fix and rerun, mark as waiting, and escalate to the access team. With no model slips the agent handles all twelve in an average of 2.8 steps and 18 approved writes per run. When the stand-in model slips 25% of the time, pass@1 falls to 83% but pass^3 (all three runs correct) falls to 67%, and the failures cluster on the late and permission incidents, where a stray rerun undoes the agent\'s own work.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Platform Lead', 'Site Reliability Engineer'],
    'outcomes': ['A working agent project with tests.', 'An evaluation suite graded on state.', 'A project scoping template.'],
    'concepts': {
        'simple': ul(
            '<strong>Pipeline doctor</strong>: an agent that reads a failed job, diagnoses it and takes the allowed fix, or hands over.',
            '<strong>Tool registry</strong>: each tool has a name, typed arguments and a permission (read or write).',
            '<strong>Approval</strong>: every write tool passes through an approver before it runs.',
            '<strong>Checkpoint</strong>: the run state saved after each step so a crashed run resumes where it stopped.',
            '<strong>State-based grading</strong>: checking the database after the run instead of trusting the agent\'s summary.'),
        'intermediate': '''
<p><strong>Four incident kinds, three outcomes.</strong> Schema drift (a value like "12,40" that will not cast) is fixed by adding a cast rule and rerunning. Duplicate keys that break a MERGE are fixed by counting and removing duplicates in staging, then rerunning. Late upstream data is not a fault to fix: the agent marks the job as waiting. Permission errors must never be "fixed" by the agent granting itself access: it opens a ticket for the access team.</p>
<p><strong>The loop.</strong> Each step the policy (the model) picks one tool call from what it has observed; the tool runs through the registry; the observation updates the state; the state is checkpointed; a span is added to the trace. The loop stops on "done" or at a budget of 8 steps.</p>
<p><strong>Rejections are information.</strong> When an approver rejects a write, the agent records it and hands over with a ticket instead of trying again. Without that rule, the lab agent asked for 7 approvals and hit its budget; with it, 2 approvals and a clean escalation.</p>''',
        'advanced': '''
<p><strong>Idempotent resume.</strong> The checkpoint holds what the agent has already observed (the run, the duplicate count). After a crash at step 3 the resumed run continues at step 4 and runs the dedupe once, not twice. Writes that cannot be made idempotent need a write log checked before each write.</p>
<p><strong>Grading on state.</strong> The grader reads the runs and staging tables: the outcome must match the incident kind and no duplicates may remain. An agent that says "fixed" while the job is still failing fails the test. This is the same rule as in the evaluation chapter: trust the database, not the transcript.</p>
<p><strong>pass@1 versus pass^k.</strong> pass@1 is the share of single attempts that succeed; pass^k is the share of incidents where all k runs succeed. Operations care about pass^k: at a 25% slip rate the agent is right 83% of the time but reliable on only 67% of incidents. The unreliable ones (late data and permission errors) show where to add a guard: after a terminal outcome, the loop should refuse further writes.</p>''',
        'architect': '''
<p><strong>Scoping the first project.</strong> Pick one workflow with frequent, repetitive incidents, a clear definition of done in data, and low-risk actions. Write down what the agent may do, what it must hand over, and the measured baseline (time to resolve, on-call pages). Start with read-only diagnosis, then approved writes, then automatic writes for the safest kinds only.</p>
<p><strong>Production path.</strong> The same structure scales: the registry becomes an MCP server or tool gateway with permissions, the approver becomes a review queue, checkpoints move to a durable store, traces go to the observability stack, and the evaluation suite runs in CI on every prompt, model or tool change.</p>
<p><strong>Five more projects on the same skeleton.</strong> Only the tools, the expected outcomes and the grader change:</p>
<ul>
<li><strong>SQL agent</strong>: tools list tables, describe a table, run a read-only query with a row limit; grader compares the answer with a reference query result.</li>
<li><strong>Spark tuning agent</strong>: tools read the query plan, stage metrics and skew statistics, and propose a config or a salting change for approval; grader reruns the job and checks run time and output equality.</li>
<li><strong>Data quality agent</strong>: tools profile columns and propose expectations; writes add rules in warn mode first; grader checks the rules against labelled good and bad batches.</li>
<li><strong>Lineage agent</strong>: tools parse SQL and job definitions into edges; grader compares the extracted graph with a hand-checked edge list (precision and recall).</li>
<li><strong>Metadata agent</strong>: tools draft table and column descriptions and tags from samples and usage; writes go to a review queue; grader checks for PII tags on known sensitive columns and a reviewer acceptance rate.</li>
</ul>
<p><strong>Exit plan.</strong> Keep a kill switch, a manual runbook for every incident kind, and a monthly review of the agent\'s value against its cost and the time people spend approving its actions.</p>''',
    },
    'diagrams': [
        {'id': 'arch', 'title': 'Pipeline doctor architecture',
         'caption': 'Every write passes the approver; every step is checkpointed and traced.',
         'svg': '''<svg viewBox="0 0 680 190" role="img" aria-labelledby="pd-t pd-d" class="dg">
<title id="pd-t">Pipeline doctor architecture</title>
<desc id="pd-d">A failed job enters the agent loop. The policy chooses a tool; the tool registry checks typed arguments and sends write tools to the approver; tools act on the jobs database. After each step the state is checkpointed and a trace span is written. A grader checks the database after the run.</desc>
<rect class="dg-box" x="10" y="20" width="120" height="50"/><text class="dg-txt" x="20" y="50">failed job</text>
<rect class="dg-acc" x="160" y="20" width="160" height="50"/><text class="dg-txt" x="170" y="42">agent loop</text><text class="dg-mut" x="170" y="60">policy, budget 8</text>
<rect class="dg-box" x="350" y="20" width="150" height="50"/><text class="dg-txt" x="360" y="42">tool registry</text><text class="dg-mut" x="360" y="60">typed, read/write</text>
<rect class="dg-box" x="530" y="20" width="140" height="50"/><text class="dg-txt" x="540" y="50">approver</text>
<rect class="dg-box" x="350" y="120" width="150" height="50"/><text class="dg-txt" x="360" y="150">jobs database</text>
<rect class="dg-box" x="160" y="120" width="160" height="50"/><text class="dg-txt" x="170" y="142">checkpoint</text><text class="dg-mut" x="170" y="160">+ trace span</text>
<rect class="dg-box" x="530" y="120" width="140" height="50"/><text class="dg-txt" x="540" y="150">grader</text>
<line class="dg-line" x1="130" y1="45" x2="160" y2="45"/><line class="dg-line" x1="320" y1="45" x2="350" y2="45"/><line class="dg-line" x1="500" y1="45" x2="530" y2="45"/>
<line class="dg-line" x1="425" y1="70" x2="425" y2="120"/><line class="dg-line" x1="240" y1="70" x2="240" y2="120"/><line class="dg-line" x1="500" y1="145" x2="530" y2="145"/></svg>'''},
        {'id': 'eval', 'title': 'Reliability under model slips',
         'caption': '12 incidents, 3 runs each, graded on the database.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="pe-t pe-d" class="dg">
<title id="pe-t">pass@1 and pass^3 by slip rate</title>
<desc id="pe-d">With no slips, pass@1 and pass^3 are both 100%. At a 10% slip rate, pass@1 is 94% and pass^3 92%. At 25%, pass@1 is 83% and pass^3 67%.</desc>
<text class="dg-txt" x="10" y="28">slip 0</text><rect class="dg-box" x="130" y="16" width="400" height="12"/><rect class="dg-acc" x="130" y="30" width="400" height="12"/><text class="dg-mut" x="540" y="36">100% / 100%</text>
<text class="dg-txt" x="10" y="72">slip 0.1</text><rect class="dg-box" x="130" y="60" width="376" height="12"/><rect class="dg-acc" x="130" y="74" width="368" height="12"/><text class="dg-mut" x="540" y="80">94% / 92%</text>
<text class="dg-txt" x="10" y="116">slip 0.25</text><rect class="dg-box" x="130" y="104" width="332" height="12"/><rect class="dg-acc" x="130" y="118" width="268" height="12"/><text class="dg-mut" x="540" y="124">83% / 67%</text>
<text class="dg-mut" x="130" y="145">upper bar pass@1, lower bar pass^3</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run a complete pipeline doctor agent: trace one incident, exercise approval rejection and crash recovery, and evaluate reliability across model slip rates.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>doctor.py</code> builds an in-memory SQLite database with 12 failed jobs, a tool registry with read and write permissions, a seeded rule-based policy that stands in for the model (with a configurable slip rate), the agent loop with budget, checkpoints and traces, and a grader. <code>doctor_lab.py</code> runs five sections.</p>',
        'steps': [
            '<strong>Run</strong> <code>python doctor_lab.py</code> and read the trace for <code>billing_gold</code>. Which steps needed approval?',
            '<strong>Remove</strong> the <code>rejected</code> rule from <code>policy</code> and re-run section 3. Count approvals and steps.',
            '<strong>Add</strong> a guard: after a terminal outcome (fixed, waiting, escalated) the registry refuses further writes for that job. Re-run section 5 and compare pass^3 at slip 0.25.',
            '<strong>Add</strong> a fifth incident kind (for example, disk full) with its expected outcome, a tool and a grader rule.',
            '<strong>Replace</strong> <code>policy</code> with a call to a real model that returns one tool call per step, keeping the registry, approver and grader unchanged.',
        ],
        'code': [
            tested('doctor.py: tools, policy, loop and grader', 'pipeline_doctor/doctor.py'),
            tested('doctor_lab.py', 'pipeline_doctor/doctor_lab.py', 'pipeline_doctor/doctor_lab'),
            tested('test_doctor.py', 'pipeline_doctor/test_doctor.py'),
            snippet('Swapping the stand-in policy for a model call (untested)', '''def model_policy(state, rnd, slip):
    """Ask the model for one tool call; the registry still validates and the approver still gates writes."""
    reply = client.messages.create(
        model=MODEL, max_tokens=1024, system=SYSTEM_PROMPT, tools=TOOL_SCHEMAS,
        messages=render_history(state))
    for block in reply.content:
        if block.type == "tool_use":
            return block.name, block.input
    return "done", {}''', 'python', 'untested'),
        ],
        'verify': ul('billing_gold: get_run, count_duplicates (2), dedupe_staging, rerun; done in 4 steps and graded True.',
                     'Rejected cast rule: escalated to data-platform after 3 steps and 2 approvals.',
                     'Crash after step 3: resumed at step 4, dedupe ran once, graded True.',
                     'Slip 0: 100% / 100%, 2.8 steps, 18 approvals per run. Slip 0.25: 83% / 67%.'),
        'extend': ul('Persist checkpoints and traces to SQLite tables and build a run history view.', 'Add a cost budget per run using the previous chapter\'s cost model.', 'Run the evaluation suite as a unittest in CI with a pass^3 threshold.'),
    },
    'scenarios': [
        {'id': 'sc-scope', 'title': 'Choosing the first agent project', 'industry': 'Utilities', 'kind': 'Scoping', 'context': 'A data platform team wanted to "add an agent" and had five candidate ideas.', 'architecture': 'Airflow and a lakehouse with 600 jobs.', 'volume': 'About 40 failed jobs a week.',
         'problem': 'No agreement on what the agent should do or how to judge it.', 'symptoms': ul('Ideas ranged from chat over the catalogue to automatic schema changes.', 'No baseline numbers.'), 'impact': 'Months of discussion, no project.',
         'investigation': ol('Count incident kinds from four weeks of on-call logs.', 'Measure time to resolve by kind.', 'Rate each kind by risk of the fix.'), 'root_cause': 'The project was chosen by technology, not by a measured, repetitive workflow.', 'mitigation': 'Pause the open-ended ideas.',
         'solution': 'Start with failed-job triage: four kinds covered 70% of incidents, each with a definition of done in data. Phase 1 read-only diagnosis, phase 2 approved fixes for drift and duplicates, phase 3 automatic marking of late data.',
         'steps': ol('Baseline.', 'Scope the kinds.', 'Read-only release.', 'Approved writes.', 'Review value monthly.'),
         'code': snippet('Project charter (untested)', '''agent: pipeline-doctor
workflow: failed nightly jobs
in_scope: [schema_drift, duplicate_keys, late_upstream, permission_denied]
may_do: [read runs, add cast rule*, dedupe staging*, rerun*, mark waiting, open ticket]   # * needs approval
must_hand_over: [permission changes, data deletion outside staging, anything unknown]
baseline: {median_time_to_resolve_min: 74, pages_per_week: 40}
success: {pass_hat_3: 0.95, median_time_to_resolve_min: 15}
exit: kill switch + manual runbook per kind''', 'yaml', 'untested'),
         'alternatives': ul('Catalogue chat assistant first.', 'Buy an incident tool.'), 'tradeoffs': 'Narrow scope gives less headline value but measurable results.', 'validation': 'Median time to resolve dropped against the baseline.', 'monitoring': 'Outcomes by kind and approval load.',
         'interview': '"Pick the workflow with a definition of done in data, then build the agent."'},
        {'id': 'sc-storm', 'title': 'The approval storm', 'industry': 'Finance', 'kind': 'Human in the loop', 'context': 'An agent kept asking for the same fix after reviewers rejected it.', 'architecture': 'Agent loop with an approval queue.', 'volume': 'Dozens of requests per incident.',
         'problem': 'Reviewers received repeated requests and started approving to make them stop.', 'symptoms': ul('Same tool and arguments requested many times.', 'Runs ended at the step budget.'), 'impact': 'Rubber-stamped approvals and a risky schema change.',
         'investigation': ol('Trace the rejected run.', 'Check how the loop records tool errors.'), 'root_cause': 'A rejection came back as a generic error, and the policy treated it as transient.', 'mitigation': 'Rate limit approval requests per run.',
         'solution': 'Return a distinct rejection result; record it in state; the policy hands over with a ticket and never re-requests the same write in that run.',
         'steps': ol('Distinct rejection result.', 'Policy rule.', 'Test it.', 'Monitor requests per run.'),
         'code': snippet('Rejection becomes a handover (from the lab)', '''if obs.get('rejected'):                                   # a human said no: hand over, do not retry
    if not obs.get('ticket'):
        return ('open_ticket', {'job': job, 'team': 'data-platform', 'body': f"{job}: fix rejected by approver"})
    return ('done', {})''', 'python', 'untested'),
         'alternatives': ul('Let the reviewer edit the action.'), 'tradeoffs': 'Some fixable incidents go to people.', 'validation': 'Approvals per run fell from 7 to 2 in the test case.', 'monitoring': 'Approval requests per run and repeat requests.',
         'interview': '"A rejection is a decision, not an error to retry."'},
        {'id': 'sc-claims', 'title': 'Fixed, said the agent', 'industry': 'Retail', 'kind': 'Evaluation', 'context': 'An agent\'s summaries claimed 96% of incidents fixed.', 'architecture': 'Self-reported outcomes in a dashboard.', 'volume': '300 incidents a month.',
         'problem': 'On-call kept finding jobs still failing.', 'symptoms': ul('Jobs marked fixed but status failed.', 'Duplicates still in staging.'), 'impact': 'Lost trust and missed SLAs.',
         'investigation': ol('Compare summaries with run tables.', 'Re-run a sample.'), 'root_cause': 'Outcomes came from the agent\'s text, not from the data.', 'mitigation': 'Manual spot checks.',
         'solution': 'Grade from state: job status, outcome column and duplicate counts; report pass^k over repeated runs; show the state-based rate on the dashboard.',
         'steps': ol('Grader on tables.', 'Repeat runs.', 'Dashboard from grader.'),
         'code': snippet('State-based grader (from the lab)', '''def grade(db, job, kind):
    outcome = db.execute('SELECT outcome FROM runs WHERE job = ?', (job,)).fetchone()[0]
    dup = db.execute('SELECT COUNT(*) - COUNT(DISTINCT k) FROM staging WHERE job = ?', (job,)).fetchone()[0]
    return outcome == EXPECTED[kind] and dup == 0''', 'python', 'untested'),
         'alternatives': ul('LLM judge over transcripts.'), 'tradeoffs': 'Needs a definition of done per kind.', 'validation': 'Reported and graded rates agree.', 'monitoring': 'Graded success by kind.',
         'interview': '"Grade the database, not the transcript."'},
    ],
    'questions': [
        Q(1, 'E', 'parts', 'Conceptual', 'Name the parts of the pipeline doctor.', 'Six.', 'Tool registry with permissions, policy (model), bounded loop, approver, checkpoints and traces, and a state-based grader.', 'Structure.', 'Just a prompt.', 'Missing the grader.', 'Parts list.'),
        Q(2, 'E', 'kinds', 'Conceptual', 'What is the right outcome for a permission error?', 'Boundary.', 'Escalate with a ticket; the agent must not grant itself access.', 'Safety.', 'Retry.', 'Self-granting.', 'Hand over.'),
        Q(3, 'E', 'late', 'Multiple choice', 'Late upstream data should be handled how?', 'Not a fault.', 'Mark the job as waiting.', 'Outcomes.', 'Rerun now.', 'Treating lateness as a bug.', 'Wait.', '#lab',
          options=['Mark the job as waiting', 'Rerun immediately', 'Open a ticket to access team', 'Delete the partition'], answer=0),
        Q(4, 'E', 'approve', 'Conceptual', 'Which tools need approval in the lab?', 'Permission.', 'Every write tool: add_cast_rule, dedupe_staging, rerun, mark_waiting, open_ticket. Reads do not.', 'Controls.', 'All tools.', 'Approving reads.', 'Writes only.'),
        Q(5, 'I', 'reject', 'Scenario', 'An approver rejects a fix. What should the agent do?', 'Decision.', 'Record the rejection, stop that path and hand over with a ticket; never re-request the same write in the run.', 'HITL.', 'Retry until approved.', 'Approval storms.', 'Hand over.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute pass@1 and pass^k from per-incident result lists.', 'Two rates.', "def rates(per_incident):\n    flat = [ok for v in per_incident.values() for ok in v]\n    return sum(flat) / len(flat), sum(all(v) for v in per_incident.values()) / len(per_incident)", 'Evaluation.', 'Average only.', 'Ignoring repeats.', 'all() per incident.', '#lab',
          output='   0.25             83%     67%    3.9           31.3'),
        Q(7, 'I', 'resume', 'Scenario', 'The worker crashes after dedupe. How do you avoid deduping twice?', 'Checkpoint.', 'Checkpoint the observed state after each step and resume from it; make writes idempotent or check a write log.', 'Durability.', 'Start over.', 'Blind restarts.', 'Resume.', '#lab'),
        Q(8, 'I', 'typed', 'Conceptual', 'Why validate tool arguments before approval?', 'Order.', 'Invalid calls should fail fast without asking a human; reviewers see only well-formed actions.', 'Registry.', 'Let tools crash.', 'Approving malformed calls.', 'Validate first.'),
        Q(9, 'A', 'guard', 'Architecture design', 'At slip 0.25, late and permission incidents were unreliable. Why, and what guard fixes it?', 'Undo.', 'A stray rerun after the terminal step overwrote the outcome; the registry should refuse writes for a job after a terminal outcome.', 'Robustness.', 'Lower the slip only.', 'Trusting the model.', 'Terminal guard.', '#lab'),
        Q(10, 'A', 'scope', 'Architecture design', 'How do you choose an agent\'s first workflow?', 'Measure.', 'Frequent, repetitive, a definition of done in data, low-risk actions, and a baseline to beat.', 'Scoping.', 'Most impressive demo.', 'No baseline.', 'Charter.', '#scenarios'),
        Q(11, 'A', 'phases', 'Technology selection', 'Plan the release phases for the pipeline doctor.', 'Trust ladder.', 'Read-only diagnosis, then approved writes, then automatic writes for the safest kinds, each gated on pass^k.', 'Rollout.', 'Full autonomy day one.', 'Skipping read-only.', 'Ladder.', '#concepts'),
        Q(12, 'A', 'prod', 'Configuration', 'What changes when the lab design goes to production?', 'Durable.', 'Registry behind MCP or a gateway, approvals in a review queue, durable checkpoints, traces in observability, eval suite in CI, kill switch.', 'Operations.', 'Nothing.', 'In-memory state.', 'Map each part.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design an agent platform pattern that 10 teams can reuse for operational agents.', 'Template.', 'Shared registry with permissions, approval service, checkpoint store, trace format, grader harness and charter template; teams supply tools, policies and graders.', 'Synthesis.', 'Each team builds alone.', 'No shared controls.', 'Platform.', '#concepts'),
        Q(14, 'X', 'value', 'Scenario', 'After three months reviewers spend 6 hours a week approving. Is the agent worth it?', 'Unit economics.', 'Compare time to resolve, pages avoided and approval time against the baseline; move safe kinds to automatic, drop kinds with low value.', 'Value.', 'Keep it regardless.', 'Ignoring approval cost.', 'Measured review.', '#concepts'),
        Q(15, 'X', 'fail', 'Open-ended', 'Where do agent projects usually fail, and how does this design address each?', 'Seams.', 'Ignored tool errors (typed results), retry storms (rejection handover), repeated writes (checkpoints), false success (state grading), runaway loops (budget), unclear scope (charter).', 'Strategy.', 'Model quality only.', 'Blaming the model.', 'Seams.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting the agent\'s summary', 'It sounds confident.', 'Jobs still failing.', 'Grade the database.', 'None.'),
        M('Retrying after a rejection', 'Errors feel transient.', 'Approval storms.', 'Rejection means hand over.', 'Explicit "try another fix" feedback.'),
        M('Restarting runs from scratch after a crash', 'Simple.', 'Repeated writes.', 'Checkpoint and resume.', 'Read-only agents.'),
        M('Approving malformed tool calls', 'Validation skipped.', 'Reviewers waste time.', 'Validate before approval.', 'None.'),
        M('Choosing the project by technology', 'Exciting demos.', 'No measurable value.', 'Charter with baseline.', 'Research spikes.'),
        M('Measuring only pass@1', 'One number.', 'Unreliable incidents hidden.', 'Report pass^k.', 'Single-shot tasks.')],
    'decision': {'intro': 'What should the doctor do with each incident kind?', 'rows': [
        ('Schema drift', 'Add cast rule (approved), rerun', 'Fixable within staging rules.'),
        ('Duplicate keys', 'Count, dedupe staging (approved), rerun', 'Fixable and verifiable.'),
        ('Late upstream data', 'Mark waiting', 'Not a fault; rerun would fail.'),
        ('Permission denied', 'Ticket to access team', 'Never self-grant access.'),
        ('Unknown error', 'Ticket to on-call', 'Outside the charter.')]},
    'assessment': {
        'quiz': [
            Z('Steps', 'Steps for billing_gold?', ['4', '2', '8', '3'], 'get_run, count, dedupe, rerun.'),
            Z('Reject', 'After a rejected cast rule, the outcome is?', ['Escalated', 'Fixed', 'Waiting', 'Budget hit'], 'Ticket to data-platform.'),
            Z('Resume', 'Dedupe runs after crash and resume?', ['1', '2', '0', '3'], 'Checkpoint.'),
            Z('Clean', 'Approvals per run at slip 0?', ['18', '12', '31.3', '7'], 'Drift and dupes 2 writes each, late and permission 1, times 3 of each kind.'),
            Z('Pass', 'pass^3 at slip 0.25?', ['67%', '83%', '92%', '100%'], 'All three runs right.'),
            Z('Weak', 'Which kinds were unreliable at slip 0.25?', ['Late and permission', 'Drift and dupes', 'All', 'None'], 'A stray rerun undid the outcome.')],
        'assignment': '<p>Write a charter for an operational agent in your environment (workflow, incident kinds, allowed and handed-over actions, baseline, success metrics, exit plan). Implement it on the lab skeleton with at least three kinds, a state-based grader and a pass^3 evaluation.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: charter 3, tools and approvals 2, grader 3, evaluation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Parts: registry, policy, loop, approver, checkpoint, trace, grader.', 'Each incident kind has one right outcome.', 'Rejection means hand over.', 'Resume from checkpoints.', 'Grade the database.', 'Report pass^k.'],
        'terms': [('Policy', 'The component that picks the next tool call.'), ('Terminal outcome', 'Fixed, waiting or escalated.'), ('pass^k', 'All k runs succeed.'), ('Charter', 'Scope, boundaries and success for an agent.'), ('Slip', 'A plausible but wrong next step.')],
        'configs': [('budget', 'run_agent', 'Max steps per run'), ('slip', 'evaluate', 'Stand-in model error rate'), ('approver', 'Tools', 'Gate for write tools'), ('EXPECTED', 'doctor.py', 'Right outcome per kind')],
        'practices': ['Typed tools with permissions.', 'Distinct rejection results.', 'Checkpoint after every step.', 'Evaluation suite in CI.'],
        'talking': ['A rejection is a decision.', 'Grade the database, not the transcript.', 'Pick the workflow before the framework.']},
    'references': [
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Workflows versus agents and practical patterns.'},
        {'title': 'Anthropic documentation: tool use', 'url': 'https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/overview', 'version': 'current', 'note': 'Tool definitions and the tool call loop.'},
        {'title': 'Model Context Protocol specification', 'url': 'https://modelcontextprotocol.io/specification', 'version': '2026-07-28', 'note': 'Exposing tools to agents through servers.'},
        {'title': 'Yao et al.: tau-bench', 'url': 'https://arxiv.org/abs/2406.12045', 'version': '2024', 'note': 'State-based grading and the pass^k metric for agents.'}],
}
