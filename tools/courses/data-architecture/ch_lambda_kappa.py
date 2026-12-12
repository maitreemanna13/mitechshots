"""Chapter: lambda and kappa architectures (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/lambda_kappa. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'lambda-kappa',
    'title': 'Lambda and Kappa Architectures',
    'description': 'Build both on one order log, see the three ways lambda gives a wrong total, and work out whether a kappa replay can '
                   'ever catch up.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only). The ideas apply to Kafka, Kinesis, Spark and Flink.',
    'lab_minutes': 40,
    'prerequisites': ['Batch, micro-batch or continuous, and exactly-once processing (Module 3).'],
    'objectives': [
        'Draw lambda and kappa, and say what each repeats and what it avoids.',
        'Join a batch view and a speed view without gaps or double counting.',
        'Explain why two code bases drift apart.',
        'Correct a rule in kappa by replaying the log.',
        'Calculate whether a replay can catch up, and when a log is too short.',
    ],
    'why': '<p>Meridale wants sales figures that are both fresh and right. Two well-known architectures promise this. Lambda calculates twice, quickly and thoroughly, and adds the results. Kappa calculates once, from a log that can be read again.</p>'
           '<p>Most comparisons stop at the diagrams. The interesting part lies in the seams. Where exactly does the batch view end and the speed view begin? What if the two programs disagree about refunds? How long does it take to read two billion events again while new ones keep arriving? You will produce each of these errors with eight events, and then avoid them.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Data Architect'],
    'outcomes': ['A safe split between batch and speed.', 'A replay with a clear moment for switching.', 'A reasoned choice between the two, or neither.'],
    'concepts': {
        'simple': ul(
            '<strong>Log</strong>: events in order of arrival. Each has a position, called an offset.',
            '<strong>Batch view</strong>: calculated from all data up to a point. Thorough and late.',
            '<strong>Speed view</strong>: calculated from the newest events. Fast and temporary.',
            '<strong>Lambda architecture</strong>: batch view plus speed view. A query adds them.',
            '<strong>Kappa architecture</strong>: only a stream program. To correct something, read the log again.',
            '<strong>Replay</strong>: reading old events again, usually into a new table.'),
        'intermediate': '''
<p><strong>Lambda's idea.</strong> Streaming was once considered quick but unreliable. So a batch job calculates everything again each night and replaces what the speed layer had estimated. Errors of the day disappear by the next morning.</p>
<p><strong>Its price</strong> is that every rule exists twice, often in two languages and two teams. In the lab, the speed code has forgotten that refunds are negative. UK is 10.00 pounds too high during the day, and right again the next morning. That makes the error hard to find: whoever looks into it tomorrow sees nothing.</p>
<p><strong>Kappa's idea.</strong> If one stream program can calculate correctly, and the log keeps enough history, the batch layer is not needed. To correct a rule, start version 2 beside version 1, let it read the log from the beginning into a new table, and switch the readers when it has caught up.</p>''',
        'advanced': '''
<p><strong>The seam of lambda.</strong> Split by <em>offset</em>: the batch view takes everything up to position 3, and the speed view everything after it. In the lab this is right for every possible split. Split by <em>event time</em>, "batch is everything before minute 60", and you lose an order. It happened in minute 58 and arrived after the batch had run. It is too late for
the batch and too old for the speed view. DE misses 4.00 pounds.</p>
<p><strong>The other side of the seam.</strong> If the speed view is not trimmed after a batch run, some events are in both. UK is 17.00 pounds too high. So the batch view must publish the last offset it contains, and the query must use exactly that value.</p>
<p><strong>The limits of a replay.</strong> While you read old events, new ones arrive. Only the spare speed counts. Two billion events at 50,000 per second, with 10,000 new ones per second, take about 14 hours. At 12,000 per second it takes over eleven days. At 10,000 you never arrive. Measure your own speed before you promise a date.</p>
<p><strong>A log that forgets.</strong> If the log only keeps offset 3 and later, version 2 gives a wrong total without any error. Kappa needs the complete history, in the log itself or in cheap storage from which the same program can read first.</p>''',
        'architect': '''
<p><strong>Today there is a third answer.</strong> Engines such as Spark and Flink can run one program on bounded and on unbounded data, and table formats allow a table to be updated all the time. Many teams therefore keep one code base and run it as a stream for today and as a batch for repairs. It has kappa's single logic and lambda's thorough repair.</p>
<p><strong>When lambda still makes sense.</strong> If the thorough result really needs a different method, such as a nightly model over all the history, or if an existing batch system must remain the official source. Then limit the speed view to what is needed during the day, and label its figures as provisional.</p>
<p><strong>When neither does.</strong> If nobody acts on the figure before the next morning, a nightly batch is enough. Ask what will be decided at 11:00 with a figure from 10:59.</p>
<p><strong>Plan the repair first.</strong> Both architectures are judged on the day a rule turns out to be wrong. Before you choose, describe that day: what you run, how long it takes, what users see meanwhile, and how they learn that older figures have changed.</p>''',
    },
    'diagrams': [
        {'id': 'both', 'title': 'Lambda and kappa on the same log',
         'caption': 'Lambda has two programs and a seam. Kappa has one program, sometimes running in two versions.',
         'svg': '''<svg viewBox="0 0 640 260" role="img" aria-labelledby="lk-t lk-d" class="dg">
<title id="lk-t">Lambda and kappa architectures</title>
<desc id="lk-d">Lambda: the log feeds a batch program and a speed program. Each writes a view and a query adds them. Kappa: the log feeds version 1 and, during a correction, version 2, each with its own table. Readers are switched from 1 to 2.</desc>
<g class="dg-txt"><text x="10" y="20">lambda</text><text x="10" y="150">kappa</text></g>
<g class="dg-box"><rect x="10" y="48" width="80" height="50" rx="4"/><rect x="140" y="30" width="130" height="38" rx="4"/><rect x="140" y="80" width="130" height="38" rx="4"/><rect x="320" y="30" width="130" height="38" rx="4"/><rect x="320" y="80" width="130" height="38" rx="4"/><rect x="10" y="178" width="80" height="50" rx="4"/><rect x="140" y="160" width="130" height="38" rx="4"/><rect x="320" y="160" width="130" height="38" rx="4"/><rect x="510" y="178" width="120" height="50" rx="4"/></g><rect class="dg-warn" x="510" y="48" width="120" height="50" rx="4"/><rect class="dg-acc" x="140" y="210" width="130" height="38" rx="4"/><rect class="dg-acc" x="320" y="210" width="130" height="38" rx="4"/>
<g class="dg-txt"><text x="34" y="78">log</text><text x="152" y="54">batch program</text><text x="152" y="104">speed program</text><text x="332" y="54">batch view</text><text x="332" y="104">speed view</text><text x="522" y="78">add both</text><text x="34" y="208">log</text><text x="152" y="184">version 1</text><text x="152" y="234">version 2</text><text x="332" y="184">table 1</text><text x="332" y="234">table 2</text><text x="522" y="208">readers</text></g>
<g class="dg-line"><line x1="90" y1="66" x2="140" y2="49"/><line x1="90" y1="80" x2="140" y2="99"/><line x1="270" y1="49" x2="320" y2="49"/><line x1="270" y1="99" x2="320" y2="99"/><line x1="450" y1="49" x2="510" y2="66"/><line x1="450" y1="99" x2="510" y2="80"/><line x1="90" y1="196" x2="140" y2="179"/><line x1="90" y1="210" x2="140" y2="229"/><line x1="270" y1="179" x2="320" y2="179"/><line x1="270" y1="229" x2="320" y2="229"/><line x1="450" y1="179" x2="510" y2="196" stroke-dasharray="4 4"/><line x1="450" y1="229" x2="510" y2="212"/></g></svg>'''},
        {'id': 'seam', 'title': 'The order that fell between two views',
         'caption': 'From the lab. Event 4 happened in minute 58 and arrived after the batch run. Split by offset, not by time.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">Splitting by event time or by offset</title>
<desc id="sm-d">Offsets 0 to 7 with event minutes 5, 20, 50, 65, 58, 80, 95 and 110. The batch ran after offset 3. A split at minute 60 gives offsets 0, 1, 2 to the batch and 3, 5, 6, 7 to the speed view. Offset 4 is in neither.</desc>
<g class="dg-box"><rect x="100" y="40" width="58" height="46" rx="3"/><rect x="164" y="40" width="58" height="46" rx="3"/><rect x="228" y="40" width="58" height="46" rx="3"/></g><g class="dg-acc"><rect x="292" y="40" width="58" height="46" rx="3"/><rect x="420" y="40" width="58" height="46" rx="3"/><rect x="484" y="40" width="58" height="46" rx="3"/><rect x="548" y="40" width="58" height="46" rx="3"/></g><rect class="dg-warn" x="356" y="40" width="58" height="46" rx="3"/>
<g class="dg-mut"><text x="10" y="30">offset</text><text x="125" y="30">0</text><text x="189" y="30">1</text><text x="253" y="30">2</text><text x="317" y="30">3</text><text x="381" y="30">4</text><text x="445" y="30">5</text><text x="509" y="30">6</text><text x="573" y="30">7</text><text x="10" y="68">minute</text></g>
<g class="dg-txt"><text x="123" y="68">5</text><text x="185" y="68">20</text><text x="249" y="68">50</text><text x="313" y="68">65</text><text x="377" y="68">58</text><text x="441" y="68">80</text><text x="505" y="68">95</text><text x="566" y="68">110</text></g>
<g class="dg-line"><line x1="353" y1="14" x2="353" y2="112" stroke-dasharray="4 4"/></g><g class="dg-mut"><text x="240" y="130">the batch ran here</text><text x="365" y="106">in neither view</text><text x="100" y="156">light: batch, before minute 60</text><text x="330" y="156">purple: speed, from minute 60 on</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build both architectures on eight events, and produce and avoid the typical errors.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Add up the log</strong> in <code>events.py</code> by hand for each country.',
            '<strong>Run</strong> <code>python arch_lab.py</code>. Explain each of the three wrong results with the events that cause it.',
            '<strong>Move the split</strong>: try every offset from 0 to 7 in <code>by_offset</code>. Why is the result always right?',
            '<strong>Imagine you are on call</strong> for the case "speed code forgot refunds". The complaint comes at 16:00 and you look at 09:00 the next day. What do you see?',
            '<strong>Plan a replay</strong> for a system you know: number of events, reading speed, new events per second.',
            '<strong>Repair the short log</strong>: give version 2 a starting total for the deleted offsets. Where could that total come from, and which rule did it use?',
        ],
        'code': [
            tested('events.py: one log', 'lambda_kappa/events.py'),
            tested('lambda_arch.py: two views and a seam', 'lambda_kappa/lambda_arch.py'),
            tested('kappa_arch.py: replay, switch and catch-up', 'lambda_kappa/kappa_arch.py'),
            tested('arch_lab.py', 'lambda_kappa/arch_lab.py', 'lambda_kappa/arch_lab'),
            tested('test_arch.py', 'lambda_kappa/test_arch.py'),
        ],
        'verify': ul('The right total is DE 2000 and UK 2800 pence.', 'Splitting by event time loses 400 in DE.', 'The wrong refund rule disappears after the next batch run.', 'A replay at the speed of arrival never catches up.'),
        'extend': ul('Let version 2 start from a stored daily total and compare the replay time.', 'Add a second late event and find a split by time that happens to be right. Why is that worse than one that is wrong?'),
    },
    'scenarios': [
        {'id': 'sc-vanishing', 'title': 'The error that vanished each morning', 'industry': 'E-commerce', 'kind': 'Two code bases', 'context': 'Shop managers saw totals in the afternoon that did not match the next day.', 'architecture': 'Lambda: stream in one language, nightly batch in another.', 'volume': 'Illustrative.', 'problem': 'Nobody could reproduce the difference.', 'symptoms': ul('Only during the day.', 'Gone when somebody looked.'),
         'impact': 'Managers stopped using the live figure.', 'investigation': ol('Stored both views each hour for a week.', 'Compared the rules line by line: discounts were handled differently.'), 'root_cause': 'A rule had been changed in the batch code and not in the stream code.', 'mitigation': 'Marked the live figure as provisional.', 'solution': 'One shared function for the rules, used by both programs, and a test that runs both on the same events.',
         'steps': ol('Keep snapshots of the speed view.', 'Compare with the batch for the same offsets.', 'Share the rules.', 'Alert on any difference.'), 'code': snippet('Compare the two views for the same offsets', '''-- speed_snapshot was stored just before the batch view replaced it
SELECT s.country, s.pence AS speed, b.pence AS batch, s.pence - b.pence AS difference
FROM speed_snapshot s
JOIN batch_increment b ON b.country = s.country
                      AND b.from_offset = s.from_offset AND b.to_offset = s.to_offset
WHERE s.pence <> b.pence;'''),
         'alternatives': ul('Give up the batch layer and replay when needed.'), 'tradeoffs': 'A shared function limits the choice of languages.', 'validation': 'Change a rule and see both programs change.', 'monitoring': 'Difference between speed and batch for the same range.', 'interview': '"The evidence was deleted every night, by design."'},
        {'id': 'sc-replay', 'title': 'A replay that would have taken eleven days', 'industry': 'Payments', 'kind': 'Kappa replay', 'context': 'A fee rule was wrong, and the team started a replay.', 'architecture': 'Kappa on a log with one year of events.', 'volume': 'Illustrative: 2 billion events.', 'problem': 'After two days the replay had hardly come closer to the present.', 'symptoms': ul('Lag fell by only a few hours per day.'),
         'impact': 'Wrong fees for longer than promised.', 'investigation': ol('Measured: 12,000 events per second read, 10,000 arriving.'), 'root_cause': 'The program was sized for daily operation, with little spare speed.', 'mitigation': 'Ran four times as many workers for the replay.', 'solution': 'A replay has its own size and its own runbook, and is practised twice a year.', 'steps': ol('Measure reading speed.', 'Calculate with the arriving events.', 'Scale before you start.', 'Announce a date.'),
         'code': tested('Can it catch up?', 'lambda_kappa/kappa_arch.py'), 'alternatives': ul('Replay from files in cheap storage, in parallel by day, and then join the live log.'), 'tradeoffs': 'A large replay may slow down other readers of the log.', 'validation': 'Replay one day and compare it with the known total.', 'monitoring': 'Lag, and how fast it falls.', 'interview': '"Only the spare speed counts, and we had almost none."'},
        {'id': 'sc-nobody', 'title': 'Real time for a weekly meeting', 'industry': 'Manufacturing', 'kind': 'Need', 'context': 'A plant asked for live figures on material use.', 'architecture': 'A planned lambda architecture with six components.', 'volume': 'Illustrative.', 'problem': 'The figures were used in a meeting on Mondays.', 'symptoms': ul('Nobody could name a decision made during the day.'), 'impact': 'Nine months of planned work.',
         'investigation': ol('Asked what would be done differently at 11:00 with a figure from 10:59.'), 'root_cause': '"Real time" had been copied from a product brochure.', 'mitigation': 'Paused the project.', 'solution': 'A batch every four hours, one program, ready in three weeks. One alarm for a machine fault runs as a stream.', 'steps': ol('Name the decision.', 'Name its deadline.', 'Choose the simplest thing that meets it.', 'Build for a later change.'),
         'code': snippet('The question list that saved nine months', '''Figure             material use per line
Who acts on it?    planner
When?              Monday 09:00
If one hour late?  nothing happens
Needed freshness   the same morning
Exception          machine fault alarm: seconds, separate small stream''', 'text'),
         'alternatives': ul('A live dashboard as an experiment for one line.'), 'tradeoffs': 'If needs change, part of it will be built again.', 'validation': 'Watch one week of real use.', 'monitoring': 'When and by whom the figure is opened.', 'interview': '"The fastest architecture was the one we did not need."'},
    ],
    'questions': [
        Q(1, 'E', 'define', 'Conceptual', 'What is the main difference between lambda and kappa?', 'How many programs?', 'Lambda calculates twice, in a batch and a speed layer, and combines the results. Kappa uses one stream program and repeats the log when something must be corrected.', 'The difference matters most when rules change.', 'None needed.', 'Saying that one is fast and the other is slow.', 'Two programs '
          'and a seam, or one program and a replay.'),
        Q(2, 'E', 'split', 'Multiple choice', 'Where should the batch view end and the speed view begin?', 'Something without exceptions.', 'At an offset of the log.', 'Each event has exactly one position.', 'None needed.', 'Splitting by event time, where late events fall between the views.', 'Split by position, not by time.', '#diagrams',
          options=['At midnight', 'At an event time', 'At an offset of the log', 'When the batch job starts'], answer=2),
        Q(3, 'E', 'replay', 'Conceptual', 'How do you correct a wrong rule in a kappa architecture?', 'Beside, then switch.', 'Start the new version beside the old one, let it read the log from the beginning into a new table, compare, and switch readers when it has caught up.', 'Users keep the old table until the new one is ready.', 'Replay only the affected period, if state allows it.', 'Changing the '
          'rule in the running program and leaving the past wrong.', 'New table, full replay, switch.'),
        Q(4, 'E', 'need', 'Conceptual', 'Which question should come before both architectures?', 'Who acts?', 'Who makes which decision with the figure, and by when? If nobody acts before tomorrow, a nightly batch is enough.', 'Freshness has a price.', 'None needed.', 'Assuming that fresher is always better.', 'Name the decision and its deadline.'),
        Q(5, 'I', 'vanish', 'Debugging', 'A live total is wrong each afternoon and right the next morning. What do you suspect, and how do you collect evidence?', 'Who repairs it?', 'In a lambda architecture, the batch run replaces the wrong speed view. Store snapshots of the speed view with their offsets, and compare them with the batch result for the same range. Then look '
          'at the rules.', 'The architecture removes its own evidence.', 'Run both programs on one day in a test.', 'Looking only at today\'s figures.', 'Keep the speed view before it is replaced.', '#scenarios'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns the replay time in hours, or None if it never catches up.', 'Spare speed.', 'def catch_up_hours(history, read_per_s, new_per_s):\n    spare = read_per_s - new_per_s\n    return history / spare / 3600 if spare > 0 else None', 'New events use up part of the reading speed.', 'Simulate hour by hour if the arrival rate changes.', 'history / read_per_s, '
          'which ignores new events.', 'Divide by the spare speed.', '#lab', output='catch_up_hours(2_000_000_000, 50_000, 10_000) returns 13.9 (rounded), and with 10_000 read it returns None.'),
        Q(7, 'I', 'double', 'Debugging', 'After each batch run, the total jumps up and stays too high until the next hour. Why?', 'Both views.', 'The batch view already contains the new events, and the speed view still does too. Publish the batch view together with its last offset, and let the query take only speed events after that offset.', 'The two changes must become visible together.', 'Swap '
          'both views in one transaction.', 'Shortening the hour.', 'The seam moves in one step.', '#lab'),
        Q(8, 'I', 'retention', 'Scenario', 'Your log keeps seven days. Someone proposes kappa for yearly totals. What is missing?', 'History.', 'A replay could rebuild only the last seven days. You need longer retention, tiered storage, or a complete copy in files that the same program can read first, before it continues with the log.', 'Kappa rests on the ability to read everything '
          'again.', 'Store a trusted yearly total and replay only after it.', 'Finding out during the first correction.', 'No history, no kappa.', '#concepts'),
        Q(9, 'A', 'sql', 'SQL', 'batch_view(country, pence), batch_state(last_offset) and speed_event("offset", country, signed_pence). Write the lambda query.', 'Only what the batch does not have.', 'SELECT country, sum(pence) AS pence\nFROM (\n  SELECT country, pence FROM batch_view\n  UNION ALL\n  SELECT country, signed_pence FROM speed_event\n  WHERE "offset" > (SELECT last_offset FROM batch_state)) v\nGROUP BY '
          'country\nORDER BY country;', 'The stored offset is the seam. It also works if the speed view has not been trimmed yet.', 'A materialised speed view with its own starting offset.', 'UNION, which removes equal rows.', 'UNION ALL, and the offset as the seam.', '#lab', output='For the lab with last offset 3: DE 2000, UK 2800.'),
        Q(10, 'A', 'one-code', 'Architecture design', 'How can one code base serve both daily streaming and large repairs?', 'Bounded and unbounded.', 'Write the rules as functions on records or tables without knowledge of the source. Run them as a stream from the log, and as a batch from files for repairs, both writing with the same keys. Test that both give the same result on the '
          'same events.', 'You get one logic and a thorough repair.', 'An engine with the same API for both modes.', 'Copying the code "for the moment".', 'One set of rules, two ways to run it.', '#concepts'),
        Q(11, 'A', 'switch', 'Scenario', 'Version 2 has caught up. What do you check before switching the readers?', 'Compare and explain.', 'Both versions at the same offset: rows, totals by group, and the differences explained by the corrected rule only. Also load on the new table, access rights and the way back. Then switch by a view or an alias, and keep version 1 for an agreed '
          'time.', 'Two versions at different offsets always differ.', 'Switch one report first.', 'Comparing a moving table with a standing one.', 'Same offset, explained differences, way back.', '#lab'),
        Q(12, 'A', 'side', 'Scenario', 'Your stream sends an e-mail for each large order. What happens during a replay, and how do you prevent it?', 'Effects outside.', 'All old e-mails would be sent again. Separate calculation from outside effects: version 2 writes only tables during a replay. Effects start after the switch, with an id per event so that each is done once.', 'A table can '
          'be replaced, but an e-mail cannot be taken back.', 'A switch "replay mode" that is tested.', 'Remembering it after the first thousand e-mails.', 'Replay tables, not effects.', '#concepts'),
        Q(13, 'X', 'choose', 'Technology selection', 'Choose between lambda, kappa and one program in two modes for fraud detection, monthly revenue and a live shop display.', 'One answer per use.', 'Fraud: a stream with kappa-style replay for new rules, as logic changes often and seconds count. Monthly revenue: batch, since it must be complete and agreed. Shop display: one program '
          'in two modes, or a frequent batch if minutes are enough. All read the same log and the same cleaned events.', 'The need differs, and the data can be shared.', 'Begin with batch for the display.', 'One architecture for all three.', 'Choose by need, share the events.', '#decision'),
        Q(14, 'X', 'state', 'Architecture design', 'A replay of one year takes 14 hours, and the business accepts two. What are your options?', 'Less, faster or elsewhere.', 'Run in parallel by day from files, then join the live log. Start from a trusted snapshot before the error began. Replay only the affected keys, if the rule allows it. Add workers for a limited time. Or correct the '
          'past with a separate batch and change the live rule at a known offset. Practise the chosen way.', 'The time for a repair is a requirement like any other.', 'Show the old figures as provisional during the repair.', 'Promising two hours without a test.', 'Parallel, partial or from a snapshot.', '#concepts'),
        Q(15, 'X', 'critique', 'Open-ended', 'Is lambda an outdated architecture?', 'What was the reason?', 'Its main reason, that streams could not be trusted, is weaker today: engines can keep exact state, and tables can be updated and repaired. The duplicated logic is as costly as ever. It still fits when two methods really differ or when an official batch must stay. So '
          'it is rarely the first choice for something new, and no reason to rebuild what works.', 'Judge it by your need, not by its age.', 'Improve an existing lambda by sharing its rules.', 'Yes or no without conditions.', 'Its reason has weakened, its cost has not.', '#concepts'),
    ],
    'mistakes': [
        M('Splitting by event time', 'Midnight is easy to understand.', 'Late events in neither view.', 'Split by offset.', 'Data that can never be late.'),
        M('Two versions of the rules', 'Two teams, two languages.', 'Errors that vanish overnight.', 'Share the rules, compare the views.', 'Methods that differ on purpose, labelled as such.'),
        M('Kappa with a short log', 'Retention was set long ago.', 'A replay that is wrong without an error.', 'Keep the history, in the log or in files.', 'Figures that need only recent events.'),
        M('Replaying effects', 'The program does both.', 'Thousands of old e-mails.', 'Separate tables from effects.', 'None.')],
    'decision': {'intro': 'Which architecture fits the need?', 'rows': [
        ('Nobody acts before tomorrow', 'Nightly batch', 'Simple and complete.'),
        ('Rules change often, seconds matter', 'Kappa with long history', 'One logic and a replay.'),
        ('Official batch must remain', 'Lambda with a small speed view', 'Provisional figures, labelled.'),
        ('Fresh data and large repairs', 'One program in two modes', 'Often the best choice for new work.'),
        ('Log keeps only a few days', 'Not kappa, until history is stored', 'A replay would be incomplete.')]},
    'assessment': {
        'quiz': [
            Z('Seam', 'Why did the split by event time lose an order?', ['It arrived after the batch run but was older than the split', 'It was a refund', 'It was counted twice', 'It had no country'], 'Too late for one view, and too old for the other.'),
            Z('Vanish', 'What happens to an error in the speed code after the next batch run?', ['It disappears from the total', 'It doubles', 'It stays for ever', 'It stops the batch'], 'The batch view replaces it.'),
            Z('Replay', 'Reading 12,000 per second with 10,000 arriving, how much speed is left for the past?', ['2,000 per second', '12,000 per second', '22,000 per second', '10,000 per second'], 'Only the difference counts.'),
            Z('Short log', 'What does a replay from a log without its oldest events give?', ['A wrong total without an error', 'An error message', 'The right total', 'An empty table'], 'That makes it dangerous.'),
            Z('Switch', 'When may the readers be moved to version 2?', ['When it has reached the head of the log and the differences are explained', 'As soon as it starts', 'At midnight', 'After offset 3'], 'Caught up and compared.'),
            Z('Need', 'Which need justifies a stream most clearly?', ['Stopping a payment within seconds', 'A monthly report', 'A weekly meeting', 'A yearly audit'], 'Somebody or something acts at once.')],
        'assignment': '<p>Take a log of at least 30 events with two late ones and one kind of event with a special rule. Build the total as lambda (two views with a stored offset) and as kappa (two versions with a switch). Show one error at the seam and one wrong rule, and how each is corrected. Calculate the replay time for a '
                      'realistic volume, and recommend an architecture for a named decision.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: both right with late events 4, errors shown and corrected 2, replay calculation 2, recommendation tied to a decision 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Lambda: two programs, one seam.', 'Kappa: one program, one replay.', 'Split by offset.', 'Only spare speed catches up.', 'Name the decision first.'],
        'terms': [('Batch view', 'Thorough and late.'), ('Speed view', 'Fast and provisional.'), ('Offset', 'Position of an event in the log.'), ('Replay', 'Reading the log again.'), ('Catch up', 'Reach the head of the log.')],
        'configs': [('Seam', 'last offset stored with the batch view', 'Published in one step'), ('Retention', 'the longest period you may need to rebuild', 'In the log or in files'), ('Replay size', 'several times the arrival rate', 'Measured beforehand')],
        'practices': ['Keep snapshots of the speed view.', 'Practise a replay twice a year.', 'Separate tables from outside effects.'],
        'talking': ['The evidence was deleted every night, by design.', 'Only the spare speed counts.', 'The fastest architecture was the one we did not need.']},
    'references': [
        {'title': 'How to beat the CAP theorem (Nathan Marz)', 'url': 'http://nathanmarz.com/blog/how-to-beat-the-cap-theorem.html'.replace('http://', 'https://'), 'version': '2011', 'note': 'The article in which the ideas behind lambda were first described.'},
        {'title': 'Big data architectures (Azure Architecture Center)', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/databases/guide/big-data-architectures', 'version': 'current', 'note': 'Lambda and kappa side by side.'},
        {'title': 'Apache Kafka documentation', 'url': 'https://kafka.apache.org/documentation/', 'version': 'current', 'note': 'Offsets, retention and consumers.'}],
}
