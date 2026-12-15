"""Chapter: integrating batch and streaming, and data sharing architectures (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/batch_stream_share. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'batch-streaming-sharing',
    'title': 'Integrating Batch and Streaming, and Data Sharing Architectures',
    'description': 'Run one logic as batch and stream without different answers, let batch finalise what the stream wrote, and share '
                   'data with partners by copy or live share.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only). Sharing ideas as in open live-sharing protocols such as Delta Sharing.',
    'lab_minutes': 40,
    'prerequisites': ['Lambda and kappa architectures (this module). Structured Streaming basics (Module 3) helps.'],
    'objectives': [
        'Share business logic between batch and streaming code, and find calculations that cannot be split naively.',
        'Design one table that the stream fills quickly and the batch corrects, with a visible status.',
        'Compare file export, live share and API for sharing data with partners.',
        'Explain revocation, filtering, audit and freshness for each way of sharing.',
        'Choose a sharing method for internal teams, partners and the public.',
    ],
    'why': '<p>Meridale\'s stores dashboard is fed by a stream, and the finance report by a nightly batch. Both show the average sale. One morning they differed by 12%, although both used the same cleaning code. The stream was averaging averages.</p>'
           '<p>Later the same week, a supplier whose contract had ended still had two years of Meridale\'s sales in files on its own server. Integration of batch and streaming, and sharing with others, are both questions of the same kind: how one set of data can serve several readers without them seeing different truths, or more than they should. The lab shows both with ten sales.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Partner Integration Lead', 'Security Architect'],
    'outcomes': ['Logic that gives the same answer in batch and stream.', 'One table with provisional and final rows.', 'A sharing method chosen by revocation, freshness and audit.'],
    'concepts': {
        'simple': ul(
            '<strong>Shared logic</strong>: one function for cleaning or business rules, called by both batch and streaming code.',
            '<strong>Combinable measure</strong>: a measure that can be built from parts, such as sums and counts. An average of averages is not one.',
            '<strong>Provisional and final</strong>: rows written quickly by the stream are marked provisional until the batch confirms or corrects them.',
            '<strong>Data sharing</strong>: giving another team or company access to data, by copy, by live share or through an API.',
            '<strong>Live share</strong>: the recipient reads data where it is stored, through a controlled interface, without receiving a copy.'),
        'intermediate': '''
<p><strong>Same code, different answer.</strong> Batch averages ten sales: 398.0. The stream processes three sales at a time and averages the averages of each group: 351.7. Both used the same cleaning function. The difference is the calculation itself. Keep running sums and counts, which can be added across groups, and divide at the end: 398.0 again, whatever the group size. The unit test checks five different sizes.</p>
<p><strong>One table, two writers.</strong> The stream writes hourly totals as they happen, marked provisional. The nightly batch reads the complete file, including a refund for a 10:00 sale, and replaces the day with final totals: 10:00 falls from 1,170 to 570. Readers use one table and see the status. This is the practical answer to lambda\'s two paths: two writers, one place, and a clear rule about which wins.</p>
<p><strong>Three ways to share.</strong> A file export sends a copy. A live share grants read access to a filtered view of current data. An API answers specific requests. They differ in who holds the data afterwards, how fresh it is, and what you can see and stop.</p>''',
        'advanced': '''
<p><strong>Copies outlive contracts.</strong> In the lab supplier S1 receives its four rows as a file and through a share. After a correction in the source, the file still shows 1,500 pence and the share shows 900. After the contract ends, the share returns nothing, while the four rows remain in the file on the supplier\'s side. The share also recorded both reads; the file records nothing after sending.</p>
<p><strong>What a live share needs.</strong> A filter per recipient (S1 sees 4 of 10 rows), access that can be revoked, a log of reads, and a stable, documented interface, ideally under a contract. Open protocols such as Delta Sharing let recipients read with their own tools, without an account in your platform. Platform-native sharing (for example between accounts of the same warehouse service) is simpler but ties both sides to the same vendor.</p>
<p><strong>Cost and limits.</strong> Live sharing moves the cost of reading to whoever pays for storage and network, which may be you. Large recipients scanning shared tables can cause egress charges. Set limits, share aggregates where detail is not needed, and agree who pays.</p>''',
        'architect': '''
<p><strong>Integrate on the storage, not on the code paths.</strong> Most modern platforms let batch and streaming write to the same table format. Keep logic in shared libraries, use combinable measures, and let one table hold provisional and final data. Then the dashboard and the finance report differ only in which status they accept.</p>
<p><strong>Decide which writer wins.</strong> When the stream and the batch disagree, the batch usually wins, because it sees complete data. Write that rule down, show it to users through the status column, and alert when the correction is larger than expected, because a large correction often reveals a stream bug.</p>
<p><strong>Choose sharing by relationship.</strong> Internal teams on the same platform: grants on views or products. Partners who need current data and whose access may end: live share with filters and audit. Partners who must keep records by law: an export with a clear contract on retention. The public: published aggregates or an API with rate limits. Personal data: avoid sharing detail at all where an aggregate works.</p>
<p><strong>Make sharing visible.</strong> Keep a register of every share and export: recipient, data, purpose, legal basis, end date, owner. Review it, and revoke what has no owner or purpose. Most data leaks through sharing are not attacks; they are shares nobody remembered.</p>''',
    },
    'diagrams': [
        {'id': 'one-table', 'title': 'Stream writes, batch corrects',
         'caption': 'From the lab: the 10:00 total is provisional at 1,170 and final at 570 after the nightly refund file.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="bs-t bs-d" class="dg">
<title id="bs-t">One table with provisional and final rows</title>
<desc id="bs-d">Sales events feed a stream that writes hourly totals marked provisional. A nightly file with refunds feeds a batch that replaces the day with final totals. The dashboard reads provisional and final rows; the finance report reads only final rows.</desc>
<g class="dg-box"><rect x="10" y="20" width="140" height="50" rx="4"/><rect x="10" y="130" width="140" height="50" rx="4"/><rect x="480" y="20" width="150" height="50" rx="4"/><rect x="480" y="130" width="150" height="50" rx="4"/></g><rect class="dg-acc" x="230" y="60" width="180" height="80" rx="4"/>
<g class="dg-txt"><text x="22" y="44">sales stream</text><text x="22" y="154">nightly file</text><text x="242" y="86">one day table</text><text x="492" y="44">dashboard</text><text x="492" y="154">finance report</text></g>
<g class="dg-mut"><text x="22" y="62">hourly, provisional</text><text x="22" y="172">with refunds, final</text><text x="242" y="108">10:00 provisional 1,170</text><text x="242" y="128">10:00 final 570</text><text x="492" y="62">any status</text><text x="492" y="172">final only</text></g>
<g class="dg-line"><line x1="150" y1="45" x2="230" y2="85"/><line x1="150" y1="155" x2="230" y2="120"/><line x1="410" y1="85" x2="480" y2="45"/><line x1="410" y1="120" x2="480" y2="155"/></g></svg>'''},
        {'id': 'sharing', 'title': 'File export or live share',
         'caption': 'From the lab, for supplier S1. The copy keeps old values and outlives the contract; the share does not.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="sh-t sh-d" class="dg">
<title id="sh-t">Export compared with live share</title>
<desc id="sh-d">File export: 4 rows sent, after a correction still 1,500 pence, after the contract ends 4 rows remain with the supplier, no reads recorded. Live share: 4 of 10 rows by filter, after the correction 900 pence, after the contract ends 0 rows, 2 reads recorded.</desc>
<rect class="dg-warn" x="10" y="15" width="300" height="160" rx="4"/><rect class="dg-acc" x="330" y="15" width="300" height="160" rx="4"/>
<g class="dg-txt"><text x="22" y="40">file export (a copy)</text><text x="342" y="40">live share (filtered view)</text></g>
<g class="dg-mut"><text x="22" y="72">4 rows sent</text><text x="22" y="100">after correction: 1,500 pence</text><text x="22" y="128">contract ended: 4 rows remain</text><text x="22" y="156">reads after sending: unknown</text><text x="342" y="72">4 of 10 rows, by filter</text><text x="342" y="100">after correction: 900 pence</text><text x="342" y="128">contract ended: 0 rows</text><text x="342" y="156">reads recorded: 2</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run one logic as batch and stream, correct streamed rows with a batch, and compare a file export with a live share.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>logic.py</code>. Which function do batch and stream share, and which calculation do they not share?',
            '<strong>Run</strong> <code>python share_lab.py</code>. Explain 351.7 against 398.0 in one sentence.',
            '<strong>Change the micro-batch size</strong> to 2 and 5. Which result changes, and which does not?',
            '<strong>Part 2</strong>: write the rule a reader of the day table needs to know, in one line.',
            '<strong>Part 3</strong>: list what you can do with the share that you cannot do with the file.',
            '<strong>Add a second supplier share</strong> and a read limit per day. What would you tell the supplier about it?',
        ],
        'code': [
            tested('logic.py: shared logic, day table, export and share', 'batch_stream_share/logic.py'),
            tested('share_lab.py', 'batch_stream_share/share_lab.py', 'batch_stream_share/share_lab'),
            tested('test_share.py', 'batch_stream_share/test_share.py'),
        ],
        'verify': ul('Batch 398.0, averages of averages 351.7, running sum and count 398.0.', '10:00 is provisional 1,170 and final 570.', 'File 1,500 pence after the correction, share 900.', 'After the contract ends the share returns 0 rows; the file keeps 4.'),
        'extend': ul('Add an alert when the batch correction of an hour is larger than 10% of the provisional value.', 'Keep a register of shares with recipient, purpose and end date, and revoke expired ones automatically.'),
    },
    'scenarios': [
        {'id': 'sc-average', 'title': 'The average that depended on batch size', 'industry': 'Retail', 'kind': 'Batch and stream', 'context': 'A dashboard and a report showed the average sale.', 'architecture': 'Stream for the dashboard, batch for the report, shared cleaning library.', 'volume': 'Illustrative.',
         'problem': 'The two figures differed, and the difference changed with traffic.', 'symptoms': ul('Busy hours made the gap smaller.', 'Both teams said they used the same code.'), 'impact': 'Store managers distrusted the dashboard.',
         'investigation': ol('Replayed one day through both paths.', 'Found the stream averaging per micro-batch.'), 'root_cause': 'A measure that cannot be combined was computed per part.', 'mitigation': 'Hid the average on the dashboard.',
         'solution': 'Both paths now keep sums and counts, and divide only when reading. A test runs the day through the stream with several batch sizes and compares with batch.',
         'steps': ol('List measures and whether they combine.', 'Store sums and counts.', 'Divide at read time.', 'Test with several batch sizes.'), 'code': tested('Average from sum and count', 'batch_stream_share/logic.py'),
         'alternatives': ul('Approximate sketches for distinct counts and percentiles.'), 'tradeoffs': 'Two columns instead of one.', 'validation': 'Same result for all batch sizes.', 'monitoring': 'Daily gap between stream and batch figures.',
         'interview': '"Same code, different arithmetic."'},
        {'id': 'sc-supplier-files', 'title': 'Two years in a supplier\'s folder', 'industry': 'Retail', 'kind': 'Data sharing', 'context': 'Suppliers received weekly sales files.', 'architecture': 'Exports to a file transfer server.', 'volume': 'Illustrative.',
         'problem': 'A former supplier still held two years of detailed sales.', 'symptoms': ul('No list of who received which files.', 'Files included store-level data not needed by suppliers.'), 'impact': 'Commercial risk and a difficult legal conversation.',
         'investigation': ol('Searched transfer logs for all recipients.', 'Compared what was sent with what contracts allowed.'), 'root_cause': 'Copies were the only sharing method, with no register or end date.', 'mitigation': 'Requested deletion with confirmation.',
         'solution': 'Suppliers now read a live share of their own products, aggregated by week and region. Access ends with the contract, and reads are logged.',
         'steps': ol('Register every recipient.', 'Share the minimum needed.', 'Use live shares with filters.', 'Revoke at contract end.'), 'code': tested('Export and share compared', 'batch_stream_share/logic.py'),
         'alternatives': ul('An API with per-supplier keys.'), 'tradeoffs': 'Suppliers need a compatible reader.', 'validation': 'An ended contract reads nothing.', 'monitoring': 'Shares without an end date.',
         'interview': '"The contract ended. The copy did not."'},
        {'id': 'sc-egress', 'title': 'The share that cost more than it earned', 'industry': 'Media', 'kind': 'Sharing cost', 'context': 'A data partner read a shared table of viewing events.', 'architecture': 'Live share of detailed events across clouds.', 'volume': 'Illustrative.',
         'problem': 'Network charges rose sharply.', 'symptoms': ul('The partner scanned the full table several times a day.'), 'impact': 'Sharing cost more than the partnership earned.',
         'investigation': ol('Read the share log: full scans, no filters.'), 'root_cause': 'Detail was shared where daily aggregates were enough, and nobody agreed who paid for reads.', 'mitigation': 'Limited the share to the last 30 days.',
         'solution': 'The partner now reads daily aggregates. Detail is available on request for a period. The contract states read limits and who pays network costs.',
         'steps': ol('Read the share log.', 'Share aggregates by default.', 'Agree limits and cost.', 'Review monthly.'), 'code': snippet('Reads per recipient and day', '''SELECT recipient, date(read_at) AS day, count(*) AS reads, sum(bytes_read) AS bytes
FROM share_log
GROUP BY recipient, date(read_at)
ORDER BY bytes DESC;'''),
         'alternatives': ul('Replicate once to the partner\'s region.'), 'tradeoffs': 'Less detail for the partner.', 'validation': 'Cost per month after the change.', 'monitoring': 'Bytes read per recipient.',
         'interview': '"We shared everything and paid for every read."'},
    ],
    'questions': [
        Q(1, 'E', 'shared-logic', 'Conceptual', 'Why should batch and streaming jobs call the same function for business rules?', 'Two copies drift.', 'Two copies of a rule drift apart, and the two paths then give different answers. One function, tested once, keeps them aligned.', 'Most differences start as small edits in one copy.', 'None needed.', 'Thinking shared code alone guarantees equal results.', 'One rule, one function.'),
        Q(2, 'E', 'combine', 'Multiple choice', 'Which measure can be calculated per micro-batch and combined safely by adding?', 'Parts add up.', 'Sum of sales.', 'Sums and counts combine; averages and distinct counts do not.', 'None needed.', 'Averaging averages.', 'Keep what adds up.', '#lab',
          options=['Average sale', 'Sum of sales', 'Median sale', 'Number of distinct customers'], answer=1),
        Q(3, 'E', 'share', 'Conceptual', 'What is the main difference between a file export and a live share?', 'Who holds the data?', 'An export gives the recipient a copy that they keep. A live share lets them read current data where it is stored, through access you can filter, log and revoke.', 'Control stays with the provider in a share.', 'An API.', 'Assuming a deleted share removes copies.', 'Copy leaves, share stays.', '#lab'),
        Q(4, 'E', 'status', 'Conceptual', 'Why mark streamed rows as provisional?', 'Batch may change them.', 'Because the batch may still correct them, for example with refunds or late data. Readers can choose: dashboards accept provisional rows, financial reports only final ones.', 'The status tells readers what they are looking at.', 'Separate tables for each.', 'Hiding corrections from readers.', 'Say what is not yet final.', '#lab'),
        Q(5, 'I', 'average', 'Debugging', 'A streaming average differs from the batch average, and the gap changes with traffic. What do you suspect?', 'Parts.', 'That the stream averages per micro-batch and then averages those results. Group sizes change with traffic, so the error changes. Keep sums and counts and divide at the end.', 'Averages are not combinable.', 'Weighted averages by count.', 'Blaming late data first.', 'Sum and count, then divide.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'hourly(hour, pence_sum, sale_count) holds one row per micro-batch. Return the average sale for the day.', 'Divide totals.', 'SELECT round(1.0 * sum(pence_sum) / sum(sale_count), 1) AS avg_sale\nFROM hourly;', 'The ratio of sums is correct for any split.', 'Store the average and the count and weight.', 'SELECT avg(pence_sum / sale_count).', 'Ratio of sums, not average of ratios.', '#lab',
          output='For the lab split into groups of 3: 398.0.'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that computes the average of a list of numbers processed in chunks of size n, without averaging averages.', 'Running totals.', 'def chunked_average(values, n):\n    total = count = 0\n    for i in range(0, len(values), n):\n        part = values[i:i + n]\n        total += sum(part)\n        count += len(part)\n    return total / count', 'Totals and counts combine across chunks.', 'Pass a (sum, count) pair between steps.', 'Averaging each chunk.', 'Carry sum and count.', '#lab',
          output='chunked_average([1, 2, 3, 10], 3) returns 4.0; averaging chunk averages would give 6.0.'),
        Q(8, 'I', 'revoke', 'Scenario', 'A partner contract ends. What happens to their data access under export and under live share?', 'Copies remain.', 'With exports, the partner keeps all files already sent; you can only ask them to delete, and trust the answer. With a live share you revoke access and they read nothing more, though anything they copied themselves remains.', 'Revocation works only for access, not for copies.', 'Contractual deletion clauses.', 'Assuming exports can be withdrawn.', 'Revoke access; copies need contracts.', '#lab'),
        Q(9, 'A', 'winner', 'Architecture design', 'The stream and the nightly batch disagree on yesterday\'s totals. Which wins, and how do readers know?', 'Completeness.', 'The batch usually wins, because it sees complete data with refunds and late events. It replaces the day and marks rows final. Readers see the status. Alert when corrections exceed a threshold, because large corrections often reveal a stream bug.', 'One rule, visible to readers.', 'Keep both versions with timestamps.', 'Letting the last writer win silently.', 'Batch finalises, status shows it.', '#concepts'),
        Q(10, 'A', 'choose-share', 'Technology selection', 'Choose a sharing method for: (a) another team on the same platform; (b) a supplier for the length of a contract; (c) a regulator who must keep records; (d) the public.', 'Relationship.', '(a) Grants on a product or view. (b) A live share with a filter, logging and an end date. (c) An export with an agreed format and retention, because they must keep it. (d) Published aggregates or an API with rate limits.', 'The relationship decides.', 'APIs for (b) when the partner cannot read shares.', 'Using files for everything.', 'Grant, share, export, publish.', '#concepts'),
        Q(11, 'A', 'register', 'Scenario', 'Nobody knows how many shares and exports exist. What do you set up?', 'A register.', 'A register of every share and export: recipient, data, purpose, legal basis, owner and end date. Fill it from platform logs, review it each quarter, and revoke anything without an owner or past its end date.', 'Forgotten shares are a common leak.', 'Automatic expiry of shares.', 'A one-off clean-up without a register.', 'Every share has an owner and an end.', '#concepts'),
        Q(12, 'A', 'cost', 'Debugging', 'Network charges rose after a partner started reading a shared table. What do you check and change?', 'Who reads what.', 'Check the share log for scans and bytes read. Share aggregates or a smaller window, add read limits, and agree in the contract who pays for reads. Consider replicating once to the partner\'s region if they need detail.', 'Live sharing moves read cost.', 'Charge the partner.', 'Sharing full detail by default.', 'Share the minimum, agree the cost.', '#scenarios'),
        Q(13, 'X', 'distinct', 'Architecture design', 'The business wants distinct daily customers on both the real-time dashboard and the batch report. How do you make them agree?', 'Not combinable.', 'Distinct counts do not add across micro-batches. Either keep the set of customer identifiers per day in state (exact, more memory), or use a mergeable sketch such as HyperLogLog in both paths (approximate, small) and accept a stated error. The batch can then replace the provisional exact or approximate value with an exact one.', 'Choose exact or mergeable, and say which.', 'Show only batch values for this measure.', 'Summing distinct counts of micro-batches.', 'Distinct needs state or sketches.', '#concepts'),
        Q(14, 'X', 'privacy', 'Open-ended', 'A partner asks for detailed customer-level data. How do you decide what to share?', 'Purpose first.', 'Ask what decision the data supports. Share the least detail that serves it, usually aggregates. If detail is needed, remove or pseudonymise identifiers, check the legal basis, use a live share with filters and logging, and set an end date. Record the decision in the share register.', 'Minimum detail for a stated purpose.', 'A clean room where both sides compute without seeing raw rows.', 'Sending everything because it is easier.', 'Share for a purpose, at the least detail.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design how Meridale serves store dashboards, finance reports and 200 suppliers from the same sales data.', 'One table, many readers.', 'Stream sales into one table with provisional hourly rows; the nightly batch finalises the day. Shared libraries hold the rules, and measures are stored as sums and counts. Dashboards read any status, finance reads final rows. Suppliers read live shares filtered to their products and aggregated by week, with logging, limits and end dates in a share register.', 'Each reader gets one truth at the right level.', 'Separate stores per reader.', 'Exporting files to each supplier.', 'One table, statuses, filtered shares.', '#concepts'),
    ],
    'mistakes': [
        M('Averaging averages', 'It looks like the same calculation.', 'Stream and batch differ.', 'Sums and counts, divide at the end.', 'Equal-sized groups, by accident.'),
        M('Hidden corrections', 'Readers dislike changing numbers.', 'Users find differences themselves.', 'A status column and an explanation.', 'None.'),
        M('Sharing by copy by default', 'Files are easy.', 'Data outlives contracts.', 'Live shares with end dates.', 'Recipients who must keep records.'),
        M('No share register', 'Each share was small.', 'Nobody knows who has what.', 'Register, review, revoke.', 'None.')],
    'decision': {'intro': 'How to serve each reader?', 'rows': [
        ('Dashboard needing minutes', 'Stream into the shared table, provisional', 'Fast, marked.'),
        ('Financial report', 'Final rows after batch', 'Complete data.'),
        ('Supplier during a contract', 'Live share, filtered and logged', 'Revocable, current.'),
        ('Regulator', 'Export with agreed retention', 'They must keep it.'),
        ('Public', 'Aggregates or an API', 'Least detail.')]},
    'assessment': {
        'quiz': [
            Z('Average', 'What did averaging micro-batch averages give in the lab?', ['351.7', '398.0', '450.0', '300.0'], 'Instead of 398.0.'),
            Z('Fix', 'What made the stream match the batch?', ['Running sum and count', 'Smaller micro-batches', 'A different cleaning function', 'Rounding'], 'Combinable parts.'),
            Z('Final', 'What was the final total for 10:00?', ['570', '1,170', '600', '0'], 'After the refund of 600.'),
            Z('Correction', 'After the correction, what did the file show for S1?', ['1,500 pence', '900 pence', '0', 'An error'], 'A copy keeps old values.'),
            Z('Revoke', 'After the contract ended, how many rows did the share return?', ['0', '4', '10', '1'], 'Access was revoked.'),
            Z('Filter', 'How many of the 10 rows could S1 read?', ['4', '10', '0', '3'], 'Only its own products.')],
        'assignment': '<p>Take a measure from your work and implement it for batch and for micro-batches with shared code, testing several batch sizes. Build one table that holds provisional and final rows, with a rule for which wins. Then design sharing for three recipients of different kinds, choosing export, live share or API, with filters, logging, end dates and a register entry for each.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: equal results across batch sizes 3, provisional and final table 2, sharing design with reasons 3, register 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Same code is not enough; the arithmetic must combine.', 'Sum and count, divide at the end.', 'Stream writes provisional, batch writes final.', 'A copy outlives the contract; a share can end.', 'Every share needs an owner, a purpose and an end.'],
        'terms': [('Combinable measure', 'Can be built by adding parts.'), ('Provisional row', 'Written fast, may be corrected.'), ('Live share', 'Filtered, revocable read access.'), ('Export', 'A copy sent to the recipient.'), ('Share register', 'List of recipients, purposes and end dates.')],
        'configs': [('Measures', 'sum and count columns', 'Divide when reading'), ('Day table', 'status provisional or final', 'Batch wins'), ('Share', 'filter, log, read limit, end date', 'In the register')],
        'practices': ['Test the stream with several batch sizes.', 'Alert on large corrections.', 'Share aggregates by default.'],
        'talking': ['Same code, different arithmetic.', 'The contract ended. The copy did not.', 'We shared everything and paid for every read.']},
    'references': [
        {'title': 'Delta Sharing (open protocol)', 'url': 'https://github.com/delta-io/delta-sharing', 'version': 'current', 'note': 'An open protocol for live sharing of tables across platforms.'},
        {'title': 'Structured Streaming Programming Guide (Apache Spark)', 'url': 'https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html', 'version': 'latest', 'note': 'Same DataFrame logic for batch and streaming.'},
        {'title': 'Introduction to Secure Data Sharing (Snowflake)', 'url': 'https://docs.snowflake.com/en/user-guide/data-sharing-intro', 'version': 'current', 'note': 'An example of platform-native sharing without copies.'}],
}
