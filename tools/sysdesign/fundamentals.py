"""System Design track 1: Fundamentals (modules 1 to 8 of the course outline)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)

TRACK = {
    'title': 'System Design', 'accent': 'Fundamentals',
    'lead': 'The vocabulary and the arithmetic every design conversation rests on: requirements, latency and throughput, '
            'capacity estimates, networking, load balancing, caching, databases and how storage engines work.',
    'desc': 'System design fundamentals: requirements, latency, throughput, Little\'s Law, capacity estimation, networking, '
            'load balancing, caching, databases, isolation levels, B-trees, LSM trees and Bloom filters.',
    'when': 'start here. Every other track assumes these terms and the capacity-estimation method.',
}

SRE = 'https://sre.google/sre-book/table-of-contents/'
WAF = 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html'
PG = 'https://www.postgresql.org/docs/current/'


def intro():
    return chapter('sd-intro', 'Introduction to System Design', 'Beginner',
        p('**System design** is deciding which components a system needs, how they communicate, where data lives, and how the whole '
          'behaves under load, under failure and as requirements change. The output is not a diagram: it is a set of decisions with '
          'reasons, each one a trade-off you can defend.'),
        table(('Compare', 'Focus', 'Typical question'),
              ('DSA', 'One algorithm on one machine, measured in time and space complexity', '"Find the k most frequent items in this list."'),
              ('System design', 'Many components and machines, measured in latency, throughput, availability, consistency and cost',
               '"Design a service that shows the top k trending items to 50 million users."'),
              ('High-level design (HLD)', 'Components, data flow, storage, scaling, failure handling', '"Design a URL shortener."'),
              ('Low-level design (LLD)', 'Classes, interfaces, patterns, concurrency inside one service', '"Design the classes of a parking lot."'),
              ('Application system design', 'Request/response services serving users: latency per request matters most',
               '"Design a chat service."'),
              ('Data engineering system design', 'Pipelines and platforms moving and transforming data: correctness, freshness, '
               'reprocessing and cost per TB matter most', '"Design a platform that ingests 10 TB a day and serves risk reports by 7 am."')),
        h3('Monolithic and distributed systems'),
        p('A **monolith** runs as one deployable unit with one database. Calls between modules are function calls: fast, reliable and '
          'transactional. A **distributed system** spreads work over machines that talk over a network, which can be slow, lose messages '
          'or split in two. Distribution buys scale, isolation and independent deployment, and costs you partial failure, network '
          'latency and harder consistency. Start with the simplest structure that meets the requirements and distribute only the part '
          'that needs it.'),
        h3('Requirements'),
        table(('Kind', 'What it describes', 'Example'),
              ('Functional', 'What the system does', 'Users can shorten a URL and be redirected from the short link.'),
              ('Non-functional', 'How well it does it: latency, throughput, availability, durability, consistency, security, cost',
               '99.9% of redirects answered in under 100 ms; no short link ever points to the wrong URL.'),
              ('Business requirement', 'The outcome the organisation needs', 'Marketing can track clicks per campaign.'),
              ('Technical requirement', 'A requirement derived from the business one', 'Store one click event per redirect, queryable within 5 minutes.'),
              ('Constraint', 'A fixed condition you design around', 'Must run on AWS; data must stay in the EU; team of four engineers.')),
        p('Non-functional requirements drive the architecture far more than functional ones. "Users can send messages" fits a single '
          'server; "200,000 messages a second, delivered in order per conversation, kept for seven years" does not.'),
        h3('Architectural decisions and trade-offs'),
        p('Every significant choice trades one quality for another: consistency for availability during a partition, latency for cost, '
          'flexibility for operational simplicity. Write the important ones down as **architecture decision records** (ADRs): the context, '
          'the options considered, the decision and its consequences. An ADR lets the next engineer see why, not just what.'),
        table(('Trade-off', 'You gain', 'You pay'),
              ('Cache in front of the database', 'Lower read latency, less database load', 'Stale reads, invalidation logic, a new failure mode'),
              ('Asynchronous processing through a queue', 'Smooths spikes, decouples services', 'Eventual consistency, harder debugging'),
              ('Replicas in another region', 'Survives a regional outage, lower latency far away', 'Replication lag, cost, conflict handling'),
              ('Denormalised read model', 'Fast queries', 'Write amplification, consistency between copies'),
              ('Managed service', 'Less operations work', 'Less control, possible lock-in, cost at scale')),
        h3('From MVP to enterprise scale'),
        ol('**MVP:** one service, one relational database, managed hosting. Optimise for learning speed.',
           '**Growth:** add a CDN, a cache, read replicas and background workers with a queue. Measure before each step.',
           '**Scale:** split the services that scale or change differently, partition the data that outgrows one node, add streaming '
           'for events.',
           '**Enterprise:** multiple regions, formal SLOs, data governance, platform teams, cost attribution.'),
        p('Each step is triggered by a measured problem, not by fashion. Skipping straight to stage 4 for an MVP buys operational cost '
          'and slows learning.'),
        h3('What interviewers expect at each level'),
        table(('Level', 'Expected', 'Typical gap'),
              ('Mid-level', 'A working design for clear requirements; knows caches, queues, replicas and when to use them',
               'Jumps to components without clarifying requirements'),
              ('Senior', 'Drives the conversation, estimates capacity, handles failures and data correctness, defends trade-offs',
               'Names technologies without saying why they fit'),
              ('Staff', 'Designs across teams and systems; migration paths, operability, cost and organisational constraints',
               'Stops at the happy path and ignores evolution'),
              ('Principal / architect', 'Frames the problem itself, sets technical direction, weighs multi-year risk, builds consensus',
               'Over-engineers or cannot simplify for the business'),
              ('Engineering manager', 'Sound design judgement plus delivery, staffing and risk trade-offs', 'Too little technical depth'),
              ('Data architect', 'Data models, lineage, governance, platform choices, correctness of numbers end to end',
               'Ignores serving latency and operational load')),
        answer('System design is choosing components, data placement and communication so a system meets its functional and, above all, '
               'its non-functional requirements. I start from requirements and scale estimates, sketch the simplest architecture that works, '
               'then evolve it where the numbers or failure modes demand it, stating each trade-off.'),
        mistakes('Drawing boxes before agreeing the requirements and the scale.',
                 'Treating microservices, Kafka or Kubernetes as defaults rather than answers to a specific need.',
                 'Optimising for 100x growth that the business does not expect, at the cost of shipping.',
                 'Ignoring operations: who deploys, monitors and is woken at night.'),
        followups(('How would your design change if the team were three engineers instead of thirty?',
                   'Fewer moving parts: managed services, a modular monolith instead of many services, and fewer technologies to run. '
                   'Organisational capacity is a real constraint (Conway\'s law works both ways).'),
                  ('Which non-functional requirement usually dominates?', 'It depends on the product, which is why you ask. For payments it is '
                   'correctness and durability; for a feed it is read latency and availability; for a data platform it is freshness, '
                   'correctness and cost per TB.')),
        refs(('AWS Well-Architected Framework', WAF), ('Google SRE book', SRE),
             ('Documenting architecture decisions (Nygard)', 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions')),
    )


def performance():
    return chapter('sd-performance', 'Performance and Scalability', 'Beginner',
        defs(('Latency', 'Time for one operation, start to finish. Measured as a distribution, not an average.'),
             ('Response time', 'Latency as the client sees it: queueing + service time + network.'),
             ('Throughput', 'Work completed per unit time: requests per second (RPS), queries per second (QPS), transactions per second (TPS).'),
             ('Bandwidth', 'Maximum data rate of a link (bits per second). Throughput is what you actually achieve.'),
             ('Concurrency', 'How many operations are in progress at once (they may take turns on one core).'),
             ('Parallelism', 'How many operations execute at the same instant (needs several cores or machines).'),
             ('Vertical scaling', 'A bigger machine. Simple, no code change, but has a ceiling and a single point of failure.'),
             ('Horizontal scaling', 'More machines. Near-unlimited, but the work must be divisible and state must be shared or partitioned.'),
             ('Elasticity / autoscaling', 'Adding and removing capacity automatically as load changes.'),
             ('Saturation', 'How full a resource is (CPU, connections, queue depth). Latency rises sharply as utilisation nears 100%.'),
             ('Bottleneck', 'The resource that limits throughput. Scaling anything else does not help.')),
        h3('Tail latency and percentiles'),
        p('Averages hide the slow requests users notice. **P50** is the median; **P99** means 1 in 100 requests is slower. When one '
          'user action fans out to many back-end calls, it waits for the slowest, so the tail of each call becomes the typical case of '
          'the whole action.'),
        py('''
            import random
            random.seed(7)
            # one back-end call: usually 10-20 ms, but 1% of calls hit a 200-400 ms pause (GC, cache miss, retry)
            def call():
                return random.uniform(200, 400) if random.random() < 0.01 else random.uniform(10, 20)

            def pct(xs, q):
                xs = sorted(xs)
                return xs[min(len(xs) - 1, int(q / 100 * len(xs)))]

            single = [call() for _ in range(100_000)]
            print(f"one call:      mean {sum(single)/len(single):6.1f} ms  p50 {pct(single, 50):6.1f}  p99 {pct(single, 99):6.1f}")
            for fanout in (10, 100):
                page = [max(call() for _ in range(fanout)) for _ in range(5_000)]
                slow = sum(t > 100 for t in page) / len(page)
                print(f"fan-out {fanout:3}:  p50 {pct(page, 50):6.1f} ms  p99 {pct(page, 99):6.1f}  share of pages over 100 ms: {slow:.0%}")
            print(f"expected share of pages hitting a slow call: 1-0.99^10 = {1-0.99**10:.0%}, 1-0.99^100 = {1-0.99**100:.0%}")
        '''),
        p('With 100 parallel calls, most page loads include at least one slow call even though 99% of calls are fast. Remedies: fewer '
          'fan-out calls, timeouts with fallbacks, **hedged requests** (send a second copy after the P95 time and take whichever returns '
          'first), and removing the cause of the slow tail.'),
        h3("Little's Law"),
        p('For any stable system, **L = λ × W**: the average number of requests in the system (L) equals the arrival rate (λ) times the '
          'average time each spends inside (W). It needs no assumption about distributions, which makes it the most useful formula in '
          'capacity planning.'),
        py('''
            arrival_rps = 2_000          # requests per second
            latency_s = 0.150            # 150 ms average time in the service
            in_flight = arrival_rps * latency_s
            print(f"requests in flight on average: {in_flight:.0f}")

            # sizing a connection pool: each request holds a DB connection for 20 ms of its 150 ms
            db_hold_s = 0.020
            print(f"DB connections busy on average: {arrival_rps * db_hold_s:.0f} (size the pool with headroom above this)")

            # the same law read backwards: a worker pool of 64 threads, each request takes 0.25 s
            workers, w = 64, 0.25
            print(f"max sustainable throughput: {workers / w:.0f} rps before requests start queueing")
        '''),
        h3("Amdahl's Law"),
        p('If a fraction **p** of a job can be parallelised, the best speed-up on **n** workers is **1 / ((1 − p) + p / n)**. The serial '
          'part caps the gain no matter how many machines you add, which is why adding executors to a Spark job with a single-threaded '
          'driver step or one skewed partition stops helping.'),
        py('''
            def amdahl(p, n):
                return 1 / ((1 - p) + p / n)

            for p in (0.5, 0.9, 0.99):
                row = "  ".join(f"n={n:<4} {amdahl(p, n):5.1f}x" for n in (2, 8, 64, 1024))
                print(f"parallel share {p:.0%}: {row}   limit {1/(1-p):.0f}x")
        '''),
        warn('Adding workers does not improve throughput linearly. Serial steps, coordination, shared locks, skew and the cost of '
             'shuffling data between machines all eat into the gain.'),
        h3('Utilisation and queueing'),
        p('As a resource approaches full utilisation, queues grow without bound. In the simplest queueing model (M/M/1) the average '
          'time in the system is service time / (1 − utilisation). Real systems differ in detail but share the shape: keep steady-state '
          'utilisation well below 100% on latency-sensitive paths.'),
        py('''
            service_ms = 10
            for u in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
                print(f"utilisation {u:4.0%}: average time in system {service_ms / (1 - u):7.1f} ms")
        ''', 'M/M/1 is a model with random arrivals and service times; it shows the shape of the curve, not a prediction for your system.'),
        h3('Backpressure and load shedding'),
        p('**Backpressure** means a slow consumer signals producers to slow down (bounded queues that block, TCP flow control, Kafka '
          'consumers pulling at their own pace, reactive streams). **Load shedding** means rejecting work you cannot finish in time, '
          'early and cheaply (HTTP 429 or 503), so the requests you accept still meet their deadline. Without either, an overloaded '
          'service accepts everything, every request times out, and clients retry, making the overload worse.'),
        py('''
            from collections import deque

            class BoundedQueue:
                """Accepts work only while it can be finished within the deadline; sheds the rest immediately."""
                def __init__(self, capacity):
                    self.q, self.capacity, self.shed = deque(), capacity, 0
                def offer(self, item):
                    if len(self.q) >= self.capacity:
                        self.shed += 1          # reply 429/503 now: cheaper than timing out later
                        return False
                    self.q.append(item)
                    return True

            q = BoundedQueue(capacity=100)
            accepted = 0
            for second in range(10):           # 150 requests arrive per second, the worker finishes 100 per second
                for i in range(150):
                    accepted += q.offer((second, i))
                for _ in range(min(100, len(q.q))):
                    q.q.popleft()
            print(f"accepted {accepted}, shed {q.shed}, queue length now {len(q.q)} (bounded, so latency stays bounded)")
        '''),
        answer('I describe performance with latency percentiles, throughput and saturation, not averages. Little\'s Law tells me '
               'how much concurrency a target throughput needs; Amdahl\'s Law and queueing tell me why adding machines or running hot '
               'stops paying off. Under overload I bound queues, apply backpressure and shed load early rather than letting every request time out.'),
        mistakes('Reporting average latency only.', 'Sizing for average load instead of peak.',
                 'Running latency-critical services at 90%+ utilisation.', 'Unbounded queues that turn overload into memory exhaustion.'),
        followups(('Your P99 doubled but P50 is unchanged. Where do you look?', 'Something affects a minority of requests: GC pauses, a '
                   'slow replica or partition, cache misses for cold keys, lock contention, retries, or one noisy neighbour. Break latency '
                   'down by host, endpoint and dependency with traces.'),
                  ('When is vertical scaling the right answer?', 'When the workload is not easily partitioned (a relational database with '
                   'cross-row transactions), the ceiling is far away, and simplicity matters. Many systems run well on one large primary '
                   'plus read replicas.')),
        refs(('Google SRE book: Handling Overload', 'https://sre.google/sre-book/handling-overload/'),
             ('The Tail at Scale (Dean and Barroso, CACM 2013)', 'https://research.google/pubs/the-tail-at-scale/'),
             ("Amazon Builders' Library: Using load shedding to avoid overload",
              'https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/')),
    )


def capacity():
    return chapter('sd-capacity', 'Capacity Estimation', 'Intermediate',
        p('Back-of-the-envelope estimates decide whether a design needs one machine or a thousand, before anything is built. The '
          'goal is the right **order of magnitude** with stated assumptions, not a precise number. Every estimate below is a model; '
          'it is not a guarantee of production performance, which you confirm by load testing.'),
        h3('The method'),
        ol('Write down the assumptions: users, actions per user, read/write ratio, object sizes, retention, peak multiplier.',
           'Average rate = daily volume / 86,400 seconds. Peak = average × a peak factor (2–10x is common; use real traffic data when you have it).',
           'Storage = items per day × size × retention × replication factor ÷ compression.',
           'Bandwidth = rate × payload size.',
           'Capacity = peak demand ÷ per-node capacity (measured, not guessed), plus headroom (often 30–50%) and N+1 for failure.',
           'Sanity-check: does the number of machines, the cost, the growth match what you would expect?'),
        h3('Units: decimal and binary'),
        p('Storage vendors and network speeds use **decimal** units (1 GB = 10⁹ bytes; 1 Gbps = 10⁹ bits per second). Operating systems '
          'and memory often use **binary** units (1 GiB = 2³⁰ bytes). The gap grows with size: about 7% at giga, 10% at tera, 13% at '
          'peta. Network rates are in **bits**; storage in **bytes**: divide by 8.'),
        py('''
            for name, dec, binary in (("kilo", 10**3, 2**10), ("mega", 10**6, 2**20), ("giga", 10**9, 2**30),
                                      ("tera", 10**12, 2**40), ("peta", 10**15, 2**50)):
                print(f"{name:5}: decimal {dec:>22,}  binary {binary:>22,}  binary is {binary/dec - 1:5.1%} larger")
            print(f"a 10 Gbps link moves at most {10e9/8/1e9:.2f} GB/s = {10e9/8*86400/1e12:.0f} TB per day")
        '''),
        h3('Numbers worth knowing (orders of magnitude)'),
        table(('Operation', 'Order of magnitude'),
              ('Main memory reference', '~100 ns'), ('Read 1 MB sequentially from memory', '~tens of µs'),
              ('SSD random read', '~tens to ~100 µs'), ('Round trip within a data centre', '~0.5 ms'),
              ('Read 1 MB sequentially from SSD', '~1 ms or less'), ('Disk (HDD) seek', '~5–10 ms'),
              ('Round trip across a continent', '~30–80 ms'), ('Round trip between continents', '~100–200 ms'),
              ('Seconds in a day', '86,400 (≈ 10⁵ for quick maths)'), ('Requests per day at 1 request/second', '86,400')),
        p('These are rough figures for reasoning, adapted from the widely shared "latency numbers" list; actual values depend on '
          'hardware, distance and load. Measure your own platform before relying on any of them.'),
        h3('Worked example 1: 1 million daily active users'),
        py('''
            DAY = 86_400
            dau = 1_000_000
            reads_per_user, writes_per_user = 50, 5          # assumption: a typical content app
            peak_factor = 3                                   # assumption: evening peak 3x the daily average
            read_avg = dau * reads_per_user / DAY
            write_avg = dau * writes_per_user / DAY
            print(f"reads:  {read_avg:,.0f}/s average, {read_avg*peak_factor:,.0f}/s peak")
            print(f"writes: {write_avg:,.0f}/s average, {write_avg*peak_factor:,.0f}/s peak  (read:write = {reads_per_user//writes_per_user}:1)")
            record = 1_000                                    # 1 KB per write, assumption
            per_day = dau * writes_per_user * record
            print(f"new data: {per_day/1e9:.1f} GB/day, {per_day*365/1e12:.2f} TB/year before replication")
            print(f"with 3 replicas: {per_day*365*3/1e12:.2f} TB/year")
            concurrent = dau * 0.10                           # assumption: 10% of daily users online at the peak minute
            print(f"concurrent users at peak: {concurrent:,.0f}")
        '''),
        p('Conclusion: a few hundred reads a second at peak fits one well-indexed relational database with a cache, and the data fits on '
          'one node for years. The design challenge here is not scale.'),
        h3('Worked example 2: 100 million daily active users'),
        py('''
            DAY = 86_400
            dau = 100_000_000
            reads, writes, peak = 50, 5, 3
            r_peak = dau * reads / DAY * peak
            w_peak = dau * writes / DAY * peak
            print(f"peak reads {r_peak:,.0f}/s, peak writes {w_peak:,.0f}/s")
            per_node_reads = 20_000          # assumption: one cache node serving simple GETs; measure yours
            per_node_writes = 5_000          # assumption: one database shard's sustained write rate
            print(f"cache nodes for reads: {r_peak/per_node_reads:.0f} (+ headroom and N+1)")
            print(f"database shards for writes: {w_peak/per_node_writes:.0f} (+ headroom)")
            payload = 2_000                  # 2 KB average response, assumption
            gbps = r_peak * payload * 8 / 1e9
            print(f"egress at peak: {gbps:.0f} Gbps before CDN offload")
        '''),
        p('Now the numbers force decisions: reads must be served from caches and CDNs, writes must be partitioned, and egress is a '
          'cost line. The per-node figures are assumptions; in a real design you replace them with benchmark results for your hardware '
          'and access pattern.'),
        h3('Worked example 3: 1 billion transactions per day'),
        py('''
            DAY = 86_400
            tx = 1_000_000_000
            avg = tx / DAY
            print(f"average {avg:,.0f} tx/s; peak at 5x = {avg*5:,.0f} tx/s")
            row = 500                                   # bytes per transaction row incl. indexes, assumption
            year = tx * row * 365
            print(f"raw: {tx*row/1e9:,.0f} GB/day, {year/1e12:,.0f} TB/year")
            print(f"with 3x replication: {year*3/1e12:,.0f} TB/year; 7-year retention: {year*3*7/1e15:.1f} PB")
            ledger_compression = 4                      # columnar archive compresses ~4x, assumption
            print(f"archive after year 1 in columnar files: {year/ledger_compression/1e12:,.0f} TB/year (object storage keeps its own redundancy)")
            print(f"Kafka partitions at 5 MB/s per partition target: {avg*5*row/5e6:.0f} -> round up to a power of two with growth room")
        '''),
        h3('Worked examples 4–6: daily batch processing of 100 GB, 1 TB and 10 TB'),
        p('Batch sizing depends on the work done per byte (a filter is cheap, a wide join with shuffle is not). The sketch below uses a '
          'stated per-core throughput and checks whether the job fits its window. Measure per-core throughput on a sample of your real '
          'job; the figure here is an assumption, not a benchmark.'),
        py('''
            import math
            per_core_mb_s = 25            # assumption: compressed input processed per core per second for a join-heavy job
            cores_per_node = 16
            window_h = 1.0
            safety = 1.5                  # skew, retries, spill: plan 50% headroom
            for label, tb in (("100 GB", 0.1), ("1 TB", 1), ("10 TB", 10)):
                core_seconds = tb * 1e6 / per_core_mb_s
                cores = math.ceil(core_seconds / (window_h * 3600) * safety)
                nodes = math.ceil(cores / cores_per_node)
                partitions = math.ceil(tb * 1e6 / 128)      # ~128 MB input per task
                print(f"{label:>6}: {core_seconds/3600:7.0f} core-hours -> {cores:5} cores ({nodes:3} nodes of {cores_per_node}) "
                      f"for a {window_h:.0f} h window; ~{partitions:,} input tasks of 128 MB")
        '''),
        p('The model is linear, and real jobs are not: a 10 TB job has more shuffle per node, more skew and more failure retries than ten '
          '1 TB jobs. Use it to pick the starting cluster, then tune with the Spark UI. See the ' + link('sizing', 'Spark cluster sizing calculator')
          + ' and the Data Engineering Design track for executor-level sizing.'),
        h3('Worked example 7: 1 PB of historical storage'),
        py('''
            pb = 1e15
            print(f"1 PB = {pb/1e12:,.0f} TB (decimal) = {pb/2**50:.3f} PiB")
            compress = 5                       # raw JSON/CSV to Parquet with zstd, assumption; measure on a sample
            stored = pb / compress
            print(f"as compressed columnar files: {stored/1e12:,.0f} TB")
            for name, copies in (("3-way replication (HDFS default)", 3.0), ("erasure coding RS(6,3)", 1.5)):
                print(f"  on self-managed disks with {name}: {stored*copies/1e12:,.0f} TB of disk")
            files = stored / 512e6
            print(f"files at 512 MB each: {files:,.0f} (small files would multiply metadata and listing cost)")
            tiers = {"hot (last 90 days)": 0.05, "warm (1 year)": 0.15, "cold/archive": 0.80}
            for t, share in tiers.items():
                print(f"  {t:20}: {stored*share/1e12:6,.0f} TB")
        '''),
        p('Managed object stores such as Amazon S3 handle redundancy internally and bill for the logical bytes stored, so the replication '
          'multiplier applies to self-managed clusters, not to the S3 bill. Lifecycle rules that move cold data to archive tiers usually '
          'matter more to cost than any compression tweak; check current prices for your region rather than relying on remembered figures.'),
        h3('Cache, Kafka and availability formulas'),
        table(('Quantity', 'Formula', 'Notes'),
              ('Cache memory', 'hot items × (key + value + per-item overhead)', 'Overhead per item is tens of bytes in Redis; measure with `MEMORY USAGE`.'),
              ('Kafka partitions', 'max(target MB/s ÷ per-partition producer MB/s, target MB/s ÷ per-partition consumer MB/s)',
               'Measure per-partition throughput; also ≥ the consumer parallelism you need.'),
              ('Replication storage', 'logical bytes × replication factor', 'Erasure coding RS(k,m) costs (k+m)/k.'),
              ('Availability in series', 'A₁ × A₂ × … × Aₙ', 'Every dependency in the request path lowers it.'),
              ('Availability in parallel (independent)', '1 − (1 − A)ⁿ', 'Only if failures are independent; correlated failures break this.'),
              ('Allowed downtime', '(1 − availability) × period', '99.9% ≈ 43.8 minutes a month; 99.99% ≈ 4.4 minutes.')),
        py('''
            minutes_month = 30.44 * 24 * 60
            for a in (0.99, 0.999, 0.9999, 0.99999):
                print(f"{a:.3%}: {(1-a)*minutes_month:8.1f} min/month  {(1-a)*365.25*24:6.2f} h/year")
            chain = 0.999 ** 5
            print(f"five 99.9% services in series: {chain:.3%}")
            print(f"two independent 99.9% replicas in parallel: {1-(1-0.999)**2:.4%}")
        '''),
        warn('The parallel formula assumes independent failures. Two replicas in the same rack, behind the same load balancer, or '
             'running the same bad deployment fail together; real availability is then much closer to that of one replica.'),
        answer('I state assumptions, convert daily volumes to average and peak per-second rates, then derive storage with retention, '
               'replication and compression, bandwidth from payload size, and node counts from measured per-node capacity plus '
               'headroom. I keep decimal and binary units apart, round to orders of magnitude, and say what I would load-test.'),
        mistakes('Forgetting the peak factor.', 'Mixing bits and bytes, or GB and GiB.', 'Using a remembered per-node throughput as if it were measured.',
                 'Ignoring replication, indexes and retention in storage estimates.', 'Treating a linear model as exact for skewed, shuffle-heavy jobs.'),
        see(('sizing', 'Spark cluster sizing calculator'), ('dsa', 'DSA for Data Engineers (complexity and estimation basics)')),
        refs(('Google SRE workbook: SLO engineering', 'https://sre.google/workbook/implementing-slos/'),
             ('Apache Kafka documentation: choosing partitions', 'https://kafka.apache.org/documentation/#design'),
             ('Redis MEMORY USAGE command', 'https://redis.io/docs/latest/commands/memory-usage/')),
    )


def networking():
    return chapter('sd-networking', 'Networking Fundamentals', 'Beginner',
        h3('Layers'),
        table(('TCP/IP layer', 'OSI layers', 'Examples', 'Why a designer cares'),
              ('Application', '7, 6, 5', 'HTTP, gRPC, DNS, TLS (sits between transport and application)', 'Protocol choice, payload size, caching headers'),
              ('Transport', '4', 'TCP, UDP, QUIC (over UDP)', 'Reliability, ordering, connection set-up cost, head-of-line blocking'),
              ('Internet', '3', 'IP, ICMP', 'Routing, subnets, private and public addresses'),
              ('Link', '2, 1', 'Ethernet, Wi-Fi', 'Rarely a design concern in the cloud')),
        concept('DNS', what='The Domain Name System maps names to addresses through a hierarchy of servers, with answers cached for '
                'their **TTL**. Low TTLs let you move traffic faster (failover, blue-green) but increase lookups; clients and resolvers '
                'do not always honour TTLs exactly, so DNS-based failover is never instant.',
                prod='Keep a long TTL for stable records and a short one (30–60 s) for records you plan to fail over. Health-checked DNS '
                     'routing (for example Route 53 failover records) moves traffic within minutes, not seconds.'),
        concept('TCP and UDP', what='**TCP** gives an ordered, reliable byte stream with flow and congestion control; it costs a handshake '
                '(one round trip) before data and suffers head-of-line blocking (one lost packet stalls everything behind it). **UDP** '
                'sends independent datagrams with no delivery or ordering guarantee and no set-up: suitable for DNS queries, real-time '
                'media and as the base for QUIC.'),
        h3('HTTP versions'),
        table(('Version', 'Transport', 'Key property', 'Limitation'),
              ('HTTP/1.1', 'TCP', 'Persistent connections (keep-alive)', 'One request at a time per connection; browsers open several connections'),
              ('HTTP/2', 'TCP', 'Many streams multiplexed on one connection, header compression', 'A lost TCP packet still blocks all streams'),
              ('HTTP/3', 'QUIC over UDP', 'Streams are independent at the transport level; faster connection set-up; survives network changes',
               'UDP may be blocked or throttled on some networks; falls back to HTTP/2')),
        concept('HTTPS and TLS', what='TLS encrypts and authenticates the connection. TLS 1.3 needs one round trip for a full handshake '
                '(TLS 1.2 needed two) and supports 0-RTT resumption, whose early data can be replayed, so only idempotent requests '
                'should use it. Terminate TLS at the load balancer or keep it end to end (re-encrypt to the service) depending on your '
                'security requirements.'),
        h3('API styles'),
        table(('Style', 'Strength', 'Weakness', 'Good fit'),
              ('REST over HTTP/JSON', 'Simple, cacheable, universal tooling', 'Over- or under-fetching; loose contracts unless you add a schema', 'Public APIs, CRUD services'),
              ('gRPC (HTTP/2 + Protocol Buffers)', 'Typed contracts, compact binary, streaming, generated clients', 'Harder from browsers; less human-readable', 'Service-to-service calls'),
              ('GraphQL', 'Client chooses fields; one round trip for nested data', 'Caching and rate limiting are harder; expensive queries need limits', 'Many client types with different data needs'),
              ('WebSockets', 'Full-duplex, low-latency messages', 'Stateful connections complicate load balancing and scaling', 'Chat, collaborative editing, games'),
              ('Server-Sent Events', 'Simple server-to-client stream over HTTP, automatic reconnect', 'One direction only; text only', 'Live feeds, notifications, LLM token streaming'),
              ('Long polling', 'Works everywhere', 'A request per message; higher latency and overhead', 'Fallback when the others are unavailable')),
        h3('Proxies, gateways and pools'),
        defs(('Forward proxy', 'Acts for clients going out (corporate egress, egress filtering).'),
             ('Reverse proxy', 'Acts for servers coming in: TLS termination, routing, compression, caching (NGINX, Envoy).'),
             ('API gateway', 'A reverse proxy with API concerns: authentication, rate limiting, request validation, routing by path or version.'),
             ('Connection pooling', 'Reusing open connections instead of paying the TCP and TLS handshakes on every request; also caps the load on the server.'),
             ('Timeouts', 'Every network call needs a connect timeout and a request timeout shorter than the caller\'s own deadline.')),
        h3('Cloud networks'),
        arch('A typical cloud network: public entry points, private application and data tiers, private access to managed services',
             ('Internet', 'Users -> DNS -> CDN / edge'),
             ('VPC (one region)', 'Public subnet: load balancer, NAT gateway -> Private subnet: application servers -> Private subnet: databases\n'
                                  'Private subnet: application servers -> Private endpoint: object storage, queues (no internet path)\n'
                                  'Private subnet: application servers -> NAT gateway: outbound only, for third-party APIs')),
        defs(('VPC', 'An isolated virtual network in one region with your own address range.'),
             ('Subnet', 'A slice of the VPC in one availability zone; "public" if it routes to an internet gateway.'),
             ('NAT gateway', 'Lets private instances start outbound connections without being reachable from the internet. It bills per GB processed, which matters for data-heavy jobs.'),
             ('Private endpoint', 'Reaches a managed service (object storage, queues, databases) over the provider\'s network, without the internet or a NAT gateway.')),
        tip('Data pipelines that read S3 through a NAT gateway pay processing charges on every byte; a gateway endpoint for S3 avoids that '
            'path. Check your provider\'s current pricing pages.'),
        answer('I pick the protocol per interaction: REST for public resource APIs, gRPC between services, WebSockets or SSE for server '
               'push. I keep the data tier in private subnets, reach managed services through private endpoints, pool connections, and '
               'put a timeout on every network call that is shorter than the caller\'s deadline.'),
        followups(('Why might HTTP/2 be slower than HTTP/1.1 on a lossy mobile network?', 'All streams share one TCP connection, so one '
                   'lost packet stalls every stream until it is retransmitted; with several HTTP/1.1 connections only one stalls. HTTP/3 '
                   'removes this by running independent streams over QUIC.'),
                  ('When would you choose SSE over WebSockets?', 'When only the server pushes (notifications, progress, token streaming): '
                   'SSE is plain HTTP, works through most proxies, reconnects automatically, and is simpler to scale.')),
        refs(('RFC 9114: HTTP/3', 'https://www.rfc-editor.org/rfc/rfc9114'), ('RFC 8446: TLS 1.3', 'https://www.rfc-editor.org/rfc/rfc8446'),
             ('gRPC documentation', 'https://grpc.io/docs/what-is-grpc/introduction/'),
             ('AWS: gateway endpoints for Amazon S3', 'https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html')),
    )


def load_balancing():
    return chapter('sd-load-balancing', 'Load Balancing', 'Intermediate',
        p('A load balancer spreads requests over healthy servers, hides failures from clients, and lets you add or remove servers '
          'without clients noticing.'),
        table(('Layer', 'Sees', 'Can do', 'Examples'),
              ('Layer 4 (transport)', 'IP addresses and ports', 'Very fast forwarding of TCP/UDP; preserves the connection end to end', 'AWS NLB, IPVS'),
              ('Layer 7 (application)', 'HTTP method, path, headers, cookies', 'Route by path or host, TLS termination, retries, header rewriting, auth hooks', 'AWS ALB, NGINX, Envoy')),
        h3('Algorithms'),
        table(('Algorithm', 'How it chooses', 'Good for', 'Weakness'),
              ('Round robin', 'Next server in turn', 'Identical servers, similar requests', 'Ignores current load'),
              ('Weighted round robin', 'In turn, proportional to weights', 'Mixed server sizes, canaries', 'Static weights'),
              ('Least connections / least outstanding requests', 'Server with fewest active requests', 'Requests of varying cost', 'Needs shared state at the balancer'),
              ('Power of two choices', 'Pick two at random, take the less loaded', 'Large fleets with many balancers', 'Slightly less even than a global view'),
              ('IP hash', 'Hash of the client address', 'Crude stickiness', 'Uneven when many clients share one address (NAT)'),
              ('Consistent hashing', 'Hash of a key onto a ring of servers', 'Caches and stateful shards: few keys move when servers change', 'Needs virtual nodes for balance')),
        h3('Consistent hashing in practice'),
        p('With plain `hash(key) % N`, changing N remaps almost every key, which empties every cache at once. A **hash ring** maps '
          'servers and keys onto the same circle; a key belongs to the next server clockwise. Adding a server moves only the keys '
          'between it and its predecessor. **Virtual nodes** (many points per server) even out the load.'),
        py('''
            import bisect, hashlib
            from collections import Counter

            def h(s):
                return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)

            class Ring:
                def __init__(self, nodes, vnodes=100):
                    self.points = sorted((h(f"{n}#{i}"), n) for n in nodes for i in range(vnodes))
                    self.keys = [p for p, _ in self.points]
                def node(self, key):
                    i = bisect.bisect(self.keys, h(key)) % len(self.points)
                    return self.points[i][1]

            keys = [f"user:{i}" for i in range(20_000)]
            before = Ring(["a", "b", "c", "d"])
            after = Ring(["a", "b", "c", "d", "e"])
            moved = sum(before.node(k) != after.node(k) for k in keys)
            print(f"consistent hashing: {moved/len(keys):.1%} of keys moved (ideal 1/5 = 20%)")
            modulo_moved = sum(h(k) % 4 != h(k) % 5 for k in keys)
            print(f"hash mod N:         {modulo_moved/len(keys):.1%} of keys moved")
            for v in (1, 10, 100, 1000):
                ring = Ring(["a", "b", "c", "d", "e"], vnodes=v)
                load = Counter(ring.node(k) for k in keys).values()
                print(f"{v:>4} virtual nodes per server: busiest server holds {max(load)/(len(keys)/5):.2f}x its fair share")
        '''),
        see(('dsa-distributed', 'Consistent hashing and rendezvous hashing in the DSA Distributed Algorithms track')),
        h3('Health, stickiness and draining'),
        defs(('Health checks', 'Active probes (the balancer calls `/health`) and passive checks (it notices failed requests). A health endpoint should check the service can serve, not every dependency, or one slow database marks the whole fleet unhealthy.'),
             ('Sticky sessions / session affinity', 'Send a client to the same server, by cookie or hash. Useful for in-memory session state or WebSockets; hurts balance and failover. Prefer external session state (a cache or database) so any server can serve any request.'),
             ('Connection draining (deregistration delay)', 'When a server leaves, stop sending new requests but let in-flight ones finish. Needed for safe deploys and scale-in.'),
             ('Global load balancing', 'Choosing a region: DNS-based (latency, geolocation, weighted or failover records) or anycast addresses that route to the nearest healthy edge.')),
        arch('Where a load balancer sits: DNS chooses the region, the L7 balancer chooses the instance, autoscaling changes the instance set',
             ('', 'Client -> DNS: latency or failover routing -> L7 load balancer: TLS, path routing'),
             ('Region', 'L7 load balancer -> API gateway: auth, rate limits -> Service instances: autoscaling group\n'
                        'Service instances -> Service discovery: registry updates the target group')),
        answer('I put an L7 balancer in front of stateless services and route by least outstanding requests, keep session state outside '
               'the servers so stickiness is unnecessary, use consistent hashing where a key must land on the same cache or shard, and '
               'rely on health checks plus connection draining so deployments and failures are invisible to clients.'),
        mistakes('Deep health checks that fail the whole fleet when one dependency is slow.', 'Sticky sessions holding state that dies with the server.',
                 'Using hash mod N for a cache cluster that changes size.', 'Forgetting draining, so every deploy drops in-flight requests.'),
        refs(('AWS Elastic Load Balancing: how it works', 'https://docs.aws.amazon.com/elasticloadbalancing/latest/userguide/how-elastic-load-balancing-works.html'),
             ('Karger et al. 1997: Consistent hashing', 'https://dl.acm.org/doi/10.1145/258533.258660'),
             ("Amazon Builders' Library: Implementing health checks", 'https://aws.amazon.com/builders-library/implementing-health-checks/')),
    )


def caching():
    return chapter('sd-caching', 'Caching', 'Intermediate',
        p('A cache keeps a copy of data closer to where it is used so most reads skip the slow path. It trades freshness and memory for '
          'latency and load. A cache helps only when reads repeat (a high hit ratio) and slightly stale data is acceptable.'),
        table(('Where', 'Example', 'Typical lifetime'),
              ('Client', 'Browser cache driven by `Cache-Control` and `ETag`', 'Seconds to days'),
              ('CDN / edge', 'Static assets, images, cacheable API responses', 'Minutes to days'),
              ('Application (in-process)', 'A dictionary or LRU inside each server', 'Seconds; per instance, so copies diverge'),
              ('Distributed cache', 'Redis, Memcached shared by all instances', 'Seconds to hours'),
              ('Database', 'Buffer pool, query result cache, materialised views', 'Managed by the engine')),
        h3('Read and write strategies'),
        table(('Strategy', 'How it works', 'Use when', 'Risk'),
              ('Cache-aside (lazy loading)', 'App reads cache; on miss reads the database and fills the cache', 'Default for read-heavy data', 'First read is slow; stale until TTL or invalidation'),
              ('Read-through', 'The cache library loads from the database itself on a miss', 'You want loading logic in one place', 'Same staleness as cache-aside'),
              ('Write-through', 'Write to cache and database together', 'Data read soon after writing', 'Write latency; caches data never read'),
              ('Write-back (write-behind)', 'Write to cache, flush to database later', 'Very high write rates, counters', 'Data loss if the cache fails before the flush'),
              ('Write-around', 'Write to the database only; cache fills on read', 'Data rarely re-read soon after writing', 'First read after a write misses')),
        h3('Eviction'),
        p('**LRU** evicts the least recently used item, **LFU** the least frequently used, **FIFO** the oldest inserted; **TTL** expires '
          'items after a fixed time regardless. LRU is a good default; LFU resists one-off scans that would flush an LRU cache. Redis '
          'implements approximated LRU and LFU by sampling keys, not exact ordering.'),
        py('''
            from collections import OrderedDict

            class LRUCache:
                def __init__(self, capacity):
                    self.capacity, self.data, self.hits, self.misses = capacity, OrderedDict(), 0, 0
                def get(self, key, load):
                    if key in self.data:
                        self.data.move_to_end(key)
                        self.hits += 1
                        return self.data[key]
                    self.misses += 1
                    value = load(key)                     # cache-aside: read the source of truth on a miss
                    self.data[key] = value
                    if len(self.data) > self.capacity:
                        self.data.popitem(last=False)     # evict the least recently used
                    return value

            import random
            random.seed(1)
            db_reads = []
            load = lambda k: db_reads.append(k) or f"row-{k}"
            cache = LRUCache(capacity=100)
            # skewed traffic: 80% of reads go to 50 popular keys, 20% to 10,000 others
            for _ in range(50_000):
                k = random.randrange(50) if random.random() < 0.8 else random.randrange(50, 10_050)
                cache.get(k, load)
            print(f"hit ratio {cache.hits/(cache.hits+cache.misses):.1%}; database reads {len(db_reads):,} instead of 50,000")
        '''),
        see(('dsa-classical', 'LRU and LFU caches, hashing and linked lists in the DSA Classical track')),
        h3('Invalidation and consistency'),
        p('The usual safe pattern for cache-aside writes is: update the database, then **delete** the cache key (not overwrite it). '
          'Deleting avoids a race where two writers set the cache in the wrong order. A small window of staleness remains (a reader can '
          'repopulate an old value between the database write and the delete), so always keep a TTL as a backstop. For stronger '
          'guarantees, invalidate from the database change stream (CDC) so every committed change evicts its key.'),
        h3('Failure modes'),
        table(('Problem', 'What happens', 'Mitigation'),
              ('Cache penetration', 'Requests for keys that do not exist always miss and hit the database (often an attack)', 'Cache negative results with a short TTL; Bloom filter of valid keys; input validation'),
              ('Cache stampede (dog-piling)', 'A hot key expires and thousands of requests rebuild it at once', 'Single-flight lock per key; serve stale while one request refreshes; early probabilistic refresh'),
              ('Cache avalanche', 'Many keys expire together, or the cache restarts empty', 'Add random jitter to TTLs; warm the cache; rate-limit rebuilds; protect the database with load shedding'),
              ('Hot key', 'One key gets so many requests that one cache node saturates', 'Local in-process cache for that key; replicate the key under several names; split the value'),
              ('Cold start', 'New cache nodes start empty after a deploy or failover', 'Warm from the previous node or a snapshot of hot keys; ramp traffic gradually')),
        py('''
            import threading, time

            class SingleFlight:
                """Collapse concurrent misses for the same key into one load (protects the database from a stampede)."""
                def __init__(self):
                    self.lock, self.inflight, self.cache, self.loads = threading.Lock(), {}, {}, 0
                def get(self, key, load):
                    with self.lock:
                        if key in self.cache:
                            return self.cache[key]
                        ev = self.inflight.get(key)
                        leader = ev is None
                        if leader:
                            ev = self.inflight[key] = threading.Event()
                    if leader:
                        value = load(key)
                        with self.lock:
                            self.loads += 1
                            self.cache[key] = value
                            del self.inflight[key]
                        ev.set()
                        return value
                    ev.wait()
                    return self.cache[key]

            sf = SingleFlight()
            def slow_load(k):
                time.sleep(0.05)              # a 50 ms database query
                return f"value of {k}"
            results = []
            threads = [threading.Thread(target=lambda: results.append(sf.get("hot", slow_load))) for _ in range(200)]
            for t in threads: t.start()
            for t in threads: t.join()
            print(f"{len(results)} concurrent requests, {sf.loads} database load(s), all got the same value: {len(set(results)) == 1}")
        '''),
        h3('Redis and Memcached'),
        table(('', 'Redis', 'Memcached'),
              ('Data model', 'Strings, hashes, lists, sets, sorted sets, streams, more', 'Opaque byte strings'),
              ('Persistence', 'Optional snapshots (RDB) and append-only file (AOF)', 'None'),
              ('Replication and failover', 'Replicas, Sentinel, Redis Cluster', 'None built in; the client shards'),
              ('Threading', 'Commands execute on one main thread (I/O threads optional)', 'Multi-threaded'),
              ('Pick when', 'You need structures (leaderboards, rate limit counters), persistence or replication', 'A simple, very fast, multi-threaded key-value cache is enough')),
        warn('A cache is not a performance cure-all. It does nothing for write-heavy workloads, unique reads (low hit ratio) or slow '
             'queries that must be exact; it adds a consistency problem and a dependency that can fail. Fix the slow query first.'),
        answer('I use cache-aside with TTLs for read-heavy data that tolerates brief staleness, invalidate by deleting keys after the '
               'database commit (or from CDC), add TTL jitter against avalanches, single-flight or stale-while-revalidate against '
               'stampedes, negative caching against penetration, and I size the cache from the hot working set and its hit ratio.'),
        followups(('How do you size a Redis cache?', 'Estimate the hot working set (keys read in the TTL window) × (key + value + per-key '
                   'overhead, measured with MEMORY USAGE), add headroom for fragmentation and replicas, then validate with the hit ratio in production.'),
                  ('The cache cluster fails. What happens to the database?', 'Every read goes to the database at once. Protect it with '
                   'connection limits, load shedding and circuit breakers; serve degraded responses; restart the cache gradually and warm it.')),
        refs(('Redis: key eviction', 'https://redis.io/docs/latest/develop/reference/eviction/'),
             ("Amazon Builders' Library: Caching challenges and strategies", 'https://aws.amazon.com/builders-library/caching-challenges-and-strategies/'),
             ('RFC 9111: HTTP caching', 'https://www.rfc-editor.org/rfc/rfc9111')),
    )


def databases():
    return chapter('sd-databases', 'Database Fundamentals', 'Intermediate',
        table(('Type', 'Data model', 'Strength', 'Examples'),
              ('Relational', 'Tables, SQL, joins, constraints', 'Transactions, flexible queries, integrity', 'PostgreSQL, MySQL, Aurora'),
              ('Document', 'JSON-like documents', 'Flexible schema, whole-object reads', 'MongoDB, Couchbase'),
              ('Key-value', 'Key to value', 'Predictable low latency at huge scale', 'DynamoDB, Redis'),
              ('Wide-column', 'Rows of many columns, partitioned by key', 'Very high write throughput, linear scale-out', 'Cassandra, HBase, Bigtable'),
              ('Graph', 'Nodes and edges', 'Multi-hop relationship queries', 'Neo4j, Amazon Neptune'),
              ('Time-series', 'Timestamped measurements', 'High ingest, time-window aggregation, retention', 'TimescaleDB, InfluxDB'),
              ('Search engine', 'Inverted index of documents', 'Full-text search, relevance, facets', 'Elasticsearch, OpenSearch'),
              ('Vector database / index', 'Embedding vectors', 'Approximate nearest-neighbour search', 'pgvector, OpenSearch k-NN, dedicated vector stores'),
              ('Analytical warehouse', 'Columnar tables, MPP', 'Scans and aggregates over billions of rows', 'Snowflake, Redshift, BigQuery')),
        p('**OLTP** systems run many small transactions that read and write few rows (orders, payments); **OLAP** systems scan many rows '
          'to answer analytical questions. They need different storage layouts, so mature architectures run both and move data between them.'),
        h3('ACID and BASE'),
        defs(('Atomicity', 'All of a transaction\'s changes happen, or none do.'),
             ('Consistency (ACID)', 'A transaction moves the database from one valid state to another (constraints hold). Not the same "consistency" as in CAP.'),
             ('Isolation', 'Concurrent transactions do not see each other\'s partial work, to the degree set by the isolation level.'),
             ('Durability', 'Committed data survives crashes (write-ahead log flushed to stable storage).'),
             ('BASE', 'Basically available, soft state, eventually consistent: the stance of many distributed stores that favour availability and accept temporary divergence.')),
        h3('Isolation levels and anomalies'),
        table(('Anomaly', 'What happens'),
              ('Dirty read', 'Reading another transaction\'s uncommitted change, which may roll back'),
              ('Non-repeatable read', 'Reading the same row twice in one transaction and getting different values'),
              ('Phantom read', 'Re-running a range query returns new rows inserted by another transaction'),
              ('Lost update', 'Two transactions read, modify and write the same row; one write silently overwrites the other'),
              ('Write skew', 'Two transactions read overlapping data and update different rows, together breaking a rule neither broke alone')),
        table(('Level (SQL standard)', 'Prevents', 'PostgreSQL behaviour'),
              ('Read uncommitted', 'Nothing guaranteed by the standard', 'Treated as Read committed (no dirty reads)'),
              ('Read committed', 'Dirty reads', 'Default. Each statement sees data committed before it started'),
              ('Repeatable read', 'Dirty and non-repeatable reads', 'Snapshot isolation: one snapshot per transaction; also prevents phantoms; may abort on write conflicts'),
              ('Serializable', 'All of the above, including write skew', 'Serializable snapshot isolation: may abort transactions that could not run serially; retry them')),
        p('Defaults differ: PostgreSQL uses Read committed, MySQL InnoDB uses Repeatable read. Always check what your engine means by a '
          'level rather than relying on the standard\'s names.'),
        h3('Preventing lost updates: optimistic and pessimistic locking'),
        py('''
            import sqlite3
            db = sqlite3.connect(":memory:")
            db.execute("CREATE TABLE account (id INTEGER PRIMARY KEY, balance INTEGER, version INTEGER)")
            db.execute("INSERT INTO account VALUES (1, 100, 0)")

            def withdraw(amount, seen_balance, seen_version):
                """Optimistic locking: the update succeeds only if nobody changed the row since we read it."""
                cur = db.execute("UPDATE account SET balance = ?, version = version + 1 WHERE id = 1 AND version = ?",
                                 (seen_balance - amount, seen_version))
                return cur.rowcount == 1

            # two requests read the same row at the same time
            bal_a, ver_a = db.execute("SELECT balance, version FROM account WHERE id = 1").fetchone()
            bal_b, ver_b = db.execute("SELECT balance, version FROM account WHERE id = 1").fetchone()
            print("A withdraws 30:", "ok" if withdraw(30, bal_a, ver_a) else "conflict, retry")
            print("B withdraws 50:", "ok" if withdraw(50, bal_b, ver_b) else "conflict, retry")
            bal_b, ver_b = db.execute("SELECT balance, version FROM account WHERE id = 1").fetchone()
            print("B retries with fresh data:", "ok" if withdraw(50, bal_b, ver_b) else "conflict")
            print("final balance:", db.execute("SELECT balance FROM account").fetchone()[0], "(100 - 30 - 50 = 20, no lost update)")
        '''),
        p('**Pessimistic locking** takes the lock first (`SELECT … FOR UPDATE`) so the second transaction waits; better when conflicts '
          'are frequent, worse for throughput and deadlock-prone. **Optimistic locking** (a version column or compare-and-set) is better '
          'when conflicts are rare. An atomic update (`UPDATE … SET balance = balance - 30 WHERE balance >= 30`) avoids the read entirely '
          'when the logic allows it.'),
        concept('MVCC (multi-version concurrency control)', what='Writers create new row versions instead of overwriting, and each '
                'transaction reads the versions visible to its snapshot. Readers never block writers and writers never block readers. The '
                'cost is old versions that must be cleaned up (VACUUM in PostgreSQL, purge in InnoDB); long-running transactions keep '
                'old versions alive and bloat tables.'),
        concept('Connection pooling', what='Database connections are expensive (PostgreSQL forks a process per connection). A pool keeps '
                'a bounded set open and hands them out per request. With many application instances, a server-side pooler such as '
                'PgBouncer stops the total from exceeding what the database can handle. Size pools with Little\'s Law: busy connections '
                '≈ queries per second × time each query holds a connection.'),
        h3('Comparing common databases'),
        table(('Database', 'Model', 'Scaling', 'Consistency', 'Best at', 'Watch out for'),
              ('PostgreSQL', 'Relational', 'Vertical + read replicas; sharding via extensions', 'Strong within the primary; replicas lag', 'Rich SQL, transactions, extensions', 'Write scale beyond one primary'),
              ('MySQL (InnoDB)', 'Relational', 'Vertical + replicas; sharding by the app or tools', 'Strong on the primary', 'Simple high-volume OLTP', 'Replication lag, DDL on large tables'),
              ('MongoDB', 'Document', 'Sharding by shard key, replica sets', 'Tunable by read and write concern', 'Flexible documents, whole-object access', 'Shard key choice, unbounded document growth'),
              ('DynamoDB', 'Key-value / document', 'Automatic partitioning by partition key', 'Eventually consistent reads by default; strongly consistent reads optional on the table', 'Predictable latency at any scale, serverless', 'Access patterns must be known up front; hot partitions; 400 KB item limit'),
              ('Cassandra', 'Wide-column', 'Leaderless, linear scale-out', 'Tunable per query (ONE, QUORUM, ALL)', 'Huge write rates, multi-region', 'Query-first modelling, tombstones, no joins'),
              ('Redis', 'In-memory structures', 'Replicas, Redis Cluster hash slots', 'Asynchronous replication: acknowledged writes can be lost on failover', 'Caching, counters, leaderboards, rate limits', 'Memory cost, persistence trade-offs'),
              ('Elasticsearch', 'Search documents', 'Shards and replicas', 'Near real time: new documents searchable after a refresh (1 s by default)', 'Full-text search, logs', 'Not a primary store of record'),
              ('Snowflake', 'Columnar warehouse', 'Separate storage and elastic compute warehouses', 'ACID per statement and transaction', 'SQL analytics, data sharing', 'Cost control of compute'),
              ('Redshift', 'Columnar MPP warehouse', 'Nodes or serverless; distribution and sort keys', 'ACID', 'Analytics on AWS', 'Distribution key choice, concurrency on provisioned clusters')),
        h3('Choosing a database'),
        ol('List the access patterns: which queries, how often, how fast, by which key.',
           'Decide the consistency each needs: money and inventory need transactions; a like counter does not.',
           'Estimate scale: if one well-run relational node with replicas fits for years, start there.',
           'Check operational fit: managed offering, team skills, backup and restore, cost at your volume.',
           'Use more than one store when patterns differ (polyglot persistence), but each extra store is another system to run and keep in sync.'),
        warn('NoSQL is not automatically more scalable than SQL. Relational databases scale far with good indexing, replicas and '
             'partitioning; many NoSQL stores scale writes easily only because they give up joins and multi-item transactions. Choose by '
             'access pattern and consistency, not by label.'),
        answer('I start from access patterns and consistency needs. Transactional data with relationships goes to a relational database, '
               'scaled with indexes, replicas and eventually partitioning; key-based, very high-scale access goes to a key-value or '
               'wide-column store; search, analytics and vectors get specialised engines fed by change streams. I pick isolation levels '
               'deliberately and prevent lost updates with atomic updates or optimistic locking.'),
        see(('db', 'Database Systems guide (ACID, isolation, engines)'), ('dynamodb', 'Amazon DynamoDB guide'), ('mongodb', 'MongoDB guide'),
            ('rds', 'RDS and Aurora guide')),
        refs(('PostgreSQL: transaction isolation', PG + 'transaction-iso.html'), ('PostgreSQL: MVCC', PG + 'mvcc-intro.html'),
             ('DynamoDB: read consistency', 'https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html'),
             ('Apache Cassandra: tunable consistency', 'https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html'),
             ('Berenson et al.: A Critique of ANSI SQL Isolation Levels', 'https://www.microsoft.com/en-us/research/publication/a-critique-of-ansi-sql-isolation-levels/')),
    )


def storage_internals():
    return chapter('sd-storage-internals', 'Database Storage and Indexing Internals', 'Advanced',
        h3('Row and column orientation'),
        table(('Layout', 'Stores together', 'Fast at', 'Used by'),
              ('Row-oriented', 'All columns of a row', 'Reading or writing whole rows by key (OLTP)', 'PostgreSQL, MySQL'),
              ('Column-oriented', 'All values of a column', 'Scanning a few columns of many rows; compresses well because similar values sit together', 'Parquet, ORC, Redshift, Snowflake, Delta Lake files')),
        py('''
            rows = [(i, f"customer-{i % 1000}", "IN" if i % 3 else "US", i % 500) for i in range(100_000)]
            # query: total amount for country IN. Row layout touches every field of every row;
            # column layout touches two columns only.
            row_fields_read = len(rows) * 4
            col_fields_read = len(rows) * 2
            print(f"row store reads {row_fields_read:,} values, column store reads {col_fields_read:,}")
            country = [r[2] for r in rows]
            runs, prev = 0, None
            for c in sorted(country):            # sorted column: run-length encoding collapses it
                runs += c != prev; prev = c
            print(f"country column: {len(country):,} values -> {runs} runs after sorting (run-length encoding)")
        '''),
        h3('B-trees and B+trees'),
        p('A **B-tree** keeps keys sorted in wide nodes (hundreds of keys per page), so a lookup touches only a few pages even for '
          'billions of rows. In a **B+tree** all values live in the leaves, which are linked, so range scans walk the leaves in order. '
          'Updates happen in place on pages, protected by a **write-ahead log** (WAL): the change is appended to the log and flushed '
          'before the page is considered durable, so a crash can be replayed.'),
        py('''
            import math
            for rows in (1e6, 1e9, 1e12):
                for fanout in (100, 500):
                    print(f"{rows:>8.0e} rows, fan-out {fanout}: about {math.ceil(math.log(rows, fanout))} page reads per lookup")
        ''', 'Upper levels of the tree usually sit in memory, so real lookups often need one or two disk reads.'),
        h3('LSM trees'),
        p('A **log-structured merge tree** turns random writes into sequential ones: writes go to the WAL and an in-memory sorted '
          '**memtable**; when full it is flushed as an immutable sorted file (**SSTable**). Reads check the memtable, then SSTables from '
          'newest to oldest, skipping files with **Bloom filters**. Background **compaction** merges SSTables, dropping overwritten values '
          'and tombstones. Used by Cassandra, RocksDB, HBase and ScyllaDB.'),
        diagram('''
            write ─► WAL (append, for recovery)
                └──► memtable (sorted, in memory) ──flush──► SSTable L0 ─┐
                                                          SSTable L0 ─┼─compaction─► L1 (sorted, non-overlapping) ─► L2 ...
            read  ─► memtable ─► newest SSTables ─► older SSTables  (Bloom filter skips files that cannot hold the key)
        ''', 'LSM tree write and read paths'),
        table(('Amplification', 'Meaning', 'B+tree', 'LSM tree'),
              ('Write amplification', 'Bytes written to disk per byte of user data', 'Whole pages rewritten for small changes', 'Data rewritten by each compaction level'),
              ('Read amplification', 'Disk reads per lookup', 'Low: one path down the tree', 'Higher: several files may be checked (Bloom filters help)'),
              ('Space amplification', 'Disk used per byte of live data', 'Page fill factor, fragmentation', 'Obsolete versions until compaction')),
        p('Rule of thumb: LSM trees suit write-heavy workloads; B+trees suit read-heavy workloads with range queries and in-place updates. '
          'Compaction strategy (levelled or size-tiered) moves the balance between write and space amplification.'),
        h3('Bloom filters'),
        p('A Bloom filter answers "definitely not present" or "possibly present" using a bit array and k hash functions. False positives '
          'are possible; false negatives are not. The false-positive rate is about **(1 − e^(−kn/m))^k** for n items in m bits; the best k is '
          '**(m/n) · ln 2**.'),
        py('''
            import hashlib, math

            class Bloom:
                def __init__(self, m, k):
                    self.m, self.k, self.bits = m, k, bytearray(m)
                def _pos(self, item):
                    d = hashlib.sha256(item.encode()).digest()
                    h1, h2 = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:16], "big")
                    return [(h1 + i * h2) % self.m for i in range(self.k)]      # double hashing
                def add(self, item):
                    for p in self._pos(item): self.bits[p] = 1
                def might_contain(self, item):
                    return all(self.bits[p] for p in self._pos(item))

            n, bits_per_item = 10_000, 10
            m = n * bits_per_item
            k = round(m / n * math.log(2))
            bf = Bloom(m, k)
            for i in range(n): bf.add(f"key-{i}")
            assert all(bf.might_contain(f"key-{i}") for i in range(n))          # never a false negative
            fp = sum(bf.might_contain(f"other-{i}") for i in range(100_000)) / 100_000
            print(f"k={k}, measured false-positive rate {fp:.2%}, formula {(1 - math.exp(-k*n/m))**k:.2%}")
        '''),
        h3('Index types'),
        defs(('Hash index', 'Equality lookups in O(1); no range queries.'),
             ('Bitmap index', 'One bitmap per distinct value; efficient for low-cardinality columns in analytics; costly to update.'),
             ('Inverted index', 'Term → list of documents containing it; the core of full-text search.'),
             ('Composite index', 'Index on several columns in order; serves queries filtering on a leading prefix of those columns.'),
             ('Covering index', 'Contains every column a query needs, so the table itself is never read (index-only scan).'),
             ('Clustered index', 'The table rows are stored in index order (InnoDB primary key). Only one per table.'),
             ('Non-clustered / secondary index', 'Separate structure pointing at rows; every extra index slows writes.')),
        untested('''
            -- composite index: serves WHERE customer_id = ? AND created_at >= ?, and ORDER BY created_at for one customer
            CREATE INDEX idx_orders_customer_time ON orders (customer_id, created_at);
            -- covering index in PostgreSQL: INCLUDE adds non-key columns so the query is index-only
            CREATE INDEX idx_orders_cover ON orders (customer_id, created_at) INCLUDE (total_amount);
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT created_at, total_amount FROM orders
            WHERE customer_id = 42 AND created_at >= now() - interval '30 days'
            ORDER BY created_at;
        ''', 'SQL', 'PostgreSQL syntax; the plan depends on your data and statistics, so run EXPLAIN on your own database.'),
        h3('Query plans and cost-based optimisation'),
        p('A **cost-based optimiser** estimates the cost of alternative plans (index scan or full scan, join order, hash or merge join) '
          'from table statistics and picks the cheapest. Wrong statistics produce wrong plans: refresh them after bulk loads (`ANALYZE`). '
          'Read plans with `EXPLAIN ANALYZE` to compare estimated and actual rows; a large gap points at stale statistics or correlated columns.'),
        h3('The same ideas in data platforms'),
        table(('Idea', 'Where it appears'),
              ('Columnar layout and encoding', 'Parquet and ORC files under Spark, Delta Lake, Iceberg and Hudi tables'),
              ('Min/max statistics as a coarse index', 'Parquet row-group statistics and Delta Lake file statistics enable data skipping'),
              ('LSM-style immutability and compaction', 'Delta and Iceberg write new files and compact small ones (OPTIMIZE, rewrite_data_files)'),
              ('Write-ahead log', 'The Delta transaction log (_delta_log) and Iceberg metadata files record each commit atomically'),
              ('Bloom filters', 'Parquet and ORC support Bloom filters; RocksDB (Spark streaming state store) uses them per file'),
              ('Cost-based optimisation', 'Spark\'s CBO and Adaptive Query Execution choose join strategies from statistics')),
        answer('Row stores and B+trees serve OLTP point reads and range scans with in-place updates protected by a WAL; LSM trees trade '
               'read and space amplification for sequential, high-throughput writes, with Bloom filters and compaction keeping reads '
               'fast; column stores compress and scan analytics data. I choose indexes from the queries, keep statistics fresh, and '
               'confirm with EXPLAIN ANALYZE.'),
        followups(('Why can adding an index make the system slower?', 'Every insert, update and delete must also maintain the index, '
                   'which costs write throughput, WAL volume and memory; unused or overlapping indexes are pure cost.'),
                  ('Why do Cassandra deletes cause read latency problems?', 'A delete writes a tombstone; until compaction removes it after '
                   'the grace period, reads must scan past tombstones, so delete-heavy partitions become slow.')),
        see(('db', 'Database Systems guide'), ('dsa-internals', 'DSA Platform Internals track (LSM trees, Bloom filters, skip lists)'),
            ('delta', 'Delta Lake guide')),
        refs(('PostgreSQL: indexes', PG + 'indexes.html'), ('PostgreSQL: using EXPLAIN', PG + 'using-explain.html'),
             ('RocksDB wiki: compaction', 'https://github.com/facebook/rocksdb/wiki/Compaction'),
             ("O'Neil et al. 1996: The Log-Structured Merge-Tree", 'https://www.cs.umb.edu/~poneil/lsmtree.pdf'),
             ('Bloom 1970: Space/time trade-offs in hash coding', 'https://dl.acm.org/doi/10.1145/362686.362692')),
    )


def chapters():
    return [intro(), performance(), capacity(), networking(), load_balancing(), caching(), databases(), storage_internals()]
