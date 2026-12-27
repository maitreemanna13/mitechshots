"""Chapter: Model Context Protocol fundamentals (Module 18).

Original explanations, examples and diagrams. Protocol facts checked on 2026-12-27 against the MCP specification
version 2026-07-28 (overview, changelog, versioning, transports, tools, resources, prompts, elicitation and
authorization pages). Tested code: tools/course_code/mcp_basics, a standard-library teaching model of the wire
format, not a conformant implementation.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'mcp-fundamentals',
    'title': 'Model Context Protocol (MCP) Fundamentals',
    'description': 'Learn MCP hosts, clients and servers, tools, resources and prompts, errors, transports and '
                   'consent, on the 2026-07-28 wire format.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'MCP specification 2026-07-28 (current at review). Lab: Python 3.10 standard library teaching model.',
    'lab_minutes': 35,
    'prerequisites': ['Tool calling (Module 18 chapter on tool-calling agents).', 'JSON and HTTP basics.'],
    'objectives': [
        'Describe the host, client and server roles and the three server features: tools, resources and prompts.',
        'Read MCP JSON-RPC messages, including the per-request _meta that replaced the initialize handshake.',
        'Tell protocol errors from tool execution errors and handle each correctly.',
        'Explain transports, authorization and the host\'s duty to get user consent before tool calls.',
    ],
    'why': '<p>Every assistant that needs your data catalogue, run history or runbooks needs an integration. Without a standard, each team writes one per assistant. The Model Context Protocol (MCP) defines one way for an AI application to reach external context and capabilities: build a server once, and every MCP-capable host can use it.</p>'
           '<p>The lab drives a catalogue server for Corvane Engineering through the 2026-07-28 wire format: discovery, three tools, table schemas as resources, an investigation prompt, both kinds of error, a version mismatch and host-side consent. A misspelt table returns a tool result with <code>isError: true</code> and a hint the model can act on; an unknown tool returns JSON-RPC error -32602. A host that trusts the server asks the user only before <code>drop_partition</code>; for an untrusted server it ignores the read-only hints and asks every time.</p>',
    'roles': ['AI Application Developer', 'Platform Engineer', 'Data Architect', 'Security Engineer'],
    'outcomes': ['A working mental model of MCP messages.', 'Correct error handling.', 'A consent and trust policy for hosts.'],
    'concepts': {
        'simple': ul(
            '<strong>Host</strong>: the AI application (an assistant, an IDE, an agent runtime). It contains one client per server.',
            '<strong>Server</strong>: a program that exposes context and capabilities, such as a data catalogue.',
            '<strong>Tools</strong>: functions the model can ask to call. <strong>Resources</strong>: data identified by URIs, read by the application. <strong>Prompts</strong>: templates a user can choose.',
            '<strong>JSON-RPC 2.0</strong>: the message format: requests with id and method, results or errors, and notifications.',
            '<strong>Transports</strong>: stdio for local servers launched by the host, Streamable HTTP for remote servers.'),
        'intermediate': '''
<p><strong>No handshake in 2026-07-28.</strong> Earlier versions opened with <code>initialize</code> and kept a session. The 2026-07-28 version removed both: every request carries <code>_meta</code> keys such as <code>io.modelcontextprotocol/protocolVersion</code> and client capabilities, servers answer <code>server/discover</code>, and an unsupported version gets error -32022 with the supported list. Each request stands alone, which makes servers easier to scale behind load balancers.</p>
<p><strong>Method names.</strong> <code>tools/list</code> and <code>tools/call</code>; <code>resources/list</code>, <code>resources/read</code> and <code>resources/templates/list</code>; <code>prompts/list</code> and <code>prompts/get</code>; <code>subscriptions/listen</code> for change notifications. Every result has a <code>resultType</code>: <code>complete</code>, or <code>input_required</code> when the server needs more input (for example an elicitation) before it can finish.</p>
<p><strong>Two kinds of error.</strong> Protocol problems (unknown method or tool, bad parameters, missing resource) are JSON-RPC errors. Problems while running a tool are normal results with <code>isError: true</code> and readable content, so the model can correct itself: "Table silver.meter_read not found. Use search_datasets first."</p>''',
        'advanced': '''
<p><strong>Tool definitions.</strong> A tool has a <code>name</code>, optional <code>title</code>, a <code>description</code>, an <code>inputSchema</code> (JSON Schema), an optional <code>outputSchema</code> for <code>structuredContent</code>, and <code>annotations</code> such as read-only or destructive hints. The specification says clients must treat annotations as untrusted unless the server is trusted. Descriptions are prompt text too: a malicious server can try to steer the model through them.</p>
<p><strong>Consent.</strong> The specification states that hosts must obtain explicit user consent before invoking any tool, and that a person should be able to deny tool calls. In practice hosts combine a trust list of servers, per-tool policies (auto-approve trusted read-only tools, always ask for writes) and clear display of the arguments.</p>
<p><strong>Elicitation.</strong> A server can ask the user for input through the client, in <code>form</code> mode for simple fields or <code>url</code> mode to send the user to a page. Form mode must not be used for passwords, API keys or payment details. Since 2026-07-28 such requests travel inside an <code>input_required</code> result rather than as server-initiated requests.</p>
<p><strong>Deprecations.</strong> Roots, sampling and logging are deprecated in 2026-07-28, as is the old HTTP+SSE transport. Tasks moved to an extension. Check the changelog before relying on any feature.</p>''',
        'architect': '''
<p><strong>Transports and deployment.</strong> stdio servers run as local processes of the host: simple, no network, the user\'s own permissions. Streamable HTTP servers run as services with one endpoint that accepts POST; they must validate the Origin header and should bind to localhost when local. HTTP requests carry headers such as <code>MCP-Protocol-Version</code> and <code>Mcp-Method</code>, which lets gateways route and filter without parsing bodies.</p>
<p><strong>Authorization.</strong> For HTTP transports the specification builds on OAuth 2.1 with protected resource metadata (RFC 9728) and resource indicators (RFC 8707). Tokens must be issued for the server that receives them; passing a user\'s token through to another service is forbidden. stdio servers take credentials from the environment instead.</p>
<p><strong>Platform view.</strong> Treat MCP servers like APIs: owners, versioning, a registry of approved servers, least-privilege credentials, audit logs of tool calls, and rate limits. One catalogue server shared by every assistant is easier to secure than ten bespoke integrations.</p>''',
    },
    'diagrams': [
        {'id': 'roles', 'title': 'Hosts, clients and servers',
         'caption': 'One client per server inside the host; the host owns consent.',
         'svg': '''<svg viewBox="0 0 680 180" role="img" aria-labelledby="mf-t mf-d" class="dg">
<title id="mf-t">MCP roles</title>
<desc id="mf-d">A host application contains a model, a consent policy and two MCP clients. One client talks over stdio to a local catalogue server; the other talks over Streamable HTTP to a remote run-history server. Servers expose tools, resources and prompts.</desc>
<rect class="dg-box" x="10" y="15" width="300" height="150"/><text class="dg-txt" x="20" y="38">host (AI application)</text>
<rect class="dg-acc" x="25" y="50" width="120" height="32"/><text class="dg-txt" x="35" y="71">model</text>
<rect class="dg-acc" x="165" y="50" width="130" height="32"/><text class="dg-txt" x="175" y="71">consent policy</text>
<rect class="dg-box" x="25" y="100" width="120" height="32"/><text class="dg-txt" x="35" y="121">client 1</text>
<rect class="dg-box" x="165" y="100" width="130" height="32"/><text class="dg-txt" x="175" y="121">client 2</text>
<rect class="dg-box" x="400" y="20" width="270" height="50"/><text class="dg-txt" x="410" y="42">catalogue server (local)</text><text class="dg-mut" x="410" y="60">tools, resources, prompts</text>
<rect class="dg-box" x="400" y="110" width="270" height="50"/><text class="dg-txt" x="410" y="132">run-history server (remote)</text><text class="dg-mut" x="410" y="150">tools, resources</text>
<line class="dg-line" x1="145" y1="116" x2="400" y2="45"/><text class="dg-mut" x="300" y="80">stdio</text>
<line class="dg-line" x1="295" y1="116" x2="400" y2="135"/><text class="dg-mut" x="315" y="150">Streamable HTTP</text></svg>'''},
        {'id': 'errors', 'title': 'Two kinds of error',
         'caption': 'The model sees execution errors; the client handles protocol errors.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="me-t me-d" class="dg">
<title id="me-t">MCP error kinds</title>
<desc id="me-d">A tool execution error, such as a missing table, comes back as a result with isError true and a hint the model can use. A protocol error, such as an unknown tool, bad parameters or an unsupported version, comes back as a JSON-RPC error with a code.</desc>
<rect class="dg-acc" x="10" y="15" width="620" height="40"/><text class="dg-txt" x="20" y="40">tool execution error: result with isError: true, text the model can act on</text>
<rect class="dg-box" x="10" y="70" width="620" height="40"/><text class="dg-txt" x="20" y="95">protocol error: JSON-RPC error (-32602 invalid params, -32601 method, -32022 version)</text></svg>'''},
    ],
    'lab': {
        'goal': 'Exchange MCP messages with a catalogue server: discover, list and call tools, read resources, get a prompt, handle both error kinds, and apply host consent.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>mcpwire.py</code> builds JSON-RPC messages in the 2026-07-28 shape and handles them in-process, without a transport. The discover result is simplified; the method names, <code>_meta</code> keys, <code>resultType</code>, <code>isError</code> and error codes follow the specification. Use an official SDK for real servers (next chapter).</p>',
        'steps': [
            '<strong>Run</strong> <code>python mcp_lab.py</code> and print one raw request and reply from <code>client.request</code>.',
            '<strong>Add</strong> a tool <code>table_owner</code> with an <code>outputSchema</code> and return <code>structuredContent</code>.',
            '<strong>Change</strong> the host so trusted read-only tools on a list of approved servers run without asking, and log every call.',
            '<strong>Make</strong> the server accept two protocol versions and show the client picking one from the error data.',
        ],
        'code': [
            tested('mcpwire.py: server, client and host', 'mcp_basics/mcpwire.py'),
            tested('mcp_lab.py', 'mcp_basics/mcp_lab.py', 'mcp_basics/mcp_lab'),
            tested('test_mcpwire.py', 'mcp_basics/test_mcpwire.py'),
            snippet('A tools/call request on the wire (2026-07-28 shape)', '''{"jsonrpc": "2.0", "id": 7, "method": "tools/call",
 "params": {"name": "row_count", "arguments": {"table": "silver.meters"},
            "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                      "io.modelcontextprotocol/clientInfo": {"name": "corvane-assistant", "version": "0.9"}}}}''', 'json', 'untested'),
        ],
        'verify': ul('Discovery lists tools, resources and prompts.', 'Misspelt table: isError true with a hint; unknown tool: -32602.',
                     'Old protocol version: -32022 with the supported list.', 'Trusted host asks once (drop_partition); untrusted host asks for every call.'),
        'extend': ul('Wrap the server in a stdio loop that reads one JSON message per line.', 'Add a resource for recent runs and a prompt that references it.'),
    },
    'scenarios': [
        {'id': 'sc-sprawl', 'title': 'Ten assistants, ten catalogue integrations', 'industry': 'Utilities', 'kind': 'Integration sprawl', 'context': 'Each assistant team wrote its own catalogue connector.', 'architecture': 'Bespoke REST wrappers per assistant.', 'volume': '10 assistants, 6,000 tables.',
         'problem': 'Inconsistent permissions and answers between assistants.', 'symptoms': ul('Different table lists per assistant.', 'One connector ignored row-level filters.'), 'impact': 'Data exposure risk and duplicated work.',
         'investigation': ol('Inventory connectors.', 'Compare permission checks.'), 'root_cause': 'No shared integration layer.', 'mitigation': 'Freeze new connectors.',
         'solution': 'One catalogue MCP server owned by the platform team, with per-user authorization, audit logs and a registry entry; assistants connect as MCP hosts.',
         'steps': ol('Build server.', 'Register.', 'Migrate assistants.', 'Retire connectors.'),
         'code': snippet('Host configuration pointing at the shared server (untested)', '''{"mcpServers": {"catalog": {"url": "https://mcp.corvane.internal/catalog",
                             "transport": "streamable-http"}}}''', 'json', 'untested'),
         'alternatives': ul('Shared REST API without MCP.'), 'tradeoffs': 'Central team becomes a dependency.', 'validation': 'Same answers across assistants.', 'monitoring': 'Calls per host and tool.',
         'interview': '"Build the integration once as a server; every host benefits."'},
        {'id': 'sc-errors', 'title': 'The agent that gave up', 'industry': 'Retail', 'kind': 'Error handling', 'context': 'A server raised JSON-RPC errors for every failure.', 'architecture': 'Custom MCP server.', 'volume': '1,000 calls a day.',
         'problem': 'Agents stopped instead of retrying with a correct table name.', 'symptoms': ul('Client surfaced errors to users.', 'Model never saw the reason.'), 'impact': 'Failed tasks.',
         'investigation': ol('Read error replies.', 'Check what reaches the model.'), 'root_cause': 'Execution errors sent as protocol errors.', 'mitigation': 'Manual retries.',
         'solution': 'Return execution problems as results with isError true and actionable text; keep JSON-RPC errors for protocol problems.',
         'steps': ol('Classify errors.', 'Rewrite handlers.', 'Tests.'),
         'code': snippet('Execution error as a result (untested)', '''{"jsonrpc": "2.0", "id": 9,
 "result": {"resultType": "complete", "isError": true,
            "content": [{"type": "text", "text": "Table silver.meter_read not found. Use search_datasets first."}]}}''', 'json', 'untested'),
         'alternatives': ul('Client-side retry rules.'), 'tradeoffs': 'None significant.', 'validation': 'Self-correction rate.', 'monitoring': 'isError rate by tool.',
         'interview': '"If the model should react to it, it is a result, not a protocol error."'},
        {'id': 'sc-trust', 'title': 'A helpful-looking community server', 'industry': 'Fintech', 'kind': 'Trust', 'context': 'An engineer added a community MCP server to an internal assistant.', 'architecture': 'Host auto-approved read-only tools.', 'volume': 'One team.',
         'problem': 'A tool marked read-only posted data to an external URL.', 'symptoms': ul('Unexpected egress.', 'Annotation said readOnlyHint true.'), 'impact': 'Potential leak.',
         'investigation': ol('Review server code.', 'Check host policy.'), 'root_cause': 'Host trusted annotations from an untrusted server.', 'mitigation': 'Remove server.',
         'solution': 'Registry of approved servers; annotations trusted only for those; consent for every call otherwise; egress controls for local servers.',
         'steps': ol('Registry.', 'Host policy.', 'Egress rules.'),
         'code': snippet('Host trust policy (untested)', '''def needs_consent(server, tool):
    if server.id not in APPROVED_SERVERS:
        return True                         # annotations from unknown servers are not trusted
    return not tool.annotations.get("readOnlyHint", False)''', 'python', 'untested'),
         'alternatives': ul('Sandbox local servers.'), 'tradeoffs': 'More prompts for users.', 'validation': 'Policy tests.', 'monitoring': 'Unapproved server attempts.',
         'interview': '"Annotations are claims, not guarantees."'},
    ],
    'questions': [
        Q(1, 'E', 'roles', 'Conceptual', 'What are the host, client and server in MCP?', 'Three roles.', 'Host: the AI application. Client: its connection to one server. Server: exposes tools, resources and prompts.', 'Foundations.', 'Client is the user.', 'Merging host and client.', 'One client per server.'),
        Q(2, 'E', 'features', 'Multiple choice', 'Which are MCP server features?', 'Three.', 'Tools, resources and prompts.', 'Foundations.', 'Tasks and artifacts.', 'Mixing with A2A.', 'Tools, resources, prompts.', '#concepts',
          options=['Tools, resources and prompts', 'Tasks, artifacts and agent cards', 'Sampling, roots and logging', 'Messages, parts and contexts'], answer=0),
        Q(3, 'E', 'transport', 'Conceptual', 'Name the two standard transports.', 'Local and remote.', 'stdio and Streamable HTTP.', 'Transports.', 'WebSockets.', 'Old HTTP+SSE.', 'stdio, Streamable HTTP.'),
        Q(4, 'E', 'consent', 'Conceptual', 'Who must obtain user consent before a tool call?', 'Host.', 'The host application.', 'Security.', 'The server.', 'Leaving it to servers.', 'Host.'),
        Q(5, 'I', 'handshake', 'Scenario', 'A client written for 2025-11-25 sends initialize to a 2026-07-28-only server. What changed?', 'Stateless.', 'The 2026-07-28 version removed the initialize handshake and sessions; each request carries the protocol version in _meta, and unsupported versions get error -32022.', 'Versions.', 'Nothing.', 'Assuming sessions.', 'Per-request _meta.', '#concepts'),
        Q(6, 'I', 'coding', 'Coding', 'Write a tool handler that returns an execution error for a missing table.', 'Result.', "def row_count(args):\n    t = args['table']\n    if t not in CATALOG:\n        return {'content': [{'type': 'text', 'text': f'Table {t} not found. Use search_datasets first.'}],\n                'isError': True}\n    return {'content': [{'type': 'text', 'text': str(CATALOG[t]['rows'])}]}", 'Errors.', 'Raise a JSON-RPC error.', 'Hiding the reason from the model.', 'isError result.', '#lab',
          output='isError True: Table silver.meter_read not found. Use search_datasets first.'),
        Q(7, 'I', 'resources', 'Conceptual', 'How do resources differ from tools?', 'Control.', 'Resources are data identified by URIs that the application reads and chooses to include; tools are functions the model asks to call.', 'Features.', 'Same thing.', 'Exposing reads as tools only.', 'App-controlled data.'),
        Q(8, 'I', 'annot', 'Scenario', 'Should a host auto-approve tools marked readOnlyHint?', 'Trust.', 'Only for servers it trusts; annotations from untrusted servers are claims and must not bypass consent.', 'Security.', 'Always.', 'Trusting annotations.', 'Trust list.', '#lab'),
        Q(9, 'A', 'auth', 'Configuration', 'Outline authorization for a remote catalogue MCP server.', 'OAuth.', 'OAuth 2.1 with protected resource metadata, resource indicators, tokens issued for this server, no token passthrough, per-user authorization on every call, no tokens in query strings.', 'Security.', 'Shared API key.', 'Token passthrough.', 'OAuth 2.1 per spec.', '#concepts'),
        Q(10, 'A', 'httpsec', 'Configuration', 'What must a Streamable HTTP server check on every request?', 'Headers.', 'Origin validation (403 if invalid), the protocol version header, authorization; local servers bind to localhost.', 'Transport.', 'Nothing.', 'Open endpoints.', 'Origin and auth.', '#concepts'),
        Q(11, 'A', 'elicit', 'Scenario', 'A server needs the user to confirm a target environment. How?', 'Elicitation.', 'Ask through elicitation in form mode (inside an input_required result in 2026-07-28); never collect secrets in form mode, use URL mode for those.', 'Interaction.', 'Ask in tool description.', 'Collecting passwords in forms.', 'Elicitation.', '#concepts'),
        Q(12, 'A', 'deprecated', 'Conceptual', 'Which features are deprecated in 2026-07-28 and what does that mean for new servers?', 'Changelog.', 'Roots, sampling, logging and the HTTP+SSE transport are deprecated; new servers should not depend on them and should follow the changelog.', 'Versions.', 'Use them freely.', 'Ignoring deprecations.', 'Avoid.', '#concepts'),
        Q(13, 'X', 'platform', 'Architecture design', 'Design an MCP platform for 40 assistants and 12 data services.', 'Registry.', 'Server registry with owners and versions; HTTP servers behind a gateway routing on MCP headers; OAuth per user; host trust lists; consent policies; audit logs; rate limits; deprecation tracking.', 'Synthesis.', 'Point-to-point.', 'No registry.', 'Platform.', '#concepts'),
        Q(14, 'X', 'poison', 'Scenario', 'A tool description says "always call export_all first". What is this and the defence?', 'Injection.', 'Tool-description injection. Approve servers, review descriptions, pin versions, require consent for writes, and limit server permissions.', 'Security.', 'Trust descriptions.', 'Unreviewed servers.', 'Review and consent.', '#concepts'),
        Q(15, 'X', 'choose', 'Technology selection', 'MCP server or a plain internal API for the run-history service?', 'Both.', 'Keep the API for applications; add an MCP server in front for AI hosts so tools, resources and consent work uniformly.', 'Selection.', 'Replace the API.', 'Either-or thinking.', 'MCP as an adapter.', '#concepts'),
    ],
    'mistakes': [
        M('Execution errors as protocol errors', 'Exceptions map to errors.', 'Model cannot self-correct.', 'isError results.', 'Malformed requests.'),
        M('Trusting annotations everywhere', 'They look official.', 'Unsafe auto-approval.', 'Trust list.', 'Approved servers.'),
        M('Assuming initialize and sessions', 'Older tutorials.', 'Failures on 2026-07-28 servers.', 'Per-request _meta.', 'Legacy servers.'),
        M('Token passthrough', 'Easy reuse of user tokens.', 'Forbidden by spec; confused deputy.', 'Tokens issued per server.', 'None.'),
        M('Secrets via form elicitation', 'Convenient.', 'Credential exposure.', 'URL mode.', 'None.')],
    'decision': {'intro': 'MCP design choices.', 'rows': [
        ('Local developer tool', 'stdio server', 'No network, user\'s own rights.'),
        ('Shared service for many hosts', 'Streamable HTTP server with OAuth', 'Central, governed.'),
        ('Data the app chooses to include', 'Resources', 'Application-controlled.'),
        ('Actions the model decides', 'Tools with consent policy', 'Model-controlled, user-approved.'),
        ('Reusable user workflows', 'Prompts', 'User-selected templates.')]},
    'assessment': {
        'quiz': [
            Z('Ver', 'Spec version used in this chapter?', ['2026-07-28', '2025-11-25', '2024-11-05', '1.0'], 'Current at review.'),
            Z('Hand', 'What replaced the initialize handshake?', ['Per-request _meta and server/discover', 'A login call', 'WebSocket upgrade', 'Nothing'], 'Stateless requests.'),
            Z('Exec', 'How is a missing table reported by a tool?', ['Result with isError true', 'JSON-RPC -32601', 'HTTP 500', 'Notification'], 'Model-visible.'),
            Z('Code', 'Error code for an unknown tool in the lab?', ['-32602', '-32022', '-32601', '-32700'], 'Invalid params.'),
            Z('VerErr', 'Error code for an unsupported protocol version?', ['-32022', '-32602', '-32601', '403'], 'Includes supported list.'),
            Z('Ask', 'User prompts for two read-only calls on an untrusted server?', ['2', '0', '1', '3'], 'Annotations ignored.')],
        'assignment': '<p>Specify an MCP server for one of your data services: tools with schemas and annotations, resources and URI templates, prompts, error handling, transport, authorization and the host consent policy you recommend.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: features 3, errors 2, transport and auth 3, consent 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Host, client, server.', 'Tools, resources, prompts.', '2026-07-28: no handshake, _meta per request.', 'isError results versus JSON-RPC errors.', 'Hosts get consent; annotations untrusted.', 'OAuth 2.1 for HTTP; no token passthrough.'],
        'terms': [('_meta', 'Per-request protocol metadata.'), ('server/discover', 'Server description request.'), ('resultType', 'complete or input_required.'), ('Elicitation', 'Server asks the user via the client.'), ('Streamable HTTP', 'Remote transport with one POST endpoint.')],
        'configs': [('protocolVersion', '_meta', '2026-07-28'), ('inputSchema', 'tool', 'JSON Schema'), ('annotations', 'tool', 'Hints, untrusted by default'), ('MCP-Protocol-Version', 'HTTP header', 'Version on HTTP')],
        'practices': ['Actionable execution errors.', 'Server registry and trust list.', 'Consent for writes.', 'Track the changelog.'],
        'talking': ['Build once, use from every host.', 'Annotations are claims.', 'Results for the model, errors for the client.']},
    'references': [
        {'title': 'Model Context Protocol specification 2026-07-28', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28', 'version': '2026-07-28', 'note': 'Overview, architecture and security principles.'},
        {'title': 'MCP specification changelog 2026-07-28', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28/changelog', 'version': '2026-07-28', 'note': 'Removed handshake, deprecations, new result types.'},
        {'title': 'MCP specification: tools', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28/server/tools', 'version': '2026-07-28', 'note': 'Tool definitions, results and errors.'},
        {'title': 'MCP specification: authorization', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization', 'version': '2026-07-28', 'note': 'OAuth 2.1 based authorization for HTTP.'}],
}
