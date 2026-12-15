"""Chapter: configurable data quality rules (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/dqrules. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'configurable-quality-rules',
    'title': 'Configurable Data Quality Rules',
    'description': 'Store quality rules as metadata, compile them into SQL, and decide with severities and thresholds whether '
                   'a batch is published, held or partly quarantined.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library). Concepts map to dbt tests, Great Expectations and Soda.',
    'lab_minutes': 45,
    'prerequisites': ['Dynamic schemas and parameterised transformations (this module).'],
    'objectives': [
        'Express common checks as rule metadata: not null, unique, range, allowed values, pattern, reference, volume.',
        'Compile rules into SQL that returns failing rows, with values bound as parameters.',
        'Use severity and thresholds to decide between warning and blocking.',
        'Choose between stopping a batch and quarantining rows.',
        'Explain why every rule needs an owner and a reason.',
    ],
    'why': '<p>Calder Mutual\'s claims dashboard once showed a negative claim and, a week later, two claims with the same number. Each time a test was added to one pipeline. The framework from the earlier chapters made a better answer possible: quality rules as metadata, checked by one engine for every dataset.</p>'
           '<p>The lab runs six rules from metadata over a batch of twelve claims with planted problems: a duplicate number, a malformed number, a missing amount, a negative amount, an unknown status and an unknown policy. Severities and thresholds decide the outcome. In batch mode the whole load stops. In row mode six clean rows are published and six are held for review.</p>',
    'roles': ['Data Engineer', 'Data Quality Analyst', 'Data Architect'],
    'outcomes': ['A rule metadata format.', 'A rule engine that compiles to SQL.', 'A publishing policy per dataset.'],
    'concepts': {
        'simple': ul(
            '<strong>Quality rule</strong>: a check on data, such as "amount must not be empty".',
            '<strong>Rule metadata</strong>: a row saying dataset, column, rule type, parameters, severity and threshold.',
            '<strong>Severity</strong>: <em>warn</em> records a problem; <em>block</em> can stop publication.',
            '<strong>Threshold</strong>: the share of failing rows a rule tolerates before it blocks.',
            '<strong>Quarantine</strong>: holding failing rows aside for review while good rows continue.'),
        'intermediate': '''
<p><strong>A handful of rule types covers most needs.</strong> Not null, unique, range, allowed values, pattern, reference (the value exists in another table) and volume (row count compared with the last load). Each type compiles to one query returning the ids of failing rows. Adding a rule for a new dataset is a metadata row, not code.</p>
<p><strong>Return rows, not just counts.</strong> Failing row ids let the framework quarantine precisely, show examples to the owner, and count a share for the threshold. In the lab, the unique rule returns rows 4 and 5 (both C-304), the pattern rule row 9 (<code>c308x</code>).</p>
<p><strong>Parameters, not pasted values.</strong> Ranges, allowed lists and patterns go into the query as bound parameters; table and column names are validated, as in the previous chapter. The rule engine is as exposed to hostile metadata as the transformation compiler.</p>''',
        'advanced': '''
<p><strong>Severity and threshold together.</strong> A block rule with threshold 0% blocks on a single failure. The reference rule in the lab tolerates 10%: one unknown policy in twelve rows (8%) gives only a warning. That suits feeds where the reference data arrives a little later than the facts. The status rule is warn-only: an unknown status is noted but not stopped.</p>
<p><strong>Batch or row mode.</strong> In batch mode any blocking result stops the whole load: consumers see yesterday\'s complete data instead of today\'s partial data. In row mode, rows failing any block rule are quarantined and the rest are published. In the lab that holds rows 3, 4, 5, 6, 8 and 9. Row 8 is held even though its rule did not block the batch: the threshold decides about the batch, not about whether a bad row is clean.</p>
<p><strong>Volume rules catch what row rules cannot.</strong> Twelve perfectly valid rows when forty are expected (a 70% drop) usually means a partial file. Compare with the previous load, or with the same weekday, and warn or block when the change exceeds the limit.</p>''',
        'architect': '''
<p><strong>Choose the mode by what consumers can tolerate.</strong> Finance and regulatory outputs usually prefer batch mode: complete or nothing. Operational feeds where one bad record should not stop thousands of good ones prefer row mode, with quarantine reviewed daily. Record the mode in metadata next to the drift policy.</p>
<p><strong>Every rule has an owner and a reason.</strong> Rules without owners accumulate and nobody dares remove them; rules without reasons cannot be tuned. Store owner, reason and creation date with each rule, and report rules that never fail (perhaps useless) and rules that always warn (perhaps ignored).</p>
<p><strong>Quarantine needs a way out.</strong> Held rows must be corrected at source, fixed by an agreed rule, or accepted with a recorded reason. Without that process quarantine becomes a second, forgotten dataset. Track its size and age as a quality measure in its own right.</p>
<p><strong>Use a tool or build one?</strong> dbt tests, Great Expectations and Soda already compile declarative checks. A metadata-driven framework often generates their configuration from its own rule table, so rules stay in one place while execution uses a maintained tool. A small engine like the lab\'s is reasonable when the platform has no such tool, or for teaching.</p>''',
    },
    'diagrams': [
        {'id': 'engine', 'title': 'Rules in, decisions out',
         'caption': 'From the lab. One engine evaluates every rule; mode and severity decide what is published.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="dq-t dq-d" class="dg">
<title id="dq-t">Rule engine flow</title>
<desc id="dq-d">Rule metadata and a batch of rows go into a rule engine that compiles each rule to SQL and returns failing rows. Severity and threshold give pass, warn or block. In batch mode a block stops the load; in row mode failing rows go to quarantine and the rest are published.</desc>
<rect class="dg-box" x="10" y="30" width="150" height="50" rx="6"/><rect class="dg-box" x="10" y="110" width="150" height="50" rx="6"/>
<rect class="dg-acc" x="200" y="60" width="170" height="70" rx="6"/>
<rect class="dg-warn" x="410" y="20" width="220" height="44" rx="6"/><rect class="dg-box" x="410" y="80" width="220" height="44" rx="6"/><rect class="dg-warn" x="410" y="140" width="220" height="44" rx="6"/>
<g class="dg-line"><line x1="160" y1="55" x2="200" y2="85"/><line x1="160" y1="135" x2="200" y2="105"/><line x1="370" y1="80" x2="410" y2="42"/><line x1="370" y1="95" x2="410" y2="102"/><line x1="370" y1="110" x2="410" y2="162"/></g>
<g class="dg-txt"><text x="22" y="60">rule metadata</text><text x="22" y="140">batch of rows</text><text x="212" y="88">rule engine</text><text x="422" y="47">batch mode: stop</text><text x="422" y="107">row mode: publish clean</text><text x="422" y="167">row mode: quarantine</text></g>
<g class="dg-mut"><text x="212" y="110">SQL per rule, row ids</text></g></svg>'''},
        {'id': 'results', 'title': 'Six rules on twelve claims',
         'caption': 'From the lab. The reference rule fails one row but stays under its 10% limit.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="dqr-t dqr-d" class="dg">
<title id="dqr-t">Rule results</title>
<desc id="dqr-d">claim_id unique: rows 4 and 5, block. claim_id pattern: row 9, block. amount not null: row 3, block. amount range: row 6, block. status allowed: row 7, warn. policy_id reference: row 8, warn because 8 percent is under the 10 percent limit.</desc>
<g class="dg-txt"><text x="10" y="26">rule</text><text x="330" y="26">failing rows</text><text x="500" y="26">verdict</text></g>
<g class="dg-mut"><text x="10" y="56">claim_id unique</text><text x="10" y="84">claim_id pattern</text><text x="10" y="112">amount not null</text><text x="10" y="140">amount range</text><text x="10" y="168">status allowed (warn only)</text><text x="10" y="196">policy_id reference (10% limit)</text>
<text x="340" y="56">4, 5</text><text x="340" y="84">9</text><text x="340" y="112">3</text><text x="340" y="140">6</text><text x="340" y="168">7</text><text x="340" y="196">8</text></g>
<rect class="dg-warn" x="490" y="40" width="80" height="22" rx="3"/><rect class="dg-warn" x="490" y="68" width="80" height="22" rx="3"/><rect class="dg-warn" x="490" y="96" width="80" height="22" rx="3"/><rect class="dg-warn" x="490" y="124" width="80" height="22" rx="3"/><rect class="dg-box" x="490" y="152" width="80" height="22" rx="3"/><rect class="dg-box" x="490" y="180" width="80" height="22" rx="3"/>
<g class="dg-txt"><text x="508" y="56">block</text><text x="508" y="84">block</text><text x="508" y="112">block</text><text x="508" y="140">block</text><text x="510" y="168">warn</text><text x="510" y="196">warn</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run six metadata rules over a claims batch and compare batch and row publishing.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>data.py</code> and find the six planted problems before running anything.',
            '<strong>Run</strong> <code>python dq_lab.py</code> and match each failing row to a rule.',
            '<strong>Read the SQL</strong> printed in part 2. Where do the allowed values go?',
            '<strong>Add a rule</strong>: amount must be at most 1,500 as a warning. Which row appears?',
            '<strong>Change the reference threshold</strong> to 5%. What happens in batch mode?',
            '<strong>Add an owner and reason</strong> to every rule and print rules that never fail.',
        ],
        'code': [
            tested('rules.py: rule engine', 'dqrules/rules.py'),
            tested('data.py: batch and rules', 'dqrules/data.py'),
            tested('dq_lab.py', 'dqrules/dq_lab.py', 'dqrules/dq_lab'),
            tested('test_dq.py', 'dqrules/test_dq.py'),
        ],
        'verify': ul('Four rules block, two warn.', 'Batch mode stops; row mode publishes 6 and quarantines 6.', 'Volume: a 70% drop against 40 gives a warning.'),
        'extend': ul('Generate dbt tests in YAML from the same rule rows.', 'Add a freshness rule on a loaded_at column.'),
    },
    'scenarios': [
        {'id': 'sc-partial', 'title': 'A perfect file that was half missing', 'industry': 'Insurance', 'kind': 'Volume', 'context': 'Row-level rules all passed every day.', 'architecture': 'Daily claims file from a third-party administrator.', 'volume': 'Illustrative.',
         'problem': 'A month-end report undercounted claims.', 'symptoms': ul('One day\'s file had far fewer rows than usual.', 'Every row was valid.'), 'impact': 'A restated report.',
         'investigation': ol('Compared daily counts.'), 'root_cause': 'The sender\'s export had stopped early; no rule looked at volume.', 'mitigation': 'Requested the full file.',
         'solution': 'A volume rule compares each load with the same weekday\'s average and blocks above an agreed change.',
         'steps': ol('Store counts per load.', 'Add a volume rule.', 'Block above the limit.'), 'code': tested('Volume check', 'dqrules/rules.py'),
         'alternatives': ul('A control total sent with the file.'), 'tradeoffs': 'Holidays trigger false alarms.', 'validation': 'Replay the short day.', 'monitoring': 'Volume warnings per source.',
         'interview': '"Every row was right; the file was wrong."'},
        {'id': 'sc-noise', 'title': 'Two hundred warnings nobody read', 'industry': 'Retail', 'kind': 'Rule hygiene', 'context': 'Rules were added after every incident.', 'architecture': 'Central rule table.', 'volume': 'Illustrative.',
         'problem': 'A real failure was buried among daily warnings.', 'symptoms': ul('Warnings that fired every day.', 'Rules with no known owner.'), 'impact': 'A missed incident.',
         'investigation': ol('Counted warnings per rule over a month.'), 'root_cause': 'Rules without owners or review.', 'mitigation': 'Muted rules that always fired.',
         'solution': 'Each rule now has an owner, a reason and a review date. Rules that always fail are fixed or removed; rules that never fail are reviewed yearly.',
         'steps': ol('Add owner and reason.', 'Report always-firing rules.', 'Review quarterly.'), 'code': snippet('Rules that always warn', '''SELECT rule_id, owner, count(*) AS days_failed
FROM rule_result
WHERE run_date >= date('now', '-30 days') AND verdict <> 'pass'
GROUP BY rule_id, owner
HAVING count(*) >= 28
ORDER BY days_failed DESC;'''),
         'alternatives': ul('Automatic expiry of rules.'), 'tradeoffs': 'Review effort.', 'validation': 'Warnings per day fall.', 'monitoring': 'Rule count and noise.',
         'interview': '"An alert that always fires is not an alert."'},
        {'id': 'sc-quarantine', 'title': 'The quarantine that grew for a year', 'industry': 'Banking', 'kind': 'Process', 'context': 'Row mode held failing payments.', 'architecture': 'Quarantine table.', 'volume': 'Illustrative.',
         'problem': 'Thousands of held rows, some of them real payments.', 'symptoms': ul('Nobody reviewed the quarantine.', 'Totals did not match the ledger.'), 'impact': 'Reconciliation breaks.',
         'investigation': ol('Grouped held rows by rule and age.'), 'root_cause': 'No owner or process for releasing rows.', 'mitigation': 'One-off review.',
         'solution': 'Quarantine rows carry rule, owner and age. A daily report goes to owners; rows older than an agreed age escalate. Release requires a correction or a recorded acceptance.',
         'steps': ol('Owner per rule.', 'Daily report.', 'Escalation by age.', 'Release with reason.'), 'code': tested('Row mode', 'dqrules/rules.py'),
         'alternatives': ul('Batch mode for this feed.'), 'tradeoffs': 'Review effort.', 'validation': 'Quarantine age falls.', 'monitoring': 'Rows held and oldest age.',
         'interview': '"Quarantine without a way out is a second, forgotten dataset."'},
    ],
    'questions': [
        Q(1, 'E', 'rule', 'Conceptual', 'What does a quality rule row in metadata contain?', 'Who, what, how strict.', 'Dataset, column, rule type, parameters, severity, threshold, and ideally owner and reason.', 'One engine reads them all.', 'Rules in YAML beside models.', 'Rules hidden inside pipeline code.', 'Rules are data.'),
        Q(2, 'E', 'severity', 'Multiple choice', 'What does severity "block" mean?', 'Stops.', 'A failure above the threshold can stop publication (or quarantine rows in row mode).', 'Warn only records.', 'None.', 'Making every rule block.', 'Block stops, warn records.', '#concepts',
          options=['Failures above the threshold can stop publication', 'The rule is disabled', 'Failures are only logged', 'The column is deleted'], answer=0),
        Q(3, 'E', 'volume', 'Conceptual', 'Why are row-level rules not enough on their own?', 'Missing rows.', 'They cannot see rows that are absent. A partial file passes every row rule; a volume rule comparing counts with previous loads catches it.', 'Absence is invisible to row checks.', 'Control totals from the sender.', 'Assuming valid rows mean a complete file.', 'Count what is not there.'),
        Q(4, 'E', 'quarantine', 'Conceptual', 'What is quarantine in data quality?', 'Held aside.', 'Storing rows that fail blocking rules separately, with the reason, so good rows can be published and the bad ones reviewed and released or rejected.', 'Partial publishing with evidence.', 'Rejecting rows outright.', 'Quarantine without review.', 'Hold, review, release.'),
        Q(5, 'I', 'sql', 'SQL', 'Write a query returning row_id of claims whose claim_id appears more than once.', 'GROUP BY, HAVING.', 'SELECT row_id FROM claims\nWHERE claim_id IN (\n  SELECT claim_id FROM claims\n  WHERE claim_id IS NOT NULL\n  GROUP BY claim_id HAVING count(*) > 1);', 'Returns every copy, not just one.', 'A window function count(*) OVER (PARTITION BY claim_id).', 'Returning only the duplicated value.', 'Return all offending rows.', '#lab',
          output='Rows 4 and 5 (both C-304).'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns "pass", "warn" or "BLOCK" given the number of failing rows, total rows, severity and threshold, as in the lab.', 'Share over threshold.', "def verdict(failing, total, severity, threshold=0.0):\n    if not failing:\n        return 'pass'\n    share = failing / total if total else 0.0\n    return 'BLOCK' if severity == 'block' and share > threshold else 'warn'", 'Thresholds turn small failure rates into warnings.', 'Absolute counts instead of shares.', 'Blocking when total is zero.', 'Fail share, severity, threshold.', '#lab',
          output="verdict(1, 12, 'block', 0.10) returns 'warn'; verdict(1, 12, 'block') returns 'BLOCK'; verdict(0, 12, 'block') returns 'pass'."),
        Q(7, 'I', 'mode', 'Scenario', 'Batch mode or row mode for a daily finance ledger feed?', 'Complete or nothing.', 'Usually batch mode: a ledger with some rows missing gives wrong totals, which is worse than a late, complete ledger. Row mode suits operational feeds where one bad record should not stop the rest.', 'The consumer decides.', 'Row mode with totals adjusted (complex).', 'Publishing partial finance data.', 'Finance: all or nothing.', '#concepts'),
        Q(8, 'I', 'threshold', 'Debugging', 'A reference rule with a 10% threshold did not stop the batch, but the row with the unknown policy was quarantined in row mode. Is that a bug?', 'Two questions.', 'No. The threshold answers "should the batch stop?"; the rule answers "is this row good?". The row is still bad and is held in row mode.', 'Batch decision versus row decision.', 'Publish warn-level rows with a flag.', 'Using thresholds to accept bad rows.', 'Thresholds are for batches.', '#lab'),
        Q(9, 'A', 'owners', 'Scenario', 'Why should every rule have an owner and a reason?', 'Tuning and removal.', 'So someone fixes the source or the rule when it fails, thresholds can be tuned with knowledge, and useless rules can be removed safely. Without them rules accumulate and alerts are ignored.', 'Rules are maintained like code.', 'Owner at dataset level only.', 'Anonymous rules added after incidents.', 'No owner, no rule.', '#concepts'),
        Q(10, 'A', 'tool', 'Technology selection', 'Should a framework run its own rule engine or use dbt tests or Great Expectations?', 'Generate.', 'Often keep rules in the framework\'s metadata and generate the tool\'s configuration, so rules live in one place and execution uses a maintained tool. A small own engine is reasonable when no tool fits.', 'One source of rules.', 'Tool-native rules only.', 'Rules duplicated in two places.', 'Metadata generates tool config.', '#concepts'),
        Q(11, 'A', 'volume-design', 'Architecture design', 'Design a volume rule that does not fire every bank holiday.', 'Compare like with like.', 'Compare with the same weekday over several weeks, use a calendar of holidays, set separate limits for drops and rises, and warn rather than block on days marked unusual.', 'Seasonality matters.', 'Statistical bands around a moving average.', 'Comparing with yesterday only.', 'Same weekday, holiday calendar.', '#concepts'),
        Q(12, 'A', 'reference-late', 'Scenario', 'Claims arrive before their policies are loaded. How should the reference rule behave?', 'Tolerance and recheck.', 'Use a threshold or warn severity, quarantine unknown references in row mode, and recheck held rows after the policy load. Escalate if they are still unknown after an agreed time.', 'Late reference data is normal.', 'Load policies first via dependencies.', 'Blocking on every orphan.', 'Hold, recheck, escalate.', '#concepts'),
        Q(13, 'X', 'measure', 'Architecture design', 'How would you report data quality to management without misleading them?', 'Trends with context.', 'Per dataset: share of runs blocked, rows quarantined and their age, rules by severity, and time to resolve, as trends. Avoid single "quality scores" that hide which rule failed.', 'Specific and actionable.', 'Scorecards per domain.', 'A single green percentage.', 'Show trends and owners.', '#concepts'),
        Q(14, 'X', 'cost', 'Scenario', 'Rules now take longer than the load itself on large tables. What do you change?', 'Scope.', 'Run row rules on the new increment only, combine several rules into one scan, sample for warn-level checks, push checks into the load query, and keep full-table checks for a weekly run.', 'Check what changed.', 'Database constraints for keys.', 'Rechecking whole history daily.', 'Check increments, combine scans.', '#concepts'),
        Q(15, 'X', 'contracts', 'Open-ended', 'How do quality rules relate to data contracts?', 'Promises and checks.', 'Contracts state what a producer promises; rules check those promises on arrival and add consumer-specific checks. Rules derived from a contract should be generated from it, and failures reported to the producer named in it.', 'One states, the other verifies.', 'Producer-side checks before publishing.', 'Writing rules that contradict the contract.', 'Contracts promise, rules verify.', '#concepts'),
    ],
    'mistakes': [
        M('Rules only on rows', 'Row checks are easy.', 'Partial files pass.', 'Add volume and freshness rules.', 'Streams with other monitors.'),
        M('Everything blocks', 'Feels strict.', 'Constant stops, rules switched off.', 'Severity and thresholds by impact.', 'Regulatory outputs.'),
        M('Quarantine without owners', 'Rows are safe there.', 'A growing, forgotten table.', 'Owners, age limits, release process.', 'None.'),
        M('Rules in pipeline code', 'Quick to add.', 'Inconsistent, duplicated checks.', 'Rules as metadata, one engine.', 'One-off analyses.')],
    'decision': {'intro': 'How strict should a rule be?', 'rows': [
        ('Key uniqueness', 'Block, 0%', 'Duplicates break joins and totals.'),
        ('Reference with late arrivals', 'Block with threshold, recheck', 'Late reference data is normal.'),
        ('Cosmetic values', 'Warn', 'Worth knowing, not stopping.'),
        ('Volume drop', 'Warn or block by consumer', 'Partial files look valid.'),
        ('Finance feed', 'Batch mode', 'Complete or nothing.')]},
    'assessment': {
        'quiz': [
            Z('Blocks', 'How many of the six rules blocked in the lab?', ['4', '6', '2', '5'], 'Unique, pattern, not null, range.'),
            Z('Ref', 'Why did the reference rule only warn?', ['8% was under its 10% limit', 'It was warn-only', 'No rows failed', 'The policy table was empty'], 'Threshold.'),
            Z('Row', 'How many rows did row mode publish?', ['6', '12', '0', '11'], 'Six were quarantined.'),
            Z('Batch', 'What did batch mode do?', ['Stopped the load', 'Published all', 'Published six', 'Deleted bad rows'], 'Any block stops.'),
            Z('Volume', 'What change did the volume rule see?', ['A 70% drop', 'A 70% rise', 'No change', 'A 50% drop'], '12 against 40.'),
            Z('Params', 'How do allowed values reach the SQL?', ['As bound parameters', 'Pasted as text', 'Through a view', 'They do not'], 'Never paste values.')],
        'assignment': '<p>Take a dataset you know and write eight rules covering at least five types, each with severity, threshold, owner and reason. Implement or reuse the engine, plant problems in sample data, and show batch and row mode results. Recommend a mode with reasons.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rules with metadata 3, working engine 3, planted problems found 2, recommendation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Rules are metadata: dataset, column, type, parameters, severity, threshold.', 'Each rule returns failing row ids.', 'Thresholds decide batches; rules decide rows.', 'Volume catches partial files.', 'Owners and reasons keep rules useful.'],
        'terms': [('Severity', 'Warn or block.'), ('Threshold', 'Tolerated failing share.'), ('Quarantine', 'Held failing rows.'), ('Batch mode', 'Any block stops the load.'), ('Row mode', 'Bad rows held, good rows published.')],
        'configs': [('severity', 'warn or block', 'By impact'), ('threshold', '0% to a small share', 'For late or noisy data'), ('mode', 'batch or row', 'Per dataset')],
        'practices': ['Generate tool configuration from one rule table.', 'Review always-firing rules.', 'Report quarantine age.'],
        'talking': ['Every row was right; the file was wrong.', 'An alert that always fires is not an alert.', 'Quarantine without a way out is a second, forgotten dataset.']},
    'references': [
        {'title': 'dbt: data tests', 'url': 'https://docs.getdbt.com/docs/build/data-tests', 'version': 'current', 'note': 'Declarative tests including unique, not_null, accepted_values and relationships.'},
        {'title': 'Great Expectations documentation', 'url': 'https://docs.greatexpectations.io/docs/', 'version': 'current', 'note': 'Expectations as declarative quality checks.'},
        {'title': 'SQLite: application-defined SQL functions', 'url': 'https://www.sqlite.org/appfunc.html', 'version': 'current', 'note': 'How the lab adds REGEXP.'}],
}
