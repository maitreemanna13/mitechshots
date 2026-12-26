"""System Design track 3: High-Level Design (modules 18 to 20 here; case studies in hld_cases.py)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, contract, arch, diagram, pros_cons)

TRACK = {
    'title': 'High-Level', 'accent': 'Design',
    'lead': 'Architecture patterns, API design and storage architecture, then complete case studies worked in the same 23 steps '
            'you would use in a 45 to 60 minute interview.',
    'desc': 'High-level system design: monolith versus microservices, API gateway, BFF, strangler fig, REST API design, pagination, '
            'rate limiting algorithms, object storage, and full case studies including a URL shortener, rate limiter, news feed, chat and ticket booking.',
    'when': 'third, once the fundamentals and distributed systems mechanisms are familiar. Work each case study before reading the answer.',
}


def patterns():
    return chapter('sd-arch-patterns', 'Application Architecture Patterns', 'Intermediate',
        table(('Pattern', 'What it is', 'Appropriate when', 'Unnecessary complexity when'),
              ('Monolith', 'One deployable unit, usually one database', 'Small team, early product, strong consistency needs', 'Rarely: it is the right default for most new systems'),
              ('Modular monolith', 'One deployable with strictly separated modules and internal APIs', 'You want clear boundaries without distributed-systems cost', 'Modules need independent scaling or release cadence'),
              ('Microservices', 'Independently deployable services, each owning its data', 'Many teams, parts that scale or change at different rates', 'One team, unclear domain boundaries, no platform for deploys and observability'),
              ('Service-oriented architecture (SOA)', 'Shared enterprise services, often through an enterprise service bus', 'Integrating many existing enterprise systems', 'Greenfield products: the central bus becomes a bottleneck'),
              ('Event-driven', 'Components communicate through events', 'Many consumers of the same facts, decoupled timing, audit trails', 'Simple request/response flows that need an immediate answer'),
              ('Serverless', 'Functions and managed services, billed per use', 'Spiky or low traffic, glue code, small teams', 'Steady high load (cost), long-running or latency-critical work (cold starts)'),
              ('Layered', 'Presentation, business and data layers', 'Conventional business applications', 'Layers that only pass calls through'),
              ('Hexagonal / clean architecture', 'Domain logic at the centre; adapters for databases, queues and APIs at the edges', 'Long-lived domains where infrastructure changes', 'Thin CRUD services')),
        h3('Building blocks around services'),
        defs(('API gateway', 'Single entry point: authentication, rate limiting, routing, request validation, response caching.'),
             ('Backend for frontend (BFF)', 'One thin API layer per client type (web, mobile, partner) that aggregates and shapes data for that client.'),
             ('Service discovery', 'Services find each other through a registry (Consul, Kubernetes DNS, Cloud Map) instead of fixed addresses.'),
             ('Service mesh', 'Sidecar proxies (Envoy) handle mutual TLS, retries, timeouts and telemetry for every service-to-service call, configured centrally (Istio, Linkerd). Powerful, but a significant platform to operate.'),
             ('Sidecar', 'A helper process deployed next to each service instance (proxy, log shipper, secrets agent).'),
             ('Ambassador', 'A sidecar that represents a remote service to the local app: handles connection pooling, retries and routing to it.'),
             ('Strangler fig', 'Replace a legacy system gradually: route one capability at a time to the new system behind a façade until the old one can be removed.'),
             ('Fan-out / fan-in', 'Split work into parallel tasks and combine their results.'),
             ('Scatter-gather', 'Send the same request to many shards or providers and merge the answers; latency follows the slowest unless you cut off stragglers.')),
        arch('Strangler fig migration: a routing façade sends migrated capabilities to new services and everything else to the legacy system',
             ('', 'Clients -> Routing façade: API gateway or proxy'),
             ('Migration in progress', 'Routing façade -> New order service: owns orders since phase 1 -> Orders DB\n'
                                      'Routing façade -> Legacy monolith: everything not yet migrated -> Legacy DB\n'
                                      'Legacy DB ~> CDC stream: keeps the new DB in sync during transition ~> Orders DB')),
        h3('Synchronous or asynchronous communication'),
        table(('', 'Synchronous (HTTP, gRPC)', 'Asynchronous (queue, stream, events)'),
              ('Caller waits for', 'The answer', 'Only the hand-off'),
              ('Coupling', 'Temporal: both must be up', 'Decoupled in time'),
              ('Failure handling', 'Timeouts, retries, circuit breakers', 'Retries, DLQs, idempotent consumers'),
              ('Consistency', 'Immediate result', 'Eventual'),
              ('Use for', 'Queries and commands that need an immediate answer', 'Side effects, fan-out, long work, smoothing spikes')),
        warn('Microservices are not automatically better than a monolith. They trade in-process calls and local transactions for network '
             'calls, distributed transactions, versioned contracts and a deployment platform. Split when team autonomy or independent '
             'scaling pays for that cost, along real domain boundaries.'),
        answer('I default to a modular monolith with clear domain boundaries and split out services where a part needs independent '
               'scaling, release cadence or team ownership. Clients enter through an API gateway (and a BFF where clients differ), '
               'services talk synchronously when they need an answer and through events for side effects, and legacy systems are '
               'replaced with the strangler fig pattern rather than a big-bang rewrite.'),
        followups(('How do you find service boundaries?', 'From the domain (bounded contexts in domain-driven design): things that change '
                   'together and share invariants stay together; each service owns its data. If two services must always deploy together, '
                   'they are one service.'),
                  ('What do you need in place before adopting microservices?', 'Automated CI/CD per service, centralised logging, metrics and '
                   'tracing, service discovery, a way to manage configuration and secrets, and on-call ownership per service.')),
        refs(('Martin Fowler: Microservices', 'https://martinfowler.com/articles/microservices.html'),
             ('Martin Fowler: Strangler Fig Application', 'https://martinfowler.com/bliki/StranglerFigApplication.html'),
             ('Microsoft Azure Architecture Center: cloud design patterns', 'https://learn.microsoft.com/en-us/azure/architecture/patterns/'),
             ('Alistair Cockburn: Hexagonal architecture', 'https://alistair.cockburn.us/hexagonal-architecture/')),
    )


def api_design():
    return chapter('sd-api-design', 'API and Service Design', 'Intermediate',
        h3('Resource modelling and conventions'),
        table(('Operation', 'Method and path', 'Success', 'Idempotent?'),
              ('List orders of a customer', 'GET /v1/customers/{id}/orders?status=open&limit=50&cursor=…', '200', 'Yes (safe)'),
              ('Get one order', 'GET /v1/orders/{order_id}', '200, 404', 'Yes (safe)'),
              ('Create an order', 'POST /v1/orders with an Idempotency-Key header', '201 with Location', 'Only with the idempotency key'),
              ('Replace an order\'s address', 'PUT /v1/orders/{id}/shipping-address', '200', 'Yes'),
              ('Partially update', 'PATCH /v1/orders/{id}', '200', 'Depends on the patch format'),
              ('Cancel', 'POST /v1/orders/{id}/cancel (an action) or DELETE', '202 or 204', 'Make it idempotent: cancelling twice returns the same state')),
        contract('''
            POST /v1/orders
            Authorization: Bearer <access token>
            Idempotency-Key: 6f1c2a9e-1d7b-4a53-9b51-3c2f0e8d7a10
            Content-Type: application/json

            {"customer_id": "c-42", "items": [{"sku": "sku-1", "qty": 2}], "currency": "INR"}

            201 Created
            Location: /v1/orders/o-9001
            {"order_id": "o-9001", "status": "PENDING_PAYMENT", "total": {"amount": "1998.00", "currency": "INR"}}

            409 Conflict          (same Idempotency-Key reused with a different body)
            Content-Type: application/problem+json
            {"type": "https://api.example.com/problems/idempotency-key-reuse",
             "title": "Idempotency key already used with a different request", "status": 409}
        '''),
        h3('Versioning and compatibility'),
        p('Version in the path (`/v1/`) or a header. Within a version, only make **backward-compatible** changes: add optional fields and '
          'new endpoints; never remove or rename fields, change types or tighten validation. Clients must ignore unknown fields. Publish '
          'the contract (OpenAPI for REST, `.proto` files for gRPC), test it in CI (contract tests), and announce deprecations with a date.'),
        h3('Pagination'),
        p('**Offset pagination** (`?offset=1000&limit=50`) is simple but slow for deep pages (the database still walks the skipped rows) '
          'and shifts when rows are inserted. **Cursor (keyset) pagination** returns an opaque cursor encoding the last row\'s sort key; '
          'the next query continues with `WHERE (created_at, id) < (cursor values)`, which uses an index and is stable under inserts.'),
        py('''
            import base64, json, sqlite3
            db = sqlite3.connect(":memory:")
            db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, created_at INTEGER)")
            db.executemany("INSERT INTO orders VALUES (?, ?)", [(i, 1000 + i // 3) for i in range(1, 11)])   # ties in created_at
            db.execute("CREATE INDEX ix ON orders (created_at, id)")

            def page(cursor=None, limit=4):
                if cursor:
                    c = json.loads(base64.urlsafe_b64decode(cursor))
                    rows = db.execute("SELECT id, created_at FROM orders WHERE (created_at, id) < (?, ?) "
                                      "ORDER BY created_at DESC, id DESC LIMIT ?", (c["t"], c["id"], limit)).fetchall()
                else:
                    rows = db.execute("SELECT id, created_at FROM orders ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)).fetchall()
                nxt = base64.urlsafe_b64encode(json.dumps({"t": rows[-1][1], "id": rows[-1][0]}).encode()).decode() if len(rows) == limit else None
                return [r[0] for r in rows], nxt

            ids, cur = page()
            print("page 1:", ids)
            db.execute("INSERT INTO orders VALUES (11, 1004)")        # a new order arrives between page requests
            ids, cur = page(cur); print("page 2:", ids, "(no duplicates, no gaps despite the insert)")
            ids, cur = page(cur); print("page 3:", ids, "| next cursor:", cur)
        ''', 'SQLite supports row-value comparisons from version 3.15, as PostgreSQL and MySQL 8 do.'),
        h3('Rate limiting algorithms'),
        table(('Algorithm', 'How it works', 'Pros', 'Cons'),
              ('Fixed window counter', 'Count requests per key per calendar window (per minute)', 'Tiny state, simple', 'Up to 2× the limit at a window boundary'),
              ('Sliding window log', 'Keep each request timestamp; count those in the last window', 'Exact', 'Memory grows with the limit'),
              ('Sliding window counter', 'Weighted mix of the current and previous window counts', 'Smooth, small state', 'Approximate'),
              ('Token bucket', 'Tokens refill at a steady rate up to a capacity; each request spends one', 'Allows controlled bursts; two numbers per key', 'Burst size must be chosen'),
              ('Leaky bucket', 'Requests queue and leave at a constant rate', 'Perfectly smooth output', 'Adds queueing delay; bursts wait')),
        py('''
            class TokenBucket:
                def __init__(self, rate, capacity):
                    self.rate, self.capacity, self.tokens, self.t = rate, capacity, capacity, 0.0
                def allow(self, now):
                    self.tokens = min(self.capacity, self.tokens + (now - self.t) * self.rate)
                    self.t = now
                    if self.tokens >= 1:
                        self.tokens -= 1
                        return True
                    return False

            class FixedWindow:
                def __init__(self, limit, window):
                    self.limit, self.window, self.counts = limit, window, {}
                def allow(self, now):
                    w = int(now // self.window)
                    self.counts[w] = self.counts.get(w, 0) + 1
                    return self.counts[w] <= self.limit

            # 10 requests/second allowed. A client sends 10 requests at t=0.95 s and 10 more at t=1.05 s.
            burst = [0.95] * 10 + [1.05] * 10
            fw, tb = FixedWindow(10, 1.0), TokenBucket(rate=10, capacity=10)
            print("fixed window accepted:", sum(fw.allow(t) for t in burst), "of 20 within 0.1 s (boundary burst)")
            print("token bucket accepted:", sum(tb.allow(t) for t in burst), "of 20 (capacity 10 + 1 token refilled in 0.1 s)")
        '''),
        h3('Errors, validation and authentication'),
        ul('Return consistent error bodies: RFC 9457 problem details (`type`, `title`, `status`, `detail`) and stable machine-readable codes.',
           'Use status codes precisely: 400 invalid input, 401 not authenticated, 403 not allowed, 404 not found, 409 conflict, 422 semantically invalid, 429 rate limited (with `Retry-After`), 503 overloaded.',
           'Validate at the edge against the schema (types, ranges, sizes) and again in the domain for business rules.',
           'Authenticate with OAuth 2.0 access tokens (or mutual TLS between services); authorise per resource, not just per endpoint, to avoid insecure direct object references.'),
        answer('I model resources with nouns and standard methods, make every mutating endpoint idempotent (natively or with an '
               'Idempotency-Key), paginate with cursors, version and evolve contracts only compatibly, return problem-details errors with '
               'precise status codes, and protect the API with token-bucket rate limits per client at the gateway.'),
        mistakes('Offset pagination over large, changing tables.', 'Breaking changes inside a published version.', 'Retrying POSTs without idempotency keys.',
                 'Rate limiting only per IP address, which punishes users behind NAT and misses distributed abuse.'),
        followups(('How do you rate-limit across 50 gateway instances?', 'Keep counters in a shared store (Redis with an atomic Lua script '
                   'or INCR with expiry) keyed by client, or give each instance a local share of the limit and accept approximation. See '
                   'the distributed rate limiter case study.'),
                  ('PUT or PATCH?', 'PUT replaces the whole resource and is idempotent; PATCH applies a partial change. JSON Merge Patch is '
                   'idempotent; JSON Patch operations such as "add to array" may not be.')),
        refs(('RFC 9110: HTTP semantics', 'https://www.rfc-editor.org/rfc/rfc9110'), ('RFC 9457: Problem Details for HTTP APIs', 'https://www.rfc-editor.org/rfc/rfc9457'),
             ('OpenAPI Specification', 'https://spec.openapis.org/oas/latest.html'),
             ('Google API Design Guide', 'https://cloud.google.com/apis/design'),
             ('Stripe: rate limiters', 'https://stripe.com/blog/rate-limiters')),
    )


def storage_arch():
    return chapter('sd-storage-arch', 'Storage Architecture', 'Intermediate',
        table(('Type', 'Access', 'Strength', 'Typical use', 'Examples'),
              ('Block storage', 'Raw volumes attached to one machine', 'Low latency, random I/O', 'Database data files, boot volumes', 'EBS, Persistent Disk, Azure Managed Disks'),
              ('File storage', 'Shared POSIX file system over the network', 'Many machines share files with familiar semantics', 'Shared home directories, legacy apps, ML training data', 'EFS, FSx, Azure Files, Filestore'),
              ('Object storage', 'HTTP API, whole objects by key', 'Practically unlimited, very durable, cheap per GB', 'Data lakes, backups, media, logs', 'Amazon S3, Azure Blob / ADLS Gen2, Google Cloud Storage'),
              ('Distributed file system', 'File API over a cluster of commodity disks', 'Data locality for batch processing', 'On-premises Hadoop', 'HDFS')),
        h3('Object storage in system design'),
        ul('**Consistency:** Amazon S3 has provided strong read-after-write consistency for all objects since December 2020, including overwrites and deletes and list after write. Check the current guarantees of other stores in their documentation.',
           '**Throughput:** spread load over key prefixes; S3 documents request rates per prefix, and many parallel connections reach high aggregate throughput.',
           '**Multipart upload:** large objects upload in parts in parallel and resume after failures; abort incomplete uploads with a lifecycle rule so orphaned parts do not accumulate cost.',
           '**Tiering and lifecycle:** move objects to infrequent-access and archive classes by age; archive classes have retrieval delays and minimum storage durations.',
           '**Metadata:** listing millions of keys is slow; table formats (Delta, Iceberg, Hudi) and catalogues keep file lists in metadata so queries do not list directories.',
           '**Hierarchical namespace:** ADLS Gen2 adds real directories with atomic renames, which helps engines that rename output directories.'),
        h3('Durability, replication and erasure coding'),
        py('''
            # storage overhead and loss tolerance for the same 6 units of data
            schemes = {"3-way replication": (6 * 3, 2), "RS(6,3) erasure coding": (6 + 3, 3), "RS(10,4) erasure coding": None}
            for name, v in schemes.items():
                if v is None:
                    print(f"{name:26}: overhead {(10 + 4) / 10:.1f}x, survives any 4 lost fragments of a stripe")
                    continue
                stored, survives = v
                print(f"{name:26}: overhead {stored / 6:.1f}x, survives any {survives} lost copies/fragments")
        '''),
        p('Erasure coding stores data fragments plus parity fragments; any k of the k+m fragments rebuild the data. It halves the overhead '
          'of triple replication for similar or better fault tolerance, at the cost of CPU and network during reads of lost fragments and '
          'during rebuilds. HDFS supports erasure-coding policies (Hadoop 3); object stores use it internally.'),
        h3('Content delivery networks'),
        p('A CDN caches content at edge locations near users. Static assets get long TTLs with content-hashed file names (a new deploy '
          'gets new names, so no invalidation is needed); dynamic but cacheable responses get short TTLs; personalised responses bypass '
          'the cache or vary on a small set of headers. CDNs also absorb traffic spikes and some attacks before they reach the origin.'),
        table(('Need', 'Choose', 'Why'),
              ('Petabytes of analytics data read by many engines', 'Object storage with an open table format', 'Cheap, durable, decoupled from compute'),
              ('A relational database\'s data files', 'Block storage (or the managed database\'s own storage)', 'Low-latency random I/O'),
              ('Many servers editing the same files', 'Managed file storage', 'Shared POSIX semantics'),
              ('Global delivery of images and video', 'Object storage behind a CDN', 'Edge caching, origin offload'),
              ('Seven-year regulatory archive', 'Object storage archive class with object lock (WORM)', 'Lowest cost, immutability for retention')),
        warn('Replication protects against hardware loss, not against deletes and corruption. Use versioning, object lock and backups '
             'in a separate account for data you cannot lose.', 'Replication versus backup'),
        answer('I choose storage by access pattern: block storage for databases, shared file storage when many machines need POSIX files, '
               'object storage for data lakes, media and backups, with lifecycle tiering to cut cost and a CDN in front for global reads. '
               'I rely on erasure coding or the provider\'s redundancy for durability and add versioning, object lock and separate '
               'backups for protection against deletion and corruption.'),
        followups(('Why do data lakes on object storage need table formats?', 'Object stores have no atomic multi-file commit or cheap '
                   'directory listing; a table format adds a transaction log, so writers commit atomically, readers see consistent '
                   'snapshots, and query planning reads metadata instead of listing files.'),
                  ('How do you serve 10 GB video files to millions of users?', 'Store them in object storage, transcode into segments '
                   '(HLS or DASH), serve segments through a CDN with long TTLs, and use signed URLs for access control.')),
        see(('s3', 'Amazon S3 guide'), ('lake', 'Data Lake guide'), ('delta', 'Delta Lake guide'), ('iceberg', 'Apache Iceberg guide')),
        refs(('Amazon S3 strong consistency', 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel'),
             ('Amazon S3 performance guidelines', 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html'),
             ('HDFS erasure coding', 'https://hadoop.apache.org/docs/stable/hadoop-project-dist/hadoop-hdfs/HDFSErasureCoding.html'),
             ('Azure Data Lake Storage hierarchical namespace', 'https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-namespace')),
    )


def chapters():
    from sysdesign import hld_cases
    return [patterns(), api_design(), storage_arch()] + hld_cases.chapters()
