"""High-Level Design case studies, each in the standard 23-step format (kit.case).

These are hypothetical interview designs. They are inspired by familiar kinds of product and do not describe how any named
company builds its systems.
"""
from sysdesign.kit import (chapter, p, h3, ul, ol, table, tip, warn, py, untested, contract, arch, diagram, see)

NOTE = p('A hypothetical interview design. Numbers are stated assumptions, not measurements of any real service.')


def url_shortener():
    return chapter('sd-case-url-shortener', 'Case Study: URL Shortener', 'Intermediate', NOTE, case_url())


def case_url():
    from sysdesign.kit import case
    return case('url',
        problem='Users submit long URLs and receive short links (`sho.rt/aZ3kP9q`) that redirect to the original. Marketing teams also want click counts per link.',
        clarify=ul('How many new links per month, and how many redirects per link?', 'Can users choose custom aliases? Do links expire?',
                   'Must the same long URL always return the same short code?', 'Is analytics real time or daily?',
                   'Are links public, or do some require authentication?', 'Which regions do users come from?'),
        functional=ul('Create a short link for a long URL, optionally with a custom alias and an expiry.', 'Redirect a short link to its long URL.',
                      'Count clicks per link, with daily breakdowns by country and referrer.', 'Owners can disable a link.'),
        nonfunctional=table(('Quality', 'Target'), ('Availability', 'Redirects 99.99%; creation 99.9%'), ('Latency', 'Redirect P99 under 50 ms at the edge region'),
                            ('Durability', 'A created link is never lost or changed to point elsewhere'), ('Consistency', 'A new link works everywhere within seconds'),
                            ('Scale', '100M new links a month, 100:1 read:write'), ('Security', 'Block malware and phishing destinations; rate-limit creation'),
                            ('Cost', 'Storage and egress dominate; keep per-redirect cost tiny')),
        assumptions=ul('100M new links per month, kept 5 years by default.', 'Average record 500 bytes (long URL, metadata).',
                       'Reads are 100× writes; peak traffic 3× average.', 'About 1% of links (mostly recent) receive most of the traffic.', 'Analytics may lag by up to 5 minutes.'),
        capacity=py('''
            DAY, MONTH = 86_400, 30 * 86_400
            new = 100e6 / MONTH
            reads = new * 100
            print(f"creates: {new:,.0f}/s avg, {new*3:,.0f}/s peak | redirects: {reads:,.0f}/s avg, {reads*3:,.0f}/s peak")
            links_5y = 100e6 * 12 * 5
            print(f"links after 5 years: {links_5y:,.0f}; storage {links_5y*500/1e12:.1f} TB (x3 replicas = {links_5y*500*3/1e12:.0f} TB)")
            print(f"7 base62 characters give {62**7:,} codes: {62**7/links_5y:,.0f}x the 5-year need")
            hot = links_5y * 0.01                        # assumption: 1% of all links (mostly recent ones) serve most reads
            print(f"cache for the hot 1% of links: {hot:,.0f} links x 500 B = {hot*500/1e9:.0f} GB (a small Redis cluster)")
            print(f"click events: {reads*DAY/1e6:,.0f} million/day x 200 B = {reads*DAY*200/1e9:,.0f} GB/day raw")
        '''),
        architecture=arch('URL shortener: synchronous redirect path with cache, asynchronous click analytics',
                          ('Edge', 'Browser -> CDN / edge: caches 301/302 responses briefly -> Load balancer'),
                          ('Region', 'Load balancer -> Redirect service: stateless -> Cache: hot code-to-URL entries\n'
                                     'Redirect service -> Link store: key-value, keyed by code\n'
                                     'Create API -> ID allocator: ranges of a counter -> Link store\n'
                                     'Redirect service ~> Click stream: Kafka or Kinesis ~> Aggregator ~> Analytics store')),
        api=contract('''
            POST /v1/links                      Authorization: Bearer <token>   Idempotency-Key: <uuid>
            {"long_url": "https://example.com/very/long/path?x=1", "alias": null, "expires_at": "2027-12-31T00:00:00Z"}
            -> 201 {"code": "aZ3kP9q", "short_url": "https://sho.rt/aZ3kP9q"}
            -> 409 alias taken | 422 destination blocked | 429 rate limited

            GET /{code}                         -> 302 Location: <long_url>   (404 unknown, 410 disabled or expired)
            GET /v1/links/{code}/stats?from=2026-12-01&to=2026-12-07   -> 200 {"clicks": [...], "by_country": {...}}
        '''),
        data=table(('Table', 'Key', 'Columns', 'Access pattern'),
                   ('links', 'code (partition key)', 'long_url, owner_id, created_at, expires_at, status', 'Get by code (every redirect); conditional insert on create'),
                   ('links_by_owner', 'owner_id + created_at', 'code', 'List a user\'s links (secondary index or separate table)'),
                   ('click_events (lake)', 'partitioned by date', 'code, ts, country, referrer, user_agent_class', 'Append-only; aggregated every few minutes'),
                   ('daily_clicks', 'code + date', 'clicks, by_country map', 'Stats API reads')),
        components=[p('**Code generation.** Three options: (1) hash the long URL and take 7 characters, retrying on collision; (2) a random '
                      '7-character code with a conditional insert that fails if taken; (3) a global counter encoded in base62. A single '
                      'counter is a bottleneck and a single point of failure, so each create server leases a **range** (say 10,000 ids) '
                      'from a small strongly consistent store and hands them out locally. Sequential codes are guessable; if that matters, '
                      'permute the counter with a keyed bijection before encoding.'),
                    py('''
                        ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
                        def base62(n):
                            s = ""
                            while True:
                                n, r = divmod(n, 62)
                                s = ALPHABET[r] + s
                                if n == 0: return s

                        class RangeAllocator:
                            """Central counter (in practice a strongly consistent row) hands out blocks; servers allocate locally."""
                            def __init__(self, block):
                                self.next_block, self.block = 0, block
                            def lease(self):
                                start = self.next_block
                                self.next_block += self.block
                                return iter(range(start, start + self.block))

                        central = RangeAllocator(block=10_000)
                        server_a, server_b = central.lease(), central.lease()
                        offset = 62**6                                  # start at 7 characters
                        codes = [base62(offset + next(server_a)) for _ in range(3)] + [base62(offset + next(server_b)) for _ in range(3)]
                        print(codes)
                        assert len(set(codes)) == 6 and all(len(c) == 7 for c in codes)
                    '''),
                    p('**Redirect service.** Stateless; looks up the code in the cache, then the store; returns **302** (temporary) so every '
                      'click reaches the service for counting, or 301 (permanent, cached by browsers) if analytics is not needed. It emits a '
                      'click event asynchronously and never waits for analytics.'),
                    p('**Analytics.** Click events go to a stream; a consumer aggregates per code per minute and writes daily counts. The '
                      'redirect path does not depend on the analytics path.')],
        tech=table(('Component', 'Choice', 'Why', 'Alternative'),
                   ('Link store', 'DynamoDB or Cassandra', 'Single-key lookups at high rate, conditional writes, multi-region replication', 'PostgreSQL with read replicas also fits this size (a few TB); sharding comes later'),
                   ('Cache', 'Redis', 'Hot-set fits in memory; sub-ms reads', 'In-process LRU per instance for the hottest codes'),
                   ('Click stream', 'Kafka or Kinesis', 'Absorbs bursts, decouples analytics', 'Write logs to object storage and batch-process if minutes of lag are fine'),
                   ('Analytics store', 'Columnar table or OLAP store', 'Aggregations by time and dimension', 'Pre-aggregated rows in the key-value store')),
        flow=ol('The browser requests `sho.rt/aZ3kP9q`; DNS routes it to the nearest region.', 'The redirect service checks Redis (hit 80–90% of the time).',
                'On a miss it reads the link store by partition key and fills the cache with a TTL.', 'It checks status and expiry, returns 302 with the long URL.',
                'It publishes a click event to the stream without waiting.', 'The aggregator updates per-minute counts; the stats API reads daily rows.'),
        scale=ul('10×: more stateless redirect instances, a larger Redis cluster, more stream partitions.', '100×: multi-region active-active reads with a globally replicated link store; codes are immutable, so replication conflicts cannot occur except on alias creation (route alias creation to one home region).',
                 'Hot links: in-process caching plus CDN caching of the redirect for a few seconds.'),
        failures=table(('Failure', 'Effect', 'Handling'),
                       ('Redis node down', 'More reads hit the store', 'Store sized to take full read load for a while; cache cluster with replicas'),
                       ('Link store region down', 'Creates fail in that region', 'Redirects served from the replicated store in another region; creates retried'),
                       ('Click stream unavailable', 'Click events back up', 'Buffer locally with a bound, drop and count if full: analytics is not on the critical path'),
                       ('ID allocator unavailable', 'No new ranges', 'Servers hold a range big enough for minutes of traffic; the allocator is a small replicated store'),
                       ('Bad deploy returns 404s', 'Links appear broken', 'Canary deploys watching the 404 rate; instant rollback')),
        correctness=ul('Codes are unique by construction (disjoint ranges) and protected by a conditional insert (`attribute_not_exists(code)`).',
                       'A code never changes destination; disabling sets status, it does not rewrite the URL.',
                       'Click counts are at-least-once from the stream; deduplicate by event id if billing depends on them.'),
        security=ul('Scan destinations against malware and phishing lists on create and periodically afterwards; disable bad links.',
                    'Rate-limit creation per user and per IP; require authentication for custom aliases.', 'Do not log full long URLs that may contain tokens; store a hash for analytics.',
                    'Only owners can see stats (authorisation per link, not just per endpoint).'),
        observability=ul('SLIs: redirect success rate (302 ÷ valid requests) and P99 latency; create success rate.', 'Cache hit ratio, store latency, stream lag in seconds.',
                         'Alerts on SLO burn rate and on sudden 404 spikes.'),
        dr=p('Link store replicated across regions (RPO seconds, from replication lag); stateless services redeploy anywhere; point-in-time '
             'backups of the store in a separate account guard against bad writes. RTO for redirects: minutes (DNS failover).'),
        cost=p('Storage is small (a few TB); the main costs are request volume on the store (offset by the cache), egress, and analytics '
               'processing. Use 302 only if analytics is required, since 301 lets browsers cache and cuts traffic.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'),
                        ('Code generation', 'Hash of URL (same URL, same code; collisions)', 'Counter ranges (no collisions, guessable unless permuted)', 'Counter ranges with permutation'),
                        ('Redirect status', '301 (cached, fewer hits, lost analytics)', '302 (every click counted)', '302 because analytics is a requirement'),
                        ('Store', 'PostgreSQL (familiar, fits size)', 'Key-value store (multi-region, scales by key)', 'Key-value for multi-region reads; PostgreSQL is a valid answer at one region')),
        follow=[('How would you support custom aliases without collisions across regions?', 'Create aliases through one home region with a conditional insert, or reserve the alias with a strongly consistent global table; replicate afterwards.'),
                ('A celebrity posts a link and it gets 200k clicks per second. What breaks?', 'One cache key and one store partition get hot. Cache it in-process and at the CDN for a few seconds; the store sees almost no traffic.'),
                ('How do you delete expired links?', 'A TTL attribute in the store (DynamoDB TTL, Cassandra TTL) or a background sweep; the redirect also checks expiry, so deletion can lag.'),
                ('Should the same long URL return the same code?', 'Only if required: it needs a lookup by URL hash (another index) and conflicts with per-user analytics and expiry. Most designs create a new code per request.'),
                ('How do you count unique visitors?', 'Approximate with HyperLogLog per link per day; exact counts need storing visitor ids, which raises privacy questions.')],
        principal=ul('Abuse becomes the dominant problem at scale: reputation scoring, delayed activation for new accounts, takedown workflows.',
                     'Multi-tenant branded domains (custom domains with TLS certificates issued automatically).', 'Data retention and privacy rules for click data per region.'),
        summary=p('Stateless redirect services read a key-value link store through a Redis cache and return 302s, emitting click events to a '
                  'stream for asynchronous analytics. Codes come from leased counter ranges encoded in base62 (permuted to avoid guessing) '
                  'and are written with conditional inserts. Reads scale through caching and regional replicas; analytics never sits on '
                  'the redirect path; destinations are scanned and creation is rate-limited.'))


def rate_limiter():
    from sysdesign.kit import case
    return chapter('sd-case-rate-limiter', 'Case Study: Distributed Rate Limiter', 'Advanced', NOTE, case('rl',
        problem='An API platform serves many customers through a fleet of gateways. Each customer has limits (for example 1,000 requests per minute and bursts of 100). The limiter must apply them consistently across the whole fleet.',
        clarify=ul('Limits per API key, per user, per IP, per endpoint, or all of these?', 'How exact must the limit be: is 2% over acceptable?',
                   'What happens if the limiter itself is down: allow (fail open) or reject (fail closed)?', 'How many gateways and requests per second?',
                   'Do limits change at runtime (plan upgrades)?', 'Do clients need to know their remaining quota (headers)?'),
        functional=ul('Allow or reject each request based on configured limits per key and endpoint.', 'Return `429` with `Retry-After` and `RateLimit-*` headers.',
                      'Update limits without redeploying.', 'Expose usage per customer.'),
        nonfunctional=table(('Quality', 'Target'), ('Latency overhead', 'Under 1 ms P99 added to each request'), ('Throughput', '1M requests per second across 50 gateways'),
                            ('Accuracy', 'Within a few per cent of the configured limit'), ('Availability', 'A limiter failure must not take down the API')),
        assumptions=ul('10M API keys, 500k active per minute.', '1M requests per second at peak.', 'Limits are per key per minute with a burst allowance.',
                       'Gateways run in 3 zones of one region (multi-region handled separately).'),
        capacity=py('''
            rps = 1_000_000
            active_keys = 500_000
            bytes_per_bucket = 2 * 8 + 50          # tokens + timestamp + key and overhead (estimate)
            print(f"limiter state: {active_keys*bytes_per_bucket/1e6:.0f} MB in memory (fits one node; shard for throughput, not size)")
            per_redis_ops = 100_000                # assumption: one Redis shard, simple scripts; measure yours
            print(f"centralised check per request: {rps:,} ops/s -> {rps/per_redis_ops:.0f} Redis shards before headroom")
            batch = 20                             # local token leases of 20 tokens per round trip
            print(f"with local leases of {batch} tokens: ~{rps/batch:,.0f} ops/s -> {rps/batch/per_redis_ops:.1f} shards")
        '''),
        architecture=arch('Rate limiting at the gateway: a local decision per request, synchronised with a sharded central store',
                          ('Gateway fleet (50 instances)', 'Client -> Gateway: local token cache per key -> Upstream services\n'
                                                           'Gateway -> Limiter store: Redis cluster, sharded by key: lease tokens'),
                          ('Control plane', 'Admin API -> Limits config store ~> Gateways: push updates within seconds')),
        api=contract('''
            Internal check (in-process library call, or a sidecar over gRPC):
              Check(key="api-key:abc", endpoint="POST /v1/orders", cost=1) -> {allowed: true, remaining: 812, reset_after_ms: 41000}

            Response headers to the client:
              RateLimit-Limit: 1000         RateLimit-Remaining: 812        RateLimit-Reset: 41
              429 Too Many Requests  + Retry-After: 3
        '''),
        data=table(('Data', 'Where', 'Key', 'Notes'), ('Token bucket per key and endpoint', 'Redis hash with TTL', '`rl:{key}:{endpoint}`', 'Fields: tokens, last_refill; expires when idle'),
                   ('Limit configuration', 'Config database, cached in gateways', 'plan or key', 'Versioned; pushed on change'),
                   ('Usage counters for billing', 'Stream to the lakehouse', 'key + minute', 'Not used for enforcement')),
        components=[p('**Algorithm:** token bucket, because it expresses both a sustained rate and a burst. The refill-and-take must be atomic, '
                      'so in Redis it runs as one Lua script (read tokens and timestamp, refill, decrement, write back).'),
                    p('**Local leasing:** a round trip per request costs latency and Redis capacity. Instead, a gateway takes a small batch of '
                      'tokens for a key and spends them locally; it returns to Redis when they run out. The error is bounded by the batch size '
                      'times the number of gateways serving that key, which is why the batch is small and adaptive (smaller as the key nears its limit).'),
                    py('''
                        class CentralBucket:
                            """Stands in for the Redis token bucket; lease() would be one atomic Lua script."""
                            def __init__(self, rate_per_s, capacity):
                                self.rate, self.cap, self.tokens, self.t = rate_per_s, capacity, capacity, 0.0
                            def lease(self, want, now):
                                self.tokens = min(self.cap, self.tokens + (now - self.t) * self.rate); self.t = now
                                got = int(min(want, self.tokens)); self.tokens -= got
                                return got

                        class Gateway:
                            def __init__(self, central, batch):
                                self.c, self.batch, self.local = central, batch, 0
                            def allow(self, now):
                                if self.local == 0:
                                    self.local = self.c.lease(self.batch, now)
                                if self.local > 0:
                                    self.local -= 1; return True
                                return False

                        central = CentralBucket(rate_per_s=1000 / 60, capacity=100)      # 1,000 per minute, burst 100
                        gws = [Gateway(central, batch=5) for _ in range(10)]
                        allowed = 0
                        for i in range(6000):                                            # 6,000 requests spread over 60 s and 10 gateways
                            allowed += gws[i % 10].allow(now=i / 100)
                        print(f"allowed {allowed} in 60 s (limit 1,000 + burst 100); up to 10 x 5 tokens can sit unspent in gateways")
                    '''),
                    p('**Fail-open or fail-closed:** if Redis is unreachable, gateways fall back to a conservative local limit (the global limit '
                      'divided by the number of gateways). This keeps the API up while still bounding abuse.')],
        tech=table(('Component', 'Choice', 'Why', 'Alternative'), ('Shared state', 'Redis Cluster with Lua scripts', 'Atomic multi-step updates, sub-ms latency, TTLs', 'DynamoDB conditional updates (higher latency); a dedicated limiter service'),
                   ('Algorithm', 'Token bucket', 'Rate plus burst in two numbers', 'Sliding window counter if bursts must be suppressed'),
                   ('Placement', 'In the gateway (library or sidecar)', 'No extra network hop for the decision', 'A central limiter service (simpler, adds a hop)')),
        flow=ol('The request reaches a gateway; it identifies the API key and endpoint.', 'The gateway spends a locally leased token if it has one.',
                'Otherwise it runs the Lua script on the Redis shard for that key to lease a batch.', 'If no tokens are granted, it returns 429 with Retry-After.',
                'Allowed requests continue upstream; usage is emitted asynchronously for billing.'),
        scale=ul('Redis shards scale with keys; hot keys stay on one shard, so lease batches grow for heavy keys to cut round trips.',
                 'Multi-region: separate budgets per region (simple, can exceed the global limit by the number of regions) or periodic reconciliation of regional usage.'),
        failures=table(('Failure', 'Handling'), ('Redis shard down', 'Replica promoted; meanwhile conservative local limits (fail open with a bound)'),
                       ('Network partition between gateway and Redis', 'Same local fallback; alert'), ('Config push fails', 'Gateways keep the last known config; version checks'),
                       ('Clock differences between gateways', 'Refill uses Redis server time inside the script, not gateway clocks')),
        correctness=p('Exactness is traded for latency: the overshoot is bounded by unspent leased tokens. Billing uses the usage stream, '
                      'not the limiter state, so approximate enforcement never produces approximate invoices.'),
        security=ul('Limit unauthenticated traffic by IP and by route before authentication to protect the auth service itself.', 'Separate limits for expensive endpoints (cost-based tokens).',
                    'Protect the admin API; audit limit changes.'),
        observability=ul('429 rate per key and endpoint; Redis latency and errors; fallback-mode activations.', 'Alert when many keys hit limits at once (often a client bug or attack).'),
        dr=p('The limiter holds soft state: losing it resets buckets to full, which briefly allows bursts but loses no customer data. '
             'Configuration is backed up and replicated; RTO is the time to start Redis and refill caches.'),
        cost=p('Redis memory is small; cost is driven by operations per second, which local leasing cuts by the batch factor.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Exactness', 'Central check per request: exact, adds a hop and load', 'Local leasing: approximate, fast', 'Local leasing with small adaptive batches'),
                        ('On limiter failure', 'Fail closed: protects back ends, causes an outage', 'Fail open: stays up, allows abuse', 'Fail open to a conservative local limit')),
        follow=[('Why not a fixed window counter?', 'It allows up to twice the limit at window boundaries; acceptable for coarse limits, not for bursts that hurt back ends.'),
                ('How do you limit by cost instead of count?', 'Spend more tokens for expensive operations (a search costs 5, a read costs 1).'),
                ('How do you rate-limit across regions?', 'Give each region a share of the budget and rebalance periodically from observed usage; or accept regional limits and document them.'),
                ('A customer upgrades their plan. How fast does the new limit apply?', 'The config push reaches gateways in seconds; the bucket capacity and rate change on the next refill.'),
                ('How do you protect against a single client opening millions of connections?', 'Connection limits at the load balancer, SYN protections and a WAF in front of the gateways, before request-level limits.')],
        principal=ul('Make limits part of the product: self-serve quotas, alerts to customers near limits, and graceful degradation (queue instead of reject for batch APIs).',
                     'Adaptive limits driven by back-end health (lower limits automatically when a dependency degrades).'),
        summary=p('Token buckets per key and endpoint live in a sharded Redis cluster, updated atomically by Lua scripts. Gateways lease '
                  'small batches of tokens and decide locally, adding microseconds instead of a round trip, with overshoot bounded by the '
                  'batch size. If Redis fails, gateways fall back to conservative local limits; billing uses a separate usage stream.')))


def news_feed():
    from sysdesign.kit import case
    return chapter('sd-case-news-feed', 'Case Study: Social News Feed', 'Advanced', NOTE, case('feed',
        problem='Users follow other users and see a home feed of recent posts from the people they follow, newest or ranked first.',
        clarify=ul('How many users, and how many follows per user? Are there accounts with millions of followers?', 'Chronological or ranked feed?',
                   'How fresh must the feed be after someone posts?', 'Text only, or media too?', 'How far back can users scroll?'),
        functional=ul('Publish a post.', 'Read the home feed, paginated.', 'Follow and unfollow.', 'Posts from blocked users never appear.'),
        nonfunctional=table(('Quality', 'Target'), ('Latency', 'Feed P99 under 200 ms'), ('Freshness', 'New posts visible to followers within ~10 s'),
                            ('Availability', '99.95% for reads; posting may degrade'), ('Consistency', 'Eventual for feeds; a user sees their own post immediately (read-your-writes)')),
        assumptions=ul('300M daily active users; each opens the feed 10 times a day.', '50M posts a day.', 'Median 200 follows; a long tail of accounts with over 1M followers.',
                       'A feed page shows 20 posts; caches hold the latest 500 post ids per user.'),
        capacity=py('''
            DAY = 86_400
            dau, opens, posts = 300e6, 10, 50e6
            print(f"feed reads: {dau*opens/DAY:,.0f}/s avg; posts: {posts/DAY:,.0f}/s avg")
            avg_followers = 200
            print(f"fan-out on write for all posts: {posts*avg_followers/DAY:,.0f} feed inserts/s on average")
            celeb_followers = 50e6
            print(f"one post by a 50M-follower account = {celeb_followers:,.0f} inserts (minutes of work on its own)")
            feed_cache = dau * 500 * 8          # 500 post ids x 8 bytes per active user
            print(f"feed cache for daily users: {feed_cache/1e12:.1f} TB of post ids (plus overhead)")
        '''),
        architecture=arch('Hybrid feed: push posts of ordinary accounts into followers\' feed caches; pull posts of very large accounts at read time',
                          ('Write path', 'Post service -> Post store: posts by id ~> Fan-out workers: for authors under the threshold ~> Feed cache: per user, latest 500 ids'),
                          ('Read path', 'Feed service -> Feed cache: precomputed ids -> Merge: add recent posts of followed large accounts -> Ranking -> Post cache: hydrate posts')),
        api=contract('''
            POST /v1/posts            {"text": "...", "media_ids": []}          -> 201 {"post_id": "p-1"}
            GET  /v1/feed?cursor=...&limit=20                                   -> 200 {"items": [...], "next_cursor": "..."}
            PUT  /v1/users/{id}/following/{target_id}                           -> 204 (idempotent)
        '''),
        data=table(('Store', 'Key', 'Content'), ('posts (wide-column or sharded SQL)', 'post_id; secondary by author_id + time', 'author, text, media refs, created_at'),
                   ('follows (graph table)', 'follower_id → followee_id, and the reverse', 'Who I follow; who follows me (for fan-out)'),
                   ('feed cache (Redis sorted sets)', 'user_id', 'post_id scored by time, trimmed to 500'),
                   ('post cache', 'post_id', 'Rendered post objects for hydration')),
        components=[p('**Fan-out on write (push):** when a post is created, workers insert its id into every follower\'s feed cache. Reads are '
                      'cheap; writes cost one insert per follower, and work is wasted for followers who never log in.'),
                    p('**Fan-out on read (pull):** at read time, fetch recent posts from everyone the user follows and merge. Writes are cheap; '
                      'reads are expensive and slow for users who follow many accounts.'),
                    p('**Hybrid:** push for authors below a follower threshold, pull for the few very large accounts, merged at read time. '
                      'Skip pushing to inactive users and rebuild their feed on their next visit.'),
                    py('''
                        import random
                        random.seed(4)
                        followers = [random.choice([50, 200, 800]) for _ in range(9_990)] + [5_000_000] * 10   # 10 celebrities
                        posts_per_author = 1
                        def write_cost(threshold):
                            return sum(f for f in followers if f < threshold) * posts_per_author
                        def read_extra(threshold, follows_celebs=3):
                            return follows_celebs if threshold < 5_000_000 else 0     # extra pulls per feed read
                        for t in (float("inf"), 1_000_000):
                            print(f"threshold {t:>12}: {write_cost(t):>12,} feed inserts per round of posts; "
                                  f"{read_extra(t)} extra author pulls per feed read")
                    '''),
                    p('**Ranking:** a ranked feed takes candidates (from the cache and pulls), scores them with a model using features such '
                      'as affinity and recency, and returns the top items. Keep a chronological fallback when ranking is unavailable.')],
        tech=table(('Component', 'Choice', 'Why'), ('Feed cache', 'Redis sorted sets', 'Ordered inserts and range reads, trimming'),
                   ('Fan-out', 'Kafka plus worker pool', 'Asynchronous, retryable, scalable work'), ('Post store', 'Cassandra or sharded MySQL', 'High write rate, lookups by id and by author'),
                   ('Graph', 'Sharded tables of edges', 'Two directions of lookups; a graph database is not needed for one-hop queries')),
        flow=ol('A user posts; the post is stored and a PostCreated event is published.', 'Fan-out workers read the author\'s followers in pages and insert the post id into active followers\' feed caches.',
                'A follower opens the feed: the service reads cached ids, adds recent posts of followed large accounts, ranks, and hydrates posts from the post cache.',
                'The author sees their own post immediately because the feed service merges the user\'s own recent posts.'),
        scale=ul('Partition fan-out work by author and follower ranges; rate-limit large fan-outs so they do not delay everyone else.', 'Feed caches are per user, so they shard cleanly by user id.',
                 'At 100×, keep feeds only for active users and rebuild others on demand.'),
        failures=table(('Failure', 'Handling'), ('Fan-out backlog', 'Feeds become stale; pull path fills the gap for very recent posts; alert on lag'),
                       ('Feed cache shard lost', 'Rebuild the affected users\' feeds from the post store and follow graph on demand'),
                       ('Ranking service down', 'Serve chronological order'), ('Duplicate fan-out events', 'Sorted-set inserts by post id are idempotent')),
        correctness=ul('Deleted posts and blocks must be enforced at read time (filter during hydration), because cached ids may be stale.', 'Unfollow removes future items; past items are filtered at read.'),
        security=ul('Visibility rules (private accounts, blocks) checked on every hydration.', 'Rate-limit posting; spam classification before fan-out.'),
        observability=ul('Fan-out lag (time from post to last insert), feed latency percentiles, cache hit ratio, rank fallback rate.'),
        dr=p('Feed caches are derived data, rebuildable from the post store and graph; protect those with replication and backups. Regional '
             'failover serves feeds from replicas with possibly older cached ids.'),
        cost=p('The feed cache is the main memory cost; trimming to 500 ids, storing ids not posts, and skipping inactive users keep it bounded.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Fan-out', 'Push: fast reads, expensive celebrity writes', 'Pull: cheap writes, slow reads', 'Hybrid by follower count'),
                        ('Feed storage', 'Post ids only', 'Full posts', 'Ids, hydrated from a post cache: edits and deletes apply everywhere')),
        follow=[('How do you choose the celebrity threshold?', 'From measured cost: the follower count where push work exceeds the read-time cost of pulling for all their followers; tune it dynamically.'),
                ('How do you paginate a ranked feed?', 'Snapshot the ranked candidate list for the session (cache it with an id) and paginate through the snapshot, so items do not shift between pages.'),
                ('A post is deleted. How fast does it disappear?', 'Immediately on read, because hydration checks the post store or cache; cached ids are cleaned lazily.'),
                ('How do you handle a user who follows 5,000 accounts?', 'Rely on the push path; cap pulled large accounts; precompute when the user is active.'),
                ('How would you add ads?', 'Blend ad candidates into ranking with a separate service and pacing rules; never block the organic feed on the ads service.')],
        principal=ul('Ranking quality and its feedback loops become the main design concern; experimentation infrastructure is part of the architecture.', 'Privacy and data-retention rules for interaction signals.'),
        summary=p('Posts are stored once; a hybrid fan-out pushes post ids into Redis feed caches of active followers for ordinary authors and '
                  'pulls posts of very large accounts at read time. The feed service merges, ranks and hydrates, enforcing deletes and '
                  'blocks at read time, and falls back to chronological order. Caches are derived and rebuildable.')))


def chat():
    from sysdesign.kit import case
    return chapter('sd-case-chat', 'Case Study: Messaging Service (One-to-One and Groups)', 'Advanced', NOTE, case('chat',
        problem='Users send messages to individuals and small groups from mobile apps. Messages must arrive in order, survive app restarts, and be delivered when the recipient comes back online.',
        clarify=ul('One-to-one and groups? Maximum group size?', 'Is end-to-end encryption required?', 'Do we need delivery and read receipts?', 'How long is history kept on the server?',
                   'Multiple devices per user?', 'Expected users and messages per day?'),
        functional=ul('Send and receive messages in one-to-one and group chats (up to 500 members).', 'Messages appear in the same order for all members of a conversation.',
                      'Offline users receive messages when they reconnect; push notification wakes the device.', 'Sent, delivered and read receipts.'),
        nonfunctional=table(('Quality', 'Target'), ('Latency', 'P99 under 300 ms between online users in the same region'), ('Durability', 'An acknowledged message is never lost'),
                            ('Ordering', 'Total order per conversation'), ('Availability', '99.99%'), ('Privacy', 'End-to-end encryption: the server stores ciphertext only')),
        assumptions=ul('500M daily users, 40 messages sent per user per day.', 'Average message 300 bytes encrypted, plus metadata.', 'Server keeps undelivered messages until delivery plus 30 days; full history lives on devices.',
                       '60% of daily users connected at peak.'),
        capacity=py('''
            DAY = 86_400
            users, per_user = 500e6, 40
            msgs = users * per_user
            print(f"messages: {msgs/1e9:.0f} billion/day = {msgs/DAY:,.0f}/s avg, {msgs/DAY*3:,.0f}/s peak")
            print(f"open connections at peak: {users*0.6:,.0f}")
            per_gateway = 100_000            # assumption: persistent connections per gateway host; measure yours
            print(f"connection gateways: {users*0.6/per_gateway:,.0f} hosts before headroom")
            print(f"message storage for 30 days: {msgs*400*30/1e12:,.0f} TB before replication")
        '''),
        architecture=arch('Chat: persistent connections to gateways, a sequenced message store per conversation, and push for offline devices',
                          ('Clients', 'App -> Connection gateway: WebSocket or MQTT over TLS'),
                          ('Region', 'Connection gateway -> Chat service: assign sequence, persist -> Message store: partition = conversation\n'
                                     'Chat service -> Presence and session registry: which gateway holds each device\n'
                                     'Chat service ~> Delivery queue per gateway ~> Connection gateway\n'
                                     'Chat service ~> Push notifier: offline devices ~> APNs / FCM')),
        api=contract('''
            Over the persistent connection (framed messages):
              -> SEND   {client_msg_id: "c-77", conv_id: "g-9", ciphertext: "...", sent_at}
              <- ACK    {client_msg_id: "c-77", conv_id: "g-9", seq: 1042}            (stored durably)
              <- MSG    {conv_id: "g-9", seq: 1043, sender, ciphertext}
              -> RECEIPT {conv_id: "g-9", upto_seq: 1043, kind: "delivered" | "read"}
              -> SYNC   {conv_id: "g-9", after_seq: 1030}   -> missing messages, in order
        '''),
        data=table(('Table', 'Key', 'Columns', 'Notes'), ('messages', 'partition: conv_id (+ time bucket); clustering: seq', 'sender, ciphertext, client_msg_id, ts', 'Range reads by seq; bucket large conversations'),
                   ('conversation_seq', 'conv_id', 'last_seq', 'Assigned by the conversation\'s owner shard'), ('device_cursor', 'device_id + conv_id', 'delivered_upto, read_upto', 'Drives sync and receipts'),
                   ('sessions', 'device_id', 'gateway_id, last_seen', 'Soft state with TTL')),
        components=[p('**Ordering:** each conversation is owned by one chat-service shard (by hashing conv_id), which assigns increasing sequence '
                      'numbers. Clients display messages by sequence and detect gaps, then ask for the missing range.'),
                    p('**Exactly-once display:** the client attaches a `client_msg_id`; the server stores (conv_id, client_msg_id) to make retries '
                      'idempotent and returns the same seq on a duplicate send.'),
                    py('''
                        class Conversation:
                            def __init__(self):
                                self.seq, self.log, self.by_client_id = 0, [], {}
                            def send(self, client_msg_id, sender, text):
                                if client_msg_id in self.by_client_id:          # retry after a lost ACK
                                    return self.by_client_id[client_msg_id]
                                self.seq += 1
                                self.log.append((self.seq, sender, text))
                                self.by_client_id[client_msg_id] = self.seq
                                return self.seq
                            def sync(self, after_seq):
                                return [m for m in self.log if m[0] > after_seq]

                        g = Conversation()
                        print("ack", g.send("a1", "asha", "lunch?"))
                        print("ack", g.send("b1", "ben", "yes"))
                        print("ack", g.send("a1", "asha", "lunch?"), "(duplicate send after a lost ACK: same seq, stored once)")
                        device_seen = 1                                          # a device was offline after seq 1
                        print("device sync:", g.sync(device_seen))
                    '''),
                    p('**Delivery:** the registry says which gateway holds each recipient device; the chat service enqueues to that gateway. '
                      'If the device is offline, the message waits in the store and a push notification is sent; on reconnect the device '
                      'sends SYNC with its last seq per conversation.'),
                    p('**Groups:** a message is stored once per conversation and delivered to each member device (fan-out on delivery). '
                      'With end-to-end encryption, the client encrypts for each member device (or uses group keys as in the Signal '
                      'protocol\'s sender keys), so the server never sees plaintext.')],
        tech=table(('Component', 'Choice', 'Why'), ('Connections', 'WebSocket or MQTT gateways', 'Persistent, low-overhead, server push'),
                   ('Message store', 'Cassandra or ScyllaDB', 'High write rate, partition by conversation, ordered clustering by seq, TTLs'),
                   ('Registry', 'Redis with TTL heartbeats', 'Soft state, fast lookups'), ('Push', 'APNs and FCM', 'Only way to wake mobile apps')),
        flow=ol('Asha\'s app sends SEND with client_msg_id to its gateway.', 'The conversation\'s owner shard assigns seq 1042 and writes to the message store (replicated, quorum write).',
                'Only after the durable write does the gateway return ACK to Asha.', 'The chat service looks up Ben\'s devices: one is online (deliver through its gateway), one offline (push notification).',
                'Ben\'s device sends a delivered receipt with upto_seq; Asha sees the double tick.'),
        scale=ul('Gateways scale horizontally; reconnect storms after a gateway restart are spread with jittered client backoff.', 'Very large groups (channels) switch to a pull model, like a feed.',
                 'Multi-region: a conversation has a home region for sequencing; members elsewhere connect to local gateways that forward.'),
        failures=table(('Failure', 'Handling'), ('Gateway crash', 'Clients reconnect (with jitter) to another gateway and SYNC; nothing is lost because ACK followed the durable write'),
                       ('Owner shard failover', 'A new owner continues from last_seq stored durably; sequence numbers never repeat'),
                       ('Lost ACK', 'Client retries with the same client_msg_id; duplicate detected'), ('Push service delay', 'Message waits; the app syncs when opened')),
        correctness=ul('Total order per conversation from a single sequencer per conversation.', 'At-least-once delivery to devices plus dedup by seq gives exactly-once display.',
                       'Receipts are monotonic (upto_seq), so reordered receipts cannot move backwards.'),
        security=ul('End-to-end encryption: keys live on devices; the server stores ciphertext and minimal metadata.', 'Device registration with verified phone or account; key change notifications.',
                    'Rate limiting and abuse reporting (reports carry the plaintext the reporter chooses to share).'),
        observability=ul('Send-to-deliver latency, ACK latency, connection counts per gateway, sync volume, push failure rates.'),
        dr=p('Message store replicated across zones (and asynchronously across regions for undelivered messages); RPO near zero within a '
             'region because ACK waits for a quorum write. Devices hold full history, so server retention can be short.'),
        cost=p('Persistent connections (memory per connection on gateways) and storage of undelivered messages dominate; short server retention keeps storage bounded.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Ordering scope', 'Global order (impossible at scale)', 'Per conversation', 'Per conversation'),
                        ('Server history', 'Keep forever (multi-device sync is easy)', 'Keep until delivered (privacy, cost)', 'Until delivered + 30 days; devices keep history')),
        follow=[('How do you add a new device and give it history if the server keeps only undelivered messages?', 'Transfer from an existing device (encrypted device-to-device), or offer an encrypted backup the user controls.'),
                ('How does a sender know a message was read in a group of 200?', 'Each device sends read receipts with upto_seq; the sender aggregates per member; show "read by all" when every member\'s read_upto passes the seq.'),
                ('A gateway host holding 100k connections dies. What happens?', '100k clients reconnect; with jittered backoff and spare gateway capacity they land elsewhere and SYNC from their last seq.'),
                ('How do typing indicators work?', 'Ephemeral messages through the same connections, never stored, best effort, rate-limited.'),
                ('Why not use Kafka per conversation?', 'Millions of conversations cannot each be a topic or partition; keys hashed onto partitions would mix conversations and make per-conversation sync and retention hard. A store partitioned by conversation fits better.')],
        principal=ul('Metadata privacy (who talks to whom) becomes the next frontier: sealed sender, minimising stored metadata.', 'Spam and abuse at scale without reading content.'),
        summary=p('Devices keep persistent connections to stateless gateways. Each conversation has one sequencing shard that assigns '
                  'increasing seq numbers and writes to a store partitioned by conversation before acknowledging. Delivery goes through the '
                  'recipient\'s gateway or, if offline, waits for SYNC after a push notification. client_msg_id makes sends idempotent; '
                  'seq makes display exactly-once and ordered; end-to-end encryption keeps content off the server.')))


def ticket_booking():
    from sysdesign.kit import case
    return chapter('sd-case-ticket-booking', 'Case Study: Ticket Booking with Seat Holds', 'Advanced', NOTE, case('tix',
        problem='Users choose specific seats for events (concerts, films) and pay. Popular events open sales to huge crowds at a fixed time. No seat may ever be sold twice.',
        clarify=ul('Reserved seating or general admission?', 'How long can a user hold seats before paying?', 'Peak demand for the largest on-sale?', 'Limit per customer?',
                   'Which payment providers, and do they support idempotency?', 'Resale and refunds in scope?'),
        functional=ul('Browse events and the seat map with availability.', 'Hold up to 6 seats for 8 minutes.', 'Pay to confirm; release on timeout or failure.', 'Issue tickets.'),
        nonfunctional=table(('Quality', 'Target'), ('Correctness', 'Zero double-sold seats (hard requirement)'), ('Fairness', 'First come, first served during on-sales'),
                            ('Latency', 'Seat map under 300 ms; hold under 500 ms'), ('Availability', 'Browsing stays up even if checkout is overloaded')),
        assumptions=ul('Largest venue 60,000 seats; up to 2 million users arrive in the first 10 minutes of a big on-sale.', 'Normal day: a few hundred bookings per second across all events.',
                       'Seat maps change rapidly during on-sales; slight staleness in the map is acceptable, but not in the hold.'),
        capacity=py('''
            users, window_s, seats = 2_000_000, 600, 60_000
            print(f"arrivals: {users/window_s:,.0f} users/s; demand is {users/seats:.0f}x the seats")
            map_polls = users / window_s * 2           # each waiting user refreshes the map every ~0.5 s if allowed
            print(f"uncontrolled seat-map reads: {map_polls*2:,.0f}/s; holds attempted: thousands/s on the same 60,000 rows")
            admit_rate = 500                            # users admitted from the queue per second (tuned to checkout capacity)
            print(f"admitting {admit_rate} users/s, buying 1 to 3 seats each: sold out after {seats/(admit_rate*3):.0f} to {seats/admit_rate:.0f} s of admissions")
        '''),
        architecture=arch('Ticketing: a virtual waiting room meters entry; holds are conditional updates on seat rows; payment runs as a saga',
                          ('Edge', 'Users -> CDN: static pages, cached seat maps -> Waiting room: issues signed admission tokens'),
                          ('Checkout', 'Waiting room -> Booking API: requires admission token -> Inventory DB: seat rows, conditional updates\n'
                                       'Booking API -> Payment saga: orchestrated -> Payment provider\n'
                                       'Inventory DB ~> Hold expiry worker: releases expired holds ~> Seat-map cache')),
        api=contract('''
            POST /v1/events/{event_id}/holds   Admission-Token: <signed>   Idempotency-Key: <uuid>
              {"seat_ids": ["A-12", "A-13"]}
              -> 201 {"hold_id": "h-55", "expires_at": "...+8 min"}     -> 409 {"unavailable": ["A-13"]}
            POST /v1/holds/{hold_id}/checkout  {"payment_method": "..."}   Idempotency-Key: <uuid>
              -> 202 {"order_id": "o-7", "status": "PAYMENT_PENDING"}
        '''),
        data=table(('Table', 'Key', 'Columns'), ('seats', '(event_id, seat_id)', 'status (FREE, HELD, SOLD), hold_id, hold_expires_at, version'),
                   ('holds', 'hold_id', 'user_id, event_id, seat_ids, expires_at, status'), ('orders', 'order_id', 'hold_id, payment_ref, status, idempotency_key')),
        components=[p('**Holds as conditional updates.** A hold updates all requested seats in one transaction only if every seat is FREE (or its '
                      'hold has expired). Either all seats are held or none. The database\'s row locks or a version check guarantee that two '
                      'users cannot hold the same seat.'),
                    py('''
                        import sqlite3
                        db = sqlite3.connect(":memory:", isolation_level=None)
                        db.execute("CREATE TABLE seats (seat TEXT PRIMARY KEY, status TEXT, hold_id TEXT, expires INTEGER)")
                        db.executemany("INSERT INTO seats VALUES (?, 'FREE', NULL, 0)", [(s,) for s in ("A1", "A2", "A3")])

                        def hold(hold_id, seats, now, ttl=480):
                            db.execute("BEGIN IMMEDIATE")              # take the write lock: no interleaving holds
                            q = ",".join("?" * len(seats))
                            free = db.execute(f"SELECT COUNT(*) FROM seats WHERE seat IN ({q}) AND "
                                              f"(status = 'FREE' OR (status = 'HELD' AND expires <= ?))", (*seats, now)).fetchone()[0]
                            if free != len(seats):
                                db.execute("ROLLBACK"); return False
                            db.execute(f"UPDATE seats SET status='HELD', hold_id=?, expires=? WHERE seat IN ({q})", (hold_id, now + ttl, *seats))
                            db.execute("COMMIT"); return True

                        def confirm(hold_id, now):
                            cur = db.execute("UPDATE seats SET status='SOLD' WHERE hold_id=? AND status='HELD' AND expires > ?", (hold_id, now))
                            return cur.rowcount

                        print("user 1 holds A1,A2:", hold("h1", ["A1", "A2"], now=0))
                        print("user 2 holds A2,A3:", hold("h2", ["A2", "A3"], now=10), "(A2 is taken: all or nothing)")
                        print("user 2 holds A3:   ", hold("h3", ["A3"], now=11))
                        print("user 1 pays late, after expiry:", confirm("h1", now=600), "seats sold")
                        print("user 4 holds A2 after h1 expired:", hold("h4", ["A2"], now=601))
                        print(db.execute("SELECT seat, status, hold_id FROM seats ORDER BY seat").fetchall())
                    ''', 'SQLite serialises writers with BEGIN IMMEDIATE; PostgreSQL would use SELECT ... FOR UPDATE or a conditional UPDATE checked by row count.'),
                    p('**Payment saga.** Checkout moves the order to PAYMENT_PENDING and calls the provider with an idempotency key. Success '
                      'marks seats SOLD only if the hold is still valid; if the hold expired during payment, refund (compensate). Failures '
                      'release the hold.'),
                    p('**Waiting room.** During on-sales, a queue in front of checkout admits users at the rate checkout can handle and issues '
                      'signed, short-lived admission tokens. Without it, millions of requests hit the same seat rows and the database melts.')],
        tech=table(('Component', 'Choice', 'Why'), ('Inventory', 'Relational database, partitioned by event', 'Transactions and row locks give the no-double-sell guarantee simply'),
                   ('Waiting room', 'Edge queue (CDN feature or a custom queue with a token issuer)', 'Absorbs the crowd away from the core'),
                   ('Seat map', 'Cached snapshot refreshed every second or two', 'Reads vastly outnumber holds; staleness only causes a 409 on hold'),
                   ('Orchestration', 'Workflow engine (Step Functions, Temporal)', 'Timeouts and compensations are explicit and durable')),
        flow=ol('The user waits in the queue, receives an admission token.', 'The seat map loads from cache; the user picks seats.', 'The hold transaction succeeds or returns which seats are gone.',
                'Checkout starts the payment saga with an idempotency key.', 'On success the seats become SOLD and tickets are issued; on failure or timeout the expiry worker frees them.'),
        scale=ul('Partition inventory by event: an on-sale is hot on one partition, so give big events a dedicated database or partition.', 'Seat-map reads scale through caching; holds are limited by the admission rate.',
                 'General admission (no seat choice) can use counters with atomic decrements instead of per-seat rows.'),
        failures=table(('Failure', 'Handling'), ('Payment provider timeout', 'Query by idempotency key; never charge twice; keep the hold until resolved or expired'),
                       ('Expiry worker down', 'Holds still expire logically because the hold query treats expired holds as free'),
                       ('Database primary failure during on-sale', 'Synchronous standby failover; admission paused; holds in flight retried idempotently'),
                       ('Bots', 'Waiting room with bot detection, per-account limits, verified accounts for high-demand events')),
        correctness=ul('No double sale: holds and sales are conditional updates in one database transaction per event partition.', 'Payment and seat state reconcile through the saga and a daily reconciliation against provider settlements.',
                       'Idempotency keys on hold and checkout make retries safe.'),
        security=ul('Admission tokens are signed and bound to the session.', 'PCI scope minimised by using the provider\'s hosted fields or tokens.', 'Rate limits per account and device.'),
        observability=ul('Hold success and conflict rates, checkout latency, saga states and timeouts, queue length and admission rate, database lock waits.'),
        dr=p('Inventory uses synchronous replication within the region (RPO zero for sales); cross-region replicas for disaster recovery with a '
             'documented manual failover, because automatic failover during an on-sale risks split brain on seat state.'),
        cost=p('Peak capacity is needed for minutes; the waiting room lets the core stay modestly sized instead of scaling for the crowd.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Seat state', 'Relational rows with transactions', 'Key-value store with conditional writes', 'Relational: multi-seat atomic holds are simple'),
                        ('Crowd control', 'Autoscale everything', 'Admit at checkout capacity', 'Waiting room: fair and protects correctness')),
        follow=[('Two users click the same seat at the same millisecond. What happens?', 'Both transactions try to update the row; the lock or version check lets exactly one commit; the other gets 409 and a refreshed map.'),
                ('How do you hold seats without a database lock for 8 minutes?', 'The hold is a row state with an expiry, not a held lock; locks last only for the duration of the hold transaction.'),
                ('How would you handle general admission with 100,000 tickets?', 'A counter per ticket type with atomic conditional decrement, possibly split into sub-counters to spread contention.'),
                ('How do you keep the seat map from showing stale availability?', 'You do not fully; refresh every second or two and push deltas over SSE; the hold is the source of truth.'),
                ('How is fairness guaranteed in the queue?', 'Randomise positions for users who arrived before the on-sale started, then first come, first served; one position per verified account.')],
        principal=ul('Commercial rules (presales, dynamic pricing, resale caps) become a rules engine around the inventory core.', 'Fraud and scalping prevention is a product-wide concern.'),
        summary=p('A virtual waiting room meters users into checkout at the rate it can handle. Seat holds are all-or-nothing conditional '
                  'updates in a relational database partitioned by event, with expiry encoded in the row, so no seat can be held or sold '
                  'twice. Payment runs as an idempotent saga that confirms only valid holds and compensates otherwise; seat maps are served '
                  'from a frequently refreshed cache.')))


def chapters():
    return [url_shortener(), rate_limiter(), news_feed(), chat(), ticket_booking()]
