"""Chapter: Multi-agent systems (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/multi_agent (Python standard library,
seeded simulations). Framework examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'multi-agent-systems',
    'title': 'Multi-Agent Systems: Patterns, Costs and Failure Modes',
    'description': 'Measure what orchestrator-worker designs buy in latency and cost in tokens, and how errors '
                   'compound, conflict and get lost.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Agent behaviour simulated with seeded stand-ins.',
    'lab_minutes': 40,
    'prerequisites': ['Agent frameworks and handoffs (previous chapters).', 'Basic probability.'],
    'objectives': [
        'Name the main multi-agent patterns: orchestrator-workers, pipeline, handoff, blackboard and voting.',
        'Quantify the latency and token trade-off of parallel workers.',
        'Explain error compounding and place verifiers between stages.',
        'Prevent conflicting writes with ownership and design summaries that do not drop findings.',
        'Judge when voting helps and when correlated errors cancel its benefit.',
    ],
    'why': '<p>Multi-agent systems split work across several model-driven agents. They can finish faster, keep each agent\'s context small and add independent checks. They also add coordination: work must be divided, results merged, conflicts prevented and errors stopped from flowing downstream. Many multi-agent failures are coordination failures rather than model failures.</p>'
           '<p>The lab runs a data quality sweep of 24 tables at Corvane Engineering. One agent takes 8 minutes and 110,600 tokens; eight workers take 1.4 minutes but 137,300 tokens, because each worker learns the shared context again. A chain of five 95%-reliable agents succeeds 78% of the time; verifiers between stages lift it to 94%. Splitting by issue type had 17 tables written by more than one worker; splitting by table had none. A two-finding summary limit let only 25% of issues reach the orchestrator. Five voting agents reached 94% when errors were independent, 85% when they shared a blind spot.</p>',
    'roles': ['Data Architect', 'AI Application Developer', 'ML Engineer', 'Platform Engineer'],
    'outcomes': ['A pattern selection guide.', 'Quantified trade-offs.', 'Coordination rules for production.'],
    'concepts': {
        'simple': ul(
            '<strong>Orchestrator-workers</strong>: a lead agent splits a task, workers do parts in parallel, the lead merges.',
            '<strong>Pipeline</strong>: agents in sequence, each transforming the previous output.',
            '<strong>Blackboard</strong>: agents read and write a shared workspace and pick up work from it.',
            '<strong>Voting</strong>: several agents answer independently; the majority wins.',
            '<strong>Ownership</strong>: each resource (table, file, ticket) has exactly one agent allowed to write it at a time.'),
        'intermediate': '''
<p><strong>Latency versus tokens.</strong> Parallel workers cut wall-clock time almost linearly (8.0 to 1.4 minutes with eight workers). Tokens do not fall the same way: every worker carries instructions and must learn shared context (conventions, lineage, owners). With few workers, smaller contexts save tokens; with many, duplicated setup dominates. Fan out for latency or breadth, not to save money.</p>
<p><strong>Compounding.</strong> Success multiplies along a chain: 0.95 to the fifth power is about 0.77. A verifier after each stage that catches 80% of failures and triggers one redo raised five-stage success to 94% for about one extra stage run per task.</p>
<p><strong>Summaries are lossy interfaces.</strong> Workers return summaries so the orchestrator\'s context stays small. A fixed limit of findings per worker silently drops the rest: at two per worker, 25% of issues arrived. Size summaries from the expected volume, or return structured results to a store and pass references.</p>''',
        'advanced': '''
<p><strong>Divide by ownership.</strong> Split work along resource boundaries (by table, by domain, by partition) so no two agents write the same thing. Splitting by skill or issue type sounds natural but leads to concurrent writes. Where overlap is unavoidable, use leases or locks with expiry, optimistic concurrency (version checks), or route writes through a single writer.</p>
<p><strong>Voting and correlation.</strong> Majority voting helps only if errors are independent. Agents using the same model, prompt and data share blind spots; in the lab a 15% shared blind spot cut the five-agent gain from 15 points to 5. Diversity (different models, prompts, tools or evidence) matters more than count.</p>
<p><strong>Blackboards.</strong> A shared store (a table of tasks and findings) decouples agents: they claim tasks, write results and leave an audit trail. It also gives you a natural place for ownership, retries and monitoring.</p>
<p><strong>Termination.</strong> Multi-agent loops can bounce work between agents. Give each task a budget, a hop limit and an explicit owner for the final answer.</p>''',
        'architect': '''
<p><strong>Use multiple agents when</strong> the work splits into independent parts, breadth or latency matters, separate contexts help (different tools, data or permissions), or an independent check adds real evidence. <strong>Avoid them</strong> when tasks are tightly coupled, the budget is tight, or one well-designed agent suffices.</p>
<p><strong>Interfaces.</strong> Define contracts between agents like APIs: typed inputs and outputs, error codes, size limits and versioning. Most multi-agent bugs are interface bugs.</p>
<p><strong>Observability and cost.</strong> Trace across agents with one run id, record per-agent tokens and latency, and set per-run budgets. Review the topology like a distributed system: fan-out, retries, timeouts and backpressure all apply.</p>''',
    },
    'diagrams': [
        {'id': 'patterns', 'title': 'Multi-agent patterns',
         'caption': 'Orchestrator-workers, pipeline with verifiers, and a blackboard.',
         'svg': '''<svg viewBox="0 0 680 200" role="img" aria-labelledby="ma-t ma-d" class="dg">
<title id="ma-t">Multi-agent patterns</title>
<desc id="ma-d">Left: an orchestrator fans out to three workers and merges their results. Middle: a pipeline of agents with a verifier between each stage. Right: agents claim tasks from and write findings to a shared blackboard table.</desc>
<rect class="dg-acc" x="10" y="15" width="150" height="30"/><text class="dg-txt" x="20" y="35">orchestrator</text>
<rect class="dg-box" x="10" y="80" width="45" height="30"/><text class="dg-txt" x="15" y="100">w1</text>
<rect class="dg-box" x="62" y="80" width="45" height="30"/><text class="dg-txt" x="67" y="100">w2</text>
<rect class="dg-box" x="115" y="80" width="45" height="30"/><text class="dg-txt" x="120" y="100">w3</text>
<line class="dg-line" x1="85" y1="45" x2="32" y2="80"/><line class="dg-line" x1="85" y1="45" x2="85" y2="80"/><line class="dg-line" x1="85" y1="45" x2="137" y2="80"/>
<rect class="dg-acc" x="10" y="145" width="150" height="30"/><text class="dg-txt" x="20" y="165">merge</text>
<rect class="dg-box" x="210" y="20" width="90" height="30"/><text class="dg-txt" x="220" y="40">agent A</text>
<rect class="dg-acc" x="210" y="65" width="90" height="26"/><text class="dg-txt" x="220" y="83">verify</text>
<rect class="dg-box" x="210" y="106" width="90" height="30"/><text class="dg-txt" x="220" y="126">agent B</text>
<rect class="dg-acc" x="210" y="150" width="90" height="26"/><text class="dg-txt" x="220" y="168">verify</text>
<rect class="dg-acc" x="380" y="70" width="140" height="60"/><text class="dg-txt" x="392" y="96">blackboard</text><text class="dg-mut" x="392" y="116">tasks, owners</text>
<rect class="dg-box" x="560" y="20" width="100" height="30"/><text class="dg-txt" x="570" y="40">agent X</text>
<rect class="dg-box" x="560" y="85" width="100" height="30"/><text class="dg-txt" x="570" y="105">agent Y</text>
<rect class="dg-box" x="560" y="150" width="100" height="30"/><text class="dg-txt" x="570" y="170">agent Z</text>
<line class="dg-line" x1="520" y1="100" x2="560" y2="35"/><line class="dg-line" x1="520" y1="100" x2="560" y2="100"/><line class="dg-line" x1="520" y1="100" x2="560" y2="165"/></svg>'''},
        {'id': 'tradeoff', 'title': 'Workers: minutes and tokens',
         'caption': '24 tables, seeded costs.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Latency and token trade-off</title>
<desc id="mt-d">One agent 8.0 minutes and 110,600 tokens. Two workers 4.4 minutes and 104,300. Four workers 2.4 minutes and 109,900. Eight workers 1.4 minutes and 137,300 tokens.</desc>
<text class="dg-txt" x="10" y="30">one agent</text><rect class="dg-box" x="170" y="18" width="320" height="16"/><text class="dg-mut" x="500" y="30">8.0 min, 110,600 tok</text>
<text class="dg-txt" x="10" y="62">2 workers</text><rect class="dg-box" x="170" y="50" width="176" height="16"/><text class="dg-mut" x="500" y="62">4.4 min, 104,300 tok</text>
<text class="dg-txt" x="10" y="94">4 workers</text><rect class="dg-box" x="170" y="82" width="96" height="16"/><text class="dg-mut" x="500" y="94">2.4 min, 109,900 tok</text>
<text class="dg-txt" x="10" y="126">8 workers</text><rect class="dg-acc" x="170" y="114" width="56" height="16"/><text class="dg-mut" x="500" y="126">1.4 min, 137,300 tok</text></svg>'''},
    ],
    'lab': {
        'goal': 'Quantify five multi-agent trade-offs: fan-out latency and tokens, compounding errors, write conflicts, summary loss and voting under correlation.',
        'setup': '<p>Python 3.10 or later, standard library only. Token and time costs are constants at the top of <code>multiagent.py</code>; every agent pays <code>SETUP</code> tokens to learn shared context. Reliability, verification and voting use seeded Monte Carlo trials. The numbers illustrate shapes; replace the constants with your own measurements.</p>',
        'steps': [
            '<strong>Run</strong> <code>python multiagent_lab.py</code>. At how many workers would you stop, and why?',
            '<strong>Halve</strong> <code>SETUP</code>. Where does the token curve now turn upward?',
            '<strong>Change</strong> the verifier catch rate to 0.5. How much of the benefit remains?',
            '<strong>Replace</strong> the findings limit with "return a reference to a findings table" and explain the effect on recall.',
        ],
        'code': [
            tested('multiagent.py: simulations', 'multi_agent/multiagent.py'),
            tested('multiagent_lab.py', 'multi_agent/multiagent_lab.py', 'multi_agent/multiagent_lab'),
            tested('test_multiagent.py', 'multi_agent/test_multiagent.py'),
        ],
        'verify': ul('8 workers: 1.4 minutes, 137,300 tokens versus 8.0 and 110,600.', 'Five stages: 78% end to end, 94% with verifiers.',
                     'By table: 0 shared writes; by issue type with 4 workers: 17.', 'Votes: 94% independent, 85% with a shared blind spot.'),
        'extend': ul('Add a lease with expiry to the by-type split and count conflicts again.', 'Mix two "models" with different blind spots in the vote and measure the gain.'),
    },
    'scenarios': [
        {'id': 'sc-conflict', 'title': 'Two agents, one table', 'industry': 'Utilities', 'kind': 'Write conflicts', 'context': 'A remediation system had a nulls agent and a duplicates agent.', 'architecture': 'Split by issue type.', 'volume': '400 tables.',
         'problem': 'Both agents rewrote the same tables; one undid the other\'s fix.', 'symptoms': ul('Concurrent MERGE conflicts.', 'Fixes reappearing as issues.'), 'impact': 'Bad data and wasted compute.',
         'investigation': ol('List writers per table.', 'Correlate with conflicts.'), 'root_cause': 'No ownership of tables.', 'mitigation': 'Run agents serially.',
         'solution': 'Assign one owner per table per run via a claim table with leases; other agents file findings for the owner.',
         'steps': ol('Claim table.', 'Lease expiry.', 'Findings queue.'),
         'code': snippet('Claiming a table with a lease (untested)', '''UPDATE agent_claims
SET owner = :agent, lease_until = current_timestamp() + INTERVAL 15 MINUTES
WHERE table_name = :table
  AND (owner IS NULL OR lease_until < current_timestamp())''', 'sql', 'untested'),
         'alternatives': ul('Single writer agent.'), 'tradeoffs': 'Less parallelism per table.', 'validation': 'Zero multi-writer tables.', 'monitoring': 'Lease expiries and conflicts.',
         'interview': '"Divide agent work by ownership, not by skill."'},
        {'id': 'sc-chain', 'title': 'The five-agent pipeline', 'industry': 'Finance', 'kind': 'Compounding', 'context': 'Extract, classify, reconcile, explain and report agents in sequence.', 'architecture': 'Pipeline without checks.', 'volume': '10,000 items a month.',
         'problem': 'One in five reports had an error.', 'symptoms': ul('Errors traced to early stages.', 'Each stage looked fine alone.'), 'impact': 'Manual review of everything.',
         'investigation': ol('Measure per-stage accuracy.', 'Multiply.'), 'root_cause': 'Compounding of small stage error rates.', 'mitigation': 'Manual checks.',
         'solution': 'Deterministic validators after each stage (schemas, totals, reconciliation checks) with redo on failure; merge stages where possible.',
         'steps': ol('Stage metrics.', 'Validators.', 'Fewer stages.'),
         'code': snippet('Validator between stages (untested)', '''out = classify_agent.run(batch)
problems = check_schema(out, ClassifiedItem) + check_totals(out, batch)
if problems:
    out = classify_agent.run(batch, feedback=problems)''', 'python', 'untested'),
         'alternatives': ul('One agent with tools.'), 'tradeoffs': 'Validator upkeep.', 'validation': 'End-to-end accuracy.', 'monitoring': 'Validator failure rates per stage.',
         'interview': '"Five 95% steps make a 77% system unless you check between them."'},
        {'id': 'sc-vote', 'title': 'Voting that did not help', 'industry': 'Healthcare', 'kind': 'Correlation', 'context': 'Three agents voted on data classification labels.', 'architecture': 'Same model and prompt, temperature varied.', 'volume': '50,000 columns.',
         'problem': 'Accuracy barely rose; cost tripled.', 'symptoms': ul('Agents agree when wrong.', 'Same errors on same columns.'), 'impact': 'Cost without gain.',
         'investigation': ol('Measure error overlap.', 'Compare with independence.'), 'root_cause': 'Correlated errors from identical setup.', 'mitigation': 'Single agent.',
         'solution': 'Diversify evidence: one agent reads names, one samples values, one checks lineage; tie-breaks go to people.',
         'steps': ol('Error overlap.', 'Diverse agents.', 'Escalation.'),
         'code': snippet('Diverse evidence voting (untested)', '''votes = [name_agent.label(col), sample_agent.label(col, sample(col)), lineage_agent.label(col, lineage(col))]
label, count = Counter(votes).most_common(1)[0]
return label if count >= 2 else escalate(col, votes)''', 'python', 'untested'),
         'alternatives': ul('Deterministic classifiers plus one agent.'), 'tradeoffs': 'More tooling.', 'validation': 'Accuracy and overlap.', 'monitoring': 'Disagreement rate.',
         'interview': '"Votes count only if voters can be wrong in different ways."'},
    ],
    'questions': [
        Q(1, 'E', 'patterns', 'Conceptual', 'Name four multi-agent patterns.', 'Shapes.', 'Orchestrator-workers, pipeline, handoff, blackboard (and voting).', 'Foundations.', 'Only one pattern.', 'Mixing patterns blindly.', 'Patterns.'),
        Q(2, 'E', 'latency', 'Conceptual', 'What do parallel workers mainly buy?', 'Time.', 'Lower latency and breadth; tokens often rise.', 'Trade-offs.', 'Lower cost.', 'Fan-out to save money.', 'Latency.', '#lab'),
        Q(3, 'E', 'compound', 'Multiple choice', 'Five stages at 95% each succeed end to end about how often?', 'Multiply.', 'About 77%.', 'Compounding.', '95%.', 'Ignoring compounding.', '0.95^5.', '#lab',
          options=['About 77%', '95%', '50%', '99%'], answer=0),
        Q(4, 'E', 'owner', 'Conceptual', 'What is resource ownership in a multi-agent system?', 'One writer.', 'Each resource has exactly one agent allowed to write it at a time.', 'Coordination.', 'Shared writes.', 'No owners.', 'Single writer.'),
        Q(5, 'I', 'tokens', 'Scenario', 'Why did eight workers use more tokens than one agent?', 'Setup.', 'Each worker paid to learn shared context and carried its own instructions; savings from smaller contexts no longer covered that.', 'Cost.', 'Bug.', 'Assuming parallel is cheaper.', 'Duplicated setup.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute end-to-end success of a chain analytically, with and without a verifier that triggers one redo.', 'Probability.', "def chain(stages, r, catch=0.0):\n    per_stage = r + (1 - r) * catch * r\n    return per_stage ** stages\n\nprint(round(chain(5, .95), 3), round(chain(5, .95, .8), 3))", 'Compounding.', 'Average instead of product.', 'Adding probabilities.', 'Product of stages.', '#lab',
          output='0.774 0.941'),
        Q(7, 'I', 'summary', 'Scenario', 'An orchestrator misses issues found by workers. Why?', 'Limit.', 'Workers\' summaries were capped; findings beyond the cap never arrived. Write full results to a store and pass references.', 'Interfaces.', 'Model forgot.', 'Fixed-size summaries.', 'Lossy interface.', '#lab'),
        Q(8, 'I', 'split', 'Scenario', 'How should 400 table fixes be divided among agents?', 'Ownership.', 'By table or domain, so each table has one writer; findings for other tables go to the owner.', 'Coordination.', 'By issue type.', 'Overlapping splits.', 'By resource.', '#lab'),
        Q(9, 'A', 'vote', 'Scenario', 'Five voting agents gained only 5 points. What do you change?', 'Diversity.', 'Diversify models, prompts or evidence so errors are less correlated; measure overlap; escalate ties.', 'Voting.', 'Add more agents.', 'More of the same.', 'Independent errors.', '#lab'),
        Q(10, 'A', 'blackboard', 'Architecture design', 'Design a blackboard for an agent fleet.', 'Shared store.', 'A tasks table with status, owner, lease, attempts and results; agents claim with conditional updates; findings table; monitoring on age and retries.', 'Patterns.', 'Message chat between agents.', 'No leases.', 'Task table.', '#concepts'),
        Q(11, 'A', 'termination', 'Debugging', 'Two agents keep handing a task back and forth. Fix it.', 'Limits.', 'Hop limit, owner for the final answer, budgets per task, and a rule that returns to a person after N handoffs.', 'Termination.', 'Raise budget.', 'Unbounded handoffs.', 'Hop limit.', '#concepts'),
        Q(12, 'A', 'when', 'Technology selection', 'When is a single agent better than many?', 'Coupling.', 'Tightly coupled tasks, tight budgets, small scope, or when coordination costs exceed parallel gains.', 'Selection.', 'Never.', 'Multi-agent by default.', 'Fit.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a multi-agent data quality platform for 2,000 tables.', 'System.', 'Orchestrator partitions by domain; workers own tables via leases; findings to a table; deterministic validators; verifier agents with different evidence; budgets; traces with run ids; escalation.', 'Synthesis.', 'One big agent.', 'No ownership or verification.', 'Owned, verified, observed.', '#concepts'),
        Q(14, 'X', 'interfaces', 'Open-ended', 'Why treat agent-to-agent messages like APIs?', 'Contracts.', 'Typed schemas, size limits, error codes and versions prevent the interface bugs that cause most multi-agent failures.', 'Design.', 'Free text is fine.', 'Unversioned messages.', 'Contracts.', '#concepts'),
        Q(15, 'X', 'budget', 'Scenario', 'Finance asks why the multi-agent sweep costs 25% more than the old agent. Answer.', 'Trade-off.', 'It cuts latency from 8 to 1.4 minutes; tokens rose from duplicated setup. Options: fewer workers (2 or 4 were cheaper), shared cached context, or accept cost for speed.', 'Communication.', 'Hide cost.', 'No cost model.', 'Quantified choice.', '#lab'),
    ],
    'mistakes': [
        M('Splitting by skill', 'Natural to describe.', 'Concurrent writes.', 'Split by ownership.', 'Read-only work.'),
        M('Long unchecked chains', 'Each stage looks fine.', 'Compounded errors.', 'Validators and fewer stages.', 'Reversible outputs.'),
        M('Fixed-size summaries', 'Keeps context small.', 'Lost findings.', 'Results in a store, references in messages.', 'Bounded findings.'),
        M('Voting with identical agents', 'Easy to add.', 'Correlated errors.', 'Diverse evidence.', 'Sampling-only noise.'),
        M('Fan-out to save money', 'Assumed efficiency.', 'Higher tokens.', 'Fan out for latency or breadth.', 'Very long single contexts.')],
    'decision': {'intro': 'Which multi-agent pattern?', 'rows': [
        ('Independent parts, latency matters', 'Orchestrator-workers split by ownership', 'Parallel without conflicts.'),
        ('Sequential transformations', 'Pipeline with validators', 'Stops compounding.'),
        ('Many agents, dynamic work', 'Blackboard with leases', 'Decoupled and auditable.'),
        ('High-stakes labels', 'Voting with diverse evidence', 'Independent errors.'),
        ('Coupled, small tasks', 'Single agent', 'No coordination cost.')]},
    'assessment': {
        'quiz': [
            Z('Lat', 'Minutes for eight workers?', ['1.4', '8.0', '4.4', '2.4'], 'Parallel.'),
            Z('Tok', 'Tokens for eight workers?', ['137,300', '110,600', '104,300', '73,300'], 'Duplicated setup.'),
            Z('Chain', 'Five-stage success with verifiers?', ['94%', '78%', '99%', '66%'], 'Redo on catch.'),
            Z('Conf', 'Multi-writer tables when split by table?', ['0', '4', '12', '17'], 'Ownership.'),
            Z('Sum', 'Issues reaching the orchestrator at 2 findings per worker?', ['25%', '50%', '75%', '100%'], 'Lossy summaries.'),
            Z('Vote', 'Five-agent vote with a 15% shared blind spot?', ['85%', '94%', '80%', '90%'], 'Correlation.')],
        'assignment': '<p>Propose a multi-agent design for a task in your organisation. Justify the pattern, define ownership and interfaces, place validators, estimate latency and tokens against a single agent, and state how you will measure error correlation.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: pattern 2, ownership and interfaces 3, validators 2, estimates and measurement 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Fan out for latency, not cost.', 'Errors compound; verify between stages.', 'Split by ownership.', 'Summaries lose data; pass references.', 'Votes need independent errors.', 'Treat agent messages as APIs.'],
        'terms': [('Orchestrator', 'Lead agent that splits and merges.'), ('Blackboard', 'Shared task and findings store.'), ('Lease', 'Time-limited ownership claim.'), ('Compounding', 'Product of stage success rates.'), ('Correlated error', 'Agents fail together.')],
        'configs': [('SETUP', 'multiagent.py', 'Per-agent shared-context tokens'), ('verify', 'chain', 'Verifier catch rate'), ('limit', 'summary_recall', 'Findings per summary'), ('shared_blind_spot', 'vote', 'Correlated error share')],
        'practices': ['Ownership by resource.', 'Validators between stages.', 'Diverse voters.', 'One run id across agents.'],
        'talking': ['Coordination is the hard part.', 'Five 95% steps make 77%.', 'Diversity beats count.']},
    'references': [
        {'title': 'Anthropic: How we built our multi-agent research system', 'url': 'https://www.anthropic.com/engineering/multi-agent-research-system', 'version': '2025', 'note': 'Orchestrator-workers in production, token costs and coordination.'},
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Orchestrator-workers and evaluator patterns.'},
        {'title': 'Cemri et al.: Why Do Multi-Agent LLM Systems Fail?', 'url': 'https://arxiv.org/abs/2503.13657', 'version': '2025', 'note': 'Taxonomy of multi-agent failure modes.'},
        {'title': 'Wu et al.: AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation', 'url': 'https://arxiv.org/abs/2308.08155', 'version': '2023', 'note': 'Conversation-based multi-agent framework.'}],
}
