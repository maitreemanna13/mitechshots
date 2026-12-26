"""Track 4: Algorithms behind modern data platforms. General ideas simulated in Python; platform specifics linked to their docs."""
from dsaref.kit import chapter, diagram, followups, h3, mistakes, p, py, refs, table, tip, ul, untested, why

TRACK = {
    'slug': 'platform-internals', 'short': 'Platform Internals', 'title': 'Platform', 'accent': 'Internals', 'icon': 'database', 'tone': 'sand',
    'card': 'Spark, Databricks, Kafka, database indexes, storage engines and 10 build-it-yourself projects.',
    'when': 'read it to connect algorithms to the tools you run: why a query is fast, a table needs compaction, or a filter skips files.',
    'desc': 'The algorithms inside data platforms: B+Trees and LSM trees, columnar encodings, min-max data skipping, bitmap indexes, query execution, Kafka logs and 10 mini projects.',
    'lead': 'Databases, lakehouses and streaming systems are built from the structures in the other tracks. Each chapter simulates the general idea in plain Python, then says how specific platforms apply it, with links to their own documentation. General computer science and platform-specific behaviour are kept apart.',
}

SQL_NOTE = 'needs a running database, which this site build does not start. Read the plan output in your own environment.'


def chapters():
    from dsaref import projects
    return _core() + projects.chapters()


def _core():
    return [
        chapter('btree-lsm', 'B+Trees versus LSM Trees', 'Advanced',
            p('A **B+Tree** keeps keys sorted in wide pages: internal pages hold separator keys, leaf pages hold the entries and are linked for range scans. With a fan-out of a few hundred, a billion keys need only four or five levels, so a lookup reads a handful of pages. Updates change pages **in place**.'),
            p('An **LSM tree** (log-structured merge tree) buffers writes in memory (the **memtable**, protected by a write-ahead log), flushes it as an immutable sorted file (an **SSTable**), and later **compacts** files by merging them. Writes are sequential and fast; reads may check several files, so each file carries a Bloom filter and key ranges to skip most of them.'),
            py('''
                import bisect, math

                for fanout in (100, 500):
                    for n in (10**6, 10**9):
                        print(f"B+Tree fan-out {fanout}: {n:>13,} keys -> about {math.ceil(math.log(n, fanout))} levels")

                class LSM:
                    def __init__(self, memtable_limit=4):
                        self.mem, self.runs, self.limit = {}, [], memtable_limit     # runs: newest first, each a sorted list
                        self.ingested = self.written = 0
                    def put(self, key, value):
                        self.mem[key] = value; self.ingested += 1
                        if len(self.mem) >= self.limit:
                            run = sorted(self.mem.items())
                            self.runs.insert(0, run); self.written += len(run); self.mem = {}
                    def get(self, key):
                        if key in self.mem:
                            return self.mem[key], 0
                        for probes, run in enumerate(self.runs, 1):
                            if run[0][0] <= key <= run[-1][0]:                         # key-range check (a Bloom filter does more)
                                i = bisect.bisect_left(run, (key,))
                                if i < len(run) and run[i][0] == key:
                                    return run[i][1], probes
                        return None, len(self.runs)
                    def compact(self):
                        if self.mem:                                                    # flush the memtable first
                            self.runs.insert(0, sorted(self.mem.items())); self.written += len(self.mem); self.mem = {}
                        merged = {}
                        for run in reversed(self.runs):                                # oldest first: newer values overwrite
                            merged.update(run)
                        self.runs = [sorted((k, v) for k, v in merged.items() if v is not None)]   # None = tombstone, dropped
                        self.written += len(self.runs[0])

                db = LSM()
                for i in range(20):
                    db.put(f"k{i % 8:02d}", i)                                        # 8 keys updated repeatedly
                db.put("k03", None)                                                   # delete = write a tombstone
                v, probes = db.get("k01")
                print(f"before compaction: {len(db.runs)} files, get(k01) = {v} after checking {probes} file(s)")
                db.compact()
                assert db.get("k01") == (17, 1) and db.get("k03")[0] is None and len(db.runs[0]) == 7
                print(f"after compaction: {len(db.runs)} file, {len(db.runs[0])} live keys; "
                      f"write amplification {db.written / db.ingested:.1f}x (rows written to files / rows ingested)")
            '''),
            table(('', 'B+Tree', 'LSM tree'),
                  ('Writes', 'Random page updates in place', 'Sequential: memtable, flush, compaction'),
                  ('Point reads', 'One root-to-leaf path', 'Memtable, then files newest first; Bloom filters skip most'),
                  ('Range scans', 'Excellent: linked sorted leaves', 'Merge across files; good after compaction'),
                  ('Write amplification', 'Page rewrites, plus WAL', 'Each row rewritten by every compaction it passes through'),
                  ('Read amplification', 'Low', 'Higher until compaction catches up'),
                  ('Space amplification', 'Fragmentation inside pages', 'Old versions and tombstones until compacted'),
                  ('Typical engines', 'PostgreSQL and MySQL InnoDB indexes; MongoDB WiredTiger (B-tree by default)', 'RocksDB, Cassandra, HBase, many time-series stores')),
            why('This is why a Cassandra table with heavy deletes slows down until compaction removes tombstones, and why a PostgreSQL index makes range queries cheap but every extra index slows down writes.'),
            refs(('PostgreSQL: B-tree indexes', 'https://www.postgresql.org/docs/current/btree.html'), ('RocksDB overview', 'https://github.com/facebook/rocksdb/wiki/RocksDB-Overview'),
                 ('Cassandra storage engine', 'https://cassandra.apache.org/doc/latest/cassandra/architecture/storage-engine.html'),
                 ('MongoDB: WiredTiger', 'https://www.mongodb.com/docs/manual/core/wiredtiger/'))),

        chapter('columnar', 'Columnar Storage and Encodings', 'Intermediate',
            p('Analytical queries read a few columns of many rows. Columnar formats such as Parquet and ORC store each column contiguously, so a query reads only the columns it needs, and similar values sit together and compress well. Three encodings do most of the work:'),
            ul('**Dictionary encoding**: store each distinct value once and replace values by small integer codes. Great for low-cardinality strings (country, status).',
               '**Run-length encoding (RLE)**: store (value, run length). Great after sorting, when equal values are adjacent.',
               '**Bit packing**: store small integers in the minimum number of bits (codes 0 to 5 need 3 bits, not 32).'),
            py('''
                import random

                rng = random.Random(9)
                statuses = ["delivered", "shipped", "pending", "returned", "cancelled", "lost"]
                column = rng.choices(statuses, [70, 15, 8, 4, 2, 1], k=100_000)
                raw = sum(len(s) for s in column)

                dictionary = sorted(set(column))
                code = {v: i for i, v in enumerate(dictionary)}
                codes = [code[v] for v in column]
                bits = max(1, (len(dictionary) - 1).bit_length())
                dict_bytes = sum(map(len, dictionary)) + len(codes) * bits // 8

                def rle(values):
                    runs = []
                    for v in values:
                        if runs and runs[-1][0] == v:
                            runs[-1][1] += 1
                        else:
                            runs.append([v, 1])
                    return runs

                unsorted_runs, sorted_runs = rle(codes), rle(sorted(codes))
                assert [dictionary[c] for c in codes] == column                         # lossless
                assert sum(n for _, n in sorted_runs) == len(column)
                print(f"raw strings: {raw:,} bytes")
                print(f"dictionary + {bits}-bit codes: {dict_bytes:,} bytes ({raw / dict_bytes:.0f}x smaller)")
                print(f"RLE runs: {len(unsorted_runs):,} in arrival order, {len(sorted_runs)} after sorting by status")
            '''),
            p('Parquet combines these: dictionary pages plus a hybrid of RLE and bit packing for the codes, then general compression (Snappy, Zstd) on top. Sorting or clustering data before writing makes runs long and statistics tight, which also helps the next chapter.'),
            refs(('Apache Parquet: encodings', 'https://parquet.apache.org/docs/file-format/data-pages/encodings/'))),

        chapter('data-skipping', 'Min-Max Statistics, Data Skipping and Pruning', 'Advanced',
            p('If each file (or row group, or block) records the **minimum and maximum** of a column, a query with `WHERE order_date = ...` can skip every file whose range excludes the value without opening it. **Partition pruning** is the coarse version: whole directories or partitions are skipped by the partition column. Both work only when the data layout makes ranges narrow, which is why clustering, sort keys and Z-ordering matter.'),
            py('''
                import random

                rng = random.Random(4)
                rows = [(rng.randrange(365), rng.randrange(10_000)) for _ in range(200_000)]   # (day, customer)

                def write_files(rows, per_file=10_000):
                    files = [rows[i:i + per_file] for i in range(0, len(rows), per_file)]
                    return [dict(rows=f, min_day=min(r[0] for r in f), max_day=max(r[0] for r in f)) for f in files]

                def query_day(files, day):
                    read = [f for f in files if f["min_day"] <= day <= f["max_day"]]   # skip by statistics
                    hits = sum(1 for f in read for r in f["rows"] if r[0] == day)
                    return hits, len(read)

                for layout, data in (("arrival order", rows), ("clustered by day", sorted(rows))):
                    files = write_files(data)
                    hits, read = query_day(files, 100)
                    print(f"{layout:<17}: {len(files)} files, read {read:>2} for day 100 ({hits} matching rows)")
                assert query_day(write_files(sorted(rows)), 100)[1] <= 2
            '''),
            table(('Platform', 'How it uses the idea', 'Source'),
                  ('Delta Lake', 'Collects min and max per column for the first columns of the schema (configurable with `delta.dataSkippingNumIndexedCols`) and skips files at query time; Z-ordering improves it', '[Delta Lake optimizations](https://docs.delta.io/latest/optimizations-oss.html)'),
                  ('Apache Iceberg', 'Manifest files store partition values and column bounds per data file, so planning prunes files before reading them', '[Iceberg spec](https://iceberg.apache.org/spec/)'),
                  ('Snowflake', 'Micro-partitions with metadata such as value ranges per column, used to prune micro-partitions', '[Snowflake micro-partitions](https://docs.snowflake.com/en/user-guide/tables-clustering-micropartitions)'),
                  ('Amazon Redshift', 'Sort keys plus per-block minimum and maximum values (zone maps) let scans skip blocks', '[Redshift sort keys](https://docs.aws.amazon.com/redshift/latest/dg/t_Sorting_data.html)'),
                  ('Parquet readers', 'Row-group statistics enable predicate pushdown', '[Parquet format](https://parquet.apache.org/docs/file-format/)')),
            mistakes('Partitioning by a high-cardinality column (customer id): millions of tiny files.', 'Wrapping a filtered column in a function (`WHERE year(ts) = 2026`), which can defeat pruning in some engines; filter on the raw column or a partition column.'),
            refs(('Iceberg: performance', 'https://iceberg.apache.org/docs/latest/performance/'))),

        chapter('bitmaps', 'Bitmap Indexes and Bitmap Filtering', 'Intermediate',
            p('A **bitmap index** keeps one bit array per distinct value: bit i is 1 if row i has that value. Filters become bitwise operations: `status = shipped AND region IN (EU, UK)` is `shipped & (EU | UK)`, processed 64 rows per machine word. Bitmaps suit low-cardinality columns; compressed formats such as Roaring keep sparse bitmaps small.'),
            py('''
                import random

                rng = random.Random(2)
                n = 100_000
                status = rng.choices(["shipped", "pending", "returned"], [6, 3, 1], k=n)
                region = rng.choices(["EU", "UK", "US", "APAC"], k=n)

                def bitmap(column, value):
                    b = 0
                    for i, v in enumerate(column):
                        if v == value:
                            b |= 1 << i                    # Python ints are arbitrary-length bit arrays
                    return b

                idx = {("status", v): bitmap(status, v) for v in set(status)}
                idx.update({("region", v): bitmap(region, v) for v in set(region)})
                match = idx[("status", "shipped")] & (idx[("region", "EU")] | idx[("region", "UK")])
                count = match.bit_count() if hasattr(int, "bit_count") else bin(match).count("1")
                expected = sum(1 for s, r in zip(status, region) if s == "shipped" and r in ("EU", "UK"))
                assert count == expected
                print(f"rows matching shipped AND region in (EU, UK): {count:,} of {n:,}, found with 2 ORs and 1 AND over bitmaps")
            '''),
            p('The same trick appears as **bitmap filtering** in query engines (a semi-join filter built from one side of a join and applied while scanning the other) and in Bloom-filter joins. Check your engine\'s documentation for which variant it uses; the name "bitmap" covers several different structures.'),
            refs(('Roaring bitmaps', 'https://roaringbitmap.org/'))),

        chapter('execution', 'Query Execution: Operators, Pushdown and Cost-Based Choices', 'Advanced',
            p('A query plan is a **tree of operators**: scans at the leaves, then filters, projections, joins and aggregates. In the classic **iterator (Volcano) model** each operator pulls rows from its child; Python generators show the idea directly. Modern engines process batches of column values (vectorised execution) or compile the tree into code, but the tree is the same.'),
            py('''
                def scan(table, stats):
                    for row in table:
                        stats["rows read"] += 1
                        yield row

                def filter_(rows, pred):
                    return (r for r in rows if pred(r))

                def project(rows, cols):
                    return ({c: r[c] for c in cols} for r in rows)

                def hash_aggregate(rows, key, val):
                    out = {}
                    for r in rows:
                        out[r[key]] = out.get(r[key], 0) + r[val]
                    return out

                files = {d: [{"day": d, "store": s, "sales": (d * s) % 97} for s in range(50)] for d in range(30)}
                every = [r for rows in files.values() for r in rows]

                naive = {"rows read": 0}                     # read everything, then filter
                res1 = hash_aggregate(project(filter_(scan(every, naive), lambda r: r["day"] >= 28), ["store", "sales"]), "store", "sales")
                pushed = {"rows read": 0}                    # partition pruning: only days 28 and 29 are scanned
                res2 = hash_aggregate(project(scan([r for d in (28, 29) for r in files[d]], pushed), ["store", "sales"]), "store", "sales")
                assert res1 == res2
                print(f"same answer; rows read without pruning {naive['rows read']:,}, with pruning {pushed['rows read']:,}")
            '''),
            h3('Cost-based optimisation'),
            p('A **cost-based optimiser** estimates the rows each operator produces (from table statistics: row counts, distinct values, histograms) and picks join orders and algorithms with the lowest estimated cost. Wrong estimates, often from stale statistics or correlated columns, lead to bad plans such as a nested-loop join over millions of rows. **Adaptive Query Execution** in Spark re-plans at shuffle boundaries using the actual sizes measured at run time: it can switch a sort-merge join to a broadcast join, coalesce small partitions and split skewed ones.'),
            py('''
                # cardinality estimates, assuming uniform data: 10M orders, 500k customers, 200 countries, filter keeps 1 country
                orders, customers, countries = 10_000_000, 500_000, 200
                nz = countries / 200

                def hash_join(left, right, out):
                    return left + right + out                # read both inputs, write the output

                big_first = hash_join(orders, customers, orders) + hash_join(orders, nz, orders / countries)
                filter_first = hash_join(nz, customers, customers / countries) + hash_join(customers / countries, orders, orders / countries)
                print(f"orders JOIN customers, then JOIN filtered countries: {big_first:>12,.0f} rows processed")
                print(f"filtered countries JOIN customers, then JOIN orders: {filter_first:>12,.0f} rows processed")
                assert filter_first < big_first / 2
            '''),
            p('The numbers come from a deliberately simple cost model: the point is the method (estimate cardinalities, compare plans), not the formula. Real optimisers model I/O, CPU and memory, and differ between engines.'),
            untested('''
                EXPLAIN (ANALYZE, BUFFERS)
                SELECT c.country, sum(o.amount)
                FROM orders o JOIN customers c ON c.id = o.customer_id
                WHERE o.order_date >= DATE '2026-01-01'
                GROUP BY c.country;
            ''', 'SQL', SQL_NOTE),
            mistakes('Reading `EXPLAIN` without `ANALYZE` and trusting the estimates.', 'Forgetting to refresh statistics after a large load.'),
            refs(('PostgreSQL: using EXPLAIN', 'https://www.postgresql.org/docs/current/using-explain.html'),
                 ('Spark: adaptive query execution', 'https://spark.apache.org/docs/latest/sql-performance-tuning.html#adaptive-query-execution'))),

        chapter('kafka-log', 'Kafka: Logs, Offsets and Compaction', 'Advanced',
            p('Each Kafka partition is an append-only log split into **segment** files. A record\'s **offset** is its position in the partition. To find an offset quickly, a sparse index maps some offsets to byte positions; a binary search finds the nearest entry and a short scan finishes the job. **Log compaction** keeps at least the latest record for each key (and removes keys whose latest record is a tombstone after a delay), turning a topic into a durable changelog of current state.'),
            py('''
                import bisect

                log = [(off, f"key-{off % 5}", f"v{off}") for off in range(1_000)]          # (offset, key, value)
                index = [(off, off * 120) for off in range(0, 1_000, 64)]                    # every 64th offset -> byte position
                index_offsets = [o for o, _ in index]

                def locate(offset):
                    i = bisect.bisect_right(index_offsets, offset) - 1                      # nearest indexed offset at or before
                    start_offset, byte_pos = index[i]
                    scanned = offset - start_offset                                         # records read sequentially from there
                    return byte_pos, scanned

                pos, scanned = locate(700)
                print(f"offset 700: start at byte {pos:,} (offset {index_offsets[bisect.bisect_right(index_offsets, 700) - 1]}), scan {scanned} records")

                def compact(records):
                    latest = {}
                    for off, key, value in records:
                        latest[key] = (off, key, value)
                    return sorted(v for v in latest.values() if v[2] is not None)          # offsets keep their original values

                changes = log + [(1_000, "key-2", None)]                                    # tombstone for key-2
                compacted = compact(changes)
                assert [k for _, k, _ in compacted] == ["key-0", "key-1", "key-3", "key-4"]
                print(f"{len(changes):,} records -> {len(compacted)} after compaction:", [(o, k) for o, k, _ in compacted])
            '''),
            ul('Ordering is guaranteed **within a partition**, not across a topic.', 'Consumers in a group split the partitions; offsets are committed per group, so other groups read independently.',
               'Retention by time or size deletes whole old segments; compaction rewrites segments per key. They answer different needs: event history versus latest state.'),
            refs(('Apache Kafka documentation: log compaction', 'https://kafka.apache.org/documentation/#compaction'), ('Apache Kafka documentation: design', 'https://kafka.apache.org/documentation/#design'))),
    ]
