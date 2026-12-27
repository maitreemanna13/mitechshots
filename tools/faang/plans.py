"""Rounds, mock interview plans, roadmaps, quick revision and the readiness self-assessment. All tasks link through registry ids."""
import html
import re

DSA_TOPICS = [  # topic, learn, go deeper
    ('Algorithm complexity', ['dsag:complexity'], ['dsa:complexity', 'dsa:cost-model']),
    ('Arrays and strings', ['dsag:arrays', 'dsag:strings'], ['dsa:arrays', 'dsa:strings']),
    ('Hashing', ['dsag:hashing'], ['dsa:hashing']),
    ('Searching and sorting', ['dsag:binary-search', 'dsag:sorting'], ['dsa:searching', 'dsa:sorting']),
    ('Sliding window and two pointers', ['dsag:two-pointers'], ['dsa:window-pointers']),
    ('Linked lists, stacks and queues', ['dsag:linked-lists', 'dsag:stacks-queues'], ['dsa:lists-stacks-queues']),
    ('Heaps', ['dsa:heaps'], ['dsa:stacks-heaps']),
    ('Trees', ['dsag:trees'], ['dsa:trees']),
    ('Graphs', ['dsag:graphs'], ['dsa:graphs']),
    ('Recursion and backtracking', ['dsag:recursion', 'dsag:backtracking'], ['dsa:recursion', 'dsa:backtracking-problems']),
    ('Dynamic programming and greedy', ['dsag:dp'], ['dsa:dp-greedy']),
    ('Distributed algorithms', ['dsa:partitioning', 'dsa:skew'], ['dsa:aggregation-topk', 'dsa:joins', 'dsa:sketches']),
    ('Production data engineering coding', ['dsa:three-ways-windows'], ['dsa:scenarios-batch', 'dsa:scenarios-quality']),
]

SD_FOUNDATIONS = [
    ('Method and requirements', ['sd:sd-intro', 'sd:sd-iv-method']),
    ('Capacity estimation', ['sd:sd-capacity', 'sd:sd-iv-capacity']),
    ('Networking and load balancing', ['sd:sd-networking', 'sd:sd-load-balancing']),
    ('Caching', ['sd:sd-caching']),
    ('Databases and storage', ['sd:sd-databases', 'sd:sd-storage-internals', 'sd:sd-storage-arch']),
    ('Partitioning, replication and consistency', ['sd:sd-replication', 'sd:sd-cap']),
    ('Messaging', ['sd:sd-messaging']),
    ('Security and observability', ['sd:sd-security', 'sd:sd-observability']),
    ('Cloud and AI architecture', ['sd:sd-cloud-aws', 'sd:sd-cloud-multi', 'sd:sd-ai-rag']),
    ('Production troubleshooting', ['sd:sd-iv-trouble-services', 'sd:sd-iv-trouble-data']),
]

DE_DEPTH = [  # area, learn, practise
    ('Spark internals', ['page:spark-execution', 'page:spark-shuffle', 'page:spark-memory', 'page:spark-catalyst'], ['page:spark-interview', 'deq:spark']),
    ('Spark performance', ['page:spark-skew', 'page:spark-joins', 'page:spark-sizing'], ['page:spark-ui', 'page:spark-tune-1tb']),
    ('PySpark', ['page:spark-windows'], ['page:spark-practice-adv', 'page:pyspark-quiz']),
    ('Databricks', ['page:dbx-architecture', 'page:dbx-uc'], ['page:dbx-interview', 'page:dbx-dep']),
    ('Kafka', ['sk:kafka-internals', 'sk:kafka-semantics', 'sk:kafka-partitioning'], ['deq:streaming', 'page:kafka-quiz']),
    ('Streaming', ['sa:choose', 'sa:guarantees', 'sk:watermarks'], ['si:senior', 'st:find']),
    ('Kinesis and AWS', ['sk:kinesis', 'aws:de-services'], ['deq:aws', 'page:aws-quiz']),
    ('ETL frameworks and incremental load', ['inc:cdc', 'inc:merge', 'inc:backfill'], ['deq:pipelines', 'page:spark-metadata-etl']),
    ('Data modelling', ['dwh:schema', 'dwh:scd', 'dmc:method'], ['dwh:modelling-faq', 'dm:faq']),
    ('Lakehouse architecture', ['dap:platforms', 'dap:medallion', 'da:impl-lakehouse'], ['dap:faq', 'page:arch-quiz']),
    ('Data quality and governance', ['da:quality', 'da:governance', 'da:lineage'], ['deq:governance', 'page:spark-dq']),
    ('Distributed processing', ['dsa:partitioning', 'dsa:skew', 'dsa:joins'], ['dsa:scenarios-batch', 'dsa:scenarios-streaming']),
]

ROUNDS = [  # title, covers, prepare-with ids, tips
    ('Coding and DSA', 'Problem clarification, brute force, optimised solution, complexity, edge cases, clean code and testing under time.',
     ['dsa:method', 'dsa:patterns', 'fg:essentials', 'dsa:mock-1', 'pyx:merge-intervals'],
     ['Restate the problem and confirm inputs, outputs and constraints before coding.', 'Say the brute force and its cost first; it shows you can always deliver something.',
      'Name the pattern and why it fits; write clean code with clear names.', 'Test with your own examples, including an empty input and a duplicate; state time and space.']),
    ('SQL and analytical thinking', 'Joins, aggregation, windows, CTEs, top-N, gaps and islands, running totals, deduplication, SCD Type 2, reconciliation and plans.',
     ['fg:sql', 'sqli:windows', 'sqlq:gaps-and-islands-consecutive-days', 'sqlq:top-n-per-group-with-ties', 'sqli:performance'],
     ['Ask for the grain of each table and the metric definition.', 'Check join cardinality before aggregating (fan-out double counts).',
      'Say how NULLs, duplicates and time zones are handled.', 'Read the query plan when asked about performance; know when an index helps.']),
    ('Data engineering technical depth', 'Spark internals, PySpark, Databricks, Kafka, streaming, AWS, ETL frameworks, modelling, lakehouse, quality and performance.',
     ['page:spark-interview', 'deq:streaming', 'page:dbx-interview', 'deq:aws', 'deq:pipelines'],
     ['Explain how things work underneath (shuffle, partitions, offsets), not only how to call an API.', 'Tie answers to production: failure modes, monitoring and cost.',
      'Use one real project to illustrate several answers.']),
    ('System design', 'Requirements, estimation, high-level and low-level design, database choice, distributed systems, scalability, reliability, security, cost and trade-offs.',
     ['sd:sd-iv-method', 'sd:sd-capacity', 'sd:sd-case-url-shortener', 'sd:sd-case-news-feed', 'sd:sd-iv-patterns'],
     ['Clarify and pick the two or three requirements that drive the design.', 'Draw a working end-to-end design before optimising.',
      'Go deep where the requirements bite; discuss failure, security and cost.', 'Close with trade-offs and how the design evolves at 10x.']),
    ('Data engineering system design', 'Lakehouse, fraud detection, CDC, metadata-driven pipelines, streaming analytics, Customer 360, quality, lineage, migration, feature stores, risk reporting, multi-region.',
     ['desd:method', 'sd:sd-case-cdc-framework', 'sd:sd-case-fraud', 'sd:sd-case-batch-1tb', 'sd:sd-case-risk-reporting'],
     ['Start from consumers and freshness needs, then work back to ingestion.', 'Cover correctness: ordering, idempotency, late data, reconciliation.',
      'Discuss governance, lineage and cost as first-class requirements.']),
    ('Behavioural and leadership', 'Ownership, leadership, conflict, failure, pressure, ambiguity, stakeholders, mentoring, innovation, decisions, collaboration and customer focus.',
     ['fg:star', 'fg:stories', 'fg:bq', 'fg:lp', 'fg:scenarios'],
     ['Prepare eight to ten true stories and map each to several themes.', 'Make your own actions explicit: say "I", and give numbers where you can.',
      'Expect follow-ups that test depth: what you would do differently, what the data showed, who disagreed.']),
]

READINESS = [  # text, optional registry id to open
    ('I can solve most **FAANG Essentials** problems within the time box without hints.', 'fg:essentials'),
    ('I can explain time and space complexity for every solution I write.', 'dsag:complexity'),
    ('I can write window-function, top-N and gaps-and-islands SQL from memory.', 'fg:sql'),
    ('I can run a 45-minute system design using the method, including estimates.', 'sd:sd-iv-method'),
    ('I have worked at least three full case studies on paper before reading them.', 'sd:sd-case-url-shortener'),
    ('I can explain CAP, replication versus backup, and exactly-once boundaries correctly.', 'sd:sd-iv-cheatsheets'),
    ('I have eight to ten STAR stories written down, each mapped to several themes.', 'fg:stories'),
    ('I have done at least three timed mock interviews and reviewed them honestly.', 'fg:mocks'),
    ('I have read my target company\'s official hiring guidance.', 'fg:companies'),
    ('I have rated myself on the readiness self-assessment and planned my weakest areas.', 'fg:readiness'),
]

# ---------------------------------------------------------------- mock interview plans
# id, title, role, difficulty, minutes, questions (ids), time plan, hints, criteria, follow-ups
MOCKS = [
    ('coding-1', 'Coding: arrays and hashing warm-up', 'Software and data engineers', 'Medium', 45, ['p:arr-03', 'p:win-01'],
     [('Clarify and examples', 5), ('Problem 1', 18), ('Problem 2', 18), ('Wrap-up', 4)],
     ['Prefix sums turn "subarray totals" into lookups.', 'A window grows on the right and shrinks on the left when it becomes invalid.'],
     ['Correct and tested solutions', 'Brute force stated first', 'Complexity explained', 'Clear communication throughout'],
     ['What if the input does not fit in memory?', 'How would you test this with property-based tests?']),
    ('coding-2', 'Coding: graphs and heaps', 'Software and data engineers', 'Hard', 60, ['p:grf-01', 'p:hep-02'],
     [('Clarify', 5), ('Problem 1', 22), ('Problem 2', 28), ('Wrap-up', 5)],
     ['Count incoming edges; a queue of zero-in-degree nodes gives an order.', 'A heap keyed by the next value from each sorted input.'],
     ['Cycle detection handled', 'Heap invariants explained', 'Edge cases: empty inputs, duplicates'], ['How does this change if the files live on object storage?']),
    ('coding-3', 'Coding: full timed mock from the DSA track', 'Software and data engineers', 'Medium to hard', 45, ['dsa:mock-1', 'dsa:mock-6'],
     [('Follow the timings inside each mock', 45)], ['Use the hints in each mock only after ten minutes stuck.'],
     ['As listed in each mock'], ['As listed in each mock']),
    ('sql-1', 'SQL: windows and ranking', 'Data engineers and analysts', 'Medium', 45,
     ['sqlx:top-earner-per-department', 'sqlq:top-n-per-group-with-ties', 'sqlx:running-total-by-day'],
     [('Clarify grain and metric', 5), ('Question 1', 12), ('Question 2', 12), ('Question 3', 12), ('Wrap-up', 4)],
     ['Rank inside a partition, then filter in an outer query.', 'Decide how ties are handled before choosing ROW_NUMBER, RANK or DENSE_RANK.'],
     ['Correct results including ties', 'Grain and NULL handling stated', 'Readable CTEs'], ['How would this query behave on a billion rows?']),
    ('sql-2', 'SQL: advanced analytics', 'Senior data engineers', 'Hard', 45,
     ['sqlx:login-streaks', 'sqlq:join-fan-out-double-counting', 'sqlq:sargable-predicates-and-indexes'],
     [('Clarify', 5), ('Streaks', 15), ('Fan-out', 12), ('Performance', 10), ('Wrap-up', 3)],
     ['Date minus row number is constant inside a streak.', 'Aggregate before joining to avoid double counting.'],
     ['Correct islands', 'Fan-out explained', 'Index use explained'], ['How would you reconcile this result with the source system?']),
    ('python-1', 'Python: data processing', 'Data engineers', 'Medium', 45, ['pyx:dedupe-latest-record', 'pyx:sessionize-events'],
     [('Clarify', 5), ('Exercise 1', 17), ('Exercise 2', 18), ('Wrap-up', 5)],
     ['Keep the latest record per key in a dictionary.', 'A new session starts when the gap exceeds the timeout.'],
     ['Passes the browser tests', 'Handles empty and unsorted input', 'Idiomatic Python'], ['How would you do this in PySpark?']),
    ('de-1', 'Data engineering technical interview', 'Data engineers', 'Medium to hard', 60, ['deq:spark', 'page:spark-skew', 'deq:streaming', 'sd:q15'],
     [('Spark internals', 20), ('Performance case', 15), ('Streaming and Kafka', 20), ('Questions for the interviewer', 5)],
     ['Describe what happens in a shuffle before tuning advice.', 'Ordering in Kafka is per partition.'],
     ['Explains mechanisms, not only settings', 'Connects to production incidents', 'Correct on watermarks and exactly-once'],
     ['A job is slow only on Mondays. Where do you look?']),
    ('hld-1', 'High-level design: URL shortener', 'Software engineers', 'Intermediate', 45, ['sd:m01', 'sd:sd-case-url-shortener'],
     [('Clarify and estimate', 10), ('API and data model', 7), ('High-level design', 12), ('Deep dive', 12), ('Wrap-up', 4)],
     ['Reads dominate: cache and CDN.', 'Allocate id ranges so servers never collide.'],
     ['Numbers with units', 'Id generation trade-offs', 'Analytics kept off the redirect path'], ['How do you stop abuse?']),
    ('hld-2', 'High-level design: news feed', 'Senior software engineers', 'Advanced', 60, ['sd:sd-case-news-feed'],
     [('Clarify and estimate', 10), ('Design', 15), ('Fan-out deep dive', 20), ('Failures and trade-offs', 15)],
     ['Push for ordinary accounts, pull for very large ones.'], ['Celebrity problem handled', 'Ranking and caching discussed'],
     ['How do you backfill a feed for a new follower?']),
    ('lld-1', 'Low-level design: parking lot and LRU cache', 'Software engineers', 'Intermediate', 45, ['sd:lld-01', 'sd:lld-04'],
     [('Requirements and entities', 10), ('Classes and interfaces', 15), ('Code a core method', 15), ('Extensions', 5)],
     ['Start with entities and responsibilities, then patterns.'], ['Clear responsibilities', 'Tested core logic', 'Thread safety discussed'],
     ['How would you add reservations?']),
    ('desd-1', 'Data engineering system design: CDC platform', 'Senior data engineers', 'Expert', 60, ['sd:m03', 'sd:sd-case-cdc-framework'],
     [('Clarify', 8), ('Architecture', 15), ('Correctness deep dive', 20), ('Operations and cost', 12), ('Wrap-up', 5)],
     ['Order per key, guard MERGEs with the source sequence.'], ['Deletes, ordering, reconciliation covered', 'Cross-table consistency discussed'],
     ['How would auditors verify completeness?']),
    ('beh-1', 'Behavioural loop', 'All roles', 'All levels', 45, ['fg:bq', 'fg:stories'],
     [('Four questions, about ten minutes each', 40), ('Your questions', 5)],
     ['Pick questions from different themes in the bank.'], ['Specific, true stories', 'Own actions clear', 'Results quantified', 'Reflection'],
     ['What would you do differently?']),
    ('staff-1', 'Staff and principal architecture interview', 'Staff and principal engineers', 'Expert', 60, ['fg:scenarios', 'sd:sd-case-risk-reporting'],
     [('Scenario framing', 10), ('Options and trade-offs', 20), ('Organisation and rollout', 20), ('Risks and summary', 10)],
     ['Lead with the decision and the criteria, then the options.'], ['Business framing', 'Quantified trade-offs', 'Migration and people plan'],
     ['What would make you reverse this decision?']),
    ('em-1', 'Engineering manager interview', 'Engineering managers', 'Advanced', 60, ['fg:bq', 'fg:scenarios', 'page:rm-dem'],
     [('People and delivery stories', 25), ('Technical design discussion', 25), ('Your questions', 10)],
     ['Prepare stories on hiring, underperformance, conflict and delivery under pressure.'],
     ['People judgement', 'Delivery and prioritisation', 'Enough technical depth to guide design'], ['How do you measure your team\'s health?']),
]

# ---------------------------------------------------------------- roadmaps: every row links to existing material
ROADMAPS = [
    ('15', '15-day rapid preparation', 'For experienced engineers with interviews in two weeks: high-priority patterns, SQL, design essentials, behavioural and mocks.', 'Day', [
        ('1', 'Method and complexity', ['dsa:method', 'dsag:complexity', 'p:arr-01']),
        ('2', 'Hashing and prefix sums', ['p:arr-03', 'p:arr-05', 'p:arr-06']),
        ('3', 'Sliding window and intervals', ['p:win-01', 'p:win-04', 'p:win-05']),
        ('4', 'SQL windows and ranking', ['sqli:windows', 'sqlq:top-n-per-group-with-ties', 'sqlx:running-total-by-day']),
        ('5', 'Search, heaps and stacks', ['p:srt-02', 'p:hep-01', 'p:stk-03']),
        ('6', 'Graphs and trees', ['p:grf-01', 'p:grf-05', 'p:tre-05']),
        ('7', 'Dynamic programming', ['p:dp-01', 'p:dp-04', 'dsa:mock-1']),
        ('8', 'System design method and estimation', ['sd:sd-iv-method', 'sd:sd-capacity', 'sd:sd-iv-cheatsheets']),
        ('9', 'Caching, databases and consistency', ['sd:sd-caching', 'sd:sd-databases', 'sd:sd-cap']),
        ('10', 'Case study: URL shortener (timed)', ['sd:sd-case-url-shortener', 'sd:m01']),
        ('11', 'Case study: news feed or data design', ['sd:sd-case-news-feed', 'sd:sd-case-cdc-framework']),
        ('12', 'Behavioural stories', ['fg:star', 'fg:stories', 'fg:bq']),
        ('13', 'Company preparation', ['fg:companies', 'fg:lp']),
        ('14', 'Mock interviews', ['fg:mocks', 'dsa:mock-6']),
        ('15', 'Light revision and readiness', ['fg:revision', 'fg:readiness']),
    ]),
    ('30', '30-day FAANG preparation', 'DSA fundamentals and patterns, SQL and Python, system design, distributed systems, company preparation, behavioural and weekly mocks.', 'Day', [
        ('1', 'Method and complexity', ['dsa:method', 'dsag:complexity']), ('2', 'Arrays', ['dsag:arrays', 'p:arr-01', 'p:arr-08']),
        ('3', 'Hashing', ['dsag:hashing', 'p:arr-05', 'p:arr-06']), ('4', 'Prefix sums', ['dsa:arrays', 'p:arr-03', 'p:arr-04']),
        ('5', 'Two pointers', ['dsag:two-pointers', 'p:arr-02', 'p:win-05']), ('6', 'Sliding window', ['p:win-01', 'p:win-02']),
        ('7', 'Weekly mock 1', ['dsa:mock-1', 'fg:readiness']), ('8', 'Binary search', ['dsag:binary-search', 'p:srt-01', 'p:srt-02']),
        ('9', 'Stacks and heaps', ['p:stk-02', 'p:stk-03', 'p:hep-01']), ('10', 'Trees', ['dsag:trees', 'p:tre-04', 'p:tre-05']),
        ('11', 'Graphs', ['dsag:graphs', 'p:grf-01', 'p:grf-04']), ('12', 'Backtracking', ['dsag:backtracking', 'p:rec-01', 'p:rec-05']),
        ('13', 'Dynamic programming', ['dsag:dp', 'p:dp-04', 'p:dp-06']), ('14', 'Weekly mock 2', ['dsa:mock-3', 'sql-mock']),
        ('15', 'SQL foundations', ['sqli:joins', 'sqli:aggregation', 'sqlx:customers-without-orders']),
        ('16', 'SQL windows', ['sqli:windows', 'sqlq:row-number-vs-rank-vs-dense-rank', 'sqlx:top-earner-per-department']),
        ('17', 'SQL advanced', ['sqlq:gaps-and-islands-consecutive-days', 'sqlx:login-streaks', 'sqli:performance']),
        ('18', 'Python for interviews', ['pyx:dedupe-latest-record', 'pyx:sessionize-events', 'pyr:data-structures']),
        ('19', 'System design method', ['sd:sd-iv-method', 'sd:sd-capacity']), ('20', 'Caching and databases', ['sd:sd-caching', 'sd:sd-databases']),
        ('21', 'Weekly mock 3', ['sd:m01', 'fg:readiness']), ('22', 'Distributed systems', ['sd:sd-cap', 'sd:sd-replication', 'sd:sd-messaging']),
        ('23', 'Reliability and transactions', ['sd:sd-reliability', 'sd:sd-dist-transactions']),
        ('24', 'Case: rate limiter', ['sd:sd-case-rate-limiter']), ('25', 'Case: chat', ['sd:sd-case-chat']),
        ('26', 'Case: a data design', ['sd:sd-case-batch-1tb', 'sd:sd-case-fraud']),
        ('27', 'Behavioural stories', ['fg:star', 'fg:stories', 'fg:bq']), ('28', 'Company preparation', ['fg:companies', 'fg:lp']),
        ('29', 'Weekly mock 4', ['fg:mocks']), ('30', 'Revision and readiness', ['fg:revision', 'fg:readiness']),
    ]),
    ('60', '60-day comprehensive preparation', 'Advanced DSA, advanced SQL, Python, HLD and LLD, distributed systems, data engineering architecture, troubleshooting, company preparation and several mocks.', 'Days', [
        ('1–3', 'Method, complexity, arrays and hashing', ['dsa:method', 'dsa:complexity', 'dsa:hashing', 'p:arr-01', 'p:arr-03']),
        ('4–6', 'Windows, pointers, intervals', ['dsa:window-pointers', 'p:win-02', 'p:win-03', 'p:win-04']),
        ('7–9', 'Search, sorting, selection', ['dsa:searching', 'dsa:sorting', 'p:srt-03', 'p:srt-04']),
        ('10–12', 'Stacks, heaps, caches', ['dsa:heaps', 'p:stk-01', 'p:hep-02', 'p:cac-01']),
        ('13–15', 'Trees and graphs', ['dsa:trees', 'dsa:graphs', 'p:tre-01', 'p:grf-02', 'p:grf-06']),
        ('16–18', 'Recursion and DP', ['dsa:dp-greedy', 'p:rec-04', 'p:dp-03', 'p:dp-09']),
        ('19–21', 'Mocks and review', ['dsa:mock-4', 'dsa:mock-8', 'fg:readiness']),
        ('22–24', 'Advanced SQL', ['asql:windows', 'asql:recursive', 'sqlq:gaps-and-islands-consecutive-days', 'sqli:puzzles']),
        ('25–26', 'SQL performance and modelling', ['asql:performance', 'dwh:scd', 'dwh:schema']),
        ('27–28', 'Python coding', ['pyx:merge-intervals', 'pyx:flatten-json', 'pyr:advanced', 'page:py-concurrency']),
        ('29–31', 'HLD foundations', ['sd:sd-capacity', 'sd:sd-load-balancing', 'sd:sd-caching', 'sd:sd-api-design']),
        ('32–34', 'Distributed systems', ['sd:sd-cap', 'sd:sd-replication', 'sd:sd-consensus', 'sd:sd-dist-transactions']),
        ('35–37', 'HLD case studies', ['sd:sd-case-url-shortener', 'sd:sd-case-news-feed', 'sd:sd-case-ticket-booking']),
        ('38–40', 'Low-level design', ['sd:sd-oo-design', 'sd:sd-patterns-behavioural', 'sd:lld-01', 'sd:lld-04']),
        ('41–43', 'Data engineering architecture', ['sd:sd-de-platform', 'sd:sd-de-ingestion', 'sd:sd-de-streaming', 'sd:sd-de-lakehouse']),
        ('44–46', 'Data engineering case studies', ['sd:sd-case-cdc-framework', 'sd:sd-case-fraud', 'sd:sd-case-batch-1tb']),
        ('47–49', 'Production troubleshooting', ['sd:sd-iv-trouble-services', 'sd:sd-iv-trouble-data', 'st:find', 'page:challenges']),
        ('50–52', 'Company preparation', ['fg:companies', 'fg:lp', 'fg:roles']),
        ('53–56', 'Behavioural', ['fg:star', 'fg:stories', 'fg:bq']),
        ('57–60', 'Mock interviews and readiness', ['fg:mocks', 'sd:m02', 'fg:readiness']),
    ]),
    ('90', '90-day staff and principal preparation', 'Advanced distributed systems, enterprise and data platform architecture, cloud, reliability, governance, cost, migration, leadership and architecture mocks.', 'Week', [
        ('1', 'Coding refresh (still assessed at senior levels)', ['fg:essentials', 'dsa:mock-6']),
        ('2', 'Distributed systems foundations', ['sd:sd-dist-fundamentals', 'sd:sd-cap', 'sd:sd-replication']),
        ('3', 'Consensus, transactions, reliability', ['sd:sd-consensus', 'sd:sd-dist-transactions', 'sd:sd-reliability']),
        ('4', 'Storage and data platform internals', ['sd:sd-storage-internals', 'dsa:btree-lsm', 'dsa:execution']),
        ('5', 'Enterprise data architecture', ['da:selection', 'dap:platforms', 'da:impl-lakehouse', 'da:impl-mesh']),
        ('6', 'Data platform design', ['sd:sd-de-platform', 'sd:sd-de-lakehouse', 'sd:sd-case-cdc-framework']),
        ('7', 'Cloud architecture', ['sd:sd-cloud-aws', 'sd:sd-cloud-multi', 'sd:sd-cloud-deploy']),
        ('8', 'Scalability, reliability and DR', ['sd:sd-de-security-dr', 'sd:q26', 'awsm:dr']),
        ('9', 'Governance, security and compliance', ['sd:sd-de-governance', 'da:governance', 'da:privacy']),
        ('10', 'Cost and migration strategy', ['sd:sd-de-cost', 'da:modernise', 'awsm:cutover']),
        ('11', 'Technical leadership', ['fg:senior', 'fg:scenarios']),
        ('12', 'Behavioural and company preparation', ['fg:bq', 'fg:lp', 'fg:companies']),
        ('13', 'Architecture mocks and readiness', ['sd:m03', 'sd:m04', 'fg:readiness']),
    ]),
]

REVISION = [  # topic, ids
    ('Big O complexity', ['dsag:complexity', 'dsa:complexity']), ('DSA patterns', ['dsa:patterns', 'dsa:python-toolkit']),
    ('Python collections', ['page:py-collections', 'page:py-cheats']), ('SQL window functions', ['sqli:windows', 'asql:windows']),
    ('Spark architecture', ['page:spark-execution', 'page:spark-cheats']), ('Spark optimisation', ['page:spark-skew', 'page:spark-joins']),
    ('Databricks', ['page:dbx-cheats']), ('Kafka', ['sk:kafka-semantics', 'sk:kafka-partitioning']), ('Streaming', ['si:quick-revision', 'sa:guarantees']),
    ('Database selection', ['sd:sd-iv-cheatsheets', 'sd:sd-databases']), ('CAP theorem and consistency models', ['sd:sd-cap']),
    ('Caching strategies', ['sd:sd-caching']), ('System design formulas and capacity estimation', ['sd:sd-capacity', 'sd:sd-iv-capacity']),
    ('Architecture patterns', ['sd:sd-arch-patterns', 'dap:choosing']), ('Data modelling', ['dwh:schema', 'dwh:scd', 'dm:faq']),
    ('AWS service selection', ['sd:sd-cloud-aws', 'aws:de-services']), ('Data governance', ['da:governance', 'sd:sd-de-governance']),
    ('Behavioural STAR framework', ['fg:star']),
]

DIMENSIONS = [  # key, name, what "4" means; weights per role (H/M/L) in ROLE_WEIGHTS
    ('coding', 'Coding correctness', 'Working, tested code for medium problems within the time box.'),
    ('approach', 'Problem-solving approach', 'Clarifies, states brute force, improves it, names the pattern.'),
    ('complexity', 'Complexity analysis', 'States and justifies time and space for every solution.'),
    ('sql', 'SQL proficiency', 'Windows, gaps and islands, fan-out, plans, without looking anything up.'),
    ('python', 'Python proficiency', 'Idiomatic data-processing code; knows the cost of built-ins.'),
    ('design', 'System design', 'Runs a full design in 45–60 minutes with estimates and deep dives.'),
    ('distributed', 'Distributed systems', 'Explains replication, consensus, partitioning and their failures correctly.'),
    ('de', 'Data engineering depth', 'Spark, streaming, CDC, modelling and quality with production detail.'),
    ('tradeoffs', 'Architectural trade-offs', 'Compares options with consequences, costs and risks.'),
    ('communication', 'Communication', 'Structured, checks in, adapts to the interviewer.'),
    ('behavioural', 'Behavioural preparation', 'Eight to ten specific STAR stories with measured results.'),
    ('leadership', 'Technical leadership', 'Influences decisions across teams; mentors; handles disagreement.'),
]
ROLE_WEIGHTS = {  # role: weights in DIMENSIONS order (H high, M medium, L low)
    'Software Engineer': 'HHHLMHMLMHML', 'Data Engineer': 'MMMHHMMHMHML', 'Senior Data Engineer': 'MMMHMHHHHHHM',
    'Staff / Principal Data Engineer': 'LMLMLHHHHHHH', 'Data Architect': 'LMLMLHHHHHHH', 'Engineering Manager': 'LMLLLHMMHHHH',
    'AI / ML Engineer': 'HHHMHHMMMHML',
}


def _rows(x, rows):
    return ''.join(f'<tr><td>{html.escape(w)}</td><td>{html.escape(t)}</td><td>{x["links"](ids)}</td></tr>' for w, t, ids in rows)


def mocks_page(x):
    p = lambda s: f'<p>{x["inline"](s)}</p>'
    body = p('Each plan reuses existing questions, problems and case studies. Set a timer for the duration, work without the '
             'solutions, then compare with the linked answers and score yourself against the criteria. The criteria are an '
             'educational self-check, not any company\'s hiring rubric.')
    toc = []
    for mid, title, role, diff, mins, ids, plan, hints, crit, follow in MOCKS:
        tp = ' · '.join(f'{html.escape(a)} {b} min' for a, b in plan)
        hint_html = ''.join('<li>' + x['inline'](h) + '</li>' for h in hints)
        follow_html = ''.join('<li>' + html.escape(f) + '</li>' for f in follow)
        crit_html = x['checklist']('mock-' + mid, [(c, None) for c in crit])
        body += (f'<section class="fg-mock" id="{mid}"><h2>{html.escape(title)}</h2>'
                 f'<p class="fg-meta">{html.escape(role)} · {html.escape(diff)} · {mins} minutes</p>'
                 f'<p><strong>Questions:</strong> {x["links"](ids)}</p><p><strong>Time plan:</strong> {tp}</p>'
                 f'<details class="py-more"><summary>Hints</summary><ul>{hint_html}</ul></details>'
                 '<p><strong>Answer references:</strong> the linked pages hold the worked solutions.</p>'
                 f'<p><strong>Evaluation criteria (tick the ones you met):</strong></p>{crit_html}'
                 f'<p><strong>Follow-up questions:</strong></p><ul>{follow_html}</ul>'
                 + x['checklist']('mock-done-' + mid, [('I completed this mock under time and reviewed it.', None)]) + '</section>')
        toc.append((title, mid))
    return ('Mock Interviews · FAANG Preparation', 'Timed mock interview plans for coding, SQL, Python, data engineering, system design, behavioural, staff and manager interviews.',
            f'{len(MOCKS)} mock interview plans built from existing question banks, with timings, hints, answer references and a self-check.', body, toc)


def _first_day(w):
    return int(re.match(r'\d+', w).group(0))


def roadmaps_page(x):
    """Each roadmap as learning stages (design_system.stages, the shared GenAI stage design): days grouped by week, weeks by
    month. The day ticks keep their ids (faang-rm<plan>-<day>), so saved progress carries over."""
    import design_system
    body = f'<p>{x["inline"]("Every task links to an existing lesson, problem or case study. Tick tasks as you go; ticks are saved in this browser and counted in My learning. Tick *I already know this* on a stage you can skip.")}</p>'
    toc = []
    for rid, title, desc, unit, rows in ROADMAPS:
        groups = {}
        for w, t, ids in rows:
            g = (_first_day(w) - 1) // 4 + 1 if unit == 'Week' else (_first_day(w) - 1) // 7 + 1
            groups.setdefault(g, []).append((w, t, ids))
        items = []
        for g, grp in groups.items():
            first, last = grp[0][0], grp[-1][0]
            lo, hi = first.split('–')[0], last.split('–')[-1]
            one = 'Week' if unit == 'Week' else 'Day'
            span = f'{one}s {lo}–{hi}' if lo != hi else f'{one} {lo}'
            days = ''.join(
                f'<li><span class="ge-when">{unit} {html.escape(w)}</span><div class="ge-what">{x["check"](f"rm{rid}-{w}", t)[4:-5]}'
                f'<small>Study: {x["links"]([i for i in ids if i != "sql-mock"])}'
                + (f' · <a href="{x["url"]("mock-interviews/")}#sql-1">SQL mock</a>' if 'sql-mock' in ids else '') + '</small></div></li>'
                for w, t, ids in grp)
            items.append(dict(title=f'{"Month" if unit == "Week" else "Week"} {g}', meta=f'{span} · {len(grp)} {"step" if len(grp) == 1 else "steps"}',
                              body=f'<ol class="ge-days">{days}</ol>', known=f'faang-rm{rid}-s{g}'))
        body += (f'<h2 id="days-{rid}">{html.escape(title)}</h2><p>{html.escape(desc)}</p>'
                 + design_system.stages(f'faang-rm{rid}', items, title))
        toc.append((title, f'days-{rid}'))
    return ('Preparation Roadmaps · FAANG Preparation', '15, 30, 60 and 90-day FAANG interview preparation roadmaps with every task linked to a lesson, problem or case study.',
            'Four roadmaps for different timelines. Pick the one that matches the time you have; every step links to the material.', body, toc)


def revision_page(x):
    body = '<h2 id="cheat-sheets">Quick revision</h2><div class="py-tbl" tabindex="0"><table><thead><tr><th>Topic</th><th>Revise with</th></tr></thead><tbody>' + ''.join(
        f'<tr><td>{html.escape(t)}</td><td>{x["links"](ids)}</td></tr>' for t, ids in REVISION) + '</tbody></table></div>'
    roles = ''.join(f'<option value="{html.escape(r)}">{html.escape(r)}</option>' for r in ROLE_WEIGHTS)
    w = {'H': 'High', 'M': 'Medium', 'L': 'Low'}
    weights = ''.join(f'<tr><td>{html.escape(r)}</td>' + ''.join(f'<td>{w[c]}</td>' for c in ws) + '</tr>' for r, ws in ROLE_WEIGHTS.items())
    dims = ''.join(
        f'<fieldset class="fg-dim" data-dim="{k}"><legend>{html.escape(n)}</legend><p>{html.escape(d)}</p>'
        + ''.join(f'<label><input type="radio" name="fg-{k}" value="{v}"> {v} · {lab}</label>'
                  for v, lab in ((1, 'not yet'), (2, 'with help'), (3, 'mostly'), (4, 'confidently'))) + '</fieldset>'
        for k, n, d in DIMENSIONS)
    body += f'''<h2 id="readiness">Interview readiness self-assessment</h2>
<p class="sd-note">An educational self-evaluation to plan your preparation. It is not an official hiring assessment and does not
predict whether you will receive an offer.</p>
<p>Rate yourself from 1 to 4 on each dimension. Choose your target role to see which dimensions matter most for it; the summary lists
the areas to work on first (high-weight dimensions rated 1 or 2). Ratings are saved in this browser only.</p>
<p><label for="fg-role"><strong>Target role</strong></label> <select id="fg-role">{roles}</select></p>
<div class="fg-assess" data-weights='{html.escape(__import__("json").dumps(ROLE_WEIGHTS))}' data-dims='{html.escape(__import__("json").dumps([k for k, _, _ in DIMENSIONS]))}'>{dims}</div>
<div class="fg-summary" role="status" aria-live="polite"></div>
<h3>How the dimensions are weighted by role</h3>
<div class="py-tbl" tabindex="0"><table><thead><tr><th>Role</th>{"".join(f"<th>{html.escape(n)}</th>" for _, n, _ in DIMENSIONS)}</tr></thead><tbody>{weights}</tbody></table></div>'''
    return ('Quick Revision and Readiness · FAANG Preparation', 'Quick revision links for DSA, SQL, Spark, Kafka, system design and behavioural interviews, plus an interview readiness self-assessment.',
            'One place to revise before an interview, and a self-assessment to decide what to work on next.', body,
            [('Quick revision', 'cheat-sheets'), ('Readiness self-assessment', 'readiness')])
