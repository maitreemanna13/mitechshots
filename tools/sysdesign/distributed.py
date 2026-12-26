"""System Design track 2: Distributed Systems (modules 9 to 13 here; 14 to 17 in distributed_b.py)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)

TRACK = {
    'title': 'Distributed', 'accent': 'Systems',
    'lead': 'What changes when a system runs on many machines: partial failure, clocks that disagree, replication, partitioning, '
            'consensus, messaging, distributed transactions, reliability patterns, security and observability.',
    'desc': 'Distributed systems for system design: clocks, CAP and PACELC, consistency models, quorums, replication, sharding, Raft, '
            'leases and fencing tokens, Kafka and queues, exactly-once boundaries, sagas, outbox, retries, circuit breakers, security and SLOs.',
    'when': 'second. These are the mechanisms every high-level design and data platform relies on.',
}

DDIA = 'https://dataintensive.net/'


def dist_fundamentals():
    return chapter('sd-dist-fundamentals', 'Distributed Systems Fundamentals', 'Intermediate',
        p('A distributed system is a set of machines that cooperate through messages over a network. It looks like one system to users '
          'but has no shared memory and no shared clock, and any part of it can fail while the rest keeps running.'),
        table(('Single machine', 'Distributed system'),
              ('A call either returns or the process crashes', 'A request can succeed, fail, or vanish: you cannot tell a slow node from a dead one'),
              ('One clock', 'Every node has its own clock, and they drift apart'),
              ('Shared memory and locks', 'Coordination only through messages, which can be delayed, duplicated or reordered'),
              ('Failure is total', 'Failure is partial: some nodes, links or racks fail while others work')),
        h3('Partial failures and network partitions'),
        p('A **network partition** splits nodes into groups that cannot talk to each other, while each group keeps running. A timeout '
          'cannot tell you whether the remote node crashed, the network dropped your request, the network dropped the reply, or the '
          'node is just slow. Every protocol in this track exists because of that ambiguity: retries need idempotency, leaders need '
          'leases or consensus, and replicas need a rule for who wins.'),
        h3('Clocks'),
        p('Physical clocks drift (quartz oscillators gain or lose time) and are corrected by NTP, which can make a clock jump backwards. '
          'Two timestamps from different machines cannot reliably order events that are close together. Use **monotonic clocks** to '
          'measure durations on one machine, and **logical clocks** to order events across machines. Systems that need global '
          'timestamps either bound clock uncertainty explicitly (Google Spanner\'s TrueTime waits out the uncertainty interval) or '
          'avoid wall-clock ordering altogether.'),
        concept('Lamport timestamps', what='Each node keeps a counter. It increments the counter for every local event and send; on '
                'receive it sets the counter to max(local, received) + 1. If event a happened before b, then L(a) < L(b). The converse '
                'does not hold: a smaller timestamp does not prove causality.',
                how=py('''
                    class Node:
                        def __init__(self, name):
                            self.name, self.t = name, 0
                        def local(self, what):
                            self.t += 1
                            print(f"{self.name} t={self.t}: {what}")
                        def send(self, what):
                            self.t += 1
                            print(f"{self.name} t={self.t}: send {what}")
                            return self.t
                        def receive(self, ts, what):
                            self.t = max(self.t, ts) + 1
                            print(f"{self.name} t={self.t}: receive {what}")

                    a, b = Node("A"), Node("B")
                    a.local("create order")
                    m = a.send("order-created")
                    b.local("unrelated work")
                    b.local("more unrelated work")
                    b.local("still more")
                    b.receive(m, "order-created")      # jumps past A's timestamp: causality preserved
                    b.local("reserve stock")
                ''')),
        concept('Vector clocks', what='Each node keeps a vector with one counter per node. Comparing two vectors tells you whether one '
                'event happened before the other, or whether they were **concurrent** (neither knew about the other). Dynamo-style '
                'stores used them to detect conflicting writes; the cost is a vector that grows with the number of writers.',
                how=py('''
                    def merge(a, b):
                        return {k: max(a.get(k, 0), b.get(k, 0)) for k in a.keys() | b.keys()}

                    def compare(a, b):
                        le = all(a.get(k, 0) <= b.get(k, 0) for k in a.keys() | b.keys())
                        ge = all(a.get(k, 0) >= b.get(k, 0) for k in a.keys() | b.keys())
                        return "equal" if le and ge else "before" if le else "after" if ge else "concurrent"

                    v0 = {"A": 1}                          # A writes cart = [book]
                    v_a = merge(v0, {"A": 2})              # A adds pen, having seen v0
                    v_b = merge(v0, {"B": 1})              # B adds lamp, having seen v0 but not A's second write
                    print("v0 vs v_a:", compare(v0, v_a))
                    print("v_a vs v_b:", compare(v_a, v_b), "-> both versions are kept and the client merges them")
                    print("merged clock after reconciliation:", dict(sorted(merge(v_a, v_b).items())))
                ''')),
        h3('Coordination: leaders, quorums and split brain'),
        defs(('Leader election', 'Choosing one node to make decisions (accept writes, assign work). Safe election needs consensus or a lease from a consensus service.'),
             ('Quorum', 'A minimum number of nodes that must agree. With a majority quorum, any two quorums overlap in at least one node, so a decision cannot be made twice in conflicting ways.'),
             ('Split brain', 'Two nodes both believe they are the leader (typically after a partition) and accept conflicting writes. Prevented by majority quorums, leases that expire, and fencing tokens.'),
             ('Failure detection', 'Heartbeats with timeouts. A short timeout detects failures fast but declares slow nodes dead; adaptive detectors (phi accrual, used by Cassandra and Akka) score suspicion from the observed heartbeat distribution.'),
             ('Membership', 'Which nodes are currently in the cluster. Changing it safely is itself a coordination problem.'),
             ('Gossip protocol', 'Each node periodically exchanges state with a few random peers; information reaches all n nodes in O(log n) rounds (about log₂ n + ln n rounds for simple push gossip) without any central coordinator (Cassandra membership, Consul via Serf).')),
        py('''
            import math, random
            random.seed(3)
            def gossip_rounds(n, fanout=1):
                informed, rounds = {0}, 0
                while len(informed) < n:
                    rounds += 1
                    for node in list(informed):
                        for _ in range(fanout):
                            informed.add(random.randrange(n))
                return rounds
            for n in (10, 100, 1_000, 10_000):
                print(f"{n:>6} nodes: everyone informed after {gossip_rounds(n)} rounds (log2 n + ln n = {math.log2(n) + math.log(n):.1f})")
        '''),
        answer('Distributed systems differ because failures are partial and ambiguous, messages can be lost, delayed or duplicated, and '
               'there is no global clock. So I order events with logical clocks rather than timestamps, make decisions with majority '
               'quorums or consensus, protect leaders with leases and fencing, and design every remote call to be retried safely.'),
        mistakes('Ordering events across machines by wall-clock timestamps.', 'Treating a timeout as proof that the remote side did nothing.',
                 'Choosing two-node clusters for anything that needs a majority (two nodes cannot form a majority after losing one).'),
        followups(('Why do consensus clusters usually have 3 or 5 nodes?', 'A majority of 2f+1 nodes survives f failures: 3 nodes survive 1, '
                   '5 survive 2. Even sizes add cost without adding tolerance (4 nodes still survive only 1), and larger clusters slow every write.'),
                  ('How would you order events from many producers?', 'Within one key or partition, by a sequence number assigned by a single '
                   'writer (a Kafka partition offset). Across keys, either accept partial order or use a consensus-based sequencer, which '
                   'limits throughput.')),
        see(('dsa-distributed', 'DSA Distributed Algorithms track (clocks, gossip, consensus algorithms in code)')),
        refs(('Lamport 1978: Time, Clocks, and the Ordering of Events', 'https://lamport.azurewebsites.net/pubs/time-clocks.pdf'),
             ('MIT 6.5840 Distributed Systems', 'https://pdos.csail.mit.edu/6.824/'),
             ('Spanner: Google\'s Globally-Distributed Database', 'https://research.google/pubs/spanner-googles-globally-distributed-database-2/')),
    )


def cap():
    return chapter('sd-cap', 'CAP, PACELC and Consistency Models', 'Advanced',
        h3('CAP, stated correctly'),
        p('The CAP theorem says that **when a network partition occurs**, a replicated system must choose between **consistency** '
          '(every read sees the latest write, in the sense of linearizability) and **availability** (every request to a non-failed node '
          'gets a non-error response). Partitions are not optional in a real network, so the real choice is what to do during one: '
          'refuse some requests (CP) or answer with possibly stale data (AP).'),
        warn('CAP is not "pick any two of three". You cannot choose to give up partition tolerance; and when there is no partition, '
             'a system can be both consistent and available. CAP also says nothing about latency, which is where most of the everyday '
             'trade-off lies.'),
        h3('PACELC'),
        p('**PACELC** extends CAP: if there is a **P**artition, choose **A** or **C**; **E**lse, in normal operation, choose between '
          '**L**atency and **C**onsistency. Synchronous replication to a distant replica gives consistency at the cost of latency on '
          'every write, even when nothing is broken.'),
        table(('System (typical configuration)', 'During a partition', 'Normal operation'),
              ('Single-leader relational database with synchronous standby', 'Consistency: the minority side stops accepting writes', 'Pays latency for the synchronous replica'),
              ('Dynamo-style store (Cassandra) at consistency ONE', 'Availability: any replica answers', 'Low latency, possibly stale reads'),
              ('Cassandra at QUORUM reads and writes', 'Consistency for those operations if a quorum is reachable', 'Higher latency than ONE'),
              ('DynamoDB with eventually consistent reads', 'Favours availability', 'Low latency; strongly consistent reads optional at higher cost'),
              ('Spanner-style database', 'Consistency', 'Pays latency (commit wait, cross-region consensus)')),
        p('Labels like "CP" or "AP" describe a configuration and an operation, not a product: the same store can behave differently per '
          'query depending on its consistency setting.'),
        h3('Consistency models'),
        table(('Model', 'Guarantee', 'Example where it fits'),
              ('Linearizability (strong)', 'Every operation appears to take effect at one instant between its start and end; all clients see the same order', 'Account balance, unique username, leader lease'),
              ('Sequential consistency', 'All clients see the same order of operations, consistent with each client\'s own order, but not tied to real time', 'Rarely offered directly; a reference point'),
              ('Causal consistency', 'Operations that are causally related are seen in that order by everyone; concurrent ones may be seen in any order', 'Comment replies appear after the comment they answer'),
              ('Read-your-writes', 'A client always sees its own earlier writes', 'A user edits a profile and reloads the page'),
              ('Monotonic reads', 'A client never sees older data after seeing newer data', 'Scrolling a feed served by several replicas'),
              ('Session consistency', 'Read-your-writes and monotonic reads within a session', 'Most user-facing apps; Azure Cosmos DB default level'),
              ('Eventual consistency', 'If writes stop, replicas converge eventually; no bound on staleness', 'Like counts, view counters, search indexes')),
        warn('Serializability and linearizability are different. **Serializability** is a transaction isolation property: concurrent '
             'transactions produce a result equal to some serial order. **Linearizability** is a recency property of single operations on '
             'replicated data. A database can be serializable without being linearizable, and vice versa; "strict serializability" gives both.',
             'Do not confuse'),
        h3('Quorum reads and writes'),
        p('With **N** replicas, a write waits for **W** acknowledgements and a read queries **R** replicas. If **R + W > N**, every read '
          'quorum overlaps every write quorum in at least one replica, so a read can see the latest acknowledged write (with '
          'version numbers to pick the newest). Edge cases still exist: sloppy quorums with hinted handoff, concurrent writes, and '
          'failed writes that reached some replicas can all produce surprising reads, so quorums alone are not linearizability.'),
        py('''
            import itertools, random
            random.seed(5)
            N = 3
            def stale_read_possible(R, W):
                """Try every write set of size W and read set of size R: can a read miss the latest write?"""
                nodes = range(N)
                return any(not set(w) & set(r) for w in itertools.combinations(nodes, W) for r in itertools.combinations(nodes, R))
            for R, W in ((1, 1), (1, 3), (2, 2), (3, 1), (1, 2)):
                print(f"N={N} R={R} W={W}: R+W={R+W} {'>' if R+W>N else '<='} N   stale read possible: {stale_read_possible(R, W)}")
        '''),
        h3('Choosing per use case'),
        table(('Domain', 'Data', 'Consistency needed', 'Why'),
              ('Banking', 'Ledger entries, balances', 'Strong (serializable transactions, linearizable reads of balances)', 'Double spending and lost updates are unacceptable'),
              ('E-commerce', 'Inventory', 'Strong for the final reservation; eventual for the displayed stock count', 'Overselling costs money; a slightly stale "in stock" label is fine'),
              ('E-commerce', 'Shopping cart', 'Causal or session; merge on conflict', 'Availability matters more than a perfect cart'),
              ('Social media', 'Likes, follower counts', 'Eventual', 'A count that is seconds old hurts nobody'),
              ('Social media', 'Privacy settings', 'Read-your-writes at least; ideally causal with the content', 'Hiding a post must take effect before new viewers see it'),
              ('Analytics', 'Dashboards over a lakehouse', 'Snapshot consistency per query; freshness SLA', 'Readers need a consistent table version, not real-time')),
        answer('CAP says that during a partition a replicated system must give up either linearizable consistency or availability; '
               'PACELC adds that without partitions you still trade latency for consistency. I choose per operation: strong consistency '
               'for money and uniqueness, session or causal guarantees for user-facing reads, eventual consistency for counters and '
               'derived views, and I use quorums with R + W > N where the store offers tunable consistency.'),
        followups(('Is a system with a single leader and asynchronous replicas CP or AP?', 'Neither label fits cleanly. Reads from the '
                   'leader are consistent; reads from replicas are stale; on leader failure, unreplicated writes can be lost. Describe '
                   'the guarantees per operation instead of using a two-letter label.'),
                  ('How do you give read-your-writes on top of asynchronous replicas?', 'Route a user\'s reads to the leader for a short '
                   'window after their write, or read from a replica only if its replication position is at least the position of the '
                   'user\'s last write (pass a log sequence number or timestamp token).')),
        refs(('Gilbert and Lynch 2002: Brewer\'s conjecture and the feasibility of CAP', 'https://dl.acm.org/doi/10.1145/564585.564601'),
             ('Abadi 2012: Consistency Tradeoffs in Modern Distributed Database System Design (PACELC)', 'https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf'),
             ('Jepsen: consistency models', 'https://jepsen.io/consistency'),
             ('Brewer 2012: CAP Twelve Years Later', 'https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/')),
    )


def replication():
    return chapter('sd-replication', 'Replication and Partitioning', 'Advanced',
        p('**Replication** keeps copies of the same data on several nodes (for availability, durability and read scale). **Partitioning** '
          '(sharding) splits data so each node holds a subset (for write scale and data size). Large systems do both: each partition is replicated.'),
        h3('Replication topologies'),
        table(('Topology', 'How writes flow', 'Strength', 'Weakness'),
              ('Leader-follower (single leader)', 'All writes go to the leader, which streams changes to followers', 'Simple, no write conflicts', 'Leader is a write bottleneck; failover needed'),
              ('Multi-leader', 'Several leaders (often one per region) accept writes and replicate to each other', 'Local writes in every region, survives region loss', 'Write conflicts must be resolved'),
              ('Leaderless (Dynamo-style)', 'Clients write to several replicas; quorums decide', 'No failover step, high availability', 'Conflicts, read repair, weaker guarantees')),
        table(('Mode', 'Commit waits for', 'Trade-off'),
              ('Synchronous', 'The replica to confirm', 'No data loss on leader failure; write latency includes the slowest synchronous replica'),
              ('Asynchronous', 'The leader only', 'Fast writes; acknowledged writes can be lost on failover; replicas lag'),
              ('Semi-synchronous', 'At least one replica (others asynchronous)', 'A common middle ground')),
        h3('Replication lag and read replicas'),
        p('Read replicas scale reads but serve data that is behind the leader, from milliseconds to minutes under load. Lag causes '
          'reading your own write as missing, seeing time go backwards when alternate requests hit different replicas, and seeing an '
          'answer before its question. Mitigations: route reads after a write to the leader, pin a user to one replica (monotonic reads), '
          'or wait until the replica has caught up to the position the client needs.'),
        h3('Failover'),
        p('Failover detects that the leader is gone, chooses the most up-to-date follower, and redirects writes. Risks: an asynchronous '
          'follower loses the leader\'s last writes; the old leader comes back and still thinks it is the leader (split brain); a too-short '
          'timeout triggers failovers during brief slowdowns. Automate it with a consensus-backed controller and fence the old leader.'),
        h3('Conflict resolution'),
        table(('Strategy', 'How', 'Risk'),
              ('Last write wins (LWW)', 'Keep the value with the highest timestamp', 'Silently drops concurrent writes; clock skew picks the wrong winner'),
              ('Application merge', 'Keep all siblings and let the application merge them (cart union)', 'Application complexity'),
              ('CRDTs', 'Data types whose merge is commutative, associative and idempotent: counters, sets, registers', 'Limited operations; metadata overhead'),
              ('Avoid conflicts', 'Route all writes for a key to one home leader', 'That key loses multi-region write availability')),
        py('''
            class GCounter:
                """Grow-only counter CRDT: each replica increments its own slot; merge takes the max per slot."""
                def __init__(self, rid):
                    self.rid, self.slots = rid, {}
                def inc(self, n=1):
                    self.slots[self.rid] = self.slots.get(self.rid, 0) + n
                def merge(self, other):
                    for r, v in other.slots.items():
                        self.slots[r] = max(self.slots.get(r, 0), v)
                def value(self):
                    return sum(self.slots.values())

            eu, us = GCounter("eu"), GCounter("us")
            eu.inc(3); us.inc(5)                   # concurrent likes in two regions during a partition
            eu.merge(us); us.merge(eu); eu.merge(us)  # merges in any order, any number of times
            print("eu sees", eu.value(), "| us sees", us.value(), "| no likes lost, no coordination needed")
        '''),
        h3('Partitioning strategies'),
        table(('Strategy', 'Placement', 'Good at', 'Problem'),
              ('Hash partitioning', 'hash(key) decides the partition', 'Even spread of keys', 'Range scans touch every partition'),
              ('Range partitioning', 'Contiguous key ranges per partition', 'Range scans, time-ordered data', 'Hot spots (all new writes go to the latest range)'),
              ('Directory-based', 'A lookup service maps key to partition', 'Flexible moves, per-tenant placement', 'The directory is a dependency and must be highly available'),
              ('Consistent hashing with virtual nodes', 'Keys and nodes on a ring', 'Small movement when nodes join or leave', 'Needs many virtual nodes for balance')),
        h3('Rebalancing, hot partitions and cross-shard work'),
        ul('**Rebalancing:** prefer many small partitions assigned to nodes (move whole partitions) over re-hashing keys. Throttle data movement so it does not starve live traffic.',
           '**Hot partitions:** a celebrity user, a popular product or "today" in a date-partitioned table. Fix by adding a suffix to spread one key (write sharding), caching, or splitting the partition.',
           '**Cross-shard queries:** scatter-gather to every shard, then merge; latency follows the slowest shard. Keep the common queries single-shard by choosing the shard key from the access pattern.',
           '**Cross-shard transactions:** need two-phase commit or a saga; most designs avoid them by co-locating data that changes together (all of a customer\'s orders on the customer\'s shard).'),
        py('''
            import hashlib
            from collections import Counter
            def shard(key, n): return int(hashlib.sha1(key.encode()).hexdigest(), 16) % n

            # one celebrity account receives 30% of all writes
            writes = ["user:celebrity"] * 30_000 + [f"user:{i}" for i in range(70_000)]
            load = Counter(shard(k, 8) for k in writes)
            print(f"busiest shard handles {max(load.values())/len(writes):.0%} of writes (fair share 12.5%)")
            # write sharding: spread the hot key over 16 sub-keys; reads of that key now merge 16 rows
            salted = [f"{k}#{i % 16}" if k == "user:celebrity" else k for i, k in enumerate(writes)]
            load = Counter(shard(k, 8) for k in salted)
            print(f"after salting the hot key: busiest shard handles {max(load.values())/len(writes):.0%}")
        '''),
        h3('Growing a database from one node to a cluster'),
        ol('**One primary:** vertical scaling, good indexes, connection pooling. Most systems stay here longer than expected.',
           '**Read replicas and a cache:** reads move off the primary; handle replication lag in the application.',
           '**Functional split:** move independent domains (audit logs, analytics events) to their own databases.',
           '**Partition the large tables:** by tenant or customer, using a routing layer (application, proxy such as Vitess or Citus, or a natively distributed database).',
           '**Replicate each partition and spread across zones:** each shard gets its own leader and followers.'),
        answer('I replicate for availability and read scale and partition for write scale and size. I pick the shard key from the dominant '
               'access pattern so common queries hit one shard, watch for hot keys, and avoid cross-shard transactions by co-locating '
               'data that changes together. With asynchronous replicas I handle lag explicitly with read-your-writes routing, and I '
               'fence old leaders during failover.'),
        followups(('How do you change a shard key on a live system?', 'Dual-write to the old and new layouts (or stream changes with CDC '
                   'into the new layout), backfill history, verify with reconciliation counts and checksums, switch reads gradually, then stop the old writes.'),
                  ('Why is a monotonically increasing key a poor hash-partition key for range scans but a poor range-partition key for writes?',
                   'Hashing it spreads writes evenly but scatters ranges; range partitioning keeps ranges together but sends every new write to the last partition.')),
        see(('db', 'Database Systems guide: sharding and replication'), ('dynamodb', 'DynamoDB guide: partition keys and hot partitions')),
        refs(('Designing Data-Intensive Applications (Kleppmann)', DDIA),
             ('DeCandia et al. 2007: Dynamo', 'https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf'),
             ('Shapiro et al. 2011: Conflict-free Replicated Data Types', 'https://inria.hal.science/inria-00609399/document'),
             ('PostgreSQL: high availability and replication', 'https://www.postgresql.org/docs/current/high-availability.html')),
    )


def consensus():
    return chapter('sd-consensus', 'Consensus and Distributed Coordination', 'Expert',
        p('**Consensus** gets a group of nodes to agree on one value (or one ordered log of values) even if some nodes crash and messages '
          'are delayed, as long as a majority can communicate. A replicated log agreed by consensus drives a **replicated state machine**: '
          'every node applies the same commands in the same order and ends in the same state.'),
        h3('Raft in brief'),
        ol('Nodes are followers, candidates or the leader. Time is divided into numbered **terms**.',
           'A follower that hears no heartbeat within a randomised election timeout becomes a candidate, increments the term and asks for votes. A node votes once per term, and only for a candidate whose log is at least as up to date as its own.',
           'A candidate with votes from a majority becomes leader for that term; randomised timeouts make split votes rare.',
           'The leader appends client commands to its log and replicates them. An entry is **committed** once stored on a majority; committed entries are never lost, because any future leader must have them.',
           'A leader that sees a higher term steps down. An old leader cut off in a minority partition cannot commit anything, because it cannot reach a majority.'),
        py('''
            import random
            random.seed(11)
            class Cluster:
                def __init__(self, n):
                    self.n, self.term, self.leader, self.log = n, 0, None, []
                def elect(self, reachable):
                    """A candidate in a group of `reachable` nodes wins only with a majority of the whole cluster."""
                    self.term += 1
                    if len(reachable) > self.n // 2:
                        self.leader = min(reachable)
                        return f"term {self.term}: node {self.leader} elected with {len(reachable)}/{self.n} votes"
                    return f"term {self.term}: no leader in a group of {len(reachable)}/{self.n} (no majority)"
                def commit(self, entry, reachable):
                    if self.leader in reachable and len(reachable) > self.n // 2:
                        self.log.append((self.term, entry))
                        return f"committed {entry!r} on {len(reachable)}/{self.n} nodes"
                    return f"cannot commit {entry!r}: leader reaches only {len(reachable)}/{self.n}"

            c = Cluster(5)
            print(c.elect({1, 2, 3, 4, 5}))
            print(c.commit("x=1", {1, 2, 3, 4, 5}))
            # partition: {1, 2} and {3, 4, 5}
            print(c.commit("x=2", {1, 2}))         # old leader in the minority cannot commit
            print(c.elect({3, 4, 5}))              # the majority side elects a new leader
            print(c.commit("x=3", {3, 4, 5}))
            print("log:", c.log)
        ''', 'A teaching model of the majority rule only; real Raft also checks log terms, handles retries and persists state.'),
        p('**Paxos** solves the same problem and came first; Multi-Paxos for a log is equivalent in power to Raft. Raft was designed to be '
          'easier to understand and implement, and is used by etcd, Consul and CockroachDB; ZooKeeper uses its own protocol, ZAB.'),
        h3('Consensus versus replication'),
        p('Replication copies data; consensus decides the order of changes and who is in charge. Many systems use consensus only for '
          'small, critical metadata (which node leads each partition, cluster membership, configuration) and use cheaper replication '
          'for the bulk data. Kafka (KRaft) runs a Raft quorum for cluster metadata while partitions replicate through leader and '
          'in-sync replicas. Not every system needs consensus: a stateless web tier needs none, and many data pipelines rely on '
          'idempotent writes and a transactional table format instead.'),
        h3('Distributed locks, leases and fencing tokens'),
        p('A **lease** is a lock with an expiry: if the holder dies, the lock frees itself. But a holder can pause (garbage collection, '
          'VM migration) past its expiry and then act as if it still holds the lock, while a second client has taken it. **Fencing '
          'tokens** fix this: the lock service hands out a number that increases with every grant, and the protected resource rejects '
          'any write carrying a token lower than the highest it has seen.'),
        py('''
            class LockService:
                def __init__(self):
                    self.token = 0
                def acquire(self, who):
                    self.token += 1
                    print(f"lock granted to {who} with token {self.token}")
                    return self.token

            class Storage:
                def __init__(self):
                    self.highest, self.data = 0, None
                def write(self, value, token):
                    if token < self.highest:
                        print(f"REJECTED write {value!r}: token {token} < {self.highest} (stale lock holder)")
                        return
                    self.highest, self.data = token, value
                    print(f"accepted write {value!r} with token {token}")

            locks, store = LockService(), Storage()
            t1 = locks.acquire("client-1")
            # client-1 pauses for a long GC; its lease expires; client-2 gets the lock
            t2 = locks.acquire("client-2")
            store.write("from client-2", t2)
            store.write("from client-1 after waking up", t1)
            print("final value:", store.data)
        '''),
        warn('A lock built on a single Redis node, or on timing assumptions alone, does not give mutual exclusion under pauses and '
             'failover. If correctness depends on the lock, use a consensus-backed service (etcd, ZooKeeper) and fencing tokens checked '
             'by the resource. If the lock only avoids duplicate work (efficiency), a simpler lease is fine.', 'Lock safety'),
        h3('ZooKeeper and etcd'),
        table(('', 'ZooKeeper', 'etcd'),
              ('Protocol', 'ZAB (atomic broadcast)', 'Raft'),
              ('Data model', 'Hierarchical znodes; ephemeral and sequential nodes', 'Flat key-value with revisions and leases'),
              ('Typical use', 'Kafka (older versions), HBase, Hadoop coordination', 'Kubernetes cluster state, service configuration'),
              ('Primitives built on it', 'Leader election, locks, group membership via ephemeral nodes and watches', 'Leader election and locks via leases and revisions; watches')),
        h3('Partition scenarios'),
        table(('Scenario', 'What a correct system does'),
              ('Leader isolated in a minority', 'It cannot commit; it steps down when its lease expires or when it learns of a higher term. The majority elects a new leader.'),
              ('Even split (2 and 2 in a 4-node cluster)', 'Neither side has a majority; writes stop until the partition heals. This is why clusters use odd sizes.'),
              ('Client connected to the minority side', 'Its writes fail or time out; reads must not be served as linearizable unless the node confirms it is still leader (read index or lease read).'),
              ('Old leader returns after the partition heals', 'It sees the higher term, steps down, and discards uncommitted entries that conflict with the new leader\'s log.')),
        answer('Consensus (Raft, Paxos) lets a majority agree on an ordered log, so a replicated state machine survives minority failures '
               'without split brain. I use it for small, critical metadata (leadership, membership, configuration) through a service '
               'such as etcd or ZooKeeper, protect shared resources with leases plus fencing tokens, and avoid putting consensus on '
               'the bulk data path unless strong consistency demands it.'),
        followups(('Why does Raft require a majority rather than any two nodes?', 'Any two majorities overlap, so a new leader is guaranteed '
                   'to have every committed entry and two leaders cannot commit conflicting entries in the same term.'),
                  ('What does the FLP result say, and why do real systems still work?', 'In a fully asynchronous network, no deterministic '
                   'protocol can guarantee consensus terminates if even one node may crash. Real systems keep safety always and rely on '
                   'timeouts (partial synchrony) for progress, so they may stall during bad periods but never disagree.')),
        refs(('Ongaro and Ousterhout 2014: In Search of an Understandable Consensus Algorithm (Raft)', 'https://raft.github.io/raft.pdf'),
             ('Lamport: Paxos Made Simple', 'https://lamport.azurewebsites.net/pubs/paxos-simple.pdf'),
             ('etcd documentation', 'https://etcd.io/docs/'), ('Apache ZooKeeper documentation', 'https://zookeeper.apache.org/doc/current/'),
             ('Kleppmann: How to do distributed locking', 'https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html')),
    )


def messaging():
    return chapter('sd-messaging', 'Messaging and Event-Driven Architecture', 'Advanced',
        table(('Pattern', 'Delivery', 'After consumption', 'Examples'),
              ('Message queue', 'Each message to one consumer of the queue', 'Deleted when acknowledged', 'Amazon SQS, RabbitMQ queues'),
              ('Publish-subscribe', 'Each message to every subscriber', 'Pushed to subscribers, not kept', 'Amazon SNS, RabbitMQ fan-out exchanges'),
              ('Event stream (log)', 'Consumers read an ordered, retained log at their own position', 'Kept for the retention period; can be replayed', 'Apache Kafka, Amazon Kinesis, Amazon MSK')),
        h3('Kafka concepts'),
        defs(('Topic and partition', 'A topic is split into partitions; each partition is an append-only log on one leader broker, replicated to followers.'),
             ('Offset', 'A message\'s position in its partition. Consumers commit the offset they have processed to resume after restarts.'),
             ('Consumer group', 'Consumers sharing a group id split the partitions between them: each partition is read by one consumer of the group. More consumers than partitions leaves some idle.'),
             ('Ordering', 'Guaranteed only within a partition. Messages with the same key go to the same partition, so per-key order holds; there is no order across partitions.'),
             ('Retention and replay', 'Messages are kept by time or size (or by key with log compaction), so a new consumer or a fixed bug can reprocess history.'),
             ('Consumer lag', 'Latest offset minus committed offset per partition: the backlog. Rising lag means consumers are slower than producers.')),
        table(('Service', 'Model', 'Ordering', 'Notes'),
              ('Apache Kafka / Amazon MSK', 'Partitioned log', 'Per partition', 'You size partitions and brokers; replay by offset; transactions for exactly-once within Kafka'),
              ('Amazon Kinesis Data Streams', 'Sharded log', 'Per shard', 'Each shard has documented write and read limits; on-demand or provisioned capacity'),
              ('Amazon SQS standard', 'Queue', 'Best effort', 'At-least-once delivery; nearly unlimited throughput'),
              ('Amazon SQS FIFO', 'Queue', 'Per message group', 'Deduplication within a 5-minute window; lower throughput limits than standard'),
              ('Amazon SNS', 'Pub-sub fan-out', 'FIFO topics available', 'Pushes to SQS, Lambda, HTTP, email'),
              ('RabbitMQ', 'Broker with exchanges and queues', 'Per queue (with caveats on redelivery)', 'Flexible routing; streams feature for log-style use')),
        h3('Delivery semantics'),
        table(('Semantics', 'How', 'Consequence'),
              ('At-most-once', 'Commit the offset (or acknowledge) before processing', 'A crash loses the message'),
              ('At-least-once', 'Process, then commit', 'A crash after processing and before committing redelivers: duplicates'),
              ('Exactly-once processing (effectively once)', 'At-least-once delivery plus idempotent or transactional effects', 'The effect happens once even though delivery may repeat')),
        p('Kafka offers exactly-once semantics for **read-process-write inside Kafka**: an idempotent producer removes duplicates caused '
          'by producer retries, and transactions commit the output messages and the consumer offsets atomically, read by consumers with '
          '`isolation.level=read_committed`. The guarantee ends at Kafka\'s boundary. When the effect is outside Kafka (a database row, '
          'an email, a payment API), you need an idempotent write keyed by a message id, or a transactional sink that stores the offset '
          'together with the data.'),
        warn('"Exactly-once" never means a message is delivered exactly once over the network. It means the observable effect happens '
             'once, within a defined boundary. Always state the boundary.'),
        py('''
            import sqlite3
            db = sqlite3.connect(":memory:")
            db.executescript("""
                CREATE TABLE processed (message_id TEXT PRIMARY KEY);
                CREATE TABLE balance (account TEXT PRIMARY KEY, amount INTEGER);
                INSERT INTO balance VALUES ('acc-1', 0);
            """)

            def handle(msg):
                """Idempotent consumer: the dedup record and the effect commit in one local transaction."""
                with db:                                    # one transaction
                    try:
                        db.execute("INSERT INTO processed VALUES (?)", (msg["id"],))
                    except sqlite3.IntegrityError:
                        return "duplicate ignored"
                    db.execute("UPDATE balance SET amount = amount + ? WHERE account = ?", (msg["amount"], msg["account"]))
                    return "applied"

            deliveries = [{"id": "m1", "account": "acc-1", "amount": 100},
                          {"id": "m2", "account": "acc-1", "amount": 50},
                          {"id": "m1", "account": "acc-1", "amount": 100}]   # redelivered after a consumer crash
            for m in deliveries:
                print(m["id"], handle(m))
            print("balance:", db.execute("SELECT amount FROM balance").fetchone()[0], "(150, not 250)")
        '''),
        h3('Dead-letter queues and poison messages'),
        p('A **poison message** fails every time (bad format, a bug). Without a limit it blocks a partition or loops forever. Retry a '
          'bounded number of times with backoff, then move it to a **dead-letter queue** (DLQ) with the error and metadata, alert, fix, '
          'and redrive. In a partitioned log, a poison message blocks only its partition, but it blocks it completely, so per-key ordering '
          'and DLQs must be designed together (park the key, or accept the reorder).'),
        h3('Schemas and evolution'),
        p('Producers and consumers deploy independently, so message schemas must evolve compatibly. A **schema registry** stores versions '
          'and checks compatibility on registration. **Backward compatible** changes let new consumers read old messages (add a field with '
          'a default); **forward compatible** changes let old consumers read new messages (ignore unknown fields). Removing a required '
          'field or changing a type breaks one side.'),
        table(('Change', 'Avro / Protobuf with registry', 'Safe?'),
              ('Add optional field with default', 'Old and new readers both work', 'Yes (full compatibility)'),
              ('Remove optional field', 'Readers use the default', 'Usually'),
              ('Rename a field', 'Seen as remove + add', 'Only with aliases (Avro) or a stable field number (Protobuf)'),
              ('Change type (string to int)', 'Readers fail', 'No: add a new field instead')),
        h3('Backpressure and lag'),
        p('Pull-based logs give natural backpressure: a slow consumer just falls behind, and lag grows instead of the broker pushing harder. '
          'Watch lag in time (how old is the oldest unprocessed message), not just in messages. To catch up: add consumers up to the '
          'partition count, speed up processing (batching, fewer synchronous calls), or add partitions (which changes key-to-partition '
          'mapping for new messages, so plan partitions with growth room from the start).'),
        arch('Event-driven order flow: the order service writes its database and publishes an event; independent consumers react asynchronously',
             ('Order service', 'API -> Orders DB: transaction with outbox row -> Outbox relay: CDC or poller'),
             ('Event stream', 'Outbox relay ~> orders topic: key = order_id ~> Inventory consumer\n'
                              'orders topic ~> Email consumer: idempotent by event_id\n'
                              'orders topic ~> Analytics sink: lakehouse bronze table\n'
                              'Inventory consumer ~> DLQ: after 5 failed attempts')),
        answer('I choose a queue when each task needs one worker, pub-sub for fan-out notifications, and a retained log such as Kafka or '
               'Kinesis when I need ordering per key, replay or many independent consumers. I partition by the key whose order matters, '
               'process at least once with idempotent effects, bound retries into a DLQ, govern schemas through a registry, and alert on '
               'consumer lag measured in time.'),
        mistakes('Assuming global ordering in Kafka.', 'Claiming end-to-end exactly-once while writing to an external system without idempotency.',
                 'Unbounded retries that block a partition.', 'Too few partitions for the consumer parallelism you will need.'),
        followups(('A consumer group has 12 partitions and 20 consumers. What happens?', 'Eight consumers are idle; each partition is '
                   'assigned to exactly one consumer in a group. To use 20 consumers you need at least 20 partitions.'),
                  ('How do you keep per-customer order and still scale?', 'Key messages by customer id so each customer\'s events go to one '
                   'partition; scale with more partitions. Hot customers may still need special handling.')),
        see(('kafka', 'Streaming: Kafka and Kinesis guide'), ('kinesis', 'Amazon Kinesis guide'), ('sqs', 'Amazon SQS guide'),
            ('sns', 'SNS and EventBridge guide'), ('stream-arch', 'Streaming Architecture guide')),
        refs(('Apache Kafka documentation: design and semantics', 'https://kafka.apache.org/documentation/#semantics'),
             ('Confluent: exactly-once semantics in Kafka', 'https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/'),
             ('Amazon SQS FIFO queues', 'https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues.html'),
             ('Amazon Kinesis Data Streams quotas', 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html')),
    )


def chapters():
    from sysdesign import distributed_b
    return [dist_fundamentals(), cap(), replication(), consensus(), messaging()] + distributed_b.chapters()
