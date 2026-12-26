"""System Design track 2, part B: distributed transactions, reliability, security and observability (modules 14 to 17)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)


def transactions():
    return chapter('sd-dist-transactions', 'Distributed Transactions and Patterns', 'Advanced',
        p('When one business action changes data in several services or databases, there is no single local transaction to make it '
          'atomic. The options are a distributed commit protocol, or a sequence of local transactions with compensation and careful '
          'handling of duplicates.'),
        concept('Two-phase commit (2PC)', what='A coordinator asks every participant to **prepare** (make the change durable but '
                'reversible, and promise to commit); if all vote yes it tells them to **commit**, otherwise to abort. It gives atomicity '
                'across resources.',
                cons=('Blocking: if the coordinator fails after participants voted yes, they hold locks until it recovers.',
                      'Latency of two round trips to every participant, and throughput limited by the slowest one.',
                      'Every participant must support the protocol (XA); most cloud services and message brokers across vendors do not.'),
                pros=('Atomic outcome across databases that support it.', 'Familiar semantics for developers.'),
                alts='Use 2PC inside one database cluster (distributed SQL databases do this internally, with consensus-replicated '
                     'coordinators that remove the blocking problem). Across services, prefer sagas.'),
        concept('Saga pattern', what='A saga is a sequence of local transactions; each step publishes an event or replies, and if a '
                'later step fails, earlier steps are undone by **compensating transactions** (refund the payment, release the stock). '
                'The system is eventually consistent: intermediate states are visible, so design them as real business states '
                '("payment pending").',
                how=table(('Style', 'How steps are coordinated', 'Good for', 'Watch out for'),
                          ('Choreography', 'Each service reacts to the previous service\'s event', 'Few steps, loosely coupled teams', 'Hard to see the whole flow; cyclic dependencies'),
                          ('Orchestration', 'A central orchestrator (a workflow engine or Step Functions) tells each service what to do', 'Many steps, complex branching, visibility', 'The orchestrator becomes critical; keep business logic in the services'))),
        py('''
            class Step:
                def __init__(self, name, action, compensate):
                    self.name, self.action, self.compensate = name, action, compensate

            def run_saga(steps, order):
                done = []
                for s in steps:
                    try:
                        s.action(order)
                        done.append(s)
                        print(f"  ok      {s.name}")
                    except Exception as e:
                        print(f"  FAILED  {s.name}: {e}")
                        for prev in reversed(done):            # compensate in reverse order
                            prev.compensate(order)
                            print(f"  undo    {prev.name}")
                        return "cancelled"
                return "completed"

            stock = {"sku-1": 1}
            def reserve(o):
                if stock[o["sku"]] < 1: raise RuntimeError("out of stock")
                stock[o["sku"]] -= 1
            def release(o): stock[o["sku"]] += 1
            def charge(o):
                if o["card"] == "declined": raise RuntimeError("card declined")
            def refund(o): pass
            def ship(o): pass

            saga = [Step("reserve stock", reserve, release), Step("charge card", charge, refund), Step("create shipment", ship, lambda o: None)]
            print("order A:"); print(" ", run_saga(saga, {"sku": "sku-1", "card": "declined"}), "| stock left:", stock["sku-1"])
            print("order B:"); print(" ", run_saga(saga, {"sku": "sku-1", "card": "ok"}), "| stock left:", stock["sku-1"])
        '''),
        p('Compensations must be idempotent (they may be retried) and must succeed eventually; some actions cannot be undone (an email '
          'sent), so order the steps to put irreversible ones last.'),
        concept('Transactional outbox', what='The dual-write problem: a service updates its database and publishes an event; if it crashes '
                'between the two, they disagree. The outbox pattern writes the event into an **outbox table in the same local transaction** '
                'as the business change. A separate relay (a poller, or CDC such as Debezium reading the database log) publishes outbox '
                'rows to the broker and marks them sent. Publication is at-least-once, so consumers deduplicate by event id.',
                how=py('''
                    import sqlite3, json
                    db = sqlite3.connect(":memory:")
                    db.executescript("""
                        CREATE TABLE orders (id TEXT PRIMARY KEY, status TEXT);
                        CREATE TABLE outbox (event_id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT, payload TEXT, sent INTEGER DEFAULT 0);
                    """)

                    def place_order(order_id):
                        with db:                       # one local transaction: both rows or neither
                            db.execute("INSERT INTO orders VALUES (?, 'PLACED')", (order_id,))
                            db.execute("INSERT INTO outbox (topic, payload) VALUES ('orders', ?)",
                                       (json.dumps({"type": "OrderPlaced", "order_id": order_id}),))

                    broker = []
                    def relay():
                        rows = db.execute("SELECT event_id, topic, payload FROM outbox WHERE sent = 0 ORDER BY event_id").fetchall()
                        for eid, topic, payload in rows:
                            broker.append((eid, topic, payload))       # publish (may repeat if we crash before the update)
                            with db:
                                db.execute("UPDATE outbox SET sent = 1 WHERE event_id = ?", (eid,))

                    place_order("o-1"); place_order("o-2")
                    try:
                        with db:
                            db.execute("INSERT INTO orders VALUES ('o-1', 'PLACED')")   # duplicate id: the transaction fails
                            db.execute("INSERT INTO outbox (topic, payload) VALUES ('orders', '{}')")
                    except sqlite3.IntegrityError:
                        print("failed order wrote no event either")
                    relay()
                    print("published:", [json.loads(p)["order_id"] for _, _, p in broker])
                    print("unsent outbox rows:", db.execute("SELECT COUNT(*) FROM outbox WHERE sent = 0").fetchone()[0])
                ''')),
        defs(('Inbox pattern', 'The consumer-side mirror of the outbox: store each received message id in an inbox table in the same transaction as its effect, and skip ids already present (the idempotent consumer shown in the Messaging chapter).'),
             ('Idempotency key', 'A client-generated unique id sent with a request (for example the `Idempotency-Key` header). The server stores the key with the result; a retry with the same key returns the stored result instead of acting again.'),
             ('Event sourcing', 'Store the sequence of events (deposited 100, withdrew 30) as the source of truth and derive current state by replaying them. Gives a full audit trail and time travel; costs schema evolution of old events, snapshots for speed, and harder queries.'),
             ('CQRS', 'Command Query Responsibility Segregation: writes go to a model optimised for validation and transactions; reads go to separate, denormalised read models updated from events. Read models are eventually consistent.')),
        py('''
            events = []                                     # the event store: append-only
            def deposit(acc, amt): events.append(("Deposited", acc, amt))
            def withdraw(acc, amt):
                if balance(acc) < amt: raise ValueError("insufficient funds")
                events.append(("Withdrew", acc, amt))
            def balance(acc, upto=None):
                total = 0
                for kind, a, amt in events[:upto]:
                    if a == acc: total += amt if kind == "Deposited" else -amt
                return total

            deposit("acc-9", 100); withdraw("acc-9", 30); deposit("acc-9", 5)
            try: withdraw("acc-9", 500)
            except ValueError as e: print("rejected:", e)
            print("current balance:", balance("acc-9"))
            print("balance after the first two events (time travel):", balance("acc-9", upto=2))
            print("audit trail:", events)
        '''),
        h3('Eventual consistency in business workflows'),
        p('Design the in-between states explicitly and show them to users ("Payment processing"), set timeouts after which a saga '
          'compensates, reconcile periodically (compare the payment provider\'s settlement file with your ledger), and make every step '
          'and every compensation idempotent so duplicates and retries are harmless.'),
        answer('Across services I avoid two-phase commit and use sagas: local transactions with compensations, orchestrated when the flow '
               'is complex. I publish events with the transactional outbox so the database and the event stream never disagree, make '
               'consumers idempotent with an inbox or idempotency keys, and reconcile against external systems of record.'),
        mistakes('Writing to the database and publishing to the broker as two separate steps.', 'Compensations that are not idempotent.',
                 'Placing irreversible steps (emails, external payouts) early in a saga.', 'Using event sourcing for simple CRUD data with no audit need.'),
        followups(('A payment API times out. Did the charge happen?', 'Unknown. Retry with the same idempotency key so the provider returns the '
                   'original result instead of charging twice; if the provider has no idempotency support, query the charge status by '
                   'your reference before retrying, and reconcile daily.'),
                  ('When is 2PC still reasonable?', 'Inside one database system that implements it well (distributed SQL), or across a '
                   'small number of resources you control that support XA, when strict atomicity outweighs the availability cost.')),
        refs(('Garcia-Molina and Salem 1987: Sagas', 'https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf'),
             ('microservices.io: Transactional outbox', 'https://microservices.io/patterns/data/transactional-outbox.html'),
             ('Debezium: outbox event router', 'https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html'),
             ('Stripe API: idempotent requests', 'https://docs.stripe.com/api/idempotent_requests')),
    )


def reliability():
    return chapter('sd-reliability', 'Reliability and Fault Tolerance', 'Advanced',
        defs(('Availability', 'The share of time (or of requests) the system serves correctly. Measured against an SLO.'),
             ('Reliability', 'The system performs its function correctly over time, including under faults.'),
             ('Durability', 'Data, once acknowledged, is not lost. A system can be unavailable yet durable (down, but no data lost), or available yet losing data.'),
             ('Fault tolerance', 'Continuing to work despite component failures, through redundancy and isolation.'),
             ('Redundancy', 'Spare components (N+1, N+2) across independent failure domains: hosts, racks, zones, regions.')),
        warn('Availability and durability are different promises. Replicating to three nodes in one zone improves availability against '
             'a host failure but not against losing the zone; an object store can promise very high durability while its availability SLA '
             'is far lower.', 'Do not confuse'),
        h3('Retries with exponential backoff and jitter'),
        p('Retry only failures that may be transient (timeouts, 503, throttling), only idempotent operations (or ones made idempotent '
          'with a key), with a cap on attempts and a total deadline. **Exponential backoff** spaces retries out; **jitter** randomises them '
          'so thousands of clients do not retry in lockstep. Retrying at every layer multiplies load (3 layers × 3 retries = 27 calls), '
          'so retry at one layer and use a **retry budget** (for example, retries may add at most 10% to traffic).'),
        py('''
            import random
            random.seed(2)
            def backoff(attempt, base=0.1, cap=10.0):
                """'Full jitter': a random wait between 0 and the exponential ceiling."""
                return random.uniform(0, min(cap, base * 2 ** attempt))
            for a in range(6):
                print(f"attempt {a}: ceiling {min(10.0, 0.1 * 2 ** a):5.1f}s, waited {backoff(a):5.2f}s")

            # why jitter matters: 1,000 clients fail at t=0 and retry
            def peak(jitter):
                times = [(backoff(1) if jitter else 0.2) for _ in range(1000)]
                buckets = {}
                for t in times: buckets[round(t, 2)] = buckets.get(round(t, 2), 0) + 1
                return max(buckets.values())
            print(f"largest burst in one 10 ms slot: no jitter {peak(False)}, with jitter {peak(True)}")
        '''),
        h3('Circuit breakers, bulkheads and timeouts'),
        py('''
            class CircuitBreaker:
                """Closed: calls pass. Open: fail fast. Half-open: let one trial call through after a cool-down."""
                def __init__(self, threshold=3, cooldown=5):
                    self.state, self.failures, self.threshold, self.cooldown, self.opened_at = "closed", 0, threshold, cooldown, None
                def call(self, fn, now):
                    if self.state == "open":
                        if now - self.opened_at < self.cooldown:
                            return "fail fast (dependency not called)"
                        self.state = "half-open"
                    try:
                        result = fn()
                    except Exception:
                        self.failures += 1
                        if self.state == "half-open" or self.failures >= self.threshold:
                            self.state, self.opened_at = "open", now
                        return f"error -> state {self.state}"
                    self.state, self.failures = "closed", 0
                    return f"{result} -> state closed"

            healthy = {"up": False}
            def dependency():
                if not healthy["up"]: raise TimeoutError()
                return "ok"
            cb = CircuitBreaker()
            for t in range(10):
                if t == 7: healthy["up"] = True
                print(f"t={t}: {cb.call(dependency, now=t)}")
        '''),
        defs(('Bulkhead', 'Separate resource pools (threads, connections, instances) per dependency or customer tier, so one slow dependency cannot exhaust everything.'),
             ('Timeouts', 'Every remote call gets one, derived from the caller\'s deadline and the dependency\'s measured latency (above its P99.9, below the caller\'s budget). Propagate deadlines downstream.'),
             ('Graceful degradation', 'Serve a reduced result instead of an error: cached recommendations, a default ranking, read-only mode.'),
             ('Load shedding', 'Reject excess work early with a cheap error, prioritising critical requests (see the Performance chapter).')),
        h3('Cascading failures'),
        p('A cascade starts when one component slows, callers hold threads and connections while they wait, retries add load, and the '
          'callers themselves become slow or crash, spreading the failure upstream. Defences in order of importance: timeouts, bounded '
          'queues and load shedding, retry budgets with jitter, circuit breakers, bulkheads, and capacity headroom. Single points of '
          'failure (one database, one DNS provider, one deploy pipeline, one configuration file) deserve the same scrutiny as servers.'),
        h3('Disaster recovery'),
        defs(('RPO (recovery point objective)', 'How much data, measured in time, you can afford to lose. Set by how often data is copied elsewhere.'),
             ('RTO (recovery time objective)', 'How long the service may be down. Set by how much of the standby is already running and how automated recovery is.')),
        table(('Strategy', 'Standby state', 'Typical RPO / RTO', 'Cost'),
              ('Backup and restore', 'Backups only; rebuild on demand', 'Hours / hours to a day', 'Lowest'),
              ('Pilot light', 'Data replicated; core services off or minimal', 'Minutes / tens of minutes to hours', 'Low'),
              ('Warm standby', 'A scaled-down copy running and replicated', 'Seconds to minutes / minutes', 'Medium'),
              ('Active-active (multi-site)', 'Full capacity in each region serving traffic', 'Near zero / near zero (if conflicts are handled)', 'Highest')),
        p('The ranges are indicative; the actual RPO and RTO come from your replication lag, automation and rehearsals. **Active-passive** '
          'runs one region and fails over; **active-active** serves from all regions and must handle concurrent writes (partition writes '
          'by home region, or use conflict resolution).'),
        warn('Replication is not a backup. A bad deployment, a dropped table or ransomware replicates to every replica within seconds. '
             'Keep point-in-time backups, ideally immutable and in a separate account, and test restores regularly.', 'Replication versus backup'),
        h3('Independent and correlated failures'),
        py('''
            a = 0.999          # one replica
            print(f"two replicas, independent failures: {1 - (1 - a)**2:.4%}")
            # correlated: a shared cause (same zone, same bad config push) takes both down 30% of the times one fails
            p_fail = 1 - a
            both_down = p_fail * (0.3 + 0.7 * p_fail)
            print(f"two replicas, 30% of failures shared: {1 - both_down:.4%}")
            print(f"downtime per year: independent {(1-a)**2*525_960:.1f} min, correlated {both_down*525_960:.0f} min")
        '''),
        p('**Chaos engineering** tests these assumptions on purpose: inject failures (kill instances, add latency, block a zone) in a '
          'controlled way, starting in test environments, with a clear hypothesis and an abort switch, to find correlated failure modes '
          'before real incidents do.'),
        answer('I separate availability from durability, put redundancy across independent failure domains, give every call a timeout, '
               'retry only idempotent operations with capped exponential backoff, jitter and a retry budget, and wrap dependencies in '
               'circuit breakers and bulkheads so failures degrade gracefully instead of cascading. DR is chosen from the RPO and RTO '
               'the business needs, backups are separate from replication, and both failover and restore are rehearsed.'),
        mistakes('Retries without jitter or limits (retry storms).', 'Treating replicas as backups.', 'Assuming failures are independent.',
                 'A DR plan that has never been executed.'),
        followups(('Your service calls five dependencies, each 99.9% available. What is your availability, and how do you raise it?',
                   'About 99.5% if all are needed in series. Raise it by removing dependencies from the critical path (asynchronous calls, '
                   'caching, graceful degradation) rather than only making each one more reliable.'),
                  ('How do you choose between warm standby and active-active?', 'From the RTO/RPO the business will pay for, and whether the '
                   'data model can accept writes in two regions. Active-active needs conflict handling or write partitioning and doubles '
                   'capacity cost; warm standby is simpler and often enough.')),
        refs(("Amazon Builders' Library: Timeouts, retries and backoff with jitter", 'https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/'),
             ('Google SRE book: Addressing Cascading Failures', 'https://sre.google/sre-book/addressing-cascading-failures/'),
             ('AWS whitepaper: Disaster recovery of workloads on AWS', 'https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html'),
             ('Principles of Chaos Engineering', 'https://principlesofchaos.org/')),
    )


def security():
    return chapter('sd-security', 'Security and Governance', 'Advanced',
        defs(('Authentication', 'Proving who a caller is (password plus MFA, certificate, signed token).'),
             ('Authorization', 'Deciding what an authenticated caller may do.'),
             ('OAuth 2.0', 'A framework for delegated authorization: a client obtains an access token from an authorization server to call an API on a user\'s or its own behalf. Use the authorization code flow with PKCE for user-facing apps and client credentials for service-to-service.'),
             ('OpenID Connect (OIDC)', 'An identity layer on OAuth 2.0: adds an ID token (a JWT) describing the authenticated user. Use it for login; OAuth alone is not authentication.'),
             ('JWT', 'A signed (and optionally encrypted) token: header.payload.signature, base64url encoded. Verifiable without a database call; hard to revoke before expiry, so keep lifetimes short.'),
             ('SAML 2.0', 'XML-based single sign-on, common in enterprise identity federation.'),
             ('IAM', 'Identity and access management: identities, roles and policies that grant permissions.'),
             ('RBAC', 'Role-based access control: permissions attach to roles, users get roles.'),
             ('ABAC', 'Attribute-based access control: rules evaluate attributes of the user, resource and context (department, data classification, region).'),
             ('Least privilege', 'Grant only the permissions needed, for only as long as needed.'),
             ('Zero trust', 'No implicit trust from network location: authenticate and authorise every request, encrypt everywhere, verify device and context.')),
        py('''
            import base64, hashlib, hmac, json, time
            def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
            def unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

            SECRET = b"demo-only-secret"          # real systems keep keys in a KMS or secret manager and rotate them
            def sign(claims):
                head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
                body = b64(json.dumps(claims).encode())
                sig = b64(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
                return f"{head}.{body}.{sig}"
            def verify(token, now):
                head, body, sig = token.split(".")
                good = b64(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
                if not hmac.compare_digest(sig, good): return "invalid signature"
                claims = json.loads(unb64(body))
                if now >= claims["exp"]: return "expired"
                return f"valid for {claims['sub']} with scope {claims['scope']}"

            now = 1_700_000_000
            t = sign({"sub": "user-42", "scope": "orders:read", "exp": now + 900})
            print(verify(t, now))
            h, b, s = t.split(".")
            forged = b64(json.dumps({"sub": "user-42", "scope": "orders:admin", "exp": now + 900}).encode())
            print("tampered payload:", verify(f"{h}.{forged}.{s}", now))
            print("16 minutes later:", verify(t, now + 960))
        ''', 'Shows the mechanism only; in production use a maintained library and asymmetric keys (RS256 or ES256) so services verify without holding the signing key.'),
        py('''
            # RBAC answers "can this role do this action?"; ABAC adds attributes of the data and the request
            ROLE_PERMS = {"analyst": {"read"}, "engineer": {"read", "write"}}
            def allowed(user, action, resource):
                if action not in ROLE_PERMS[user["role"]]:
                    return False
                if resource["classification"] == "restricted" and "pii" not in user["clearances"]:
                    return False
                return resource["region"] == user["region"]          # data residency rule
            analyst = {"role": "analyst", "clearances": set(), "region": "eu"}
            table_ = {"classification": "restricted", "region": "eu"}
            print("analyst reads restricted EU table:", allowed(analyst, "read", table_))
            analyst["clearances"].add("pii")
            print("after PII clearance:", allowed(analyst, "read", table_))
            print("same analyst reads a US table:", allowed(analyst, "read", {"classification": "public", "region": "us"}))
        '''),
        h3('Protecting data'),
        table(('Control', 'What it does', 'Notes'),
              ('Encryption in transit', 'TLS on every hop, including inside the VPC', 'Mutual TLS authenticates services to each other'),
              ('Encryption at rest', 'Disks, objects and backups encrypted', 'Mostly a checkbox in managed services; the key policy is the real control'),
              ('Envelope encryption with a KMS', 'Data keys encrypt data; a master key in a KMS encrypts the data keys', 'Rotation and access to the master key are audited'),
              ('Secrets management', 'Credentials in a secret manager, fetched at runtime, rotated', 'Never in code, images or environment files in git'),
              ('Tokenization', 'Replace a sensitive value (card number) with a token; the mapping lives in a secured vault', 'Reduces the systems in scope for card-data rules'),
              ('Masking', 'Show a redacted form (****1234) to users without clearance', 'Static masking for test data; dynamic masking at query time'),
              ('Audit logging', 'Who did what, when, from where; tamper-evident storage', 'CloudTrail, database audit logs, data access logs'),
              ('Network segmentation and private connectivity', 'Private subnets, security groups, private endpoints, no public data stores', 'Limits blast radius'),
              ('Classification and retention', 'Label data (public, internal, confidential, restricted) and delete it when retention ends', 'Drives masking, access rules and lifecycle policies')),
        h3('Regulations, standards and principles'),
        table(('Name', 'What it is', 'Design implications'),
              ('GDPR', 'EU regulation (law) on personal data', 'Lawful basis, data minimisation, rights to access and erasure, breach notification, rules on transfers outside the EU'),
              ('PCI DSS', 'Industry security standard from the PCI Security Standards Council for card data', 'Scope reduction by tokenization, network segmentation, encryption, access control, logging, testing'),
              ('BCBS 239', 'Principles from the Basel Committee on Banking Supervision for risk data aggregation and reporting at banks, applied by supervisors', 'Accurate, complete, timely risk data; lineage and reconciliation; governance and data ownership')),
        warn('No architecture makes an organisation compliant by itself. Compliance is a legal and organisational outcome, assessed by '
             'auditors or regulators against processes, evidence and controls. Architecture can support controls (encryption, lineage, '
             'access logs); say "supports" or "helps meet", never "is compliant".', 'Compliance claims'),
        answer('I separate authentication (OIDC for users, workload identities or mutual TLS for services) from authorization (least-'
               'privilege roles, ABAC for data rules), encrypt in transit and at rest with keys in a KMS, keep secrets in a secret '
               'manager, tokenize or mask sensitive fields, and log every access. Regulations such as GDPR, standards such as PCI DSS and '
               'principles such as BCBS 239 shape the controls, but compliance is demonstrated through evidence, not claimed by design.'),
        mistakes('Using OAuth access tokens as proof of identity instead of OIDC ID tokens.', 'Long-lived JWTs with no revocation strategy.',
                 'Secrets in environment files committed to git.', 'Saying an architecture "is GDPR compliant".'),
        followups(('How do you revoke a JWT before it expires?', 'Keep access tokens short-lived (minutes) with refresh tokens that can be '
                   'revoked; for urgent cases keep a small deny-list of token ids checked at the gateway.'),
                  ('Where does tokenization beat encryption?', 'When most systems only need a stable reference to the value, not the value '
                   'itself: they store tokens and fall outside the sensitive scope; only the vault can detokenize.')),
        refs(('RFC 6749: OAuth 2.0', 'https://www.rfc-editor.org/rfc/rfc6749'), ('OpenID Connect Core 1.0', 'https://openid.net/specs/openid-connect-core-1_0.html'),
             ('RFC 7519: JSON Web Token', 'https://www.rfc-editor.org/rfc/rfc7519'), ('NIST SP 800-207: Zero Trust Architecture', 'https://csrc.nist.gov/pubs/sp/800/207/final'),
             ('OWASP Top 10', 'https://owasp.org/www-project-top-ten/'), ('BIS: BCBS 239 principles', 'https://www.bis.org/publ/bcbs239.htm'),
             ('PCI Security Standards Council', 'https://www.pcisecuritystandards.org/'), ('GDPR text (EUR-Lex)', 'https://eur-lex.europa.eu/eli/reg/2016/679/oj')),
    )


def observability():
    return chapter('sd-observability', 'Observability and SRE', 'Advanced',
        table(('Signal', 'Answers', 'Cost profile', 'Tools'),
              ('Metrics', 'Is something wrong, and how much? (rates, latencies, saturation)', 'Cheap per data point; watch label cardinality', 'Prometheus, CloudWatch, Grafana'),
              ('Logs', 'What exactly happened in this request or job?', 'Expensive at volume; use structured JSON and sampling', 'CloudWatch Logs, Elasticsearch/OpenSearch, Loki'),
              ('Traces', 'Where did the time go across services?', 'Sampled; context must propagate through every hop', 'OpenTelemetry, Jaeger, AWS X-Ray')),
        p('**OpenTelemetry** is the vendor-neutral standard for producing all three signals, with SDKs, automatic instrumentation and a '
          'collector that exports to any back end. Instrument once and change back ends without touching code.'),
        h3('SLIs, SLOs, SLAs and error budgets'),
        defs(('SLI', 'Service level indicator: a measured ratio, such as successful requests ÷ valid requests, or requests faster than 300 ms ÷ all requests.'),
             ('SLO', 'Service level objective: the target for an SLI over a window, such as 99.9% over 30 days.'),
             ('SLA', 'Service level agreement: a contract with consequences (credits) if missed. Set SLAs looser than internal SLOs.'),
             ('Error budget', '1 − SLO: the amount of unreliability allowed. While budget remains, ship features; when it is spent, prioritise reliability.')),
        py('''
            slo = 0.999
            window_requests = 300_000_000           # 30 days of traffic
            budget = (1 - slo) * window_requests
            print(f"error budget: {budget:,.0f} failed requests in 30 days")
            # burn rate: how fast the budget is being spent relative to plan (1.0 = exactly on budget at window end)
            for err_rate in (0.001, 0.005, 0.0144, 0.05):
                burn = err_rate / (1 - slo)
                hours_to_empty = 30 * 24 / burn
                print(f"error rate {err_rate:.2%}: burn rate {burn:5.1f}x, budget gone in {hours_to_empty:7.1f} h")
            print("Google's SRE workbook suggests paging on ~14.4x burn over 1 h (2% of a 30-day budget) confirmed over 5 min,")
            print("and ticketing on slower burns over longer windows (multiwindow, multi-burn-rate alerts).")
        '''),
        h3('What to measure'),
        table(('Method', 'For', 'Signals'),
              ('Golden signals (Google SRE)', 'Any user-facing service', 'Latency, traffic, errors, saturation'),
              ('RED', 'Request-driven services', 'Rate, errors, duration'),
              ('USE', 'Resources (CPU, disk, network, pools)', 'Utilisation, saturation, errors')),
        h3('Example dashboard and alerts for an API'),
        table(('Panel', 'Query idea', 'Alert'),
              ('Availability SLI', 'non-5xx ÷ all requests, per 5 min', 'Page on fast burn of the 99.9% budget; ticket on slow burn'),
              ('Latency', 'P50, P95, P99 by endpoint from histograms', 'Page if P99 breaches the latency SLO with fast burn'),
              ('Traffic', 'Requests per second by endpoint and client', 'Inform on a sudden drop (often a client-side outage)'),
              ('Saturation', 'CPU, memory, DB pool in use, queue depth', 'Ticket at sustained > 80% of capacity'),
              ('Dependencies', 'Latency and errors per downstream call', 'Circuit-breaker state changes')),
        p('Alert on symptoms users feel (SLO burn), not on every cause (high CPU); causes belong on dashboards. Every page must be '
          'actionable and linked to a **runbook** describing checks and mitigations.'),
        h3('Incidents and root cause analysis'),
        ol('Detect (alert or report), declare an incident and assign an incident commander.',
           'Mitigate first: roll back, fail over, shed load, disable a feature flag. Diagnosis can wait until users are safe.',
           'Communicate on a regular cadence to stakeholders.',
           'Resolve, then write a **blameless post-mortem**: timeline, impact, contributing causes, what went well, action items with owners.',
           'Track action items to completion; feed recurring causes into design reviews.'),
        h3('Data observability'),
        table(('Dimension', 'Check', 'Example alert'),
              ('Freshness', 'Time since the last successful load or newest event time', 'Gold table older than its 07:00 SLA'),
              ('Volume and completeness', 'Row counts against expected ranges and against the source', 'Today\'s rows 40% below the 4-week same-weekday median'),
              ('Schema', 'Columns and types against the contract', 'A source column was renamed'),
              ('Quality', 'Null rates, uniqueness, validity, referential integrity', 'Duplicate transaction ids found'),
              ('Lineage', 'Which upstream change affects which reports', 'Impact list attached to every failed check')),
        answer('I instrument with OpenTelemetry for metrics, logs and traces, define SLIs from the user\'s point of view, set SLOs with '
               'error budgets, alert on multiwindow burn rates rather than raw causes, and back every page with a runbook. For data '
               'platforms I add freshness, volume, schema and quality checks with lineage, because a pipeline can be "up" while '
               'delivering wrong numbers.'),
        mistakes('Alerting on CPU instead of user-facing symptoms.', 'High-cardinality labels (user id) on metrics.',
                 '100% availability targets, which leave no room to change anything.', 'Monitoring pipelines only for job failure, not for late or wrong data.'),
        followups(('How do you pick an SLO target?', 'From user expectations and what the dependencies can support, starting from current '
                   'measured performance, not an aspirational number; revisit quarterly.'),
                  ('Logs are too expensive. What do you change?', 'Structured logs with levels, sampling of high-volume success logs, metrics '
                   'for counts instead of log lines, shorter retention for debug logs, and traces for request-level detail.')),
        refs(('Google SRE book: Service Level Objectives', 'https://sre.google/sre-book/service-level-objectives/'),
             ('Google SRE workbook: Alerting on SLOs', 'https://sre.google/workbook/alerting-on-slos/'),
             ('OpenTelemetry documentation', 'https://opentelemetry.io/docs/'), ('Prometheus documentation', 'https://prometheus.io/docs/introduction/overview/'),
             ('Brendan Gregg: the USE method', 'https://www.brendangregg.com/usemethod.html')),
    )


def chapters():
    return [transactions(), reliability(), security(), observability()]
