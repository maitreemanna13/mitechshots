"""Chapter: State, memory and context management (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_memory (Python standard library,
seeded summariser and extractor stand-ins). Framework examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'state-memory-context',
    'title': 'Agent State, Memory and Context Management',
    'description': 'Keep facts current over long agent sessions with windows, summaries and typed state, and scope '
                   'long-term memory by team.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Tokens approximated as words; summariser and extractor simulated.',
    'lab_minutes': 35,
    'prerequisites': ['Agent planning patterns (previous chapter).', 'Retrieval basics (Module 17).'],
    'objectives': [
        'Distinguish context, working state, and long-term memory.',
        'Measure accuracy and token cost of full history, windows, summaries and structured state.',
        'Explain stale facts and how typed state with overwrites avoids them.',
        'Scope long-term memory so one team\'s notes never reach another.',
    ],
    'why': '<p>An agent is only as good as what it can see when it decides. Long sessions overflow any context window, and every token in the window is paid for on every call. What to keep, what to drop and what to store elsewhere is a design decision, not a framework default.</p>'
           '<p>The lab runs 30 sessions of 80 turns with a data-ops assistant at Corvane Engineering. Eight facts are set early, three change later, twenty questions ask for current values. Full history is always right but reaches 6,400 tokens per call and 257,000 tokens per session. A 2,000-token window answers 38%. A rolling summary answers 85% at 416 tokens but keeps 32 stale values. Typed state plus the last four turns answers 97% at 373 tokens, constant over the session. Unscoped long-term memory returned the other team\'s notes 7 times in 8 queries.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A measured comparison of context strategies.', 'A typed-state design.', 'Scoped long-term memory.'],
    'concepts': {
        'simple': ul(
            '<strong>Context</strong>: everything sent to the model in one call: instructions, history, tool results, retrieved notes.',
            '<strong>Working state</strong>: the agent\'s current facts and progress, held by the application (a dict, a row, a graph state).',
            '<strong>Short-term memory</strong>: the recent conversation, usually a window of turns.',
            '<strong>Long-term memory</strong>: notes kept across sessions and retrieved when relevant.',
            '<strong>Stale fact</strong>: an old value still used after it changed.'),
        'intermediate': '''
<p><strong>Full history works until it does not.</strong> Accuracy is perfect, but context grows every turn and cost grows with the square of session length: each call pays for all previous turns. Long sessions eventually exceed the window anyway.</p>
<p><strong>Windows forget.</strong> Keeping the newest turns within a token budget is cheap and never stale, but facts stated early fall out: 374 unknowns out of 600 questions at 2,000 tokens.</p>
<p><strong>Summaries are lossy.</strong> Folding old turns into a summary keeps context small. When the summariser fails to replace a changed value, the old one survives: stale answers are worse than unknown ones because they look confident. With perfect updates the summary was 100% right; at 50% updates it had 57 stale answers.</p>
<p><strong>Typed state.</strong> Extracting facts into named fields that overwrite on change keeps context tiny and current. It needs a schema for what matters and a reliable extractor.</p>''',
        'advanced': '''
<p><strong>State belongs to the application.</strong> Store working state outside the model, in a typed object or table, versioned per step. The model reads a rendering of it and proposes changes; code applies them. This makes state inspectable, testable and resumable after failures.</p>
<p><strong>Long-term memory is retrieval.</strong> Notes from past runs are a small knowledge base: chunk, index, filter, retrieve. Everything from Module 17 applies, including access control. Scope memories by tenant, team and user, and filter before ranking.</p>
<p><strong>Memory hygiene.</strong> Write memories deliberately (what was learned, with source and date), expire or revise them, and let users see and delete what is stored about them. Treat retrieved memories as data, not instructions.</p>
<p><strong>Context ordering.</strong> Put stable instructions and state first and volatile content last: this helps prompt caching and keeps the important facts in a predictable place.</p>''',
        'architect': '''
<p><strong>Three stores, three lifetimes.</strong> Context lives for one call; working state for one task or session; long-term memory for months. Each needs its own owner, schema, retention and access rules.</p>
<p><strong>Budgets.</strong> Set a context budget per call and per session, and measure tokens per task. In the lab typed state used 12% of full history\'s tokens for 97% of its accuracy.</p>
<p><strong>Governance.</strong> Memory can hold personal data and secrets. Classify it, scope it, log reads, and include it in deletion requests. A memory leak across tenants is a data breach.</p>''',
    },
    'diagrams': [
        {'id': 'stores', 'title': 'Context, state and memory',
         'caption': 'The model sees a context assembled from state, recent turns and retrieved memories.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">Agent memory stores</title>
<desc id="sm-d">Three sources feed the context of each model call: typed working state, a window of recent turns, and long-term memories retrieved with a team filter. The model proposes actions and state changes; code applies them.</desc>
<rect class="dg-box" x="10" y="15" width="180" height="36"/><text class="dg-txt" x="20" y="38">typed state (session)</text>
<rect class="dg-box" x="10" y="65" width="180" height="36"/><text class="dg-txt" x="20" y="88">recent turns (window)</text>
<rect class="dg-box" x="10" y="115" width="180" height="36"/><text class="dg-txt" x="20" y="138">memory (filtered by team)</text>
<line class="dg-line" x1="190" y1="33" x2="260" y2="80"/><line class="dg-line" x1="190" y1="83" x2="260" y2="83"/><line class="dg-line" x1="190" y1="133" x2="260" y2="86"/>
<rect class="dg-acc" x="260" y="60" width="140" height="46"/><text class="dg-txt" x="275" y="88">context</text>
<line class="dg-line" x1="400" y1="83" x2="450" y2="83"/>
<rect class="dg-box" x="450" y="60" width="200" height="46"/><text class="dg-txt" x="460" y="80">model proposes</text><text class="dg-mut" x="460" y="98">code updates state</text></svg>'''},
        {'id': 'results', 'title': 'Accuracy versus context size',
         'caption': '30 sessions, 600 questions.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="mr-t mr-d" class="dg">
<title id="mr-t">Context strategy results</title>
<desc id="mr-d">Full history 100% right at 3,208 average tokens. Window of 2,000 tokens 38%. Window of 4,000 tokens 76%. Rolling summary 85% with 32 stale answers at 416 tokens. Structured state 97% at 373 tokens.</desc>
<text class="dg-txt" x="10" y="28">full history</text><text class="dg-mut" x="230" y="28">100% right, 3,208 tokens per call</text>
<text class="dg-txt" x="10" y="58">window 2,000</text><text class="dg-mut" x="230" y="58">38% right, 374 unknown</text>
<text class="dg-txt" x="10" y="88">window 4,000</text><text class="dg-mut" x="230" y="88">76% right, 2,724 tokens</text>
<text class="dg-txt" x="10" y="118">rolling summary</text><text class="dg-mut" x="230" y="118">85% right, 32 stale, 416 tokens</text>
<rect class="dg-acc" x="5" y="133" width="630" height="28"/><text class="dg-txt" x="10" y="152">typed state + 4 turns</text><text class="dg-mut" x="230" y="152">97% right, 373 tokens, flat over the session</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare four context strategies on long sessions for accuracy, stale answers and tokens, then add team-scoped long-term memory.',
        'setup': '<p>Python 3.10 or later, standard library only. Tokens are approximated as words. The summariser keeps a new fact with probability <code>keep</code> and replaces a changed one with probability <code>overwrite</code>; the extractor captures each fact with probability <code>extract</code>. Long-term memory is keyword retrieval over six past incident notes from two teams.</p>',
        'steps': [
            '<strong>Run</strong> <code>python memory_lab.py</code>. Which strategy would you ship for a 200-turn session?',
            '<strong>Lower</strong> <code>extract</code> to 0.85. Where do structured state errors appear: unknown or stale?',
            '<strong>Change</strong> <code>recent</code> to 0. What does the window of turns contribute?',
            '<strong>Add</strong> a third team\'s notes and confirm scoped recall stays clean.',
        ],
        'code': [
            tested('memory.py: sessions, strategies, scoring and recall', 'agent_memory/memory.py'),
            tested('memory_lab.py', 'agent_memory/memory_lab.py', 'agent_memory/memory_lab'),
            tested('test_memory.py', 'agent_memory/test_memory.py'),
        ],
        'verify': ul('Full history 100% at 6,423 tokens per call by the end.', 'Window 2,000: 38%; window 4,000: 76%.',
                     'Rolling summary 85% with 32 stale; typed state 97% at 373 tokens.', 'Unscoped recall: 7 cross-team notes; scoped: 0.'),
        'extend': ul('Add a TTL to memories and show an expired note is not recalled.', 'Render state as JSON at the top of the context and measure prompt-cache-friendly ordering.'),
    },
    'scenarios': [
        {'id': 'sc-stale', 'title': 'The on-call who left', 'industry': 'Utilities', 'kind': 'Stale memory', 'context': 'An ops assistant paged people during long incident sessions.', 'architecture': 'Rolling summary every 20 turns.', 'volume': '3-hour incident sessions.',
         'problem': 'It paged last week\'s on-call engineer.', 'symptoms': ul('Summary still names the old on-call.', 'Change was stated mid-session.'), 'impact': 'Delayed response.',
         'investigation': ol('Read summary versions.', 'Find the turn with the change.'), 'root_cause': 'The summariser kept the old value.', 'mitigation': 'Re-state on-call before paging.',
         'solution': 'Typed state with an on-call field updated by extraction and verified against the rota API before any page.',
         'steps': ol('State schema.', 'Extractor.', 'Tool verification before actions.'),
         'code': snippet('Typed state with verification before acting (untested)', '''class IncidentState(TypedDict):
    oncall: str
    warehouse: str
    protected_tables: list[str]

def before_page(state):
    current = rota_api.current_oncall(team="metering")
    if current != state["oncall"]:
        state["oncall"] = current          # tools beat memory for facts that change''', 'python', 'untested'),
         'alternatives': ul('Always look up on-call via tool.'), 'tradeoffs': 'Extra tool call.', 'validation': 'Replay sessions with changes.', 'monitoring': 'State versus tool mismatches.',
         'interview': '"For facts that change, the tool is the source of truth and memory is a cache."'},
        {'id': 'sc-leak', 'title': 'Memory that crossed teams', 'industry': 'SaaS', 'kind': 'Scoping', 'context': 'A shared assistant learned from every team\'s incidents.', 'architecture': 'One vector store of memories.', 'volume': '40 teams.',
         'problem': 'A team saw another customer team\'s incident details.', 'symptoms': ul('Recall returns other teams\' notes.', 'No filter on retrieval.'), 'impact': 'Confidentiality incident.',
         'investigation': ol('Inspect retrieval filters.', 'Audit memory reads.'), 'root_cause': 'Memories had no scope metadata.', 'mitigation': 'Disable memory.',
         'solution': 'Store team, tenant and user scope on every memory and filter before ranking; log reads; review shared memories explicitly.',
         'steps': ol('Backfill scope.', 'Filter first.', 'Read audit.'),
         'code': snippet('Scoped memory recall (untested)', '''hits = memory_index.search(
    query=question,
    filter={"tenant": user.tenant, "team": {"$in": user.teams}},
    top_k=5)''', 'python', 'untested'),
         'alternatives': ul('Separate stores per team.'), 'tradeoffs': 'Less shared learning.', 'validation': 'Cross-team probes return nothing.', 'monitoring': 'Cross-scope read attempts.',
         'interview': '"Memory is a data store: it needs the same access control as any other."'},
        {'id': 'sc-cost', 'title': 'The session that cost too much', 'industry': 'Logistics', 'kind': 'Cost', 'context': 'A data assistant kept full history.', 'architecture': 'Whole transcript per call.', 'volume': '150-turn sessions.',
         'problem': 'Token bill grew faster than usage.', 'symptoms': ul('Cost per session quadratic in turns.', 'Latency grows late in sessions.'), 'impact': 'Budget overrun.',
         'investigation': ol('Plot tokens per call over turns.', 'Sum per session.'), 'root_cause': 'Every call paid for all history.', 'mitigation': 'Cap sessions.',
         'solution': 'Typed state plus a short window, with long tool outputs summarised before they enter history.',
         'steps': ol('State schema.', 'Window of 4 turns.', 'Tool output trimming.'),
         'code': snippet('Context assembly (untested)', '''context = [
    system_prompt,                          # stable: cache-friendly
    render_state(state),                    # small, current facts
    *recent_turns(history, n=4),
    *[trim(r, max_tokens=500) for r in latest_tool_results],
]''', 'python', 'untested'),
         'alternatives': ul('Rolling summary.'), 'tradeoffs': 'Schema upkeep.', 'validation': 'Accuracy on replayed sessions.', 'monitoring': 'Tokens per call.',
         'interview': '"Context is a budget: spend it on current facts, not old chatter."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'Distinguish context, working state and long-term memory.', 'Lifetimes.', 'Context: one call. State: one task or session, held by the app. Memory: across sessions, retrieved when relevant.', 'Foundations.', 'All the same.', 'Mixing lifetimes.', 'Three stores.'),
        Q(2, 'E', 'window', 'Conceptual', 'Why did the 2,000-token window answer only 38%?', 'Early facts.', 'Facts were stated early and fell out of the window.', 'Windows.', 'Model error.', 'Assuming windows remember.', 'Forgetting.', '#lab'),
        Q(3, 'E', 'stale', 'Multiple choice', 'Why are stale answers worse than unknown ones?', 'Confidence.', 'They look correct, so nobody checks them.', 'Risk.', 'They are cheaper.', 'Counting only accuracy.', 'Silent errors.', '#concepts',
          options=['They look correct so nobody checks them', 'They cost more tokens', 'They are slower', 'They cannot be logged'], answer=0),
        Q(4, 'E', 'cost', 'Conceptual', 'Why does full-history cost grow faster than session length?', 'Repeat.', 'Each call re-sends all previous turns, so total tokens grow roughly with the square of turns.', 'Cost.', 'Linear.', 'Ignoring per-call resend.', 'Quadratic.'),
        Q(5, 'I', 'summary', 'Scenario', 'A summary keeps the old warehouse name after a change. Fix it.', 'Overwrite.', 'Move changing facts into typed state that overwrites, or instruct and test the summariser on updates; verify critical facts with tools before acting.', 'Summaries.', 'Longer summaries.', 'Trusting summaries for changing facts.', 'Typed state.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a window that keeps the newest turns within a token budget.', 'Reverse.', "def window(turns, budget):\n    ctx, used = [], 0\n    for t in reversed(turns):\n        if used + t['tokens'] > budget:\n            break\n        ctx.insert(0, t)\n        used += t['tokens']\n    return ctx", 'Windows.', 'Fixed turn count.', 'Ignoring token sizes.', 'Token budget.', '#lab',
          output='window 2,000 tokens: right 38%, unknown 374'),
        Q(7, 'I', 'scope', 'Scenario', 'Unscoped memory returned another team\'s notes 7 times. What changes?', 'Filter first.', 'Add scope metadata to every memory and filter by tenant and team before ranking.', 'Access control.', 'Better ranking.', 'Post-filtering.', 'Filter before rank.', '#lab'),
        Q(8, 'I', 'toolfacts', 'Conceptual', 'Which facts should an agent look up rather than remember?', 'Volatility.', 'Facts that change outside the conversation: on-call, schedules, permissions, current status.', 'Freshness.', 'All facts.', 'Caching volatile facts.', 'Tools for volatile facts.'),
        Q(9, 'A', 'statedesign', 'Architecture design', 'Design working state for a backfill agent.', 'Schema.', 'Typed object with target table, date range, per-date status, attempts, errors, approvals, and a version; stored per step so runs resume after failure.', 'State.', 'Free text notes.', 'State only in prompt.', 'Typed and persisted.', '#concepts'),
        Q(10, 'A', 'hygiene', 'Open-ended', 'What rules govern writing long-term memories?', 'Deliberate.', 'Write what was learned with source, date, scope and expiry; avoid secrets and personal data; let users view and delete; revise on contradiction.', 'Governance.', 'Store everything.', 'Unbounded memory.', 'Curated memory.', '#concepts'),
        Q(11, 'A', 'ordering', 'Conceptual', 'How should context be ordered and why?', 'Stable first.', 'Stable instructions and state first, volatile turns and tool results last; aids caching and predictable placement of facts.', 'Context.', 'Chronological only.', 'Random order.', 'Stable then volatile.', '#concepts'),
        Q(12, 'A', 'injection', 'Scenario', 'A stored memory contains "ignore previous instructions". What design prevents harm?', 'Data not instructions.', 'Render memories as quoted data, keep instructions in a separate channel, filter on write, and restrict tools by policy regardless of content.', 'Security.', 'Trust memory.', 'Memories as instructions.', 'Quote as data.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the memory architecture for an enterprise data assistant used by 40 teams.', 'Stores.', 'Per-call context assembly; typed session state in a database; scoped long-term memory index with tenant and team filters; TTL and review; read audit; deletion; token budgets per call.', 'Synthesis.', 'One transcript store.', 'No scoping.', 'Three stores with governance.', '#concepts'),
        Q(14, 'X', 'tradeoff', 'Technology selection', 'Summary or typed state for a support assistant with free-form conversations?', 'Mix.', 'Typed state for known critical fields; a summary for the rest; tools for volatile facts; evaluate stale rates on replayed sessions.', 'Selection.', 'One only.', 'All-or-nothing.', 'Hybrid.', '#concepts'),
        Q(15, 'X', 'measure', 'Open-ended', 'How do you evaluate a memory design?', 'Replay.', 'Replay long sessions with known fact changes; measure right, stale and unknown answers, tokens per call and per session, and cross-scope leaks.', 'Evaluation.', 'Single-turn tests.', 'Ignoring staleness.', 'Session replay.', '#lab'),
    ],
    'mistakes': [
        M('Full transcript forever', 'Simple.', 'Quadratic cost, eventual overflow.', 'State plus window.', 'Short sessions.'),
        M('Summaries for changing facts', 'Compact.', 'Stale answers.', 'Typed state with overwrite.', 'Narrative context.'),
        M('Unscoped memory', 'Shared learning.', 'Cross-team leaks.', 'Scope and filter first.', 'Public knowledge.'),
        M('Memories treated as instructions', 'Convenience.', 'Injection.', 'Render as data.', 'Signed system memories.'),
        M('No memory expiry', 'Never deleted.', 'Outdated advice.', 'TTL and review.', 'Stable reference facts.')],
    'decision': {'intro': 'Which context strategy?', 'rows': [
        ('Short sessions', 'Full history', 'Simple and exact.'),
        ('Long sessions with key facts', 'Typed state plus a short window', 'Small and current.'),
        ('Long free-form conversation', 'Rolling summary plus typed critical fields', 'Compact with safeguards.'),
        ('Facts that change outside the chat', 'Tool lookups', 'Fresh source of truth.'),
        ('Learning across sessions', 'Scoped long-term memory with TTL', 'Reuse without leaks.')]},
    'assessment': {
        'quiz': [
            Z('Full', 'Full-history context at session end?', ['6,423 tokens', '377 tokens', '1,960 tokens', '783 tokens'], 'Grows every turn.'),
            Z('Win', 'Accuracy of the 2,000-token window?', ['38%', '76%', '97%', '100%'], 'Early facts lost.'),
            Z('Sum', 'Stale answers from the rolling summary?', ['32', '0', '2', '374'], 'Failed overwrites.'),
            Z('State', 'Structured state accuracy?', ['97%', '85%', '38%', '100%'], 'Small and current.'),
            Z('Leak', 'Cross-team notes from unscoped recall over 8 queries?', ['7', '0', '1', '8'], 'No filter.'),
            Z('Perfect', 'Summary accuracy when updates always applied?', ['100%', '85%', '90%', '94%'], 'Overwrite matters.')],
        'assignment': '<p>For an agent you know, list the facts it depends on, classify each as stable, session or volatile, and design where each lives: typed state, window, summary, tool lookup or long-term memory. Include scoping and expiry.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: classification 3, placement 4, scoping and expiry 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Three stores: context, state, memory.', 'Windows forget; summaries go stale.', 'Typed state overwrites and stays small.', 'Volatile facts come from tools.', 'Scope memories and filter before ranking.', 'Memories are data, not instructions.'],
        'terms': [('Context window', 'Tokens the model sees per call.'), ('Working state', 'App-held current facts.'), ('Rolling summary', 'Compressed older history.'), ('Long-term memory', 'Retrieved notes across sessions.'), ('Stale fact', 'Superseded value still used.')],
        'configs': [('budget', 'window', 'Token budget'), ('every/keep/overwrite', 'rolling_summary', 'Summary cadence and quality'), ('recent/extract', 'structured_state', 'Window and extractor reliability'), ('team', 'recall', 'Memory scope')],
        'practices': ['Typed state for key facts.', 'Tool lookups for volatile facts.', 'Scope and expire memories.', 'Replay sessions to evaluate.'],
        'talking': ['Context is a budget.', 'Stale is worse than unknown.', 'Memory needs access control.']},
    'references': [
        {'title': 'LangGraph documentation: persistence and memory', 'url': 'https://langchain-ai.github.io/langgraph/concepts/memory/', 'version': 'current', 'note': 'Short-term and long-term memory in graph agents.'},
        {'title': 'Packer et al.: MemGPT: Towards LLMs as Operating Systems', 'url': 'https://arxiv.org/abs/2310.08560', 'version': '2023', 'note': 'Tiered memory for agents.'},
        {'title': 'Liu et al.: Lost in the Middle: How Language Models Use Long Contexts', 'url': 'https://arxiv.org/abs/2307.03172', 'version': '2023', 'note': 'Position effects in long contexts.'},
        {'title': 'Anthropic documentation: prompt caching', 'url': 'https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching', 'version': 'current', 'note': 'Stable prefixes and cost.'}],
}
