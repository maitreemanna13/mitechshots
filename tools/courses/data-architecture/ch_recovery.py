"""Chapter: Fault tolerance, idempotency and automated recovery (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/recovery (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'recovery-idempotency',
    'title': 'Fault Tolerance and Automated Recovery: Retry What Can Succeed, Quarantine What Cannot',
    'description': 'Classify failures, retry with backoff and jitter, honour throttling, quarantine poison records, '
                   'and backfill only the partitions a correction touches.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, simulated clock). Step Functions retry and Databricks repair shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Restartability, idempotency and dependency management (Module 8).',
                      'Failure detection, recovery and trade-offs (Module 9).',
                      'Incident management and root cause analysis (this module).'],
    'objectives': [
        'Classify failures as transient, throttling, permanent or data errors, and give each its own response.',
        'Retry with exponential backoff, full jitter, a retry budget and a deadline.',
        'Honour Retry-After instead of hammering a throttled source.',
        'Quarantine poison records and load the rest, rather than failing the whole batch.',
        'Work out which downstream partitions a correction touches, and rebuild only those, idempotently.',
    ],
    'why': '<p>Module 8 made reruns safe. This chapter decides when the platform should rerun by itself, and when it should stop and call a person. "Retry five times" feels safe, but it hammers a throttled source, keeps retrying a dead credential, and fails a whole batch over three bad records.</p>'
           '<p>Over 30 simulated nights, Larkspur Bank\'s card extract succeeds 21 times with no retries. Naive retries also succeed 21 times, while provoking 32 throttling responses and making 5 attempts at an expired credential before anyone is told. Classified retries succeed 29 times, page a person once (at the first attempt on the credentials night), and quarantine 3 poison records while loading the other 49,997. When the source later re-states three days, the platform rebuilds 13 partitions instead of 66. The result equals a full rebuild, and running it twice changes nothing.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Reliability Engineer', 'Data Architect'],
    'outcomes': ['A failure taxonomy with responses.', 'A retry policy per source.', 'Dependency-aware backfill.'],
    'concepts': {
        'simple': ul(
            '<strong>Fault tolerance</strong>: the pipeline keeps producing correct results when parts of it fail.',
            '<strong>Transient</strong> failures (a reset connection) may succeed if you try again. <strong>Permanent</strong> ones (expired credentials) will not.',
            '<strong>Backoff</strong> waits longer after each failure; <strong>jitter</strong> randomises the wait so that many clients don\'t retry at the same moment.',
            '<strong>Quarantine</strong> (a dead-letter table) holds records that cannot be processed, so the rest can be.'),
        'intermediate': '''
<p><strong>Classify, then respond.</strong> <em>Transient</em>: retry with exponential backoff and full jitter, within a budget and a deadline. <em>Throttled</em> (HTTP 429, 503 with Retry-After): wait as long as you are told. <em>Permanent</em> (authentication, permissions, missing object): do not retry; page with the error. <em>Data errors</em> (parse failures, contract breaches): quarantine the bad records and decide by policy whether to load the rest.</p>
<p><strong>Why naive retries hurt.</strong> Retrying every 5 seconds turns one throttle into many: 32 responses with status 429 against 12 for the classified policy. Retrying a permanent error delays the page that would fix it. Retrying a data error fails five times in exactly the same way.</p>
<p><strong>Budgets and deadlines.</strong> Cap attempts (12 here) and stop at the deadline (60 minutes), so the platform gives up while there is still time for a person to act. On flaky nights 11 and 19, the classified policy needed 9 to 10 attempts and about 42 minutes, which is inside the deadline.</p>''',
        'advanced': '''
<p><strong>Full jitter.</strong> Wait a random time between 0 and <code>min(cap, base * 2^attempt)</code>. This spreads retries from many jobs and clears contention quickly. Short random waits can still land inside a throttle window, so a 429 always overrides the backoff with its Retry-After.</p>
<p><strong>Circuit breakers.</strong> When a dependency fails repeatedly across jobs, stop calling it for a cool-down period and fail fast. Downstream jobs then wait on a clear "source down" status rather than piling up retries.</p>
<p><strong>Quarantine policy.</strong> Loading 49,997 of 50,000 records is right for a fraud feature table. For a regulatory total it may be wrong: those three records could be large. Put the threshold in the contract (count, value and criticality) and make quarantined value visible in reconciliation, as an open break (chapter 3).</p>''',
        'architect': '''
<p><strong>Automated backfill.</strong> When a source re-states data, compute the impacted partitions through each transform\'s partition mapping. A day maps to itself in silver, to its ISO week in weekly totals, and to the next seven days in a rolling 7-day table. Three changed days become 3 + 1 + 9 = 13 partitions. Rebuild them in dependency order with partition replacement, then check against a full rebuild in test.</p>
<p><strong>Self-healing with guardrails.</strong> Automate the responses you would make anyway (retry, wait, quarantine, targeted backfill), and record every automated action in the audit log (chapter 7). Escalate to a person when the action is a judgement call: permanent errors, quarantined value above a threshold, or repeated failures.</p>
<p><strong>Where it runs.</strong> Step Functions has Retry and Catch per state, with backoff and jitter. Databricks Jobs can retry tasks and repair failed runs, rerunning only failed tasks and their dependants. Airflow has retries with exponential backoff. Put the classification in code, so platform retries are not spent on permanent errors.</p>''',
    },
    'diagrams': [
        {'id': 'policies', 'title': 'Three policies, thirty nights',
         'caption': 'From the lab: classified retries succeed more, throttle less and page only when a person is needed.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Retry policy comparison</title>
<desc id="rp-d">No retry: 21 nights OK, 9 pages. Naive retry: 21 OK, 32 throttles, 9 pages. Classified: 29 OK, 12 throttles, 1 page, 3 records quarantined.</desc>
<g class="dg-txt"><text x="20" y="30">policy</text><text x="180" y="30">nights OK</text><text x="310" y="30">429s</text><text x="410" y="30">pages</text><text x="510" y="30">quarantined</text></g>
<line class="dg-line" x1="20" y1="40" x2="620" y2="40"/>
<g class="dg-mut"><text x="20" y="70">no retry</text><text x="180" y="70">21</text><text x="310" y="70">0</text><text x="410" y="70">9</text><text x="510" y="70">0</text>
<text x="20" y="105">naive x5</text><text x="180" y="105">21</text><text x="310" y="105">32</text><text x="410" y="105">9</text><text x="510" y="105">0</text></g>
<rect class="dg-acc" x="15" y="120" width="610" height="30"/>
<g class="dg-txt"><text x="20" y="140">classified</text><text x="180" y="140">29</text><text x="310" y="140">12</text><text x="410" y="140">1</text><text x="510" y="140">3</text></g></svg>'''},
        {'id': 'backfill', 'title': 'Three changed days, thirteen partitions',
         'caption': 'Each transform maps a changed day to the partitions it feeds.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="bf-t bf-d" class="dg">
<title id="bf-t">Partition impact</title>
<desc id="bf-d">Source days 9 to 11 November change. silver.daily rebuilds 3 days; gold.weekly_totals rebuilds week 46; gold.rolling_7d rebuilds 9 to 17 November, 9 partitions. 13 of 66 partitions.</desc>
<rect class="dg-warn" x="20" y="50" width="130" height="50"/><text class="dg-txt" x="30" y="72">source 9-11 Nov</text><text class="dg-mut" x="30" y="90">re-stated</text>
<rect class="dg-box" x="200" y="10" width="190" height="35"/><text class="dg-txt" x="210" y="32">silver.daily: 3</text>
<rect class="dg-box" x="200" y="57" width="190" height="35"/><text class="dg-txt" x="210" y="79">gold.weekly_totals: 1</text>
<rect class="dg-box" x="200" y="104" width="190" height="35"/><text class="dg-txt" x="210" y="126">gold.rolling_7d: 9</text>
<line class="dg-line" x1="150" y1="75" x2="200" y2="27"/><line class="dg-line" x1="150" y1="75" x2="200" y2="75"/><line class="dg-line" x1="150" y1="75" x2="200" y2="121"/>
<text class="dg-mut" x="420" y="70">13 of 66 partitions</text><text class="dg-mut" x="420" y="90">equals full rebuild</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare three retry policies over 30 simulated nights, then backfill a three-day source correction.',
        'setup': '<p>Python 3.10 or later; standard library only. The clock is simulated, so results repeat exactly.</p>',
        'steps': [
            '<strong>Run</strong> <code>python recover_lab.py</code>. Why does naive retry succeed no more often than no retry?',
            '<strong>Explain</strong> where the classified policy\'s 12 throttling responses come from, given that it honours Retry-After.',
            '<strong>Remove</strong> the jitter (wait exactly the backoff). What changes, and what would change with 50 jobs sharing the source?',
            '<strong>Add</strong> a rule: quarantine only if the quarantined records are under 0.01% of rows; otherwise fail.',
            '<strong>Add</strong> a monthly totals table and extend <code>impacted</code> for it.',
        ],
        'code': [
            tested('recover.py: failure classes, policies, backfill', 'recovery/recover.py'),
            tested('recover_lab.py', 'recovery/recover_lab.py', 'recovery/recover_lab'),
            tested('test_recover.py', 'recovery/test_recover.py'),
        ],
        'verify': ul('OK nights: none 21, naive 21, classified 29.', 'Night 17: classified pages after 1 attempt; naive tries 5 times.', 'Backfill: 13 of 66 partitions, equal to a full rebuild, idempotent.'),
        'extend': ul('Add a circuit breaker shared across nights.', 'Write the backfill as Delta replaceWhere statements.'),
    },
    'scenarios': [
        {'id': 'sc-throttle', 'title': 'The retries that caused the outage', 'industry': 'Banking', 'kind': 'Retry storm', 'context': '40 jobs share a source API.', 'architecture': 'Orchestrated extracts.', 'volume': 'Thousands of calls.',
         'problem': 'Source throttled everyone.', 'symptoms': ul('429 storms.', 'All extracts late.'), 'impact': 'Morning reports missed.',
         'investigation': ol('Call logs.'), 'root_cause': 'Fixed 5-second retries, no jitter.', 'mitigation': 'Staggered start.',
         'solution': 'Exponential backoff with full jitter; honour Retry-After; shared circuit breaker.',
         'steps': ol('Classify.', 'Backoff and jitter.', 'Breaker.'),
         'code': snippet('Step Functions retry (untested)', '''"Retry": [{
  "ErrorEquals": ["States.TaskFailed", "Source.Transient"],
  "IntervalSeconds": 30, "BackoffRate": 2.0, "MaxAttempts": 8,
  "MaxDelaySeconds": 900, "JitterStrategy": "FULL"
}],
"Catch": [{"ErrorEquals": ["Source.AuthError"], "Next": "PageOnCall"}]''', 'json', 'untested'),
         'alternatives': ul('Rate-limited queue.'), 'tradeoffs': 'Longer worst case.', 'validation': 'Load test.', 'monitoring': '429 rate.',
         'interview': '"Retries are load; spread them out."'},
        {'id': 'sc-auth', 'title': 'Five attempts at a dead credential', 'industry': 'Banking', 'kind': 'Permanent error', 'context': 'Rotated secret.', 'architecture': 'Extract job.', 'volume': 'One night.',
         'problem': 'Late page.', 'symptoms': ul('Retries all failed identically.'), 'impact': 'Lost hours.',
         'investigation': ol('Error class.'), 'root_cause': 'Retrying everything.', 'mitigation': 'Secret fixed.',
         'solution': 'Never retry permanent errors; page at once with the error.',
         'steps': ol('Error taxonomy.', 'Map to response.'), 'code': snippet('Classify', '''RETRY = (ConnectionError, TimeoutError)
NEVER = (PermissionError, FileNotFoundError, AuthError)''', 'python', 'illustrative'),
         'alternatives': ul('Secret expiry alerts.'), 'tradeoffs': 'Taxonomy upkeep.', 'validation': 'Inject auth failure.', 'monitoring': 'Time to page.',
         'interview': '"A retry that cannot succeed only delays the page."'},
        {'id': 'sc-restate', 'title': 'The three-day restatement', 'industry': 'Banking', 'kind': 'Backfill', 'context': 'Source corrected data.', 'architecture': 'Daily, weekly and rolling tables.', 'volume': '3 days.',
         'problem': 'Which partitions to rebuild?', 'symptoms': ul('Full rebuild takes hours.'), 'impact': 'Late correction.',
         'investigation': ol('Partition mapping per transform.'), 'root_cause': 'No impact model.', 'mitigation': 'Full rebuild.',
         'solution': 'Partition mappings in metadata; targeted, idempotent rebuild in dependency order.',
         'steps': ol('Map.', 'Rebuild.', 'Verify.'), 'code': snippet('Delta replaceWhere (untested)', '''(df.write.format("delta").mode("overwrite")
   .option("replaceWhere", "day BETWEEN '2026-11-09' AND '2026-11-17'")
   .saveAsTable("larkspur.gold.rolling_7d"))''', 'python', 'untested'),
         'alternatives': ul('Full rebuild.'), 'tradeoffs': 'Mapping upkeep.', 'validation': 'Equals full rebuild in test.', 'monitoring': 'Backfill runs.',
         'interview': '"A rolling window spreads one changed day over seven partitions."'},
    ],
    'questions': [
        Q(1, 'E', 'classes', 'Conceptual', 'Name four failure classes and their responses.', 'Taxonomy.', 'Transient: backoff retry. Throttled: wait Retry-After. Permanent: page, no retry. Data error: quarantine.', 'Foundations.', 'Retry all.', 'One response for all.', 'Classify.'),
        Q(2, 'E', 'jitter', 'Multiple choice', 'Why add jitter to backoff?', 'Spread.', 'So many clients do not retry at the same moment.', 'Retries.', 'Faster retries.', 'Synchronised retries.', 'Spread load.', '#concepts',
          options=['To spread retries from many clients', 'To retry faster', 'To avoid logging', 'To skip permanent errors'], answer=0),
        Q(3, 'E', 'perm', 'Conceptual', 'Should you retry an expired credential?', 'No.', 'No: page immediately; retries only delay the fix.', 'Retries.', 'Yes.', 'Retrying everything.', 'Page.'),
        Q(4, 'E', 'quarantine', 'Conceptual', 'What is a quarantine (dead-letter) table?', 'Hold.', 'A table of records that failed processing, with the reason, so the rest can load and they can be fixed later.', 'Data errors.', 'Delete.', 'Failing whole batch.', 'Hold and fix.'),
        Q(5, 'I', 'naive', 'Scenario', 'Why did naive retries succeed no more often than none?', 'Spacing.', 'Retrying 5 seconds later hits the throttle window and short flaky periods, and retries permanent and data errors that cannot succeed.', 'Analysis.', 'More attempts.', 'Fixed short intervals.', 'Wrong spacing and classes.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a full-jitter backoff delay function.', 'Formula.', "import random\ndef delay(attempt, base=30, cap=900, rng=random):\n    return rng.uniform(0, min(cap, base * 2 ** (attempt - 1)))", 'Retries.', 'Equal jitter.', 'No cap.', 'Uniform up to capped exponential.', '#lab',
          output='attempts 1-5 bounds: 30, 60, 120, 240, 480 seconds'),
        Q(7, 'I', 'budget', 'Scenario', 'Why have both a retry cap and a deadline?', 'Limits.', 'The cap bounds load; the deadline leaves time for a person to act before the report is due.', 'Policy.', 'Infinite retries.', 'No deadline.', 'Both.', '#concepts'),
        Q(8, 'I', 'sql', 'SQL', 'Which rolling_7d partitions depend on changed days?', 'Window.', "SELECT DISTINCT r.day\nFROM rolling_days r JOIN changed_days c\n  ON r.day BETWEEN c.day AND c.day + INTERVAL 6 DAYS\nORDER BY r.day;", 'Backfill.', 'All partitions.', 'Only the changed days.', 'Forward window.', '#lab',
          output='9 rows: 2026-11-09 .. 2026-11-17'),
        Q(9, 'A', 'qpolicy', 'Scenario', 'Three records are quarantined from a regulatory feed. Load the rest?', 'Policy.', 'Only if the contract allows: under a count and value threshold, with the quarantined value shown as an open break in reconciliation.', 'Contracts.', 'Always.', 'Hiding quarantined value.', 'Contracted threshold.', '#concepts'),
        Q(10, 'A', 'breaker', 'Scenario', 'When do you add a circuit breaker?', 'Shared dependency.', 'When many jobs call a dependency that fails for long periods: fail fast for a cool-down instead of piling up retries.', 'Resilience.', 'Never.', 'Retry storms.', 'Shared failures.', '#concepts'),
        Q(11, 'A', 'repair', 'Scenario', 'A 20-task job fails at task 14. How do you recover?', 'Repair.', 'Repair the run: rerun failed tasks and their dependants only, relying on idempotent writes.', 'Orchestration.', 'Rerun all.', 'Non-idempotent tasks.', 'Repair run.', '#concepts'),
        Q(12, 'A', 'auto', 'Scenario', 'What should never be automated in recovery?', 'Judgement.', 'Decisions with judgement: loading partial regulatory data over threshold, deleting data, repeated failures after the budget; escalate those.', 'Guardrails.', 'Everything.', 'Full autopilot.', 'Judgement calls.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design automated recovery for Larkspur Bank\'s platform.', 'Components.', 'Error taxonomy in a shared library; per-source retry policy (backoff, jitter, cap, deadline, Retry-After); circuit breakers for shared sources; quarantine tables with thresholds in contracts; partition mappings and targeted backfill; repair runs; every automated action audited; escalation rules.', 'Synthesis.', 'Retry everything.', 'Unaudited automation.', 'Classify and guard.', '#concepts'),
        Q(14, 'X', 'exactly', 'Open-ended', 'Retries plus at-least-once delivery: how do you avoid duplicates?', 'Idempotency.', 'Idempotent sinks: MERGE on event id, partition replacement, or a processed-batch registry; retries then become safe.', 'Design.', 'Exactly-once claims.', 'Appending on retry.', 'Idempotent sinks.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools support recovery on Databricks and AWS?', 'Stack.', 'Databricks job retries and repair runs, Delta replaceWhere and MERGE; Step Functions Retry/Catch with jitter; SQS dead-letter queues; Airflow retries with exponential backoff.', 'Tooling.', 'Custom only.', 'Platform retries for all errors.', 'Classify in code.', '#concepts'),
    ],
    'mistakes': [
        M('Retry everything', 'Simple.', 'Storms and late pages.', 'Classify errors.', 'Purely transient sources.'),
        M('Fixed short intervals', 'Predictable.', 'Throttling.', 'Backoff with jitter.', 'Single client.'),
        M('Fail batch on one bad record', 'Strict.', 'Lost nights.', 'Quarantine with threshold.', 'Regulatory feeds over threshold.'),
        M('Full rebuild for every correction', 'Simple.', 'Slow.', 'Partition mappings.', 'Small tables.')],
    'decision': {'intro': 'Which response for which failure?', 'rows': [
        ('Transient', 'Backoff with full jitter, cap, deadline', 'Likely to succeed.'),
        ('Throttled', 'Wait Retry-After', 'Source asked.'),
        ('Permanent', 'Page, no retry', 'Needs a person.'),
        ('Bad records', 'Quarantine under threshold', 'Load the rest.')]},
    'assessment': {
        'quiz': [
            Z('OK', 'Nights OK with classified retries?', ['29', '21', '30', '27'], 'Of 30.'),
            Z('429', 'Throttles with naive retries?', ['32', '12', '0', '66'], 'Too fast.'),
            Z('Auth', 'Attempts on night 17 (classified)?', ['1', '5', '12', '0'], 'Permanent.'),
            Z('Q', 'Rows loaded on poison night?', ['49,997', '50,000', '0', '3'], 'Quarantine.'),
            Z('Parts', 'Partitions rebuilt?', ['13', '66', '3', '9'], 'Targeted.'),
            Z('Roll', 'rolling_7d partitions?', ['9', '3', '7', '1'], 'Forward window.')],
        'assignment': '<p>For a pipeline you know, write the error taxonomy and responses, the retry policy per source, the quarantine thresholds, the partition mappings for backfill, and the escalation rules.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: taxonomy 3, retry policy 2, quarantine 2, backfill and escalation 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Classify before retrying.', 'Backoff, full jitter, cap, deadline.', 'Honour Retry-After.', 'Never retry permanent errors.', 'Quarantine with thresholds.', 'Backfill by partition mapping.'],
        'terms': [('Full jitter', 'Random wait up to the backoff.'), ('Retry budget', 'Maximum attempts.'), ('Circuit breaker', 'Fail fast after repeated failures.'), ('Dead-letter table', 'Quarantined records.'), ('Partition mapping', 'Which outputs an input partition feeds.')],
        'configs': [('DEADLINE_S', 'recover.py', '3600'), ('attempt cap', 'recover.py', '12'), ('backoff', 'recover.py', '30 s doubling, cap 900 s')],
        'practices': ['Taxonomy in a shared library.', 'Audit automated actions.', 'Contracted quarantine thresholds.', 'Test backfill against full rebuild.'],
        'talking': ['Retries are load; spread them out.', 'A retry that cannot succeed only delays the page.', 'One changed day can touch seven partitions.']},
    'references': [
        {'title': 'Amazon Builders\' Library: timeouts, retries and backoff with jitter', 'url': 'https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter', 'version': 'current', 'note': 'Jitter.'},
        {'title': 'AWS Step Functions: error handling', 'url': 'https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html', 'version': 'current', 'note': 'Retry and Catch.'},
        {'title': 'Databricks: repair job failures', 'url': 'https://docs.databricks.com/aws/en/jobs/repair-job-failures', 'version': 'current', 'note': 'Repair runs.'},
        {'title': 'Martin Fowler: CircuitBreaker', 'url': 'https://martinfowler.com/bliki/CircuitBreaker.html', 'version': '2014', 'note': 'Pattern.'}],
}
