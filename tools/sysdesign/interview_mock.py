"""Mock interviews and capacity estimation exercises. Mock transcripts are written examples, not records of real interviews."""
from sysdesign.kit import chapter, p, mock, exercise

MOCK_NOTE = p('These transcripts are written examples to show pacing and depth. They are not records of real interviews, and the '
              'evaluation uses this guide\'s educational rubric, not any company\'s hiring rubric.')


def mocks():
    return chapter('sd-iv-mocks', 'Mock Interviews', 'Advanced', MOCK_NOTE,
        mock('M01', 'Design a URL shortener', 'Mid-level to Senior',
             brief='Design a service that creates short links and redirects to the original URL. 45 minutes.',
             turns=[('I', 'Let\'s design a URL shortener.'),
                    ('C', 'Before designing: are links public? Do we need custom aliases, expiry and click analytics? What scale should I assume?'),
                    ('I', 'Public links, custom aliases optional, analytics yes. Assume 100 million new links a month and 100 reads per write.'),
                    ('C', 'That is about 40 writes per second and 4,000 redirects per second on average, more at peak. Reads dominate, so I\'ll optimise redirects with caching. Over 5 years that is 6 billion links; at about 500 bytes each that is 3 TB, which a key-value store handles easily.'),
                    ('C', 'API: POST /links returns a code; GET /{code} returns a 301 or 302. I\'d use 302 if analytics must count every click, because browsers cache 301s.'),
                    ('I', 'How do you generate codes?'),
                    ('C', 'Options: hash the URL and truncate, which collides and needs checks; or a unique counter encoded in base62, which needs a distributed id source. I\'d allocate id ranges to each app server from a small coordination service, so there are no collisions and no hot counter. Seven base62 characters give 3.5 trillion codes.'),
                    ('I', 'What if one link goes viral?'),
                    ('C', 'Redirects for it are served from cache and the CDN; the database barely sees it. Click events go asynchronously to a queue and are aggregated, so analytics never slows redirects.')],
             weak='Starts drawing servers without clarifying; uses an auto-increment column in one database; no caching; analytics written synchronously.',
             ok='Clarifies, estimates, proposes base62 ids and a cache; mentions analytics but not the 301/302 trade-off or how ids are allocated without collisions.',
             excellent='Clarifies, estimates with units, explains id allocation without coordination on each write, picks redirect status by analytics need, separates the click path asynchronously, and covers abuse (malicious URLs) and expiry.',
             evaluation='The candidate structured the interview well, used numbers to justify caching, and reasoned through code generation trade-offs. A stronger answer would cover abuse prevention and the data retention of click events.'),
        mock('M02', 'Design a real-time fraud detection pipeline', 'Senior',
             brief='Card transactions must be scored for fraud before authorisation completes. 60 minutes.',
             turns=[('I', 'Design fraud detection for card payments.'),
                    ('C', 'What is the latency budget for the decision? What volume? Do we block, or flag for review? Are there existing models?'),
                    ('I', '100 ms budget for the score, 5,000 transactions per second at peak, block above a threshold, a model exists.'),
                    ('C', 'Then scoring must be synchronous in the authorisation path, with features precomputed. I\'d keep streaming features such as transaction count and amount in the last hour per card in an online store, updated from a Kafka stream, and do a single key lookup during scoring.'),
                    ('I', 'What if the stream processor falls behind?'),
                    ('C', 'Features become stale and under-count recent activity, which is exactly what fraudsters exploit. I\'d monitor feature freshness per card, and when it lags beyond a limit, fall back to rules on the transaction itself and a more conservative threshold. The authorisation path also has a timeout: if scoring fails, apply a default rule rather than block everything.'),
                    ('I', 'How do you know the model works?'),
                    ('C', 'Labels arrive weeks later through chargebacks, so I\'d monitor score distributions and feature drift daily, measure precision and recall when labels arrive, and keep a manual review queue whose outcomes become faster labels.')],
             weak='Proposes a batch job that scores transactions every hour; no latency budget; no fallback.',
             ok='Synchronous scoring with an online feature store; mentions monitoring but not feature staleness or label delay.',
             excellent='Separates the synchronous decision path from streaming feature computation, defines fallbacks for staleness and timeouts, handles label delay, and discusses false positive cost and customer experience.',
             evaluation='Strong on latency and failure handling. Could have quantified the cost of false positives versus fraud losses to set the threshold.'),
        mock('M03', 'Design a CDC platform from Oracle to a lakehouse', 'Staff',
             brief='Hundreds of Oracle tables must land in the lakehouse within 15 minutes, with deletes and history. 60 minutes.',
             turns=[('I', 'We need our core banking tables in the lakehouse.'),
                    ('C', 'Which freshness, how many tables, do we need history, can we read redo logs, and what are the reconciliation requirements for regulators?'),
                    ('I', '300 tables, 15 minutes, history for some, logs are available, and auditors want proof of completeness.'),
                    ('C', 'Log-based CDC into Kafka keyed by primary key, an immutable bronze layer, and configuration-driven silver MERGEs that apply only changes with a newer SCN, so duplicates and replays are harmless. Daily reconciliation of counts and control totals provides the completeness evidence.'),
                    ('I', 'A transaction updates an account and a ledger table together. Will analytics see a consistent state?'),
                    ('C', 'Not automatically: tables are merged independently, so for a short time the ledger may be ahead of the account. I\'d record the SCN each table has reached and publish a "consistent as of SCN" marker for related tables, so consumers that need consistency read table versions at that marker.')],
             weak='Proposes nightly full extracts; no handling of deletes, ordering or reconciliation.',
             ok='Log-based CDC with MERGE; misses cross-table consistency and evidence for auditors.',
             excellent='Log-based CDC, per-key ordering, SCN-guarded MERGE, bronze replay, cross-table consistency markers, reconciliation evidence, onboarding as a product, and cost per table.',
             evaluation='Staff-level depth on correctness and auditability. Could discuss operating model: who owns onboarding and how teams self-serve.'),
        mock('M04', 'Design an enterprise knowledge assistant', 'Senior to Staff',
             brief='Employees should be able to ask questions over internal documents and get cited answers. 45 minutes.',
             turns=[('I', 'Design an AI assistant over our internal documents.'),
                    ('C', 'Which sources and how many documents? Must answers respect document permissions? Any restrictions on sending data to a model provider? How will we judge quality?'),
                    ('I', 'Two million documents, permissions must be respected, data must stay in our cloud region.'),
                    ('C', 'Retrieval-augmented generation: ingest and chunk documents with their access groups, index them for hybrid keyword and vector search, filter by the user\'s groups inside retrieval, rerank, and generate with citations using a model hosted in our region.'),
                    ('I', 'Why filter inside retrieval rather than after the answer?'),
                    ('C', 'Because once a forbidden passage is in the prompt, the model can reveal it in any form; post-filtering the answer cannot reliably catch paraphrases. Filtering before ranking also keeps the result count stable.'),
                    ('I', 'How do you know it is good enough to launch?'),
                    ('C', 'A labelled set from pilot users: measure retrieval recall separately from answer faithfulness and correctness, red-team for leaks and prompt injection, and set thresholds with stakeholders before launch.')],
             weak='Sends the question and all documents to a model; no permissions; no evaluation.',
             ok='RAG with a vector store and citations; permissions mentioned but filtered after generation.',
             excellent='Permission-aware ingestion and retrieval, hybrid search and reranking, grounded answers with an "I don\'t know" path, evaluation of retrieval and generation separately, injection and leakage testing, and cost control.',
             evaluation='Sound design and clear reasoning about permissions. A staff-level answer would also cover the operating model: content ownership, feedback triage and governance review.'),
    )


def capacity():
    return chapter('sd-iv-capacity', 'Capacity Estimation Exercises', 'Intermediate',
        p('Work each one on paper first, stating assumptions, then open the answer key. The answer keys are calculated by Python at build '
          'time from the stated assumptions; different reasonable assumptions give different, equally valid answers.'),
        exercise('C01', 'Photo sharing storage', 'A service gets 20 million photo uploads a day, average 2 MB, plus 3 thumbnails of 50 KB each. Estimate storage per year, with 3-way replication, and the average upload bandwidth.', '''
            uploads, photo, thumbs = 20e6, 2e6, 3 * 50e3
            per_day = uploads * (photo + thumbs)
            print(f"per day {per_day/1e12:.1f} TB; per year {per_day*365/1e15:.1f} PB; replicated x3 {per_day*365*3/1e15:.1f} PB")
            print(f"average upload bandwidth {per_day*8/86_400/1e9:.1f} Gbit/s")
        ''', 'Object storage with erasure coding usually needs less than 3x overhead; state which you assume.'),
        exercise('C02', 'Chat messages per second', '50 million daily active users send 40 messages each per day. Peak is 3x the average. Each message is 200 bytes. Estimate peak messages per second and storage per year.', '''
            dau, per_user, size = 50e6, 40, 200
            avg = dau * per_user / 86_400
            print(f"average {avg:,.0f} msg/s; peak {avg*3:,.0f} msg/s")
            print(f"storage per year {dau*per_user*size*365/1e12:,.0f} TB before replication and indexes")
        '''),
        exercise('C03', 'Cache size for hot URLs', 'A redirect service has 6 billion links; 20% of daily requests go to 1% of links. Each cached entry is 500 bytes. How much memory caches that 1%?', '''
            links, share, entry = 6e9, 0.01, 500
            print(f"{links*share:,.0f} entries x {entry} B = {links*share*entry/1e9:,.0f} GB -> a small cache cluster")
        '''),
        exercise('C04', 'Kafka partitions', 'A topic receives 200 MB/s at peak. Assume one partition handles 10 MB/s for your consumers, and plan for 2x growth. How many partitions?', '''
            import math
            peak, per_partition, growth = 200, 10, 2
            print(f"partitions = ceil({peak} x {growth} / {per_partition}) = {math.ceil(peak*growth/per_partition)}")
        ''', 'The per-partition rate depends on the consumer\'s processing; measure it rather than assuming.'),
        exercise('C05', 'Kafka retention storage', 'The same topic keeps 7 days of data with replication factor 3. How much disk across the cluster at average 80 MB/s?', '''
            avg, days, rf = 80e6, 7, 3
            print(f"{avg*86_400*days*rf/1e12:,.0f} TB across brokers (before compression and headroom)")
        '''),
        exercise('C06', 'Spark cores for a batch window', 'A job processes 500 GB. A sample shows 25 MB/s per core. The window is 30 minutes and you want 30% headroom. How many cores?', '''
            import math
            data_mb, rate, window_s, headroom = 500_000, 25, 30 * 60, 1.3
            cores = math.ceil(data_mb / rate / window_s * headroom)
            print(f"{data_mb/rate/3600:,.1f} core-hours of work -> {cores} cores")
        ''', 'Shuffles, skew and stage dependencies make real jobs less parallel than this; validate on a full-size test.'),
        exercise('C07', 'Shuffle partitions', 'A join shuffles 1.2 TB. You aim for about 128 MB per shuffle partition. How many partitions?', '''
            import math
            print(f"{math.ceil(1.2e12 / 128e6):,} shuffle partitions")
        '''),
        exercise('C08', 'Availability of a chain', 'A request passes through 4 services each with 99.9% availability, in series. What is the combined availability and yearly downtime?', '''
            a = 0.999 ** 4
            print(f"combined {a:.4%}; downtime {(1-a)*365*24:.1f} hours per year")
        ''', 'Series dependencies multiply unavailability; redundancy (parallel replicas) raises it again.'),
        exercise('C09', 'Little\'s Law for connection pools', 'A service handles 2,000 requests per second and each holds a database connection for 15 ms. How many connections are in use on average?', '''
            rate, hold = 2_000, 0.015
            print(f"L = lambda x W = {rate} x {hold} = {rate*hold:.0f} connections on average (size the pool above this for bursts)")
        '''),
        exercise('C10', 'Vector index memory', 'A RAG system indexes 50 million chunks with 768-dimensional float32 embeddings. Estimate raw vector memory, and with 8x compression from product quantisation.', '''
            n, dim = 50e6, 768
            raw = n * dim * 4
            print(f"raw {raw/1e9:,.0f} GB; with 8x compression ~{raw/8/1e9:,.0f} GB (plus graph and metadata overhead)")
        '''),
        exercise('C11', 'Token volume for an assistant', '10,000 users ask 8 questions a day; each answer uses 3,000 input and 400 output tokens. Estimate daily tokens.', '''
            q = 10_000 * 8
            print(f"{q:,} questions/day -> {q*3000/1e6:,.0f} M input and {q*400/1e6:,.0f} M output tokens per day")
        ''', 'Multiply by current provider prices to estimate cost; prices are deliberately not given here.'),
        exercise('C12', 'CDC change volume', 'A database has 300 tables; 40 million changes on a normal day, 150 million at month end, 15% of a day\'s changes in its busiest hour, 1 KB per event. Peak events per second and MB/s?', '''
            peak = 150e6 * 0.15 / 3600
            print(f"peak {peak:,.0f} events/s -> {peak*1_000/1e6:.1f} MB/s")
        '''),
    )


def chapters():
    return [mocks(), capacity()]
