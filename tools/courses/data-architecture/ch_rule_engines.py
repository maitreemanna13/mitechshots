"""Chapter: Rule engines: Great Expectations and Soda (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/rule_engine (Python standard library):
a teaching engine that reads GE-style and SodaCL-style rule files. Code for the real tools is marked untested.
Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'rule-engines-ge-soda',
    'title': 'Rule Engines: Great Expectations and Soda, and What Every Rule Engine Does',
    'description': 'Declare quality rules as data, run them with thresholds and severity, and choose between '
                   'stopping a batch and quarantining bad rows.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library) for the lab. Snippets: Great Expectations 1.x and Soda Core 3.x (untested here).',
    'lab_minutes': 40,
    'prerequisites': ['Data quality dimensions and profiling (this module).', 'Configurable data quality rules (Module 8).'],
    'objectives': [
        'Explain what a rule engine does: declare, run, report and act.',
        'Read Great Expectations suites and SodaCL checks.',
        'Use thresholds ("mostly") and severity (warn or fail) deliberately.',
        'Choose between stopping a batch and quarantining failing rows.',
        'Decide between Great Expectations, Soda, platform-native rules and your own engine.',
    ],
    'why': '<p>Larkspur Bank\'s profiling (chapter 1) produced a list of confirmed rules. They now need to run on every load, with results that engineers, stewards and auditors can read. Two teams have already chosen different tools: one writes Great Expectations suites, the other SodaCL checks. The architect needs to know what the tools have in common and where they differ.</p>'
           '<p>The lab reads the same seven rules from a GE-style JSON suite and a SodaCL-style YAML file into one check model, then runs both against 10,036 transactions. Both formats give the same verdicts: three failing checks (duplicates, currency, account ID pattern), one warning (a 60,570 amount) and a passing <code>mostly</code> check for missing channels. The batch gate says STOP. Quarantine is the alternative: it holds 152 rows, keeps the first copy of each duplicate and publishes the other 9,884, so the report goes out on time but stays incomplete until the held rows are resolved.</p>',
    'roles': ['Data Engineer', 'Data Quality Engineer', 'Data Architect', 'Data Steward'],
    'outcomes': ['Rules as versioned files.', 'A gate-or-quarantine policy.', 'A tool selection rationale.'],
    'concepts': {
        'simple': ul(
            '<strong>Declare</strong> rules as data (JSON or YAML), not as code scattered through pipelines.',
            '<strong>Run</strong> them on each batch and record the result of every check.',
            '<strong>Report</strong>: pass or fail, the observed value, how many rows failed, and examples.',
            '<strong>Act</strong>: stop the batch, quarantine bad rows, or warn and carry on.'),
        'intermediate': '''
<p><strong>Great Expectations.</strong> Rules are <em>expectations</em> such as <code>expect_column_values_to_be_in_set</code>, grouped into a suite and validated against a batch of data. Results include the observed values and failing examples, and Data Docs renders them as HTML. GE runs on pandas, Spark and SQL databases.</p>
<p><strong>Soda.</strong> Rules are written in SodaCL, a YAML language: <code>missing_percent(channel) &lt; 5%</code>, <code>duplicate_count(txn_id) = 0</code>, with options such as <code>valid values</code>. Soda Core translates checks into SQL and runs them in the data source, which suits warehouses and lakehouses.</p>
<p><strong>Thresholds and severity.</strong> <code>mostly: 0.95</code> in GE and <code>&lt; 5%</code> in Soda both mean "pass if at least 95% of rows pass". Severity says what a failure does: in the lab, the amount range only warns, because large amounts are rare but valid.</p>''',
        'advanced': '''
<p><strong>Same rules, two formats.</strong> The lab\'s engine parses both formats into one model (column, kind, parameters, threshold, severity) and gives identical verdicts. That is the useful mental model: the tools differ in syntax, execution and reporting, not in what a rule means. Choose by where your data lives and who writes the rules.</p>
<p><strong>Stop or quarantine.</strong> Stopping is right when one bad row makes the whole output wrong, for example totals sent to a regulator. Quarantine is right when good rows are useful on their own and bad rows can be fixed and replayed. In the lab, quarantine publishes 9,884 rows and holds 152. A check that passed within its threshold quarantines nothing, and for duplicates the first copy is kept.</p>
<p><strong>Nulls.</strong> Both tools ignore nulls in value checks such as "in set" by default; completeness is a separate rule. Forgetting this is a common reason a rule "passes" on a column that is half empty.</p>''',
        'architect': '''
<p><strong>Where rules run.</strong> At ingestion (contract checks on what producers send), between layers (bronze to silver), and before publishing (report-level checks such as control totals). Use platform-native options where they fit: expectations in Lakeflow Declarative Pipelines on Databricks, AWS Glue Data Quality with DQDL rules, or dbt tests. These keep rules next to the pipeline.</p>
<p><strong>Rules are code.</strong> Keep suites and check files in version control, review changes, and test them against known-good and known-bad samples in CI. Record which rule version ran on each batch, so an auditor can see the rule that passed a given report.</p>
<p><strong>Results are data.</strong> Store every check result (batch, rule, version, observed value, failing count, severity, action) in a table. That table feeds scorecards and alerts (chapter 10), audit (chapter 7) and incident investigation (chapter 8).</p>''',
    },
    'diagrams': [
        {'id': 'model', 'title': 'Two formats, one check model',
         'caption': 'From the lab: GE-style and SodaCL-style rules give identical verdicts.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cm2-t cm2-d" class="dg">
<title id="cm2-t">Rule formats</title>
<desc id="cm2-d">A GE-style JSON suite and a SodaCL-style YAML file are parsed into the same check model, run against the batch, and produce check results that drive a gate: stop, publish, or quarantine.</desc>
<rect class="dg-box" x="20" y="30" width="160" height="45"/><text class="dg-txt" x="30" y="57">suite.json (GE)</text>
<rect class="dg-box" x="20" y="110" width="160" height="45"/><text class="dg-txt" x="30" y="137">checks.yml (Soda)</text>
<rect class="dg-acc" x="230" y="65" width="150" height="55"/><text class="dg-txt" x="245" y="90">check model</text><text class="dg-mut" x="245" y="108">kind, threshold, severity</text>
<rect class="dg-box" x="430" y="20" width="190" height="40"/><text class="dg-txt" x="440" y="45">STOP: 3 fail, 1 warn</text>
<rect class="dg-box" x="430" y="80" width="190" height="40"/><text class="dg-txt" x="440" y="105">or quarantine 152</text>
<rect class="dg-box" x="430" y="140" width="190" height="40"/><text class="dg-txt" x="440" y="165">results table</text>
<line class="dg-line" x1="180" y1="52" x2="230" y2="85"/><line class="dg-line" x1="180" y1="132" x2="230" y2="100"/><line class="dg-line" x1="380" y1="85" x2="430" y2="40"/><line class="dg-line" x1="380" y1="92" x2="430" y2="100"/><line class="dg-line" x1="380" y1="100" x2="430" y2="160"/></svg>'''},
        {'id': 'where', 'title': 'Where rules run',
         'caption': 'Contract checks at ingestion, layer checks in the middle, report checks before publishing.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="wr-t wr-d" class="dg">
<title id="wr-t">Rule placement</title>
<desc id="wr-d">Source to bronze with contract checks, bronze to silver with row checks and quarantine, silver to gold with aggregate checks, gold to report with control totals and a stop gate.</desc>
<rect class="dg-box" x="10" y="45" width="100" height="40"/><text class="dg-txt" x="25" y="70">source</text>
<rect class="dg-box" x="170" y="45" width="100" height="40"/><text class="dg-txt" x="185" y="70">bronze</text>
<rect class="dg-box" x="330" y="45" width="100" height="40"/><text class="dg-txt" x="345" y="70">silver</text>
<rect class="dg-acc" x="490" y="45" width="130" height="40"/><text class="dg-txt" x="505" y="70">report</text>
<line class="dg-line" x1="110" y1="65" x2="170" y2="65"/><line class="dg-line" x1="270" y1="65" x2="330" y2="65"/><line class="dg-line" x1="430" y1="65" x2="490" y2="65"/>
<g class="dg-mut"><text x="112" y="40">contract</text><text x="262" y="40">rows: quarantine</text><text x="432" y="40">totals: stop</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run the same rules from a GE-style suite and a SodaCL-style file, then compare stopping with quarantine.',
        'setup': '<p>Python 3.10 or later; standard library only. The engine supports the checks used here and a small YAML subset; real projects use the tools (see the untested snippets).</p>',
        'steps': [
            '<strong>Run</strong> <code>python engine_lab.py</code>. Which failing check would you fix at source, and which in the pipeline?',
            '<strong>Change</strong> <code>mostly</code> for channel to 0.97 in <code>suite.json</code>. What happens in each format?',
            '<strong>Add</strong> a rule that currency is not null, in both files. Do the verdicts still match?',
            '<strong>Make</strong> the account ID rule a warning. Is quarantine still needed?',
            '<strong>Write</strong> your policy: which reports stop, which quarantine, and who reviews held rows.',
        ],
        'code': [
            tested('suite.json: GE-style expectation suite', 'rule_engine/suite.json', lang='json'),
            tested('checks.yml: SodaCL-style checks', 'rule_engine/checks.yml', lang='yaml'),
            tested('engine.py: parsers, runner, gate and quarantine', 'rule_engine/engine.py'),
            tested('engine_lab.py', 'rule_engine/engine_lab.py', 'rule_engine/engine_lab'),
            tested('test_engine.py', 'rule_engine/test_engine.py'),
            snippet('Great Expectations 1.x (untested here)', '''import great_expectations as gx

context = gx.get_context()
batch_def = (context.data_sources.add_pandas("pandas")
             .add_dataframe_asset(name="transactions")
             .add_batch_definition_whole_dataframe("daily"))
suite = context.suites.add(gx.ExpectationSuite(name="transactions_daily"))
suite.add_expectation(gx.expectations.ExpectColumnValuesToNotBeNull(column="channel", mostly=0.95))
suite.add_expectation(gx.expectations.ExpectColumnValuesToBeInSet(
    column="currency", value_set=["GBP", "EUR", "USD"], mostly=0.995))
result = batch_def.get_batch(batch_parameters={"dataframe": df}).validate(suite)
print(result.success)''', 'python', 'untested'),
            snippet('Soda Core 3.x (untested here)', '''from soda.scan import Scan

scan = Scan()
scan.set_data_source_name("warehouse")
scan.add_configuration_yaml_file("configuration.yml")
scan.add_sodacl_yaml_file("checks.yml")
scan.execute()
scan.assert_no_checks_fail()''', 'python', 'untested'),
        ],
        'verify': ul('Both formats: 3 fail, 1 warn, 3 pass; gate STOP.', 'Same verdicts from both formats: True.', 'Quarantine: publish 9,884, hold 152; re-run PUBLISH.'),
        'extend': ul('Install Great Expectations or Soda Core locally and run the snippets against the same data.', 'Write the rules as Lakeflow Declarative Pipelines expectations on Databricks Free Edition.'),
    },
    'scenarios': [
        {'id': 'sc-two', 'title': 'Two teams, two tools', 'industry': 'Banking', 'kind': 'Tooling', 'context': 'Payments used GE; lending used Soda.', 'architecture': 'Shared lakehouse.', 'volume': '400 rules.',
         'problem': 'Results in two formats; no single scorecard.', 'symptoms': ul('Duplicate rules with different thresholds.'), 'impact': 'Inconsistent quality reporting.',
         'investigation': ol('Mapped both to one model.'), 'root_cause': 'No common results schema.', 'mitigation': 'Normalised results table.',
         'solution': 'One results schema for all engines; tool choice per team allowed within it.',
         'steps': ol('Define schema.', 'Adapt outputs.', 'One scorecard.'), 'code': snippet('Results row', '''batch_id, rule_id, rule_version, observed, failing_rows, severity, action''', 'text'),
         'alternatives': ul('Mandate one tool.'), 'tradeoffs': 'Adapter upkeep.', 'validation': 'Same verdicts.', 'monitoring': 'Scorecard.',
         'interview': '"Standardise results, not necessarily tools."'},
        {'id': 'sc-null', 'title': 'The rule that passed on empty data', 'industry': 'Banking', 'kind': 'Rules', 'context': 'Currency in-set rule always green.', 'architecture': 'Rule engine.', 'volume': '40% nulls after a source change.',
         'problem': 'Missing currencies not caught.', 'symptoms': ul('Conversion failed downstream.'), 'impact': 'Totals wrong.',
         'investigation': ol('Read rule semantics.'), 'root_cause': 'Value checks ignore nulls.', 'mitigation': 'Added not-null rule.',
         'solution': 'Pair every value rule on a required column with a completeness rule.',
         'steps': ol('Review rules.', 'Add completeness.', 'Test with nulls.'), 'code': snippet('SodaCL', '''- missing_count(currency) = 0
- invalid_count(currency) = 0:
    valid values: [GBP, EUR, USD]''', 'yaml'),
         'alternatives': ul('Treat nulls as invalid.'), 'tradeoffs': 'More rules.', 'validation': 'Null test sample.', 'monitoring': 'Null share.',
         'interview': '"Value rules ignore nulls; completeness is a separate rule."'},
        {'id': 'sc-quarantine', 'title': 'The quarantine nobody emptied', 'industry': 'Banking', 'kind': 'Process', 'context': 'Failing rows quarantined daily.', 'architecture': 'Silver layer.', 'volume': '150 rows a day.',
         'problem': 'Quarantine grew to 40,000 rows.', 'symptoms': ul('Reports quietly incomplete.'), 'impact': 'Understated totals.',
         'investigation': ol('Aged held rows.'), 'root_cause': 'No owner or SLA for review.', 'mitigation': 'Backlog cleared.',
         'solution': 'Owner, SLA and ageing alerts for quarantine; report the held value next to the report.',
         'steps': ol('Assign owner.', 'Alert on age.', 'Show held value.'), 'code': snippet('Alert', '''held rows older than 2 days or held value > 0.1% of total -> page owner''', 'text'),
         'alternatives': ul('Stop instead.'), 'tradeoffs': 'Late reports.', 'validation': 'Queue age.', 'monitoring': 'Held value.',
         'interview': '"Quarantine without an owner is a slow leak."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What four things does every rule engine do?', 'Lifecycle.', 'Declare rules as data, run them on batches, report results, and act (stop, quarantine or warn).', 'Foundations.', 'Profiling.', 'Rules buried in code.', 'Declare, run, report, act.'),
        Q(2, 'E', 'mostly', 'Multiple choice', 'What does mostly: 0.95 mean in Great Expectations?', 'Share.', 'The expectation passes if at least 95% of rows pass.', 'Thresholds.', 'Sampling.', 'Thinking it samples 95%.', 'At least 95% pass.', '#concepts',
          options=['Pass if at least 95% of rows pass', 'Check a 95% sample', 'Fail if 95% pass', 'Run 95% of the time'], answer=0),
        Q(3, 'E', 'soda', 'Conceptual', 'How does Soda Core run SodaCL checks?', 'SQL.', 'It translates checks into SQL and runs them in the data source.', 'Tooling.', 'Pandas.', 'Assuming data is pulled out.', 'SQL in the source.'),
        Q(4, 'E', 'severity', 'Conceptual', 'What is the difference between warn and fail severity?', 'Action.', 'Fail stops or quarantines; warn alerts but lets data through.', 'Rules.', 'Logging only.', 'Everything as fail.', 'Stop or alert.'),
        Q(5, 'I', 'stop', 'Scenario', 'When should a failing rule stop the batch rather than quarantine rows?', 'Whole output.', 'When any bad row makes the whole output wrong, such as totals sent to a regulator; quarantine when good rows are useful alone.', 'Policy.', 'Always stop.', 'One policy for all.', 'Depends on output.', '#concepts'),
        Q(6, 'I', 'nulls', 'Scenario', 'An in-set rule on currency passes although 40% of values are null. Why?', 'Semantics.', 'Value rules ignore nulls by default; add a completeness rule.', 'Rules.', 'Treat nulls as invalid.', 'Assuming nulls fail.', 'Nulls ignored.', '#concepts'),
        Q(7, 'I', 'dups', 'Scenario', 'Why does the lab keep the first copy of each duplicate when quarantining?', 'Completeness.', 'Holding both copies would drop a real transaction from the report; only the extra copies are wrong.', 'Quarantine.', 'Hold all.', 'Losing originals.', 'Keep one.', '#lab'),
        Q(8, 'I', 'config', 'Configuration', 'Write SodaCL checks: no duplicate txn_id, under 5% missing channel, currency in GBP, EUR, USD.', 'SodaCL.', "checks for transactions:\n  - duplicate_count(txn_id) = 0\n  - missing_percent(channel) < 5%\n  - invalid_count(currency) = 0:\n      valid values: [GBP, EUR, USD]", 'Syntax.', 'GE suite.', 'Missing valid values.', 'Three checks.', '#lab'),
        Q(9, 'A', 'choose', 'Technology selection', 'Great Expectations, Soda or platform-native rules: how do you choose?', 'Fit.', 'Where data lives (SQL engines favour Soda or native rules; pandas and Spark suit GE), who writes rules, reporting needs, and whether rules should live in the pipeline (Lakeflow expectations, Glue Data Quality, dbt tests).', 'Tooling.', 'Build your own.', 'Choosing by popularity.', 'Fit to data and people.', '#concepts'),
        Q(10, 'A', 'version', 'Scenario', 'An auditor asks which rules passed last month\'s report. What must you have stored?', 'Results.', 'The rule file version that ran, and each check\'s result for that batch, in a results table.', 'Audit.', 'Logs.', 'Overwriting results.', 'Versioned results.', '#concepts'),
        Q(11, 'A', 'coding', 'Coding', 'Write a gate function: STOP if any fail-severity check failed, else PUBLISH.', 'Gate.', "def gate(results):\n    fails = [c for c, ok in results if not ok and c.severity == 'fail']\n    return 'STOP' if fails else 'PUBLISH'", 'Policy.', 'Count warnings too.', 'Stopping on warnings.', 'Fail-severity only.', '#lab',
          output='gate(results) -> STOP'),
        Q(12, 'A', 'ci', 'Scenario', 'How do you test rule changes before they reach production?', 'CI.', 'Run rule files in CI against known-good and known-bad samples; check expected verdicts; review changes like code.', 'Engineering.', 'Run in production with warn.', 'Editing rules live.', 'Tests with samples.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Larkspur Bank\'s rule execution architecture.', 'Placement.', 'Contract checks at ingestion; row rules with quarantine bronze to silver; aggregate and control-total checks with stop gates before the report; rules in Git with CI; one results table; owner and SLA for quarantine; scorecards and alerts from results.', 'Synthesis.', 'One tool everywhere.', 'Rules only at the end.', 'Rules at each stage.', '#concepts'),
        Q(14, 'X', 'quarantine', 'Open-ended', 'What makes quarantine safe rather than a slow leak?', 'Ownership.', 'An owner, a review SLA, ageing alerts, replay of fixed rows, and reporting the held value next to the published figure.', 'Operations.', 'Auto-delete after 30 days.', 'Forgetting held rows.', 'Owned and visible.', '#concepts'),
        Q(15, 'X', 'results', 'Open-ended', 'Why standardise the results schema across engines?', 'One view.', 'Scorecards, alerts, audit and incident tools then work regardless of which engine ran a rule; teams can keep their preferred tool.', 'Architecture.', 'Mandate one tool.', 'Tool-specific dashboards.', 'One results model.', '#concepts'),
    ],
    'mistakes': [
        M('Rules buried in pipeline code', 'Quick.', 'Invisible and untested.', 'Declare as files.', 'Very simple pipelines.'),
        M('Value rules without completeness rules', 'Assumption.', 'Empty columns pass.', 'Pair them.', 'Optional columns.'),
        M('Everything as fail', 'Strictness.', 'Daily stops, overrides.', 'Severity by impact.', 'Regulatory outputs.'),
        M('Quarantine without an owner', 'Pipeline stays green.', 'Silent incompleteness.', 'Owner, SLA, held value.', 'None.')],
    'decision': {'intro': 'Which engine where?', 'rows': [
        ('Pandas or Spark in Python', 'Great Expectations', 'Native batches.'),
        ('SQL warehouse or lakehouse', 'Soda Core or SQL-native rules', 'Pushes down to SQL.'),
        ('Databricks pipelines', 'Lakeflow expectations', 'Rules next to the pipeline.'),
        ('AWS Glue jobs', 'Glue Data Quality (DQDL)', 'Managed.')]},
    'assessment': {
        'quiz': [
            Z('Fail', 'Failing fail-severity checks in the lab?', ['3', '1', '0', '7'], 'Duplicates, currency, pattern.'),
            Z('Warn', 'Which check only warns?', ['Amount range', 'Duplicates', 'Currency', 'Row count'], 'Rare but valid.'),
            Z('Same', 'Do both formats agree?', ['Yes', 'No', 'Only on passes', 'Only on fails'], 'One model.'),
            Z('Held', 'Rows held in quarantine?', ['152', '534', '9,884', '72'], 'Failing checks only.'),
            Z('Mostly', 'Channel completeness observed?', ['96.53%', '95%', '100%', '99.28%'], 'Passes at 95%.'),
            Z('Null', 'Value checks treat nulls as...', ['Ignored', 'Failures', 'Passes and counted', 'Errors'], 'Separate completeness rule.')],
        'assignment': '<p>Write the rules for a dataset you know in both GE and SodaCL form, choose thresholds and severities with reasons, decide stop or quarantine for each output, and design the results table.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rules 3, thresholds and severity 2, stop or quarantine policy 3, results table 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Declare, run, report, act.', 'mostly and percent thresholds.', 'Severity by impact.', 'Nulls need their own rule.', 'Stop for totals, quarantine for rows.', 'One results schema.'],
        'terms': [('Expectation', 'A GE rule.'), ('SodaCL', 'Soda\'s YAML check language.'), ('mostly', 'Share of rows that must pass.'), ('Quarantine', 'Holding failing rows aside.'), ('Gate', 'Decision to publish or stop.')],
        'configs': [('suite.json', 'rule_engine', 'GE-style suite'), ('checks.yml', 'rule_engine', 'SodaCL-style checks'), ('severity', 'Check', 'fail or warn')],
        'practices': ['Rules in Git.', 'Test rules in CI.', 'Store every result.', 'Owner for quarantine.'],
        'talking': ['Standardise results, not necessarily tools.', 'Value rules ignore nulls.', 'Quarantine without an owner is a slow leak.']},
    'references': [
        {'title': 'Great Expectations documentation', 'url': 'https://docs.greatexpectations.io/docs/home/', 'version': '1.x', 'note': 'Expectations and suites.'},
        {'title': 'Soda Core on GitHub', 'url': 'https://github.com/sodadata/soda-core', 'version': '3.x and later', 'note': 'SodaCL is the 3.x check language; Soda 4 adds data contracts.'},
        {'title': 'Databricks: manage data quality with pipeline expectations', 'url': 'https://docs.databricks.com/aws/en/ldp/expectations', 'version': 'current', 'note': 'Native rules.'}],
}
