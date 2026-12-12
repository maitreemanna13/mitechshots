"""Chapter: medallion architecture (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/medallion_layers. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'medallion-architecture',
    'title': 'Medallion Architecture: Landing, Bronze, Silver, Gold and Serving',
    'description': 'What each layer promises, how bronze lets you repair a wrong rule after the source has forgotten, and when fewer '
                   'layers are better.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only). The ideas apply to any lakehouse or warehouse.',
    'lab_minutes': 40,
    'prerequisites': ['Data lake, warehouse and lakehouse (Module 4), where a first files-to-gold pipeline is built.'],
    'objectives': [
        'State the promise of each layer in one sentence.',
        'Repair a wrong business rule from bronze.',
        'Rebuild only the days that changed, including those reached by late rows.',
        'Account for every row between two layers.',
        'Decide when a layer can be left out.',
    ],
    'why': '<p>Meridale Group runs shops in many countries. On day 4 its finance team notices that refunds have been added to the sales and not taken away. The rule is easy to correct. The question is whether the old days can be calculated again, because the tills keep their files for two days only.</p>'
           '<p>This is the moment for which the medallion architecture was made. People often remember the three colours and forget the reason. Each layer exists since it makes a promise that the others cannot make. In this chapter you test those promises, and you also see what happens when somebody skips a layer.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Architect'],
    'outcomes': ['A clear contract for each layer.', 'A repair from bronze, with the corrected figures.', 'A reason for each layer you keep.'],
    'concepts': {
        'simple': ul(
            '<strong>Landing</strong>: the place where files arrive. Often emptied after a while.',
            '<strong>Bronze</strong>: everything as received, with its origin. No business rules.',
            '<strong>Silver</strong>: one clean, typed row per real thing. Repeats and errors are handled here.',
            '<strong>Gold</strong>: tables made for a question, such as sales per shop and day.',
            '<strong>Serving</strong>: how people and programs reach gold: a view, a dashboard, an API.',
            '<strong>Medallion</strong>: only a name for this order of layers. You may call them raw, clean and curated.'),
        'intermediate': '''
<p><strong>One promise each.</strong> Bronze: "nothing that arrived is lost, and I can tell you where it came from." Silver: "each sale is here once, with the right type and one agreed meaning." Gold: "this answers the question, quickly and in business words."</p>
<p><strong>Bronze is the memory.</strong> In the lab, the repair needs days 2 and 4. The source still holds files 3 and 4, but the rows of day 2 came in files 2 and 3. Without bronze, day 2 could never be repaired. With it, one run of the corrected rule is enough, and S2 changes from 3.00 to -3.00.</p>
<p><strong>Silver is the agreement.</strong> Two teams read bronze directly. One adds up all rows and gets 75.50, and the other takes only the sales and gets 67.50. Both can defend their figure. Silver with one shared rule says 62.50. Without silver, each report would hold its own private version of the truth.</p>''',
        'advanced': '''
<p><strong>Late rows need an address.</strong> File 3 contains a sale of day 2. The silver step therefore returns the set of <em>days</em> it has touched, and gold rebuilds exactly those. A job that only rebuilds "yesterday" would leave day 2 wrong for ever.</p>
<p><strong>Count between layers.</strong> Eleven rows in bronze are nine in silver, one rejected and one repeat. This sum is calculated after each run. If it does not work out, the run should stop, for rows have been lost without a reason.</p>
<p><strong>Reject, with the address.</strong> The amount "abc" is stored as rejected with its file, line and reason. The source can be shown the exact line. Nobody has to guess.</p>
<p><strong>Rebuild must equal fresh.</strong> A test runs the four days with the wrong rule, repairs them, and compares the result with a run that used the right rule from the beginning. They must be equal. The same test proves that running everything twice changes nothing.</p>''',
        'architect': '''
<p><strong>Layers are promises, not folders.</strong> A table called "silver_orders" that contains repeats is not silver. Write the promise beside each layer, and check it automatically.</p>
<p><strong>Do not count to three because it is customary.</strong> A small, clean source with a stable history may go straight into silver. A complex domain may need two steps in silver: first cleaned per source, then combined. Each copy costs storage, time and attention. It must earn that.</p>
<p><strong>Decide who may read what.</strong> Bronze holds personal data in full and has no agreed meaning. Restrict it to the engineers who own it. Offer silver to analysts and data scientists, and gold to everyone who needs it.</p>
<p><strong>Keeping everything for ever has a price and a limit.</strong> Privacy law may require that a person is erased from bronze as well. Plan how you find and remove one person there, for example with a key per person, before the first request arrives.</p>
<p><strong>Medallion says nothing about ownership.</strong> Who looks after silver if 50 domains deliver data? That is the subject of the data mesh chapter. The two can be combined: each domain has its own layers and publishes only its gold.</p>''',
    },
    'diagrams': [
        {'id': 'promises', 'title': 'Layers and their promises',
         'caption': 'From the lab. The counts show where the eleven rows go.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="me-t me-d" class="dg">
<title id="me-t">Landing, bronze, silver, gold and serving</title>
<desc id="me-d">Landing keeps files for two days. Bronze keeps 11 rows as received. Silver keeps 9 clean rows, with 1 rejected and 1 repeat. Gold holds 6 rows, one per shop and day. Serving gives access.</desc>
<rect class="dg-box" x="10" y="30" width="104" height="74" rx="4"/><rect class="dg-acc" x="136" y="30" width="116" height="74" rx="4"/><rect class="dg-acc" x="274" y="30" width="116" height="74" rx="4"/><rect class="dg-acc" x="412" y="30" width="104" height="74" rx="4"/><rect class="dg-box" x="538" y="30" width="92" height="74" rx="4"/><rect class="dg-warn" x="274" y="132" width="116" height="44" rx="4"/>
<g class="dg-txt"><text x="20" y="54">landing</text><text x="146" y="54">bronze: 11</text><text x="284" y="54">silver: 9</text><text x="422" y="54">gold: 6</text><text x="548" y="54">serving</text><text x="284" y="159">rejected: 1</text></g>
<g class="dg-mut"><text x="20" y="76">files, for</text><text x="20" y="93">two days</text><text x="146" y="76">as received,</text><text x="146" y="93">with origin</text><text x="284" y="76">once, typed,</text><text x="284" y="93">one meaning</text><text x="422" y="76">answers a</text><text x="422" y="93">question</text><text x="548" y="76">access</text></g>
<g class="dg-line"><line x1="114" y1="67" x2="136" y2="67"/><line x1="252" y1="67" x2="274" y2="67"/><line x1="390" y1="67" x2="412" y2="67"/><line x1="516" y1="67" x2="538" y2="67"/><line x1="220" y1="104" x2="274" y2="150"/></g></svg>'''},
        {'id': 'repair', 'title': 'Repairing day 2 on day 4',
         'caption': 'From the lab. Day 2 needs files 2 and 3. The source has already deleted file 2.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="re-t re-d" class="dg">
<title id="re-t">Files at the source and in bronze on day 4</title>
<desc id="re-d">The source keeps files 3 and 4; files 1 and 2 are gone. Bronze has files 1 to 4. Day 2 needs files 2 and 3, so it can be rebuilt from bronze and not from the source.</desc>
<g class="dg-txt"><text x="10" y="42">source</text><text x="10" y="102">bronze</text></g>
<g class="dg-box"><rect x="90" y="20" width="76" height="36" rx="4" stroke-dasharray="4 4"/><rect x="346" y="20" width="76" height="36" rx="4"/><rect x="90" y="80" width="76" height="36" rx="4"/><rect x="346" y="80" width="76" height="36" rx="4"/></g><rect class="dg-warn" x="176" y="20" width="76" height="36" rx="4" stroke-dasharray="4 4"/><rect class="dg-acc" x="261" y="20" width="76" height="36" rx="4"/><rect class="dg-acc" x="176" y="80" width="76" height="36" rx="4"/><rect class="dg-acc" x="261" y="80" width="76" height="36" rx="4"/>
<g class="dg-mut"><text x="104" y="43">deleted</text><text x="190" y="43">deleted</text><text x="178" y="140">day 2 needs both</text></g><g class="dg-txt"><text x="280" y="43">file 3</text><text x="365" y="43">file 4</text><text x="109" y="103">file 1</text><text x="195" y="103">file 2</text><text x="280" y="103">file 3</text><text x="365" y="103">file 4</text><text x="450" y="43">day 2: not possible</text><text x="450" y="103">day 2: repaired</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Load four days through the layers, correct a wrong rule, and see which layer makes the repair possible.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read the four files</strong> in <code>layers.py</code>. Find the repeat, the wrong amount and the late row.',
            '<strong>Run</strong> <code>python medallion_lab.py</code>. Why does file 3 rebuild two days?',
            '<strong>Explain</strong> why day 2 cannot be repaired from the source, although file 3 is still there.',
            '<strong>Break a promise</strong>: make <code>to_gold</code> rebuild only the day with the number of the file. Which test fails?',
            '<strong>Add a column</strong> "currency" to file 5. Which layers have to change at once, and which can wait?',
            '<strong>Write the promise</strong> of each layer for a pipeline you know, in one sentence. Is it kept?',
        ],
        'code': [
            tested('layers.py: one function per layer', 'medallion_layers/layers.py'),
            tested('medallion_lab.py', 'medallion_layers/medallion_lab.py', 'medallion_layers/medallion_lab'),
            tested('test_layers.py', 'medallion_layers/test_layers.py'),
        ],
        'verify': ul('11 in bronze = 9 in silver + 1 rejected + 1 repeat.', 'File 3 rebuilds days 2 and 3.', 'The repair changes two figures: day 2 S2 and day 4 S1.', 'Reports straight from bronze say 75.50 and 67.50, and silver says 62.50.'),
        'extend': ul('Store which version of the rule wrote each silver row.', 'Add an erase function that removes one sale from all layers, and test it.'),
    },
    'scenarios': [
        {'id': 'sc-no-raw', 'title': 'Two years that could not be calculated again', 'industry': 'Retail', 'kind': 'Missing bronze', 'context': 'To save storage, a team loaded files directly into clean tables.', 'architecture': 'Files to warehouse, with no raw copy.', 'volume': 'Illustrative.', 'problem': 'A rounding error was found in the cleaning step, two years after it had been introduced.', 'symptoms': ul('Small differences to the ledger every month.'),
         'impact': 'The past could not be corrected, only explained.', 'investigation': ol('Looked for the original files: deleted after 30 days.', 'Asked the source: only 90 days kept.'), 'root_cause': 'The only copy had already passed through the wrong rule.', 'mitigation': 'Corrected the last 90 days.', 'solution': 'Raw rows are kept, compressed, with file and line. Clean tables may be deleted and built again at any time.',
         'steps': ol('Keep the raw input.', 'Version the rule.', 'Test: rebuild equals fresh.', 'Agree how long raw data is kept.'), 'code': tested('Bronze first, rules later', 'medallion_layers/layers.py'), 'alternatives': ul('A source that promises to deliver any past day again, in writing.'), 'tradeoffs': 'Storage, and a duty to protect and erase raw personal data.', 'validation': 'Delete silver and gold in a test area and build them again.',
         'monitoring': 'Days for which raw data is missing.', 'interview': '"We had saved a little storage and lost the past."'},
        {'id': 'sc-late-yesterday', 'title': 'The job that only knew yesterday', 'industry': 'Logistics', 'kind': 'Late data', 'context': 'A nightly job rebuilt the gold table for the previous day.', 'architecture': 'Bronze, silver and gold on a lakehouse.', 'volume': 'Illustrative.', 'problem': 'Monthly totals were always slightly lower in gold than in silver.', 'symptoms': ul('Larger differences after weekends.'), 'impact': 'Invoices missed some deliveries.',
         'investigation': ol('Compared silver and gold by day.', 'Looked at the arrival date of the missing rows: one to five days late.'), 'root_cause': 'Gold was rebuilt by the date of the run and not by the dates of the changed rows.', 'mitigation': 'Rebuilt the last 30 days.', 'solution': 'The silver step reports which days it has changed, and gold rebuilds those.', 'steps': ol('Collect changed days.', 'Rebuild only these.', 'Compare totals by day.', 'Alert on differences.'),
         'code': snippet('Which days differ between silver and gold?', '''SELECT s.day, s.pence AS silver, coalesce(g.pence, 0) AS gold
FROM (SELECT day, sum(pence) AS pence FROM silver GROUP BY day) s
LEFT JOIN (SELECT day, sum(pence) AS pence FROM gold GROUP BY day) g USING (day)
WHERE s.pence <> coalesce(g.pence, 0)
ORDER BY s.day;'''),
         'alternatives': ul('Always rebuild a fixed window of days.'), 'tradeoffs': 'Old figures may change. Users must know this, and monthly reports may need a closing date.', 'validation': 'Send a row that is ten days late.', 'monitoring': 'Days with a difference, and the age of the latest arrivals.', 'interview': '"The job knew when it ran. It did not know what had changed."'},
        {'id': 'sc-five-layers', 'title': 'Seven copies of one table', 'industry': 'Telecoms', 'kind': 'Too many layers', 'context': 'A guideline required landing, raw, bronze, silver, gold, platinum and serving.', 'architecture': 'Lakehouse with 900 tables.', 'volume': 'Illustrative.', 'problem': 'A new column took five weeks to reach a report.', 'symptoms': ul('Three layers were exact copies.', 'Nobody could say what platinum was for.'), 'impact': 'Cost, delay, and teams that went round the platform.',
         'investigation': ol('Asked for the promise of each layer.', 'Found the same one for three of them.'), 'root_cause': 'Layers had been added as names and not as promises.', 'mitigation': 'Turned two copies into views.', 'solution': 'Three layers with written promises. Others are allowed if they have a promise of their own.', 'steps': ol('Write the promise per layer.', 'Merge equal ones.', 'Use views where no calculation is saved.', 'Measure the time for a new column.'),
         'code': snippet('A layer card', '''Layer        silver
Promise      one row per sale, typed, refunds negative, repeats removed
Proof        bronze = silver + rejected + repeats, checked in each run
Readers      analysts, data science
Not for      figures per shop and day (gold), original text (bronze)''', 'text'),
         'alternatives': ul('One more silver step for a domain with many sources.'), 'tradeoffs': 'Fewer layers put more logic in each.', 'validation': 'Remove a layer in a test. Does any promise break?', 'monitoring': 'Days from source to report for a new column.', 'interview': '"I asked what each layer promises. Three gave the same answer."'},
    ],
    'questions': [
        Q(1, 'E', 'layers', 'Conceptual', 'What are bronze, silver and gold for? One sentence each.', 'Promises.', 'Bronze keeps everything as received. Silver holds each real thing once, clean and with one meaning. Gold answers a business question.', 'Each makes a promise that the others do not.', 'Other names are fine.', 'Describing them only as folders.', 'Memory, agreement, answer.'),
        Q(2, 'E', 'rule', 'Multiple choice', 'In which layer do you decide that refunds are negative?', 'One shared meaning.', 'Silver.', 'All gold tables then use the same rule.', 'None needed.', 'Deciding it in each report.', 'Shared meaning belongs in silver.', '#concepts',
          options=['Landing', 'Bronze', 'Silver', 'Each dashboard'], answer=2),
        Q(3, 'E', 'bronze', 'Conceptual', 'Why should bronze contain no business rules?', 'Rules can be wrong.', 'Because a wrong rule would destroy the only original. Without rules, everything after bronze can be calculated again.', 'Technical additions such as file name and load time are fine.', 'None needed.', 'Filtering "useless" rows on the way in.', 'Keep the original safe from your own errors.'),
        Q(4, 'E', 'reject', 'Conceptual', 'What should you store about a rejected row?', 'An address and a reason.', 'Its origin (file and line), the reason and the raw content, or a pointer to it in bronze.', 'The source can then repair the right line.', 'Count by reason.', 'Only writing a log message.', 'Where, what, why.', '#lab'),
        Q(5, 'I', 'late', 'Debugging', 'Silver and gold differ for older days, and never for yesterday. What is the likely cause?', 'What does gold rebuild?', 'Gold is rebuilt only for the day of the run. Late rows change older days in silver, and gold never hears about them. Pass on the list of changed days.', 'The date of arrival is not the date of the event.', 'Rebuild the last N days.', 'Reloading '
          'everything once, and calling it solved.', 'Rebuild what changed, not yesterday.', '#scenarios'),
        Q(6, 'I', 'sql', 'SQL', 'bronze(file, line, id) and silver(id) hold sales. List ids that were received more than once, with the number of times.', 'Group in bronze.', 'SELECT id, count(*) AS times\nFROM bronze\nGROUP BY id\nHAVING count(*) > 1\nORDER BY id;', 'Repeats are normal at this layer, and should be counted.', 'A window function that numbers the copies.', 'Removing them in bronze.', 'Bronze '
          'keeps repeats, silver removes them.', '#lab', output='For the lab data: id 5, 2 times.'),
        Q(7, 'I', 'coding', 'Coding', 'Write a check that returns the number of rows lost between bronze and silver.', 'Everything has a place.', 'def lost(bronze, silver, rejected, repeats):\n    return bronze - silver - rejected - repeats', 'Zero means that each row is explained. Anything else should stop the run.', 'Compare sums of amounts too.', 'Comparing bronze with silver only, and accepting the difference.', 'Each row '
          'is loaded, rejected or repeated.', '#lab', output='lost(11, 9, 1, 1) returns 0.'),
        Q(8, 'I', 'direct', 'Scenario', 'An analyst wants to read bronze "because silver is a day late". What do you offer?', 'Solve the delay, not the symptom.', 'Find out which freshness they need, and run silver more often. If it is urgent, offer a temporary view on bronze with the silver rules. Do not give general access: bronze has repeats, errors and full personal data.', 'Two rules '
          'make two truths.', 'A small, fast silver table for the data they need.', 'Granting access to keep the peace.', 'Make silver faster, do not go round it.', '#concepts'),
        Q(9, 'A', 'rebuild', 'Scenario', 'A rule in silver was wrong for 14 months. Describe the repair.', 'Safely and visibly.', 'Correct the rule with a test. Rebuild silver from bronze into a new table, compare totals by month with the old one, explain the differences, agree with the users on what is restated, switch, and rebuild the affected gold days. Keep the old version until the '
          'change has been accepted.', 'Past figures may already have been used for decisions.', 'A correction entry in the current month, if past reports may not change.', 'Overwriting quietly.', 'New version, compare, explain, switch.', '#lab'),
        Q(10, 'A', 'skip', 'Technology selection', 'When would you leave out a layer?', 'Does its promise add anything?', 'Without landing, if data arrives as a stream. Without bronze, if the source keeps its full history and delivers it again reliably. Without a stored gold table, if a view over silver is fast enough.', 'A copy without its own promise is only cost.', 'Keep the layer '
          'as a view.', 'Leaving out bronze merely to save storage.', 'Leave out copies, not promises.', '#decision'),
        Q(11, 'A', 'erase', 'Architecture design', 'A customer asks to be erased. Bronze is append-only, with seven years of files. How do you prepare for this?', 'Find and remove.', 'Keep an index from person to file, or store personal fields encrypted with one key per person and destroy that key. Delete from silver and gold as usual, rebuild what depends on it, clean old '
          'table versions, and record that it was done.', 'Append-only is a habit and not a legal exemption.', 'Separate personal fields into a small table that can be changed.', 'Claiming that bronze cannot be changed.', 'Plan erasure before the first file.', '#concepts'),
        Q(12, 'A', 'schema', 'Scenario', 'A source adds a column without notice. What should happen in each layer?', 'Keep, notice, decide.', 'Bronze keeps it, for it stores the raw row. The load reports an unknown column. Silver ignores it until somebody decides on its meaning. Gold does not change. Nothing fails, and nothing is lost.', 'Later the column can be filled for the past from '
          'bronze.', 'Stop the load, for sources with a strict contract.', 'Passing it through to gold automatically.', 'Bronze keeps, silver decides.', '#lab'),
        Q(13, 'X', 'two-silver', 'Architecture design', 'Eight countries deliver sales in different forms. How do you build silver?', 'Two steps.', 'First clean each source by itself: types, repeats, local codes. Then map all to one shared sales table with agreed keys, currency and status, and keep the country. Errors are then found where they belong, and a new country changes only its own first '
          'step.', 'Cleaning and combining are different jobs with different owners.', 'One step with a mapping table per country, if the differences are small.', 'One large query with a CASE per country.', 'Clean alone, then combine.', '#concepts'),
        Q(14, 'X', 'mesh', 'Open-ended', 'A manager says: "We have bronze, silver and gold, so we have a data architecture." What is missing?', 'Layers answer one question.', 'Who owns each data set and its meaning, how domains share data, which quality is promised, who may see what, how fresh it is and what it costs. Medallion describes the path of data and not responsibility for it.', 'Many '
          'problems with data are problems of ownership.', 'Add owners and promises to each gold table as a first step.', 'Adding a fourth layer.', 'Layers are the path, not the responsibility.', '#concepts'),
        Q(15, 'X', 'stream', 'Open-ended', 'Does the medallion idea still make sense when all data arrives as a stream?', 'Promises, not schedules.', 'Yes. Bronze is the stored stream with its position, silver is the cleaned stream without repeats, and gold is a table that is updated all the time. The promises are the same. The changed days become changed keys or windows, and the log may play the '
          'part of bronze if it keeps enough history.', 'The layers are independent of how often they run.', 'A long-lived log as bronze, with a copy in cheap storage.', 'Believing that streaming needs no raw copy.', 'Same promises, shorter steps.', '#concepts'),
    ],
    'mistakes': [
        M('Cleaning on the way into bronze', 'It saves a step.', 'Errors that cannot be repaired.', 'Store as received, clean afterwards.', 'Removing data that you are not allowed to keep.'),
        M('Reports on bronze', 'It is the freshest layer.', 'Two totals for one question.', 'Make silver faster.', 'Technical checks by its owners.'),
        M('Gold for yesterday only', 'Most rows arrive on time.', 'Older days differ from silver.', 'Rebuild the days that changed.', 'Sources that can never be late.'),
        M('Layers without a promise', 'The guideline asks for them.', 'Exact copies.', 'One written promise for each.', 'None.')],
    'decision': {'intro': 'Which layer should do it?', 'rows': [
        ('Keep the original text', 'Bronze', 'It can be calculated again.'),
        ('Types, repeats, wrong values', 'Silver', 'Once for everybody.'),
        ('A shared business rule', 'Silver', 'One meaning in all reports.'),
        ('Totals for one report', 'Gold', 'Built for the question.'),
        ('Access rights and names for users', 'Serving', 'Changes without moving data.')]},
    'assessment': {
        'quiz': [
            Z('Promise', 'Which promise belongs to bronze?', ['Nothing that arrived is lost', 'Each sale is there once', 'Totals are ready to read', 'Refunds are negative'], 'It is the memory.'),
            Z('Repair', 'Why could day 2 not be repaired from the source on day 4?', ['One of its files had been deleted', 'The rule was unknown', 'Day 2 had no rows', 'Silver was locked'], 'File 2 was gone, and file 3 held only the late row.'),
            Z('Late', 'Which days did file 3 change?', ['Days 2 and 3', 'Day 3 only', 'Day 2 only', 'All days'], 'It carried a late sale of day 2.'),
            Z('Counts', '11 rows in bronze, 9 in silver. What explains the difference?', ['One rejected and one repeated', 'Two rejected', 'Two late rows', 'Two refunds'], 'Each row has an explanation.'),
            Z('Truth', 'Why did two teams get 75.50 and 67.50 from the same data?', ['Each applied its own rule to bronze', 'One used old files', 'Rounding', 'One table was broken'], 'Without silver there is no shared rule.'),
            Z('Layers', 'When is an extra layer justified?', ['When it makes a promise no other layer makes', 'When the guideline has a name for it', 'Always', 'When storage is cheap'], 'A promise, not a name.')],
        'assignment': '<p>Take any source with at least three deliveries, one of them with a repeated and a late row. Build bronze, silver and gold, with a written promise and a check for each. Introduce a wrong rule, correct it from bronze, and show which figures changed. Finally, argue for or against each '
                      'layer.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: promises with checks 3, late row reaches its day 2, repair with a list of changes 3, argued layers 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Bronze: memory.', 'Silver: agreement.', 'Gold: answer.', 'Rebuild what changed.', 'A layer is a promise.'],
        'terms': [('Landing', 'Where files arrive.'), ('Bronze', 'As received, with origin.'), ('Silver', 'Once, typed, one meaning.'), ('Gold', 'Made for a question.'), ('Changed days', 'What gold must rebuild.')],
        'configs': [('Bronze key', 'file and line, or topic position', 'Safe to load twice'), ('Row check', 'bronze = silver + rejected + repeats', 'After each run'), ('Raw retention', 'longer than the source', 'Within the limits of privacy')],
        'practices': ['Test that rebuild equals fresh.', 'Store the reason for each rejected row.', 'Use a view where a copy saves nothing.'],
        'talking': ['We had saved a little storage and lost the past.', 'The job knew when it ran, not what had changed.', 'Three layers gave the same answer.']},
    'references': [
        {'title': 'What is the medallion lakehouse architecture? (Databricks)', 'url': 'https://docs.databricks.com/aws/en/lakehouse/medallion', 'version': 'current', 'note': 'The pattern described by the company that made the name popular.'},
        {'title': 'Medallion architecture on Azure Databricks (Microsoft Learn)', 'url': 'https://learn.microsoft.com/en-us/azure/databricks/lakehouse/medallion', 'version': 'current', 'note': 'The same pattern with examples for each layer.'},
        {'title': 'SQLite documentation: UPSERT', 'url': 'https://www.sqlite.org/lang_upsert.html', 'version': 'current', 'note': 'Loading the same row twice without harm.'}],
}
