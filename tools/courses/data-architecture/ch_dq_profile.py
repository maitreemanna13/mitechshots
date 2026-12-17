"""Chapter: Data quality dimensions and profiling (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/dq_profile (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'quality-dimensions-profiling',
    'title': 'Data Quality Dimensions and Profiling: Measure Before You Enforce',
    'description': 'Profile a day of transactions, score completeness, validity, uniqueness, consistency, '
                   'timeliness and accuracy, and turn the profile into confirmed rules.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Data generated with a fixed seed.',
    'lab_minutes': 35,
    'prerequisites': ['Configurable data quality rules (Module 8).', 'Critical data elements (Module 13).'],
    'objectives': [
        'Name the six common quality dimensions and give a check for each.',
        'Profile columns: nulls, distinct values, patterns, ranges and outliers.',
        'Score dimensions and read what the scores hide.',
        'Turn a profile into suggested rules, and know why a person must confirm them.',
        'Choose between row-share scores and impact measures.',
    ],
    'why': '<p>Larkspur Bank, a fictional bank, sends a daily transaction report to its regulator. The pipeline that builds it has not failed in a year, yet the regulator has queried the totals twice. Nobody has measured what the data actually looks like.</p>'
           '<p>The lab profiles 10,038 transactions from one day. The pattern profile finds lower-case account IDs, and the value profile finds three bad currency codes. The data also has 380 missing channels and 38 replayed records. Every dimension scores above 96%, and accuracy scores 99.51%. Yet the total is 51.1% too high, because 11 amounts have a misplaced decimal point and 38 payments have the wrong sign. A score that counts rows says the data is fine; a score that weighs impact says the report is wrong.</p>',
    'roles': ['Data Engineer', 'Data Quality Analyst', 'Data Steward', 'Data Architect'],
    'outcomes': ['A profile of a real dataset.', 'Dimension scores with impact.', 'A list of suggested rules for review.'],
    'concepts': {
        'simple': ul(
            '<strong>Completeness</strong>: required values are present.',
            '<strong>Validity</strong>: values have the right format and come from the allowed set.',
            '<strong>Uniqueness</strong>: each real thing appears once. <strong>Consistency</strong>: values agree with each other (a refund is negative, the value date is not before the booking).',
            '<strong>Timeliness</strong>: data arrives when needed. <strong>Accuracy</strong>: values match reality or a system of record.'),
        'intermediate': '''
<p><strong>Profiling.</strong> For each column, count nulls and distinct values, show the most common values and <em>patterns</em> (letters to A or a, digits to 9), and give ranges, medians and outliers for numbers. Patterns find formatting problems fast: <code>AA99999999</code> for 9,961 account IDs and <code>aa99999999</code> for 77. Value counts find <code>'GBP '</code> with a trailing space, <code>'gbp'</code> and <code>'XXX'</code>.</p>
<p><strong>Dimension scores.</strong> Each score is the share of rows (or keys) that pass a check: 96.21% of rows have a channel, and 99.62% of rows are unique. Scores are easy to trend and compare. They are also easy to misread, as the accuracy result shows.</p>
<p><strong>Suggested rules.</strong> A profile shows what is normal: <code>txn_id</code> is never null, <code>type</code> is one of three values, and amounts usually lie between -286 and 1,201. Tools can propose these as rules, but a person must confirm each one. Large amounts are rare, not wrong, so that range should warn, not fail.</p>''',
        'advanced': '''
<p><strong>Rows against impact.</strong> 49 of 10,000 amounts are wrong, so accuracy is 99.51%. Those 49 rows add 242,388 to a total of 474,561, which is +51.1%. For financial data, measure impact as well as the share of rows: the value affected, the share of the total, and the largest single error. Regulators see totals, not row shares.</p>
<p><strong>Accuracy needs a reference.</strong> You cannot measure accuracy from the data alone; you need a system of record, a control total or a sample checked by hand. The lab keeps the true amount from the source. In practice, accuracy checks are often reconciliations (chapter 3).</p>
<p><strong>Heavy tails.</strong> Payment amounts are heavy-tailed. An interquartile-range rule flags 488 normal large payments as outliers. Use percentiles or log scales for amounts, and compare against each account\'s own history for fraud-style checks.</p>''',
        'architect': '''
<p><strong>Profile continuously.</strong> Profile every load and store the profile (nulls, distinct counts, patterns, ranges) as metadata. Comparing today\'s profile with last week\'s finds drift (chapter 4) before rules exist for it.</p>
<p><strong>Dimensions by use.</strong> Decide which dimensions matter for each critical data element and consumer. For the regulatory report, accuracy and completeness of amounts dominate. For a marketing list, validity of contact details matters more. Thresholds follow the CDE work in Module 13.</p>
<p><strong>From profile to contract.</strong> Confirmed rules become part of the dataset\'s contract with its producer, are enforced in the pipeline (chapter 2), and their results feed scorecards (chapter 10). Profiling is where that chain starts.</p>''',
    },
    'diagrams': [
        {'id': 'dims', 'title': 'Six dimensions, one day of transactions',
         'caption': 'From the lab: every score is above 96%, but the total is 51.1% too high.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="dm-t dm-d" class="dg">
<title id="dm-t">Quality dimension scores</title>
<desc id="dm-d">Completeness 96.21%, validity 98.17%, uniqueness 99.62%, consistency 99.32%, timeliness 99.66%, accuracy 99.51%. Total amount 51.1% above the system of record.</desc>
<g class="dg-mut"><text x="20" y="35">completeness</text><text x="20" y="60">validity</text><text x="20" y="85">uniqueness</text><text x="20" y="110">consistency</text><text x="20" y="135">timeliness</text><text x="20" y="160">accuracy (rows)</text></g>
<rect class="dg-box" x="150" y="23" width="289" height="16"/><rect class="dg-box" x="150" y="48" width="295" height="16"/><rect class="dg-box" x="150" y="73" width="299" height="16"/>
<rect class="dg-box" x="150" y="98" width="298" height="16"/><rect class="dg-box" x="150" y="123" width="299" height="16"/><rect class="dg-box" x="150" y="148" width="299" height="16"/>
<g class="dg-txt"><text x="460" y="35">96.21%</text><text x="460" y="60">98.17%</text><text x="460" y="85">99.62%</text><text x="460" y="110">99.32%</text><text x="460" y="135">99.66%</text><text x="460" y="160">99.51%</text></g>
<rect class="dg-warn" x="150" y="178" width="470" height="24"/><text class="dg-txt" x="160" y="195">but the total is +51.1% against the system of record</text></svg>'''},
        {'id': 'flow', 'title': 'From profile to enforced rule',
         'caption': 'Profiling proposes; a person confirms; the pipeline enforces.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="pf-t pf-d" class="dg">
<title id="pf-t">Profile to rule</title>
<desc id="pf-d">Profile each load, suggest rules from what is normal, have a steward confirm or change them, enforce them in the pipeline, and track results on a scorecard.</desc>
<rect class="dg-box" x="10" y="40" width="110" height="45"/><text class="dg-txt" x="25" y="67">profile</text>
<rect class="dg-box" x="140" y="40" width="110" height="45"/><text class="dg-txt" x="155" y="67">suggest</text>
<rect class="dg-acc" x="270" y="40" width="110" height="45"/><text class="dg-txt" x="285" y="67">confirm</text>
<rect class="dg-box" x="400" y="40" width="110" height="45"/><text class="dg-txt" x="415" y="67">enforce</text>
<rect class="dg-box" x="530" y="40" width="100" height="45"/><text class="dg-txt" x="540" y="67">scorecard</text>
<line class="dg-line" x1="120" y1="62" x2="140" y2="62"/><line class="dg-line" x1="250" y1="62" x2="270" y2="62"/><line class="dg-line" x1="380" y1="62" x2="400" y2="62"/><line class="dg-line" x1="510" y1="62" x2="530" y2="62"/></svg>'''},
    ],
    'lab': {
        'goal': 'Profile a day of transactions, score six dimensions with impact, and propose rules.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python profile_lab.py</code>. Which finding would you raise with the source team first?',
            '<strong>Find</strong> the misplaced-decimal rows: which profile statistic points at them?',
            '<strong>Add</strong> an impact measure for consistency: the value of payments with the wrong sign.',
            '<strong>Change</strong> the timeliness limit from 6 hours to 1 hour. Does the score still mean the same thing?',
            '<strong>Decide</strong> which suggested rules you would accept, change or reject, and why.',
        ],
        'code': [
            tested('dqprofile.py: generator, profile, dimensions, suggestions', 'dq_profile/dqprofile.py'),
            tested('profile_lab.py', 'dq_profile/profile_lab.py', 'dq_profile/profile_lab'),
            tested('test_profile.py', 'dq_profile/test_profile.py'),
        ],
        'verify': ul('10,038 rows; 38 duplicates; 380 missing channels.', 'Six dimension scores between 96.21% and 99.66%.', 'Total +51.1% against the system of record from 49 inaccurate rows.'),
        'extend': ul('Profile a Delta table on Databricks Free Edition with <code>DESCRIBE DETAIL</code> and summary statistics.', 'Store each day\'s profile and compare two days.'),
    },
    'scenarios': [
        {'id': 'sc-decimal', 'title': 'The misplaced decimal', 'industry': 'Banking', 'kind': 'Accuracy', 'context': 'A source changed amount format from pence to pounds for one channel.', 'architecture': 'Daily batch.', 'volume': '11 rows a day.',
         'problem': 'Report total 51% too high.', 'symptoms': ul('Row-level checks green.', 'Maximum amount 163,740.'), 'impact': 'Regulator query.',
         'investigation': ol('Profiled max and percentiles.', 'Compared with system of record.'), 'root_cause': 'Unit change upstream.', 'mitigation': 'Corrected rows.',
         'solution': 'Impact-weighted accuracy and a control-total check against the ledger.',
         'steps': ol('Profile.', 'Add control total.', 'Agree units in the contract.'), 'code': snippet('Check', '''abs(pipeline_total - ledger_total) / ledger_total <= 0.0001''', 'text'),
         'alternatives': ul('Per-account history checks.'), 'tradeoffs': 'Needs ledger feed.', 'validation': 'Back-test.', 'monitoring': 'Daily difference.',
         'interview': '"Row-share scores hide the size of errors."'},
        {'id': 'sc-pattern', 'title': 'Lower-case account IDs', 'industry': 'Banking', 'kind': 'Validity', 'context': 'One channel sent lower-case IDs.', 'architecture': 'Joins to accounts.', 'volume': '77 rows.',
         'problem': 'Transactions not joined to accounts.', 'symptoms': ul('Unmatched transactions.'), 'impact': 'Missing from per-account totals.',
         'investigation': ol('Pattern profile.'), 'root_cause': 'Case not normalised.', 'mitigation': 'Upper-cased on load.',
         'solution': 'Pattern rule from the profile, confirmed by the steward, and normalisation at ingestion.',
         'steps': ol('Profile patterns.', 'Confirm rule.', 'Normalise.'), 'code': snippet('Pattern', '''re.sub(r'[A-Z]', 'A', re.sub(r'[a-z]', 'a', re.sub(r'\\d', '9', v)))''', 'python'),
         'alternatives': ul('Case-insensitive joins.'), 'tradeoffs': 'Hides source issue.', 'validation': 'Join rate.', 'monitoring': 'Pattern counts.',
         'interview': '"Patterns find formatting problems in seconds."'},
        {'id': 'sc-tail', 'title': 'The rule that failed every day', 'industry': 'Banking', 'kind': 'Rules', 'context': 'Auto-generated range rule from IQR.', 'architecture': 'Rule engine.', 'volume': '488 rows a day.',
         'problem': 'Pipeline failed daily on valid large payments.', 'symptoms': ul('Overrides became routine.'), 'impact': 'Real alerts ignored.',
         'investigation': ol('Reviewed rule origin.'), 'root_cause': 'Unconfirmed suggestion; heavy tail.', 'mitigation': 'Changed to warn.',
         'solution': 'Percentile ranges that warn, confirmed by a person; per-account checks for unusual amounts.',
         'steps': ol('Review suggestions.', 'Set severity.', 'Monitor.'), 'code': snippet('Range', '''amount between p0.1 and p99.9   -- warn, do not fail''', 'sql'),
         'alternatives': ul('Log-scale bounds.'), 'tradeoffs': 'Fewer catches.', 'validation': 'False alarm rate.', 'monitoring': 'Warnings per day.',
         'interview': '"Profiling proposes; people decide."'},
    ],
    'questions': [
        Q(1, 'E', 'dims', 'Conceptual', 'Name six common data quality dimensions.', 'Six.', 'Completeness, validity, uniqueness, consistency, timeliness and accuracy.', 'Foundations.', 'Integrity, conformity.', 'Mixing dimensions with rules.', 'Six dimensions.'),
        Q(2, 'E', 'accuracy', 'Multiple choice', 'What do you need to measure accuracy?', 'Reference.', 'A reference: a system of record, control total or checked sample.', 'Concepts.', 'A profile.', 'Measuring accuracy from the data alone.', 'A reference.', '#concepts',
          options=['A reference such as a system of record', 'Only the data itself', 'A larger sample of the same data', 'A schema'], answer=0),
        Q(3, 'E', 'pattern', 'Conceptual', 'What is a pattern profile?', 'Shapes.', 'Counting value shapes, with letters mapped to A or a and digits to 9, to find formatting problems.', 'Profiling.', 'Regex rules.', 'Checking values one by one.', 'Shape counts.'),
        Q(4, 'E', 'consistency', 'Conceptual', 'Give two consistency checks for transactions.', 'Agreement.', 'Refunds are negative and payments positive; the value date is not before the booking date.', 'Dimensions.', 'Cross-table totals.', 'Confusing with validity.', 'Fields agree.'),
        Q(5, 'I', 'hide', 'Scenario', 'Accuracy is 99.51% but the total is 51% too high. How?', 'Magnitude.', 'A few rows with huge errors (misplaced decimals) dominate the total; a row-share score treats them like small errors.', 'Measurement.', 'Weighted scores.', 'Trusting row shares.', 'Impact matters.', '#lab'),
        Q(6, 'I', 'iqr', 'Scenario', 'An IQR rule flags 488 payments a day. What is wrong?', 'Tails.', 'Payment amounts are heavy-tailed; IQR bounds are too tight. Use percentiles or log scales, and warn rather than fail.', 'Rules.', 'Per-account history.', 'Failing on rare but valid values.', 'Heavy tails.', '#lab'),
        Q(7, 'I', 'suggest', 'Scenario', 'A tool proposes 30 rules from a profile. Enforce them all?', 'Review.', 'No: a person confirms each rule, adjusts thresholds and chooses severity; the profile only shows what was normal on that day.', 'Process.', 'Enforce as warnings first.', 'Auto-enforcing.', 'Confirm first.', '#concepts'),
        Q(8, 'I', 'coding', 'Coding', 'Write a function that returns the shape of a string (A, a, 9).', 'Regex.', "import re\ndef pattern(v):\n    return re.sub(r'[A-Z]', 'A', re.sub(r'[a-z]', 'a', re.sub(r'\\d', '9', v)))", 'Profiling.', 'Character loop.', 'Forgetting lower case.', 'Three substitutions.', '#lab',
          output="pattern('AC12345678') -> 'AA99999999'"),
        Q(9, 'A', 'impact', 'Scenario', 'How would you report accuracy for the regulatory amount column?', 'Two measures.', 'Row share plus impact: value of inaccurate amounts, share of total, largest single error, against the ledger.', 'Reporting.', 'Row share only.', 'Hiding magnitude.', 'Rows and value.', '#concepts'),
        Q(10, 'A', 'sql', 'SQL', 'Write a profile query for currency: count per value and per trimmed upper-case value.', 'GROUP BY.', "SELECT currency, upper(trim(currency)) AS normalised, COUNT(*) AS n\nFROM transactions\nGROUP BY currency, upper(trim(currency))\nORDER BY n DESC;", 'Profiling.', 'Pattern query.', 'Only counting distinct.', 'Count by value.', '#lab',
          output="GBP  | GBP | 7958\nEUR  | EUR | 1508\nUSD  | USD | 465\nXXX  | XXX | 48\nGBP  | GBP | 31\ngbp  | GBP | 28"),
        Q(11, 'A', 'timeliness', 'Scenario', 'Timeliness is 99.66% with a 6-hour limit. The report runs at 02:00. Is that the right check?', 'Use.', 'Measure against the report\'s cut-off: rows booked yesterday that arrived after 02:00 are what matters, not a generic 6-hour lag.', 'Dimensions.', 'Generic SLA.', 'Measuring without the consumer.', 'Measure against the cut-off.', '#concepts'),
        Q(12, 'A', 'store', 'Scenario', 'Why store each day\'s profile?', 'Drift.', 'To compare profiles over time and find drift (new patterns, changed ranges, rising nulls) before rules exist for it.', 'Operations.', 'Recompute on demand.', 'Profiling once.', 'Trend and drift.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design profiling for Larkspur Bank\'s regulatory pipeline.', 'Components.', 'Profile every load into a metadata table; dimension scores with impact for CDEs; suggestions reviewed by stewards; confirmed rules in the contract and pipeline; profile comparisons for drift; scorecards.', 'Synthesis.', 'Tool-only.', 'One-off profiling.', 'Continuous profiling.', '#concepts'),
        Q(14, 'X', 'choose', 'Open-ended', 'Which dimensions matter most for a regulatory transaction report, and why?', 'Use.', 'Accuracy and completeness of amounts and transactions, then timeliness against the cut-off and uniqueness; validity matters where it breaks joins.', 'Judgement.', 'All equal.', 'Same thresholds everywhere.', 'By consumer impact.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools profile data on Databricks or AWS?', 'Options.', 'Databricks data profiling (Lakehouse Monitoring) and notebook summaries; AWS Glue Data Quality and DataBrew; open-source profilers such as ydata-profiling; or a few SQL queries stored as metadata.', 'Tooling.', 'Spreadsheets.', 'Buying before knowing what to measure.', 'Fit and store results.', '#concepts'),
    ],
    'mistakes': [
        M('Reporting only row shares', 'Simple.', 'Large errors hidden.', 'Add impact measures.', 'Non-financial data.'),
        M('Auto-enforcing suggested rules', 'Fast.', 'Daily false failures.', 'People confirm rules.', 'None.'),
        M('Measuring accuracy without a reference', 'No reference available.', 'False confidence.', 'Reconcile with a system of record.', 'None.'),
        M('Profiling once', 'Project task.', 'Drift missed.', 'Profile every load.', 'Static reference data.')],
    'decision': {'intro': 'Which check for which dimension?', 'rows': [
        ('Completeness', 'Null and missing-record counts', 'Required fields and expected rows.'),
        ('Validity', 'Patterns and allowed values', 'Format and domain.'),
        ('Accuracy', 'Compare with system of record', 'Needs a reference.'),
        ('Timeliness', 'Arrival against the consumer\'s cut-off', 'Use-specific.')]},
    'assessment': {
        'quiz': [
            Z('Dup', 'Replayed records in the lab?', ['38', '380', '77', '11'], 'Uniqueness.'),
            Z('Null', 'Missing channels?', ['380', '38', '0', '77'], 'Completeness.'),
            Z('Acc', 'Accuracy score (rows)?', ['99.51%', '96.21%', '51.1%', '100%'], 'Rows.'),
            Z('Tot', 'Total against the system of record?', ['+51.1%', '-51.1%', '0%', '+0.5%'], 'Impact.'),
            Z('Pat', 'Pattern of a valid account ID?', ['AA99999999', 'aa99999999', 'A9999999', '9999999999'], 'Profile.'),
            Z('Cur', 'Bad currency values found?', ['XXX, GBP with a space, gbp', 'EUR only', 'None', 'USD'], 'Validity.')],
        'assignment': '<p>Profile a dataset you know, score the six dimensions with at least one impact measure, list suggested rules, and decide for each whether to accept, change or reject it.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: profile 3, dimension scores 2, impact 2, rule decisions 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Six dimensions.', 'Profile: nulls, distinct, patterns, ranges.', 'Accuracy needs a reference.', 'Rows hide magnitude.', 'Heavy tails need percentiles.', 'People confirm rules.'],
        'terms': [('Profile', 'Summary statistics of a column.'), ('Pattern', 'Shape of a value.'), ('Dimension', 'Aspect of quality.'), ('Control total', 'Independent total to compare against.'), ('Heavy tail', 'Rare very large values.')],
        'configs': [('CURRENCIES', 'dqprofile.py', 'Allowed codes'), ('timedelta(hours=6)', 'dqprofile.dimensions', 'Timeliness limit'), ('n=1000', 'dqprofile.profile', 'Percentile resolution')],
        'practices': ['Profile every load.', 'Impact for financial data.', 'Store profiles.', 'Review suggestions.'],
        'talking': ['Row-share scores hide the size of errors.', 'Patterns find formatting problems in seconds.', 'Profiling proposes; people decide.']},
    'references': [
        {'title': 'DAMA UK', 'url': 'https://www.dama-uk.org/', 'version': 'current', 'note': 'Publisher of the six primary dimensions for data quality assessment (2013).'},
        {'title': 'Databricks: data profiling', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/data-profiling', 'version': 'current', 'note': 'Profiles and drift.'},
        {'title': 'AWS Glue Data Quality', 'url': 'https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html', 'version': 'current', 'note': 'Rules and recommendations.'}],
}
