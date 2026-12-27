"""Chapter: Agents, chatbots and deterministic workflows (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_vs_workflow (Python standard
library, deterministic model stand-ins). Framework and orchestration examples appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agents-vs-workflows',
    'title': 'Agents, Chatbots and Deterministic Workflows: When to Use Which',
    'description': 'Solve one triage task as a workflow, a chatbot and an agent, compare accuracy, cost and variance, '
                   'and combine them.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Model behaviour simulated with seeded stand-ins.',
    'lab_minutes': 30,
    'prerequisites': ['Generative AI fundamentals (Module 16).', 'Basic pipeline operations: runs, logs and alerts.'],
    'objectives': [
        'Define workflow, chatbot and agent by who decides the next step.',
        'Compare the three on accuracy for known and new cases, cost, variance and auditability.',
        'Recognise tasks where an agent adds value and tasks where it only adds risk.',
        'Design a hybrid: deterministic steps first, an agent for the open-ended remainder.',
    ],
    'why': '<p>"Let\'s build an agent" is often the first idea and not always the right one. If the steps are known, code runs them exactly, cheaply and the same way every time. If only an answer is needed and the information is in the question, one model call is enough. An agent, where a model chooses the next step and calls tools in a loop, pays off when the path depends on what it finds.</p>'
           '<p>The lab triages 60 pipeline failure alerts at Corvane Engineering three ways. Rules for the five known failure types get all 50 known alerts right and escalate the 10 new ones. A chatbot that sees only the alert title is right 18% of the time. A tool-using agent handles every new case through runbook search, but makes 3 wrong calls on known ones and uses 3.2 model calls per alert, with paths from 3 to 7 steps for the same alert. Rules first and the agent only for escalations gets every alert right at 0.5 model calls per alert.</p>',
    'roles': ['AI Application Developer', 'Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A decision rule for workflow, chatbot or agent.', 'A measured comparison on one task.', 'A hybrid design pattern.'],
    'concepts': {
        'simple': ul(
            '<strong>Deterministic workflow</strong>: code decides every step. Same input, same path, same output.',
            '<strong>Chatbot (single call)</strong>: one model call answers from the prompt and its training; no tools, no loop.',
            '<strong>Workflow with LLM steps</strong>: code decides the path, a model does one step such as classify or summarise.',
            '<strong>Agent</strong>: a model decides the next action, calls tools, reads the results and repeats until done or stopped.',
            '<strong>Escalation</strong>: handing a case to a person when the system cannot decide safely.'),
        'intermediate': '''
<p><strong>Who decides the next step?</strong> That is the useful distinction. In a workflow the code does; in an agent the model does. Everything else follows: workflows are predictable, testable and cheap; agents are flexible but vary between runs, cost more calls and need guardrails on every action.</p>
<p><strong>The lab\'s numbers.</strong> Workflow: 100% on known failures, 0 wrong answers, 10 escalations, no model calls. Chatbot: 18% right because it cannot see the logs. Agent: 94% on known and 100% on new failures, 3 wrong answers, 3.2 calls per alert. Each design wins somewhere.</p>
<p><strong>Information beats intelligence.</strong> The chatbot is not "less clever"; it lacks the evidence. Before choosing a design, ask where the information needed for the answer lives and how it is reached.</p>''',
        'advanced': '''
<p><strong>Variance is a property to manage.</strong> The same alert took 3, 4, 3, 4 and 7 steps in five agent runs. Variance makes testing statistical, not exact: run each test case several times and gate on rates. Budgets (steps, calls, time, cost) cap the long tail.</p>
<p><strong>Hybrid designs.</strong> Common patterns: a router (classify, then run a fixed path per class); rules first with agent fallback; an agent that proposes and a workflow that executes approved actions; a workflow with an agentic step inside a bounded sandbox. In the lab, rules first plus agent fallback keeps workflow accuracy on known cases and agent coverage on new ones, at a sixth of the agent\'s calls.</p>
<p><strong>Promote learnings into code.</strong> When the agent keeps solving the same new failure type the same way, turn it into a rule. Agents explore; workflows exploit.</p>''',
        'architect': '''
<p><strong>Decision criteria.</strong> Use a workflow when steps are known and stable, errors are costly and audits need exact replay. Use single LLM calls inside workflows for language tasks with clear inputs. Use an agent when the path depends on findings, inputs vary widely, a wrong step is recoverable or reviewed, and you can bound actions with permissions and approvals.</p>
<p><strong>Total cost.</strong> Count model calls and tokens, latency, evaluation effort, guardrail engineering and incident risk. Agents shift cost from writing rules to running and governing models.</p>
<p><strong>Governance.</strong> Whatever the design, log decisions with inputs and evidence, keep write actions behind approvals, and make the escalation path to people explicit and fast.</p>''',
    },
    'diagrams': [
        {'id': 'spectrum', 'title': 'Who decides the next step',
         'caption': 'From fully coded to model-driven; most production systems sit in the middle.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="aw-t aw-d" class="dg">
<title id="aw-t">Design spectrum</title>
<desc id="aw-d">Four designs from left to right: deterministic workflow, workflow with LLM steps, router plus fixed paths, and agent. Predictability falls and flexibility rises from left to right.</desc>
<rect class="dg-box" x="10" y="30" width="145" height="50"/><text class="dg-txt" x="20" y="52">workflow</text><text class="dg-mut" x="20" y="70">code decides</text>
<rect class="dg-box" x="175" y="30" width="145" height="50"/><text class="dg-txt" x="185" y="52">workflow + LLM step</text><text class="dg-mut" x="185" y="70">code decides path</text>
<rect class="dg-box" x="340" y="30" width="145" height="50"/><text class="dg-txt" x="350" y="52">router + paths</text><text class="dg-mut" x="350" y="70">model picks a path</text>
<rect class="dg-acc" x="505" y="30" width="145" height="50"/><text class="dg-txt" x="515" y="52">agent</text><text class="dg-mut" x="515" y="70">model picks each step</text>
<text class="dg-mut" x="10" y="110">more predictable, cheaper, easier to audit</text><text class="dg-mut" x="420" y="110">more flexible, more variance</text></svg>'''},
        {'id': 'results', 'title': 'Triage results by design',
         'caption': '60 alerts: 50 known types, 10 new types.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ar-t ar-d" class="dg">
<title id="ar-t">Triage comparison</title>
<desc id="ar-d">Workflow: 100% known, 0% new, 10 escalated, 0 calls. Chatbot: 18% known, 0% new. Agent: 94% known, 100% new, 3.2 calls. Hybrid: 100% known, 100% new, 0.5 calls.</desc>
<text class="dg-txt" x="10" y="30">workflow</text><text class="dg-mut" x="140" y="30">known 100%, new 0% (10 escalated), 0 calls</text>
<text class="dg-txt" x="10" y="62">chatbot</text><text class="dg-mut" x="140" y="62">known 18%, new 0%, 51 wrong answers</text>
<text class="dg-txt" x="10" y="94">agent</text><text class="dg-mut" x="140" y="94">known 94%, new 100%, 3 wrong, 3.2 calls</text>
<rect class="dg-acc" x="5" y="108" width="630" height="30"/><text class="dg-txt" x="10" y="128">rules + agent</text><text class="dg-mut" x="140" y="128">known 100%, new 100%, 0 wrong, 0.5 calls</text></svg>'''},
    ],
    'lab': {
        'goal': 'Triage 60 pipeline failures with a workflow, a chatbot and an agent, measure each, then combine workflow and agent.',
        'setup': '<p>Python 3.10 or later, standard library only. Alerts carry logs with one error line. The workflow uses regular expressions for five known failure types. The chatbot stand-in sees only the alert title. The agent stand-in reads logs and searches runbooks in a loop, with a seeded chance of detours and wrong conclusions to mimic model variance. Numbers show the shape of each design, not a particular model\'s quality.</p>',
        'steps': [
            '<strong>Run</strong> <code>python triage_lab.py</code>. Which design would you trust to act without review?',
            '<strong>Raise</strong> the agent\'s <code>slip</code> to 0.2. How do wrong answers and calls change?',
            '<strong>Add</strong> a rule for the disk-full failure. How do hybrid calls per alert change?',
            '<strong>Give</strong> the chatbot the log lines in its "prompt". Which design does it now resemble?',
        ],
        'code': [
            tested('triage.py: alerts, workflow, chatbot, agent and scoring', 'agent_vs_workflow/triage.py'),
            tested('triage_lab.py', 'agent_vs_workflow/triage_lab.py', 'agent_vs_workflow/triage_lab'),
            tested('test_triage.py', 'agent_vs_workflow/test_triage.py'),
        ],
        'verify': ul('Workflow: 100% known, 10 escalated, 0 calls.', 'Chatbot: 18% known, 51 wrong answers.',
                     'Agent: 94% known, 100% new, 3 wrong, 3.2 calls; 3 to 7 steps for one alert.', 'Hybrid: all correct at 0.5 calls per alert.'),
        'extend': ul('Add a router that classifies the alert first and only calls the agent for "unknown".', 'Log every agent run and count how often each new failure type repeats, as candidates for new rules.'),
    },
    'scenarios': [
        {'id': 'sc-overkill', 'title': 'An agent for a fixed process', 'industry': 'Utilities', 'kind': 'Design choice', 'context': 'Nightly meter-data reconciliation with five fixed steps.', 'architecture': 'An agent with tools for each step.', 'volume': '1 run a night.',
         'problem': 'Occasional skipped steps and different outputs for the same input.', 'symptoms': ul('Audit cannot replay a run.', 'Model costs for a deterministic job.'), 'impact': 'Finance distrusts the numbers.',
         'investigation': ol('Compare agent traces across nights.', 'List decisions the model actually makes.'), 'root_cause': 'No decision required a model; the path was always the same.', 'mitigation': 'Freeze the agent\'s plan.',
         'solution': 'Replace with an orchestrated workflow; keep one LLM step to summarise anomalies for people.',
         'steps': ol('Encode steps.', 'Add tests.', 'LLM summary step.', 'Retire agent.'),
         'code': snippet('Orchestrated workflow with one LLM step (untested)', '''# Airflow-style DAG: code decides the path, a model only writes the summary
extract >> reconcile >> check_totals >> load
check_totals >> summarise_anomalies      # LLM step: input = anomaly table, output = text for the ops channel''', 'python', 'untested'),
         'alternatives': ul('Agent kept for ad hoc investigation only.'), 'tradeoffs': 'Less flexible.', 'validation': 'Identical outputs on replay.', 'monitoring': 'Step success and summary review.',
         'interview': '"If the steps are known, code them; models are for decisions, not ceremonies."'},
        {'id': 'sc-rules', 'title': 'Rules that never caught up', 'industry': 'E-commerce', 'kind': 'Coverage', 'context': 'A rule-based triage bot for pipeline alerts.', 'architecture': '120 regex rules, escalation to on-call.', 'volume': '300 alerts a week.',
         'problem': 'On-call drowns in escalations from new failure types.', 'symptoms': ul('35% of alerts escalated.', 'Rules backlog grows.'), 'impact': 'Slow recovery, tired engineers.',
         'investigation': ol('Cluster escalated alerts.', 'Measure repeat rate of new types.'), 'root_cause': 'Long tail of new failure types.', 'mitigation': 'Add the top ten rules.',
         'solution': 'Rules first, a read-only investigating agent for escalations, approvals for actions, and promotion of repeated agent findings into rules.',
         'steps': ol('Agent for escalations.', 'Read-only tools.', 'Weekly rule promotion.'),
         'code': snippet('Rules first, agent fallback (untested)', '''def triage(alert):
    result = rules.match(alert)
    if result:
        return result                          # exact, free, auditable
    report = investigator_agent.run(alert, tools=READ_ONLY_TOOLS, max_steps=8)
    return {"status": "needs_review", "report": report}''', 'python', 'untested'),
         'alternatives': ul('More rules only.'), 'tradeoffs': 'Model cost on the tail.', 'validation': 'Escalation rate and accuracy on reviewed cases.', 'monitoring': 'Agent calls per alert.',
         'interview': '"Workflows for the head of the distribution, agents for the tail."'},
        {'id': 'sc-chatbot', 'title': 'The chatbot that guessed', 'industry': 'Telecoms', 'kind': 'Information access', 'context': 'Engineers asked a chat assistant why jobs failed.', 'architecture': 'Chat model with no tools.', 'volume': '50 questions a day.',
         'problem': 'Confident but wrong explanations.', 'symptoms': ul('Answers name common causes regardless of logs.', 'No citations.'), 'impact': 'Wasted investigation time.',
         'investigation': ol('Compare answers with logs.', 'Check what context the model had.'), 'root_cause': 'The model never saw the logs.', 'mitigation': 'Ask users to paste logs.',
         'solution': 'Give the assistant read-only tools for runs and logs (an agent) or fetch logs in code before one model call (a workflow with an LLM step).',
         'steps': ol('Log fetch.', 'Citations.', 'Evaluation set.'),
         'code': snippet('Workflow with an LLM step that sees evidence (untested)', '''logs = runs_api.get_logs(run_id, level="ERROR", max_lines=50)
answer = llm.complete(prompt=EXPLAIN_TEMPLATE.format(alert=alert, logs=logs))''', 'python', 'untested'),
         'alternatives': ul('Agent with log tools.'), 'tradeoffs': 'Fetching all logs costs tokens.', 'validation': 'Accuracy against labelled failures.', 'monitoring': 'Answers with citations.',
         'interview': '"The model can only be right about what it can see."'},
    ],
    'questions': [
        Q(1, 'E', 'define', 'Conceptual', 'What distinguishes an agent from a workflow?', 'Next step.', 'In an agent the model decides the next action in a loop; in a workflow code decides every step.', 'Foundations.', 'Agents use LLMs.', 'Defining by technology.', 'Who decides.'),
        Q(2, 'E', 'chatbot', 'Conceptual', 'Why did the chatbot score 18%?', 'Evidence.', 'It saw only the alert title, not the logs, so it could only guess common causes.', 'Information access.', 'Weak model.', 'Blaming intelligence.', 'Missing evidence.', '#lab'),
        Q(3, 'E', 'workflow', 'Multiple choice', 'When is a deterministic workflow the best choice?', 'Known steps.', 'When the steps are known and stable and errors are costly.', 'Design.', 'When inputs vary widely.', 'Agent by default.', 'Known path.', '#concepts',
          options=['Steps known and stable, errors costly', 'Inputs vary widely', 'Paths depend on findings', 'No tools available'], answer=0),
        Q(4, 'E', 'escalate', 'Conceptual', 'Why is escalation a feature, not a failure?', 'Honesty.', 'It hands uncertain cases to people instead of guessing; the workflow escalated 10 new cases with 0 wrong answers.', 'Safety.', 'It means the system failed.', 'Hiding uncertainty.', 'Safe default.'),
        Q(5, 'I', 'variance', 'Scenario', 'The same alert took 3 to 7 steps across runs. How do you test such a system?', 'Statistics.', 'Run each case several times, gate on success rates and budgets, and cap steps and cost.', 'Testing.', 'One run per case.', 'Exact-match tests.', 'Repeated runs.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a rules-first triage that falls back to an agent function.', 'Fallback.', "def triage(alert, rules, agent):\n    for pattern, answer in rules:\n        if pattern.search(alert['error']):\n            return answer, 'rule'\n    return agent(alert), 'agent'", 'Hybrid.', 'Agent first.', 'No escalation path.', 'Rules then agent.', '#lab',
          output='known right 100%, new right 100%, wrong answers 0, LLM calls per alert 0.5'),
        Q(7, 'I', 'cost', 'Scenario', 'The agent used 3.2 calls per alert; the hybrid 0.5. Where does the saving come from?', 'Head vs tail.', 'Known failures (most alerts) are handled by free rules; only the tail reaches the agent.', 'Cost.', 'Smaller model.', 'Running agents on everything.', 'Route the head.', '#lab'),
        Q(8, 'I', 'llmstep', 'Conceptual', 'Give an example of a workflow with an LLM step.', 'Bounded.', 'A pipeline that fetches failed-run logs in code, asks a model to summarise them, and posts the summary; the model never chooses the path.', 'Patterns.', 'Agent.', 'Confusing with agents.', 'Model inside fixed path.'),
        Q(9, 'A', 'promote', 'Scenario', 'The agent solves disk-full failures the same way each week. What next?', 'Promote.', 'Turn it into a rule or runbook automation with tests; keep the agent for genuinely new cases.', 'Lifecycle.', 'Leave it.', 'Paying for repeats.', 'Agents explore, workflows exploit.', '#concepts'),
        Q(10, 'A', 'actions', 'Architecture design', 'The agent should also fix failures. How do you design that safely?', 'Approval.', 'Agent proposes an action with evidence; a workflow executes approved actions with idempotency and rollback; write tools require approval.', 'Safety.', 'Let it act.', 'Unbounded write access.', 'Propose then execute.', '#concepts'),
        Q(11, 'A', 'router', 'Conceptual', 'How does a router differ from an agent?', 'One decision.', 'A router makes one classification and hands off to a fixed path; an agent chooses repeatedly in a loop.', 'Patterns.', 'Same thing.', 'Over-engineering.', 'Single decision.'),
        Q(12, 'A', 'audit', 'Scenario', 'Auditors need to replay a decision. Which design helps and what do agents need?', 'Replay.', 'Workflows replay exactly. Agents need full traces: inputs, model versions, tool calls and results, so decisions can be explained even if not reproduced.', 'Governance.', 'Agents replay exactly.', 'No traces.', 'Trace everything.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s incident triage platform.', 'Layers.', 'Rules for known failure types; router; read-only investigating agent for unknowns with budgets; approval-gated remediation workflows; traces; weekly promotion of repeated findings to rules; metrics for accuracy, escalations, calls and time to resolve.', 'Synthesis.', 'One big agent.', 'No promotion loop.', 'Hybrid.', '#concepts'),
        Q(14, 'X', 'select', 'Technology selection', 'An executive asks for "an AI agent" for month-end close. How do you respond?', 'Fit.', 'Map the process: fixed steps go to workflow automation, document reading to LLM steps, and only open-ended investigation of breaks to an agent with read-only tools and approvals. Show cost and risk of each.', 'Communication.', 'Build the agent.', 'Hype-driven design.', 'Decompose the process.', '#concepts'),
        Q(15, 'X', 'measure', 'Open-ended', 'Which metrics decide between designs for a new use case?', 'Scorecard.', 'Accuracy on known and new cases, wrong-answer rate, escalation rate, cost and latency per case, variance across runs, and effort to maintain rules or guardrails.', 'Evaluation.', 'Accuracy only.', 'Ignoring variance.', 'Multi-metric.', '#concepts'),
    ],
    'mistakes': [
        M('Agent for a fixed process', 'Agents are fashionable.', 'Variance and cost without benefit.', 'Workflow with LLM steps.', 'Exploratory phase.'),
        M('Chatbot without evidence', 'Quick to build.', 'Confident guesses.', 'Fetch evidence or give tools.', 'General knowledge questions.'),
        M('Rules without escalation', 'Rules look complete.', 'Wrong answers on new cases.', 'Escalate unknowns.', 'Closed domains.'),
        M('Testing agents with single runs', 'Habit from unit tests.', 'Flaky results.', 'Repeated runs and rates.', 'Deterministic stand-ins.'),
        M('Never promoting agent findings', 'Agent keeps working.', 'Paying repeatedly for the same answer.', 'Turn repeats into rules.', 'Rare cases.')],
    'decision': {'intro': 'Which design for which task?', 'rows': [
        ('Known, stable steps; costly errors', 'Deterministic workflow', 'Exact, cheap, auditable.'),
        ('Language task with clear inputs', 'Workflow with an LLM step', 'Model where it adds value.'),
        ('A few distinct cases', 'Router plus fixed paths', 'One decision, then code.'),
        ('Path depends on findings; long tail', 'Agent with read-only tools and budgets', 'Adapts to the unknown.'),
        ('Mixed head and tail', 'Rules first, agent fallback', 'Best of both.')]},
    'assessment': {
        'quiz': [
            Z('WF', 'Workflow accuracy on known failures?', ['100%', '94%', '18%', '0%'], 'Exact rules.'),
            Z('Esc', 'Alerts the workflow escalated?', ['10', '0', '60', '3'], 'New types.'),
            Z('Chat', 'Chatbot accuracy on known failures?', ['18%', '100%', '50%', '94%'], 'No evidence.'),
            Z('Agent', 'Model calls per alert for the agent?', ['3.2', '0.5', '1.0', '7'], 'Loop of calls.'),
            Z('Var', 'Step range for one alert across five agent runs?', ['3 to 7', 'Always 3', '1 to 2', '8 to 10'], 'Variance.'),
            Z('Hybrid', 'Calls per alert for rules plus agent?', ['0.5', '3.2', '0', '1.0'], 'Agent only for the tail.')],
        'assignment': '<p>Pick three tasks from your team (one routine, one language-heavy, one investigative). For each, choose workflow, workflow with LLM step, router or agent, justify with the criteria from this chapter, and estimate cost, variance and audit needs.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: choices 4, justification 4, estimates 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Agent: the model decides the next step.', 'Workflows are exact and auditable.', 'Chatbots without evidence guess.', 'Agents vary between runs: test with rates.', 'Rules first, agent for the tail.', 'Promote repeated agent findings into rules.'],
        'terms': [('Workflow', 'Code-decided steps.'), ('Agent', 'Model-decided loop with tools.'), ('Router', 'One classification, then fixed paths.'), ('Escalation', 'Hand-off to a person.'), ('Budget', 'Cap on steps, calls or cost.')],
        'configs': [('KNOWN', 'triage.py', 'Rules for known failures'), ('slip', 'triage.py agent', 'Model variance stand-in'), ('max_steps', 'triage.py agent', 'Step budget'), ('novel_share', 'triage.py incidents', 'Share of new types')],
        'practices': ['Decide by who should choose the next step.', 'Read-only tools by default.', 'Repeated-run tests.', 'Weekly promotion of findings.'],
        'talking': ['Agents for the tail, workflows for the head.', 'Information beats intelligence.', 'Variance is a cost.']},
    'references': [
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Workflows versus agents and common patterns.'},
        {'title': 'Yao et al.: ReAct: Synergizing Reasoning and Acting in Language Models', 'url': 'https://arxiv.org/abs/2210.03629', 'version': '2022', 'note': 'The reason-act loop.'},
        {'title': 'Apache Airflow documentation: DAGs', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html', 'version': 'current', 'note': 'Deterministic orchestration.'},
        {'title': 'OWASP Top 10 for LLM Applications: excessive agency', 'url': 'https://genai.owasp.org/llm-top-10/', 'version': '2025', 'note': 'Risks of giving models autonomy.'}],
}
