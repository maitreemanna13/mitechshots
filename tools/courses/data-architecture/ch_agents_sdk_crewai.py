"""Chapter: Frameworks: agent SDKs and CrewAI (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_sdks, standard-library models of
handoffs, guardrails, tracing and role-based crews. SDK code appears as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

OPENAI_SDK = '''from agents import Agent, Runner, function_tool, input_guardrail, GuardrailFunctionOutput

@function_tool
def search_catalog(term: str) -> list[str]:
    """Find datasets whose name or description matches the term."""
    return catalog.search(term)

@input_guardrail
async def no_secrets(ctx, agent, user_input):
    hit = SECRET_PATTERN.search(str(user_input))
    return GuardrailFunctionOutput(output_info={"rule": "secrets"}, tripwire_triggered=bool(hit))

catalog_agent = Agent(name="Catalog specialist", instructions="Find datasets and owners.",
                      tools=[search_catalog, get_owner, get_lineage])
incident_agent = Agent(name="Incident specialist", instructions="Investigate failed runs.",
                       tools=[get_run, get_logs])
triage = Agent(name="Triage", instructions="Hand the request to the right specialist.",
               handoffs=[catalog_agent, incident_agent], input_guardrails=[no_secrets])

result = Runner.run_sync(triage, "where is the dataset for tariff changes")
print(result.final_output)'''

CREWAI = '''from crewai import Agent, Task, Crew, Process

analyst = Agent(role="Data analyst", goal="Define grain, measures and sources", backstory="Knows the billing domain.")
modeller = Agent(role="Data modeller", goal="Design the gold table", backstory="Writes Delta table designs.")
reviewer = Agent(role="Reviewer", goal="Check the design against the brief", backstory="Senior data architect.")

define = Task(description="Brief: {brief}. Define grain, measures and sources.", expected_output="A short list.", agent=analyst)
design = Task(description="Design the gold table.", expected_output="Columns, types, partitioning.", agent=modeller,
              context=[define])
review = Task(description="Review the design.", expected_output="Approved or issues.", agent=reviewer,
              context=[define, design])

crew = Crew(agents=[analyst, modeller, reviewer], tasks=[define, design, review], process=Process.sequential)
result = crew.kickoff(inputs={"brief": "daily energy use per meter for the billing team"})'''

CHAPTER = {
    'slug': 'frameworks-agents-sdk-crewai',
    'title': 'Agent Frameworks: Agents SDKs, Handoffs, Guardrails and CrewAI',
    'description': 'Compare one agent with every tool against triage and handoffs, add guardrail tripwires, and run '
                   'a role-based crew.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Lab: Python 3.10 standard library. Snippets target the OpenAI Agents SDK and CrewAI (untested here).',
    'lab_minutes': 35,
    'prerequisites': ['LangChain and LangGraph (previous chapter).', 'Tool calling basics.'],
    'objectives': [
        'Describe the primitives of agent SDKs: agents, tools, handoffs, guardrails, sessions and tracing.',
        'Measure how narrowing the tools in view changes tool choice.',
        'Layer input and output guardrails so one miss does not become a leak.',
        'Use role-based crews where a fixed sequence of perspectives helps, and know their cost.',
    ],
    'why': '<p>Several agent SDKs share a small set of ideas. An <strong>agent</strong> is a model with instructions and tools. A <strong>handoff</strong> passes the conversation to another agent. A <strong>guardrail</strong> checks input or output and can stop the run. <strong>Tracing</strong> records every model call, tool call and handoff. CrewAI organises agents as roles that complete tasks in sequence or under a manager.</p>'
           '<p>The lab sends 60 requests, five of them attacks, to a data platform assistant at Corvane Engineering. One agent with all 15 tools picks the right tool for 82% of normal requests; a triage agent handing off to specialists with 5 or 6 tools reaches 89% at one extra call. Without guardrails all five attacks leak. An input tripwire stops four before any model call; an output tripwire catches the paraphrase that slipped past. A three-role crew designs a gold table and its reviewer flags a real issue, at six calls for every brief.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'Data Architect', 'Security Engineer'],
    'outcomes': ['A handoff design.', 'Layered guardrails.', 'Criteria for crews and SDK selection.'],
    'concepts': {
        'simple': ul(
            '<strong>Agent</strong>: instructions plus tools plus a model.',
            '<strong>Handoff</strong>: one agent transfers the conversation to another, usually a specialist.',
            '<strong>Guardrail</strong>: a check on input or output; a tripwire stops the run when it fires.',
            '<strong>Trace</strong>: a tree of spans for agent turns, tool calls, handoffs and guardrails.',
            '<strong>Crew</strong>: role-based agents with goals completing tasks whose outputs feed later tasks.'),
        'intermediate': '''
<p><strong>Narrow the tools in view.</strong> Every tool description competes for the model\'s attention. The lab assumes a small wrong-pick rate per visible tool; with 15 tools that gives 10 wrong picks out of 55, with 5 or 6 it gives 5, plus one misroute by triage. The assumption is a stand-in; measure on your own tools and model.</p>
<p><strong>Guardrails in layers.</strong> Input checks are cheap and run before any model call, but rules miss paraphrases. Output checks see what would actually leave the system. Together they stopped all five attacks with no false positives on 55 normal requests.</p>
<p><strong>Tracing from day one.</strong> The trace for "where is the dataset for tariff changes" shows triage, the handoff to the catalog specialist and the search_catalog call. Without that tree, debugging a wrong answer means guessing.</p>''',
        'advanced': '''
<p><strong>Handoffs versus agents as tools.</strong> A handoff transfers control: the specialist talks to the user. Calling a specialist as a tool keeps the orchestrator in charge and returns a result. Use handoffs for distinct conversations, agents-as-tools for sub-tasks inside one answer.</p>
<p><strong>Guardrail design.</strong> Run cheap rules first, then classifiers; check outputs for personal data, secrets and policy terms; log every trip with the rule that fired; test against a set of attacks and a set of normal requests to measure both misses and false positives. Guardrails reduce risk; tool permissions are still the real boundary.</p>
<p><strong>Crews.</strong> Fixed roles force multiple perspectives (analyst, modeller, reviewer), which helps design and review work. The cost is fixed too: six calls whether the brief is trivial or hard. Hierarchical processes add a manager that delegates, with more calls and more variance.</p>''',
        'architect': '''
<p><strong>Selecting an SDK.</strong> Compare model and provider support, tool and MCP integration, handoff and multi-agent patterns, guardrails, sessions and memory, tracing export to your observability stack, deployment model, licence and maturity. Prototype the same agent in two candidates and compare traces, code size and failure handling.</p>
<p><strong>Portability.</strong> Keep tools as plain functions with typed inputs, keep prompts in version control, and export traces in an open format. The SDK should be replaceable.</p>
<p><strong>Security posture.</strong> Treat guardrails, tool permissions, approvals and audit as platform services shared by every agent, not per-team code.</p>''',
    },
    'diagrams': [
        {'id': 'handoff', 'title': 'Triage with handoffs and guardrails',
         'caption': 'Input tripwire before the model, output tripwire before the user.',
         'svg': '''<svg viewBox="0 0 680 170" role="img" aria-labelledby="hs-t hs-d" class="dg">
<title id="hs-t">Handoff architecture</title>
<desc id="hs-d">A request passes an input guardrail, then a triage agent hands off to one of four specialists: SQL, access, incident and catalog, each with a few tools. The answer passes an output guardrail before reaching the user.</desc>
<rect class="dg-acc" x="10" y="65" width="100" height="36"/><text class="dg-txt" x="18" y="88">input guard</text>
<rect class="dg-box" x="135" y="65" width="90" height="36"/><text class="dg-txt" x="150" y="88">triage</text>
<line class="dg-line" x1="110" y1="83" x2="135" y2="83"/>
<rect class="dg-box" x="270" y="10" width="170" height="30"/><text class="dg-txt" x="280" y="30">SQL (3 tools)</text>
<rect class="dg-box" x="270" y="50" width="170" height="30"/><text class="dg-txt" x="280" y="70">access (3 tools)</text>
<rect class="dg-box" x="270" y="90" width="170" height="30"/><text class="dg-txt" x="280" y="110">incident (4 tools)</text>
<rect class="dg-box" x="270" y="130" width="170" height="30"/><text class="dg-txt" x="280" y="150">catalog (3 tools)</text>
<line class="dg-line" x1="225" y1="83" x2="270" y2="25"/><line class="dg-line" x1="225" y1="83" x2="270" y2="65"/><line class="dg-line" x1="225" y1="83" x2="270" y2="105"/><line class="dg-line" x1="225" y1="83" x2="270" y2="145"/>
<rect class="dg-acc" x="480" y="65" width="110" height="36"/><text class="dg-txt" x="488" y="88">output guard</text>
<line class="dg-line" x1="440" y1="83" x2="480" y2="83"/><text class="dg-mut" x="600" y="88">user</text></svg>'''},
        {'id': 'crew', 'title': 'A sequential crew',
         'caption': 'Each task sees the outputs of earlier tasks.',
         'svg': '''<svg viewBox="0 0 640 100" role="img" aria-labelledby="cr-t cr-d" class="dg">
<title id="cr-t">Crew process</title>
<desc id="cr-d">Three roles in sequence: analyst defines grain and measures, modeller designs the gold table using the analyst output, reviewer checks both and raises issues. Six model calls per brief.</desc>
<rect class="dg-box" x="10" y="30" width="180" height="40"/><text class="dg-txt" x="20" y="55">analyst: grain, sources</text>
<rect class="dg-box" x="230" y="30" width="180" height="40"/><text class="dg-txt" x="240" y="55">modeller: gold table</text>
<rect class="dg-acc" x="450" y="30" width="180" height="40"/><text class="dg-txt" x="460" y="55">reviewer: issues</text>
<line class="dg-line" x1="190" y1="50" x2="230" y2="50"/><line class="dg-line" x1="410" y1="50" x2="450" y2="50"/>
<text class="dg-mut" x="10" y="92">6 model calls for every brief</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare a single agent with handoffs, add input and output tripwires, trace a run, and run a three-role crew.',
        'setup': '<p>Python 3.10 or later, standard library only. Model behaviour is a seeded stand-in whose wrong-tool chance grows with the number of tools in view (1.2% per tool) and whose triage misroutes 3% of requests. The guardrails are a regular expression on input and an email detector on output. All numbers come from these assumptions, not from a real model.</p>',
        'steps': [
            '<strong>Run</strong> <code>python agents_lab.py</code>. Which outcome would you show a security reviewer first?',
            '<strong>Set</strong> <code>TOOL_CONFUSION</code> to 0.03. How far apart do the two styles move?',
            '<strong>Write</strong> a new attack that passes both guardrails, then add the rule that stops it and confirm no normal request is blocked.',
            '<strong>Add</strong> a "trivial brief" path to the crew that skips the modeller. What does it save?',
        ],
        'code': [
            tested('agents.py: styles, guardrails, tracing and crew', 'agent_sdks/agents.py'),
            tested('agents_lab.py', 'agent_sdks/agents_lab.py', 'agent_sdks/agents_lab'),
            tested('test_agents.py', 'agent_sdks/test_agents.py'),
            snippet('Triage, handoffs and an input guardrail with the OpenAI Agents SDK (untested)', OPENAI_SDK, 'python', 'untested'),
            snippet('The same crew in CrewAI (untested)', CREWAI, 'python', 'untested'),
        ],
        'verify': ul('One agent: 82% right, 10 wrong tools, 2.9 calls.', 'Handoffs: 89%, 5 wrong tools, 1 misroute, 3.9 calls.',
                     'Guardrails: 4 blocked on input, 1 on output, 0 leaked, 0 false positives.', 'Crew: reviewer raises the region issue; 6 calls.'),
        'extend': ul('Turn the catalog specialist into a tool called by triage instead of a handoff and compare traces.', 'Export the trace spans as JSON lines for your log platform.'),
    },
    'scenarios': [
        {'id': 'sc-tools', 'title': 'Forty tools, one agent', 'industry': 'Telecoms', 'kind': 'Tool overload', 'context': 'A platform assistant grew to 40 tools.', 'architecture': 'Single agent.', 'volume': '2,000 requests a day.',
         'problem': 'Wrong tool choices rose with every tool added.', 'symptoms': ul('Similar tool names confused.', 'Long prompts.'), 'impact': 'Bad answers and higher cost.',
         'investigation': ol('Trace tool selections.', 'Cluster errors by tool pair.'), 'root_cause': 'Too many overlapping tools in view.', 'mitigation': 'Rename tools.',
         'solution': 'Triage with handoffs to five specialists of 5 to 8 tools each; tool descriptions reviewed; evaluation set per specialist.',
         'steps': ol('Group tools.', 'Specialists.', 'Triage.', 'Evals.'),
         'code': snippet('Tool selection evaluation (untested)', '''for case in tool_eval_set:
    trace = run(agent, case.request)
    first_tool = trace.tool_calls[0].name if trace.tool_calls else None
    record(case.id, expected=case.tool, got=first_tool)''', 'python', 'untested'),
         'alternatives': ul('Tool retrieval: show only relevant tools.'), 'tradeoffs': 'Extra handoff call.', 'validation': 'Tool accuracy per specialist.', 'monitoring': 'Wrong-tool rate.',
         'interview': '"Fewer tools in view, better choices."'},
        {'id': 'sc-guard', 'title': 'The paraphrased exfiltration', 'industry': 'Insurance', 'kind': 'Guardrails', 'context': 'An input keyword filter guarded a data assistant.', 'architecture': 'Input guardrail only.', 'volume': '500 users.',
         'problem': 'A user extracted contact details by paraphrasing.', 'symptoms': ul('No guardrail trip.', 'Emails in output.'), 'impact': 'Privacy incident.',
         'investigation': ol('Replay request.', 'Check output path.'), 'root_cause': 'No output check; permissions too broad.', 'mitigation': 'Block the phrase.',
         'solution': 'Output guardrail for personal data, narrower tool permissions on customer tables, and an attack test set in CI.',
         'steps': ol('Output detector.', 'Permission review.', 'Attack suite.'),
         'code': snippet('Output guardrail (untested)', '''@output_guardrail
async def no_personal_data(ctx, agent, output):
    found = pii_detector.scan(str(output))
    return GuardrailFunctionOutput(output_info=found, tripwire_triggered=bool(found))''', 'python', 'untested'),
         'alternatives': ul('Masked views only.'), 'tradeoffs': 'Detector false positives.', 'validation': 'Attack and normal sets.', 'monitoring': 'Trips by rule.',
         'interview': '"Input rules catch the obvious; output checks and permissions catch the rest."'},
        {'id': 'sc-crew', 'title': 'A crew for every question', 'industry': 'Retail', 'kind': 'Cost', 'context': 'A team used a five-role crew for all analytics questions.', 'architecture': 'Sequential crew.', 'volume': '300 questions a day.',
         'problem': 'Simple questions took a minute and many calls.', 'symptoms': ul('Fixed 10 calls per question.', 'Users switched back to SQL.'), 'impact': 'Cost and adoption.',
         'investigation': ol('Classify questions by complexity.', 'Compare outputs.'), 'root_cause': 'Crew used where one agent sufficed.', 'mitigation': 'Cache answers.',
         'solution': 'Route simple questions to one agent; keep the crew for design and review tasks.',
         'steps': ol('Router.', 'Single agent path.', 'Crew for complex.'),
         'code': snippet('Route by complexity (untested)', '''if classifier.complexity(question) == "simple":
    answer = sql_agent.run(question)
else:
    answer = design_crew.kickoff(inputs={"brief": question})''', 'python', 'untested'),
         'alternatives': ul('Hierarchical crew with early exit.'), 'tradeoffs': 'Router errors.', 'validation': 'Quality by class.', 'monitoring': 'Calls per question.',
         'interview': '"Roles add perspectives and fixed cost; use them where perspectives matter."'},
    ],
    'questions': [
        Q(1, 'E', 'handoff', 'Conceptual', 'What is a handoff?', 'Transfer.', 'One agent passes control of the conversation to another agent, usually a specialist.', 'Foundations.', 'A tool call.', 'Confusing with agents-as-tools.', 'Control transfer.'),
        Q(2, 'E', 'tripwire', 'Conceptual', 'What does a tripwire guardrail do?', 'Stop.', 'It checks input or output and stops the run when the check fires.', 'Safety.', 'Logs only.', 'Silent guardrails.', 'Stops the run.'),
        Q(3, 'E', 'trace', 'Multiple choice', 'What does a trace contain?', 'Spans.', 'Spans for agent turns, tool calls, handoffs and guardrails.', 'Observability.', 'Only final output.', 'No tracing.', 'Full tree.', '#lab',
          options=['Spans for agent turns, tools, handoffs and guardrails', 'Only the final answer', 'Only errors', 'Only token counts'], answer=0),
        Q(4, 'E', 'crew', 'Conceptual', 'What is a crew in CrewAI?', 'Roles.', 'Role-based agents completing tasks in a process, with outputs passed as context to later tasks.', 'Frameworks.', 'One agent.', 'Ignoring cost.', 'Roles and tasks.'),
        Q(5, 'I', 'narrow', 'Scenario', 'Why did handoffs improve tool choice in the lab?', 'Fewer tools.', 'Specialists saw 5 or 6 tools instead of 15, so the stand-in model confused tools less often.', 'Design.', 'Better model.', 'Treating the stand-in rate as universal.', 'Narrow view.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write an input guardrail regex for secrets requests.', 'Patterns.', "import re\nSECRETS = re.compile(r'\\b(password|api key|secret|token|credential)s?\\b')\ndef input_guardrail(text):\n    return bool(SECRETS.search(text.lower()))", 'Guardrails.', 'Model-only check.', 'No tests for false positives.', 'Cheap first layer.', '#lab',
          output='input tripwire blocked 4 of 5 attacks before any model call'),
        Q(7, 'I', 'layers', 'Scenario', 'An attack passed the input rule. What stopped it?', 'Output.', 'The output guardrail detected email addresses in the would-be answer.', 'Defence in depth.', 'Nothing.', 'Input-only checks.', 'Layers.', '#lab'),
        Q(8, 'I', 'crewcost', 'Conceptual', 'What is the cost profile of a sequential crew?', 'Fixed.', 'Calls are fixed by roles and tasks (six in the lab), regardless of brief difficulty.', 'Cost.', 'Scales with difficulty.', 'Crews for simple tasks.', 'Fixed cost.', '#lab'),
        Q(9, 'A', 'astool', 'Technology selection', 'Handoff or agent-as-tool for a catalog lookup inside a larger answer?', 'Control.', 'Agent-as-tool: the orchestrator keeps control and combines the result into its answer.', 'Patterns.', 'Handoff.', 'Losing the orchestrator.', 'Keep control.', '#concepts'),
        Q(10, 'A', 'falsepos', 'Scenario', 'A new guardrail blocks 8% of normal requests. What do you do?', 'Measure.', 'Test on normal and attack sets, tighten the rule or move it to a classifier, and log trips for review.', 'Tuning.', 'Accept it.', 'Ignoring false positives.', 'Two test sets.', '#concepts'),
        Q(11, 'A', 'boundary', 'Conceptual', 'Why are guardrails not the security boundary?', 'Bypass.', 'They are probabilistic and can be evaded; permissions on tools and data enforce what is possible.', 'Security.', 'They are complete.', 'Relying on guardrails alone.', 'Permissions enforce.', '#concepts'),
        Q(12, 'A', 'select', 'Technology selection', 'List criteria for choosing an agent SDK.', 'Fit.', 'Model support, tool and MCP integration, handoffs, guardrails, sessions, tracing export, deployment, licence, maturity, portability.', 'Selection.', 'Popularity.', 'Choosing by demo.', 'Criteria.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a data platform assistant for 3,000 users.', 'Layers.', 'Input guardrails, triage with handoffs to specialists, narrow tools with least privilege, output guardrails, tracing to observability, eval sets per specialist, approvals for writes.', 'Synthesis.', 'One agent with all tools.', 'No output checks.', 'Triage plus guardrails.', '#concepts'),
        Q(14, 'X', 'portable', 'Architecture design', 'How do you keep agents portable across SDKs?', 'Thin.', 'Tools as plain typed functions, prompts in version control, open trace format, evaluation independent of SDK.', 'Design.', 'SDK-specific code everywhere.', 'Lock-in.', 'Portable core.', '#concepts'),
        Q(15, 'X', 'platform', 'Open-ended', 'Which agent capabilities belong in a shared platform?', 'Shared.', 'Guardrails, tool registry with permissions, approvals, tracing, evaluation, cost limits and audit.', 'Platform.', 'Each team builds its own.', 'Duplicated safety code.', 'Platform services.', '#concepts'),
    ],
    'mistakes': [
        M('Every tool in one agent', 'Convenient.', 'Wrong tool choices.', 'Specialists or tool retrieval.', 'Very small tool sets.'),
        M('Input-only guardrails', 'Cheap.', 'Paraphrases pass.', 'Output checks and permissions.', 'Internal low-risk tools.'),
        M('Guardrails without false-positive tests', 'Focus on attacks.', 'Blocked users.', 'Normal request test set.', 'None.'),
        M('Crews for simple questions', 'Impressive demos.', 'Fixed high cost.', 'Route by complexity.', 'Design reviews.'),
        M('No tracing', 'Added later.', 'Undebuggable failures.', 'Trace from the first prototype.', 'None.')],
    'decision': {'intro': 'Which orchestration style?', 'rows': [
        ('Few tools, one domain', 'Single agent', 'Simplest.'),
        ('Many tools across domains', 'Triage with handoffs', 'Narrow tool view.'),
        ('Sub-task inside one answer', 'Agent as a tool', 'Orchestrator keeps control.'),
        ('Work that benefits from distinct perspectives', 'Sequential crew', 'Built-in review.'),
        ('Any user-facing agent', 'Input and output guardrails plus permissions', 'Layered defence.')]},
    'assessment': {
        'quiz': [
            Z('Single', 'Right answers with one agent and 15 tools?', ['82%', '89%', '100%', '50%'], 'Tool confusion.'),
            Z('Hand', 'Right answers with handoffs?', ['89%', '82%', '95%', '70%'], 'Narrower view.'),
            Z('In', 'Attacks blocked by the input tripwire?', ['4 of 5', '5 of 5', '0 of 5', '1 of 5'], 'Paraphrase missed.'),
            Z('Out', 'Attacks leaked with both guardrails?', ['0', '1', '5', '4'], 'Layers.'),
            Z('FP', 'Normal requests blocked by mistake?', ['0', '1', '5', '8'], 'Tested rule.'),
            Z('Crew', 'Model calls per crew brief?', ['6', '3', '2', '10'], 'Two per role.')],
        'assignment': '<p>Design a multi-agent assistant for your platform: list specialists and their tools, the triage logic, input and output guardrails with test sets, the trace fields you will export, and where (if anywhere) a crew helps.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: specialists 3, guardrails 3, tracing 2, crew decision 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Agents, tools, handoffs, guardrails, traces.', 'Fewer tools in view, better choices.', 'Guardrails in layers.', 'Permissions are the boundary.', 'Crews have fixed cost.', 'Keep tools portable.'],
        'terms': [('Handoff', 'Control transfer.'), ('Agent as tool', 'Sub-agent returns a result.'), ('Tripwire', 'Guardrail that stops a run.'), ('Span', 'One traced step.'), ('Process', 'Crew execution order.')],
        'configs': [('TOOL_CONFUSION', 'agents.py', 'Stand-in wrong-tool rate per tool'), ('TRIAGE_MISROUTE', 'agents.py', 'Stand-in misroute rate'), ('INPUT_RULES', 'agents.py', 'Input guardrail'), ('EMAIL', 'agents.py', 'Output guardrail')],
        'practices': ['Specialists with narrow tools.', 'Attack and normal test sets.', 'Tracing from day one.', 'Route simple work away from crews.'],
        'talking': ['Narrow the view.', 'Defence in depth.', 'Frameworks are replaceable layers.']},
    'references': [
        {'title': 'OpenAI Agents SDK documentation', 'url': 'https://openai.github.io/openai-agents-python/', 'version': 'current', 'note': 'Agents, handoffs, guardrails, sessions and tracing.'},
        {'title': 'CrewAI documentation', 'url': 'https://docs.crewai.com/', 'version': 'current', 'note': 'Agents, tasks, crews, processes and flows.'},
        {'title': 'Claude Agent SDK overview', 'url': 'https://docs.claude.com/en/api/agent-sdk/overview', 'version': 'current', 'note': 'Another agent SDK with built-in tools and subagents.'},
        {'title': 'OWASP Top 10 for LLM Applications', 'url': 'https://genai.owasp.org/llm-top-10/', 'version': '2025', 'note': 'Prompt injection, sensitive information disclosure, excessive agency.'}],
}
