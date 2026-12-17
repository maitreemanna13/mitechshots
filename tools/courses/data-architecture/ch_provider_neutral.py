"""Chapter: Provider-neutral LLM architecture (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/llm_gateway (Python standard library).
The three providers in the lab are fakes with different wire formats. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'provider-neutral-architecture',
    'title': 'Provider-Neutral LLM Architecture: Gateways, Adapters and Contracts',
    'description': 'Keep application code independent of any one model provider with a neutral contract, adapters, '
                   'policy routing, failover, metering and conformance tests.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). A Claude adapter for the neutral contract shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['Function and tool calling (this module).', 'Model selection and routing (this module).', 'Responsible and secure AI (this module).'],
    'objectives': [
        'Define a neutral request and response contract for chat, tools and usage.',
        'Write adapters that translate the contract to different provider wire formats.',
        'Route by data policy and capability, and fail over without breaking policy.',
        'Prove portability with conformance tests run against every adapter.',
        'Decide where provider-specific features are worth the lock-in.',
    ],
    'why': '<p>Fenwick Advisory uses an EU-region API provider for most work, a second provider as a backup, and a self-hosted open model for confidential client material. Each speaks a different wire format: one returns typed content blocks with tool input as an object, another returns choices with tool arguments as a JSON string, the self-hosted one takes a plain prompt and has no tool calling. Without a common layer, every application would hard-code one of them.</p>'
           '<p>The lab puts a gateway between applications and providers. Conformance tests pass on all three adapters (tool calling is "not applicable" on the self-hosted model). Requests route by data class and capability: a confidential request with tools can only go to provider A. When provider A fails, internal requests move to provider B, confidential chat moves to the self-hosted model, and the confidential tool request is refused rather than sent somewhere the policy forbids. Changing the default provider is a configuration change.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'AI Application Developer', 'Enterprise Architect'],
    'outcomes': ['A neutral LLM contract.', 'An adapter and gateway design.', 'A lock-in review method.'],
    'concepts': {
        'simple': ul(
            '<strong>Wire format</strong>: the exact JSON a provider expects and returns.',
            '<strong>Adapter</strong>: code that translates between your neutral format and one provider\'s wire format.',
            '<strong>Gateway</strong>: one service all applications call; it routes, fails over, meters and logs.',
            '<strong>Conformance test</strong>: the same checks run against every adapter to prove they behave alike.'),
        'intermediate': '''
<p><strong>The neutral contract.</strong> Define what your applications need, not what one provider offers: messages, system instructions, tool definitions, tool calls with parsed arguments, a small set of stop reasons, and usage. Keep it small. Everything else is an optional capability that applications must ask for explicitly.</p>
<p><strong>Adapters.</strong> Each adapter maps the contract both ways and normalises differences: tool arguments as objects or strings, system prompts as a field or a message, stop reasons with different names, usage fields with different names. This is the ports-and-adapters (hexagonal) pattern applied to models.</p>
<p><strong>Prompts per provider.</strong> The same words do not work equally well on every model. Keep a prompt registry with one logical prompt and tested variants per provider family, versioned and evaluated (chapter 8).</p>''',
        'advanced': '''
<p><strong>Policy before cost.</strong> The gateway first filters providers by data rules (chapter 10, Module 13): which data classes may go to which provider and region. Then by capability (tools, context size, structured outputs). Then it orders by preference, cost or quality (chapter 6). Failover follows the same filters, so an outage never sends confidential data to an unapproved provider.</p>
<p><strong>Operations.</strong> Central retries and backoff, timeouts, rate limits, usage metering per team from each provider\'s usage fields, budget enforcement (chapter 9) and structured logs of which provider served each request. Applications get these for free.</p>
<p><strong>Tools portability.</strong> Define tools once in the neutral format and translate per provider. Protocols such as the Model Context Protocol (MCP) standardise how tools and data sources are offered to models, which further reduces coupling (Module 18).</p>''',
        'architect': '''
<p><strong>Lock-in is a choice, not an accident.</strong> Provider-specific features (prompt caching, hosted file stores, agent runtimes, special tools) can be worth using. Use them behind the gateway, record them in a lock-in register, and plan a degraded path. Avoid designs where switching providers means rewriting applications.</p>
<p><strong>Do not over-abstract.</strong> A lowest-common-denominator layer that hides every useful feature makes all providers equally weak. Keep the core contract small and let capabilities pass through explicitly when an application needs them.</p>
<p><strong>Build or buy.</strong> Open-source and commercial gateways exist. Whichever you choose, keep the neutral contract, the policy rules and the conformance tests as your own assets, so the gateway itself can be replaced.</p>''',
    },
    'diagrams': [
        {'id': 'gateway', 'title': 'Gateway and adapters',
         'caption': 'Applications speak one contract; adapters translate; policy decides where requests may go.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="gw-t gw-d" class="dg">
<title id="gw-t">LLM gateway</title>
<desc id="gw-d">Applications send neutral requests to a gateway with policy, routing, failover, metering and logs. Adapters translate to provider A (EU API), provider B (US API) and a self-hosted model.</desc>
<rect class="dg-box" x="10" y="30" width="110" height="35"/><text class="dg-txt" x="20" y="52">assistant</text>
<rect class="dg-box" x="10" y="80" width="110" height="35"/><text class="dg-txt" x="20" y="102">tagging job</text>
<rect class="dg-box" x="10" y="130" width="110" height="35"/><text class="dg-txt" x="20" y="152">recommender</text>
<rect class="dg-acc" x="170" y="30" width="170" height="135"/><text class="dg-txt" x="185" y="55">gateway</text>
<text class="dg-mut" x="185" y="80">policy, capability</text><text class="dg-mut" x="185" y="100">routing, failover</text><text class="dg-mut" x="185" y="120">metering, logs</text><text class="dg-mut" x="185" y="140">prompt registry</text>
<rect class="dg-box" x="390" y="30" width="80" height="35"/><text class="dg-txt" x="397" y="52">adapter</text>
<rect class="dg-box" x="390" y="80" width="80" height="35"/><text class="dg-txt" x="397" y="102">adapter</text>
<rect class="dg-box" x="390" y="130" width="80" height="35"/><text class="dg-txt" x="397" y="152">adapter</text>
<rect class="dg-box" x="500" y="30" width="130" height="35"/><text class="dg-txt" x="508" y="52">A (EU API)</text>
<rect class="dg-box" x="500" y="80" width="130" height="35"/><text class="dg-txt" x="508" y="102">B (US API)</text>
<rect class="dg-box" x="500" y="130" width="130" height="35"/><text class="dg-txt" x="508" y="152">self-hosted</text>
<g class="dg-line"><line x1="120" y1="47" x2="170" y2="47"/><line x1="120" y1="97" x2="170" y2="97"/><line x1="120" y1="147" x2="170" y2="147"/>
<line x1="340" y1="47" x2="390" y2="47"/><line x1="340" y1="97" x2="390" y2="97"/><line x1="340" y1="147" x2="390" y2="147"/>
<line x1="470" y1="47" x2="500" y2="47"/><line x1="470" y1="97" x2="500" y2="97"/><line x1="470" y1="147" x2="500" y2="147"/></g></svg>'''},
        {'id': 'failover', 'title': 'Failover within policy',
         'caption': 'Provider A down: each request moves only to providers its data class allows.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="fo-t fo-d" class="dg">
<title id="fo-t">Failover results</title>
<desc id="fo-d">Internal chat and internal tool requests fail over to provider B. Confidential chat fails over to the self-hosted model. Confidential tool request is refused because no eligible provider is available.</desc>
<text class="dg-txt" x="20" y="35">internal chat</text><text class="dg-mut" x="300" y="35">A down -> provider B</text>
<text class="dg-txt" x="20" y="65">internal with tools</text><text class="dg-mut" x="300" y="65">A down -> provider B</text>
<text class="dg-txt" x="20" y="95">confidential chat</text><text class="dg-mut" x="300" y="95">A down -> self-hosted</text>
<text class="dg-txt" x="20" y="125">confidential with tools</text><text class="dg-mut" x="300" y="125">A down -> refused (policy)</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a gateway with a neutral contract, three adapters, policy routing, failover, metering and conformance tests.',
        'setup': '<p>Python 3.10 or later; standard library only. The three providers are fakes with different wire formats, not real services. Fenwick Advisory is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python gateway_lab.py</code>. Why is the confidential tool request refused during the outage?',
            '<strong>Add</strong> a fourth fake provider with yet another wire format and make it pass <code>conformance</code>.',
            '<strong>Add</strong> a <code>max_context</code> capability and route long requests only to providers that support it.',
            '<strong>Add</strong> a retry with backoff before failover, and log attempts.',
            '<strong>Allow</strong> provider B for confidential data in <code>POLICY</code>. What review should such a change require?',
        ],
        'code': [
            tested('gateway.py: contract, fake providers, adapters, registry, gateway, conformance', 'llm_gateway/gateway.py'),
            tested('gateway_lab.py', 'llm_gateway/gateway_lab.py', 'llm_gateway/gateway_lab'),
            tested('test_gateway.py', 'llm_gateway/test_gateway.py'),
        ],
        'verify': ul('Conformance passes on all adapters (tools n/a on self-hosted).', 'Both wire formats normalise to the same tool call.', 'Outage: internal to B, confidential chat to self-hosted, confidential tools refused.', 'Default provider switched by configuration.'),
        'extend': ul('Stream responses through the neutral contract.', 'Add structured-output support as an explicit capability.'),
    },
    'scenarios': [
        {'id': 'sc-rewrite', 'title': 'Twelve applications, one provider SDK each', 'industry': 'Consulting', 'kind': 'Architecture', 'context': 'Every team called its chosen provider directly.', 'architecture': 'SDK calls inside application code.', 'volume': '12 applications.',
         'problem': 'A contract change forces a provider switch.', 'symptoms': ul('Months of rewrites.', 'Different logging everywhere.'), 'impact': 'Delayed switch, inconsistent controls.',
         'investigation': ol('Inventory provider calls.', 'List features used.'), 'root_cause': 'No abstraction boundary.', 'mitigation': 'Freeze new integrations.',
         'solution': 'Gateway with a neutral contract; adapters per provider; conformance tests; migrate applications one by one.',
         'steps': ol('Contract.', 'Adapters.', 'Migrate.'),
         'code': snippet('A Claude adapter for the neutral contract (untested)', '''import anthropic

STOP = {"end_turn": "end", "tool_use": "tool", "max_tokens": "length"}

class ClaudeAdapter:
    def __init__(self, model="claude-opus-5-5"):
        self.client, self.model = anthropic.Anthropic(), model

    def chat(self, req, system):
        resp = self.client.messages.create(
            model=self.model, max_tokens=req.max_tokens, system=system, messages=req.messages,
            tools=[{"name": t.name, "description": t.description, "input_schema": t.params} for t in req.tools],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        calls = [ToolCall(b.id, b.name, b.input) for b in resp.content if b.type == "tool_use"]
        return ChatResponse(text, calls, STOP.get(resp.stop_reason, "other"),
                            resp.usage.input_tokens, resp.usage.output_tokens, "anthropic", self.model)''', 'python', 'untested'),
         'alternatives': ul('Adopt an existing gateway.'), 'tradeoffs': 'A new platform component to run.', 'validation': 'Conformance suite.', 'monitoring': 'Calls bypassing the gateway.',
         'interview': '"Switching providers should be configuration, not a rewrite."'},
        {'id': 'sc-policy', 'title': 'Failover sent confidential data abroad', 'industry': 'Consulting', 'kind': 'Governance', 'context': 'Simple failover list.', 'architecture': 'Failover ignores data class.', 'volume': 'Outage day.',
         'problem': 'Confidential requests went to an unapproved region.', 'symptoms': ul('Audit finding.'), 'impact': 'Contract breach.',
         'investigation': ol('Gateway logs by data class.'), 'root_cause': 'Policy checked only for the primary.', 'mitigation': 'Disable failover for confidential.',
         'solution': 'Filter by policy and capability before every attempt; refuse when nothing eligible remains.',
         'steps': ol('Policy table.', 'Filter.', 'Test outages.'), 'code': snippet('Policy filter', '''eligible = [p for p in order if p in POLICY[req.data_class] and capable(p, req)]''', 'python', 'illustrative'),
         'alternatives': ul('Second approved provider in region.'), 'tradeoffs': 'Some requests refused in outages.', 'validation': 'Outage drills per class.', 'monitoring': 'Refusals by class.',
         'interview': '"Failover inherits policy; availability never overrides data rules."'},
        {'id': 'sc-lcd', 'title': 'The abstraction that hid everything', 'industry': 'Consulting', 'kind': 'Design', 'context': 'Gateway exposes only text in, text out.', 'architecture': 'Lowest common denominator.', 'volume': 'All apps.',
         'problem': 'Teams cannot use tools or caching, so they bypass the gateway.', 'symptoms': ul('Direct SDK calls reappear.'), 'impact': 'Lost controls.',
         'investigation': ol('Survey needs.'), 'root_cause': 'Contract too small, no capabilities.', 'mitigation': 'Exceptions list.',
         'solution': 'Small core plus explicit capabilities (tools, structured output, caching) with adapters and a lock-in register.',
         'steps': ol('Capabilities.', 'Register.', 'Fallbacks.'), 'code': snippet('Capability request', '''ChatRequest(messages, tools=[...], capabilities={"structured_output": schema})''', 'python', 'illustrative'),
         'alternatives': ul('Per-provider escape hatch.'), 'tradeoffs': 'More adapter work.', 'validation': 'Conformance per capability.', 'monitoring': 'Bypass rate.',
         'interview': '"Neutral does not mean minimal."'},
    ],
    'questions': [
        Q(1, 'E', 'why', 'Conceptual', 'Why avoid calling provider SDKs directly from every application?', 'Coupling.', 'Switching providers, adding controls or failover then needs changes in every application.', 'Architecture.', 'SDKs are bad.', 'Scattered calls.', 'One boundary.'),
        Q(2, 'E', 'adapter', 'Conceptual', 'What does an adapter do?', 'Translate.', 'Translates the neutral contract to and from one provider\'s wire format.', 'Pattern.', 'Caches answers.', 'Leaking wire formats.', 'Ports and adapters.'),
        Q(3, 'E', 'conf', 'Multiple choice', 'What proves two adapters behave alike?', 'Same tests.', 'Conformance tests: the same checks run against every adapter.', 'Testing.', 'Code review only.', 'Untested adapters.', 'Shared suite.', '#lab',
          options=['The same conformance tests against each adapter', 'Reading the docs', 'Using the same model name', 'Manual testing once'], answer=0),
        Q(4, 'E', 'gateway', 'Conceptual', 'Name four things a gateway centralises.', 'Operations.', 'Routing, failover, policy checks, usage metering, logging, retries, budgets, prompt versions.', 'Architecture.', 'Only routing.', 'Duplicated controls.', 'Central controls.'),
        Q(5, 'I', 'refuse', 'Scenario', 'Why was the confidential tool request refused during the outage?', 'Policy.', 'The only provider allowed for confidential data with tools was down; others failed policy or capability.', 'Policy.', 'Bug.', 'Availability over rules.', 'Refuse safely.', '#lab'),
        Q(6, 'I', 'args', 'Scenario', 'One provider returns tool arguments as a JSON string, another as an object. Where is that handled?', 'Adapter.', 'In each adapter, so applications always receive parsed objects.', 'Adapters.', 'In the app.', 'Leaky abstractions.', 'Normalise once.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Filter providers by policy and tool support.', 'Filter.', "def eligible(order, policy, data_class, needs_tools, tool_support):\n    return [p for p in order if p in policy[data_class] and (not needs_tools or tool_support[p])]", 'Routing.', 'Cost first.', 'Ignoring policy.', 'Policy first.', '#lab',
          output="confidential with tools: ['provider-a']"),
        Q(8, 'I', 'coding2', 'Coding', 'Map provider stop reasons to neutral values.', 'Table.', "STOP_A = {'end_turn': 'end', 'tool_use': 'tool', 'max_tokens': 'length'}\nSTOP_B = {'stop': 'end', 'tool_calls': 'tool', 'length': 'length'}\ndef neutral(reason, table):\n    return table.get(reason, 'other')", 'Adapters.', 'Pass through.', 'Provider strings in apps.', 'Mapping.', '#lab',
          output="tool_use -> 'tool'; tool_calls -> 'tool'"),
        Q(9, 'A', 'prompts', 'Scenario', 'Why keep prompt variants per provider?', 'Behaviour.', 'Models respond differently to the same wording; tested variants keep quality when routing changes.', 'Prompts.', 'One prompt fits all.', 'Untested switches.', 'Registry.', '#lab'),
        Q(10, 'A', 'lockin', 'Scenario', 'When is a provider-specific feature worth it?', 'Value.', 'When it brings clear cost or quality gains; use it behind the gateway, record it and plan a degraded path.', 'Lock-in.', 'Never.', 'Hidden dependence.', 'Register.', '#lab'),
        Q(11, 'A', 'lcd', 'Scenario', 'Teams bypass the gateway because it lacks tools. What went wrong?', 'Too minimal.', 'The contract was lowest common denominator; add explicit capabilities.', 'Design.', 'Teams are wrong.', 'Over-abstraction.', 'Capabilities.', '#concepts'),
        Q(12, 'A', 'meter', 'Scenario', 'How do you meter usage across providers fairly?', 'Normalise.', 'Read each provider\'s usage fields in its adapter, record tokens and cost per team and provider, and price with each provider\'s rates.', 'FinOps.', 'Estimate.', 'Inconsistent counts.', 'Adapter metering.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Fenwick\'s LLM platform layer.', 'Components.', 'Neutral contract with capabilities; adapters per provider; policy table by data class and region; routing and failover; prompt registry; metering and budgets; logs; conformance and outage tests in CI; lock-in register.', 'Synthesis.', 'Single provider SDK.', 'No policy.', 'Gateway.', '#concepts'),
        Q(14, 'X', 'exit', 'Open-ended', 'What is in an exit plan for an LLM provider?', 'Readiness.', 'Second adapter passing conformance, prompt variants evaluated, data and files portable, contracts allowing exit, regular switch drills.', 'Risk.', 'None needed.', 'Untested exits.', 'Drills.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Build a gateway or adopt one?', 'Assets.', 'Adopting is often faster; keep the contract, policy rules and conformance tests as your own so the gateway can be replaced.', 'Decision.', 'Always build.', 'Vendor lock-in at the gateway.', 'Own the contract.', '#concepts'),
    ],
    'mistakes': [
        M('Provider SDK calls in every application', 'Quick start.', 'Costly switches.', 'Gateway and adapters.', 'One-off prototypes.'),
        M('Failover that ignores data policy', 'Simple list.', 'Policy breaches in outages.', 'Filter every attempt.', 'Public data only.'),
        M('Lowest-common-denominator contract', 'Clean.', 'Teams bypass it.', 'Core plus capabilities.', 'None.'),
        M('Adapters without conformance tests', 'Effort.', 'Silent differences.', 'Shared suite.', 'None.')],
    'decision': {'intro': 'How much neutrality do you need?', 'rows': [
        ('One app, one provider, low risk', 'Thin wrapper', 'Simple.'),
        ('Many apps or data classes', 'Gateway with policy', 'Central control.'),
        ('Must survive provider outage', 'Second adapter, tested failover', 'Resilience.'),
        ('Using provider-specific features', 'Capability flags, lock-in register', 'Deliberate lock-in.')]},
    'assessment': {
        'quiz': [
            Z('Conf', 'Tool-call conformance on the self-hosted model?', ['n/a', 'pass', 'FAIL', 'skipped'], 'No tool calling.'),
            Z('Elig', 'Eligible providers for confidential with tools?', ['provider-a only', 'all three', 'provider-b', 'none'], 'Policy and capability.'),
            Z('Out1', 'Internal chat during A outage goes to?', ['provider-b', 'self-hosted', 'refused', 'provider-a'], 'Next eligible.'),
            Z('Out2', 'Confidential chat during A outage goes to?', ['self-hosted', 'provider-b', 'refused', 'provider-a'], 'Policy.'),
            Z('Lock', 'Provider-specific feature the app uses?', ['Prompt caching', 'Chat messages', 'Tool calling', 'Structured outputs'], 'Lock-in register.'),
            Z('Switch', 'Changing the default provider needs?', ['Configuration', 'Rewriting apps', 'New SDKs', 'Nothing possible'], 'Gateway order.')],
        'assignment': '<p>Design the neutral contract and gateway for LLM use in your organisation: contract fields, capabilities, adapters, policy table, failover, metering, conformance tests and a lock-in register.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: contract 3, policy and failover 3, tests 2, lock-in 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One contract, many adapters.', 'Policy, then capability, then preference.', 'Failover inherits policy.', 'Conformance tests prove portability.', 'Prompt variants per provider.', 'Lock-in by choice, recorded.'],
        'terms': [('Wire format', 'Provider JSON shape.'), ('Adapter', 'Contract translator.'), ('Gateway', 'Central LLM entry point.'), ('Conformance test', 'Same checks for every adapter.'), ('Capability', 'Optional feature flag.')],
        'configs': [('POLICY', 'gateway.py', 'Data class to providers'), ('PROMPTS', 'gateway.py', 'Prompt registry'), ('order', 'gateway.py Gateway', 'Preference'), ('LOCK_IN', 'gateway.py', 'Feature register')],
        'practices': ['Outage drills per data class.', 'Block direct SDK calls in reviews.', 'Meter in adapters.', 'Version prompts.'],
        'talking': ['Switching is configuration.', 'Availability never overrides policy.', 'Neutral is not minimal.']},
    'references': [
        {'title': 'Alistair Cockburn: Hexagonal architecture', 'url': 'https://alistair.cockburn.us/hexagonal-architecture/', 'version': '2005', 'note': 'Ports and adapters.'},
        {'title': 'Martin Fowler: Gateway', 'url': 'https://martinfowler.com/articles/gateway-pattern.html', 'version': '2021', 'note': 'Encapsulating external systems.'},
        {'title': 'Model Context Protocol', 'url': 'https://modelcontextprotocol.io/', 'version': 'current', 'note': 'Standard for tools and data sources.'},
        {'title': 'Claude API: overview', 'url': 'https://platform.claude.com/docs/en/api/overview', 'version': 'current', 'note': 'One provider\'s wire format.'}],
}
