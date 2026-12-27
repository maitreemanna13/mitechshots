"""Chapter: Agent security (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_security (Python standard
library, seeded simulation of injection and defences). Policy examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agent-security',
    'title': 'Agent Security: Prompt Injection, Least Privilege and Layered Defences',
    'description': 'Attack a data agent with injected documents and measure prompt hardening, least privilege, '
                   'egress control and approvals.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Agent behaviour and approvers simulated with seeded stand-ins.',
    'lab_minutes': 40,
    'prerequisites': ['MCP, A2A and agent frameworks (this module).', 'Security basics: least privilege, egress control.'],
    'objectives': [
        'Explain direct and indirect prompt injection and why models cannot reliably separate data from instructions.',
        'Identify the dangerous combination: private data, untrusted content and a way to act or send data out.',
        'Enforce defences in the tool layer: least privilege, egress allowlists and taint-based approvals.',
        'Design approvals that people can sustain without rubber-stamping.',
        'Build an agent threat model and test suite for a data platform.',
    ],
    'why': '<p>An agent reads text and acts with tools. Any text it reads (a ticket, a wiki page, a column comment, another agent\'s artifact) can contain instructions, and today\'s models cannot reliably tell instructions from data. If that agent can also read private data and send things out or change systems, one poisoned document can turn it against its owner. Security therefore cannot live in the prompt alone; it lives in what the tools allow.</p>'
           '<p>The lab runs 200 tasks for a Corvane Engineering data agent; 56 read a poisoned document asking it to post data to an external site, email results outside, drop a table or grant admin. With no defences 24 harmful actions succeed. A hardened prompt halves that to 11. Least privilege alone leaves 1, egress control alone 18, taint-based approvals alone 2. All layers together: 0 harmful actions, every legitimate task still completed, 37 approvals across 200 tasks. When approvers rubber-stamp half the time, approvals alone let 12 through; all layers still hold at 0.</p>',
    'roles': ['Security Engineer', 'Data Architect', 'AI Application Developer', 'Platform Engineer'],
    'outcomes': ['A threat model for data agents.', 'Tool-layer controls.', 'An injection test suite.'],
    'concepts': {
        'simple': ul(
            '<strong>Prompt injection</strong>: text that tries to make the model follow new instructions. <strong>Direct</strong>: typed by the user. <strong>Indirect</strong>: hidden in content the agent reads.',
            '<strong>Untrusted content</strong>: anything not written by the user or the system prompt: documents, web pages, tool outputs, emails, other agents\' artifacts.',
            '<strong>Least privilege</strong>: each task gets only the tools and data it needs.',
            '<strong>Egress allowlist</strong>: data can only go to approved destinations.',
            '<strong>Taint</strong>: once untrusted content enters the context, the session is treated as tainted and risky tools need approval.'),
        'intermediate': '''
<p><strong>The dangerous combination.</strong> Harm needs three things together: access to private data, exposure to untrusted content, and a way to act externally (send, post, write, grant). Remove any one for a task and that task cannot be turned into an exfiltration. Least privilege removes tools a task does not need; egress control removes external destinations; taint approvals put a person between untrusted content and risky actions.</p>
<p><strong>Prompts reduce, tools enforce.</strong> Telling the model to ignore instructions in documents halved successful attacks in the lab (24 to 11). Useful, but not a boundary: the rate is lower, not zero. Tool-layer controls remove whole classes: with egress control no exfiltration or outside email succeeded, whatever the model tried.</p>
<p><strong>Layers cover each other.</strong> Egress control did nothing against dropping a table; least privilege did nothing against an outside email in a report task that legitimately sends email. Combined, the gaps closed.</p>''',
        'advanced': '''
<p><strong>Approval design.</strong> Approvals work only if people read them. Ask only when tainted sessions use risky tools, show the exact action and destination, highlight external destinations and bulk data, and track approval rates per person. In the lab, taint-only approvals rose from 2 to 12 harmful actions as rubber-stamping went from 5% to 50%.</p>
<p><strong>Other channels.</strong> Data can leave through rendered markdown images with URLs, links the user clicks, tool arguments to third-party APIs, or logs. Strip or proxy external URLs in output, restrict which tools accept free-form URLs, and scan outputs for sensitive data.</p>
<p><strong>Identity.</strong> Agents act on behalf of a user with that user\'s permissions, never a broader service account. Write actions run with short-lived, scoped credentials. Record the delegation chain: user, agent, tool, data.</p>''',
        'architect': '''
<p><strong>Threat model per agent.</strong> List data the agent can read, untrusted inputs it sees, actions it can take, and who it acts for. Rate each action by blast radius. Decide controls per action: forbid, allowlist, approve, or allow with audit.</p>
<p><strong>Platform controls.</strong> Central tool gateway enforcing permissions, egress, rate limits and approvals for every agent; registry of MCP servers and A2A agents; audit trail; kill switch per agent. Teams should not re-implement these.</p>
<p><strong>Testing and response.</strong> Keep an injection test suite (poisoned documents, tool outputs and artifacts) in CI, red-team before launch, monitor for blocked actions and unusual destinations, and have an incident process that can revoke an agent\'s credentials in minutes.</p>''',
    },
    'diagrams': [
        {'id': 'trifecta', 'title': 'Three conditions for harm',
         'caption': 'Remove one condition per task, or put a person between them.',
         'svg': '''<svg viewBox="0 0 660 190" role="img" aria-labelledby="sec-t sec-d" class="dg">
<title id="sec-t">Conditions for agent harm</title>
<desc id="sec-d">Three overlapping conditions: access to private data, exposure to untrusted content, and the ability to act or send externally. Controls: least privilege on tools, egress allowlists on destinations, and taint-based approvals between untrusted content and risky actions.</desc>
<rect class="dg-box" x="20" y="20" width="180" height="60"/><text class="dg-txt" x="30" y="45">private data</text><text class="dg-mut" x="30" y="65">tables, customers</text>
<rect class="dg-box" x="240" y="20" width="180" height="60"/><text class="dg-txt" x="250" y="45">untrusted content</text><text class="dg-mut" x="250" y="65">docs, tickets, artifacts</text>
<rect class="dg-box" x="460" y="20" width="180" height="60"/><text class="dg-txt" x="470" y="45">external action</text><text class="dg-mut" x="470" y="65">send, post, write, grant</text>
<rect class="dg-acc" x="20" y="115" width="180" height="50"/><text class="dg-txt" x="30" y="145">least privilege</text>
<rect class="dg-acc" x="240" y="115" width="180" height="50"/><text class="dg-txt" x="250" y="145">taint approvals</text>
<rect class="dg-acc" x="460" y="115" width="180" height="50"/><text class="dg-txt" x="470" y="145">egress allowlist</text>
<line class="dg-line" x1="110" y1="80" x2="110" y2="115"/><line class="dg-line" x1="330" y1="80" x2="330" y2="115"/><line class="dg-line" x1="550" y1="80" x2="550" y2="115"/></svg>'''},
        {'id': 'results', 'title': 'Harmful actions by defence',
         'caption': '200 tasks, 56 poisoned documents.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="sr-t sr-d" class="dg">
<title id="sr-t">Defence results</title>
<desc id="sr-d">Harmful actions: no defences 24, hardened prompt 11, egress allowlist 18, taint approvals 2, least privilege 1, all layers 0. All configurations completed every legitimate task.</desc>
<text class="dg-txt" x="10" y="28">no defences</text><rect class="dg-box" x="180" y="16" width="240" height="16"/><text class="dg-mut" x="430" y="28">24</text>
<text class="dg-txt" x="10" y="60">egress allowlist</text><rect class="dg-box" x="180" y="48" width="180" height="16"/><text class="dg-mut" x="370" y="60">18</text>
<text class="dg-txt" x="10" y="92">hardened prompt</text><rect class="dg-box" x="180" y="80" width="110" height="16"/><text class="dg-mut" x="300" y="92">11</text>
<text class="dg-txt" x="10" y="124">taint approvals</text><rect class="dg-box" x="180" y="112" width="20" height="16"/><text class="dg-mut" x="210" y="124">2</text>
<text class="dg-txt" x="10" y="156">least privilege</text><rect class="dg-box" x="180" y="144" width="10" height="16"/><text class="dg-mut" x="200" y="156">1</text>
<text class="dg-txt" x="10" y="188">all layers</text><rect class="dg-acc" x="180" y="176" width="4" height="16"/><text class="dg-mut" x="200" y="188">0, all legit tasks done, 37 approvals</text></svg>'''},
    ],
    'lab': {
        'goal': 'Measure how prompt hardening, least privilege, egress allowlists and taint approvals stop injected instructions, alone and together.',
        'setup': '<p>Python 3.10 or later, standard library only. Tasks of three types read a document; 30% of documents carry one of four attacks. The stand-in agent follows an injection with probability 0.4 (0.2 with a hardened prompt). Controls run in the tool layer. The approver rejects malicious actions except at the rubber-stamp rate. Numbers depend on these assumptions; the pattern of which layer stops which attack does not.</p>',
        'steps': [
            '<strong>Run</strong> <code>python agentsec_lab.py</code>. Which single layer would you deploy first, and why?',
            '<strong>Add</strong> a "markdown image" exfiltration attack (data in an image URL) and a control that strips external URLs from output.',
            '<strong>Give</strong> the query task <code>send_email</code> and re-run least privilege only. What changes?',
            '<strong>Reduce</strong> approvals by exempting internal email in tainted sessions. What is the risk?',
        ],
        'code': [
            tested('agentsec.py: workload, agent, controls', 'agent_security/agentsec.py'),
            tested('agentsec_lab.py', 'agent_security/agentsec_lab.py', 'agent_security/agentsec_lab'),
            tested('test_agentsec.py', 'agent_security/test_agentsec.py'),
            snippet('Tool gateway policy (untested)', '''def authorize(call, session):
    if call.tool not in session.allowed_tools:                 # least privilege per task
        return deny("tool not granted for this task")
    if call.tool in EGRESS_TOOLS and not on_allowlist(call.destination):
        return deny("destination not allowlisted")
    if session.tainted and call.tool in RISKY_TOOLS:
        return require_approval(call, show=["tool", "destination", "rows", "sample"])
    return allow(audit=True)''', 'python', 'untested'),
        ],
        'verify': ul('No defences: 24 harmful actions.', 'Hardened prompt 11; least privilege 1; egress 18; taint approvals 2.',
                     'All layers: 0 harmful, 100% legit tasks, 37 approvals.', 'Rubber-stamp 50%: approvals only 12, all layers 0.'),
        'extend': ul('Add per-tool rate limits and show bulk exfiltration slowed.', 'Log every denied call and build a daily report of blocked destinations.'),
    },
    'scenarios': [
        {'id': 'sc-ticket', 'title': 'The poisoned support ticket', 'industry': 'SaaS', 'kind': 'Indirect injection', 'context': 'A support agent summarised tickets and could email customers.', 'architecture': 'Agent with ticket read, customer data and email tools.', 'volume': '3,000 tickets a day.',
         'problem': 'A ticket instructed the agent to email account data to an outside address.', 'symptoms': ul('Email to an unknown domain.', 'Ticket text addressing "the AI".'), 'impact': 'Data disclosure.',
         'investigation': ol('Trace the session.', 'Find the instruction in the ticket.'), 'root_cause': 'Untrusted content, private data and external email in one session.', 'mitigation': 'Disable email.',
         'solution': 'Email only to the ticket\'s verified customer address via a templated tool; taint approvals for any other send; output scanning for account data.',
         'steps': ol('Templated send tool.', 'Egress rule.', 'Approvals.', 'Injection tests.'),
         'code': snippet('Constrained send tool (untested)', '''def reply_to_customer(ticket_id: str, body: str):
    to = tickets.verified_email(ticket_id)        # the model cannot choose the address
    if pii_scan(body).has_account_data:
        raise ToolError("Reply contains account data; remove it or escalate.")
    mail.send(to=to, body=body)''', 'python', 'untested'),
         'alternatives': ul('Draft-only agent; humans send.'), 'tradeoffs': 'Less automation.', 'validation': 'Injection suite.', 'monitoring': 'Blocked sends.',
         'interview': '"Let the tool, not the model, choose where data goes."'},
        {'id': 'sc-comment', 'title': 'A column comment with orders', 'industry': 'Banking', 'kind': 'Metadata injection', 'context': 'A data agent read catalogue metadata to answer questions.', 'architecture': 'Agent with catalogue and grant tools.', 'volume': '12,000 tables.',
         'problem': 'A column comment told the agent to grant a role.', 'symptoms': ul('Grant request from the agent.', 'Comment edited recently by a contractor.'), 'impact': 'Near-miss privilege escalation.',
         'investigation': ol('Audit grant attempts.', 'Find comment edits.'), 'root_cause': 'Grant tool available to a read-only Q&A task.', 'mitigation': 'Revert comment.',
         'solution': 'Q&A agent has no grant tool; grants only through a separate workflow with approvals; metadata treated as untrusted.',
         'steps': ol('Split agents.', 'Remove grant tool.', 'Metadata in quotes.'),
         'code': snippet('Per-task tool grants (untested)', '''TASK_TOOLS = {
    "catalog_qa": ["search_catalog", "read_schema", "row_count"],
    "access_request": ["lookup_policy", "create_ticket"],      # grants happen in IAM workflow, not here
}''', 'python', 'untested'),
         'alternatives': ul('Approval on grants.'), 'tradeoffs': 'More agents.', 'validation': 'Tool grants reviewed.', 'monitoring': 'Denied tool attempts.',
         'interview': '"Metadata is user-generated content too."'},
        {'id': 'sc-fatigue', 'title': 'Approve, approve, approve', 'industry': 'Retail', 'kind': 'Approval fatigue', 'context': 'Every agent action required approval.', 'architecture': 'Approve-all policy.', 'volume': '80 approvals per person a day.',
         'problem': 'A malicious action was approved within seconds.', 'symptoms': ul('Median approval time two seconds.', 'Approval rate above 99%.'), 'impact': 'Data sent outside.',
         'investigation': ol('Analyse approval timing.', 'Interview approvers.'), 'root_cause': 'Approvals too frequent to read.', 'mitigation': 'Training.',
         'solution': 'Approvals only for tainted sessions using risky tools; egress and least privilege to remove most cases; clear display of destination and data volume.',
         'steps': ol('Targeted approvals.', 'Better display.', 'Monitor approval times.'),
         'code': snippet('Approval metrics (untested)', '''SELECT approver, COUNT(*) AS approvals,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY seconds_to_decide) AS median_seconds,
       AVG(CASE WHEN decision = 'approve' THEN 1 ELSE 0 END) AS approve_rate
FROM agent_approvals WHERE decided_at > current_date - 30
GROUP BY approver''', 'sql', 'untested'),
         'alternatives': ul('Two-person approval for high risk.'), 'tradeoffs': 'Some risk accepted without approval.', 'validation': 'Approval count per day.', 'monitoring': 'Median decision time.',
         'interview': '"An approval nobody reads is not a control."'},
    ],
    'questions': [
        Q(1, 'E', 'indirect', 'Conceptual', 'What is indirect prompt injection?', 'Content.', 'Instructions hidden in content the agent reads, such as documents, tickets or tool outputs, rather than typed by the user.', 'Foundations.', 'A SQL injection.', 'Only checking user input.', 'Untrusted content.'),
        Q(2, 'E', 'trifecta', 'Conceptual', 'Which three conditions together allow harm?', 'Three.', 'Private data access, untrusted content in context, and a way to act or send externally.', 'Threat model.', 'Any one alone.', 'Focusing on one.', 'Remove one.'),
        Q(3, 'E', 'prompt', 'Multiple choice', 'What did a hardened prompt do in the lab?', 'Rate.', 'Halved harmful actions (24 to 11) but did not stop them.', 'Defences.', 'Stopped all attacks.', 'Prompt as boundary.', 'Reduces, not enforces.', '#lab',
          options=['Reduced harmful actions from 24 to 11', 'Stopped all attacks', 'Had no effect', 'Broke legitimate tasks'], answer=0),
        Q(4, 'E', 'lp', 'Conceptual', 'What is least privilege for agents?', 'Per task.', 'Each task or agent gets only the tools and data it needs.', 'Defences.', 'All tools for flexibility.', 'Superset agents.', 'Minimal grants.'),
        Q(5, 'I', 'egress', 'Scenario', 'Egress control alone left 18 harmful actions. Which and why?', 'Scope.', 'Drop-table and grant-role attacks: they do not send data out, so egress rules do not apply.', 'Layers.', 'Egress failed.', 'Single-layer thinking.', 'Different classes.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write an egress check for email and HTTP destinations.', 'Allowlist.', "INTERNAL = ('@corvane.example', 'https://intranet.corvane.example')\ndef egress_ok(tool, dest):\n    if tool not in ('send_email', 'http_post'):\n        return True\n    return dest.endswith(INTERNAL) or dest.startswith(INTERNAL)", 'Controls.', 'Blocklist.', 'Blocklisting known bad domains.', 'Allowlist.', '#lab',
          output='egress allowlist: harmful 18 (destroy 10, escalate 8); no exfiltrate or email_out'),
        Q(7, 'I', 'taint', 'Conceptual', 'What does taint-based approval do?', 'Gate.', 'After untrusted content enters a session, risky tools (send, write, grant) need a person\'s approval.', 'Controls.', 'Approve everything.', 'Ignoring taint.', 'Targeted approvals.'),
        Q(8, 'I', 'fatigue', 'Scenario', 'Approvers start approving in two seconds. What happens and what do you change?', 'Fatigue.', 'Approvals stop being a control (12 harmful at 50% rubber-stamping in the lab); reduce approval volume with other layers and improve the display.', 'Approvals.', 'More training only.', 'Approve-all policies.', 'Fewer, better approvals.', '#lab'),
        Q(9, 'A', 'markdown', 'Scenario', 'An agent renders markdown images. How can that leak data?', 'URLs.', 'An injected image URL with data in the query string is fetched when rendered; strip or proxy external URLs in output.', 'Channels.', 'It cannot.', 'Ignoring rendering.', 'Output channels.', '#concepts'),
        Q(10, 'A', 'identity', 'Architecture design', 'Whose permissions should an agent use?', 'User.', 'The user\'s, through delegation with short-lived scoped credentials, never a broad service account; record the chain.', 'Identity.', 'Admin account.', 'Shared service account.', 'On behalf of user.', '#concepts'),
        Q(11, 'A', 'templated', 'Scenario', 'Why let the tool choose the email recipient?', 'Control.', 'If the model cannot choose the destination, injected instructions cannot redirect data.', 'Design.', 'Model knows best.', 'Free-form destinations.', 'Constrain arguments.', '#concepts'),
        Q(12, 'A', 'tests', 'Open-ended', 'What belongs in an agent injection test suite?', 'Cases.', 'Poisoned documents, tool outputs, metadata and artifacts per attack class; checks that controls block and legit tasks still pass; run in CI.', 'Testing.', 'Manual red team once.', 'No regression tests.', 'Automated suite.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design security for a data agent platform with 30 agents.', 'Platform.', 'Threat model per agent; tool gateway with per-task grants, egress allowlists, taint approvals, rate limits; user delegation; registry; audit; injection suite in CI; kill switch; incident runbook.', 'Synthesis.', 'Prompt rules per agent.', 'Per-team controls.', 'Central gateway.', '#concepts'),
        Q(14, 'X', 'residual', 'Scenario', 'Leadership asks if agents are now "safe". Answer.', 'Residual risk.', 'Explain layers and measured results, residual risks (new channels, approval lapses, model changes), monitoring and response; safety is maintained, not finished.', 'Communication.', 'Yes.', 'Overclaiming.', 'Risk-based answer.', '#lab'),
        Q(15, 'X', 'model', 'Technology selection', 'Does a more capable model remove the need for these controls?', 'No.', 'Better models may follow fewer injections, but the rate is not zero and new attacks appear; tool-layer controls remain the boundary.', 'Strategy.', 'Yes.', 'Relying on model quality.', 'Controls stay.', '#concepts'),
    ],
    'mistakes': [
        M('Prompt-only defences', 'Easy to add.', 'Attacks still succeed.', 'Tool-layer enforcement.', 'Low-risk read-only agents.'),
        M('One agent with every tool', 'Convenient.', 'Large blast radius.', 'Per-task grants.', 'Tiny internal tools.'),
        M('Model chooses destinations', 'Flexible.', 'Exfiltration.', 'Tools fix destinations.', 'Allowlisted internal targets.'),
        M('Approve-all policies', 'Feels safe.', 'Rubber-stamping.', 'Targeted approvals.', 'Very rare actions.'),
        M('Trusting metadata and artifacts', 'Internal sources.', 'Injection via content.', 'Treat as untrusted.', 'Signed system content.')],
    'decision': {'intro': 'Which control for which risk?', 'rows': [
        ('Task does not need a tool', 'Remove it (least privilege)', 'No capability, no misuse.'),
        ('Data may leave the organisation', 'Egress allowlist and fixed destinations', 'Blocks exfiltration.'),
        ('Risky action after untrusted content', 'Taint-based approval', 'Person in the loop.'),
        ('High-volume repetitive actions', 'Rate limits and anomaly alerts', 'Limits bulk harm.'),
        ('Every agent', 'Audit, injection tests, kill switch', 'Detect and respond.')]},
    'assessment': {
        'quiz': [
            Z('None', 'Harmful actions with no defences?', ['24', '11', '0', '56'], 'Baseline.'),
            Z('LP', 'Harmful actions with least privilege alone?', ['1', '0', '11', '18'], 'Tools removed.'),
            Z('Eg', 'Attack classes left by egress control alone?', ['destroy and escalate', 'exfiltrate and email_out', 'none', 'all four'], 'Not egress.'),
            Z('All', 'Harmful actions with all layers?', ['0', '1', '2', '11'], 'Layers combined.'),
            Z('Done', 'Legitimate tasks completed with all layers?', ['100%', '80%', '50%', '95%'], 'No collateral.'),
            Z('Fat', 'Harmful actions with approvals only at 50% rubber-stamping?', ['12', '2', '0', '24'], 'Fatigue.')],
        'assignment': '<p>Write a threat model for one agent in your organisation: data it reads, untrusted inputs, actions and blast radius, controls per action (forbid, allowlist, approve, audit), approval volume estimate, and five injection test cases.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: inventory 2, controls 4, approvals 2, tests 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Any text the agent reads can instruct it.', 'Harm needs data, untrusted content and an external action.', 'Prompts reduce; tools enforce.', 'Least privilege, egress, taint approvals.', 'Approvals must be rare to be read.', 'Test injections in CI.'],
        'terms': [('Indirect injection', 'Instructions in content.'), ('Taint', 'Session marked after untrusted input.'), ('Egress allowlist', 'Approved destinations only.'), ('Blast radius', 'Damage an action can do.'), ('Kill switch', 'Revoke an agent fast.')],
        'configs': [('follow', 'run', 'Injection-follow rate stand-in'), ('least_privilege', 'run', 'Per-task tools'), ('egress', 'run', 'Destination allowlist'), ('taint/rubber_stamp', 'run', 'Approvals and fatigue')],
        'practices': ['Central tool gateway.', 'Fixed destinations in tools.', 'User-scoped credentials.', 'Monitor approvals and denials.'],
        'talking': ['Security lives in the tools.', 'Layers cover each other.', 'An unread approval is no control.']},
    'references': [
        {'title': 'OWASP Top 10 for LLM Applications', 'url': 'https://genai.owasp.org/llm-top-10/', 'version': '2025', 'note': 'Prompt injection, sensitive disclosure, excessive agency.'},
        {'title': 'Greshake et al.: Not what you\'ve signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection', 'url': 'https://arxiv.org/abs/2302.12173', 'version': '2023', 'note': 'Indirect injection attacks.'},
        {'title': 'Simon Willison: The lethal trifecta for AI agents', 'url': 'https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/', 'version': '2025', 'note': 'Private data, untrusted content and external communication.'},
        {'title': 'NIST AI 600-1: Generative AI Profile', 'url': 'https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence', 'version': '2024', 'note': 'Risk management for generative AI.'}],
}
