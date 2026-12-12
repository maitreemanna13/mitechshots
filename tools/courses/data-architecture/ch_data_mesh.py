"""Chapter: data mesh, data products and federated governance (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/data_mesh. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'data-mesh-data-products',
    'title': 'Data Mesh, Data Products and Federated Governance',
    'description': 'Describe data products, check them against a few shared rules, see why two domains cannot be joined without a common '
                   'key, and judge if a mesh suits you.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only). Principles after Zhamak Dehghani.',
    'lab_minutes': 45,
    'prerequisites': ['Medallion architecture (this module). Architecture governance (Module 6) helps.'],
    'objectives': [
        'Explain the four principles of data mesh in plain words.',
        'Describe a data product so that a stranger can use it.',
        'Write shared rules that the platform checks for every product.',
        'Show why a common identifier is a matter for all domains.',
        'Decide whether an organisation is ready for a mesh.',
    ],
    'why': '<p>Meridale has 50 business domains and one central data team. Each request waits for eleven weeks. The team does not understand the stock system, and the stock team does not understand why its data is "wrong". Everybody is busy, and nobody is responsible.</p>'
           '<p>Data mesh suggests giving the responsibility to those who know the data. This is an organisational idea, and only then a technical one. It can work very well. It can also produce 50 small heaps of data that nobody can join. In the lab you see both: four products, five shared rules, and a simple question, "how much do gold members spend?", that cannot be answered at first.</p>',
    'roles': ['Data Architect', 'Data Product Owner', 'Head of Data', 'Platform Engineer'],
    'outcomes': ['A product description with an owner and promises.', 'Shared rules that run automatically.', 'An honest readiness check.'],
    'concepts': {
        'simple': ul(
            '<strong>Domain</strong>: a part of the business with its own knowledge, such as orders, stock or loyalty.',
            '<strong>Data product</strong>: data that a domain offers to others on purpose, with a description, an owner and promises.',
            '<strong>Data mesh</strong>: many domains offering data products on one platform, under a few shared rules.',
            '<strong>Self-service platform</strong>: tools that let a domain do this without being infrastructure experts.',
            '<strong>Federated governance</strong>: the domains agree on the shared rules together, and the platform checks them.'),
        'intermediate': '''
<p><strong>Four principles.</strong> Domains own their data. Data is treated as a product. A platform makes it easy. Governance is shared and automated. Leave one out and the rest suffers: ownership without a platform overloads the domains, and a platform without shared rules creates islands.</p>
<p><strong>What makes it a product?</strong> Somebody else can find it, understand it, trust it and use it without calling you. That needs an owner, a purpose, a key, a promise about freshness, a note on personal data, and a warning before it changes. A table with a nice name is not a product.</p>
<p><strong>In the lab</strong> four products are checked against five rules. Orders is fine. Loyalty is 30 hours old and promises 24, and it describes people without using the shared customer number. Stock has no owner. Finance reads a table called tmp.cost_upload, which is not a product of anybody.</p>''',
        'advanced': '''
<p><strong>The question between two domains.</strong> Sales belong to orders, and levels belong to loyalty. Each domain had invented its own customer number, so the join returns nothing. No error, just an empty answer. When loyalty adds the shared number beside its own, the answer appears: gold 51.00 and silver 25.00. Three of four sales rows belong to a member, and that should be said as well.</p>
<p><strong>So which rules are shared?</strong> Those that make products fit together or protect people: identifiers for things that occur in several domains, marking of personal data, an owner, kept promises, and reading only from products. How a domain builds its tables is its own business.</p>
<p><strong>Rules as code.</strong> A rule on paper is read once. In the lab each rule is a small function that looks at the real table. It finds an undeclared e-mail column even if the description says that there is none. The domains decide on the rules, and the platform runs them.</p>
<p><strong>Changes need a list of readers.</strong> If orders wants to rename a column, the descriptions show that finance.margin uses it. In reality, you take this from access data and not only from descriptions.</p>''',
        'architect': '''
<p><strong>Ask about the bottleneck first.</strong> A mesh helps when a central team cannot keep up with the variety of domains, and the domains have people who could take on the work. With five domains or without engineers in them, a good central team is simpler and cheaper.</p>
<p><strong>Ownership needs time and recognition.</strong> "You own the data now" without a person, hours or goals moves the problem elsewhere. Agree on who does it, how much time they get, and what their manager is measured by.</p>
<p><strong>Start with two domains and one question</strong> that needs both. Build the shared identifier, the description and the checks for this case. Then take the third. A programme that moves 50 domains at the same time creates 50 beginners and no example.</p>
<p><strong>Keep some things central.</strong> Platform, identity, shared reference data and the customer index usually need one home. A mesh distributes responsibility for domain knowledge. It does not require everybody to run a cluster.</p>
<p><strong>Measure use.</strong> Products that nobody reads are effort without benefit. In the lab, three of them have no reader among the products. Perhaps dashboards read them, perhaps no one. Ask, and retire what is not needed.</p>''',
    },
    'diagrams': [
        {'id': 'mesh', 'title': 'Domains, shared rules and one platform',
         'caption': 'Each domain builds its products as it likes. A few rules apply to all, and the platform checks them.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="ms-t ms-d" class="dg">
<title id="ms-t">Structure of a data mesh</title>
<desc id="ms-d">Four domains, orders, loyalty, stock and finance, each with a data product. Finance reads the product of orders. Below are the shared rules: owner, shared identifiers, personal data marked, promises kept, products only. Below them is the self-service platform.</desc>
<g class="dg-box"><rect x="10" y="15" width="145" height="70" rx="4"/><rect x="168" y="15" width="145" height="70" rx="4"/><rect x="326" y="15" width="145" height="70" rx="4"/><rect x="484" y="15" width="146" height="70" rx="4"/></g><rect class="dg-acc" x="10" y="110" width="620" height="44" rx="4"/><rect class="dg-box" x="10" y="166" width="620" height="40" rx="4"/>
<g class="dg-txt"><text x="22" y="40">orders</text><text x="180" y="40">loyalty</text><text x="338" y="40">stock</text><text x="496" y="40">finance</text><text x="22" y="137">shared rules: owner, identifiers, personal data, promises, products only</text><text x="22" y="191">self-service platform: storage, access, checks, catalogue</text></g>
<g class="dg-mut"><text x="22" y="64">daily sales</text><text x="180" y="64">members</text><text x="338" y="64">levels</text><text x="496" y="64">margin</text></g><g class="dg-line"><line x1="82" y1="85" x2="82" y2="110"/><line x1="240" y1="85" x2="240" y2="110"/><line x1="398" y1="85" x2="398" y2="110"/><line x1="557" y1="85" x2="557" y2="110"/></g></svg>'''},
        {'id': 'join', 'title': 'The same question, before and after a shared number',
         'caption': 'From the lab: sales by loyalty level. Without a common identifier the answer is empty, and no error appears.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="jn-t jn-d" class="dg">
<title id="jn-t">Joining two domains</title>
<desc id="jn-d">Orders uses customer C-001. Loyalty uses member 77. Joined directly the result is empty. When loyalty adds customer C-001 beside member 77, the result is gold 51.00 and silver 25.00.</desc>
<g class="dg-box"><rect x="10" y="20" width="140" height="50" rx="4"/><rect x="185" y="20" width="180" height="50" rx="4"/><rect x="10" y="115" width="140" height="50" rx="4"/></g><rect class="dg-acc" x="185" y="115" width="180" height="50" rx="4"/><rect class="dg-warn" x="430" y="20" width="200" height="50" rx="4"/><rect class="dg-acc" x="430" y="115" width="200" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="42">orders: C-001</text><text x="197" y="42">loyalty: 77</text><text x="22" y="137">orders: C-001</text><text x="197" y="137">loyalty: 77, C-001</text><text x="442" y="50">no rows, no error</text><text x="442" y="145">gold 51.00, silver 25.00</text></g>
<g class="dg-mut"><text x="22" y="60">own number</text><text x="197" y="60">own number</text><text x="22" y="155">shared number</text><text x="197" y="155">shared number added</text></g><g class="dg-line"><line x1="150" y1="45" x2="185" y2="45" stroke-dasharray="4 4"/><line x1="365" y1="45" x2="430" y2="45"/><line x1="150" y1="140" x2="185" y2="140"/><line x1="365" y1="140" x2="430" y2="140"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check four data products against shared rules, and make a question between two domains possible.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read the descriptions</strong> in <code>products.py</code> as a stranger. Which product could you use without asking anybody?',
            '<strong>Run</strong> <code>python mesh_lab.py</code>. Which finding would hurt most in real life?',
            '<strong>Explain</strong> why the empty join is more dangerous than an error.',
            '<strong>Add a rule</strong>: a product without a reader for 90 days must be confirmed or retired. Which data would the platform need?',
            '<strong>Argue against a rule</strong>: choose one of the five and explain, as a domain, why it costs too much. What would you suggest instead?',
            '<strong>Write a product description</strong> for a table you know, and let someone from another team read it. What do they ask?',
        ],
        'code': [
            tested('products.py: four products', 'data_mesh/products.py'),
            tested('governance.py: five shared rules', 'data_mesh/governance.py'),
            tested('mesh_lab.py', 'data_mesh/mesh_lab.py', 'data_mesh/mesh_lab'),
            tested('test_mesh.py', 'data_mesh/test_mesh.py'),
        ],
        'verify': ul('Only orders.daily_sales passes at first.', 'The join is empty without the shared number, and gives 5100 and 2500 pence with it.', '3 of 4 sales rows belong to a member.', 'After the repairs there are no open points.'),
        'extend': ul('Generate a catalogue page from the descriptions, with the result of the checks.', 'Let a domain ask for an exception from a rule, with an end date.'),
    },
    'scenarios': [
        {'id': 'sc-fifty-islands', 'title': 'Fifty islands', 'industry': 'Retail', 'kind': 'Shared identifiers', 'context': 'After a reorganisation, every domain owned its data.', 'architecture': 'One account and one storage area per domain.', 'volume': 'Illustrative.', 'problem': 'After a year, no report could combine more than two domains.', 'symptoms': ul('Four customer numbers.', 'Three calendars for "week".'), 'impact': 'Finance rebuilt a central copy in secret.',
         'investigation': ol('Listed things that occur in more than one domain: customer, product, shop, week.'), 'root_cause': 'Ownership had been distributed without any shared agreement.', 'mitigation': 'Mapping tables for the two most important questions.', 'solution': 'Representatives of the domains agreed on four shared identifiers. Products about these things must carry them, and the platform checks it.',
         'steps': ol('List shared things.', 'Choose an owner for each identifier.', 'Add it beside the local one.', 'Check it automatically.'), 'code': tested('A rule for identifiers', 'data_mesh/governance.py'), 'alternatives': ul('A central matching service that issues the numbers.'), 'tradeoffs': 'Domains give up some freedom.', 'validation': 'Answer one question across three domains.', 'monitoring': 'Share of rows that find a partner in joins between domains.',
         'interview': '"Everyone owned their data, and nobody owned the connection."'},
        {'id': 'sc-renamed', 'title': 'A mesh by renaming', 'industry': 'Telecoms', 'kind': 'Organisation', 'context': 'A company declared all 3,000 tables to be data products.', 'architecture': 'Existing warehouse with new labels.', 'volume': 'Illustrative.', 'problem': 'Nothing improved.', 'symptoms': ul('Owners learned of their role from an e-mail.', 'Descriptions were generated and empty of meaning.'), 'impact': 'The word "product" lost its value.',
         'investigation': ol('Asked ten owners how many hours per week they had: none.', 'Looked at use: 180 tables had readers from other domains.'), 'root_cause': 'Labels were changed, and neither time, rights nor goals.', 'mitigation': 'Took the label away from all but 180.', 'solution': 'Twelve real products in the first half year, each with a named person, two hours per week and a user who confirms that it helps.',
         'steps': ol('Find what others really use.', 'Give owners time.', 'Let a user confirm.', 'Add slowly.'), 'code': snippet('Which tables are used by other domains?', '''SELECT t.name, t.domain, count(DISTINCT a.reader_domain) AS other_domains, max(a.read_on) AS last_read
FROM data_table t
JOIN access_log a ON a.table_name = t.name AND a.reader_domain <> t.domain
WHERE a.read_on >= date('now', '-90 days')
GROUP BY t.name, t.domain
ORDER BY other_domains DESC;'''),
         'alternatives': ul('Improve the central team without a mesh.'), 'tradeoffs': 'A small number looks less impressive in a report.', 'validation': 'Users answer: would you miss it?', 'monitoring': 'Products with readers from other domains.', 'interview': '"They had renamed 3,000 tables and changed nobody\'s working day."'},
        {'id': 'sc-tmp', 'title': 'The margin that hung on an upload', 'industry': 'Retail', 'kind': 'Dependencies', 'context': 'A margin report was one of the most-read products.', 'architecture': 'Finance product that reads orders and a cost table.', 'volume': 'Illustrative.', 'problem': 'One morning the margin was 100%.', 'symptoms': ul('Cost was zero for all articles.'), 'impact': 'Wrong prices were nearly approved.',
         'investigation': ol('Followed the cost to a table "tmp.cost_upload", filled by hand from a spreadsheet.'), 'root_cause': 'An important product depended on data that nobody had promised.', 'mitigation': 'Restored the last upload.', 'solution': 'Cost became a product of its own, with an owner, a check for zero and a promise. The platform refuses products that read anything else.', 'steps': ol('List what each product reads.', 'Mark what is not a product.', 'Make it one, or remove it.', 'Check new dependencies.'),
         'code': tested('Read only from products', 'data_mesh/governance.py'), 'alternatives': ul('Allow it inside a domain, and forbid it across domains.'), 'tradeoffs': 'More small products to look after.', 'validation': 'Stop the upload in a test: who notices, and when?', 'monitoring': 'Dependencies on things that are not products.', 'interview': '"The best-read report in the company stood on somebody\'s spreadsheet."'},
    ],
    'questions': [
        Q(1, 'E', 'principles', 'Conceptual', 'Name the four principles of data mesh.', 'Who, what, with what, how together?', 'Domain ownership, data as a product, a self-service platform, and federated, automated governance.', 'They support each other.', 'None needed.', 'Naming a tool.', 'Own, offer, enable, agree.'),
        Q(2, 'E', 'product', 'Multiple choice', 'Which of these is closest to a data product?', 'Usable by a stranger.', 'A described table with an owner, a key, a freshness promise and a notice before changes.', 'Others can use it without asking.', 'None needed.', 'Choosing any table with a good name.', 'Found, understood, trusted, used.', '#concepts',
          options=['A folder of raw files', 'A dashboard', 'A described table with an owner, a key, a freshness promise and a notice before changes', 'A copy of the order database'], answer=2),
        Q(3, 'E', 'domain', 'Conceptual', 'Why should the stock domain own stock data, and not a central team?', 'Who knows?', 'It knows what the values mean, notices errors first and can repair them at the source.', 'Knowledge and responsibility are in one place.', 'A central team can support it.', 'Believing that ownership means running servers.', 'Those who know it look after it.'),
        Q(4, 'E', 'federated', 'Conceptual', 'What does "federated governance" mean?', 'Together, few, automatic.', 'The domains agree together on a small number of rules that apply to all, and decide everything else themselves. The platform checks the rules.', 'It lies between central control and no control.', 'None needed.', 'One committee that approves every table.', 'Few shared rules, the rest is local.'),
        Q(5, 'I', 'empty', 'Debugging', 'A join between two data products returns no rows and no error. What do you check?', 'Do the keys mean the same?', 'Whether both columns identify the same thing in the same form: customer number or member number, text or number, leading zeros. Compare a few values and measure the share of matches.', 'A join cannot know what the values mean.', 'A mapping '
          'table, until both have the shared number.', 'Concluding that there is no data.', 'Empty can mean "different languages".', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'sales(customer_id, pence) and members(customer_id, level). Give sales by level, including sales without a member.', 'Outer join.', "SELECT coalesce(m.level, 'no member') AS level, sum(s.pence) AS pence\nFROM sales s\nLEFT JOIN members m ON m.customer_id = s.customer_id\nGROUP BY coalesce(m.level, 'no member')\nORDER BY level;", 'The total still equals all sales.', 'Report the share '
          'without a partner separately.', 'An inner join, after which the total is too small without a note.', 'Show what did not match.', '#lab', output='For the lab: gold 5100, no member 900, silver 2500.'),
        Q(7, 'I', 'coding', 'Coding', 'products maps a name to {"uses": [...]}. Return each product with the things it uses that are not products.', 'Membership.', "def loose(products):\n    return {n: bad for n, p in products.items() if (bad := [u for u in p['uses'] if u not in products])}", 'Only products with a problem appear.', 'An anti-join in SQL.', 'Trusting names such as tmp as the only sign.', 'Depend only on what someone '
          'has promised.', '#lab', output="loose({'a': {'uses': ['b', 'tmp.x']}, 'b': {'uses': []}}) returns {'a': ['tmp.x']}."),
        Q(8, 'I', 'rules', 'Scenario', 'A domain suggests that all domains should use the same names for their internal tables. Does that belong in the shared rules?', 'Does it affect others?', 'No, if the tables are internal. Shared rules cover what others see or what protects people: identifiers, personal data, owners, promises. Each additional rule costs all the domains time.', 'Few '
          'rules are followed, many are avoided.', 'Offer it as a recommendation with an example.', 'Collecting good ideas as rules.', 'Share what connects or protects.', '#concepts'),
        Q(9, 'A', 'ready', 'Scenario', 'A company with six domains, one data team and no engineers in the domains wants a data mesh. What do you advise?', 'Bottleneck and people.', 'Not now. Improve the central team: owners in the domains for meaning, descriptions and promises for the ten most-used tables, and a shared customer number. These are useful parts of the idea without the '
          'cost. Look again when the team becomes the bottleneck and the domains have people.', 'A mesh moves work to people who must exist.', 'One pilot domain with an engineer on loan.', 'Copying the structure of a much larger company.', 'Take the ideas, not the structure.', '#decision'),
        Q(10, 'A', 'owner-time', 'Scenario', 'A domain manager says: "My people have no time for data products." How do you answer?', 'What do they get?', 'Show what it costs them today: questions, errors and repairs because of misunderstood data. Offer a platform that takes over most of the work, agree on a fixed number of hours for one product, and have it counted among their goals. If nobody '
          'grants the time, do not call them owners.', 'Ownership without time is only a name.', 'Start with a domain that wants it.', 'Announcing the role by e-mail.', 'Time and recognition, or no ownership.', '#concepts'),
        Q(11, 'A', 'change', 'Architecture design', 'Orders wants to split one product column into two. How should the mesh support this?', 'Readers first.', 'The catalogue shows the readers from access data. Orders publishes a second version with both columns beside the first, announces an end date, the platform shows who still reads the old one, and it is removed when nobody is left or the date '
          'has passed with a final warning.', 'Readers need time and a list is needed to inform them.', 'Keep the old column as a calculated one.', 'Changing it at night.', 'New version, visible readers, end date.', '#lab'),
        Q(12, 'A', 'central', 'Technology selection', 'Which parts would you keep central in a mesh of 50 domains, and why?', 'Once for all.', 'The platform (storage, access, checks, catalogue), identity and login, shared identifiers with the customer index, reference data such as countries and calendars, and the process for agreeing on rules. Each would be costly or dangerous '
          'if done 50 times.', 'Distributing knowledge does not mean distributing everything.', 'Give a shared identifier to the domain that knows it best.', 'Letting every domain run its own cluster.', 'Central where sameness is the benefit.', '#concepts'),
        Q(13, 'X', 'cross', 'Architecture design', 'Who owns a data set that combines orders, loyalty and returns into one view of the customer?', 'Not everybody.', 'A team that has a reason to look after it: often the domain with the main use, such as customer service or marketing, or a separate domain "customer". It reads the three products, has its own owner and promises, and changes nothing '
          'in the sources. Errors in the sources go back to their owners.', 'A combined product is a product too.', 'A temporary team with an end date, if the need is unclear.', 'Giving it to the platform team by default.', 'Whoever needs it most owns the combination.', '#concepts'),
        Q(14, 'X', 'measure', 'Open-ended', 'After a year, how would you judge whether the mesh was a success?', 'Compared with before.', 'Time from a question to an answer, especially across domains. Products used by others, and share of kept promises. Number of secret copies. Effort in the domains. And the same for the time before. I would not count products or domains "on '
          'board". Ask five users what has become easier.', 'The aim is better use of data, not a structure.', 'Follow three real questions from start to finish.', 'Counting labels.', 'Faster, trusted answers across domains.', '#scenarios'),
        Q(15, 'X', 'critique', 'Open-ended', 'What is the strongest argument against data mesh, and how would you answer it?', 'Take it seriously.', 'That it spreads a scarce skill over many teams, multiplies effort and leaves the connections without an owner. The answer is: yes, if you only distribute. It is worth it only if the variety of domains is the bottleneck, the platform really takes '
          'work away, and shared rules exist from the beginning. Otherwise a central team is better.', 'An argument with conditions helps more than a belief.', 'Mixed forms: some domains independent, others served centrally.', 'Defending the idea as such.', 'Right if you only distribute, wrong if you also connect.', '#concepts'),
    ],
    'mistakes': [
        M('Ownership by e-mail', 'It can be done in a day.', 'Owners without time or knowledge.', 'A person, hours and goals.', 'None.'),
        M('Distribution without shared identifiers', 'Every domain is free.', 'Joins without rows.', 'Agree on them before the second domain.', 'Things that occur in only one domain.'),
        M('Calling every table a product', 'It looks like progress.', 'The word means nothing.', 'Only what others use and somebody promises.', 'None.'),
        M('Too many shared rules', 'Each one seems sensible.', 'Domains avoid the platform.', 'Only what connects or protects.', 'Rules that the law requires.')],
    'decision': {'intro': 'Who should decide?', 'rows': [
        ('How a domain cleans its data', 'The domain', 'Nobody else sees it.'),
        ('The customer number', 'All domains together', 'It connects them.'),
        ('Marking of personal data', 'All together, checked by the platform', 'It protects people.'),
        ('Storage technology', 'The platform team', 'Once for everybody.'),
        ('Content of a combined view', 'The domain that needs it most', 'It becomes the owner.')]},
    'assessment': {
        'quiz': [
            Z('Principles', 'Which is NOT a principle of data mesh?', ['One central team builds all pipelines', 'Domains own their data', 'Data is a product', 'Governance is shared and automated'], 'This is what it tries to replace.'),
            Z('Join', 'Why was the first join in the lab empty?', ['Each domain used its own customer number', 'There were no sales', 'The tables were too old', 'Access was missing'], 'Different numbers for the same people.'),
            Z('Rule', 'Which finding did finance.margin have?', ['It read a table that is not a product', 'It had no owner', 'It was too old', 'It hid personal data'], 'tmp.cost_upload was nobody\'s promise.'),
            Z('Declared', 'How does the lab notice an e-mail column that the description does not mention?', ['It looks at the real table', 'It asks the owner', 'It reads the description twice', 'It cannot notice it'], 'Rules run on the data, not on paper.'),
            Z('Ready', 'When does a mesh make most sense?', ['Many different domains, and a central team that cannot keep up', 'Few domains and no engineers', 'One small company', 'When storage is too expensive'], 'It solves a problem of scale and variety.'),
            Z('Start', 'What is a good first step?', ['Two domains and one question that needs both', 'All domains at once', 'A new name for all tables', 'A tool for everybody'], 'One real example, then the next.')],
        'assignment': '<p>Choose three domains of an organisation you know. Describe one data product for each, with owner, purpose, key, promises and personal data, and build small tables for them. Agree on at most five shared rules and check them with code. Answer one question that needs two domains, with the share of rows that '
                      'found a partner. Then write half a page: is this organisation ready for a mesh?</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: descriptions a stranger can use 3, rules as code 3, question across domains 2, honest readiness 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Own, offer, enable, agree.', 'A product can be used without a call.', 'Share what connects or protects.', 'No common number, no answer.', 'Start with two domains.'],
        'terms': [('Domain', 'A part of the business with its own knowledge.'), ('Data product', 'Data offered with an owner and promises.'), ('Self-service platform', 'Takes the technical work away.'), ('Federated governance', 'Few shared rules, agreed and checked.'), ('Shared identifier', 'One number for one thing in all domains.')],
        'configs': [('Description', 'owner, purpose, key, personal data, freshness, uses', 'The minimum'), ('Shared rules', 'about five', 'As code'), ('First stage', 'two domains, one question', 'Then the third')],
        'practices': ['Check rules on the real table.', 'State the share of matches.', 'Retire products without readers.'],
        'talking': ['Nobody owned the connection.', 'They renamed 3,000 tables and changed nobody\'s working day.', 'The best-read report stood on somebody\'s spreadsheet.']},
    'references': [
        {'title': 'Data Mesh Principles and Logical Architecture (Zhamak Dehghani)', 'url': 'https://martinfowler.com/articles/data-mesh-principles.html', 'version': '2020', 'note': 'The four principles in the words of their author.'},
        {'title': 'How to Move Beyond a Monolithic Data Lake to a Distributed Data Mesh', 'url': 'https://martinfowler.com/articles/data-monolith-to-mesh.html', 'version': '2019', 'note': 'The article that introduced the idea.'},
        {'title': 'Open Data Product Specification (Linux Foundation)', 'url': 'https://opendataproducts.org/', 'version': 'current', 'note': 'A vendor-neutral way to describe data products in a file.'}],
}
