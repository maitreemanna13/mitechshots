"""System Design track 8: Interview Prep. Method, rubric, pattern recognition, cheat sheets, then the practice banks."""
from sysdesign.kit import chapter, p, h3, h4, ul, ol, table, defs, tip, warn, answer, followups, refs, see, py, diagram

TRACK = {
    'title': 'Interview', 'accent': 'Prep',
    'lead': 'A repeatable method for system design interviews, an educational rubric by level, a pattern recognition guide and '
            'decision cheat sheets, then practice: questions, troubleshooting scenarios, mock interviews and capacity exercises.',
    'desc': 'System design interview preparation: a step-by-step method, 45 and 60 minute time plans, expectations from mid-level to '
            'principal, pattern recognition, decision cheat sheets, interview questions with answers, production troubleshooting '
            'scenarios, mock interview transcripts and capacity estimation exercises.',
    'when': 'alongside the other tracks: use the method on every case study, and the banks once the fundamentals are in place.',
}

DISCLAIMER = p('This is an educational assessment rubric written for this guide. It is not the official hiring rubric of any company, and '
               'real interview formats differ between companies and teams.')


def method():
    return chapter('sd-iv-method', 'The Interview Method, Rubric and Time Plan', 'Intermediate',
        h3('The method'),
        ol('**Clarify:** users, core use cases, what is out of scope. Ask before designing.',
           '**Requirements:** functional (what it does) and non-functional (latency, availability, consistency, durability, scale, security, cost). Pick the two or three that drive the design.',
           '**Estimate:** rough numbers for traffic, data size and growth, only as far as they change decisions.',
           '**API and data model:** the main calls and entities; this anchors everything else.',
           '**High-level design:** a simple diagram that works end to end before optimising.',
           '**Deep dive:** the one or two hardest parts, usually where the non-functional requirements bite (hot keys, consistency, fan-out, exactly-once).',
           '**Failures and operations:** what breaks, how you detect it, how you recover; security and cost.',
           '**Trade-offs and evolution:** what you chose and gave up; how it changes at 10x and 100x.',
           '**Summary:** two or three sentences restating the design and its key decisions.'),
        h3('Time plans'),
        table(('Phase', '45 minutes', '60 minutes'),
              ('Clarify and requirements', '5 min', '7 min'),
              ('Estimation', '3 min', '5 min'),
              ('API and data model', '5 min', '7 min'),
              ('High-level design', '10 min', '12 min'),
              ('Deep dives', '15 min', '20 min'),
              ('Failures, trade-offs, summary', '7 min', '9 min')),
        tip('Say the plan out loud at the start ("I\'ll clarify, estimate briefly, sketch the design, then go deep on the feed fan-out"), '
            'and check in with the interviewer before each deep dive: they often want a specific area.', 'Interview tip'),
        h3('An educational rubric by level'),
        DISCLAIMER,
        table(('Dimension', 'Mid-level', 'Senior', 'Staff', 'Principal'),
              ('Requirements', 'Gathers functional requirements with prompting', 'Drives clarification; identifies the critical non-functional requirements', 'Surfaces hidden constraints (compliance, organisation, migration)', 'Frames the problem in business terms; challenges whether it should be built'),
              ('Design', 'A working design for the main path', 'A sound design with justified components', 'Several viable designs compared; picks by constraints', 'Designs for evolution across teams and years'),
              ('Depth', 'Explains components used', 'Goes deep on the hardest part unprompted', 'Deep on several areas; knows internals that matter', 'Knows where depth matters and delegates the rest'),
              ('Trade-offs', 'Names some', 'Explains trade-offs with consequences', 'Quantifies trade-offs (cost, latency, risk)', 'Connects trade-offs to organisational and financial outcomes'),
              ('Failures and operations', 'Mentions retries and replicas', 'Failure modes, idempotency, monitoring', 'Blast radius, degradation, recovery objectives', 'Risk management, governance, operating model'),
              ('Communication', 'Answers questions', 'Structured, checks in, clear diagram', 'Leads the discussion, adapts to the interviewer', 'Aligns stakeholders; makes complex ideas simple')),
        h3('Signals that hurt'),
        ul('Designing before clarifying; never asking what matters most.', 'Naming technologies instead of explaining why they fit.',
           'Ignoring failure, data correctness or cost.', 'Over-engineering: microservices, multi-region and Kafka for a small internal tool.',
           'Defending a choice instead of reconsidering when the interviewer adds a constraint.', 'Numbers with false precision or no units.'),
        answer('I clarify scope and the critical non-functional requirements, estimate only what affects decisions, define the API and data '
               'model, sketch a simple end-to-end design, go deep on the hardest parts with the interviewer\'s agreement, then cover '
               'failures, security, cost and trade-offs, and close with a short summary.'),
        see(('system-design/fundamentals/#sd-intro', 'Fundamentals: how to approach a design'), ('dsa', 'DSA for Data Engineers')),
    )


def patterns():
    return chapter('sd-iv-patterns', 'Pattern Recognition Guide', 'Advanced',
        p('Most questions combine a few recurring problems. Recognising them early lets you spend the interview on the parts that are '
          'genuinely specific to the question.'),
        table(('If the question involves…', 'Think about', 'Typical building blocks', 'Practise with'),
              ('Very high read traffic, rare writes', 'Caching, CDN, read replicas, precomputation', 'CDN, cache-aside, replicas', '[URL shortener](system-design/high-level-design/#sd-case-url-shortener)'),
              ('Write-heavy event intake', 'Append-only logs, partitioning, batching, back-pressure', 'Kafka/Kinesis, LSM stores, object storage', '[Batch 1 TB](system-design/data-engineering-design/#sd-case-batch-1tb)'),
              ('Real-time updates to users', 'Persistent connections, fan-out, presence', 'WebSockets, pub/sub, connection gateways', '[Chat](system-design/high-level-design/#sd-case-chat)'),
              ('Followers, timelines, feeds', 'Fan-out on write vs read, celebrity problem', 'Feed caches, queues, hybrid fan-out', '[News feed](system-design/high-level-design/#sd-case-news-feed)'),
              ('Limited inventory, no overselling', 'Strong consistency for one resource, holds with expiry, idempotency', 'Transactions, conditional writes, queues for admission', '[Ticket booking](system-design/high-level-design/#sd-case-ticket-booking)'),
              ('Money or exactly-once effects', 'Idempotency keys, ledgers, outbox, reconciliation', 'Relational DB, outbox + CDC, sagas', '[Transactions](system-design/distributed-systems/#sd-dist-transactions)'),
              ('Abuse, quotas, fairness', 'Rate limiting algorithms, distributed counters', 'Token bucket in Redis, gateway limits', '[Rate limiter](system-design/high-level-design/#sd-case-rate-limiter)'),
              ('Database changes to analytics', 'CDC, ordering per key, MERGE, reconciliation', 'Debezium/DMS, Kafka, Delta/Iceberg MERGE', '[CDC framework](system-design/data-engineering-design/#sd-case-cdc-framework)'),
              ('Real-time decisions on streams', 'Event time, state, watermarks, latency budget', 'Flink/Spark streaming, online feature store', '[Fraud detection](system-design/data-engineering-design/#sd-case-fraud)'),
              ('Regulatory reporting', 'Lineage, reproducibility, controls, as-of data', 'Bitemporal tables, data quality gates, audit', '[Risk reporting](system-design/data-engineering-design/#sd-case-risk-reporting)'),
              ('Search over documents with an LLM', 'Retrieval quality, permissions, grounding, evaluation', 'Hybrid search, reranking, citations', '[Enterprise RAG](system-design/ai-genai-design/#sd-case-enterprise-rag)'),
              ('Personalisation', 'Candidate generation + ranking, features, experiments', 'ANN index, feature store, A/B testing', '[Recommendations](system-design/ai-genai-design/#sd-case-realtime-recs)'),
              ('Coordination between nodes', 'Consensus, leases, fencing', 'etcd/ZooKeeper, leader election', '[Consensus](system-design/distributed-systems/#sd-consensus)')),
        h3('Questions that reveal the hard part'),
        ul('"What happens if two users do this at the same time?" — concurrency and consistency.', '"What if this key gets 1,000 times the normal traffic?" — hot keys and skew.',
           '"What if this component is down for an hour?" — buffering, replay, degradation.', '"What if the same message arrives twice?" — idempotency.',
           '"What if we are wrong and must correct last month?" — reprocessing, immutability, lineage.', '"Who must not see this data?" — access control at every layer.'),
        see(('system-design/high-level-design/#sd-case-url-shortener', 'HLD case studies'), ('system-design/data-engineering-design/#sd-case-cdc-framework', 'Data engineering case studies')),
    )


def cheatsheets():
    return chapter('sd-iv-cheatsheets', 'Decision Cheat Sheets', 'Intermediate',
        h3('Storage'),
        table(('Need', 'Start with', 'Not automatically'),
              ('Relational data, transactions, ad-hoc queries', 'PostgreSQL / MySQL (managed)', 'NoSQL: it is not automatically more scalable; it trades query flexibility for predictable key access'),
              ('Very high key-based throughput, simple access patterns', 'DynamoDB, Cassandra', 'A relational database sharded by hand'),
              ('Full-text search, faceting', 'OpenSearch / Elasticsearch', 'LIKE queries on the primary database'),
              ('Files, data lake, backups', 'Object storage (S3, ADLS, GCS)', 'Block storage'),
              ('Analytics over large history', 'Warehouse or lakehouse (columnar)', 'The OLTP database'),
              ('Hot reads, sessions, counters', 'Redis / Valkey cache', 'A cache as the only copy of important data')),
        h3('Messaging and processing'),
        table(('Need', 'Start with', 'Watch'),
              ('Work queue, each task once', 'SQS, RabbitMQ', 'Visibility timeouts, idempotent consumers'),
              ('Event log with replay and many consumers', 'Kafka, Kinesis', 'Ordering is per partition only; key choice'),
              ('Fan-out notifications', 'SNS, EventBridge, pub/sub', 'At-least-once delivery'),
              ('Large batch transformations', 'Spark (Databricks, EMR, Glue)', 'Skew, small files, shuffle size'),
              ('Low-latency stream processing with state', 'Flink, Spark Structured Streaming', 'Watermarks and late data, state size, checkpoints'),
              ('Scheduling and dependencies', 'Airflow, Databricks Workflows, Step Functions', 'Idempotent tasks, backfills')),
        h3('Consistency and correctness'),
        table(('Statement', 'Correct version'),
              ('"CAP means pick two of three"', 'During a network partition, choose between consistency and availability; without a partition you trade latency against consistency (PACELC)'),
              ('"Replicated, so it is backed up"', 'Replication copies deletions and corruption too; backups are point-in-time and separate'),
              ('"Highly available, so durable"', 'Availability is serving requests; durability is not losing acknowledged data'),
              ('"Kafka guarantees order"', 'Order is guaranteed within a partition, not across a topic'),
              ('"Exactly-once processing"', 'Exactly-once holds within a defined boundary (e.g. Kafka transactions, or checkpointed source + idempotent or transactional sink); external side effects need idempotency'),
              ('"Watermarks handle late data"', 'A watermark defines how late data may be and still be included; data later than that is dropped or must be handled separately'),
              ('"Add workers to go faster"', 'Gains flatten because of serial parts, coordination and contention (Amdahl, Universal Scalability Law)'),
              ('"Put a cache in front"', 'Caches add staleness, invalidation and stampede risks; fix slow queries first'),
              ('"A lock in Redis is safe"', 'Distributed locks need leases plus fencing tokens checked by the resource'),
              ('"We use encryption, so we are compliant"', 'Security controls support compliance; compliance needs processes, evidence and legal assessment')),
        h3('Numbers worth knowing (orders of magnitude)'),
        table(('Operation', 'Order of magnitude'),
              ('Main memory reference', '~100 ns'), ('Read 1 MB sequentially from memory', '~tens of µs'), ('SSD random read', '~tens to 100+ µs'),
              ('Round trip within a data centre', '~0.5 ms'), ('Read 1 MB sequentially from SSD', '~hundreds of µs to 1 ms'),
              ('Disk seek (HDD)', '~5–10 ms'), ('Round trip between continents', '~100–150 ms')),
        p('These are rough orders of magnitude that vary by hardware and network; use them for estimation, not for claims about a specific system.'),
        py('''
            DAY = 86_400
            for name, per_day in [("1 million/day", 1e6), ("100 million/day", 1e8), ("1 billion/day", 1e9)]:
                print(f"{name:16} = {per_day/DAY:>8,.0f}/s average")
            print(f"availability 99.9%  -> {0.001*365*24:.1f} hours down per year; 99.99% -> {0.0001*365*24*60:.0f} minutes")
        '''),
        see(('system-design/fundamentals/#sd-capacity', 'Capacity estimation chapter'), ('system-design/distributed-systems/#sd-cap', 'CAP and consistency chapter')),
    )


def chapters():
    from sysdesign import interview_qs, interview_inc, interview_mock
    return [method(), patterns(), cheatsheets()] + interview_qs.chapters() + interview_inc.chapters() + interview_mock.chapters()
