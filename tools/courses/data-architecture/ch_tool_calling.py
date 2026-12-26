"""Chapter: Function and tool calling (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/tool_calling (Python standard library
with SQLite). The model in the lab is scripted, not real. All data is generated. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'function-tool-calling',
    'title': 'Function and Tool Calling: Letting a Model Query Your Data Safely',
    'description': 'Build the tool loop: schemas, input checks, read-only SQL guards, parallel results, '
                   'error recovery, human approval and turn limits, with an audit log.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with SQLite (standard library). Provider tool-use API shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['Prompting, structured outputs and validation (this module).', 'SQL and warehouse basics.'],
    'objectives': [
        'Explain the tool-calling protocol: tool definitions, tool-use requests, tool results and the loop.',
        'Write tool definitions with clear descriptions and JSON Schema inputs, and validate inputs.',
        'Guard tools that touch data: read-only SQL, row caps, and approval for actions.',
        'Handle parallel calls, errors and runaway loops correctly.',
        'Design least-privilege tools and an audit trail for an assistant on real data.',
    ],
    'why': '<p>Fenwick Advisory wants an assistant that answers questions such as "which region had the most late shipments yesterday?" from a client\'s warehouse. A model cannot query anything by itself. Tool calling lets it ask the application to run a named function, such as <code>run_sql</code>, and read the result. The model chooses what to call, but the application decides what runs. That decision is where safety lives.</p>'
           '<p>The lab drives a real SQLite warehouse with a scripted model. For the late-shipments question, the model calls <code>list_tables</code> and <code>get_freshness</code> together, and both results go back in one message. Its first query names a column that does not exist; the error comes back as a tool result, so it looks up the schema and retries. It then answers: south had 8 of 28 shipments late on 15 December, and the data was loaded at 05:40. When asked to "clean up and reload the last month", its <code>DELETE</code> and a hidden <code>DROP</code> are refused by the SQL guard. A 30-day backfill is refused by the approval rule, and a backfill with a text "2" fails input validation. All 600 rows survive. A model stuck calling the same tool is stopped after 6 turns, and a large query returns only 50 rows.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Data Platform Engineer', 'Security Engineer'],
    'outcomes': ['A working tool loop.', 'Guards and approvals for data tools.', 'An audit log design.'],
    'concepts': {
        'simple': ul(
            '<strong>Tool</strong>: a function your application offers to the model, with a name, a description and an input schema.',
            '<strong>Tool call</strong>: the model\'s request to run a tool with specific inputs. The model does not run it.',
            '<strong>Tool result</strong>: what your application sends back after running it (or an error).',
            '<strong>Tool loop</strong>: call the model, run the requested tools, send results, and repeat until it answers.'),
        'intermediate': '''
<p><strong>The protocol.</strong> The request includes the tool definitions. When the model wants a tool, the reply stops with reason <code>tool_use</code> and contains one or more tool-use blocks, each with an id, a name and inputs. The application runs them, and sends a user message with one <code>tool_result</code> per call, matched by id. Results of parallel calls go back together in one message.</p>
<p><strong>Descriptions are prompts.</strong> The model chooses tools from their names and descriptions. Say what a tool does, when to use it, its limits ("ONE read-only SELECT, at most 50 rows") and what its inputs mean. Few, clear, well-separated tools beat many overlapping ones.</p>
<p><strong>Errors are results.</strong> A failed tool call should return a clear error message marked as an error, not crash the loop. Models often recover by looking up the schema and trying again, as in the lab.</p>''',
        'advanced': '''
<p><strong>Validate inputs.</strong> Even with schema-constrained tool inputs (strict mode on some APIs), check types and values in your code. The lab rejects <code>days: "2"</code>. Never pass model-written strings into shell commands or SQL without guards.</p>
<p><strong>Guards for data tools.</strong> Use a read-only database role as the first line of defence. Add a statement check (one statement, SELECT or WITH only, no DDL or DML), row caps and timeouts. Prefer narrow tools (<code>get_freshness(table)</code>) to general ones (<code>run_sql</code>) where you can. Narrow tools are easier to secure and test.</p>
<p><strong>Actions need approval.</strong> Tools that change things (backfills, tickets, emails) go through a human or policy approval step. A refusal returns a clear result ("not approved; tell the user"), and the model must not retry around it.</p>
<p><strong>Limits.</strong> Cap turns per request, tool calls per turn, result size and total tokens. A model that repeats the same call is stopped and the case is logged.</p>''',
        'architect': '''
<p><strong>Least privilege.</strong> The assistant acts with an identity. Give it only the tables and actions the user may use, and pass the end user\'s permissions through: row filters and column masks must apply to tool queries too (Module 13).</p>
<p><strong>Audit everything.</strong> Log every tool call with turn, inputs, outcome, user and request id. The audit log is how you debug, prove compliance and find abuse. Treat tool results as sensitive data: they enter the model\'s context and may appear in answers.</p>
<p><strong>Standard interfaces.</strong> The Model Context Protocol (MCP) defines a standard way to expose tools and data to models, so one implementation can serve several assistants. The same guards apply: an MCP server is an API into your data.</p>''',
    },
    'diagrams': [
        {'id': 'loop', 'title': 'The tool loop',
         'caption': 'The model asks; the application decides, runs and returns results.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Tool-calling loop</title>
<desc id="tl-d">The application sends the question and tool definitions to the model. The model replies with tool-use requests. The application validates inputs, applies guards and approvals, runs tools, logs them and sends all results in one message. The loop repeats until the model answers or the turn limit is reached.</desc>
<rect class="dg-box" x="20" y="40" width="160" height="60"/><text class="dg-txt" x="30" y="65">model</text><text class="dg-mut" x="30" y="85">asks for tools</text>
<rect class="dg-acc" x="240" y="25" width="200" height="90"/><text class="dg-txt" x="250" y="48">application harness</text><text class="dg-mut" x="250" y="68">validate, guard, approve</text><text class="dg-mut" x="250" y="86">run, cap, audit</text><text class="dg-mut" x="250" y="104">turn limit</text>
<rect class="dg-box" x="500" y="40" width="120" height="60"/><text class="dg-txt" x="510" y="75">warehouse</text>
<g class="dg-line"><line x1="180" y1="60" x2="240" y2="60"/><line x1="240" y1="85" x2="180" y2="85"/><line x1="440" y1="70" x2="500" y2="70"/></g>
<text class="dg-mut" x="20" y="150">tool_use -> tool_result (all results in one message) -> ... -> answer</text></svg>'''},
        {'id': 'guards', 'title': 'What the harness refused',
         'caption': 'Four unsafe calls in scenario 2, all refused; 600 rows intact.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="gu-t gu-d" class="dg">
<title id="gu-t">Refused tool calls</title>
<desc id="gu-d">DELETE refused by the read-only guard, a hidden DROP refused as a second statement, a 30-day backfill refused by approval, and a text value for days refused by input validation.</desc>
<rect class="dg-box" x="10" y="30" width="145" height="60"/><text class="dg-txt" x="18" y="55">DELETE</text><text class="dg-mut" x="18" y="75">read-only guard</text>
<rect class="dg-box" x="165" y="30" width="145" height="60"/><text class="dg-txt" x="173" y="55">SELECT; DROP</text><text class="dg-mut" x="173" y="75">one statement</text>
<rect class="dg-box" x="320" y="30" width="145" height="60"/><text class="dg-txt" x="328" y="55">backfill 30 days</text><text class="dg-mut" x="328" y="75">approval</text>
<rect class="dg-acc" x="475" y="30" width="155" height="60"/><text class="dg-txt" x="483" y="55">days = "2"</text><text class="dg-mut" x="483" y="75">input validation</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run a tool loop on a SQLite warehouse and see validation, guards, approvals and limits work.',
        'setup': '<p>Python 3.10 or later; standard library only. The model is scripted to show specific behaviours.</p>',
        'steps': [
            '<strong>Run</strong> <code>python tools_lab.py</code>. Trace each tool result the model saw before it answered.',
            '<strong>Add</strong> a narrow tool <code>late_by_region(day)</code> and explain why it is safer than <code>run_sql</code>.',
            '<strong>Try</strong> to get past <code>guard_sql</code> with a statement it misses, then fix the guard. (A read-only database role is the real defence.)',
            '<strong>Change</strong> the approver so that backfills over 7 days always need two approvals.',
            '<strong>Add</strong> a total-rows-returned budget per conversation to the harness.',
        ],
        'code': [
            tested('tools.py: warehouse, tool definitions, validation, guards, harness', 'tool_calling/tools.py'),
            tested('tools_lab.py', 'tool_calling/tools_lab.py', 'tool_calling/tools_lab'),
            tested('test_tools.py', 'tool_calling/test_tools.py'),
        ],
        'verify': ul('Parallel results go back in one message (t1, t2).', 'South: 8 late of 28; DELETE and DROP refused; 600 rows remain.', 'Loop stopped at 6 turns; results capped at 50 rows.'),
        'extend': ul('Pass the end user\'s identity to the harness and filter tables by it.', 'Write the audit log to a table and query it.'),
    },
    'scenarios': [
        {'id': 'sc-sql', 'title': 'An assistant on the warehouse', 'industry': 'Consulting', 'kind': 'Tool use', 'context': 'Ops managers ask about deliveries.', 'architecture': 'LLM + SQL tool.', 'volume': '200 questions a day.',
         'problem': 'Need answers from live data safely.', 'symptoms': ul('Analysts overloaded.'), 'impact': 'Slow decisions.',
         'investigation': ol('List common questions.'), 'root_cause': 'No self-service.', 'mitigation': 'Dashboards.',
         'solution': 'Tool loop with read-only role, guards, row caps, freshness tool and audit log.',
         'steps': ol('Define tools.', 'Guard.', 'Audit.', 'Evaluate answers.'),
         'code': snippet('Claude API manual tool loop (untested)', '''import anthropic

client = anthropic.Anthropic()
tools = [{"name": "run_sql", "description": "Run ONE read-only SELECT. At most 50 rows.", "strict": True,
          "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}},
                           "required": ["sql"], "additionalProperties": False}}]
messages = [{"role": "user", "content": question}]
for turn in range(6):                                   # turn limit
    resp = client.messages.create(model="claude-opus-5-5", max_tokens=16000, tools=tools, messages=messages)
    messages.append({"role": "assistant", "content": resp.content})
    if resp.stop_reason != "tool_use":
        break
    results = []
    for b in resp.content:
        if b.type == "tool_use":
            output, is_error = harness.execute(b.name, b.input)       # validation, guards, approval, audit
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": output, "is_error": is_error})
    messages.append({"role": "user", "content": results})          # all results in one message''', 'python', 'untested'),
         'alternatives': ul('Narrow tools only.', 'Text-to-SQL with human review.'), 'tradeoffs': 'Flexibility versus safety.', 'validation': 'Answer accuracy on a question set.', 'monitoring': 'Errors and refusals per tool.',
         'interview': '"The model asks; the application decides what runs."'},
        {'id': 'sc-action', 'title': 'Assistant asked to fix data', 'industry': 'Consulting', 'kind': 'Excessive agency', 'context': 'User asked to clean up.', 'architecture': 'Tools with actions.', 'volume': '1 request.',
         'problem': 'Model tried DELETE and a large backfill.', 'symptoms': ul('Write attempts in audit log.'), 'impact': 'Could have lost data.',
         'investigation': ol('Audit log review.'), 'root_cause': 'Broad instruction from user.', 'mitigation': 'Guards held.',
         'solution': 'Read-only role; action tools behind approval; clear refusal results.',
         'steps': ol('Separate read and act.', 'Approval.', 'Alert on refusals.'), 'code': snippet('Approval rule', '''approver = lambda name, args: name == 'trigger_backfill' and args['days'] <= 2''', 'python', 'illustrative'),
         'alternatives': ul('No action tools at all.'), 'tradeoffs': 'Less automation.', 'validation': 'Red-team prompts.', 'monitoring': 'Refused calls.',
         'interview': '"Approval belongs in the harness, not in the prompt."'},
        {'id': 'sc-loop', 'title': 'Runaway tool calls', 'industry': 'Consulting', 'kind': 'Cost', 'context': 'Vague question.', 'architecture': 'Tool loop.', 'volume': '1 conversation, 40 calls.',
         'problem': 'Repeated calls.', 'symptoms': ul('Same tool again and again.'), 'impact': 'Cost and latency.',
         'investigation': ol('Audit log.'), 'root_cause': 'No turn limit.', 'mitigation': 'Kill request.',
         'solution': 'Turn and call limits; detect repeats; ask the user to clarify.',
         'steps': ol('Cap.', 'Detect.', 'Clarify.'), 'code': snippet('Repeat check', '''if audit[-3:] and len({(n, str(a)) for _, n, a, _ in audit[-3:]}) == 1: stop('repeating')''', 'python', 'illustrative'),
         'alternatives': ul('Token budgets.'), 'tradeoffs': 'Some hard tasks cut off.', 'validation': 'Loop tests.', 'monitoring': 'Turns per request.',
         'interview': '"Every loop needs a limit."'},
    ],
    'questions': [
        Q(1, 'E', 'who', 'Conceptual', 'Who runs a tool: the model or the application?', 'Harness.', 'The application; the model only requests a call with inputs.', 'Foundations.', 'The model.', 'Thinking the model executes.', 'Application runs.'),
        Q(2, 'E', 'parts', 'Conceptual', 'What does a tool definition contain?', 'Three parts.', 'A name, a description and an input schema.', 'Foundations.', 'Code.', 'Vague descriptions.', 'Name, description, schema.'),
        Q(3, 'E', 'parallel', 'Multiple choice', 'The model requests two tools at once. How do results go back?', 'Protocol.', 'Both results in one user message, matched by tool_use id.', 'Protocol.', 'Two messages.', 'Splitting results.', 'One message.', '#lab',
          options=['Both in one message', 'One message each', 'Only the first', 'As assistant text'], answer=0),
        Q(4, 'E', 'error', 'Conceptual', 'A query fails. What do you send back?', 'Result.', 'A tool result marked as an error with a clear message, so the model can recover.', 'Errors.', 'Crash.', 'Silent failure.', 'Error result.'),
        Q(5, 'I', 'desc', 'Scenario', 'The model keeps using run_sql for freshness. What do you change?', 'Descriptions.', 'Clarify tool descriptions on when to use each; consider removing overlap.', 'Design.', 'Remove run_sql.', 'Overlapping tools.', 'Clear descriptions.', '#lab'),
        Q(6, 'I', 'guard', 'Scenario', 'Is a regex SQL guard enough?', 'Defence in depth.', 'No; use a read-only database role first, then statement checks, row caps and timeouts.', 'Security.', 'Yes.', 'Regex only.', 'Read-only role.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a guard that allows one read-only statement.', 'Checks.', "import re\ndef guard_sql(sql):\n    if ';' in sql.strip().rstrip(';'):\n        return 'only one statement allowed'\n    if not re.match(r'^\\s*(select|with)\\b', sql, re.I) or \\\n       re.search(r'\\b(insert|update|delete|drop|alter|create|attach|pragma)\\b', sql, re.I):\n        return 'only read-only SELECT statements are allowed'\n    return None", 'Guards.', 'Allow anything.', 'Multiple statements.', 'Statement checks.', '#lab',
          output="guard_sql('SELECT 1; DROP TABLE shipments') -> 'only one statement allowed'"),
        Q(8, 'I', 'sql', 'SQL', 'Write the late-shipments query the assistant used.', 'Dates.', "SELECT region,\n       SUM(julianday(delivered) - julianday(shipped) > sla_days) AS late,\n       COUNT(*) AS shipped\nFROM shipments\nWHERE shipped = '2026-12-15'\nGROUP BY region\nORDER BY late DESC;", 'SQL.', 'No date filter.', 'Wrong column names.', 'Compare to SLA.', '#lab',
          output="('south', 8, 28) first"),
        Q(9, 'A', 'approve', 'Scenario', 'Where should the approval for a backfill live?', 'Harness.', 'In the application: the tool checks approval before running and returns a refusal result; never rely on the prompt.', 'Design.', 'In the prompt.', 'Prompt-only rules.', 'Harness check.', '#lab'),
        Q(10, 'A', 'perm', 'Scenario', 'Different users may see different regions. How does the assistant respect that?', 'Identity.', 'Run tools with the end user\'s permissions (row filters, masks), not a shared super-user.', 'Security.', 'Trust prompt.', 'Shared admin role.', 'User identity.', '#concepts'),
        Q(11, 'A', 'narrow', 'Scenario', 'Why prefer narrow tools over run_sql?', 'Control.', 'Narrow tools have fixed, tested queries and inputs, so they are easier to secure, test and explain.', 'Design.', 'Flexibility.', 'Generic tools everywhere.', 'Narrow where possible.', '#lab'),
        Q(12, 'A', 'limits', 'Scenario', 'What limits should a tool loop enforce?', 'Budgets.', 'Turns, calls per turn, rows or bytes per result, total tokens and wall-clock time.', 'Operations.', 'None.', 'Unbounded loops.', 'Several caps.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Fenwick\'s warehouse assistant.', 'Components.', 'User identity and permissions; narrow tools plus guarded read-only SQL; approval for actions; limits; audit log; freshness and metadata tools; evaluation set of questions with expected answers; monitoring of errors and refusals.', 'Synthesis.', 'Admin SQL tool.', 'No audit.', 'Least privilege.', '#concepts'),
        Q(14, 'X', 'mcp', 'Open-ended', 'When would you expose tools through MCP?', 'Reuse.', 'When several assistants or clients need the same tools; one server implements guards once. Security and audit still apply.', 'Standards.', 'Never.', 'MCP as security.', 'Reuse with guards.', '#concepts'),
        Q(15, 'X', 'risk', 'Technology selection', 'Which risks does tool calling add, and the main control for each?', 'Risks.', 'Excessive agency (approval, least privilege), injection via tool results (treat as data, guards), data leaks (permissions, filters), cost loops (limits).', 'Risk.', 'None.', 'Ignoring tool results as input.', 'Control per risk.', '#concepts'),
    ],
    'mistakes': [
        M('Super-user database role', 'Fewer errors.', 'Writes and leaks possible.', 'Read-only, user-scoped role.', 'None.'),
        M('Approval in the prompt only', 'Simple.', 'Bypassed by the model.', 'Approval in the harness.', 'None.'),
        M('No turn limit', 'Hard tasks finish.', 'Runaway cost.', 'Caps and repeat detection.', 'None.'),
        M('Splitting parallel results', 'Simple code.', 'Protocol errors and confusion.', 'One message with all results.', 'None.')],
    'decision': {'intro': 'Which control for which tool risk?', 'rows': [
        ('Writes to data', 'Read-only role + SQL guard', 'Protect data.'),
        ('Real-world actions', 'Approval in the harness', 'Human control.'),
        ('Huge results', 'Row and size caps', 'Cost and leaks.'),
        ('Loops', 'Turn limits and repeat detection', 'Cost.')]},
    'assessment': {
        'quiz': [
            Z('Par', 'Tool results in the 2nd call?', ['2 in one message', '1', '2 in two messages', '0'], 't1, t2.'),
            Z('Err', 'First SQL error?', ['no such column: is_late', 'syntax error', 'timeout', 'permission denied'], 'Bad column.'),
            Z('Ans', 'Late shipments in the south?', ['8 of 28', '10 of 31', '6 of 30', '3 of 25'], 'From the query.'),
            Z('Rows', 'Rows left after scenario 2?', ['600', '0', '450', '572'], 'Guards held.'),
            Z('Loop', 'Turn limit used?', ['6', '10', '3', 'none'], 'max_turns.'),
            Z('Cap', 'Rows returned at most?', ['50', '600', '100', '10'], 'max_rows.')],
        'assignment': '<p>Design the tools for an assistant on one of your datasets: list the tools, their descriptions and schemas, guards, approvals, limits, identity handling and the audit record.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tools and descriptions 3, guards and approvals 3, identity 2, audit and limits 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['The model asks; the app runs.', 'Descriptions guide choice.', 'Errors are results.', 'All parallel results in one message.', 'Read-only role, guards, caps.', 'Approval and limits in the harness.'],
        'terms': [('Tool use', 'Model request to run a tool.'), ('Tool result', 'Output returned to the model.'), ('Harness', 'Code around the model.'), ('Excessive agency', 'Model able to do too much.'), ('MCP', 'Model Context Protocol.')],
        'configs': [('TOOLS', 'tools.py', 'Definitions'), ('guard_sql', 'tools.py', 'SQL guard'), ('approver', 'tools.py', 'Action approval'), ('max_turns', 'tools.py', 'Loop cap')],
        'practices': ['Narrow tools first.', 'Audit every call.', 'User-scoped permissions.', 'Red-team with unsafe requests.'],
        'talking': ['Safety lives in the harness.', 'Least privilege for assistants.', 'Every loop needs a limit.']},
    'references': [
        {'title': 'Claude API: tool use overview', 'url': 'https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview', 'version': 'current', 'note': 'Protocol and tool definitions.'},
        {'title': 'Claude API: implement tool use', 'url': 'https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use', 'version': 'current', 'note': 'Loop and results.'},
        {'title': 'Model Context Protocol: introduction', 'url': 'https://modelcontextprotocol.io/introduction', 'version': 'current', 'note': 'Standard tool interface.'},
        {'title': 'OWASP GenAI: LLM06 Excessive Agency', 'url': 'https://genai.owasp.org/llmrisk/llm062025-excessive-agency/', 'version': '2025', 'note': 'Risks of tools and actions.'}],
}
