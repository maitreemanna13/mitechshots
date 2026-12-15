"""Chapter: enterprise warehouse, ODS and hub-and-spoke patterns (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/warehouse_ods. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'warehouse-ods-hub-spoke',
    'title': 'Enterprise Warehouse, ODS and Hub-and-Spoke Patterns',
    'description': 'Send the same orders into an ODS, a warehouse with history and two kinds of marts, and see which questions each can '
                   'answer and why totals differ.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 40,
    'prerequisites': ['Slowly changing dimensions and conformed dimensions (Module 1). Medallion architecture (this module).'],
    'objectives': [
        'Explain what an operational data store is for, and what it cannot answer.',
        'Explain what an enterprise warehouse adds: integration and history.',
        'Show why independent data marts produce different totals for the same word.',
        'Compare point-to-point extracts with a hub and spokes.',
        'Place these patterns in a modern lakehouse, and judge when each is still worth it.',
    ],
    'why': '<p>Meridale\'s sales director and finance director both report "revenue" to the board. Sales says 8,700, finance says 8,200. Both are right by their own rules, and the board loses half an hour every month deciding whom to believe.</p>'
           '<p>The older warehouse patterns were invented for exactly this problem, and they still matter in a lakehouse. In the lab the same six orders go into an operational data store, an enterprise warehouse and two kinds of marts. The ODS knows where a customer lives now, but not where they lived when they ordered. Independent marts disagree. Marts fed from one hub agree, and can still show the sales team the number it cares about, under its own name.</p>',
    'roles': ['Data Architect', 'Data Warehouse Architect', 'Analytics Engineer', 'Data Engineer'],
    'outcomes': ['A clear role for ODS, warehouse and marts.', 'One definition for each shared measure.', 'Fewer extracts to look after.'],
    'concepts': {
        'simple': ul(
            '<strong>Operational data store (ODS)</strong>: an integrated copy of current operational data, updated often, used for operational reporting and lookups. It usually keeps little or no history.',
            '<strong>Enterprise data warehouse (EDW)</strong>: an integrated store of history from many sources, built for analysis across the organisation.',
            '<strong>Data mart</strong>: a smaller store for one department or subject, such as sales or finance.',
            '<strong>Independent mart</strong>: a mart that extracts from the sources itself, with its own rules.',
            '<strong>Hub and spoke</strong>: the warehouse is the hub, and the marts are spokes fed only from it.'),
        'intermediate': '''
<p><strong>The ODS answers "now".</strong> Each customer change overwrites the row. Asking "where does C1 live?" gives South, quickly. Asking "revenue by the region of the customer at the time of the order" gives South 8,200 and nothing for North, because the ODS has forgotten that C1 lived in the North when ordering 3,000 of it.</p>
<p><strong>The warehouse answers "then".</strong> It keeps each version of the customer with a validity range, so each order is linked to the version valid at that time: North 3,000, South 5,200. The totals agree with the ODS; only the split is different. This is the type 2 dimension from the modelling module, used here for its purpose: history.</p>
<p><strong>Two directors, two numbers.</strong> The sales mart counts every order placed, including a cancelled one: 8,700. The finance mart counts completed orders: 8,200. Neither is wrong, but the word "revenue" now has two meanings in the boardroom.</p>''',
        'advanced': '''
<p><strong>A hub fixes words, not only pipes.</strong> When both marts are fed from the warehouse, "revenue" is defined once, as completed orders, and both show 8,200. The sales mart can still show 8,700, under its true name, "value placed". The point of the hub is that a shared measure has one owner and one definition. Departments add measures; they do not redefine shared ones.</p>
<p><strong>Extracts multiply.</strong> If each of 5 marts reads each of 6 sources directly, there are 30 extracts. Through a hub there are 11: 6 into the hub and 5 out. With 20 sources and 12 marts it is 240 against 32. Each extract is code, a schedule, credentials and a thing that breaks when a source changes.</p>
<p><strong>Inmon and Kimball.</strong> In the Inmon style, a normalised enterprise warehouse is built first and dimensional marts are derived from it: a classic hub and spoke. In the Kimball style, the warehouse is the set of dimensional marts themselves, kept consistent by conformed dimensions and a bus matrix. Both reject independent marts. They differ in where integration happens and how much is built before the first mart is delivered.</p>''',
        'architect': '''
<p><strong>The patterns in a lakehouse.</strong> Bronze and silver play the part of the integration layer, gold the part of marts. The questions are the same: where is history kept, where are shared measures defined, and who may read the sources directly. A semantic layer or metrics layer often takes the role of "one definition" today.</p>
<p><strong>Does an ODS still make sense?</strong> Often the need is covered by change data capture into the lakehouse, read replicas or the operational systems' own APIs. An ODS still helps when many operational applications need one integrated, current view of several systems, with low latency, and the lakehouse cannot serve them fast enough. Keep it separate from analytics, and do not let it quietly become a second warehouse.</p>
<p><strong>Allow spokes to grow.</strong> A hub that must approve every new column becomes a bottleneck, and departments build independent marts again. Let marts add their own measures and attributes freely, and protect only the shared ones. Measure the time from a request to a delivered change.</p>
<p><strong>Retire independent marts by comparison.</strong> Build the hub-fed version beside the old mart, explain each difference in a table like the one in the lab (8,700 against 8,200: one cancelled order), agree the definition with both directors, and switch. A difference nobody can explain is the most useful finding of the project.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'ODS, warehouse and marts',
         'caption': 'The ODS serves current operations. The warehouse integrates and keeps history, and feeds every mart.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="hs-t hs-d" class="dg">
<title id="hs-t">Hub-and-spoke warehouse with an operational data store</title>
<desc id="hs-d">Three sources feed an operational data store with current state for operations, and an enterprise warehouse with history. The warehouse feeds a sales mart and a finance mart, which share one definition of revenue.</desc>
<g class="dg-box"><rect x="10" y="20" width="110" height="40" rx="4"/><rect x="10" y="85" width="110" height="40" rx="4"/><rect x="10" y="150" width="110" height="40" rx="4"/><rect x="190" y="20" width="170" height="50" rx="4"/><rect x="450" y="85" width="180" height="40" rx="4"/><rect x="450" y="150" width="180" height="40" rx="4"/></g><rect class="dg-acc" x="190" y="120" width="170" height="70" rx="4"/>
<g class="dg-txt"><text x="22" y="45">orders</text><text x="22" y="110">customers</text><text x="22" y="175">products</text><text x="202" y="42">ODS</text><text x="202" y="145">warehouse (hub)</text><text x="462" y="110">sales mart</text><text x="462" y="175">finance mart</text></g>
<g class="dg-mut"><text x="202" y="60">current, for operations</text><text x="202" y="165">history, one definition</text><text x="202" y="181">revenue = completed</text><text x="462" y="45">spokes read only the hub</text></g>
<g class="dg-line"><line x1="120" y1="40" x2="190" y2="45"/><line x1="120" y1="105" x2="190" y2="50"/><line x1="120" y1="40" x2="190" y2="140"/><line x1="120" y1="105" x2="190" y2="150"/><line x1="120" y1="170" x2="190" y2="165"/><line x1="360" y1="150" x2="450" y2="105"/><line x1="360" y1="165" x2="450" y2="170"/></g></svg>'''},
        {'id': 'answers', 'title': 'Same orders, different answers',
         'caption': 'From the lab. Totals agree; the split by region and the meaning of "revenue" do not.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="an-t an-d" class="dg">
<title id="an-t">Answers from each store</title>
<desc id="an-d">Revenue by region at the time of the order: the ODS gives South 8,200 only; the warehouse gives North 3,000 and South 5,200. Revenue by department: independent marts give 8,700 for sales and 8,200 for finance; hub-fed marts give 8,200 for both, and sales also shows value placed 8,700.</desc>
<rect class="dg-warn" x="10" y="15" width="300" height="80" rx="4"/><rect class="dg-acc" x="330" y="15" width="300" height="80" rx="4"/><rect class="dg-warn" x="10" y="108" width="300" height="80" rx="4"/><rect class="dg-acc" x="330" y="108" width="300" height="80" rx="4"/>
<g class="dg-txt"><text x="22" y="40">ODS, by region then</text><text x="342" y="40">warehouse, by region then</text><text x="22" y="133">independent marts</text><text x="342" y="133">marts fed by the hub</text></g>
<g class="dg-mut"><text x="22" y="66">South 8,200</text><text x="22" y="84">history forgotten</text><text x="342" y="66">North 3,000, South 5,200</text><text x="342" y="84">each order meets its version</text><text x="22" y="159">sales 8,700, finance 8,200</text><text x="22" y="177">one word, two rules</text><text x="342" y="159">revenue 8,200 in both</text><text x="342" y="177">sales also: value placed 8,700</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Load the same orders into an ODS, a warehouse with history and two kinds of marts, and compare their answers.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>stores.py</code>. Where does the ODS overwrite, and where does the warehouse close a version?',
            '<strong>Run</strong> <code>python warehouse_lab.py</code>. Why do the ODS and the warehouse agree on part 1 but not on part 2?',
            '<strong>Explain</strong> the difference between 8,700 and 8,200 in part 3 in one sentence a director would accept.',
            '<strong>Add a third mart</strong> for marketing that counts revenue with VAT. How should it be named in the hub-fed version?',
            '<strong>Part 4</strong>: for your own organisation, count sources and marts. How many extracts exist today?',
            '<strong>Move C2</strong> to the North in month 6 and add an order in month 7. Which answers change, and in which store?',
        ],
        'code': [
            tested('stores.py: ODS, warehouse and marts', 'warehouse_ods/stores.py'),
            tested('warehouse_lab.py', 'warehouse_ods/warehouse_lab.py', 'warehouse_ods/warehouse_lab'),
            tested('test_warehouse.py', 'warehouse_ods/test_warehouse.py'),
        ],
        'verify': ul('Both stores say C1 lives in the South now.', 'By region then: ODS South 8,200; warehouse North 3,000 and South 5,200.', 'Independent marts: 8,700 and 8,200; hub-fed: 8,200 in both.', '6 sources and 5 marts: 30 extracts point to point, 11 through a hub.'),
        'extend': ul('Add a bus matrix: rows for business processes, columns for shared dimensions, and mark which mart uses which.', 'Feed the ODS from change events instead of full loads, and count rows written per change.'),
    },
    'scenarios': [
        {'id': 'sc-two-revenues', 'title': 'Two revenues in the boardroom', 'industry': 'Retail', 'kind': 'Shared definitions', 'context': 'Sales and finance each had their own mart.', 'architecture': 'Two independent marts extracting from the order system.', 'volume': 'Illustrative.',
         'problem': 'The board saw two different revenue figures every month.', 'symptoms': ul('Differences of about 5%.', 'Both teams could defend their number.'), 'impact': 'Time lost and trust in both numbers reduced.',
         'investigation': ol('Compared both extracts order by order.', 'Found that sales counted cancelled orders and gross value.'), 'root_cause': 'Each mart defined "revenue" itself.', 'mitigation': 'Both figures shown with their definitions.',
         'solution': 'Revenue is defined once in the warehouse and both marts read it. Sales keeps its figure as "value placed". A short glossary owned by finance lists every shared measure.',
         'steps': ol('List measures with the same name.', 'Compare definitions row by row.', 'Agree one owner per measure.', 'Rename the other figure.'), 'code': tested('Independent and hub-fed marts', 'warehouse_ods/stores.py'),
         'alternatives': ul('A metrics layer that both tools query.'), 'tradeoffs': 'Sales loses the word, not the number.', 'validation': 'Both marts show the same revenue for a month.', 'monitoring': 'Daily comparison of shared measures across marts.',
         'interview': '"Both numbers were right. The word was wrong."'},
        {'id': 'sc-region-history', 'title': 'The region that rewrote the past', 'industry': 'Telecoms', 'kind': 'History', 'context': 'Regional sales reports were built on an ODS.', 'architecture': 'ODS updated every 15 minutes, reports read it directly.', 'volume': 'Illustrative.',
         'problem': 'Last year\'s regional figures changed every month.', 'symptoms': ul('A region\'s past revenue fell after a reorganisation.', 'Bonuses already paid no longer matched reports.'), 'impact': 'Disputes about bonuses.',
         'investigation': ol('Followed one customer who had moved region.', 'Found that their old orders now counted for the new region.'), 'root_cause': 'The ODS kept only current state, and reports used it for history.', 'mitigation': 'Froze last year\'s report as a file.',
         'solution': 'Regional reporting moved to the warehouse with a type 2 customer dimension. The ODS stays for current lookups in the call centre.',
         'steps': ol('Separate "now" questions from "then" questions.', 'Keep history in the warehouse.', 'Point reports to the right store.', 'Explain the change to report users.'), 'code': tested('Region at the time of the order', 'warehouse_ods/stores.py'),
         'alternatives': ul('Store the region on each order at the time it is placed.'), 'tradeoffs': 'Two stores to run.', 'validation': 'Past figures stay the same after a customer moves.', 'monitoring': 'Changes to closed periods.',
         'interview': '"The ODS was honest about the present and wrong about the past."'},
        {'id': 'sc-hub-bottleneck', 'title': 'The hub that became a queue', 'industry': 'Insurance', 'kind': 'Organisation', 'context': 'A central team approved every change to the warehouse.', 'architecture': 'Hub and spoke with a strict change process.', 'volume': 'Illustrative.',
         'problem': 'Departments built their own marts again.', 'symptoms': ul('New columns took four months.', 'Spreadsheets and private databases grew.'), 'impact': 'The definitions the hub protected were bypassed.',
         'investigation': ol('Measured the time from request to delivery.', 'Found that most requests were for department-only attributes.'), 'root_cause': 'The hub controlled everything, not only what was shared.', 'mitigation': 'Fast track for department-only changes.',
         'solution': 'Shared measures and conformed dimensions stay with the hub. Departments may add their own tables and measures in their marts, using the hub as their only source.',
         'steps': ol('List what is truly shared.', 'Protect only that.', 'Let marts extend freely.', 'Measure delivery time.'), 'code': snippet('Requests by kind and waiting time', '''SELECT kind, count(*) AS requests, avg(julianday(delivered_on) - julianday(requested_on)) AS avg_days
FROM change_request
GROUP BY kind
ORDER BY avg_days DESC;'''),
         'alternatives': ul('Domain-owned marts in a mesh.'), 'tradeoffs': 'Some duplication of department attributes.', 'validation': 'Delivery time and number of private marts.', 'monitoring': 'Request waiting time.',
         'interview': '"We protected the shared words and freed everything else."'},
    ],
    'questions': [
        Q(1, 'E', 'ods', 'Conceptual', 'What is an operational data store for?', 'Now or then?', 'Integrated, current operational data, updated often, for operational reporting and lookups, such as a call centre seeing a customer across systems.', 'It serves operations, not long-term analysis.', 'Change data capture into a lakehouse.', 'Using it for history.', 'Integrated now.'),
        Q(2, 'E', 'history', 'Multiple choice', 'Which question can an ODS without history NOT answer correctly?', 'Then.', 'Revenue by the region the customer had when they ordered.', 'It only knows the current region.', 'None needed.', 'Assuming the current value was always true.', 'An ODS forgets.', '#lab',
          options=['Where does the customer live now?', 'What is the status of order O5?', 'Revenue by the region the customer had when they ordered', 'How many orders exist?'], answer=2),
        Q(3, 'E', 'mart', 'Conceptual', 'What is the difference between an independent mart and a dependent mart?', 'Where does it read from?', 'An independent mart extracts from the sources itself and applies its own rules. A dependent mart reads only from the warehouse, which holds the shared definitions.', 'Dependent marts agree with each other on shared measures.', 'None needed.', 'Thinking the difference is size.', 'Read the hub, not the sources.'),
        Q(4, 'E', 'extracts', 'Conceptual', 'With 6 sources and 5 marts, how many extracts are needed point to point, and how many through a hub?', 'Multiply or add.', '30 point to point (6 × 5), 11 through a hub (6 + 5).', 'Each extract is code to maintain.', 'None needed.', 'Counting only the hub side.', 'Multiply versus add.', '#lab'),
        Q(5, 'I', 'two-numbers', 'Scenario', 'Sales reports revenue 8,700, finance 8,200. How do you resolve it?', 'Compare row by row.', 'Compare the two extracts order by order to find the rule that differs: here one cancelled order of 500. Agree one owner and one definition of revenue, feed both marts from it, and give the sales figure its own name, such as "value placed".', 'The difference is in definitions, not arithmetic.', 'A metrics layer.', 'Choosing the larger number.', 'One word, one rule, one owner.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'dim_customer(sk, customer_id, region, valid_from, valid_to) and orders(order_id, customer_id, month, pence). Give revenue by the region valid when each order was placed.', 'Join on the range.', "SELECT d.region, sum(o.pence) AS pence\nFROM orders o\nJOIN dim_customer d\n  ON d.customer_id = o.customer_id\n AND o.month >= d.valid_from AND o.month < d.valid_to\nGROUP BY d.region\nORDER BY d.region;", 'Each order meets exactly one version.', 'Store the surrogate key on the fact at load time.', 'Joining on customer_id only, which counts each order once per version.', 'Join on the key and the time.', '#lab',
          output="For the lab's completed orders: ('North', 3000), ('South', 5200)."),
        Q(7, 'I', 'coding', 'Coding', 'changes is a list of (customer, region, month) in order. Write a function that returns the versions as (customer, region, valid_from, valid_to), with 99 for the open end.', 'Close the previous one.', "def versions(changes):\n    out, open_ = [], {}\n    for c, region, month in changes:\n        if c in open_:\n            i = open_[c]\n            out[i] = out[i][:3] + (month,)\n        open_[c] = len(out)\n        out.append((c, region, month, 99))\n    return out", 'A new version closes the old one at the same moment.', 'A MERGE statement in SQL.', 'Leaving gaps or overlaps between versions.', 'Close, then open.', '#lab',
          output="versions([('C1', 'North', 1), ('C2', 'South', 1), ('C1', 'South', 4)]) returns [('C1', 'North', 1, 4), ('C2', 'South', 1, 99), ('C1', 'South', 4, 99)]."),
        Q(8, 'I', 'kimball-inmon', 'Conceptual', 'How do the Inmon and Kimball approaches differ, and what do they share?', 'Where is integration?', 'Inmon builds a normalised enterprise warehouse first and derives dimensional marts from it. Kimball builds dimensional marts that together form the warehouse, kept consistent by conformed dimensions and a bus matrix. Both reject independent marts with their own definitions.', 'They differ in order and form, not in the goal.', 'Data vault as the integration layer.', 'Presenting them as opposites.', 'Integrate first, or conform as you go.', '#concepts'),
        Q(9, 'A', 'lakehouse', 'Architecture design', 'How do ODS, warehouse and marts map onto a lakehouse with bronze, silver and gold?', 'Same questions, new names.', 'Silver plays the integration and history role of the warehouse, gold the role of marts, with shared measures defined once (often in a semantic layer). An ODS role is filled by change data capture with low latency, a read replica or a separate serving store when operations need fast, current, integrated lookups.', 'The problems remain, the storage changes.', 'Keep a separate warehouse for finance.', 'Assuming a lakehouse removes the need for shared definitions.', 'Silver integrates, gold serves, one definition.', '#concepts'),
        Q(10, 'A', 'ods-need', 'Scenario', 'A team wants a new ODS for the call centre. What do you ask before agreeing?', 'Is there another way?', 'Which systems must be combined, how current the view must be, how many lookups per second, and whether CDC into the lakehouse, read replicas or system APIs could serve it. Agree that the ODS serves operations only and will not keep history for reporting.', 'An ODS is another store to run.', 'A cache in front of the APIs.', 'Letting it grow into a second warehouse.', 'Serve operations, nothing more.', '#concepts'),
        Q(11, 'A', 'bottleneck', 'Scenario', 'Departments complain that the hub takes months for every change. What do you change?', 'Protect less.', 'Separate shared from local. Shared measures and conformed dimensions keep a careful process. Department-only measures and attributes may be added in the marts quickly, still reading only from the hub. Measure delivery times.', 'A slow hub drives people back to independent marts.', 'A self-service area in each mart.', 'Making everything go through one review.', 'Guard the shared, free the local.', '#scenarios'),
        Q(12, 'A', 'retire', 'Architecture design', 'How do you retire an independent mart that a department trusts?', 'Compare and explain.', 'Build the hub-fed version beside it, compare figures for several periods, explain every difference in a table, agree definitions with the department, switch their reports, keep the old mart read-only for a period, then remove it.', 'Trust moves when differences are explained.', 'Keep both and label them.', 'Switching off the old mart on a date without comparison.', 'Run side by side, explain, switch.', '#concepts'),
        Q(13, 'X', 'cost', 'Open-ended', 'A start-up with three sources and one analyst asks whether it needs an enterprise warehouse. What do you say?', 'Scale.', 'Not the full pattern. One store with clear models, one definition per measure written down, and history kept for the few things that change, such as customer region. The ideas matter from the start; the layers can come when sources and teams grow.', 'Patterns solve problems of scale and many teams.', 'A managed warehouse with dbt models.', 'Building five layers for one analyst.', 'Keep the ideas, skip the layers.', '#concepts'),
        Q(14, 'X', 'conflict', 'Open-ended', 'Finance and sales cannot agree on the definition of revenue. Who decides?', 'Ownership.', 'Name an owner for each shared measure, usually the function accountable for it externally, here finance. The other function keeps its figure under another name. If needed, a data governance group or the executive sponsor settles it, once, and the result goes into the glossary.', 'A shared measure needs one owner.', 'Two measures with distinct names.', 'Letting the louder director decide each month.', 'One owner per shared measure.', '#scenarios'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the data layers for an organisation with 20 sources, 12 departments and a call centre that needs a current view of customers.', 'Hub, spokes and a small ODS.', 'Ingest all 20 sources once into a raw layer. Integrate and keep history in a warehouse or silver layer with conformed customers, products and calendars. Define shared measures once in a semantic layer. Feed departmental marts from it; they may add local measures. Serve the call centre from a small current store fed by CDC. That gives 32 flows, not 240.', 'Each layer has one clear job.', 'Domain-owned products on a shared platform.', 'Letting departments read sources directly.', 'Ingest once, integrate once, serve many.', '#concepts'),
    ],
    'mistakes': [
        M('History from an ODS', 'It is current and easy to query.', 'Past figures change.', 'Keep history in the warehouse.', 'Questions only about now.'),
        M('Independent marts', 'They are fast to build.', 'Different numbers for the same word.', 'Feed marts from one hub.', 'Truly local measures.'),
        M('A hub that controls everything', 'Consistency feels safe.', 'Long queues, private marts.', 'Protect only shared definitions.', 'Regulated measures.'),
        M('Calling two different numbers by one name', 'Both teams are used to it.', 'Board discussions about numbers.', 'Rename one, define both.', 'None.')],
    'decision': {'intro': 'Which store for which question?', 'rows': [
        ('Where does the customer live now?', 'ODS or source', 'Current state.'),
        ('Revenue by region last year', 'Warehouse', 'History is needed.'),
        ('Department report with shared measures', 'Mart fed by the hub', 'One definition.'),
        ('Department-only measure', 'Mart, added locally', 'No need to wait for the hub.'),
        ('Call centre view across systems', 'Small current store', 'Fast, integrated, now.')]},
    'assessment': {
        'quiz': [
            Z('ODS', 'What did the ODS give for revenue by region then?', ['South 8,200 only', 'North 3,000, South 5,200', 'Nothing', 'North 8,200'], 'It forgot that C1 lived in the North.'),
            Z('Warehouse', 'How did the warehouse keep history?', ['A new version with a validity range for each change', 'By overwriting rows', 'By copying the ODS daily', 'It did not'], 'A type 2 dimension.'),
            Z('Marts', 'Why did the independent marts differ?', ['Sales counted a cancelled order', 'A rounding error', 'Different sources', 'Late data'], 'One order of 500.'),
            Z('Hub', 'In the hub-fed version, where does 8,700 appear?', ['As "value placed" in the sales mart', 'As revenue in finance', 'Nowhere', 'In the ODS'], 'Same number, honest name.'),
            Z('Extracts', 'How many extracts for 20 sources and 12 marts through a hub?', ['32', '240', '12', '20'], '20 in and 12 out.'),
            Z('Approach', 'What do Inmon and Kimball both reject?', ['Independent marts with their own definitions', 'Dimensional models', 'History', 'Data marts'], 'Both require integration.')],
        'assignment': '<p>Take a subject you know with a changing attribute, such as a customer\'s region or an employee\'s department. Build an ODS and a warehouse version, and show one question each answers that the other cannot. Build two marts that differ on a shared measure, explain the difference in a table, and rebuild them from one hub with honest names. Count your extracts both ways.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: ODS and warehouse with contrasting answers 3, marts and explained difference 3, hub version with naming 2, extract count 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['ODS: integrated now. Warehouse: integrated then.', 'Each order meets the customer version of its time.', 'Independent marts redefine words.', 'Hub: add sources and marts, do not multiply.', 'Guard the shared, free the local.'],
        'terms': [('ODS', 'Integrated, current operational data.'), ('EDW', 'Integrated history for analysis.'), ('Data mart', 'Store for one department or subject.'), ('Hub and spoke', 'Marts fed only from the warehouse.'), ('Bus matrix', 'Processes against shared dimensions.')],
        'configs': [('ODS refresh', 'minutes, via CDC', 'No history'), ('Customer dimension', 'type 2 with validity range', 'For "then" questions'), ('Shared measure', 'one owner, one definition', 'In the hub or semantic layer')],
        'practices': ['Compare marts row by row before retiring one.', 'Name every figure after what it counts.', 'Measure how long the hub takes to deliver.'],
        'talking': ['Both numbers were right. The word was wrong.', 'The ODS was honest about the present and wrong about the past.', 'We protected the shared words and freed everything else.']},
    'references': [
        {'title': 'Kimball Data Warehouse Bus Architecture (Kimball Group)', 'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/kimball-data-warehouse-bus-architecture/', 'version': 'current', 'note': 'Conformed dimensions and the bus matrix.'},
        {'title': 'Dimensional Modeling Techniques (Kimball Group)', 'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/', 'version': 'current', 'note': 'Including slowly changing dimension types.'},
        {'title': 'Data warehousing (Azure Architecture Center)', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/data-warehousing', 'version': 'current', 'note': 'A vendor view of warehouse roles and options.'}],
}
