"""Chapter: Frameworks: LangChain and LangGraph (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_graph, a standard-library state
graph runtime that mirrors LangGraph's concepts (not its implementation). LangChain and LangGraph code appears as
untested snippets because the course labs install no third-party agent frameworks.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

LANGGRAPH = '''from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class Onboard(TypedDict):
    table: str
    schema: dict
    problems: list
    log: Annotated[list, operator.add]          # reducer: append instead of replace

def approve(state: Onboard):
    decision = interrupt({"table": state["table"], "schema": state["schema"]})   # pauses the run
    return {"approved": decision == "approve", "log": [f"approval: {decision}"]}

builder = StateGraph(Onboard)
builder.add_node("profile", profile)
builder.add_node("propose", propose)
builder.add_node("validate", validate)
builder.add_node("approve", approve)
builder.add_node("create", create)
builder.add_edge(START, "profile")
builder.add_edge("profile", "propose")
builder.add_edge("propose", "validate")
builder.add_conditional_edges("validate", lambda s: "approve" if not s["problems"] else "propose")
builder.add_edge("approve", "create")
builder.add_edge("create", END)

graph = builder.compile(checkpointer=InMemorySaver())       # use a database-backed saver in production
config = {"configurable": {"thread_id": "onboard-42"}, "recursion_limit": 25}
graph.invoke({"table": "silver.meter_reads"}, config)        # stops at interrupt()
graph.invoke(Command(resume="approve"), config)              # continues the same thread'''

LANGCHAIN = '''from langchain.agents import create_agent
from langchain_core.tools import tool

@tool
def row_count(table: str) -> int:
    """Return the row count of a table in the silver layer."""
    return warehouse.count(table)

agent = create_agent(model=chat_model, tools=[row_count],
                     system_prompt="You answer questions about silver tables. Use tools for numbers.")
result = agent.invoke({"messages": [{"role": "user", "content": "How many rows in silver.meter_reads?"}]})'''

CHAPTER = {
    'slug': 'frameworks-langchain-langgraph',
    'title': 'Agent Frameworks: LangChain and LangGraph',
    'description': 'Model an onboarding agent as a state graph with conditional edges, checkpoints, interrupts and '
                   'crash recovery, then map it to LangGraph.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Lab: Python 3.10 standard library. Snippets target LangGraph 1.x and LangChain 1.x (untested here).',
    'lab_minutes': 40,
    'prerequisites': ['Agent planning patterns and memory (previous chapters).', 'Python functions and dictionaries.'],
    'objectives': [
        'Explain what LangChain and LangGraph each provide and when to use them.',
        'Build an agent as a graph of nodes, fixed edges, conditional edges and state reducers.',
        'Use checkpoints for human approval and crash recovery without repeating side effects.',
        'Set recursion limits and recognise when a framework is unnecessary.',
    ],
    'why': '<p>Writing an agent loop by hand is easy; running one in production is not. You need state that survives crashes, pauses for approval, limits on loops, and a trace of what happened. LangChain gives building blocks (model interfaces, tools, prompts, a ready-made agent). LangGraph models an agent as a graph of steps over shared state, with checkpoints that make pausing and resuming routine.</p>'
           '<p>The lab builds a table-onboarding agent for Corvane Engineering as a state graph in a small standard-library runtime that mirrors LangGraph\'s ideas. A bad schema proposal loops back through validation; the run pauses for approval and resumes on the same thread; when the catalog API times out after the table was created, resuming from the checkpoint creates it once, while restarting from scratch creates it twice. A recursion limit of 10 stops a proposer that never gets it right before anything is created.</p>',
    'roles': ['AI Application Developer', 'ML Engineer', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['A state-graph agent design.', 'Checkpoint-based approval and recovery.', 'Framework selection criteria.'],
    'concepts': {
        'simple': ul(
            '<strong>LangChain</strong>: a library of building blocks: chat model interfaces, tool definitions, prompts, retrievers, and a standard agent loop.',
            '<strong>LangGraph</strong>: a library for agents as graphs: nodes (functions), edges (what runs next) and shared state.',
            '<strong>Conditional edge</strong>: a function of the state picks the next node, which allows loops and branches.',
            '<strong>Reducer</strong>: how a node\'s update merges into a state field: replace, or append for lists such as messages.',
            '<strong>Checkpoint</strong>: a saved copy of the state after a step, keyed by a thread id.'),
        'intermediate': '''
<p><strong>Graphs make control flow explicit.</strong> In the lab, profile, propose, validate, approve, create and register are nodes. Validation routes back to propose on problems; approval routes to create or ends. The path for a bad first proposal is visible: profile, propose, validate, propose, validate, approve, create, register.</p>
<p><strong>Checkpoints enable pauses.</strong> An approval node raises an interrupt; the runtime saves the state with the pending node and returns. Hours later, invoking the same thread with the person\'s answer continues from there. Nothing was created while waiting.</p>
<p><strong>Checkpoints enable recovery.</strong> The catalog call failed after the table was created. Resuming from the last checkpoint re-ran only the failed node: one table. Restarting from scratch re-ran create: two tables. Make side-effecting nodes idempotent anyway, because a crash can happen inside a node.</p>''',
        'advanced': '''
<p><strong>Mapping to LangGraph.</strong> The lab\'s <code>StateGraph</code>, <code>add_node</code>, <code>add_edge</code>, <code>add_conditional_edges</code>, <code>compile(checkpointer=...)</code>, reducers and recursion limit correspond to LangGraph concepts with similar names. LangGraph pauses with <code>interrupt()</code> inside a node and resumes with <code>Command(resume=...)</code> on the same <code>thread_id</code>. A resumed node runs again from its start, so code before the interrupt must be safe to repeat.</p>
<p><strong>Production checkpointers.</strong> In-memory savers vanish on restart. Use a database-backed saver, and treat checkpoints as data: they hold prompts, tool results and possibly personal data, so apply retention and access control.</p>
<p><strong>When LangChain alone is enough.</strong> A single tool-calling loop with a few tools fits the standard agent from LangChain or a hand-written loop. Reach for a graph when you need branches, approvals, long-running threads or multi-agent routing.</p>''',
        'architect': '''
<p><strong>Framework or not.</strong> Frameworks speed up the common path and standardise tracing and persistence. They also add dependencies, abstractions and upgrade work. Keep business logic in plain functions that nodes call, so the framework is a thin orchestration layer you could replace.</p>
<p><strong>Operational fit.</strong> Decide where checkpoints live, how threads are named and expired, how traces reach your observability stack, and how model and tool versions are pinned. A graph is also documentation: review it like a pipeline DAG.</p>
<p><strong>Compare with orchestrators.</strong> Airflow or Dagster schedule deterministic pipelines; agent graphs handle model-driven branching inside a task. Often an orchestrator triggers an agent graph as one task.</p>''',
    },
    'diagrams': [
        {'id': 'graph', 'title': 'Onboarding agent graph',
         'caption': 'Validation loops back on problems; approval pauses the run.',
         'svg': '''<svg viewBox="0 0 680 150" role="img" aria-labelledby="lg-t lg-d" class="dg">
<title id="lg-t">Onboarding state graph</title>
<desc id="lg-d">Nodes in order: profile, propose, validate, approve, create, register. A conditional edge from validate goes back to propose when problems are found. Approve pauses for a person and ends the run on rejection.</desc>
<rect class="dg-box" x="10" y="50" width="80" height="36"/><text class="dg-txt" x="20" y="73">profile</text>
<rect class="dg-acc" x="115" y="50" width="85" height="36"/><text class="dg-txt" x="125" y="73">propose</text>
<rect class="dg-box" x="225" y="50" width="85" height="36"/><text class="dg-txt" x="235" y="73">validate</text>
<rect class="dg-acc" x="335" y="50" width="90" height="36"/><text class="dg-txt" x="345" y="73">approve</text>
<rect class="dg-box" x="450" y="50" width="80" height="36"/><text class="dg-txt" x="460" y="73">create</text>
<rect class="dg-box" x="555" y="50" width="100" height="36"/><text class="dg-txt" x="565" y="73">register</text>
<line class="dg-line" x1="90" y1="68" x2="115" y2="68"/><line class="dg-line" x1="200" y1="68" x2="225" y2="68"/><line class="dg-line" x1="310" y1="68" x2="335" y2="68"/><line class="dg-line" x1="425" y1="68" x2="450" y2="68"/><line class="dg-line" x1="530" y1="68" x2="555" y2="68"/>
<path class="dg-line" d="M267 50 Q 210 10 157 50" fill="none"/><text class="dg-mut" x="170" y="22">problems: retry</text>
<text class="dg-mut" x="320" y="115">interrupt: wait for a person; reject ends the run</text>
<text class="dg-mut" x="430" y="140">checkpoint after every node</text></svg>'''},
        {'id': 'recovery', 'title': 'Crash after create',
         'caption': 'Resuming from a checkpoint repeats only the failed node.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="lr-t lr-d" class="dg">
<title id="lr-t">Checkpoint recovery</title>
<desc id="lr-d">The register node fails after create succeeded. With a checkpointer, the retry runs only register and the table is created once. Without one, the retry starts again and the table is created twice.</desc>
<rect class="dg-acc" x="10" y="15" width="620" height="36"/><text class="dg-txt" x="20" y="38">with checkpointer: retry runs register only, create called 1x</text>
<rect class="dg-box" x="10" y="65" width="620" height="36"/><text class="dg-txt" x="20" y="88">without: retry runs everything again, create called 2x, duplicate table</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a table-onboarding agent as a state graph and exercise loops, interrupts, checkpoint recovery and the recursion limit.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>minigraph.py</code> is a small runtime with LangGraph-like concepts; <code>onboard.py</code> defines the agent; the schema proposer is scripted so runs are deterministic. The World object counts calls to external systems so repeats show up.</p>',
        'steps': [
            '<strong>Run</strong> <code>python graph_lab.py</code> and follow the path for the bad proposal.',
            '<strong>Inspect</strong> <code>saver.history(thread)</code> after the interrupt. What is stored, and what would you redact?',
            '<strong>Make</strong> <code>create</code> idempotent and repeat section 4 without a checkpointer.',
            '<strong>Add</strong> a <code>max attempts</code> field so validation ends the run with an escalation after 3 proposals instead of hitting the recursion limit.',
        ],
        'code': [
            tested('minigraph.py: state graph runtime', 'agent_graph/minigraph.py'),
            tested('onboard.py: the onboarding agent', 'agent_graph/onboard.py'),
            tested('graph_lab.py', 'agent_graph/graph_lab.py', 'agent_graph/graph_lab'),
            tested('test_graph.py', 'agent_graph/test_graph.py'),
            snippet('The same agent in LangGraph (untested)', LANGGRAPH, 'python', 'untested'),
            snippet('A single-loop tool agent in LangChain (untested)', LANGCHAIN, 'python', 'untested'),
        ],
        'verify': ul('Bad first proposal: propose runs twice.', 'Interrupt: 4 checkpoints, 0 tables until approval.',
                     'Crash with checkpointer: create 1x; without: 2x.', 'Recursion limit 10 stops the run with 0 tables.'),
        'extend': ul('Persist checkpoints to SQLite with the standard library and resume in a new process.', 'Stream node names as they finish to show progress.'),
    },
    'scenarios': [
        {'id': 'sc-approval', 'title': 'Approvals that blocked a worker', 'industry': 'Banking', 'kind': 'Human in the loop', 'context': 'A schema-change agent waited for approvals inside a running process.', 'architecture': 'Hand-written loop polling for approval.', 'volume': '50 changes a week.',
         'problem': 'Workers held for hours; restarts lost pending approvals.', 'symptoms': ul('Stuck processes.', 'Lost requests after deploys.'), 'impact': 'Changes requested twice.',
         'investigation': ol('Map where state lives.', 'Check restart behaviour.'), 'root_cause': 'State lived in process memory.', 'mitigation': 'Avoid deploys during business hours.',
         'solution': 'State graph with a database checkpointer; approval node interrupts; approval UI resumes the thread.',
         'steps': ol('Graph.', 'Persistent saver.', 'Resume API.'),
         'code': snippet('Resume after approval (untested)', '''@app.post("/approvals/{thread_id}")
def decide(thread_id: str, decision: str):
    config = {"configurable": {"thread_id": thread_id}}
    return graph.invoke(Command(resume=decision), config)''', 'python', 'untested'),
         'alternatives': ul('Queue-based workflow engine.'), 'tradeoffs': 'Checkpoint storage.', 'validation': 'Restart mid-approval and resume.', 'monitoring': 'Pending interrupts by age.',
         'interview': '"Waiting for a person is a state, not a sleeping process."'},
        {'id': 'sc-dup', 'title': 'The duplicate table', 'industry': 'Energy', 'kind': 'Recovery', 'context': 'An onboarding agent retried whole runs after failures.', 'architecture': 'No checkpoints.', 'volume': '200 onboardings.',
         'problem': 'Duplicate tables and catalog entries.', 'symptoms': ul('Tables with _1 suffix.', 'Two catalog entries.'), 'impact': 'Confused consumers.',
         'investigation': ol('Trace retries.', 'Find side effects before failure point.'), 'root_cause': 'Retries repeated completed side effects.', 'mitigation': 'Manual cleanup.',
         'solution': 'Checkpoint after each node, resume rather than restart, and make create and register idempotent.',
         'steps': ol('Checkpointer.', 'Idempotent nodes.', 'Resume on retry.'),
         'code': snippet('Idempotent create node (untested)', '''def create(state):
    spark.sql(f"CREATE TABLE IF NOT EXISTS {state['table']} ({ddl(state['schema'])}) USING DELTA")
    return {"log": [f"ensured {state['table']}"]}''', 'python', 'untested'),
         'alternatives': ul('Orchestrator retries per task.'), 'tradeoffs': 'Checkpoint cost.', 'validation': 'Fault injection.', 'monitoring': 'Side-effect counts per run.',
         'interview': '"Resume, do not restart; and make every side effect idempotent anyway."'},
        {'id': 'sc-overframework', 'title': 'A framework for one tool', 'industry': 'Media', 'kind': 'Selection', 'context': 'A team adopted a full agent framework for a single lookup tool.', 'architecture': 'Graph with five nodes for one call.', 'volume': 'Low.',
         'problem': 'Upgrades broke the app twice; debugging was hard.', 'symptoms': ul('Stack traces deep in framework code.', 'Version conflicts.'), 'impact': 'Slow changes.',
         'investigation': ol('List features actually used.', 'Compare with a plain loop.'), 'root_cause': 'Framework features unused.', 'mitigation': 'Pin versions.',
         'solution': 'Replace with a plain tool-calling loop; keep business logic in functions so a framework can be added later if needs grow.',
         'steps': ol('Extract functions.', 'Plain loop.', 'Tests.'),
         'code': snippet('Plain tool loop (untested)', '''for _ in range(8):
    reply = model.respond(messages, tools=TOOLS)
    if not reply.tool_calls:
        break
    messages += [reply] + [run_tool(c) for c in reply.tool_calls]''', 'python', 'untested'),
         'alternatives': ul('Framework\'s simplest agent API.'), 'tradeoffs': 'Hand-written tracing.', 'validation': 'Same eval results.', 'monitoring': 'Error rates.',
         'interview': '"Use a framework for what it gives you: persistence, branching, tracing. Not for one call."'},
    ],
    'questions': [
        Q(1, 'E', 'diff', 'Conceptual', 'What does LangGraph add over LangChain\'s building blocks?', 'Control flow.', 'Agents as graphs over shared state with explicit edges, checkpoints, interrupts and threads.', 'Foundations.', 'Better models.', 'Treating them as the same.', 'Graph and persistence.'),
        Q(2, 'E', 'reducer', 'Conceptual', 'What is a reducer in a state graph?', 'Merge rule.', 'The rule for merging a node\'s update into a state field, such as append for messages.', 'State.', 'A model call.', 'Overwriting lists.', 'Merge rule.'),
        Q(3, 'E', 'cond', 'Multiple choice', 'What makes the validation loop possible?', 'Routing.', 'A conditional edge that routes back to propose when problems exist.', 'Graphs.', 'A recursion limit.', 'Hidden loops.', 'Conditional edge.', '#lab',
          options=['A conditional edge from validate', 'A reducer on log', 'The checkpointer', 'The recursion limit'], answer=0),
        Q(4, 'E', 'thread', 'Conceptual', 'What is a thread id used for?', 'Identity.', 'It names a run\'s checkpoint history so it can be resumed later.', 'Persistence.', 'Parallelism.', 'Reusing ids across users.', 'Resume key.'),
        Q(5, 'I', 'interrupt', 'Scenario', 'How does the run pause for approval without holding a process?', 'Checkpoint.', 'The node raises an interrupt; state and the pending node are saved; a later invoke with the answer resumes on the same thread.', 'HITL.', 'Sleep in node.', 'Polling loops.', 'Interrupt and resume.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Wire a conditional edge from validate in the lab runtime.', 'Mapping.', "g.add_conditional_edges('validate', lambda s: 'ok' if not s['problems'] else 'retry',\n                        {'ok': 'approve', 'retry': 'propose'})", 'Graphs.', 'If inside node.', 'Routing in nodes.', 'Router function.', '#lab',
          output='path: profile -> propose -> validate -> propose -> validate -> approve -> create -> register'),
        Q(7, 'I', 'recovery', 'Debugging', 'After a crash, a retry created a second table. Why and how to fix?', 'Restart.', 'The retry restarted from START; resume from the checkpoint instead and make create idempotent.', 'Recovery.', 'Delete duplicates.', 'Restart on failure.', 'Resume plus idempotency.', '#lab'),
        Q(8, 'I', 'rerun', 'Conceptual', 'In LangGraph a resumed node runs again from its start. What follows?', 'Repeatable.', 'Code before interrupt() in that node must be safe to repeat; put side effects after the interrupt or in later nodes.', 'Semantics.', 'Node continues mid-function.', 'Side effects before interrupt.', 'Idempotent prefix.', '#concepts'),
        Q(9, 'A', 'limit', 'Scenario', 'A proposer never passes validation. What should the graph do?', 'Bounded.', 'Count attempts in state and route to an escalation node after N; keep the recursion limit as a backstop.', 'Design.', 'Raise limit.', 'Relying on the limit alone.', 'Explicit attempt cap.', '#lab'),
        Q(10, 'A', 'saver', 'Configuration', 'What changes moving from an in-memory to a production checkpointer?', 'Durability.', 'A database-backed saver, retention and deletion policy, access control on checkpoint data, and thread naming.', 'Operations.', 'Nothing.', 'Memory savers in production.', 'Durable and governed.', '#concepts'),
        Q(11, 'A', 'select', 'Technology selection', 'When is a plain tool loop better than a graph framework?', 'Simplicity.', 'Single loop, few tools, no approvals or long-running threads, and a team wanting minimal dependencies.', 'Selection.', 'Never.', 'Framework by default.', 'Fit to needs.', '#concepts'),
        Q(12, 'A', 'logic', 'Architecture design', 'How do you keep framework lock-in low?', 'Thin layer.', 'Business logic in plain functions and modules, nodes as thin wrappers, tests on functions, pinned versions.', 'Design.', 'Write everything in the framework.', 'Logic inside framework callbacks.', 'Thin orchestration.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a production onboarding agent for 500 tables a month.', 'End to end.', 'Graph with profile, propose, validate (attempt cap), approval interrupt, idempotent create and register; database checkpointer; approval UI resuming threads; traces; orchestrator triggering runs; retention for checkpoints.', 'Synthesis.', 'Single script.', 'No persistence.', 'Graph plus governance.', '#concepts'),
        Q(14, 'X', 'orchestrator', 'Technology selection', 'Airflow or an agent graph for onboarding?', 'Both.', 'Airflow schedules and retries the job; the agent graph handles model-driven branching and approvals inside it.', 'Selection.', 'One replaces the other.', 'Agents as schedulers.', 'Layered.', '#concepts'),
        Q(15, 'X', 'govern', 'Open-ended', 'What governance applies to checkpoint stores?', 'Data.', 'They hold prompts, tool outputs and personal data: classify, encrypt, restrict access, set retention, and include in deletion requests.', 'Governance.', 'None.', 'Ignoring checkpoints.', 'Treat as data.', '#concepts'),
    ],
    'mistakes': [
        M('Restarting instead of resuming', 'Simple retry.', 'Repeated side effects.', 'Resume from checkpoint.', 'Pure read-only graphs.'),
        M('Side effects before an interrupt', 'Natural ordering.', 'Repeated on resume.', 'Side effects after approval.', 'Idempotent calls.'),
        M('In-memory checkpointer in production', 'Default in examples.', 'Lost threads on restart.', 'Database saver.', 'Tests.'),
        M('Relying on the recursion limit', 'It stops loops.', 'Errors instead of escalations.', 'Attempt caps in state.', 'Backstop.'),
        M('Framework for a single call', 'Popularity.', 'Complexity without benefit.', 'Plain loop.', 'Expected growth.')],
    'decision': {'intro': 'Which approach for an agent?', 'rows': [
        ('One tool loop, few tools', 'Plain loop or LangChain\'s standard agent', 'Least machinery.'),
        ('Branches, retries, approvals', 'State graph (LangGraph)', 'Explicit control flow.'),
        ('Long-running or resumable runs', 'Graph with database checkpointer', 'Durable threads.'),
        ('Scheduled batch of agent runs', 'Orchestrator triggering graphs', 'Scheduling plus agency.'),
        ('Strict audit requirements', 'Graph plus traces and versioned state', 'Reconstructable runs.')]},
    'assessment': {
        'quiz': [
            Z('Loop', 'How many times did propose run for the bad first proposal?', ['2', '1', '3', '10'], 'One retry.'),
            Z('Interrupt', 'Tables created while waiting for approval?', ['0', '1', '2', '4'], 'Paused before create.'),
            Z('Saver', 'Create calls when resuming from a checkpoint after the crash?', ['1', '2', '0', '3'], 'Only register reran.'),
            Z('NoSaver', 'Create calls when restarting without a checkpointer?', ['2', '1', '0', '3'], 'Everything reran.'),
            Z('Limit', 'Tables created when the recursion limit stopped the run?', ['0', '1', '10', '2'], 'Stopped before approval.'),
            Z('Reducer', 'Reducer used for the log field?', ['append', 'replace', 'max', 'none'], 'Logs accumulate.')],
        'assignment': '<p>Draw an agent from your work as a state graph: nodes, edges, conditional routes, state fields with reducers, where interrupts go, and which nodes have side effects. Mark how each side effect is made idempotent and where checkpoints are stored.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: graph 3, state 2, interrupts 2, side effects and checkpoints 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['LangChain: building blocks and a standard agent.', 'LangGraph: graphs, state, checkpoints, interrupts.', 'Conditional edges create loops.', 'Resume, do not restart.', 'Resumed nodes rerun from the start.', 'Keep logic outside the framework.'],
        'terms': [('Node', 'A step function.'), ('Edge', 'What runs next.'), ('Reducer', 'Merge rule for state.'), ('Checkpointer', 'Saves state per step.'), ('Interrupt', 'Pause for input.')],
        'configs': [('reducers', 'StateGraph', 'Field merge rules'), ('checkpointer', 'compile', 'Persistence'), ('limit', 'compile', 'Recursion limit'), ('thread', 'invoke', 'Run identity')],
        'practices': ['Durable checkpointer.', 'Side effects after approval.', 'Attempt caps.', 'Thin framework layer.'],
        'talking': ['Waiting is a state.', 'Resume, do not restart.', 'Frameworks for persistence and branching.']},
    'references': [
        {'title': 'LangGraph on GitHub', 'url': 'https://github.com/langchain-ai/langgraph', 'version': '1.x', 'note': 'Source, docs links and examples.'},
        {'title': 'LangChain on GitHub', 'url': 'https://github.com/langchain-ai/langchain', 'version': '1.x', 'note': 'Building blocks and agents.'},
        {'title': 'LangChain documentation', 'url': 'https://docs.langchain.com/', 'version': 'current', 'note': 'LangChain and LangGraph guides, including interrupts and persistence.'},
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'When frameworks help and when to start simple.'}],
}
