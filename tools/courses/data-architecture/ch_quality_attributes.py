"""Chapter: scalability, availability, reliability, maintainability and extensibility (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/quality_attributes. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'quality-attributes',
    'title': 'Scalability, Availability, Reliability, Maintainability and Extensibility',
    'description': 'Measure quality attributes of a pipeline: crash it at every step, calculate availability and catch-up time, and '
                   'find the limit that skew sets.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only). Results are counts and arithmetic, not timings.',
    'lab_minutes': 50,
    'prerequisites': ['Functional and Non-Functional Requirements (this module). Idempotency and partitioning at a basic level.'],
    'objectives': [
        'Define five quality attributes so that each can be tested.',
        'Use fault injection to find where a job loses or repeats data.',
        'Calculate the availability of a chain and the time to catch up after an outage.',
        'Predict when more partitions stop helping.',
        'Name the trade-offs between attributes before they surprise you.',
    ],
    'why': '<p>"Scalable, reliable and highly available" appears in nearly every design. Ask what happens when the job dies between two writes, and the room goes quiet.</p>'
           '<p>This chapter replaces adjectives with experiments. The lab kills a small load job before every write and compares the result with a clean run. One version loses rows in '
           'half of the cases, another repeats them in half, and the third survives every crash. Then simple arithmetic answers three more questions: how often is '
           'the chain down, how long does catching up take, and when do more partitions stop helping?</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Site Reliability Engineer'],
    'outcomes': ['A fault injector for your own jobs.', 'Three formulas you can use in any design review.', 'A clear view of the trade-offs.'],
    'concepts': {
        'simple': ul(
            '<strong>Scalability</strong>: the system handles more work when you add resources.',
            '<strong>Availability</strong>: the share of time in which it can be used.',
            '<strong>Reliability</strong>: it gives correct results, also when parts fail.',
            '<strong>Maintainability</strong>: people can understand, repair and change it with reasonable effort.',
            '<strong>Extensibility</strong>: new sources or uses can be added without rewriting what exists.'),
        'intermediate': '''
<p><strong>Available is not reliable.</strong> A dashboard that always opens and shows yesterday's wrong total is available and unreliable. For data, the second failure is usually
worse, because nobody notices it.</p>
<p><strong>The order of two writes decides the failure.</strong> A load job writes rows and moves a mark. If it moves the mark first and dies, the rows are lost: the lab finds this at three of six crash points. If it
writes rows first and dies, they are loaded twice: again three of six. Writing by key turns the repeat into a replacement, and all six are correct.</p>
<p><strong>A chain is weaker than its parts.</strong> Gateway, queue, loader and warehouse at 99.9%, 99.9%, 99.5% and 99.9% give 99.2% together, about 345 minutes down in 30 days. Two independent loaders
reduce that to about 130 minutes. Improve the weakest part first.</p>''',
        'advanced': '''
<p><strong>Spare capacity is recovery speed.</strong> After an outage the backlog must be cleared while new data keeps arriving. At 150 events a second, a 150-minute outage takes 150 minutes to clear with a capacity
of 300, and 750 minutes with 180. With a capacity of exactly 150 it never clears. A platform sized for its average load never recovers.</p>
<p><strong>Skew puts a ceiling on scale.</strong> One key lives in one partition. In the lab, one busy depot has about a quarter of all events. Going from 4 to 64 partitions takes the speed-up only from 2.3 to 4.2 times. Partitioning the same
volume by parcel reaches about 60 times. The choice of key did what hardware could not.</p>
<p><strong>Independence is an assumption.</strong> The formula for two copies holds only if they fail separately. Two loaders with the same bug, the same credentials or the same network fail together, and the
second adds cost without adding availability.</p>''',
        'architect': '''
<p><strong>Attributes pull against each other.</strong> More copies raise availability and cost. Strict checks raise reliability and delay publication. Generic, configurable code helps extensibility until nobody can
understand it. Ask the owner which one wins, with a real case in front of them.</p>
<p><strong>Maintainability can be measured.</strong> Time from a request to production, time to repair, how many files one new source touches, and how long a new engineer takes to make a first safe change. In this module's
reference pipeline, a new source is a few lines of configuration.</p>
<p><strong>Extend where change is likely.</strong> New sources and new consumers are certain. A new storage engine is not. An extension point that is never used is maintenance work without a benefit.</p>
<p><strong>Rehearse.</strong> Backups that nobody has restored, and failover that nobody has tried, are hopes. Put a rehearsal in the calendar and treat a failed one as good news found early.</p>''',
    },
    'diagrams': [
        {'id': 'crash', 'title': 'Three versions, six crash points each',
         'caption': 'From the lab. Each job is killed before every write, restarted, and compared with a clean run.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cr-t cr-d" class="dg">
<title id="cr-t">Results of the crash test</title>
<desc id="cr-d">Mark first: three correct and three with lost rows. Rows first: three correct and three with duplicates. Rows first by key: six correct.</desc>
<g class="dg-txt"><text x="10" y="40">mark first</text><text x="10" y="95">rows first</text><text x="10" y="150">rows first, by key</text></g>
<g class="dg-acc"><rect x="170" y="18" width="150" height="34" rx="3"/><rect x="170" y="73" width="150" height="34" rx="3"/><rect x="170" y="128" width="304" height="34" rx="3"/></g><g class="dg-warn"><rect x="324" y="18" width="150" height="34" rx="3"/><rect x="324" y="73" width="150" height="34" rx="3"/></g>
<g class="dg-txt"><text x="182" y="40">3 correct</text><text x="336" y="40">3 lose rows</text><text x="182" y="95">3 correct</text><text x="336" y="95">3 repeat rows</text><text x="182" y="150">6 correct</text></g>
<g class="dg-mut"><text x="490" y="40">at most once</text><text x="490" y="95">at least once</text><text x="490" y="150">effectively once</text></g></svg>'''},
        {'id': 'skew', 'title': 'More partitions, the same busy key',
         'caption': 'From the lab. The busiest partition sets the finishing time.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="sk-t sk-d" class="dg">
<title id="sk-t">Speed-up by partition count and key</title>
<desc id="sk-d">Keyed by depot with one busy depot: 2.3 times with 4 partitions, 3.3 with 16, 4.2 with 64. Keyed by parcel with 64 partitions: 60.6 times.</desc>
<g class="dg-txt"><text x="10" y="34">depot, 4 partitions</text><text x="10" y="76">depot, 16 partitions</text><text x="10" y="118">depot, 64 partitions</text><text x="10" y="160">parcel, 64 partitions</text></g>
<g class="dg-warn"><rect x="190" y="16" width="14" height="28" rx="2"/><rect x="190" y="58" width="20" height="28" rx="2"/><rect x="190" y="100" width="25" height="28" rx="2"/></g><rect class="dg-acc" x="190" y="142" width="364" height="28" rx="2"/>
<g class="dg-mut"><text x="214" y="35">2.3 times</text><text x="220" y="77">3.3 times</text><text x="225" y="119">4.2 times</text><text x="562" y="161">60.6 times</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure reliability, availability, recovery and scale for a small load job.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> the three jobs in <code>pipeline.py</code>. For each, predict what a crash between its two writes leaves behind.',
            '<strong>Run</strong> <code>python quality_lab.py</code> and compare section 1 with your prediction.',
            '<strong>Write a fourth job</strong> that stores the rows and the mark in one write. How many crash points does it have?',
            '<strong>Change one part</strong> in section 2 to 99.99%. Which choice improves the chain most?',
            '<strong>Find the capacity</strong> that clears a 150-minute outage within one hour.',
            '<strong>Test a compromise key</strong>: depot plus the last digit of the parcel. What do you gain, and which ordering do you lose?',
        ],
        'code': [
            tested('pipeline.py: three jobs and a fault injector', 'quality_attributes/pipeline.py'),
            tested('quality_math.py: availability, catch-up and skew', 'quality_attributes/quality_math.py'),
            tested('quality_lab.py', 'quality_attributes/quality_lab.py', 'quality_attributes/quality_lab'),
            tested('test_quality.py', 'quality_attributes/test_quality.py'),
        ],
        'verify': ul('Only the job that writes by key is correct at all six crash points.', 'The chain of four parts is down about 345 minutes in 30 days.', 'With capacity equal to arrival, the backlog never clears.',
                     'With one busy depot, 64 partitions give about 4 times.'),
        'extend': ul('Kill the job twice in one run and see whether the third version still survives.', 'Make the fault injector work on a pipeline of your own that writes to SQLite.'),
    },
    'scenarios': [
        {'id': 'sc-available-wrong', 'title': 'Always up, quietly wrong', 'industry': 'Fintech', 'kind': 'Reliability', 'context': 'The platform team reported 99.95% availability.', 'architecture': 'Micro-batch loads with a stored position.', 'volume': 'Illustrative.',
         'problem': 'Balances differed from the ledger after each deployment.', 'symptoms': ul('Small differences, always on release days.'), 'impact': 'Customers saw wrong balances.', 'investigation': ol('Matched differences with restarts.', 'Killed the job between its two writes in a test.'),
         'root_cause': 'The position was saved before the rows, so a restart skipped a batch.', 'mitigation': 'Replayed the affected hours.', 'solution': 'Rows first, by key, then the position. A crash test runs for every loader before release.',
         'steps': ol('Reproduce with a forced crash.', 'Change the order and write by key.', 'Reconcile with the ledger every hour.'), 'code': tested('The crash test', 'quality_attributes/pipeline.py'),
         'alternatives': ul('One transaction for rows and position, when both are in the same database.'), 'tradeoffs': 'Writing by key costs more than appending.', 'validation': 'Kill it at every step and compare.', 'monitoring': 'Difference from the ledger, not only uptime.',
         'interview': '"We measured whether it was up. Nobody measured whether it was right."'},
        {'id': 'sc-never-caught', 'title': 'The backlog that never cleared', 'industry': 'Telecoms', 'kind': 'Recoverability', 'context': 'A stream job was sized closely to save money.', 'architecture': 'Queue with 24 hours of retention.', 'volume': 'Illustrative.',
         'problem': 'Eight days after a three-hour outage, data expired before it was read.', 'symptoms': ul('Lag fell a little at night and grew more by day.'), 'impact': 'Six hours of events were lost.', 'investigation': ol('Compared arrival rate with the highest processing rate.'),
         'root_cause': 'By day, arrivals were above capacity. Without a backlog the job just recovered each night. With three extra hours it did not, and the lag grew until it passed the 24 hours of retention.', 'mitigation': 'Added workers for two days.',
         'solution': 'Enough capacity to clear the longest planned outage within four hours, automatic scaling on lag, and seven days of retention.',
         'steps': ol('Set a time to recover.', 'Calculate the capacity.', 'Rehearse with a paused consumer.'), 'code': snippet('Capacity from a recovery target', '''minutes_to_clear = arrival * outage / (capacity - arrival)
capacity = arrival * (1 + outage / minutes_to_clear)
example: 150 events/s, outage 150 min, clear within 60 min -> 150 * 3.5 = 525 events/s''', 'text'),
         'alternatives': ul('A separate temporary job that clears the backlog.'), 'tradeoffs': 'Spare capacity is idle most of the time unless it scales.', 'validation': 'Pause the consumer for an hour and measure.', 'monitoring': 'Time to clear at the current rates.',
         'interview': '"Spare capacity is not waste. It is how fast you recover."'},
        {'id': 'sc-generic', 'title': 'The framework that could do everything', 'industry': 'Banking', 'kind': 'Maintainability', 'context': 'One team built a fully configurable ingestion framework.', 'architecture': 'A single engine driven by YAML.', 'volume': 'Illustrative: 230 settings.',
         'problem': 'Only its author could change it.', 'symptoms': ul('Files of 400 lines for simple sources.', 'Teams wrote scripts beside it.'), 'impact': 'New sources took longer than before.', 'investigation': ol('Counted which settings were really used: 31.'),
         'root_cause': 'It was extended for imagined needs.', 'mitigation': 'Froze new settings.', 'solution': 'A small core with sensible defaults, and a normal code function for unusual sources.',
         'steps': ol('Remove unused settings.', 'Write ten examples.', 'Allow a custom step in code.'), 'code': snippet('Configuration for the common case, code for the rare one', '''SOURCES['claims'] = dict(table='silver_claims', key='claim_id', order='updated', ...)

def parse_legacy_scans(line):          # one odd source, one ordinary, tested function
    return {'scan_id': line[0:12].strip(), 'event': line[12:20].strip(), 'at': int(line[20:30])}''', 'python'),
         'alternatives': ul('A managed tool for the standard sources.'), 'tradeoffs': 'Some repetition in unusual sources.', 'validation': 'A new engineer adds a source in half a day.', 'monitoring': 'Time from request to first load.',
         'interview': '"We had configured our way into a programming language."'},
    ],
    'questions': [
        Q(1, 'E', 'definitions', 'Conceptual', 'Give an example of a system that is available but not reliable.', 'It answers, but...', 'A dashboard that always opens and shows a wrong total.', 'Availability is about being usable, reliability about being correct.', 'Some texts include uptime in reliability, so define your terms.', 'Using the words as synonyms.', 'Up is not the same as right.'),
        Q(2, 'E', 'chain', 'Multiple choice', 'Two services, each 99% available, are both needed. How available is the pair?', 'Multiply.', 'About 98%.', '0.99 times 0.99 is 0.9801, if they fail independently.', 'None needed.', 'Taking the average.', 'In series, multiply.', '#lab', options=['99%', '99.99%', '98%', '49.5%'], answer=2),
        Q(3, 'E', 'scale', 'Conceptual', 'What is the difference between scaling up and scaling out?', 'Bigger or more.', 'Up means a bigger machine. Out means more machines that share the work.', 'Scaling out needs work that can be divided.', 'Do both, in that order, for small systems.', 'Assuming that more machines always help.', 'Bigger, or more.', '#concepts'),
        Q(4, 'E', 'maintain', 'Conceptual', 'Name two ways to measure maintainability.', 'Time and effort.', 'Time from a request to production, and how many files a typical change touches. Time to repair and time for a new engineer to make a safe change also work.', 'They turn an opinion into a trend.', 'Use your ticket history.', 'Counting lines of code only.', 'Time to change, time to repair.', '#concepts'),
        Q(5, 'I', 'order', 'Debugging', 'A job saves its position and then writes rows. It dies between the two. What is wrong afterwards, and what is the fix?', 'What does the restart skip?', 'That batch is lost, because the restart begins after it. Write rows first, by key, and then the position.', 'The mark claims work that was not done.', 'One transaction for both.', 'Adding retries, which '
          'do not help here.', 'Rows first, then the mark.', '#diagrams'),
        Q(6, 'I', 'catchup', 'Coding', 'Write a function for the minutes needed to clear a backlog, given arrival and capacity per second and the outage in minutes. Return None when it never clears.', 'New data keeps arriving.',
          'def catch_up(arrival, capacity, outage):\n    if capacity <= arrival:\n        return None\n    return round(arrival * outage / (capacity - arrival), 1)', 'The backlog is arrival times outage, and only the spare capacity reduces it.', 'Simulate it when rates change during the day.', 'Dividing by the full capacity.', 'Backlog over spare capacity.', '#lab',
          output='catch_up(150, 180, 150) returns 750.0 and catch_up(150, 150, 150) returns None.'),
        Q(7, 'I', 'skew', 'Scenario', 'Doubling partitions from 32 to 64 changes nothing. What do you check?', 'Who is busiest?', 'The share of the busiest key. If one key has 25% of the events, the speed-up cannot pass 4 whatever the partition count.', 'One key stays in one partition.', 'The limit may also be a shared database or a slow sink.', 'Adding still more partitions.',
          'The busiest key sets the ceiling.', '#diagrams'),
        Q(8, 'I', 'redundancy', 'Scenario', 'You run two copies of a loader, and both fail at the same moment. Why did the formula promise more?', 'Independent?', 'It assumes independent failures. The copies shared a cause: the same bad input, bug, credentials, region or deployment.', 'Shared causes cancel the benefit.', 'Deploy one copy at a time.', 'Adding a third copy.', 'Copies help only if '
          'they fail separately.', '#concepts'),
        Q(9, 'A', 'crash', 'Coding', 'Outline a test that proves a job survives a crash at any write.', 'Count, then kill each time.',
          'def crash_test(job, make_world, expected):\n    clean = make_world(); job(clean)\n    for step in range(1, clean.writes + 1):\n        w = make_world(fail_at=step)\n        try:\n            job(w)\n        except Killed:\n            job(w)\n        assert w.target == expected, step', 'A clean run counts the writes, and each write then becomes a crash point.',
          'Kill the real process at random times as well.', 'Testing one crash point.', 'Every write is a place to die.', '#lab', output='rows_first_by_key passes at all six steps; the other two jobs fail the assertion at step 2.'),
        Q(10, 'A', 'capacity', 'Scenario', 'Arrival is 150 events a second. Outages of up to 150 minutes must be cleared within 60. What capacity do you need?', 'Rearrange the formula.', '150 x (1 + 150 / 60) = 525 events a second.', 'Capacity minus arrival must clear 150 x 150 x 60 events in 3,600 seconds.', 'Automatic scaling, so that you pay only while catching up.', 'Planning for '
          '150 plus 20%.', 'The recovery target sets the capacity.', '#scenarios'),
        Q(11, 'A', 'key', 'Technology selection', 'Partition scan events by depot or by parcel?', 'What needs order, and what is skewed?', 'By parcel: the order that matters is within a parcel, and no parcel is busy. Depot totals can be built afterwards.', 'The key must keep the order you need and spread the load.', 'Depot plus a bucket number, if order by depot is not needed.',
          'Choosing the key used in reports.', 'Order where you need it, spread where you can.', '#lab'),
        Q(12, 'A', 'weakest', 'Scenario', 'Parts are 99.9, 99.9, 99.5 and 99.9%. You can improve one. Which, and what is the limit?', 'Largest share of downtime.', 'The 99.5% part: it causes most of the downtime. Even if it were perfect, the other three limit the chain to about 99.7%.', 'Improving a strong part changes little.', 'Remove a part from the chain altogether.', 'Improving the '
          'part you know best.', 'Fix the weakest, or remove a link.', '#lab'),
        Q(13, 'X', 'tradeoff', 'Architecture design', 'A quality gate blocks publication when data is doubtful. Which attributes does it help and hurt, and how do you decide?', 'Correct or on time?', 'It helps reliability and hurts availability of fresh data. Ask the owner, for a real case, whether a late figure or a wrong one is worse. Publish the last good version with a notice.', 'The answer differs for '
          'each product.', 'Block for finance, warn for operations.', 'One policy for all data.', 'Late or wrong: ask which is worse.', '#concepts'),
        Q(14, 'X', 'removal', 'Architecture design', 'Raise the availability of a critical tracking page without making the platform more available.', 'Break the chain.', 'Let the page read a copy that keeps working when the platform is down, and show the time of the last update. The page then depends on the copy and not on four parts in series.', 'Removing dependencies beats improving them.',
          'A cache with a maximum age.', 'Adding nines to every component.', 'Shorten the chain.', '#scenarios'),
        Q(15, 'X', 'extensible', 'Open-ended', 'How do you decide where to make a platform extensible?', 'Look at what changed.', 'Study past changes and known plans. Add extension points where change has come often, such as sources and consumers, and keep the rest simple until a second real case appears.', 'Flexibility has a price in every reading of the code.', 'Design for replacement rather '
          'than extension.', 'Making everything configurable.', 'Extend where change has already happened twice.', '#scenarios'),
    ],
    'mistakes': [
        M('Measuring only uptime', 'It is easy to collect.', 'Wrong data on a working page.', 'Reconcile results as well.', 'Systems that hold no data.'),
        M('Sizing to the average', 'It is the cheapest.', 'Backlogs never clear.', 'Start from a recovery target.', 'Work that may be dropped.'),
        M('Adding partitions to fix skew', 'It worked before.', 'One partition is still busy.', 'Change the key or treat the busy key separately.', 'Evenly spread keys.'),
        M('Flexible for every future', 'We might need it.', 'Nobody can change it.', 'Extend after the second real case.', 'None.')],
    'decision': {'intro': 'Which technique fits the problem?', 'rows': [
        ('Job may die halfway', 'Write by key, then move the mark', 'A repeat becomes harmless.'),
        ('One part causes most downtime', 'A second, independent copy', 'Improves the weakest link.'),
        ('Backlog after outages', 'Spare or elastic capacity', 'Only the surplus clears it.'),
        ('One busy key', 'Another key or separate handling', 'More partitions cannot split a key.'),
        ('Page must survive a platform outage', 'Read from a copy', 'Shortens the chain.')]},
    'assessment': {
        'quiz': [
            Z('Reliability', 'Saving the position before the rows leads, after a crash, to:', ['Lost rows', 'Repeated rows', 'Correct data', 'A slower job'], 'The restart skips them.'),
            Z('Chain', 'Adding one more required component to a chain:', ['Lowers availability', 'Raises availability', 'Changes nothing', 'Doubles availability'], 'One more factor below 1.'),
            Z('Recovery', 'Arrival 100 a second, capacity 200, outage 10 minutes. How long to clear it?', ['10 minutes', '5 minutes', '20 minutes', 'Never'], '100 x 10 / 100.'),
            Z('Skew', 'One key holds half of all events. The best possible speed-up is:', ['2 times', 'The number of partitions', '4 times', 'Unlimited'], 'That key needs half of the total time.'),
            Z('Redundancy', 'Two copies raise availability only if:', ['They can fail independently', 'They are in the same rack', 'They run the same version', 'They share a queue'], 'A shared cause takes both down.'),
            Z('Extensibility', 'The best evidence for an extension point is:', ['The same kind of change has happened before', 'It may be useful one day', 'Other companies have it', 'It is easy to add'], 'Follow real changes.')],
        'assignment': '<p>Take a small job that writes to a database or files. Build a crash test that stops it before each write, report the outcome for every point, and fix what fails. Then calculate the availability of its chain '
                      'and the time to clear a two-hour outage, with your assumptions listed.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: crash test 4, fix 2, calculations with assumptions 3, one trade-off explained 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Up is not right.', 'Rows by key, then the mark.', 'In series, multiply.', 'Spare capacity is recovery speed.', 'The busiest key sets the ceiling.'],
        'terms': [('At most once', 'May lose, never repeats.'), ('At least once', 'May repeat, never loses.'), ('Effectively once', 'Repeats have no effect.'), ('Catch-up time', 'Backlog divided by spare capacity.'), ('Fault injection', 'Causing failures on purpose.')],
        'configs': [('Capacity', 'arrival x (1 + outage / target)', 'From a recovery target'), ('Retention', 'well above the largest expected lag', 'Or data expires unread'), ('Partition key', 'the entity that needs order', 'Check for busy keys')],
        'practices': ['Crash-test every loader.', 'Rehearse restore and failover.', 'Measure correctness beside uptime.'],
        'talking': ['Every write is a place to die.', 'Spare capacity is how fast you recover.', 'We measured whether it was up, not whether it was right.']},
    'references': [
        {'title': 'ISO/IEC 25010:2023, Product quality model', 'url': 'https://www.iso.org/standard/78176.html', 'version': '2023', 'note': 'Definitions of quality characteristics.'},
        {'title': 'Availability and Beyond (AWS whitepaper)', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/availability-and-beyond-improving-resilience/availability-and-beyond-improving-resilience.html', 'version': 'latest', 'note': 'Availability of dependent and redundant parts.'},
        {'title': 'Google SRE book: Embracing Risk', 'url': 'https://sre.google/sre-book/embracing-risk/', 'version': 'online edition', 'note': 'Choosing the right level of reliability.'},
        {'title': 'Architecture Tradeoff Analysis Method (SEI)', 'url': 'https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/', 'version': 'current', 'note': 'Evaluating designs against competing qualities.'}],
}
