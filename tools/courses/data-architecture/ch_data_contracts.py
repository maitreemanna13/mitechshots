"""Chapter: data contracts in practice (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/data_contracts. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'data-contracts',
    'title': 'Data Contracts in Practice',
    'description': 'Write a contract for a feed, check rows and batches against it, sort proposed changes into safe and breaking, and catch '
                   'changes of meaning.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only). Ideas match the Open Data Contract Standard and schema registry compatibility rules.',
    'lab_minutes': 45,
    'prerequisites': ['Event-driven architecture and data mesh (this module).'],
    'objectives': [
        'Say what a data contract contains and who signs it.',
        'Separate problems with single rows from problems with a whole batch.',
        'Classify a proposed change as safe, notice or breaking, and name the consumers it touches.',
        'Explain why a schema check cannot see a change of meaning, and what can.',
        'Decide where in a pipeline a contract should be enforced.',
    ],
    'why': '<p>At Meridale, the orders team renamed one column on a Tuesday. Nothing failed in their system. The finance revenue report showed zero for two days before anyone noticed, and three other teams had quietly built their own copies "to be safe".</p>'
           '<p>A data contract is the written agreement that would have stopped this: what the feed contains, what each field means, what the producer promises, and how changes are announced. It only helps if a machine checks it. In the lab, a contract checks a batch of ten orders, judges four proposed changes and misses one change that only a comparison with earlier days can find.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Data Product Owner', 'Platform Engineer'],
    'outcomes': ['A contract a producer and its consumers can both read.', 'Checks that run on every batch and every change.', 'A rule for when a new major version is needed.'],
    'concepts': {
        'simple': ul(
            '<strong>Data contract</strong>: an agreement between the producer of data and its consumers about structure, meaning, quality and change.',
            '<strong>Producer</strong>: the team whose system creates the data. <strong>Consumer</strong>: anyone who reads it.',
            '<strong>Schema</strong>: fields and types. Only one part of a contract.',
            '<strong>Breaking change</strong>: a change after which an existing consumer gives a wrong answer or fails.',
            '<strong>Quarantine</strong>: a place where rejected rows wait for repair, instead of disappearing.'),
        'intermediate': '''
<p><strong>What goes into a contract.</strong> An owner and a version. Each field with its type, whether it may be empty, allowed values and, most often forgotten, its meaning: "price paid, without VAT". Rules for the batch as a whole, such as expected row counts and freshness. And a promise about change: how long notice is, and how long the old version stays.</p>
<p><strong>Rows and batches are different.</strong> In the lab five of ten rows break one rule each: a missing customer, a negative amount, a currency that is not allowed, a repeated order number and an amount sent as text. They go to quarantine, and the five good rows load. A batch that is late, has far too few rows or is mostly broken is stopped completely. Loading half of a bad batch is often worse than loading nothing, because the totals look plausible.</p>
<p><strong>Who reads what.</strong> The platform keeps a list of the fields each consumer uses. Then "who must agree to this change?" has an exact answer instead of a meeting.</p>''',
        'advanced': '''
<p><strong>Classifying changes.</strong> Adding an optional field is safe, and gives version 1.1. Renaming a field is two changes: one field removed, which breaks finance, and a new required one, which breaks older data and other writers. That needs 2.0. A new allowed value, "marketplace", breaks no schema, but marketing maps every channel to a colour and a row in a report. The lab calls this a "notice": safe to publish, but tell the readers first.</p>
<p><strong>Meaning is part of the contract.</strong> When the producer starts sending prices with VAT, every type, name and rule stays the same. All rows pass. Only a comparison with recent days notices that the total is 20% higher. A contract should therefore carry a few expectations about the data itself (ranges, averages, counts), not only about its shape.</p>
<p><strong>Versions run side by side.</strong> For a breaking change the producer publishes 2.0 next to 1.0, consumers move one at a time, and 1.0 is removed on an agreed date. For event streams, a schema registry can refuse incompatible schemas automatically. For tables, a view under the old name can serve the old shape for a while.</p>''',
        'architect': '''
<p><strong>Enforce where it is cheapest to fix.</strong> The best place is the producer's own build: a change that breaks a contract fails their tests before it ships. The second place is ingestion, where rows are quarantined and batches stopped. Checks at the consumer find the problem last, after the data has spread. Most organisations need the second place first, because it does not depend on 50 teams changing their build at once.</p>
<p><strong>Start with the feeds that hurt.</strong> Do not write contracts for 3,000 tables. Pick the ten feeds whose failure is noticed by the board, finance or customers, and the producers that change most often. A contract that nobody checks is documentation that goes out of date.</p>
<p><strong>Contracts move responsibility upstream.</strong> Without one, consumers clean up after producers, each in their own way. With one, the producer promises and is told when the promise is broken. Agree on who is told, how quickly they must respond, and what happens to the quarantined rows. Without that, quarantine becomes a second, silent data loss.</p>
<p><strong>Keep the format open.</strong> A contract stored in a vendor tool may be hard to move. A plain file in the producer's repository, in a common format such as the Open Data Contract Standard, can be read by people, tests and catalogues alike.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'Where the contract is checked',
         'caption': 'From the lab: rows with a problem go to quarantine, a bad batch stops, a proposed change is judged before it ships.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="dc-t dc-d" class="dg">
<title id="dc-t">Contract checks in a pipeline</title>
<desc id="dc-d">The producer proposes a change, which is compared with the contract before release. Its batches go to ingestion checks. Good rows are loaded for consumers, broken rows go to quarantine, and a batch that is late or mostly broken is stopped.</desc>
<g class="dg-box"><rect x="10" y="20" width="130" height="56" rx="4"/><rect x="490" y="20" width="140" height="56" rx="4"/></g><rect class="dg-acc" x="210" y="20" width="200" height="56" rx="4"/><rect class="dg-acc" x="210" y="120" width="200" height="56" rx="4"/><rect class="dg-warn" x="490" y="120" width="140" height="56" rx="4"/><rect class="dg-box" x="10" y="120" width="130" height="56" rx="4"/>
<g class="dg-txt"><text x="22" y="44">producer</text><text x="222" y="44">change check</text><text x="502" y="44">consumers</text><text x="222" y="144">batch and row checks</text><text x="502" y="144">quarantine</text><text x="22" y="144">batch arrives</text></g>
<g class="dg-mut"><text x="22" y="64">orders team</text><text x="222" y="64">safe, notice or breaking</text><text x="502" y="64">5 good rows</text><text x="222" y="164">late or mostly broken: stop</text><text x="502" y="164">5 rows held</text><text x="22" y="164">10 rows</text></g>
<g class="dg-line"><line x1="140" y1="48" x2="210" y2="48"/><line x1="75" y1="76" x2="75" y2="120"/><line x1="140" y1="148" x2="210" y2="148"/><line x1="410" y1="140" x2="490" y2="60"/><line x1="410" y1="155" x2="490" y2="155"/></g></svg>'''},
        {'id': 'changes', 'title': 'Four proposed changes',
         'caption': 'The version follows from the worst change. A schema check passes the last one, which still breaks finance.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ch-t ch-d" class="dg">
<title id="ch-t">How four changes are classified</title>
<desc id="ch-d">Adding an optional promo code is safe and gives 1.1. A new channel value is a notice to marketing and gives 1.1. Renaming the amount breaks finance and needs 2.0. Including VAT changes the meaning, breaks finance and needs 2.0, although the schema is unchanged.</desc>
<rect class="dg-acc" x="10" y="15" width="300" height="80" rx="4"/><rect class="dg-box" x="330" y="15" width="300" height="80" rx="4"/><rect class="dg-warn" x="10" y="108" width="300" height="80" rx="4"/><rect class="dg-warn" x="330" y="108" width="300" height="80" rx="4"/>
<g class="dg-txt"><text x="22" y="40">add promo_code (optional)</text><text x="342" y="40">new channel "marketplace"</text><text x="22" y="133">rename amount_pence</text><text x="342" y="133">amount now includes VAT</text></g>
<g class="dg-mut"><text x="22" y="64">safe, version 1.1</text><text x="22" y="82">nobody to ask</text><text x="342" y="64">notice, version 1.1</text><text x="342" y="82">tell marketing.channel_mix</text><text x="22" y="157">breaking, version 2.0</text><text x="22" y="175">ask finance.revenue</text><text x="342" y="157">breaking, version 2.0</text><text x="342" y="175">schema identical, total +20%</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check a batch of orders against a contract, judge four proposed changes, and find a change of meaning.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>contract.py</code>. Which field has a written meaning, and which consumer reads which fields?',
            '<strong>Run</strong> <code>python contract_lab.py</code>. Why are five rows quarantined but the batch still loaded?',
            '<strong>Look at part 2.</strong> Which two rules stop the batch? Would you rather load 5 good rows of 12, or none? Why?',
            '<strong>Explain part 3</strong>: why is a rename reported as two changes, and why does the new channel only need a notice?',
            '<strong>Part 4</strong>: no row is quarantined, yet the total is 20% higher. Which rule in the contract caught it?',
            '<strong>Add a rule</strong> to <code>checks.py</code>: the share of rows without a channel must stay under 30%. Is it a row rule or a batch rule?',
        ],
        'code': [
            tested('contract.py: the contract, its consumers and a batch', 'data_contracts/contract.py'),
            tested('checks.py: rows, batches, changes and drift', 'data_contracts/checks.py'),
            tested('contract_lab.py', 'data_contracts/contract_lab.py', 'data_contracts/contract_lab'),
            tested('test_contracts.py', 'data_contracts/test_contracts.py'),
        ],
        'verify': ul('5 rows load with a total of 8000 pence, and 5 are quarantined with one reason each.', 'The late, mostly broken batch is stopped for two reasons.',
                     'promo_code gives 1.1; the rename and the VAT change give 2.0 and name finance.revenue.', 'The VAT change quarantines nothing, and the drift check reports +20.0%.'),
        'extend': ul('Write the contract as a YAML file and load it, so that the producer can keep it in their repository.', 'Keep quarantined rows with their reason and a date, and report the oldest one each morning.'),
    },
    'scenarios': [
        {'id': 'sc-tuesday-rename', 'title': 'The Tuesday rename', 'industry': 'Retail', 'kind': 'Breaking change', 'context': 'The orders team tidied column names during a release.', 'architecture': 'Nightly extract from the order database into the warehouse.', 'volume': 'Illustrative.',
         'problem': 'Revenue showed zero for two days.', 'symptoms': ul('The load succeeded.', 'amount_pence was empty in every row.'), 'impact': 'A board report was delayed, and three teams built private copies.',
         'investigation': ol('Compared the source columns before and after the release.', 'Found that the extract selected columns by name and filled missing ones with empty values.'), 'root_cause': 'No agreement existed, and the loader accepted a missing field silently.', 'mitigation': 'Mapped the new name to the old one in the extract.',
         'solution': 'A contract for the feed, kept in the orders repository. Their build compares every change with it and fails on a breaking change unless a new major version is published beside the old one.',
         'steps': ol('Write the contract from the current feed.', 'Record which fields each consumer reads.', 'Add the comparison to the producer build.', 'Stop batches that lack required fields.'), 'code': tested('Classifying changes', 'data_contracts/checks.py'),
         'alternatives': ul('A schema registry for event streams.', 'A view under the old name for a fixed time.'), 'tradeoffs': 'The producer team does a little more work for each change.', 'validation': 'Propose a rename in a test branch and see the build fail.', 'monitoring': 'Breaking changes refused per month.',
         'interview': '"Nothing failed. That was the problem."'},
        {'id': 'sc-vat', 'title': 'The price that grew by a fifth', 'industry': 'Retail', 'kind': 'Meaning', 'context': 'A new checkout system went live in one country.', 'architecture': 'Order events with a validated schema.', 'volume': 'Illustrative.',
         'problem': 'Revenue in that country rose 20% overnight.', 'symptoms': ul('All schema checks passed.', 'Average order value rose in one country only.'), 'impact': 'A sales team was nearly paid a bonus for VAT.',
         'investigation': ol('Compared single orders with receipts.', 'Found that the new system sent prices with VAT.'), 'root_cause': 'The meaning of the field had changed, and only its shape was checked.', 'mitigation': 'Divided affected amounts by 1.2 and marked them as corrected.',
         'solution': 'The contract now states the meaning of each amount, the producer must publish a new major version to change it, and ingestion compares totals and averages with the last seven days.',
         'steps': ol('Write the meaning of every amount and date.', 'Add expectations on totals and averages.', 'Alert the producer, not only the consumer.', 'Correct and mark affected rows.'), 'code': tested('Drift against recent days', 'data_contracts/checks.py'),
         'alternatives': ul('Separate fields for net and gross amounts.'), 'tradeoffs': 'Drift checks also fire for real changes, such as a sale.', 'validation': 'Replay the day with the change and see the alarm.', 'monitoring': 'Drift alarms and their explanations.',
         'interview': '"Every row was valid, and the total was wrong."'},
        {'id': 'sc-quarantine', 'title': 'The quarantine nobody emptied', 'industry': 'Insurance', 'kind': 'Operations', 'context': 'Claims were checked against a contract, and bad rows went to quarantine.', 'architecture': 'Ingestion checks with a quarantine table.', 'volume': 'Illustrative.',
         'problem': 'After six months, 4% of claims were missing from reports.', 'symptoms': ul('The quarantine table held 40,000 rows.', 'Nobody had looked at it.'), 'impact': 'Reserves were understated.',
         'investigation': ol('Grouped quarantined rows by reason: most had one wrong code that the source had fixed long ago.'), 'root_cause': 'Rejected rows had no owner, no alert and no deadline.', 'mitigation': 'Repaired the code and reloaded the rows.',
         'solution': 'Quarantine belongs to the producer. Each morning they receive counts by reason, rows older than three days are escalated, and reports show how many rows are waiting.',
         'steps': ol('Give quarantine an owner.', 'Report by reason, daily.', 'Set a deadline and escalate.', 'Show waiting rows in reports.'), 'code': snippet('Oldest quarantined rows by reason', '''SELECT reason, count(*) AS rows_waiting, min(quarantined_on) AS oldest
FROM quarantine
GROUP BY reason
ORDER BY oldest;'''),
         'alternatives': ul('Stop the whole batch, so that nothing goes missing silently.'), 'tradeoffs': 'Stopping is louder but delays good rows.', 'validation': 'Count rows: source = loaded + quarantined.', 'monitoring': 'Age of the oldest quarantined row.',
         'interview': '"Quarantine without an owner is a slower way to lose data."'},
    ],
    'questions': [
        Q(1, 'E', 'definition', 'Conceptual', 'What is a data contract, and how is it different from a schema?', 'Shape plus what else?', 'An agreement between a producer and its consumers. It contains the schema, but also the meaning of fields, quality rules, freshness, an owner and how changes are announced.', 'Most failures are about meaning and change, not types.', 'None needed.', 'Calling a schema file a contract.', 'Shape, meaning, promises and change.'),
        Q(2, 'E', 'row-batch', 'Multiple choice', 'Which problem should stop a whole batch, rather than quarantine one row?', 'Is it about one row?', 'The batch arrives five hours late when two were promised.', 'Lateness is a property of the batch.', 'None needed.', 'Stopping a batch for one bad row.', 'Rows to quarantine, batches to stop.', '#lab',
          options=['One order has a negative amount', 'One order has an unknown currency', 'The batch arrives five hours late when two were promised', 'One order number is repeated'], answer=2),
        Q(3, 'E', 'safe', 'Conceptual', 'Why is adding an optional field usually safe?', 'Who reads it?', 'No existing consumer reads it, and old data without it is still valid. Consumers that read by name are unaffected.', 'Nothing a consumer depends on has changed.', 'None needed.', 'Assuming consumers that select all columns are unaffected.', 'New and optional is safe.'),
        Q(4, 'E', 'owner', 'Conceptual', 'Who owns a data contract?', 'Who can keep the promise?', 'The producer owns and publishes it, because only they can keep its promises. Consumers take part in changes that affect them.', 'Responsibility sits where the data is made.', 'A shared repository with the producer as owner.', 'Letting a central team own promises it cannot keep.', 'The producer promises.'),
        Q(5, 'I', 'rename', 'Scenario', 'The producer wants to rename amount_pence to amount_minor. How do you do it without breaking finance?', 'Side by side.', 'Publish version 2.0 with the new name next to 1.0, or send both fields for a while. Tell finance, agree a date, watch who still reads 1.0, and remove it after the date.', 'A rename is a removal plus an addition.', 'A view with the old name.', 'Renaming in place on a release day.', 'Add, move, then remove.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'orders(order_id, amount_pence, currency). Write a query that lists rows breaking the contract: negative amount or currency not GBP or EUR.', 'Two conditions.', "SELECT order_id,\n       CASE WHEN amount_pence < 0 THEN 'negative amount' ELSE 'currency not allowed' END AS problem\nFROM orders\nWHERE amount_pence < 0 OR currency NOT IN ('GBP', 'EUR')\nORDER BY order_id;", 'A rule can be a query.', 'Check NULL currency separately: NOT IN does not return it.', 'Forgetting that NULL NOT IN (...) is not true.', 'Rules as queries.', '#lab',
          output='For the lab batch: O-7 negative amount, O-8 currency not allowed.'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that takes two dicts of field name to type and returns the removed fields and the fields whose type changed.', 'Set differences.', "def breaking(old, new):\n    removed = sorted(set(old) - set(new))\n    changed = sorted(f for f in set(old) & set(new) if old[f] != new[f])\n    return removed, changed", 'These two kinds break every reader of the field.', 'A schema registry does the same for events.', 'Treating added fields as breaking.', 'Removed or retyped breaks readers.', '#lab',
          output="breaking({'a': 'int', 'b': 'str'}, {'a': 'str', 'c': 'int'}) returns (['b'], ['a'])."),
        Q(8, 'I', 'enum', 'Scenario', 'A new value "marketplace" is added to channel. The schema check passes. Is it safe?', 'Who maps values?', 'For the schema, yes. For a consumer that maps every channel to a report line or a colour, no: the new rows may fall into "other" or disappear. Publish it as a minor version, but tell those consumers before.', 'Compatible schemas can still surprise readers.', 'Consumers can handle unknown values explicitly.', 'Publishing silently.', 'Safe to publish, polite to warn.', '#lab'),
        Q(9, 'A', 'meaning', 'Debugging', 'All rows pass the contract, but revenue is 20% higher than usual in one country. What happened, and how would the contract catch it next time?', 'Same shape, new meaning.', 'Likely a change of meaning, such as VAT now included. Add the meaning to the contract, require a major version to change it, and compare totals and averages with recent days at ingestion.', 'Shape checks cannot see meaning.', 'Separate net and gross fields.', 'Trusting a green schema check.', 'Check the data, not only its shape.', '#lab'),
        Q(10, 'A', 'where', 'Architecture design', 'Where would you enforce contracts in a platform with 50 producer teams?', 'Cheapest fix.', 'First at ingestion, because it can be done centrally for all feeds: quarantine rows, stop batches, alert the producer. Then, team by team, in the producers\' builds, so that breaking changes fail before release. Consumer checks stay as a last line.', 'Producer checks are best, ingestion checks are possible now.', 'A schema registry for event streams.', 'Waiting until all 50 teams change their builds.', 'Ingestion now, producers next.', '#concepts'),
        Q(11, 'A', 'scope', 'Scenario', 'Your manager asks for contracts on all 3,000 tables by the end of the quarter. What do you suggest?', 'Which ones hurt?', 'Start with the ten feeds whose failures are noticed by finance, customers or regulators, and those that change most. Make their checks run automatically. A generated contract nobody checks is documentation that ages.', 'A small number of enforced contracts prevents more harm.', 'Generate drafts, but only enforce the important ones.', 'Counting contracts as success.', 'Ten enforced beat 3,000 written.', '#concepts'),
        Q(12, 'A', 'quarantine', 'Scenario', 'Quarantine has grown to 40,000 rows. What went wrong, and what do you change?', 'Who looks at it?', 'Nobody owned it. Give it to the producer, report counts by reason daily, escalate rows older than a set number of days, and show in reports how many rows are waiting. Count source = loaded + quarantined.', 'Rejected rows are still data the business expects.', 'Stop the batch instead.', 'Treating quarantine as the end of the problem.', 'Quarantine needs an owner and a deadline.', '#scenarios'),
        Q(13, 'X', 'registry', 'Technology selection', 'For Kafka events you can use a schema registry with compatibility rules. Is that a complete data contract?', 'What does it check?', 'No. It checks that schemas can be read by older or newer readers, which is valuable and automatic. It does not check meaning, value ranges, freshness or volume, and it does not know who reads which field. Add those around it.', 'Compatibility of shape is one part of a contract.', 'Contract files that refer to the registry schema.', 'Assuming compatible means harmless.', 'Registry for shape, contract for the rest.', '#concepts'),
        Q(14, 'X', 'versions', 'Architecture design', 'How long should version 1.0 stay after 2.0 is published, and who decides?', 'Readers and cost.', 'Agree a default in the shared rules, for example one quarter, so nobody negotiates every time. The platform shows who still reads 1.0. The producer may end it earlier when nobody reads it, and must extend it if an important reader cannot move in time, with a named date.', 'A default removes most arguments.', 'Different defaults for internal and external consumers.', 'Keeping old versions forever.', 'A default period, visible readers, a fixed end.', '#concepts'),
        Q(15, 'X', 'incentive', 'Open-ended', 'Producers see contracts as extra work for someone else\'s benefit. How do you make them want contracts?', 'What do they get?', 'Show what they spend today on questions and urgent fixes after changes. Make the contract cheap: a template, generated drafts, checks the platform runs. Let it protect them too: a consumer can only rely on what the contract promises. Report kept promises as a team result.', 'People keep agreements that help them.', 'Start with a team that suffers most.', 'Mandating contracts without tooling.', 'Cheap to write, useful to the writer.', '#concepts'),
    ],
    'mistakes': [
        M('A schema called a contract', 'It is easy to generate.', 'Changes of meaning pass.', 'Add meaning, expectations and change rules.', 'Very simple feeds.'),
        M('Loading half of a bad batch', 'Good rows seem valuable.', 'Totals look plausible and are wrong.', 'Stop batches that break batch rules.', 'Rows that are independent and clearly marked.'),
        M('Quarantine without an owner', 'Rows are out of the way.', 'Data goes missing slowly.', 'Owner, daily report, deadline.', 'None.'),
        M('Contracts for everything at once', 'It looks complete.', 'Nothing is checked.', 'Ten important feeds, enforced.', 'Drafts can be generated.')],
    'decision': {'intro': 'What to do with each kind of change.', 'rows': [
        ('New optional field', 'Minor version', 'No reader depends on it.'),
        ('New allowed value', 'Minor version and a notice', 'Readers that map values need warning.'),
        ('Field removed or renamed', 'Major version beside the old one', 'Readers of the field break.'),
        ('Type changed', 'Major version beside the old one', 'Readers may fail or round.'),
        ('Meaning changed', 'Major version and a drift check', 'Nothing in the shape shows it.')]},
    'assessment': {
        'quiz': [
            Z('Content', 'Which is part of a data contract but not of a schema?', ['The meaning of a field', 'Field names', 'Field types', 'Whether a field may be empty'], 'Meaning is outside the shape.'),
            Z('Rows', 'In the lab, what happened to the order with currency USD?', ['It was quarantined, and the rest of the batch loaded', 'The batch stopped', 'It was loaded', 'It was converted'], 'One bad row does not stop the batch.'),
            Z('Rename', 'Why did the rename need version 2.0?', ['A field that finance reads was removed', 'The name was longer', 'A new optional field was added', 'The owner changed'], 'Removal breaks its readers.'),
            Z('Enum', 'How did the lab treat a new channel value?', ['Notice to its reader, minor version', 'Breaking, major version', 'Ignored', 'Refused'], 'Compatible, but readers may map every value.'),
            Z('Meaning', 'What caught the VAT change?', ['Comparing the total with recent days', 'The type check', 'The row count', 'The pattern for customer numbers'], 'Shape stayed the same.'),
            Z('Where', 'Where is a breaking change cheapest to stop?', ["In the producer's build, before release", 'In the consumer report', 'In a monthly review', 'In the warehouse after loading'], 'Earliest is cheapest.')],
        'assignment': '<p>Choose a feed you know. Write its contract: owner, version, fields with meaning, batch rules and change rules. Write checks for rows, batches and proposed changes, and a drift check on one total. Propose three changes and classify them, naming the consumers to ask. Add half a page on where you would enforce it and who owns quarantine.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: complete contract 3, working checks 3, change classification 2, enforcement and ownership 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Shape, meaning, promises and change.', 'Rows to quarantine, batches to stop.', 'Removed, retyped or redefined means a major version.', 'Shape checks cannot see meaning.', 'Quarantine needs an owner.'],
        'terms': [('Data contract', 'Agreement on structure, meaning, quality and change.'), ('Breaking change', 'An existing reader fails or gives a wrong answer.'), ('Quarantine', 'Rejected rows kept for repair.'), ('Drift check', 'Comparison of today with recent days.'), ('Schema registry', 'Service that refuses incompatible event schemas.')],
        'configs': [('Field', 'type, required, allowed, meaning', 'Meaning is often missing'), ('Batch', 'row range, freshness, broken share', 'Stops the batch'), ('Change', 'safe 1.1, breaking 2.0 beside 1.0', 'With an end date')],
        'practices': ['Keep the contract in the producer repository.', 'Record which fields each consumer reads.', 'Start with the feeds that hurt most.'],
        'talking': ['Nothing failed. That was the problem.', 'Every row was valid, and the total was wrong.', 'Quarantine without an owner is a slower way to lose data.']},
    'references': [
        {'title': 'Open Data Contract Standard (Bitol, Linux Foundation)', 'url': 'https://bitol-io.github.io/open-data-contract-standard/latest/', 'version': 'current', 'note': 'An open format for writing data contracts as files.'},
        {'title': 'Schema Evolution and Compatibility (Confluent Schema Registry)', 'url': 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html', 'version': 'current', 'note': 'Backward, forward and full compatibility for event schemas.'},
        {'title': 'AsyncAPI documentation', 'url': 'https://www.asyncapi.com/docs', 'version': '3.x', 'note': 'Describing event channels and messages, a common base for event contracts.'}],
}
