"""Chapter: Agent2Agent (A2A) protocol (Module 18).

Original explanations, examples and diagrams. Protocol facts checked on 2026-12-27 against the A2A specification
(latest, v1.0.0). Tested code: tools/course_code/a2a_basics, a standard-library teaching model with simplified field
layouts, not a conformant implementation.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'a2a-protocol',
    'title': 'Agent2Agent (A2A): Delegating Work Between Agents',
    'description': 'Delegate a data-quality check to another team\'s agent with A2A: Agent Cards, tasks, '
                   'multi-turn input, artifacts, streaming and push.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'A2A specification v1.0.0 (current at review). Lab: Python 3.10 standard library teaching model.',
    'lab_minutes': 40,
    'prerequisites': ['MCP fundamentals and server design (previous chapters).', 'HTTP, JSON-RPC and OAuth basics.'],
    'objectives': [
        'Place A2A next to MCP: agents delegating tasks to agents versus agents using tools and data.',
        'Read an Agent Card and choose an interface, skill and security scheme from it.',
        'Follow a task through its states, including input-required turns in one contextId.',
        'Use streaming and push notifications for long tasks, and cancel safely.',
        'Design cross-team agent delegation with authentication, versioning and audit.',
    ],
    'why': '<p>As teams build their own agents, one agent will need another: an incident agent asks the data-quality agent to check a table; a planning agent asks a finance agent for cost figures. Exposing the other agent as a tool hides that it is itself an agent with its own reasoning, time scale and questions. The Agent2Agent (A2A) protocol, a Linux Foundation project, models this as tasks between agents: discover what an agent can do, send it a message, follow the task, receive artifacts.</p>'
           '<p>The lab has Corvane\'s incident agent delegate checks to the platform team\'s data-quality agent. A complete request finds 3,904 duplicate rows. A vague request returns <code>TASK_STATE_INPUT_REQUIRED</code> ("Which date?"); a follow-up on the same task completes it. A streamed task emits status and artifact events. A task with a webhook pushes its state changes and is cancelled; cancelling a completed task is refused. Missing credentials get HTTP 401 and an old <code>A2A-Version</code> gets 400 before any work starts.</p>',
    'roles': ['Data Architect', 'AI Application Developer', 'Platform Engineer', 'Security Engineer'],
    'outcomes': ['An A2A delegation design.', 'A task-state handling pattern.', 'Criteria for A2A versus MCP.'],
    'concepts': {
        'simple': ul(
            '<strong>Agent Card</strong>: a JSON document at <code>/.well-known/agent-card.json</code> describing the agent: name, skills, interfaces, capabilities and security schemes.',
            '<strong>Message</strong>: a turn from a user role or agent role, made of parts (text, data, files or URLs).',
            '<strong>Task</strong>: the unit of work, with an id, a status and artifacts; tasks share a <code>contextId</code> in one conversation.',
            '<strong>Artifact</strong>: an output of a task, such as a report, made of parts.',
            '<strong>Task states</strong>: submitted, working, input required, auth required, completed, failed, canceled, rejected.'),
        'intermediate': '''
<p><strong>MCP and A2A are complementary.</strong> MCP connects an agent to tools, resources and prompts it controls. A2A connects an agent to another agent that it does not control: the remote agent may take minutes, ask questions, refuse, or return several artifacts. Inside, the remote agent may itself use MCP servers.</p>
<p><strong>Discovery.</strong> The client reads the Agent Card, picks an interface from <code>supportedInterfaces</code> (binding JSON-RPC, gRPC or HTTP+JSON, with a protocol version), checks skills and capabilities, and learns how to authenticate from <code>securitySchemes</code>. Cards can be signed so clients can verify who published them.</p>
<p><strong>Multi-turn tasks.</strong> When the remote agent needs more, the task enters <code>TASK_STATE_INPUT_REQUIRED</code> with a message. The client answers by sending a new message with the same task id and context id. In the lab, "which date?" was answered with a data part <code>{"date": "2026-11-03"}</code> and the task completed with a null-rate finding.</p>''',
        'advanced': '''
<p><strong>Operations.</strong> The v1.0 JSON-RPC binding uses methods such as <code>SendMessage</code>, <code>SendStreamingMessage</code>, <code>GetTask</code>, <code>ListTasks</code>, <code>CancelTask</code> and <code>SubscribeToTask</code>, plus push notification configuration methods. Requests carry the version in the <code>A2A-Version</code> header; an unsupported version is refused with a problem response.</p>
<p><strong>Long tasks.</strong> Streaming responses deliver status updates and artifact updates over server-sent events while the client stays connected. Push notifications deliver the same updates to a client webhook when it cannot stay connected; webhooks need HTTPS, authentication and secret rotation. Polling with GetTask is the fallback.</p>
<p><strong>Terminal states.</strong> Completed, failed, canceled and rejected tasks do not change again: follow-ups start new tasks in the same context. Clients must handle every state, including auth required (the remote agent needs extra credentials mid-task) and rejected (it will not do this).</p>''',
        'architect': '''
<p><strong>When to use A2A.</strong> Use it across team, organisation or vendor boundaries where the other side owns an agent with its own logic and lifecycle. Use MCP when you want a capability as a tool under your agent\'s control. Use plain APIs when no reasoning happens on the other side.</p>
<p><strong>Security.</strong> Encrypted transport, credentials on every request according to the card\'s schemes (OAuth 2.0, OpenID Connect, API keys, mTLS), least-privilege scopes per calling agent, signed cards, and an extended card only for authenticated clients. Treat remote messages and artifacts as untrusted input to your own agent.</p>
<p><strong>Governance.</strong> Keep a registry of agents and their cards, version skills, set service levels per skill, trace task ids across both sides, and record who delegated what on whose behalf.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'Delegation with A2A',
         'caption': 'Discover the card, send a message, follow the task, receive artifacts.',
         'svg': '''<svg viewBox="0 0 680 200" role="img" aria-labelledby="aa-t aa-d" class="dg">
<title id="aa-t">A2A delegation flow</title>
<desc id="aa-d">The incident agent fetches the data-quality agent's Agent Card, then sends a message. The task goes to input required, the client answers on the same task, the task becomes working and then completed with a report artifact. Updates arrive by streaming or by push to a webhook.</desc>
<rect class="dg-box" x="10" y="20" width="160" height="160"/><text class="dg-txt" x="20" y="45">incident agent</text><text class="dg-mut" x="20" y="65">A2A client</text>
<rect class="dg-box" x="510" y="20" width="160" height="160"/><text class="dg-txt" x="520" y="45">data-quality agent</text><text class="dg-mut" x="520" y="65">A2A server</text>
<line class="dg-line" x1="170" y1="80" x2="510" y2="80"/><text class="dg-mut" x="200" y="74">GET /.well-known/agent-card.json</text>
<line class="dg-line" x1="170" y1="105" x2="510" y2="105"/><text class="dg-mut" x="200" y="99">SendMessage: check silver.meter_reads</text>
<line class="dg-line" x1="510" y1="130" x2="170" y2="130"/><text class="dg-mut" x="200" y="124">TASK_STATE_INPUT_REQUIRED: which date?</text>
<line class="dg-line" x1="170" y1="155" x2="510" y2="155"/><text class="dg-mut" x="200" y="149">same task: date 2026-11-03</text>
<rect class="dg-acc" x="230" y="165" width="230" height="28"/><text class="dg-txt" x="240" y="184">COMPLETED + dq-report artifact</text></svg>'''},
        {'id': 'states', 'title': 'Task states',
         'caption': 'Interrupted states wait for the client; terminal states never change.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="as-t as-d" class="dg">
<title id="as-t">A2A task states</title>
<desc id="as-d">Submitted leads to working. Working can pause in input required or auth required and resume, or end in one of four terminal states: completed, failed, canceled and rejected.</desc>
<rect class="dg-box" x="10" y="50" width="100" height="34"/><text class="dg-txt" x="20" y="72">submitted</text>
<rect class="dg-box" x="140" y="50" width="100" height="34"/><text class="dg-txt" x="155" y="72">working</text>
<rect class="dg-acc" x="270" y="10" width="160" height="30"/><text class="dg-txt" x="280" y="30">input required</text>
<rect class="dg-acc" x="270" y="95" width="160" height="30"/><text class="dg-txt" x="280" y="115">auth required</text>
<rect class="dg-box" x="470" y="10" width="160" height="120"/><text class="dg-txt" x="480" y="35">terminal</text><text class="dg-mut" x="480" y="60">completed, failed</text><text class="dg-mut" x="480" y="82">canceled, rejected</text>
<line class="dg-line" x1="110" y1="67" x2="140" y2="67"/><line class="dg-line" x1="240" y1="60" x2="270" y2="25"/><line class="dg-line" x1="240" y1="75" x2="270" y2="110"/><line class="dg-line" x1="240" y1="67" x2="470" y2="67"/></svg>'''},
    ],
    'lab': {
        'goal': 'Delegate data-quality checks to another agent over A2A and handle every outcome: complete, input required, streaming, push, cancel, failure and refusals.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>a2a.py</code> holds the remote agent (server) and the calling agent (client) in one process, exchanging JSON-RPC bodies with headers. Method names, task state names, the card path and the version header follow v1.0; field layouts are simplified, and streaming is shown as the list of events a stream would carry.</p>',
        'steps': [
            '<strong>Run</strong> <code>python a2a_lab.py</code> and draw the state sequence of each task.',
            '<strong>Add</strong> a second skill to the card, <code>freshness-check</code>, and route messages to it.',
            '<strong>Return</strong> <code>TASK_STATE_REJECTED</code> for gold tables the calling agent is not entitled to.',
            '<strong>Sign</strong> the card: hash its canonical JSON and have the client verify the hash before use.',
        ],
        'code': [
            tested('a2a.py: remote agent and client', 'a2a_basics/a2a.py'),
            tested('a2a_lab.py', 'a2a_basics/a2a_lab.py', 'a2a_basics/a2a_lab'),
            tested('test_a2a.py', 'a2a_basics/test_a2a.py'),
            snippet('A SendMessage request (JSON-RPC binding, simplified)', '''POST /a2a  HTTP/1.1
A2A-Version: 1.0
Authorization: Bearer <token for the data-quality agent>
Content-Type: application/a2a+json

{"jsonrpc": "2.0", "id": 1, "method": "SendMessage",
 "params": {"message": {"messageId": "m-1", "role": "ROLE_USER",
                        "parts": [{"text": "check silver.meter_reads for 2026-11-04"}]}}}''', 'text', 'untested'),
        ],
        'verify': ul('Complete request: 3,904 duplicate rows reported in an artifact.', 'Vague request: input required, then completed on the same task.',
                     'Stream: working, artifact update, completed; webhook receives two pushes.', 'No credentials 401; version 0.3 refused with 400.'),
        'extend': ul('Serve the agent over http.server on localhost and call it with urllib.', 'Add ListTasks filtered by contextId.'),
    },
    'scenarios': [
        {'id': 'sc-tool', 'title': 'An agent hidden behind a tool', 'industry': 'Utilities', 'kind': 'Protocol choice', 'context': 'The incident agent called the data-quality agent through an MCP tool.', 'architecture': 'Synchronous tool wrapping an agent.', 'volume': '200 checks a day.',
         'problem': 'Timeouts on long checks and lost follow-up questions.', 'symptoms': ul('Tool calls time out at 60 seconds.', 'Questions from the DQ agent appear as errors.'), 'impact': 'Incomplete investigations.',
         'investigation': ol('Measure check durations.', 'Read tool errors.'), 'root_cause': 'Agent semantics forced into a synchronous tool.', 'mitigation': 'Longer timeouts.',
         'solution': 'Expose the data-quality agent over A2A: tasks with states, input-required turns, streaming and push for long checks.',
         'steps': ol('Agent Card.', 'Task handling in the client.', 'Webhook endpoint.'),
         'code': snippet('Client handling of task states (untested)', '''state = task["status"]["state"]
if state == "TASK_STATE_INPUT_REQUIRED":
    answer = ask_user_or_planner(task["status"]["message"])
    task = a2a.send_message(parts=answer, task_id=task["id"], context_id=task["contextId"])
elif state in ("TASK_STATE_COMPLETED",):
    use_artifacts(task["artifacts"])
elif state in ("TASK_STATE_FAILED", "TASK_STATE_REJECTED", "TASK_STATE_CANCELED"):
    record_outcome(task)''', 'python', 'untested'),
         'alternatives': ul('Async job API.'), 'tradeoffs': 'More client logic.', 'validation': 'All states handled in tests.', 'monitoring': 'Task durations by state.',
         'interview': '"If the other side reasons, asks and takes time, it is an agent, not a tool."'},
        {'id': 'sc-trust', 'title': 'The artifact that gave orders', 'industry': 'Finance', 'kind': 'Security', 'context': 'A planning agent consumed reports from a vendor agent over A2A.', 'architecture': 'Artifacts pasted into the planner\'s prompt.', 'volume': 'Daily.',
         'problem': 'A report contained instructions that the planner followed.', 'symptoms': ul('Unexpected tool calls after reading a report.', 'Text in an artifact addressing the model.'), 'impact': 'Near-miss on a payment change.',
         'investigation': ol('Trace the planner\'s context.', 'Find the instruction.'), 'root_cause': 'Remote artifacts treated as trusted instructions.', 'mitigation': 'Disable vendor agent.',
         'solution': 'Treat remote artifacts as data: structured data parts validated against schemas, quoted text, no tool permissions derived from them, approvals for writes.',
         'steps': ol('Schemas for artifacts.', 'Quote text.', 'Approvals.'),
         'code': snippet('Validate a data artifact (untested)', '''report = artifact_data(task, name="dq-report")
DQReport.model_validate(report)          # reject unexpected fields
context.append({"role": "user", "content": f"<remote_report>{json.dumps(report)}</remote_report>"})''', 'python', 'untested'),
         'alternatives': ul('Human review of vendor outputs.'), 'tradeoffs': 'Less flexible outputs.', 'validation': 'Injection tests on artifacts.', 'monitoring': 'Schema rejections.',
         'interview': '"Another agent\'s output is input, never instructions."'},
        {'id': 'sc-version', 'title': 'Upgrading the protocol across teams', 'industry': 'Telecoms', 'kind': 'Versioning', 'context': 'Twelve agents spoke an early A2A version.', 'architecture': 'Point-to-point A2A.', 'volume': '12 agents.',
         'problem': 'Upgrading one agent broke its callers.', 'symptoms': ul('Version errors.', 'Renamed fields.'), 'impact': 'Failed delegations.',
         'investigation': ol('Inventory versions per agent.', 'Read the cards.'), 'root_cause': 'No versioned interfaces or registry.', 'mitigation': 'Roll back.',
         'solution': 'Publish several interfaces in supportedInterfaces with protocol versions during migration; registry of cards; contract tests per caller.',
         'steps': ol('Registry.', 'Dual interfaces.', 'Contract tests.', 'Retire old.'),
         'code': snippet('Card offering two versions during migration (untested)', '''"supportedInterfaces": [
  {"url": "https://dq-agent.corvane.internal/a2a", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"},
  {"url": "https://dq-agent.corvane.internal/a2a-legacy", "protocolBinding": "JSONRPC", "protocolVersion": "0.3"}]''', 'json', 'untested'),
         'alternatives': ul('Big-bang upgrade.'), 'tradeoffs': 'Running two interfaces.', 'validation': 'Contract tests green.', 'monitoring': 'Traffic per interface.',
         'interview': '"Version the interface, not just the agent."'},
    ],
    'questions': [
        Q(1, 'E', 'card', 'Conceptual', 'What is an Agent Card and where is it published?', 'Discovery.', 'A JSON description of an agent (skills, interfaces, capabilities, security schemes) at /.well-known/agent-card.json.', 'Foundations.', 'A login token.', 'Hard-coding endpoints.', 'Well-known path.'),
        Q(2, 'E', 'vsmcp', 'Multiple choice', 'Which pair describes MCP versus A2A?', 'Roles.', 'MCP connects an agent to tools and data; A2A connects agents to agents.', 'Placement.', 'The same thing.', 'Mixing vocabulary.', 'Tools versus agents.', '#concepts',
          options=['MCP: agent to tools and data; A2A: agent to agent', 'MCP: agent to agent; A2A: agent to tools', 'Both only for tools', 'Both only for chat'], answer=0),
        Q(3, 'E', 'artifact', 'Conceptual', 'What is an artifact?', 'Output.', 'An output of a task made of parts, such as a report with a data part.', 'Objects.', 'A log line.', 'Confusing with messages.', 'Task output.'),
        Q(4, 'E', 'context', 'Conceptual', 'What does contextId group?', 'Conversation.', 'Related tasks and messages in one conversation.', 'Objects.', 'One HTTP request.', 'Losing context.', 'Conversation.'),
        Q(5, 'I', 'input', 'Scenario', 'A task returns TASK_STATE_INPUT_REQUIRED. What does the client do?', 'Same task.', 'Read the agent\'s message, gather the answer, and send a new message with the same taskId and contextId.', 'Multi-turn.', 'Start a new task.', 'Treating it as failure.', 'Answer on the task.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the client branch that handles terminal states.', 'States.', "TERMINAL = {'TASK_STATE_COMPLETED', 'TASK_STATE_FAILED', 'TASK_STATE_CANCELED', 'TASK_STATE_REJECTED'}\nif task['status']['state'] in TERMINAL:\n    record(task['id'], task['status']['state'], task.get('artifacts', []))", 'States.', 'Only completed.', 'Ignoring rejected.', 'All terminal states.', '#lab',
          output="cancel a completed task -> task is TASK_STATE_COMPLETED, cannot cancel"),
        Q(7, 'I', 'long', 'Technology selection', 'Streaming or push notifications for a 20-minute check?', 'Connection.', 'Push to a webhook if the client cannot hold a connection; streaming if it can; GetTask polling as fallback.', 'Long tasks.', 'Always streaming.', 'Holding connections for hours.', 'Push for long.', '#concepts'),
        Q(8, 'I', 'refuse', 'Scenario', 'Why were bad credentials and old versions refused before any work?', 'Gatekeeping.', 'Version and credentials are checked on every request at the edge, so no task is created for invalid callers.', 'Security.', 'Optimisation only.', 'Checking late.', 'Check first.', '#lab'),
        Q(9, 'A', 'bindings', 'Conceptual', 'Name the A2A v1.0 protocol bindings and how a client chooses.', 'Interfaces.', 'JSON-RPC, gRPC and HTTP+JSON; the client picks from supportedInterfaces in the card, in order, by binding and protocol version.', 'Discovery.', 'Only REST.', 'Hard-coding a binding.', 'Card-driven.', '#concepts'),
        Q(10, 'A', 'webhook', 'Configuration', 'Secure an A2A push-notification webhook.', 'Auth.', 'HTTPS endpoint, authentication of the pushing agent, secrets rotated, validation of payloads, idempotent handling of repeated events.', 'Security.', 'Open endpoint.', 'Unauthenticated webhooks.', 'Authenticated HTTPS.', '#concepts'),
        Q(11, 'A', 'untrusted', 'Scenario', 'How should your agent consume another agent\'s artifacts?', 'Data.', 'As untrusted data: validate structured parts, quote text, never derive permissions or instructions from them.', 'Security.', 'Paste into prompt.', 'Trusting remote output.', 'Validate and quote.', '#concepts'),
        Q(12, 'A', 'auth', 'Scenario', 'A task enters TASK_STATE_AUTH_REQUIRED. What does it mean and how do you design for it?', 'Credentials.', 'The remote agent needs extra credentials mid-task; the client obtains them through its auth flow (often involving the user) and continues the task.', 'Auth.', 'Retry blindly.', 'Treating as failure.', 'Mid-task auth.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design cross-team agent delegation for 15 team agents.', 'Platform.', 'Registry of signed cards; OAuth with scopes per calling agent; JSON-RPC interfaces with versions; push for long tasks; trace ids across tasks; artifact schemas; approvals for actions; service levels per skill.', 'Synthesis.', 'Point-to-point scripts.', 'No registry.', 'Governed delegation.', '#concepts'),
        Q(14, 'X', 'choose', 'Technology selection', 'Plain API, MCP tool or A2A for a cost-estimation service run by finance?', 'Nature.', 'Plain API if it is a calculation; MCP tool if your agent should control it; A2A if finance runs an agent that reasons, asks questions and owns its lifecycle.', 'Selection.', 'Always A2A.', 'One protocol for all.', 'Match the nature.', '#concepts'),
        Q(15, 'X', 'audit', 'Open-ended', 'What must be recorded when one agent delegates to another on a user\'s behalf?', 'Chain.', 'User, calling agent, remote agent, skill, task and context ids, credentials scope, messages, artifacts, outcome and timing, on both sides with a shared trace id.', 'Governance.', 'Final answer only.', 'One-sided logs.', 'Delegation chain.', '#concepts'),
    ],
    'mistakes': [
        M('Wrapping agents as synchronous tools', 'Familiar.', 'Timeouts, lost questions.', 'A2A tasks.', 'Fast, stateless services.'),
        M('Handling only completed', 'Happy path.', 'Stuck or misreported tasks.', 'Handle every state.', 'None.'),
        M('Trusting remote artifacts', 'They look structured.', 'Injection.', 'Validate and quote.', 'Signed internal agents still validate.'),
        M('Unauthenticated webhooks', 'Quick setup.', 'Spoofed updates.', 'HTTPS plus auth.', 'None.'),
        M('No interface versioning', 'One version at start.', 'Breaking upgrades.', 'Versioned supportedInterfaces.', 'Single team.')],
    'decision': {'intro': 'How to connect to another capability?', 'rows': [
        ('Pure calculation or data API', 'Plain API', 'No agent semantics needed.'),
        ('Capability under your agent\'s control', 'MCP server', 'Tools and resources.'),
        ('Another team\'s agent with its own reasoning', 'A2A', 'Tasks, states, artifacts.'),
        ('Long-running remote task', 'A2A with push notifications', 'No held connections.'),
        ('Interactive progress', 'A2A streaming', 'Live updates.')]},
    'assessment': {
        'quiz': [
            Z('Path', 'Where is the Agent Card served?', ['/.well-known/agent-card.json', '/agent', '/mcp', '/openapi.json'], 'Well-known path.'),
            Z('Ver', 'Header carrying the protocol version?', ['A2A-Version', 'MCP-Protocol-Version', 'Accept-Version', 'X-Agent'], 'Per request.'),
            Z('Input', 'State when the agent needs a date?', ['TASK_STATE_INPUT_REQUIRED', 'TASK_STATE_FAILED', 'TASK_STATE_WORKING', 'TASK_STATE_REJECTED'], 'Waits for client.'),
            Z('Dup', 'Duplicates found for 2026-11-04?', ['3,904', '1,812', '0', '12'], 'Artifact data.'),
            Z('Auth', 'HTTP status without credentials?', ['401', '400', '403', '200'], 'Before work.'),
            Z('Push', 'Webhook pushes for the cancelled task?', ['2', '1', '0', '3'], 'Input required, canceled.')],
        'assignment': '<p>Write the Agent Card for an agent your team could offer to others: skills with examples, interfaces and versions, capabilities, security schemes. Then describe how callers handle each task state and how artifacts are validated.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: card 3, state handling 3, security 2, artifacts 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['A2A: agents delegating to agents.', 'Agent Card at the well-known path.', 'Tasks, messages, parts, artifacts, contextId.', 'Handle input and auth required.', 'Streaming or push for long tasks.', 'Remote output is untrusted data.'],
        'terms': [('Agent Card', 'Agent description document.'), ('Task', 'Unit of work with state.'), ('Part', 'Text, data, file or URL content.'), ('Artifact', 'Task output.'), ('Push notification', 'Webhook update.')],
        'configs': [('supportedInterfaces', 'Agent Card', 'Bindings and versions'), ('securitySchemes', 'Agent Card', 'How to authenticate'), ('capabilities.streaming', 'Agent Card', 'SSE support'), ('taskPushNotificationConfig', 'SendMessage', 'Webhook')],
        'practices': ['Registry of cards.', 'Handle every state.', 'Authenticated webhooks.', 'Shared trace ids.'],
        'talking': ['Agents are not tools.', 'Version the interface.', 'Output is input.']},
    'references': [
        {'title': 'A2A protocol specification', 'url': 'https://a2a-protocol.org/latest/specification/', 'version': '1.0.0', 'note': 'Agent Cards, tasks, operations and bindings.'},
        {'title': 'A2A project site', 'url': 'https://a2a-protocol.org/', 'version': 'current', 'note': 'Overview, SDKs and governance.'},
        {'title': 'Model Context Protocol specification 2026-07-28', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28', 'version': '2026-07-28', 'note': 'The complementary protocol for tools and data.'},
        {'title': 'RFC 8615: Well-Known Uniform Resource Identifiers', 'url': 'https://www.rfc-editor.org/rfc/rfc8615', 'version': '2019', 'note': 'The /.well-known/ convention.'}],
}
