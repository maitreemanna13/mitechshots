"""Chapter: Building an MCP server in Python (Module 18).

Original explanations, examples and diagrams. Message shapes follow the MCP specification 2026-07-28 (checked
2026-12-27). Tested code: tools/course_code/mcp_server, a standard-library stdio server backed by SQLite. Official
SDK code appears as untested snippets because SDK APIs differ between major versions.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

SDK = '''# Official Python SDK, package "mcp" (pip install "mcp[cli]"). Shown in the 1.x FastMCP style; the 2.x docs
# introduce an MCPServer class with the same decorator idea. Check which protocol versions your SDK release supports.
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("corvane-catalog")

@mcp.tool()
def aggregate(table: str, measure: str, group_by: str) -> dict:
    """Sum a measure grouped by one dimension. Only catalogue column names are accepted."""
    check_access(current_caller(), table)
    return run_safe_aggregate(table, measure, group_by)

@mcp.resource("catalog://tables/{table}")
def table_schema(table: str) -> str:
    """Schema and owner of one table."""
    return json.dumps(describe(table))

@mcp.prompt()
def investigate_failure(table: str, error: str = "") -> str:
    return f"The load into {table} failed: {error}. Read its schema resource and check recent row counts."

if __name__ == "__main__":
    mcp.run()                      # stdio by default; use the Streamable HTTP transport for a shared service'''

CHAPTER = {
    'slug': 'mcp-server-python',
    'title': 'Building a Production MCP Server in Python',
    'description': 'Build a stdio MCP server over SQLite with generated schemas, validation, safe SQL, per-caller '
                   'access, pagination, caps and audit.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'MCP specification 2026-07-28. Lab: Python 3.10 standard library with sqlite3. SDK snippet untested.',
    'lab_minutes': 45,
    'prerequisites': ['MCP fundamentals (previous chapter).', 'SQL and Python type hints.'],
    'objectives': [
        'Turn typed Python functions into MCP tools with input schemas and descriptions.',
        'Reject bad input at the protocol layer and return actionable execution errors.',
        'Build SQL only from catalogue identifiers so tool arguments cannot inject statements.',
        'Enforce per-caller authorization, pagination, size caps and an audit log.',
        'Choose between stdio and Streamable HTTP deployment and know what the official SDK adds.',
    ],
    'why': '<p>An MCP server is an API whose caller is a model acting for a person. Arguments arrive from text the model generated, possibly influenced by documents it read. The server must assume nothing: validate every argument, enforce who may see what, cap what it returns, and record what happened.</p>'
           '<p>The lab runs a catalogue server for Corvane Engineering as a real subprocess over stdio, backed by SQLite. Three typed functions become tools with generated schemas. A missing argument, a wrong type and an unexpected <code>where</code> argument are rejected as protocol errors. An injection attempt in <code>group_by</code> fails because SQL is built only from catalogue column names. The metering analyst is denied the billing table; the billing analyst reads it. A 500-row request returns 5 rows. Every tool call lands in the audit log with the caller.</p>',
    'roles': ['AI Application Developer', 'Data Engineer', 'Platform Engineer', 'Security Engineer'],
    'outcomes': ['A working stdio MCP server.', 'A server hardening checklist.', 'A deployment decision.'],
    'concepts': {
        'simple': ul(
            '<strong>Tool from a function</strong>: the function name, docstring and typed parameters become the tool\'s name, description and input schema.',
            '<strong>stdio server</strong>: the host starts the server as a process and exchanges one JSON message per line.',
            '<strong>Validation</strong>: arguments are checked against the schema before the function runs.',
            '<strong>Authorization</strong>: the server decides per call whether this caller may use this data.',
            '<strong>Audit log</strong>: an append-only record of who called which tool with which arguments and what happened.'),
        'intermediate': '''
<p><strong>Descriptions are part of the interface.</strong> The model chooses tools from their names and descriptions. Say what the tool does, what inputs mean and what to do next on failure. "Only catalogue column names are accepted" prevents many bad calls before they happen.</p>
<p><strong>Where errors go.</strong> Schema violations (missing, wrong type, unexpected argument) are protocol errors (-32602): the request itself is wrong. Business problems (unknown table, no permission, invalid measure) are execution errors returned as results with <code>isError: true</code> and guidance the model can follow.</p>
<p><strong>Safe SQL.</strong> Never paste arguments into SQL. Values go through parameters; identifiers (tables, columns) are accepted only if they appear in the catalogue. The injection attempt <code>region; DROP TABLE meter_daily</code> never reached the database.</p>''',
        'advanced': '''
<p><strong>Identity and authorization.</strong> A stdio server runs as the user and takes identity from its environment; the lab uses <code>CATALOG_CALLER</code>. A Streamable HTTP server authenticates each request with an OAuth access token issued for it and maps the subject to roles. Check permissions inside every tool, close to the data, and filter list results to what the caller may see: the metering analyst never learns that a billing table exists beyond a denial.</p>
<p><strong>Bounded results.</strong> Models pay for every token they read. Cap rows, paginate lists with opaque cursors, return totals and a <code>truncated</code> flag, and prefer aggregates to raw rows. Structured content lets hosts render tables without parsing text.</p>
<p><strong>Audit.</strong> Log caller, tool, arguments, outcome and a sequence or timestamp for every call, including denials. Protocol-level rejections can be logged separately. Treat the log as sensitive: arguments may contain personal data.</p>''',
        'architect': '''
<p><strong>stdio or Streamable HTTP.</strong> stdio suits developer tools and per-user local access: no network surface, the user\'s own credentials. Streamable HTTP suits shared services: one deployment, central authorization, monitoring and rate limits, at the cost of running a secure web service (Origin checks, TLS, OAuth, no token passthrough).</p>
<p><strong>SDK or hand-written.</strong> The official SDKs handle message framing, schemas from type hints, transports and protocol version negotiation. Use them for real servers; the lab\'s hand-written server exists to show what they do. Pin SDK versions and check which protocol versions each release supports.</p>
<p><strong>Operating servers.</strong> Version tools (do not change meaning silently), publish them in a registry with an owner, test with an evaluation set of realistic model calls, and monitor error rates, denials and latency per tool.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'Inside a hardened MCP server',
         'caption': 'Each request passes version, schema and permission checks before touching data.',
         'svg': '''<svg viewBox="0 0 680 120" role="img" aria-labelledby="ms-t ms-d" class="dg">
<title id="ms-t">MCP server request path</title>
<desc id="ms-d">A request read from stdio passes a protocol version check, schema validation, a permission check, safe SQL built from catalogue identifiers, and a result cap, and is written to the audit log before the reply is returned.</desc>
<rect class="dg-box" x="10" y="35" width="95" height="40"/><text class="dg-txt" x="20" y="60">stdin line</text>
<rect class="dg-box" x="120" y="35" width="90" height="40"/><text class="dg-txt" x="130" y="60">version</text>
<rect class="dg-box" x="225" y="35" width="90" height="40"/><text class="dg-txt" x="235" y="60">schema</text>
<rect class="dg-acc" x="330" y="35" width="100" height="40"/><text class="dg-txt" x="340" y="60">permission</text>
<rect class="dg-box" x="445" y="35" width="95" height="40"/><text class="dg-txt" x="455" y="60">safe SQL</text>
<rect class="dg-box" x="555" y="35" width="115" height="40"/><text class="dg-txt" x="565" y="60">cap + audit</text>
<line class="dg-line" x1="105" y1="55" x2="120" y2="55"/><line class="dg-line" x1="210" y1="55" x2="225" y2="55"/><line class="dg-line" x1="315" y1="55" x2="330" y2="55"/><line class="dg-line" x1="430" y1="55" x2="445" y2="55"/><line class="dg-line" x1="540" y1="55" x2="555" y2="55"/>
<text class="dg-mut" x="120" y="100">-32022 / -32602 protocol errors</text><text class="dg-mut" x="400" y="100">isError results for the model</text></svg>'''},
        {'id': 'deploy', 'title': 'stdio versus Streamable HTTP',
         'caption': 'Local per-user process or shared governed service.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="md-t md-d" class="dg">
<title id="md-t">Deployment options</title>
<desc id="md-d">stdio: the host launches the server locally, identity from the environment, no network. Streamable HTTP: a shared service behind TLS with OAuth tokens issued for it, Origin checks and central monitoring.</desc>
<rect class="dg-box" x="10" y="15" width="300" height="80"/><text class="dg-txt" x="20" y="38">stdio</text><text class="dg-mut" x="20" y="60">host launches process</text><text class="dg-mut" x="20" y="80">identity from environment</text>
<rect class="dg-acc" x="330" y="15" width="300" height="80"/><text class="dg-txt" x="340" y="38">Streamable HTTP</text><text class="dg-mut" x="340" y="60">shared service, OAuth, Origin check</text><text class="dg-mut" x="340" y="80">central audit and rate limits</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run a catalogue MCP server over stdio and verify schemas, validation, injection safety, authorization, pagination, caps and audit.',
        'setup': '<p>Python 3.10 or later, standard library only (sqlite3). <code>catalog_server.py</code> is a complete stdio server; <code>server_lab.py</code> starts it as a subprocess per caller and talks JSON lines. The <code>debug/audit</code> method exists only for the lab; a real server would write the audit log to durable storage.</p>',
        'steps': [
            '<strong>Run</strong> <code>python server_lab.py</code>. Then start the server by hand and paste a tools/list request.',
            '<strong>Add</strong> a <code>row_count(table: str)</code> tool and check that it appears with a generated schema.',
            '<strong>Add</strong> a date filter to <code>aggregate</code> using a SQL parameter, and test it with a malicious value.',
            '<strong>Write</strong> the audit log to a JSON-lines file and add a timestamp in UTC.',
        ],
        'code': [
            tested('catalog_server.py: the server', 'mcp_server/catalog_server.py'),
            tested('server_lab.py: a stdio client', 'mcp_server/server_lab.py', 'mcp_server/server_lab'),
            tested('test_server.py', 'mcp_server/test_server.py'),
            snippet('The same server with the official Python SDK (untested)', SDK, 'python', 'untested'),
        ],
        'verify': ul('Three tools with generated schemas.', 'Missing, wrongly typed and unexpected arguments: -32602.',
                     'Injection in group_by: isError with allowed columns.', 'Metering analyst denied billing_daily; 500 rows capped to 5; three audit entries.'),
        'extend': ul('Expose table schemas as resources with a URI template.', 'Add a rate limit per caller and return an execution error when exceeded.'),
    },
    'scenarios': [
        {'id': 'sc-inject', 'title': 'The query tool that took SQL', 'industry': 'Retail', 'kind': 'Injection', 'context': 'A server exposed run_sql(query) to an analytics assistant.', 'architecture': 'Free-form SQL tool with a service account.', 'volume': '300 users.',
         'problem': 'A document in a retrieved wiki page led the model to run a DELETE.', 'symptoms': ul('Rows missing from a staging table.', 'Audit shows the assistant\'s service account.'), 'impact': 'Data loss and rebuild.',
         'investigation': ol('Trace the tool call.', 'Find the injected instruction.'), 'root_cause': 'Free-form SQL with write permissions.', 'mitigation': 'Revoke writes.',
         'solution': 'Replace run_sql with typed tools that build SQL from catalogue identifiers and parameters; read-only credentials; per-user authorization.',
         'steps': ol('Typed tools.', 'Read-only role.', 'Per-user auth.'),
         'code': snippet('Identifiers from the catalogue only (untested)', '''if group_by not in TABLES[table]["dims"]:
    raise ToolError(f"group_by must be one of {TABLES[table]['dims']}")
sql = f"SELECT {group_by}, SUM({measure}) FROM {table} WHERE read_date >= ? GROUP BY {group_by}"
rows = conn.execute(sql, (start_date,)).fetchall()''', 'python', 'untested'),
         'alternatives': ul('SQL parser allowlist.'), 'tradeoffs': 'Less flexibility.', 'validation': 'Injection test suite.', 'monitoring': 'Rejected arguments.',
         'interview': '"Tool arguments are untrusted input written by a model."'},
        {'id': 'sc-identity', 'title': 'One service account for everyone', 'industry': 'Healthcare', 'kind': 'Authorization', 'context': 'A shared HTTP MCP server queried data with one powerful account.', 'architecture': 'Server-wide credentials.', 'volume': '1,200 users.',
         'problem': 'Users saw data their own roles did not allow.', 'symptoms': ul('Audit cannot tell users apart.', 'Row filters bypassed.'), 'impact': 'Compliance breach.',
         'investigation': ol('Map identity flow.', 'Check per-call checks.'), 'root_cause': 'No per-user authorization.', 'mitigation': 'Restrict server to admins.',
         'solution': 'OAuth tokens issued for the server; map subject to roles; check per tool; query through views with row filters; audit by user.',
         'steps': ol('OAuth.', 'Role mapping.', 'Per-tool checks.', 'Audit.'),
         'code': snippet('Per-call authorization (untested)', '''def aggregate(table, measure, group_by, *, caller):
    if not policy.can_read(caller.roles, table):
        raise ToolError(f"Permission denied for {table}")
    return warehouse.as_user(caller.subject).aggregate(table, measure, group_by)''', 'python', 'untested'),
         'alternatives': ul('Per-user stdio servers.'), 'tradeoffs': 'Token plumbing.', 'validation': 'Role-based tests.', 'monitoring': 'Denials by user.',
         'interview': '"The server checks the person, not just the assistant."'},
        {'id': 'sc-size', 'title': 'The 50,000-row answer', 'industry': 'Logistics', 'kind': 'Result size', 'context': 'A tool returned whole tables to the model.', 'architecture': 'No caps.', 'volume': 'Large tables.',
         'problem': 'Context overflow and huge bills.', 'symptoms': ul('Truncated conversations.', 'Slow replies.'), 'impact': 'Failed tasks.',
         'investigation': ol('Measure result sizes.', 'Find worst tools.'), 'root_cause': 'Unbounded results.', 'mitigation': 'Manual limits in prompts.',
         'solution': 'Row caps, pagination with cursors, totals and truncated flags, aggregates by default.',
         'steps': ol('Caps.', 'Cursors.', 'Aggregates.'),
         'code': snippet('Capped result (untested)', '''rows = cursor.fetchmany(MAX_ROWS + 1)
return {"rows": rows[:MAX_ROWS], "truncated": len(rows) > MAX_ROWS,
        "hint": "Use aggregate for summaries"}''', 'python', 'untested'),
         'alternatives': ul('Return a resource link to a file.'), 'tradeoffs': 'More calls for detail.', 'validation': 'Max tokens per result.', 'monitoring': 'Result size percentiles.',
         'interview': '"Return what a model can read, not what a database can produce."'},
    ],
    'questions': [
        Q(1, 'E', 'schema', 'Conceptual', 'Where does a tool\'s input schema come from in the lab?', 'Hints.', 'From the function\'s type hints and defaults; the docstring becomes the description.', 'Foundations.', 'Hand-written JSON only.', 'Untyped parameters.', 'Generated.'),
        Q(2, 'E', 'stdio', 'Conceptual', 'How does a stdio server exchange messages?', 'Lines.', 'The host starts it as a process; one JSON-RPC message per line on stdin and stdout.', 'Transport.', 'HTTP.', 'Printing logs to stdout.', 'JSON lines.'),
        Q(3, 'E', 'where', 'Multiple choice', 'An unexpected argument "where" is sent. What happens?', 'Schema.', 'A protocol error -32602, because the schema disallows extra properties.', 'Validation.', 'Ignored.', 'Silently accepting.', 'Reject.', '#lab',
          options=['Protocol error -32602', 'isError result', 'Argument used as SQL', 'Ignored silently'], answer=0),
        Q(4, 'E', 'audit', 'Conceptual', 'What should an audit entry contain?', 'Who, what.', 'Caller, tool, arguments, outcome, and a sequence or timestamp.', 'Governance.', 'Only errors.', 'No caller.', 'Complete record.'),
        Q(5, 'I', 'inject', 'Scenario', 'Why did the injection in group_by fail?', 'Allowlist.', 'Identifiers were accepted only if they matched catalogue columns; the string was rejected before SQL was built.', 'Security.', 'SQLite blocked it.', 'Relying on the database.', 'Allowlisted identifiers.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a decorator that registers a function as a tool with a generated schema.', 'inspect.', "def tool(fn):\n    hints = typing.get_type_hints(fn)\n    params = inspect.signature(fn).parameters.values()\n    props = {p.name: {'type': TYPES[hints[p.name]]} for p in params}\n    req = [p.name for p in params if p.default is inspect.Parameter.empty]\n    TOOLS[fn.__name__] = {'description': inspect.getdoc(fn), 'inputSchema':\n        {'type': 'object', 'properties': props, 'required': req, 'additionalProperties': False}}\n    return fn", 'Schemas.', 'Hand-written JSON.', 'Missing additionalProperties.', 'Generated schema.', '#lab',
          output="aggregate(table: string, measure: string, group_by: string)  required ['table', 'measure', 'group_by']"),
        Q(7, 'I', 'deny', 'Scenario', 'Should a permission denial be a protocol error or an execution error?', 'Model.', 'An execution error (isError) with a clear message, so the model can tell the user or choose another table.', 'Errors.', 'Protocol error.', 'Hiding the reason.', 'isError.', '#lab'),
        Q(8, 'I', 'caps', 'Conceptual', 'Why cap results and paginate?', 'Tokens.', 'Models pay for and are confused by huge outputs; caps, cursors and truncated flags keep results useful.', 'Design.', 'Databases are fast.', 'Unbounded output.', 'Bounded results.'),
        Q(9, 'A', 'identity', 'Architecture design', 'How does a Streamable HTTP server know the caller?', 'Tokens.', 'An OAuth access token issued for this server on every request; map its subject to roles; never accept or forward other tokens.', 'Security.', 'Trust a header.', 'Token passthrough.', 'Validated tokens.', '#concepts'),
        Q(10, 'A', 'listfilter', 'Scenario', 'list_tables shows tables a caller cannot read. Why is that a problem?', 'Disclosure.', 'Names and descriptions leak information and invite denied calls; filter lists by permission.', 'Security.', 'Harmless.', 'Unfiltered metadata.', 'Filter by role.', '#lab'),
        Q(11, 'A', 'sdk', 'Technology selection', 'Hand-written server or official SDK?', 'SDK.', 'SDK for real servers: framing, transports, schema generation and version negotiation; hand-written only for learning or unusual runtimes.', 'Selection.', 'Always hand-written.', 'Reinventing protocol handling.', 'Use the SDK.', '#concepts'),
        Q(12, 'A', 'version', 'Scenario', 'A tool\'s meaning must change. How do you release it?', 'Versioning.', 'Add a new tool or version, keep the old one during a deprecation window, update descriptions, announce in the registry.', 'Operations.', 'Change in place.', 'Silent changes.', 'New name or version.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the production catalogue MCP service for 2,000 users.', 'Layers.', 'Streamable HTTP behind TLS and a gateway; OAuth per user; typed tools with catalogue allowlists; per-tool authorization; caps and cursors; audit to durable storage; rate limits; registry entry; evaluation suite; monitoring.', 'Synthesis.', 'stdio for everyone.', 'Shared service account.', 'Governed service.', '#concepts'),
        Q(14, 'X', 'logs', 'Open-ended', 'What risks does the audit log itself carry?', 'Sensitive.', 'Arguments may contain personal data or secrets: restrict access, set retention, redact known fields, and include in deletion processes.', 'Governance.', 'None.', 'Logging everything forever.', 'Protect logs.', '#concepts'),
        Q(15, 'X', 'eval', 'Open-ended', 'How do you test an MCP server beyond unit tests?', 'Model calls.', 'An evaluation set of realistic user requests run through a host and model; measure right tool, valid arguments, denials, result sizes and errors; plus injection and permission suites.', 'Testing.', 'Unit tests only.', 'Ignoring model behaviour.', 'End-to-end evals.', '#concepts'),
    ],
    'mistakes': [
        M('Free-form SQL tools', 'Flexible.', 'Injection and writes.', 'Typed tools with allowlists.', 'Sandboxed read-only replicas.'),
        M('One service account', 'Simple.', 'Users see too much.', 'Per-user authorization.', 'Public data.'),
        M('Unbounded results', 'Complete answers.', 'Context overflow.', 'Caps and cursors.', 'Tiny tables.'),
        M('Logging to stdout in a stdio server', 'Habit.', 'Corrupts the protocol stream.', 'Log to stderr or files.', 'None.'),
        M('Changing tool meaning in place', 'Quick fix.', 'Silent behaviour changes.', 'Version tools.', 'Bug fixes.')],
    'decision': {'intro': 'MCP server choices.', 'rows': [
        ('Personal developer tool', 'stdio with SDK', 'Simple, local identity.'),
        ('Shared data service', 'Streamable HTTP with OAuth', 'Central control.'),
        ('Queries over warehouse data', 'Typed tools with allowlisted identifiers', 'No injection.'),
        ('Large outputs', 'Caps, cursors, aggregates', 'Readable results.'),
        ('Regulated data', 'Per-user auth, row filters, audit', 'Compliance.')]},
    'assessment': {
        'quiz': [
            Z('Tools', 'Tools exposed by the lab server?', ['3', '2', '5', '1'], 'list_tables, aggregate, sample_rows.'),
            Z('Missing', 'Error for a missing required argument?', ['-32602', '-32022', 'isError', '-32601'], 'Protocol error.'),
            Z('Inject', 'How was the injection reported?', ['isError result', '-32602', 'Crash', 'Executed'], 'Execution error with guidance.'),
            Z('Deny', 'Who could read billing_daily?', ['analyst-billing and platform-admin', 'Everyone', 'Only analyst-metering', 'Nobody'], 'Roles.'),
            Z('Cap', 'Rows returned when 500 were requested?', ['5', '500', '20', '0'], 'MAX_ROWS.'),
            Z('Audit', 'Audit entries for the metering analyst\'s tool calls?', ['3', '6', '1', '0'], 'Validation errors not counted.')],
        'assignment': '<p>Design an MCP server for one of your data services: list typed tools with descriptions, how identifiers and values are made safe, the authorization model, caps and pagination, audit fields, and whether it runs over stdio or Streamable HTTP.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tools 2, safety 3, authorization 2, limits and audit 2, deployment 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Typed functions become tools.', 'Schema errors are protocol errors.', 'Business errors are isError results.', 'Identifiers from the catalogue, values as parameters.', 'Authorize per caller per call.', 'Cap, paginate and audit.'],
        'terms': [('inputSchema', 'JSON Schema for arguments.'), ('additionalProperties', 'Reject unknown arguments.'), ('Cursor', 'Opaque pagination token.'), ('Audit log', 'Append-only call record.'), ('stdio', 'Local process transport.')],
        'configs': [('CATALOG_CALLER', 'environment', 'Caller identity for stdio'), ('MAX_ROWS', 'catalog_server.py', 'Result cap'), ('TABLES', 'catalog_server.py', 'Allowlisted identifiers'), ('ROLES', 'catalog_server.py', 'Role to owner mapping')],
        'practices': ['Use the official SDK in production.', 'Read-only credentials.', 'Logs to stderr, never stdout.', 'Evaluation suite with a model.'],
        'talking': ['Arguments are untrusted input.', 'Check the person, not the assistant.', 'Return what a model can read.']},
    'references': [
        {'title': 'MCP specification 2026-07-28: tools', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28/server/tools', 'version': '2026-07-28', 'note': 'Tool definitions, results and security.'},
        {'title': 'MCP specification 2026-07-28: transports', 'url': 'https://modelcontextprotocol.io/specification/2026-07-28/basic/transports', 'version': '2026-07-28', 'note': 'stdio and Streamable HTTP.'},
        {'title': 'MCP Python SDK documentation', 'url': 'https://py.sdk.modelcontextprotocol.io', 'version': 'current', 'note': 'Official Python SDK.'},
        {'title': 'OWASP SQL Injection Prevention Cheat Sheet', 'url': 'https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html', 'version': 'current', 'note': 'Parameters and allowlisted identifiers.'}],
}
