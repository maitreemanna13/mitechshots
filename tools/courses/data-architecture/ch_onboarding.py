"""Chapter: dynamic onboarding of files, databases, APIs and Kafka (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/onboarding. Calder Mutual is fictional.
The API and the topic are simulated in memory; real connectors are described but not executed.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'source-onboarding',
    'title': 'Dynamic Onboarding: Files, Databases, APIs and Kafka',
    'description': 'Onboard four kinds of source from metadata rows through one interface, profile samples to propose columns, page '
                   'through an API and keep topic offsets.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library only). The API and the topic are simulated; Kafka and HTTP behaviour as documented.',
    'lab_minutes': 50,
    'prerequisites': ['Designing the metadata repository (this module). Kafka offsets (Module 3) helps.'],
    'objectives': [
        'Put different kinds of source behind one small reader interface.',
        'Choose a reader from metadata, and refuse kinds without one.',
        'Profile a sample to propose column types and keys, and know the limits of a sample.',
        'Page through an API and handle rate limits with bounded retries.',
        'Keep per-source state, such as topic offsets, and save it only after loading.',
    ],
    'why': '<p>Calder Mutual\'s sources are of every kind: broker files dropped each night, the policy administration database, a claims portal with a paging API, and payment events on Kafka. Onboarding one used to mean a new project. The goal is that a source owner fills in a metadata row, the framework proposes what it found, a person confirms it, and loading starts the same day.</p>'
           '<p>In the lab one onboarding function handles all four kinds. It proposes column types from a sample, flags a commission column where one value in five is "n/a", reads ten claims over three pages despite one "too many requests" answer, reads only three new payments on the second run, and refuses an SFTP XML source for which no reader exists. Each of these is a decision you must make for real sources too.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Integration Engineer'],
    'outcomes': ['A reader interface that new kinds can join.', 'Onboarding that proposes and a person who confirms.', 'Safe handling of paging, rate limits and offsets.'],
    'concepts': {
        'simple': ul(
            '<strong>Onboarding</strong>: adding a new source to the framework so that it loads regularly.',
            '<strong>Reader (connector)</strong>: code that knows how to read one kind of source: files, database tables, APIs, topics.',
            '<strong>Profiling</strong>: looking at a sample to describe its columns: types, empty values, unique values.',
            '<strong>Pagination</strong>: an API returns results in pages, with a token or link to the next page.',
            '<strong>Offset</strong>: the position of a message in a topic partition; a reader saves how far it has read.'),
        'intermediate': '''
<p><strong>One interface for all kinds.</strong> Every reader in the lab offers the same method: read(state) returns rows and a new state. A file reader ignores state; a topic reader uses it for offsets; an API reader records retries. The onboarding function does not know which kind it is calling. Adding a new kind means writing and testing one reader and registering its name, not changing the framework.</p>
<p><strong>Refuse what you cannot read.</strong> A metadata row with kind "sftp_xml" is refused with the list of known kinds. Failing early with a clear message is better than a generic error at two in the morning.</p>
<p><strong>Profiles are proposals.</strong> The profiler suggests text for commission because one value is "n/a", and notes that 80% look like integers. A person must decide: is "n/a" a missing value, or a real code? It also reports which columns are unique in the sample. In five broker rows even name and commission are unique, which says little. Keys need knowledge of the source, not only a sample.</p>''',
        'advanced': '''
<p><strong>APIs: pages and limits.</strong> The claims API returns four rows per page and a token for the next. On the second page it answers 429, too many requests, once. The reader retries and reads all ten claims in four calls. A real reader waits before retrying, preferably as long as the API asks (many send a Retry-After header), uses a maximum number of retries, and fails clearly when exceeded. It should also save the last token or timestamp, so that a failure on page 90 does not restart at page 1.</p>
<p><strong>Topics: offsets are state.</strong> The topic reader starts from the saved offset of each partition. On the second run, three new payments arrive, and only those are read. Their order across partitions (Y6, Y5, Y7) is not the order in which they were sent: Kafka keeps order within a partition, not across partitions. Save new offsets only after the rows are safely loaded; saving first loses data if the load fails.</p>
<p><strong>Databases and files.</strong> For tables, read with a filter where possible (the next chapter covers watermarks), use a read replica for large extracts, and agree a time window with the owner. For files, decide what marks a file as complete (a marker file, a size that stops changing, a manifest), and keep a list of files already loaded.</p>''',
        'architect': '''
<p><strong>Self-service with guard rails.</strong> Let source owners propose onboarding through a template that becomes a metadata row. The framework validates it, profiles a sample, and opens a review with the proposal. A data engineer or steward confirms types, keys and personal data. Measure the time from request to first load.</p>
<p><strong>Use existing connectors where they fit.</strong> Spark, Kafka Connect, cloud copy services and ingestion tools offer many tested readers. The framework can call them through the same interface and keep only the metadata and state. Write your own reader only where none fits.</p>
<p><strong>Separate access from configuration.</strong> Onboarding a source also means network access, credentials in a vault, and agreement from the owner on volume and timing. Make these steps part of the onboarding checklist, because they usually take longer than the code.</p>
<p><strong>Plan for source behaviour.</strong> Ask each owner: how is a complete delivery marked? What happens on late or repeated deliveries? Are there rate limits or windows? How are deletions shown? Write the answers into metadata, because the reader will need them.</p>''',
    },
    'diagrams': [
        {'id': 'readers', 'title': 'One onboarding path, four readers',
         'caption': 'From the lab: the onboarding function chooses a reader by kind, profiles the sample and keeps state.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="ob-t ob-d" class="dg">
<title id="ob-t">Onboarding through a reader registry</title>
<desc id="ob-d">A metadata row names a kind. The onboarding function looks up the reader: file, database, api or topic. The reader returns rows and new state. Rows go to profiling, which proposes types and keys for a person to confirm. State such as offsets is saved after loading. An unknown kind is refused.</desc>
<g class="dg-box"><rect x="10" y="85" width="130" height="50" rx="4"/><rect x="330" y="10" width="140" height="36" rx="4"/><rect x="330" y="56" width="140" height="36" rx="4"/><rect x="330" y="102" width="140" height="36" rx="4"/><rect x="330" y="148" width="140" height="36" rx="4"/><rect x="500" y="40" width="130" height="56" rx="4"/><rect x="500" y="120" width="130" height="56" rx="4"/></g><rect class="dg-acc" x="170" y="80" width="130" height="60" rx="4"/><rect class="dg-warn" x="170" y="170" width="145" height="40" rx="4"/>
<g class="dg-txt"><text x="22" y="108">metadata row</text><text x="182" y="104">onboard()</text><text x="342" y="33">file</text><text x="342" y="79">database</text><text x="342" y="125">api</text><text x="342" y="171">topic</text><text x="512" y="62">profile</text><text x="512" y="142">state</text><text x="182" y="195">unknown: refused</text></g>
<g class="dg-mut"><text x="22" y="124">name, kind</text><text x="182" y="124">reader by kind</text><text x="512" y="82">propose, confirm</text><text x="512" y="162">saved after load</text></g>
<g class="dg-line"><line x1="140" y1="110" x2="170" y2="110"/><line x1="300" y1="100" x2="330" y2="28"/><line x1="300" y1="105" x2="330" y2="74"/><line x1="300" y1="115" x2="330" y2="120"/><line x1="300" y1="125" x2="330" y2="166"/><line x1="470" y1="74" x2="500" y2="68"/><line x1="470" y1="166" x2="500" y2="148"/><line x1="235" y1="140" x2="235" y2="170" stroke-dasharray="4 4"/></g></svg>'''},
        {'id': 'api-topic', 'title': 'Paging, retries and offsets',
         'caption': 'From the lab: ten claims in four calls with one retry; three new payments on the second topic run.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="at-t at-d" class="dg">
<title id="at-t">API paging and topic offsets</title>
<desc id="at-d">API: page 1 returns 4 rows, page 2 first answers 429 and then 4 rows, page 3 returns 2 rows; four calls in total. Topic: partitions 0 and 1 start at offsets 3 and 2 after the first run; three new messages move them to 4 and 4.</desc>
<rect class="dg-acc" x="10" y="15" width="300" height="170" rx="4"/><rect class="dg-acc" x="330" y="15" width="300" height="170" rx="4"/>
<g class="dg-txt"><text x="22" y="40">claims API</text><text x="342" y="40">payments topic</text></g>
<g class="dg-mut"><text x="22" y="68">call 1: page 1, 4 rows</text><text x="22" y="92">call 2: page 2, 429 too many</text><text x="22" y="116">call 3: page 2, 4 rows</text><text x="22" y="140">call 4: page 3, 2 rows</text><text x="22" y="166">10 rows, 1 retry</text><text x="342" y="68">first run: 5 messages</text><text x="342" y="92">offsets 0: 3, 1: 2</text><text x="342" y="116">3 new messages arrive</text><text x="342" y="140">second run reads Y6, Y5, Y7</text><text x="342" y="166">offsets 0: 4, 1: 4</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Onboard a file, a table, a paging API and a topic through one function, and review what the profiler proposes.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The API and the topic are simulated in memory so that the lab runs offline.</p>',
        'steps': [
            '<strong>Read</strong> <code>connectors.py</code>. What do all four readers have in common?',
            '<strong>Run</strong> <code>python onboard_lab.py</code>. Which proposed column needs a person\'s decision, and why?',
            '<strong>Part 1</strong>: why are so many columns "unique in the sample"? How would you choose the real key?',
            '<strong>Part 3</strong>: make the API refuse four times. What happens, and is that the right behaviour?',
            '<strong>Part 4</strong>: why are the new payments not in the order they were sent? When does that matter?',
            '<strong>Write a reader</strong> for JSON lines and register it. Which other code did you have to change?',
        ],
        'code': [
            tested('connectors.py: four readers and two simulated sources', 'onboarding/connectors.py'),
            tested('onboard.py: registry lookup, profiling and onboarding', 'onboarding/onboard.py'),
            tested('onboard_lab.py', 'onboarding/onboard_lab.py', 'onboarding/onboard_lab'),
            tested('test_onboard.py', 'onboarding/test_onboard.py'),
        ],
        'verify': ul('Four sources load: 5, 3, 10 and 5 rows.', 'commission is proposed as text, with 80% integer-looking values noted.', 'The API needs 4 calls and 1 retry for 10 rows.', 'The second topic run reads 3 messages and moves offsets to 4 and 4.', 'sftp_xml is refused with the list of known kinds.'),
        'extend': ul('Save the API next-page token after each page, and resume from it after a simulated failure.', 'Add a file reader that loads a file only when a matching marker file exists.'),
    },
    'scenarios': [
        {'id': 'sc-na', 'title': '"n/a" that became a zero', 'industry': 'Insurance', 'kind': 'Profiling', 'context': 'A broker file was onboarded with types guessed automatically.', 'architecture': 'Profiling decided types without review.', 'volume': 'Illustrative.',
         'problem': 'Commission totals were too low for some brokers.', 'symptoms': ul('"n/a" values had been converted to 0.'), 'impact': 'Commission statements were wrong.',
         'investigation': ol('Compared source values with loaded values.', 'Found the conversion rule for non-numeric values.'), 'root_cause': 'An automatic guess was applied without a person deciding what "n/a" meant.', 'mitigation': 'Reloaded with "n/a" as missing.',
         'solution': 'Profiling only proposes. Columns with mixed values are flagged, and a steward decides the type and the meaning of special values before the first load.',
         'steps': ol('Profile a sample.', 'Flag mixed columns.', 'Ask the owner what special values mean.', 'Record the decision in metadata.'), 'code': tested('Profiling with notes', 'onboarding/onboard.py'),
         'alternatives': ul('Load all columns as text in bronze, and type them in silver.'), 'tradeoffs': 'Onboarding waits for a person.', 'validation': 'Special values preserved as agreed.', 'monitoring': 'New non-numeric values in numeric columns.',
         'interview': '"The profiler guessed. Nobody decided."'},
        {'id': 'sc-page-90', 'title': 'Failing on page 90', 'industry': 'Insurance', 'kind': 'API', 'context': 'A claims API returned 100 pages each night.', 'architecture': 'Reader without saved progress, retries without limit.', 'volume': 'Illustrative.',
         'problem': 'On busy nights the job ran for hours and sometimes never finished.', 'symptoms': ul('Rate limit answers late in the run.', 'Each failure restarted from page 1.'), 'impact': 'Claims arrived a day late.',
         'investigation': ol('Read the reader logs: retries without waiting, restarts from the start.'), 'root_cause': 'No backoff, no maximum, no saved position.', 'mitigation': 'Ran the job earlier in the evening.',
         'solution': 'The reader waits as the API asks, stops after a set number of retries, and saves the next-page token after each page so that a rerun continues.',
         'steps': ol('Respect Retry-After.', 'Limit retries.', 'Save the token after each page.', 'Resume from it.'), 'code': snippet('Retry with waiting and a limit', '''import time

def get_with_retry(api, token, max_retries=5):
    for attempt in range(max_retries + 1):
        status, page, nxt, wait = api.get(token)
        if status != 429:
            return page, nxt
        time.sleep(wait or 2 ** attempt)
    raise RuntimeError('rate limited too often')''', 'python'),
         'alternatives': ul('Ask the provider for a bulk export.'), 'tradeoffs': 'Waiting makes runs longer on busy nights.', 'validation': 'A failure on page 90 resumes at page 90.', 'monitoring': 'Retries per run.',
         'interview': '"Every failure cost us 89 pages."'},
        {'id': 'sc-offsets-first', 'title': 'Offsets saved too early', 'industry': 'Banking', 'kind': 'Topic', 'context': 'A payment reader saved offsets as soon as it had read messages.', 'architecture': 'Read, save offsets, then write to the lake.', 'volume': 'Illustrative.',
         'problem': 'Payments were missing after a storage outage.', 'symptoms': ul('Offsets had moved on.', 'The write had failed.'), 'impact': 'Reconciliation found gaps.',
         'investigation': ol('Compared offsets with loaded payment ids.'), 'root_cause': 'State was saved before the data was safe.', 'mitigation': 'Reset offsets to before the outage and reloaded with deduplication.',
         'solution': 'Offsets are saved only after the write succeeds, and loads are idempotent by payment id so that a reread does no harm.',
         'steps': ol('Write first.', 'Save state after.', 'Make loads idempotent.', 'Reconcile counts.'), 'code': tested('Topic reader returning new offsets as state', 'onboarding/connectors.py'),
         'alternatives': ul('Transactional writes that store offsets with the data.'), 'tradeoffs': 'Rereads after failures.', 'validation': 'Fail the write and check no gap.', 'monitoring': 'Committed offset versus loaded maximum.',
         'interview': '"We remembered reading it. We forgot to keep it."'},
    ],
    'questions': [
        Q(1, 'E', 'reader', 'Conceptual', 'Why put every kind of source behind the same reader interface?', 'Swap without change.', 'The onboarding and loading code can treat all sources alike, and a new kind needs only a new reader, tested on its own, not changes across the framework.', 'Differences are isolated in readers.', 'None needed.', 'A loader full of if-branches per kind.', 'Same interface, different readers.'),
        Q(2, 'E', 'profile', 'Multiple choice', 'A sample of five rows shows every column as unique. What does that tell you about keys?', 'Small samples.', 'Very little; keys must be confirmed with the source owner.', 'Uniqueness in a small sample is common by chance.', 'None needed.', 'Choosing a key from a sample.', 'A sample proposes, the owner confirms.', '#lab',
          options=['All columns are keys', 'Very little; keys must be confirmed with the source owner', 'The first column is the key', 'There are duplicates'], answer=1),
        Q(3, 'E', '429', 'Conceptual', 'What does an HTTP 429 answer mean, and how should a reader respond?', 'Too many.', 'Too many requests: the API asks the client to slow down. Wait (as long as Retry-After says, if given), retry a limited number of times, then fail clearly.', 'Retrying at once makes it worse.', 'Lower the request rate in advance.', 'Retrying immediately and forever.', 'Wait, retry a few times, then stop.', '#lab'),
        Q(4, 'E', 'offset', 'Conceptual', 'What is a topic offset, and when should a reader save it?', 'Position.', 'The position of a message in a partition. Save it after the rows read up to it are safely loaded, so a failed load is read again.', 'Saving early loses data on failures.', 'Store offsets with the data in one transaction.', 'Saving offsets right after reading.', 'Save progress after the data is safe.', '#lab'),
        Q(5, 'I', 'unknown', 'Scenario', 'A source owner submits kind "sftp_xml" and the framework has no such reader. What should happen?', 'Fail early.', 'Refuse the metadata row at validation with a clear message listing known kinds, and open a request for a new reader if the need is real. Do not let it fail at run time.', 'Clear early errors save night calls.', 'Convert XML to a supported format at the source.', 'A generic error during the night run.', 'Refuse with a reason.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'staged(commission TEXT). Show how many values are numeric, how many are empty, and which non-numeric values occur.', 'Classify with CASE.', "SELECT CASE WHEN commission GLOB '[0-9]*' AND commission NOT GLOB '*[^0-9]*' THEN 'numeric'\n            WHEN commission IS NULL OR commission = '' THEN 'empty'\n            ELSE commission END AS kind,\n       count(*) AS n\nFROM staged\nGROUP BY kind\nORDER BY n DESC;", 'Shows what special values exist before typing.', 'Use try_cast where the database offers it.', 'Casting directly and losing special values.', 'Look before you cast.', '#lab',
          output="For the broker file: ('numeric', 4), ('n/a', 1)."),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that reads all pages from api.get(token) -> (status, rows, next_token), retrying 429 answers at most max_retries times in total.', 'Loop with a counter.', "def read_all(api, max_retries=3):\n    rows, token, retries = [], None, 0\n    while True:\n        status, page, nxt = api.get(token)\n        if status == 429:\n            retries += 1\n            if retries > max_retries:\n                raise RuntimeError('rate limited too often')\n            continue\n        rows += page\n        if nxt is None:\n            return rows\n        token = nxt", 'Bounded retries stop endless loops.', 'Add waiting with backoff.', 'Unbounded retries.', 'Page, retry a little, stop.', '#lab',
          output='With the lab API (10 rows, one 429): 10 rows after 4 calls.'),
        Q(8, 'I', 'order', 'Debugging', 'Payments read from a topic are not in the order they were sent. Is that a bug?', 'Partitions.', 'Not necessarily. Kafka keeps order within a partition, not across partitions. If order matters per account, key messages by account so that each account\'s messages share a partition, and sort by event time where needed.', 'Order is per partition.', 'A single partition, at the cost of throughput.', 'Assuming global order.', 'Order within a key, not across the topic.', '#lab'),
        Q(9, 'A', 'files', 'Architecture design', 'How should a file reader know that a file is complete and not loaded before?', 'Markers and lists.', 'Agree a completion signal with the source: a marker file, a manifest with expected files and sizes, or a rename after writing. Keep a list of loaded files with size and checksum, and skip or flag files already loaded or changed.', 'Partial and repeated files are common.', 'Event notifications from object storage with deduplication.', 'Loading any file that appears.', 'Agree "complete", remember "loaded".', '#concepts'),
        Q(10, 'A', 'self-service', 'Architecture design', 'Design a self-service onboarding flow for 100 source owners.', 'Propose, validate, confirm.', 'The owner fills a template; the framework validates it, checks access, profiles a sample and proposes columns, keys and personal data; a steward reviews and confirms; the row is promoted to production and the first load runs. Measure time from request to first load.', 'Owners know the source; stewards know the rules.', 'Embedded engineers for complex sources.', 'Tickets to a central team for every field.', 'Owners propose, the framework checks, stewards confirm.', '#concepts'),
        Q(11, 'A', 'existing', 'Technology selection', 'Would you write your own readers or use existing connectors?', 'Tested by many.', 'Use existing, maintained connectors (Spark sources, Kafka Connect, cloud copy services) where they cover the source, calling them through the framework\'s interface and keeping metadata and state yourself. Write your own only where none fits, with tests.', 'Connectors are hard to get right.', 'Wrap third-party tools behind the same interface.', 'Writing readers for well-known databases.', 'Reuse readers, own the metadata.', '#concepts'),
        Q(12, 'A', 'checklist', 'Scenario', 'Onboarding code takes a day, but sources still take six weeks. Where does the time go, and what do you do?', 'Access and agreement.', 'Usually network access, credentials, owner agreement on volume and timing, and decisions about types and personal data. Make these explicit steps in the onboarding checklist with owners and target times, and start them in parallel.', 'Code is rarely the slow part.', 'Pre-approved patterns for common source kinds.', 'Optimising the code further.', 'Track every step, not only the code.', '#concepts'),
        Q(13, 'X', 'bronze-text', 'Architecture design', 'Some teams load every column as text into bronze and decide types later. Is that wise with automated onboarding?', 'Defer decisions.', 'Often yes: bronze keeps exactly what arrived, nothing is lost by a wrong guess, and typing happens in silver with tested rules. The profile still informs silver typing. The cost is more work in silver and larger storage.', 'Keeps raw data faithful.', 'Type in bronze only for well-known database sources.', 'Converting during ingestion with guessed types.', 'Keep raw, type with rules.', '#concepts'),
        Q(14, 'X', 'state', 'Architecture design', 'Where should per-source state (offsets, tokens, watermarks, loaded files) live?', 'Durable and transactional.', 'In the metadata repository or with the target data, written in the same step as the load where possible, and never only in memory or local disk. Keep history so that a run can be repeated from a past state.', 'State decides what is read next.', 'Checkpoint stores of the engine (for example streaming checkpoints).', 'Keeping state in the reader process.', 'State is data; store it safely.', '#concepts'),
        Q(15, 'X', 'deletes', 'Open-ended', 'Which questions do you ask a source owner during onboarding, beyond the schema?', 'Behaviour.', 'How a complete delivery is marked; how late or repeated deliveries happen; how deletions and corrections are shown; rate limits and allowed windows; expected volume and growth; who to call; which columns are personal. Record the answers in metadata.', 'Behaviour causes more incidents than schema.', 'A standard questionnaire.', 'Asking only for column names.', 'Ask how the source behaves.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting the profiler', 'It saves time.', 'Wrong types and lost special values.', 'Proposals confirmed by a person.', 'Load as text in bronze.'),
        M('Unbounded retries', 'Eventually it works.', 'Endless runs.', 'Wait, limit, fail clearly.', 'None.'),
        M('Saving state before loading', 'It feels like progress.', 'Gaps after failures.', 'Save after the write.', 'Transactional stores.'),
        M('A branch per kind in the loader', 'It is quick.', 'A loader that only grows.', 'One reader per kind behind one interface.', 'None.')],
    'decision': {'intro': 'What to agree per kind of source.', 'rows': [
        ('File', 'Completion signal and loaded-file list', 'Partial and repeated files.'),
        ('Database', 'Read window, replica, filter column', 'Protect the source.'),
        ('API', 'Paging, rate limits, saved token', 'Resume, do not restart.'),
        ('Topic', 'Offsets saved after load, message key', 'No gaps, order per key.'),
        ('Unknown kind', 'Refuse, request a reader', 'Fail early and clearly.')]},
    'assessment': {
        'quiz': [
            Z('Interface', 'What do all readers in the lab return?', ['Rows and a new state', 'A table name', 'Only rows', 'A schema'], 'read(state) -> rows, state.'),
            Z('Profile', 'Why was commission proposed as text?', ['One value was "n/a"', 'It was empty', 'It was a key', 'It was personal'], '80% looked like integers.'),
            Z('API', 'How many calls did the API reader make for 10 rows?', ['4', '3', '10', '1'], 'Three pages plus one retry.'),
            Z('Topic', 'How many messages did the second topic run read?', ['3', '8', '5', '0'], 'Only the new ones.'),
            Z('Order', 'Why were Y6, Y5, Y7 out of sending order?', ['Order is kept only within a partition', 'A bug in the reader', 'The API was slow', 'Offsets were reset'], 'Two partitions.'),
            Z('Unknown', 'What happened to kind "sftp_xml"?', ['Refused with a list of known kinds', 'Loaded as text', 'Ignored silently', 'Read by the file reader'], 'No reader exists.')],
        'assignment': '<p>Choose three sources of different kinds that you know. Write a reader for each behind one interface (simulate where needed), onboard them from metadata rows, and profile samples. Document the decisions a person had to make. Add bounded retries to one reader and saved state to another, and show that a simulated failure resumes correctly.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: readers behind one interface 3, profiling with decisions 2, retries 2, resumable state 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Same interface, different readers.', 'Profiles propose, people confirm.', 'Wait, retry a little, stop.', 'Save state after the data is safe.', 'Order is per partition.'],
        'terms': [('Onboarding', 'Adding a source to regular loading.'), ('Reader', 'Code for one kind of source.'), ('Profiling', 'Describing a sample.'), ('Pagination', 'Results in pages with a next token.'), ('Offset', 'Position in a partition.')],
        'configs': [('Reader registry', 'kind -> reader', 'Refuse unknown kinds'), ('API retries', 'bounded, with waiting', 'Respect Retry-After'), ('Topic state', 'offsets per partition', 'Saved after load')],
        'practices': ['Ask owners how the source behaves.', 'Track every onboarding step, not only code.', 'Use maintained connectors where they fit.'],
        'talking': ['The profiler guessed. Nobody decided.', 'Every failure cost us 89 pages.', 'We remembered reading it. We forgot to keep it.']},
    'references': [
        {'title': 'RFC 6585: 429 Too Many Requests', 'url': 'https://www.rfc-editor.org/rfc/rfc6585#section-4', 'version': '2012', 'note': 'The status code and the Retry-After header.'},
        {'title': 'Apache Kafka documentation: consumer configuration', 'url': 'https://kafka.apache.org/documentation/#consumerconfigs', 'version': 'current', 'note': 'Offsets, commits and ordering guarantees.'},
        {'title': 'Structured Streaming + Kafka Integration Guide (Apache Spark)', 'url': 'https://spark.apache.org/docs/latest/structured-streaming-kafka-integration.html', 'version': 'latest', 'note': 'An existing, tested topic reader you can call from a framework.'}],
}
