"""Chapter: error handling, notifications and extensibility (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/errors. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'errors-notifications-extensibility',
    'title': 'Error Handling, Notifications and Extensibility',
    'description': 'Classify failures, retry only what can recover, send each alert to the person who can act, group '
                   'repeats, and add new plug-ins without changing the framework.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Patterns apply to any orchestrator\'s retries and callbacks.',
    'lab_minutes': 40,
    'prerequisites': ['Restartability, idempotency and dependency management (this module).'],
    'objectives': [
        'Classify failures as transient, data, configuration or bug, and treat unknown errors as bugs.',
        'Retry transient failures with exponential back-off and a limit; never retry the others.',
        'Route each alert by class and owner from metadata.',
        'Group repeated alerts with one cause into one message.',
        'Add notifiers and other plug-ins through a checked registry.',
    ],
    'why': '<p>On a bad night Calder Mutual\'s on-call engineer received dozens of messages: every retry of every timeout, each one looking urgent. Among them was one that mattered, a missing column in claims history, which only the dataset owner could fix. It was found at 9 a.m.</p>'
           '<p>A framework running hundreds of datasets has to be calm about failures. In the lab, nine failures in one night are classified. Retries with back-off recover five of the six timeouts. The four final failures go to four different audiences. One alert per failed attempt would have meant sixteen messages; the grouped view turns six timeouts into two. A new pager notifier is added as a plug-in, and a broken plug-in is refused when it registers.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['An error classification.', 'Retry and routing policies in metadata.', 'A plug-in registry.'],
    'concepts': {
        'simple': ul(
            '<strong>Transient error</strong>: a failure that may succeed if tried again later, such as a timeout.',
            '<strong>Permanent error</strong>: one that will fail again until someone changes data, configuration or code.',
            '<strong>Exponential back-off</strong>: waiting longer after each failed attempt: 30, 60, 120 seconds.',
            '<strong>Routing</strong>: sending an alert to whoever can act on it.',
            '<strong>Plug-in</strong>: code added to the framework through a defined interface, without changing the framework.'),
        'intermediate': '''
<p><strong>Four classes.</strong> <em>Transient</em>: timeouts, lost connections, rate limits. <em>Data</em>: the input broke a rule (a required column missing). <em>Config</em>: metadata or settings are wrong (a credential reference that does not exist). <em>Bug</em>: the framework\'s own code failed. Only transient errors are retried. The lab maps exception types to classes in metadata; anything not listed is a bug, so a new kind of failure is investigated rather than retried blindly.</p>
<p><strong>Retries with back-off and a limit.</strong> Three retries waiting 30, 60 and 120 seconds give a struggling system room to recover. In the lab, four timeouts recover after one to three retries; brokers is still failing after the third and is escalated. Production systems add <em>jitter</em>, a random part of each wait, so that many tasks that failed together do not all retry at the same moment.</p>
<p><strong>Retrying is only safe if steps are idempotent.</strong> That is why the previous chapter came first.</p>''',
        'advanced': '''
<p><strong>Route by class and owner.</strong> Transient failures that persist go to platform on-call. Data errors go to the dataset owner recorded in metadata, with the failing rule and examples. Configuration errors go to the platform team, bugs to the framework team with the stack trace. In the lab each of the four final failures reaches a different audience, and none of them sees the other three.</p>
<p><strong>Alert on outcomes, not attempts.</strong> Sending a message on every failed attempt would have produced 16 that night; sending one per final failure produced 4. Retries that succeeded are recorded in the audit table and reported in a daily summary, where a rising count shows a degrading system before it fails.</p>
<p><strong>Group repeats.</strong> When the warehouse is slow, every dataset times out at once. Grouping by route and cause within 30 minutes turns six timeout reports into two messages, one listing five datasets. One message with the cause and the list helps more than five separate alarms.</p>''',
        'architect': '''
<p><strong>Policies are metadata.</strong> Error class mappings, retry counts and back-off, routing per class, channels per severity, grouping window and quiet hours all live in the repository. Datasets may override (a fragile API may allow more retries), within limits the platform sets.</p>
<p><strong>Extensibility through registries.</strong> New source types, notifiers, quality rule types and write patterns are plug-ins. Each plug-in registers under a name and is checked when it registers: the lab refuses a notifier without a <code>send</code> method before it can fail at 3 a.m. Metadata then selects plug-ins by name. Adding a pager channel was one new class and one metadata change.</p>
<p><strong>Plug-ins need contracts and tests.</strong> A registry interface is a contract: required methods, arguments, return values and error behaviour. The next chapter runs the same contract tests on every plug-in. For plug-ins shipped as separate packages, Python entry points let the framework discover them when they are installed.</p>
<p><strong>Make failures cheap to understand.</strong> Every alert should say dataset, business date, class, cause, attempts, what happened downstream (blocked steps) and the one action expected. The test is whether the person woken up can act without opening five tools.</p>''',
    },
    'diagrams': [
        {'id': 'classes', 'title': 'From exception to action',
         'caption': 'From the lab. Unknown exception types are treated as bugs and never retried.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="er-t er-d" class="dg">
<title id="er-t">Error classes, retries and routes</title>
<desc id="er-d">Transient errors such as timeouts are retried three times with waits of 30, 60 and 120 seconds, then go to platform on-call. Data errors go to the dataset owner, configuration errors to the platform team, and bugs, including unknown errors, to the framework team, all without retries.</desc>
<rect class="dg-acc" x="10" y="20" width="200" height="40" rx="5"/><rect class="dg-box" x="10" y="70" width="200" height="40" rx="5"/><rect class="dg-box" x="10" y="120" width="200" height="40" rx="5"/><rect class="dg-warn" x="10" y="170" width="200" height="34" rx="5"/>
<rect class="dg-box" x="240" y="20" width="180" height="40" rx="5"/><rect class="dg-box" x="240" y="70" width="180" height="140" rx="5"/>
<rect class="dg-box" x="450" y="20" width="180" height="40" rx="5"/><rect class="dg-box" x="450" y="70" width="180" height="40" rx="5"/><rect class="dg-box" x="450" y="120" width="180" height="40" rx="5"/><rect class="dg-box" x="450" y="170" width="180" height="34" rx="5"/>
<g class="dg-line"><line x1="210" y1="40" x2="240" y2="40"/><line x1="420" y1="40" x2="450" y2="40"/><line x1="210" y1="90" x2="240" y2="90"/><line x1="210" y1="140" x2="240" y2="140"/><line x1="210" y1="187" x2="240" y2="187"/><line x1="420" y1="90" x2="450" y2="90"/><line x1="420" y1="140" x2="450" y2="140"/><line x1="420" y1="187" x2="450" y2="187"/></g>
<g class="dg-txt"><text x="22" y="45">transient: timeout</text><text x="22" y="95">data: rule broken</text><text x="22" y="145">config: bad metadata</text><text x="22" y="192">bug or unknown</text></g>
<g class="dg-mut"><text x="252" y="45">retry 30, 60, 120 s</text><text x="252" y="145">no retry</text><text x="462" y="45">platform on-call</text><text x="462" y="95">dataset owner</text><text x="462" y="145">platform team</text><text x="462" y="192">framework team</text></g></svg>'''},
        {'id': 'noise', 'title': 'From sixteen messages to a few',
         'caption': 'From the lab. Counts for one night of nine failures.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="en-t en-d" class="dg">
<title id="en-t">Alert volume</title>
<desc id="en-d">One alert per failed attempt: 16. One per final failure: 4. Six timeouts reported individually: 6; grouped by cause within 30 minutes: 2.</desc>
<g class="dg-mut"><text x="10" y="40">every failed attempt</text><text x="10" y="75">final failures only</text><text x="10" y="110">timeouts, one each</text><text x="10" y="145">timeouts, grouped</text></g>
<rect class="dg-warn" x="220" y="25" width="352" height="22" rx="3"/><rect class="dg-acc" x="220" y="60" width="88" height="22" rx="3"/><rect class="dg-warn" x="220" y="95" width="132" height="22" rx="3"/><rect class="dg-acc" x="220" y="130" width="44" height="22" rx="3"/>
<g class="dg-txt"><text x="582" y="41">16</text><text x="318" y="76">4</text><text x="362" y="111">6</text><text x="274" y="146">2</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Classify a night of failures, retry with back-off, route and group alerts, and add a notifier plug-in.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Notifiers collect messages in memory; nothing is sent.</p>',
        'steps': [
            '<strong>Read</strong> <code>handling.py</code>: classes, policies and routes are plain dictionaries, standing in for metadata.',
            '<strong>Run</strong> <code>python errors_lab.py</code>. Why is agents never retried?',
            '<strong>Add jitter</strong>: make each wait a random value between half and the full back-off, with a fixed seed for tests.',
            '<strong>Make the API rate limit transient</strong> by adding an exception type to the mapping. What changes?',
            '<strong>Group by cause only</strong>, ignoring route. Is that better or worse?',
            '<strong>Write a plug-in</strong> that writes alerts to a SQLite table, register it, and route low-severity alerts to it.',
        ],
        'code': [
            tested('handling.py: classify, retry, group', 'errors/handling.py'),
            tested('plugins.py: notifier registry', 'errors/plugins.py'),
            tested('night.py: nine failures', 'errors/night.py'),
            tested('errors_lab.py', 'errors/errors_lab.py', 'errors/errors_lab'),
            tested('test_errors.py', 'errors/test_errors.py'),
        ],
        'verify': ul('Five of six timeouts recover; brokers fails after 4 attempts.', 'Four final failures go to four audiences.', '16 attempt-level alerts against 4; 6 timeouts grouped into 2.', 'The broken plug-in is refused; pager receives 1 message.'),
        'extend': ul('Add quiet hours: low-severity alerts wait for the morning summary.', 'Discover plug-ins from installed packages with entry points.'),
    },
    'scenarios': [
        {'id': 'sc-storm', 'title': 'Forty alarms for one slow warehouse', 'industry': 'Insurance', 'kind': 'Alert noise', 'context': 'Every failed attempt sent an alert.', 'architecture': 'Orchestrator retries with failure callbacks.', 'volume': 'Illustrative.',
         'problem': 'A real data error was lost among timeout alerts.', 'symptoms': ul('Dozens of messages in minutes.', 'Most resolved themselves.'), 'impact': 'A late fix and a late report.',
         'investigation': ol('Counted alerts per cause.'), 'root_cause': 'Alerting on attempts, no grouping, one channel for all.', 'mitigation': 'Muted the channel (and missed more).',
         'solution': 'Alerts only on final failure; grouping by route and cause within 30 minutes; data errors routed to dataset owners.',
         'steps': ol('Classify errors.', 'Alert on outcomes.', 'Group.', 'Route by owner.'), 'code': tested('Grouping', 'errors/handling.py'),
         'alternatives': ul('An incident tool with deduplication.'), 'tradeoffs': 'Slightly later first alert.', 'validation': 'Replay the night.', 'monitoring': 'Alerts per night.',
         'interview': '"Alert on what someone must do, not on what retried."'},
        {'id': 'sc-retry-data', 'title': 'Retrying a broken file all night', 'industry': 'Retail', 'kind': 'Classification', 'context': 'All failures were retried ten times.', 'architecture': 'Generic retries.', 'volume': 'Illustrative.',
         'problem': 'A malformed file was reloaded repeatedly, delaying other loads.', 'symptoms': ul('The same parse error every attempt.'), 'impact': 'Queue delays.',
         'investigation': ol('Checked error types per retry.'), 'root_cause': 'No distinction between transient and permanent errors.', 'mitigation': 'Removed the file.',
         'solution': 'Errors are classified; only transient ones retry. Data errors go straight to the owner with the failing rule.',
         'steps': ol('Map exception types to classes.', 'Retry policy per class.', 'Unknown means bug.'), 'code': tested('Classification and retries', 'errors/handling.py'),
         'alternatives': ul('Fewer retries for everything.'), 'tradeoffs': 'Mapping upkeep.', 'validation': 'Data errors try once.', 'monitoring': 'Retries by class.',
         'interview': '"Retrying a broken file only makes it late."'},
        {'id': 'sc-plugin', 'title': 'A new channel without a release', 'industry': 'Banking', 'kind': 'Extensibility', 'context': 'The operations team moved to a new paging service.', 'architecture': 'Notifier registry.', 'volume': 'Illustrative.',
         'problem': 'Alerts had to reach the new service.', 'symptoms': ul('None: a planned change.'), 'impact': 'None.',
         'investigation': ol('Checked the notifier interface.'), 'root_cause': 'Not applicable.', 'mitigation': 'Not applicable.',
         'solution': 'A plug-in implementing send was registered, passed the contract tests, and metadata routed high-severity alerts to it.',
         'steps': ol('Write the plug-in.', 'Run contract tests.', 'Change routing metadata.'), 'code': snippet('Registering a notifier', '''@notifier('pager')
class Pager:
    def send(self, message):
        ...  # call the paging service here

CHANNELS['high'] = ['chat', 'pager']''', 'python'),
         'alternatives': ul('Change framework code.'), 'tradeoffs': 'Interface design up front.', 'validation': 'Contract tests pass.', 'monitoring': 'Delivery failures per notifier.',
         'interview': '"The framework did not change; its configuration did."'},
    ],
    'questions': [
        Q(1, 'E', 'transient', 'Conceptual', 'What is a transient error? Give two examples.', 'Later success.', 'A failure that may succeed if retried later, such as a timeout or a lost connection.', 'Only these should retry.', 'Rate limits too.', 'Retrying data errors.', 'Retry what time can fix.'),
        Q(2, 'E', 'backoff', 'Multiple choice', 'What does exponential back-off with base 30 seconds give for three retries?', 'Doubling.', 'Waits of 30, 60 and 120 seconds.', 'Each wait doubles.', 'None.', 'Retrying immediately.', 'Double each time.', '#lab',
          options=['30, 60 and 120 seconds', '30, 30 and 30 seconds', '30, 90 and 270 seconds', '0, 30 and 60 seconds'], answer=0),
        Q(3, 'E', 'unknown', 'Conceptual', 'Why treat unknown error types as bugs instead of retrying them?', 'Investigate.', 'A new kind of failure needs a person to understand it. Retrying hides it and may repeat harmful actions.', 'Fail visibly.', 'Retry once then escalate.', 'Default retries for everything.', 'Unknown means look.'),
        Q(4, 'E', 'route', 'Conceptual', 'Who should receive a data error alert?', 'Owner.', 'The dataset owner recorded in metadata, with the failing rule and examples, because they can fix the source or decide.', 'The person who can act.', 'A shared queue per domain.', 'Sending everything to on-call.', 'Route to whoever can act.'),
        Q(5, 'I', 'sql', 'SQL', 'Given alert(minute, route, cause, dataset), write a query counting alerts and datasets per route and cause for one night.', 'GROUP BY.', 'SELECT route, cause, count(*) AS alerts, count(DISTINCT dataset) AS datasets\nFROM alert\nGROUP BY route, cause\nORDER BY alerts DESC;', 'Shows which causes create noise.', 'Window-based grouping in code.', 'Counting without distinct datasets.', 'Count by cause.', '#lab',
          output='For the six timeout reports in the lab: (platform on-call, TimeoutError, 6, 6).'),
        Q(6, 'I', 'coding', 'Coding', 'Write a retry function that calls task(attempt), retries up to `retries` times on TimeoutError with waits base * 2**(attempt-1), and returns (outcome, attempts, waits). Other exceptions are not retried.', 'Loop.', "def retry(task, retries=3, base=30):\n    attempt, waits = 0, []\n    while True:\n        attempt += 1\n        try:\n            task(attempt)\n            return 'ok', attempt, waits\n        except TimeoutError:\n            if attempt > retries:\n                return 'failed', attempt, waits\n            waits.append(base * 2 ** (attempt - 1))", 'Waits are recorded, not slept, so it can be tested.', 'A sleep function injected for real use.', 'Catching every exception.', 'Retry only transient.', '#lab',
          output="A task failing twice returns ('ok', 3, [30, 60]); one always failing returns ('failed', 4, [30, 60, 120]); a KeyError propagates."),
        Q(7, 'I', 'jitter', 'Scenario', 'Fifty tasks time out together and all retry exactly 30 seconds later. What goes wrong and how do you fix it?', 'Thundering herd.', 'They hit the recovering system together and fail again. Add jitter: a random part of each wait so retries spread out.', 'Spread the load.', 'Limit concurrent retries.', 'Fixed waits for many tasks.', 'Back-off plus jitter.', '#concepts'),
        Q(8, 'I', 'attempts', 'Debugging', 'On-call complains of too many alerts, most for failures that recovered. What do you change?', 'Outcomes.', 'Alert on final failures only; record recovered retries in the audit table and a daily summary; group repeated causes.', 'Act on outcomes.', 'Severity-based paging.', 'Muting the channel.', 'Alert when action is needed.', '#lab'),
        Q(9, 'A', 'group', 'Architecture design', 'Design alert grouping for a platform with hundreds of datasets.', 'Route, cause, window.', 'Group by route and cause within a time window; send one message listing datasets and business dates; update rather than repeat while the incident is open; close with a summary. Record grouping keys in metadata.', 'One incident, one thread.', 'An incident management tool.', 'Grouping by dataset only.', 'Group by cause.', '#lab'),
        Q(10, 'A', 'registry', 'Technology selection', 'How do you let teams add source types and notifiers without changing the framework?', 'Registry.', 'A registry of named plug-ins with an interface checked on registration, contract tests every plug-in must pass, metadata that selects plug-ins by name, and for packaged plug-ins discovery through entry points.', 'Extension without modification.', 'Forking the framework.', 'Copying framework code.', 'Register, check, select by name.', '#concepts'),
        Q(11, 'A', 'override', 'Scenario', 'A partner API often fails for ten minutes. Should its dataset get different retry settings?', 'Override within limits.', 'Yes: metadata overrides allow more retries or a longer back-off for that dataset, within platform limits, so it does not hold resources for hours. Record the reason.', 'Defaults plus documented exceptions.', 'A circuit breaker for that source.', 'Raising retries for everyone.', 'Per-dataset override, bounded.', '#concepts'),
        Q(12, 'A', 'message', 'Scenario', 'What should a good failure alert contain?', 'Actionable.', 'Dataset, business date, class, cause, attempts, what is blocked downstream, owner, links to logs and run, and the expected action.', 'The reader can act immediately.', 'A runbook link per class.', 'A stack trace only.', 'Who, what, impact, action.', '#concepts'),
        Q(13, 'X', 'circuit', 'Architecture design', 'When would you add a circuit breaker on top of retries?', 'Stop hammering.', 'When a shared dependency fails for many datasets: after several failures, stop calling it for a period, fail fast with one alert, then test with a single call before resuming. It protects the dependency and the queue.', 'Retries per task, breaker per dependency.', 'Pausing the whole group.', 'Unlimited retries per task.', 'Retry per task, break per dependency.', '#concepts'),
        Q(14, 'X', 'measure', 'Open-ended', 'Which numbers show whether error handling is working?', 'Trends.', 'Alerts per night and per person, share of recovered retries, time from alert to fix by class, repeat causes, and alerts that needed no action. Falling noise with stable detection is the goal.', 'Measure the humans\' load too.', 'Post-incident reviews.', 'Counting only failures.', 'Noise down, detection kept.', '#concepts'),
        Q(15, 'X', 'plugin-risk', 'Scenario', 'A team\'s plug-in passes registration but fails at runtime in production. How do you limit the damage?', 'Isolation and contracts.', 'Run contract tests in CI for every plug-in, catch plug-in errors at the boundary and classify them as bugs routed to the plug-in owner, time-limit calls, and allow disabling a plug-in by metadata.', 'One plug-in must not stop the platform.', 'Separate processes for plug-ins.', 'Trusting registration alone.', 'Contract, isolate, disable.', '#concepts'),
    ],
    'mistakes': [
        M('Retrying everything', 'Simple and often works.', 'Broken files retried all night.', 'Classify; retry transient only.', 'None.'),
        M('Alerting on attempts', 'Feels thorough.', 'Noise hides real problems.', 'Final failures, grouped.', 'Debugging sessions.'),
        M('One channel for all', 'Easy to set up.', 'Wrong people woken, owners unaware.', 'Route by class and owner.', 'Tiny teams.'),
        M('Unchecked plug-ins', 'Trust the team.', 'Failures at 3 a.m.', 'Check on registration and test contracts.', 'None.')],
    'decision': {'intro': 'What happens to each kind of failure?', 'rows': [
        ('Timeout or lost connection', 'Retry with back-off and jitter', 'May recover.'),
        ('Rule broken by data', 'No retry; owner alerted', 'Data must change.'),
        ('Wrong metadata or credentials', 'No retry; platform team', 'Configuration must change.'),
        ('Unknown exception', 'Treat as bug', 'Needs investigation.'),
        ('Many datasets, one cause', 'One grouped message', 'Less noise.')]},
    'assessment': {
        'quiz': [
            Z('Recover', 'How many of six timeouts recovered with retries?', ['5', '6', '4', '0'], 'Brokers did not.'),
            Z('Waits', 'What waits did brokers go through?', ['30, 60, 120 seconds', '30, 30, 30', 'None', '60, 120, 240'], 'Exponential back-off.'),
            Z('Agents', 'Why was agents\' KeyError not retried?', ['Unknown types are bugs', 'It recovered', 'It was a timeout', 'It was data'], 'Not in the mapping.'),
            Z('Final', 'How many final failures needed alerts?', ['4', '16', '9', '6'], 'Four audiences.'),
            Z('Group', 'Six timeout reports grouped into how many messages?', ['2', '1', '6', '5'], 'Regions was outside the window.'),
            Z('Plugin', 'Why was the broken notifier refused?', ['It had no send method', 'Its name was taken', 'It sent too much', 'It was slow'], 'Checked on registration.')],
        'assignment': '<p>Define an error classification and retry policy for a platform you know, with routes per class. Simulate a night of at least ten failures, show attempts, final alerts and grouped messages, and add one plug-in (a notifier or a source type) through a registry with a check.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: classification and policies 3, simulation 3, grouping 2, plug-in 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Transient, data, config, bug; unknown is bug.', 'Retry transient only, with back-off, jitter and a limit.', 'Alert on final failures.', 'Route by class and owner; group by cause.', 'Plug-ins through checked registries.'],
        'terms': [('Transient error', 'May succeed later.'), ('Exponential back-off', 'Doubling waits.'), ('Jitter', 'Random part of a wait.'), ('Routing', 'Alert to who can act.'), ('Plug-in registry', 'Named extensions with checks.')],
        'configs': [('retries', '3 for transient, 0 otherwise', 'Per class'), ('base_seconds', '30', 'Doubling'), ('group_window', '30 minutes', 'Per route and cause')],
        'practices': ['Record recovered retries in the audit table.', 'Contract-test every plug-in.', 'Allow disabling a plug-in by metadata.'],
        'talking': ['Alert on what someone must do, not on what retried.', 'Retrying a broken file only makes it late.', 'The framework did not change; its configuration did.']},
    'references': [
        {'title': 'Timeouts, retries and backoff with jitter (Amazon Builders\' Library)', 'url': 'https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/', 'version': 'article', 'note': 'Why jitter and limits matter.'},
        {'title': 'Google SRE book: monitoring distributed systems', 'url': 'https://sre.google/sre-book/monitoring-distributed-systems/', 'version': 'book chapter', 'note': 'Alerting on symptoms that need action.'},
        {'title': 'Python packaging: creating and discovering plugins', 'url': 'https://packaging.python.org/en/latest/guides/creating-and-discovering-plugins/', 'version': 'current', 'note': 'Entry points for plug-in discovery.'},
        {'title': 'Apache Airflow: callbacks', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/logging-monitoring/callbacks.html', 'version': 'stable', 'note': 'Where failure notifications attach in an orchestrator.'}],
}
