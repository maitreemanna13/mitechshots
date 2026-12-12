"""Chapter: functional and non-functional requirements (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/nfr_checks. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'requirements-nfrs',
    'title': 'Functional and Non-Functional Requirements',
    'description': 'Turn "fast, scalable, real time" into requirements with a measure, a limit and an owner, then test pipeline '
                   'designs against them.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['The Data Architect and Neighbouring Roles (this module). Incremental loading at a basic level.'],
    'objectives': [
        'Separate functional requirements, non-functional requirements and constraints.',
        'Rewrite a vague request as a measurable statement with an owner.',
        'Choose a measure that exposes the failure the business fears.',
        'Test two pipeline designs against the same requirements.',
        'Turn business volumes into peak rates and storage.',
    ],
    'why': '<p>"The data must be available in real time" sounds like a requirement. It cannot be tested, priced or refused, so it is '
           'a wish. One team hears five seconds, another hears "before the morning meeting", and the difference between them may be '
           'most of the budget.</p>'
           '<p>This chapter makes requirements testable, literally. The lab stores them as data, checks their wording, and then runs '
           'them against two versions of a scan pipeline. One version looks healthy and loses 25 scans. The requirement finds it '
           'before a customer does.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Product Owner', 'Business Analyst'],
    'outcomes': ['A template for requirements that can be tested.', 'A small harness that evaluates a pipeline against its limits.',
                 'A capacity estimate you can explain line by line.'],
    'concepts': {
        'simple': ul(
            '<strong>Functional requirement (FR)</strong>: what the platform does. "Show the latest scan of a parcel."',
            '<strong>Non-functional requirement (NFR)</strong>: how well it must do it. "95% of scans are visible within 30 minutes."',
            '<strong>Constraint</strong>: a limit you do not get to choose. "Customer data stays in the UK."',
            '<strong>Measure</strong>: the exact calculation that decides whether a requirement is met.',
            '<strong>Owner</strong>: the person who needs it, can explain why, and may change the limit.'),
        'intermediate': '''
<p><strong>Four parts make an NFR testable:</strong> a measure, a limit, the conditions, and an owner. The lab's checker rejects
"Scan data must be available in real time" for a vague word and no measure. After a workshop it becomes two requirements:
95% of scans are queryable within 30 minutes of reaching the gateway, and successful loads are never more than 120 minutes
apart.</p>
<p><strong>Why two?</strong> Because they catch different failures. In the lab an outage stops the loader from 10:00 to 12:30 on
one day. The percentile hardly notices, since only a small share of four days' scans was affected. The longest gap shows 165
minutes and fails. A percentile describes the usual experience; a maximum describes the worst day.</p>
<p><strong>Write down where the clock starts.</strong> "Within 30 minutes" of the scan, or of its arrival? One handheld in the lab
is offline for six hours. No pipeline can show a scan that it has not received, so this requirement starts at the gateway. Time spent
offline is a separate requirement for the device team.</p>''',
        'advanced': '''
<p><strong>Requirements choose designs.</strong> The first loader remembers the newest <em>event</em> time and reads anything later.
It is a common pattern and it silently skips every scan that arrives late: 25 in the lab. It also loads the gateway's repeats.
The second loader remembers the <em>arrival</em> time and ignores ids it already has. Nothing is missing and nothing is
duplicated. Neither design passes the longest-gap limit, because that depends on recovery, not on loading logic. That
failure needs a retry, a standby or an alert, or a conversation about the limit.</p>
<p><strong>Measure completeness against the input.</strong> "No scan may be lost" compares landing with silver. Counting rows in
silver alone shows a healthy, rising number in both designs.</p>
<p><strong>Do the arithmetic early.</strong> 400,000 parcels a day with 9 scans each is 3.6 million events: 41.7 a second on average.
If 60% arrive in four evening hours, the peak is 150 a second. At 350 bytes each, that is 1.26 GB a day. These numbers rule
out some large designs before anyone compares products.</p>''',
        'architect': '''
<p><strong>Every NFR has a price, so show it.</strong> Moving from hourly to five-minute freshness changes scheduling, on-call
cover and compute. Offer two or three levels with a cost for each and let the owner choose. People ask for "always" when nobody
has told them what it costs.</p>
<p><strong>Trace both ways.</strong> Each requirement should point to the component that satisfies it and the check that proves
it. A requirement with no check is a hope. A component that serves no requirement is a candidate for removal.</p>
<p><strong>Use a checklist for what nobody mentions.</strong> Stakeholders talk about speed and reports. They rarely mention
retention, deletion requests, recovery, audit or cost. ISO/IEC 25010:2023 lists nine product quality characteristics and works well
as a prompt. For data, add completeness, freshness, uniqueness and lineage.</p>
<p><strong>Keep the checks running.</strong> The same measures that accept the design become service level indicators in
production. The requirement, the test and the alert should be one definition.</p>''',
    },
    'diagrams': [
        {'id': 'anatomy', 'title': 'From a wish to a testable requirement',
         'caption': 'The four parts of a testable requirement, using the first requirement from the lab.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="an-t an-d" class="dg">
<title id="an-t">Anatomy of a testable requirement</title>
<desc id="an-d">The wish "scan data in real time" becomes four parts. Measure: arrival to queryable. Limit: 30 minutes for 95 percent. Conditions: scans that reached the gateway. Owner: Operations.</desc>
<rect class="dg-warn" x="10" y="10" width="620" height="40" rx="4"/><g class="dg-txt"><text x="22" y="35">"Scan data must be available in real time"</text></g>
<g class="dg-acc"><rect x="10" y="90" width="145" height="84" rx="4"/><rect x="168" y="90" width="145" height="84" rx="4"/><rect x="326" y="90" width="150" height="84" rx="4"/><rect x="489" y="90" width="141" height="84" rx="4"/></g>
<g class="dg-txt"><text x="20" y="114">measure</text><text x="178" y="114">limit</text><text x="336" y="114">conditions</text><text x="499" y="114">owner</text></g>
<g class="dg-mut"><text x="20" y="138">from arrival</text><text x="20" y="158">to queryable</text><text x="178" y="138">30 minutes</text><text x="178" y="158">for 95%</text><text x="336" y="138">scans that reach</text><text x="336" y="158">the gateway</text><text x="499" y="138">Operations</text></g>
<g class="dg-line"><line x1="82" y1="50" x2="82" y2="90"/><line x1="240" y1="50" x2="240" y2="90"/><line x1="400" y1="50" x2="400" y2="90"/><line x1="558" y1="50" x2="558" y2="90"/></g></svg>'''},
        {'id': 'late', 'title': 'Why the event-time loader loses a late scan',
         'caption': 'The scan happened at 09:00 and arrived at 15:00. By then the event-time mark had already passed it.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="la-t la-d" class="dg">
<title id="la-t">A late scan and two kinds of watermark</title>
<desc id="la-d">A handheld records a scan at 09:00 and sends it at 15:00. The event-time loader has already loaded scans up to 14:55, so 09:00 is not newer and is skipped. The arrival-time loader reads everything that arrived since 14:45, so the scan is loaded.</desc>
<g class="dg-line"><line x1="20" y1="50" x2="620" y2="50"/><line x1="90" y1="42" x2="90" y2="58"/><line x1="470" y1="42" x2="470" y2="58"/></g>
<g class="dg-txt"><text x="60" y="30">09:00 scanned</text><text x="430" y="30">15:00 arrives</text></g><g class="dg-mut"><text x="215" y="72">handheld offline</text></g>
<rect class="dg-warn" x="20" y="92" width="290" height="74" rx="4"/><rect class="dg-acc" x="330" y="92" width="290" height="74" rx="4"/>
<g class="dg-txt"><text x="32" y="114">event-time mark: 14:55</text><text x="342" y="114">arrival mark: 14:45</text></g>
<g class="dg-mut"><text x="32" y="136">09:00 is not newer</text><text x="32" y="155">skipped, and no error</text><text x="342" y="136">15:00 is newer</text><text x="342" y="155">loaded, checked by scan_id</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Make four draft requirements testable, and let them judge two loader designs.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>DRAFT</code> in <code>requirements_model.py</code> and rewrite each one yourself before you read '
            '<code>AGREED</code>.',
            '<strong>Compare</strong> the two loaders in <code>run()</code> in <code>scans.py</code>. Predict which requirements each one meets.',
            '<strong>Run</strong> <code>python nfr_lab.py</code>.',
            '<strong>Find the lost scans</strong>: list the ids that are in landing and not in silver for the event-time design. What do they share?',
            '<strong>Change the outage</strong> so that the arrival-time design meets all four requirements. How long may an outage last?',
            '<strong>Recalculate capacity</strong> for a peak season with twice the parcels and 70% of scans in three hours.',
        ],
        'code': [
            tested('scans.py: the source and two loader designs', 'nfr_checks/scans.py'),
            tested('requirements_model.py: requirements as data, with measures', 'nfr_checks/requirements_model.py'),
            tested('nfr_lab.py', 'nfr_checks/nfr_lab.py', 'nfr_checks/nfr_lab'),
            tested('test_nfr.py', 'nfr_checks/test_nfr.py'),
        ],
        'verify': ul('The checker rejects N1 and N3 of the draft.',
                     'The event-time loader misses 25 scans and loads 15 duplicates.',
                     'The arrival-time loader meets every requirement except N1b.',
                     'The capacity estimate gives a peak of 150 events a second.'),
        'extend': ul('Retry every 5 minutes after a failure, and see how N1b changes.',
                     'Add a retention requirement with a measure that fails when landing holds scans older than its limit.'),
    },
    'scenarios': [
        {'id': 'sc-green-loss', 'title': 'Green dashboards and missing scans', 'industry': 'Logistics', 'kind': 'Data loss',
         'context': 'Claims staff could not find scans that drivers remembered making.',
         'architecture': 'Gateway to landing, 15-minute incremental loads to silver.', 'volume': 'Illustrative.',
         'problem': 'A small share of scans never reached silver.',
         'symptoms': ul('All loads succeeded.', 'Row counts rose every day.'),
         'impact': 'Valid claims were refused.',
         'investigation': ol('Compared ids in landing with ids in silver.', 'Grouped the missing ids by delay between scan and arrival.'),
         'root_cause': 'The loader filtered on event time, so scans from offline handhelds were already "too old" when they arrived.',
         'mitigation': 'Reloaded the affected days from landing.',
         'solution': 'Load by arrival time with a check on the id, and a completeness requirement measured on every run.',
         'steps': ol('Add the arrival time at landing.', 'Change the loader.', 'Add the comparison as a check after each load.'),
         'code': tested('Both loaders', 'nfr_checks/scans.py'),
         'alternatives': ul('Keep event time and re-read the last day on each run, removing duplicates.'),
         'tradeoffs': 'Arrival time must be stored for ever, and daily totals can change after the day ends.',
         'validation': 'Replay a day that contains offline handhelds and compare ids.',
         'monitoring': 'Ids in landing that are not in silver after two loads.',
         'interview': '"Success meant the job ended. Nobody had required the data to be complete."'},
        {'id': 'sc-five-nines', 'title': 'A request for 99.99% availability', 'industry': 'Insurance', 'kind': 'Cost of an NFR',
         'context': 'A steering group asked for 99.99% on an internal reporting platform.', 'architecture': 'Single-region cloud warehouse.',
         'volume': 'Illustrative: 200 users, weekdays 07:00 to 19:00.', 'problem': 'The estimate rose far beyond the budget.',
         'symptoms': ul('A design with two active regions, for reports read in office hours.'), 'impact': 'The programme was close to cancellation.',
         'investigation': ol('Asked what happens if reports are down for an hour at 10:00.', 'Asked the same for Sunday night.'),
         'root_cause': 'The number was copied from a customer-facing system.', 'mitigation': 'Paused the second region.',
         'solution': 'Agreed 99.5% during business hours, recovery within 4 hours, and no more than 24 hours of data to reload.',
         'steps': ol('Convert each level into minutes of downtime.', 'Show a cost for each.', 'Let the owner choose.'),
         'code': snippet('What a percentage means over 30 days', '''allowed downtime = 30 days x 24 h x 60 min x (1 - availability)
99%     432.0 minutes
99.9%    43.2 minutes
99.99%    4.3 minutes''', 'text'),
         'alternatives': ul('High availability only for the two reports that customers see.'),
         'tradeoffs': 'A regional failure will be visible to staff.', 'validation': 'Rehearse a restore and time it.',
         'monitoring': 'Availability counted in business hours only.',
         'interview': '"I turned nines into minutes and prices. The choice became easy."'},
        {'id': 'sc-forgotten', 'title': 'The requirement nobody mentioned', 'industry': 'Healthcare', 'kind': 'Missing requirement',
         'context': 'A platform was ready to launch.', 'architecture': 'Append-only lake with five years of history.', 'volume': 'Illustrative.',
         'problem': 'The privacy team asked how one person\'s data would be deleted.',
         'symptoms': ul('No key linked a person to their rows in older files.'), 'impact': 'Launch moved by ten weeks.',
         'investigation': ol('Traced one person through every table and export.'),
         'root_cause': 'Privacy had not been interviewed, and the requirement list covered only what stakeholders had asked for.',
         'mitigation': 'Launched without personal fields.',
         'solution': 'A subject key in every table, a tested deletion job, and a standing checklist of qualities used in each interview.',
         'steps': ol('Add the key.', 'Write the deletion job with a test.', 'Add privacy, security and operations to the stakeholder list.'),
         'code': snippet('A deletion requirement that can be tested', '''id: N9        owner: Data protection officer
text: after a valid request, the person's rows are gone from all governed tables within 30 days
measure: rows found for the subject key in any governed table, 30 days after the request
limit: 0''', 'text'),
         'alternatives': ul('Encrypt each person\'s fields with their own key and destroy the key.'),
         'tradeoffs': 'Deletion rewrites history files, and backups need their own rule.',
         'validation': 'Delete a synthetic person and search everywhere.', 'monitoring': 'Age of the oldest open request.',
         'interview': '"Ask for the requirements people forget, because those move launch dates."'},
    ],
    'questions': [
        Q(1, 'E', 'nfr', 'Conceptual', 'What is the difference between a functional and a non-functional requirement?', 'What, or how well.',
          'A functional requirement says what the system does. A non-functional one says how well: speed, completeness, security, cost.',
          'They are tested in different ways.', 'Some teams say "quality requirement", which is clearer.', 'Treating NFRs as optional.',
          'What it does, against how well it does it.'),
        Q(2, 'E', 'testable', 'Multiple choice', 'Which statement can be tested as written?', 'Measure and limit.',
          '"95% of scans are queryable within 30 minutes of reaching the gateway."', 'It names a measure, a limit and a starting point.',
          'None needed.', 'Accepting familiar words such as "scalable".', 'If two people could disagree on the result, rewrite it.', '#diagrams',
          options=['The platform must be highly scalable', 'Reports should load quickly',
                   '95% of scans are queryable within 30 minutes of reaching the gateway', 'Data must be available in real time'], answer=2),
        Q(3, 'E', 'constraint', 'Conceptual', 'Is "customer data must stay in the UK" a requirement or a constraint? Does it matter?', 'Can it be traded?',
          'A constraint: it limits the options and cannot be traded for cost. It matters because you apply it before comparing designs.',
          'Constraints remove options; requirements rank them.', 'Record both in one list with a type.', 'Scoring it as one criterion among many.',
          'Filter by constraints, then compare on requirements.'),
        Q(4, 'E', 'owner', 'Conceptual', 'Why does every requirement need an owner?', 'Who can change it?',
          'Someone must explain why it exists, accept its cost, and approve a change.', 'Limits get negotiated during delivery.',
          'A role, if people move often.', 'Naming the architect as owner of everything.', 'No owner, no negotiation.'),
        Q(5, 'I', 'percentile', 'Scenario', 'A p95 freshness target was met in a month that included a two-hour outage. Is the measure wrong?',
          'What does it describe?', 'No, but it is not enough. A percentile describes the usual case. Add a limit on the longest gap.',
          'Short outages touch few rows over a month.', 'Evaluate p95 per day instead.', 'Replacing p95 with an average, which hides even more.',
          'Use a percentile for the usual day and a maximum for the worst.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Tables landing(scan_id, arrived_min) and silver(scan_id). Count the scans that arrived by minute 5000 and are not '
          'in silver.', 'Anti-join.',
          'SELECT count(DISTINCT l.scan_id) AS missing\nFROM landing l\nWHERE l.arrived_min <= 5000\n'
          '  AND NOT EXISTS (SELECT 1 FROM silver s WHERE s.scan_id = l.scan_id);',
          'DISTINCT stops repeated deliveries from being counted twice.', 'LEFT JOIN with IS NULL.',
          'NOT IN when silver.scan_id can be NULL: the result is then always 0.', 'Completeness compares output with input.', '#lab',
          output='One row with the number of missing scans. The arrival-time design gives 0.'),
        Q(7, 'I', 'capacity', 'Coding', 'A source sends 8.64 million events a day, half of them in 6 hours. Write a function that returns average and '
          'peak events per second.', 'Seconds in the peak window.',
          'def rates(per_day, peak_share, peak_hours):\n    return per_day / 86400, per_day * peak_share / (peak_hours * 3600)',
          'The peak window has 21,600 seconds and receives half the events.', 'Use measured per-minute counts when you have them.',
          'Sizing for the average.', 'Size for the peak, pay for the average where you can.', '#lab',
          output='rates(8_640_000, 0.5, 6) returns (100.0, 200.0).'),
        Q(8, 'I', 'clock', 'Debugging', 'Operations says scans appear after six hours. The team says 18 minutes. Both have data. How?',
          'Where does each clock start?', 'Operations counts from the scan, the team from arrival at the gateway. Handhelds were offline in between.',
          'A duration needs a defined start.', 'Report both, with different owners.', 'Arguing about the tools.',
          'Name the start event of every duration.', '#diagrams'),
        Q(9, 'A', 'design', 'Debugging', 'An incremental loader uses WHERE event_time > (SELECT max(event_time) FROM target). What fails, and how would you '
          'notice?', 'Late arrivals.', 'Rows that arrive after a newer row has been loaded are skipped without an error. Compare ids between input and target.',
          'The mark moves past them.', 'Track arrival time, or re-read a window and remove duplicates.', 'Trusting job status.',
          'Event-time marks drop late data silently.', '#lab'),
        Q(10, 'A', 'tradeoff', 'Scenario', 'A stakeholder insists on one-minute freshness. How do you handle it?', 'What is it for?',
          'Ask which decision needs it, price one minute against fifteen, and offer one minute for that use only.',
          'Often one screen needs it, not the whole platform.', 'A direct operational feed beside the platform.',
          'Refusing, or agreeing without a price.', 'Find the decision behind the number.', '#concepts'),
        Q(11, 'A', 'recovery', 'Scenario', 'Explain RPO and RTO for a pipeline that loads every 15 minutes from a source that keeps 7 days of data.',
          'Loss and time.', 'RPO is how much data you may lose; with 7 days of replay it can be zero if recovery starts within 7 days. RTO is how '
          'long until the data is usable again, including the time to catch up.', 'Replay limits loss, catch-up sets the time.',
          'Longer retention in a landing zone you control.', 'Forgetting the catch-up time.', 'Retention protects RPO; catch-up speed drives RTO.',
          '#scenarios'),
        Q(12, 'A', 'trace', 'Configuration', 'What fields would you keep for each requirement so that it can be traced to a running check?', 'Both directions.',
          'Id, type, statement, owner, measure name, limit, component, check or alert name, and status.',
          'The measure name joins the document to the code.', 'Keep it as a file beside the pipeline.', 'A document with no link to tests.',
          'One id from workshop to alert.', '#lab'),
        Q(13, 'X', 'conflict', 'Architecture design', 'Finance wants figures that never change. Operations wants them within 30 minutes. Design for both.',
          'Two moments.', 'Publish a provisional figure quickly and a closed figure after a stated cut-off. Keep corrections as '
          'separate later entries, and label both in the same table.', 'The two needs apply at different times to the same data.',
          'Separate tables, if the audiences never meet.', 'One table that changes silently.', 'Provisional and closed, both named.', '#concepts'),
        Q(14, 'X', 'elicitation', 'Open-ended', 'How do you discover the non-functional requirements that nobody states?', 'Who was not invited?',
          'Use a quality checklist, interview security, privacy, operations and finance, read past incidents, and ask "what would '
          'make us switch this off?"', 'Stakeholders describe what they see, not what they assume.', 'A quality attribute workshop.',
          'Interviewing report users only.', 'Checklist, incidents and the people nobody invited.', '#scenarios'),
        Q(15, 'X', 'failing', 'Technology selection', 'Two designs: A meets all limits at three times the cost; B misses one limit slightly. How do you decide?',
          'Ask the owner of that limit.', 'Show the owner what the miss means in real cases and what meeting it costs. They accept it, '
          'change the limit or fund A. Record the result.', 'A limit is a business choice with a price.', 'Improve B at the failing point only.',
          'Letting a weighted score hide a failed requirement.', 'Bring the failed limit to its owner with a price.', '#decision'),
    ],
    'mistakes': [
        M('Accepting adjectives', 'Everybody agrees with "scalable".', 'No test can fail.', 'Ask for a measure, a limit and an owner.', 'Early notes, before the workshop.'),
        M('One freshness number', 'It is simple to report.', 'A bad day is hidden in a good month.', 'A percentile and a maximum.', 'Throwaway prototypes.'),
        M('Trusting green jobs', 'Success looks like correctness.', 'Users find missing rows.', 'Compare input and output ids.', 'None.'),
        M('Sizing for the average', 'It is the first number you are given.', 'Queues at the same hour every day.', 'Estimate the peak window.',
          'Batch work with no deadline.')],
    'decision': {'intro': 'Which measure fits the worry?', 'rows': [
        ('"It is usually slow"', 'Percentile of delay per day', 'Describes the typical experience.'),
        ('"What if it stops?"', 'Longest gap between good loads', 'Shows the worst case.'),
        ('"Something is missing"', 'Ids in input and not in output', 'Row counts cannot show it.'),
        ('"It was counted twice"', 'Rows minus distinct keys', 'Finds repeated delivery.'),
        ('"Can it cope in December?"', 'Peak rate and time to catch up', 'Averages hide the evening peak.')]},
    'assessment': {
        'quiz': [
            Z('NFR', 'What is missing from "no scan may be lost" before it can be tested?', ['A measure that compares input with output',
              'A choice of database', 'A longer sentence', 'A functional requirement'], 'Define how loss is counted, and up to when.'),
            Z('Measures', 'In the lab, which requirement did the outage break in both designs?', ['The longest gap between loads',
              'Duplicates', 'Missing scans', 'None'], 'It depends on recovery, not on loading logic.'),
            Z('Loading', 'Why did the event-time loader lose scans?', ['Late scans were older than its mark', 'The outage deleted them',
              'The gateway dropped them', 'SQLite ignored duplicates'], 'The mark had moved past them.'),
            Z('Constraints', 'How should a legal constraint be used in design?', ['To remove options before scoring', 'As one weighted criterion',
              'After choosing a vendor', 'Only in contracts'], 'It cannot be traded.'),
            Z('Capacity', '3.6 million events a day, 60% in 4 hours. What is the peak rate?', ['150 a second', '41.7 a second', '250 a second',
              '900 a second'], '2.16 million divided by 14,400 seconds.'),
            Z('Availability', 'About how much downtime does 99.9% allow in 30 days?', ['43 minutes', '7 hours', '4 minutes', 'None'],
              '43,200 minutes times 0.001.')],
        'assignment': '<p>Take a pipeline you know, or the lab. Collect three vague requests for it and turn them into at least five testable '
                      'requirements, one of them about something nobody asked for. Implement two of the measures in SQL or Python and show '
                      'one passing and one failing.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: testable wording 4, measures that run 4, owners and reasons 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['Measure, limit, conditions, owner.', 'Percentile for the usual day, maximum for the worst.', 'Say where the clock starts.',
                  'Completeness compares input and output.', 'Size for the peak.'],
        'terms': [('FR', 'What the system does.'), ('NFR', 'How well it does it.'), ('Constraint', 'A limit you cannot trade.'),
                  ('RPO', 'How much data may be lost.'), ('RTO', 'How long until service returns.'), ('SLI', 'The measure behind a service level.')],
        'configs': [('p95 arrival to queryable', '30 min', 'Usual experience (the lab\'s N1a)'),
                    ('Longest gap between loads', '120 min', 'Worst case (N1b)'),
                    ('Missing ids', '0', 'Completeness against the input (N2a)')],
        'practices': ['Keep requirements as data beside the code.', 'Show a price for each level.', 'Reuse acceptance measures as alerts.'],
        'talking': ['A wish cannot be tested, priced or refused.', 'I turned nines into minutes.', 'Success meant the job ended, not that the data arrived.']},
    'references': [
        {'title': 'ISO/IEC 25010:2023, Product quality model', 'url': 'https://www.iso.org/standard/78176.html', 'version': '2023',
         'note': 'Nine product quality characteristics, useful as a checklist.'},
        {'title': 'arc42 documentation: Quality requirements', 'url': 'https://docs.arc42.org/section-10/', 'version': 'current',
         'note': 'Quality scenarios as specific, measurable statements.'},
        {'title': 'Quality Attribute Workshops, Third Edition (SEI)',
         'url': 'https://www.sei.cmu.edu/library/quality-attribute-workshops-qaws-third-edition/', 'version': '3rd edition',
         'note': 'A workshop method for finding quality requirements.'},
        {'title': 'Google SRE book: Service Level Objectives', 'url': 'https://sre.google/sre-book/service-level-objectives/', 'version': 'online edition',
         'note': 'Indicators, objectives and why percentiles beat averages.'}],
}
