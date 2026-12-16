"""Chapter: Dependency discovery and migration waves (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/waves (pure Python). Calder Mutual is
fictional; sizes are illustrative.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'dependency-discovery-waves',
    'title': 'Dependency Discovery and Migration Waves: Lineage, Cycles and Wave Planning',
    'description': 'Discovering lineage from ETL scripts and query logs, finding tables that must move together, '
                   'and planning size-limited waves in dependency order.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). The parser is a teaching regex, not a full SQL parser.',
    'lab_minutes': 40,
    'prerequisites': ['Migration strategies and how to choose (this module).', 'Directed graphs and topological order (basic).'],
    'objectives': [
        'Discover lineage from ETL code and from query logs, and explain what each misses.',
        'Find groups of tables that must migrate together using strongly connected components.',
        'Plan waves in dependency order with a size limit per wave.',
        'Decide when each report or extract can be repointed.',
        'Handle oversized groups and hidden contracts.',
    ],
    'why': '<p>Calder Mutual\'s first wave plan was a list of tables sorted by schema. It would have moved the claims fact table without the adjustments table it reads from and writes to, and nobody knew the actuarial team read a staging table directly.</p>'
           '<p>The lab parses 10 scripts into 17 lineage edges between 15 tables. Tarjan\'s algorithm finds one group, fact_claims and claims_adjust, that must move together. With a 40,000 GB limit, the 86,701 GB estate falls into three waves in dependency order. The query logs show four readers, all of which can be repointed only after wave 3, and three hidden contracts on intermediate tables. With a 30,000 GB limit the plan fails, because the 30,800 GB group no longer fits in one wave.</p>',
    'roles': ['Data Architect', 'Migration Lead', 'Data Engineer'],
    'outcomes': ['A lineage graph.', 'A wave plan.', 'A repointing schedule.'],
    'concepts': {
        'simple': ul(
            '<strong>Lineage</strong>: which tables feed which. You need it to move things in the right order.',
            '<strong>Two sources</strong>: ETL code shows what writes what; query logs show who reads what, including reports and people.',
            '<strong>A wave</strong> is a batch of tables and jobs migrated and cut over together.',
            '<strong>Dependency order</strong>: a table moves in the same wave as its upstream tables or later, never earlier.'),
        'intermediate': '''
<p><strong>Discover from code, then confirm from logs.</strong> Parsing scripts finds INSERT, MERGE and SELECT relationships, but misses dynamic SQL, views, stored procedures that build table names, and every reader outside the ETL. Query logs (Oracle AWR or audit trails, Teradata DBQL, SQL Server Query Store) show actual reads over a period; 90 days catches monthly and quarterly jobs, but not annual ones.</p>
<p><strong>Cycles mean "move together".</strong> When two tables feed each other (here, fact_claims reads claims_adjust and claims_adjust reads fact_claims), neither can move first. Tarjan\'s algorithm finds these strongly connected components; condensing them gives a directed acyclic graph that can be ordered.</p>''',
        'advanced': '''
<p><strong>Waves from a topological order.</strong> Walk the condensed graph in topological order and place each group in the earliest wave that is not before its upstream groups and still has room. The limit can be data volume, job count or test effort; the lab uses gigabytes.</p>
<p><strong>Repoint readers last.</strong> A report can move once every table it reads has migrated: the latest wave among its tables. Reports reading many domains wait longest; this is often the real critical path.</p>
<p><strong>Oversized groups.</strong> When a group exceeds the limit, do not just raise the limit. Move its history early as a bulk backfill and keep only the live increment in the cutover wave, or break the cycle by redesigning the job (for example, computing adjustments from a snapshot).</p>''',
        'architect': '''
<p><strong>Hidden contracts are the real risk.</strong> Outside readers of intermediate tables (staging, work tables) mean those tables are de facto interfaces. They must be kept, replaced by a proper product, or retired with the reader\'s owner agreeing. List them before wave 1.</p>
<p><strong>Waves by domain, not only by graph.</strong> Graph order is necessary but not sufficient: teams, test capacity and business calendars (month-end, renewals) also shape waves. Use the graph to check that a domain plan is legal, not to replace it.</p>
<p><strong>Keep lineage alive.</strong> Discovery is not a one-off: re-run it before each wave, because the estate keeps changing during a long migration.</p>''',
    },
    'diagrams': [
        {'id': 'waves', 'title': 'Three waves in dependency order',
         'caption': 'From the lab: 86,701 GB with a 40,000 GB limit; the cycle moves as one group.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="wv-t wv-d" class="dg">
<title id="wv-t">Wave plan</title>
<desc id="wv-d">Wave 1, 37,501 GB: raw sources, customer and policy staging, customer dimension. Wave 2, 17,500 GB: claims staging and policy dimension. Wave 3, 31,700 GB: fact claims with claims adjust, and the marts. Readers are repointed after wave 3.</desc>
<rect class="dg-box" x="10" y="30" width="180" height="120" rx="6"/><rect class="dg-box" x="230" y="30" width="180" height="120" rx="6"/><rect class="dg-acc" x="450" y="30" width="180" height="120" rx="6"/>
<g class="dg-txt"><text x="20" y="52">wave 1 · 37,501 GB</text><text x="240" y="52">wave 2 · 17,500 GB</text><text x="460" y="52">wave 3 · 31,700 GB</text></g>
<g class="dg-mut"><text x="20" y="76">raw sources</text><text x="20" y="96">stg.customer, stg.policy</text><text x="20" y="116">dw.dim_customer</text>
<text x="240" y="76">stg.claims</text><text x="240" y="96">dw.dim_policy</text>
<text x="460" y="76">fact_claims + claims_adjust</text><text x="460" y="96">marts</text><text x="460" y="116">then repoint readers</text></g>
<g class="dg-line"><line x1="190" y1="90" x2="230" y2="90"/><line x1="410" y1="90" x2="450" y2="90"/></g>
<text class="dg-mut" x="10" y="180">upstream before or with downstream · each wave at most 40,000 GB</text></svg>'''},
        {'id': 'sources', 'title': 'Two sources of lineage',
         'caption': 'Scripts show writes; logs show reads, including the ones outside the ETL.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ls-t ls-d" class="dg">
<title id="ls-t">Lineage sources</title>
<desc id="ls-d">ETL scripts produce table-to-table edges. Query logs produce reader-to-table reads. Combined, they reveal hidden contracts such as the actuarial extract reading staging.</desc>
<rect class="dg-box" x="10" y="20" width="200" height="50" rx="6"/><rect class="dg-box" x="10" y="100" width="200" height="50" rx="6"/><rect class="dg-warn" x="400" y="55" width="230" height="60" rx="6"/>
<g class="dg-txt"><text x="20" y="42">ETL scripts</text><text x="20" y="122">query logs (90 days)</text><text x="410" y="80">lineage + hidden contracts</text></g>
<g class="dg-mut"><text x="20" y="60">17 edges, 1 cycle</text><text x="20" y="140">4 readers</text><text x="410" y="100">actuarial extract reads stg.policy</text></g>
<g class="dg-line"><line x1="210" y1="45" x2="400" y2="75"/><line x1="210" y1="125" x2="400" y2="95"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build lineage from scripts and logs, find groups that move together, and plan waves.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python waves_lab.py</code> and read the edges. Which script would a regex parser get wrong in real life?',
            '<strong>Add</strong> a script that writes <code>mart.risk</code> back into <code>dw.dim_customer</code>. What happens to the groups and the waves?',
            '<strong>Lower</strong> the limit to 35,000 GB. How many waves now?',
            '<strong>Fix</strong> the 30,000 GB case by moving 20,000 GB of fact_claims history to wave 1 as a backfill (reduce its size in the wave plan).',
            '<strong>Add</strong> a reader that reads <code>src.ledger_raw</code> only. When can it be repointed?',
            '<strong>Decide</strong> what to do about each hidden contract.',
        ],
        'code': [
            tested('deps.py: parsing, Tarjan, waves', 'waves/deps.py'),
            tested('waves_lab.py', 'waves/waves_lab.py', 'waves/waves_lab'),
            tested('test_deps.py', 'waves/test_deps.py'),
        ],
        'verify': ul('17 edges between 15 tables.', 'One cycle: dw.claims_adjust + dw.fact_claims.', 'Three waves: 37,501, 17,500 and 31,700 GB.', 'The 30,000 GB limit fails on a 30,800 GB group.'),
        'extend': ul('Limit waves by job count as well as size.', 'Export the graph as Graphviz DOT and draw it.'),
    },
    'scenarios': [
        {'id': 'sc-missed', 'title': 'The report nobody listed', 'industry': 'Insurance', 'kind': 'Discovery', 'context': 'Staging was retired after wave 1.', 'architecture': 'Warehouse migration.', 'volume': 'Illustrative.',
         'problem': 'The actuarial extract failed.', 'symptoms': ul('Missing table errors at quarter end.'), 'impact': 'Late reserving figures.',
         'investigation': ol('Searched query logs.'), 'root_cause': 'Lineage from scripts only.', 'mitigation': 'Restored the table.',
         'solution': 'Combine scripts with 90+ days of query logs; list hidden contracts before retiring anything.',
         'steps': ol('Collect logs.', 'Find outside readers.', 'Agree with owners.'), 'code': snippet('Find', '''hidden_contracts(edges)   # outside readers of intermediate tables''', 'python'),
         'alternatives': ul('Catalog lineage tools.'), 'tradeoffs': 'Log collection effort.', 'validation': 'Owner sign-off.', 'monitoring': 'Access on retired tables.',
         'interview': '"Scripts show writes; logs show reads."'},
        {'id': 'sc-cycle', 'title': 'Two tables that could not move apart', 'industry': 'Insurance', 'kind': 'Cycle', 'context': 'Fact and adjustment tables planned for different waves.', 'architecture': 'Claims warehouse.', 'volume': '30.8 TB.',
         'problem': 'Neither could run without the other.', 'symptoms': ul('Dual-site writes needed.'), 'impact': 'Wave slipped.',
         'investigation': ol('Ran SCC analysis.'), 'root_cause': 'Mutual dependency.', 'mitigation': 'Merged into one wave.',
         'solution': 'Move cycles as a group; move history early to fit the wave.',
         'steps': ol('Find SCCs.', 'Group them.', 'Backfill history first.'), 'code': snippet('SCC', '''scc(edges)   # [['dw.claims_adjust', 'dw.fact_claims'], ...]''', 'python'),
         'alternatives': ul('Redesign to break the cycle.'), 'tradeoffs': 'Larger wave.', 'validation': 'Plan check.', 'monitoring': 'Wave size.',
         'interview': '"Cycles move together."'},
        {'id': 'sc-calendar', 'title': 'Graph-correct, business-wrong', 'industry': 'Retail', 'kind': 'Planning', 'context': 'Finance wave scheduled at year end.', 'architecture': 'Mixed.', 'volume': 'Illustrative.',
         'problem': 'Finance refused the cutover.', 'symptoms': ul('Freeze periods ignored.'), 'impact': 'Re-plan.',
         'investigation': ol('Reviewed calendars.'), 'root_cause': 'Waves from the graph only.', 'mitigation': 'Moved the wave.',
         'solution': 'Plan by domain and calendar; use the graph to check legality.',
         'steps': ol('Collect freeze periods.', 'Draft domain waves.', 'Check against the graph.'), 'code': snippet('Check', '''all(where[a] <= where[b] for a, b in edges)''', 'python'),
         'alternatives': ul('Shorter waves.'), 'tradeoffs': 'More waves.', 'validation': 'Business sign-off.', 'monitoring': 'Plan versus actual.',
         'interview': '"The graph checks the plan; it does not make it."'},
    ],
    'questions': [
        Q(1, 'E', 'two', 'Conceptual', 'What does each lineage source show?', 'Writes and reads.', 'ETL code shows what writes what; query logs show who actually reads what.', 'Coverage.', 'Catalog tools.', 'Code only.', 'Writes and reads.'),
        Q(2, 'E', 'order', 'Multiple choice', 'Which wave rule is right?', 'Upstream.', 'A table moves in the same wave as its upstream tables or later.', 'Order.', 'Consumers first with sync back.', 'Alphabetical order.', 'Upstream first or together.', '#concepts',
          options=['Same wave as upstream or later', 'Before its upstream', 'Alphabetical', 'Largest first'], answer=0),
        Q(3, 'E', 'cycle', 'Conceptual', 'Why must a cycle move together?', 'Neither first.', 'Each table needs the other, so neither can run on one platform alone.', 'Groups.', 'Break the cycle.', 'Splitting cycles.', 'Mutual dependency.'),
        Q(4, 'E', 'logs', 'Conceptual', 'Name query log sources on common platforms.', 'Per platform.', 'Oracle audit or AWR, Teradata DBQL, SQL Server Query Store.', 'Evidence.', 'Proxy logs.', 'No logs.', 'Audit and query history.'),
        Q(5, 'I', 'coding', 'Coding', 'Check a wave plan is legal given edges.', 'Compare waves.', "def legal(where, edges):\n    return all(where[a] <= where[b] for a, b in edges)", 'Validation.', 'Graph libraries.', 'Strict less-than.', 'Upstream wave ≤ downstream.', '#lab',
          output='True for the lab plan.'),
        Q(6, 'I', 'miss', 'Scenario', 'What do regex parsers miss?', 'Indirection.', 'Dynamic SQL, views, synonyms, procedures building names, and readers outside the ETL.', 'Limits.', 'Full parsers.', 'Trusting regex.', 'Indirection and readers.', '#concepts'),
        Q(7, 'I', 'repoint', 'Scenario', 'When can a report reading tables in waves 1 and 3 be repointed?', 'Latest.', 'After wave 3: every table it reads must have moved.', 'Readers last.', 'Federated reads.', 'Moving early.', 'After wave 3.', '#lab'),
        Q(8, 'I', 'window', 'Scenario', 'Why 90 days of logs, and what does it miss?', 'Cycles.', 'It catches monthly and quarterly jobs; annual jobs need a longer window or interviews.', 'Coverage.', 'A year of logs.', 'One week.', 'Annual jobs.', '#concepts'),
        Q(9, 'A', 'big', 'Scenario', 'A 30,800 GB group exceeds a 30,000 GB limit. Options?', 'Split work.', 'Backfill history in an earlier wave and keep only the live increment, or redesign to break the cycle.', 'Sizing.', 'Raise the limit.', 'Splitting the cycle blindly.', 'History first.', '#lab'),
        Q(10, 'A', 'hidden', 'Scenario', 'An extract reads a staging table. What do you do?', 'Contract.', 'Treat it as an interface: keep it, replace it with a proper product, or retire it with the owner\'s agreement.', 'Hidden contracts.', 'Ignore.', 'Retiring silently.', 'Agree with owner.', '#concepts'),
        Q(11, 'A', 'domain', 'Scenario', 'Why not plan waves from the graph only?', 'People.', 'Teams, test capacity and calendars also matter; use the graph to check a domain plan.', 'Reality.', 'Pure graph.', 'Ignoring freezes.', 'Graph checks.', '#concepts'),
        Q(12, 'A', 'drift', 'Scenario', 'The plan is six months old. What first?', 'Change.', 'Re-run discovery: new scripts and readers appear during long migrations.', 'Freshness.', 'Change freeze.', 'Old lineage.', 'Re-discover.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s discovery and wave process.', 'End to end.', 'Parse scripts, add 90+ days of logs and interviews, find SCCs, condense, draft domain waves with limits and calendars, check legality, list hidden contracts, schedule repointing, re-run before each wave.', 'Process.', 'Tool-led.', 'One-off.', 'Repeatable process.', '#lab'),
        Q(14, 'X', 'critical', 'Open-ended', 'Why are reports often the critical path?', 'Breadth.', 'They read many domains, so they wait for the last of them; plan cross-domain reports early or federate reads.', 'Schedule.', 'Rebuild reports.', 'Ignoring readers.', 'Wait for the latest table.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Build discovery yourself or use a lineage tool?', 'Coverage.', 'Use catalog lineage (Unity Catalog, OpenLineage, vendor parsers) where it covers the sources; script the gaps and always confirm with logs.', 'Pragmatic.', 'Manual spreadsheets.', 'Trusting one source.', 'Tool plus logs.', '#concepts'),
    ],
    'mistakes': [
        M('Lineage from code only', 'Easy to get.', 'Missed readers.', 'Add query logs.', 'None.'),
        M('Splitting cycles', 'Even wave sizes.', 'Dual writes.', 'Move groups together.', 'Cycle redesigned.'),
        M('Graph-only waves', 'Looks rigorous.', 'Business clashes.', 'Domain and calendar first.', 'Tiny estates.'),
        M('Stale lineage', 'Done once.', 'Surprises later.', 'Re-run before waves.', 'Short migrations.')],
    'decision': {'intro': 'How to handle each finding?', 'rows': [
        ('Cycle', 'Move as one group', 'Mutual dependency.'),
        ('Oversized group', 'Backfill history early', 'Fit the wave.'),
        ('Outside reader of intermediate table', 'Agree a contract', 'Avoid breakage.'),
        ('Cross-domain report', 'Plan early or federate', 'Critical path.')]},
    'assessment': {
        'quiz': [
            Z('Edges', 'How many lineage edges did the lab find?', ['17', '10', '15', '6'], 'From 10 scripts.'),
            Z('Group', 'Which tables form a cycle?', ['fact_claims and claims_adjust', 'dim_policy and dim_customer', 'stg and src claims', 'None'], 'Mutual reads.'),
            Z('Waves', 'How many waves at 40,000 GB?', ['3', '2', '4', '1'], 'Dependency order.'),
            Z('Fail', 'Why does 30,000 GB fail?', ['A 30,800 GB group cannot be split', 'Too many tables', 'A cycle remains', 'Logs missing'], 'Group size.'),
            Z('Repoint', 'When can the board pack be repointed?', ['After wave 3', 'After wave 1', 'Before wave 1', 'Never'], 'Latest table.'),
            Z('Contract', 'Which is a hidden contract?', ['Actuarial extract reads stg.policy', 'Board pack reads mart.finance', 'stg.claims feeds fact_claims', 'None'], 'Intermediate table.')],
        'assignment': '<p>For an estate you know, collect lineage from scripts and from at least 30 days of query logs, find cycles, plan waves with a limit and your business calendar, list hidden contracts, and give the repointing schedule for readers.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: lineage 3, waves 3, contracts 2, repointing 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Scripts plus logs.', 'Cycles move together.', 'Topological waves with limits.', 'Readers repoint last.', 'Hidden contracts first.', 'Re-run discovery.'],
        'terms': [('Lineage', 'Data flow between tables.'), ('SCC', 'Tables reachable from each other.'), ('Condensation', 'Graph of SCCs, acyclic.'), ('Wave', 'Batch migrated together.'), ('Hidden contract', 'Undocumented outside reader.')],
        'configs': [('limit_gb', 'deps.waves', 'Wave size'), ('QUERY_LOG', 'deps.py', 'Readers'), ('SIZE_GB', 'deps.py', 'Table sizes')],
        'practices': ['90+ days of logs.', 'Check legality automatically.', 'Domain waves.', 'Owner sign-off on contracts.'],
        'talking': ['Scripts show writes; logs show reads.', 'Cycles move together.', 'The graph checks the plan.']},
    'references': [
        {'title': 'Tarjan, R. (1972) Depth-first search and linear graph algorithms', 'url': 'https://doi.org/10.1137/0201010', 'version': 'SIAM J. Comput. 1(2)', 'note': 'SCC algorithm.'},
        {'title': 'OpenLineage', 'url': 'https://openlineage.io/docs/', 'version': 'current', 'note': 'Open lineage standard.'},
        {'title': 'Teradata DBQL documentation', 'url': 'https://docs.teradata.com/', 'version': 'current', 'note': 'Query logging.'},
        {'title': 'AWS Prescriptive Guidance: guide for large migrations (includes wave planning)', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/large-migration-guide/', 'version': 'current', 'note': 'Wave planning.'}],
}
