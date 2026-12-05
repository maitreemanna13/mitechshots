"""PySpark quiz questions (Quiz centre). Original questions.

Questions with check='spark' are run by verify_quizbank.py against a local Spark 3.5: the code's printed output must equal
the option marked correct. The prelude gives every snippet `spark`, `F` (pyspark.sql.functions) and `Window`.
"""
from quizbank import Q

G = 'Spark Databricks Reference.html'

QUESTIONS = [
    Q('pyspark-001', 'Transformations and actions', 'Beginner', 'code', 'What does this print?',
      ['2', '3', '1', 'Nothing: filter is lazy, so no job runs'], 0,
      'The filter is lazy, but <code>count()</code> is an action, so it runs the plan: two rows have x greater than 1.',
      code="df = spark.createDataFrame([(1,), (2,), (3,)], ['x'])\ndf2 = df.filter('x > 1')\nprint(df2.count())",
      art=(G, 'filter-drop'), check='spark'),
    Q('pyspark-002', 'Nulls', 'Intermediate', 'code', 'Column x holds 1, NULL and 3. What does this print?',
      ['2', '1', '3', '0'], 1,
      'x != 1 is NULL (unknown) for the NULL row, and filter keeps only rows where the condition is true. '
      'Only 3 survives. Use <code>~F.col("x").eqNullSafe(1)</code> to keep the NULL row too.',
      code="df = spark.createDataFrame([(1,), (None,), (3,)], 'x INT')\nprint(df.filter(df.x != 1).count())",
      art=(G, 'filter-drop'), check='spark'),
    Q('pyspark-003', 'Joins', 'Intermediate', 'code', 'What does this print?',
      ['2', '1', '0', '3'], 0,
      'A left anti join keeps rows of <code>a</code> with no match in <code>b</code>: ids 1 and 3. Unlike SQL '
      '<code>NOT IN</code>, the NULL in <code>b</code> does not wipe out the result, because NULL never matches anything.',
      code="a = spark.createDataFrame([(1,), (2,), (3,)], 'id INT')\nb = spark.createDataFrame([(2,), (2,), (None,)], 'id INT')\n"
           "print(a.join(b, 'id', 'left_anti').count())",
      art=(G, 'agg-join'), check='spark'),
    Q('pyspark-004', 'Joins', 'Beginner', 'code', 'What does this print?',
      ['6', '5', '3', '2'], 0,
      'A join returns every matching pair. Key 1 appears twice on the left and three times on the right: 2 × 3 = 6 rows. '
      'Duplicate keys on both sides are the usual cause of row explosions after a join.',
      code="a = spark.createDataFrame([(1, 'a1'), (1, 'a2')], 'k INT, a STRING')\n"
           "b = spark.createDataFrame([(1, 'b1'), (1, 'b2'), (1, 'b3')], 'k INT, b STRING')\nprint(a.join(b, 'k').count())",
      art=(G, 'agg-join'), check='spark'),
    Q('pyspark-005', 'Aggregation', 'Intermediate', 'code', 'What does this print?',
      ['3 2', '4 3', '4 2', '3 3'], 0,
      '<code>count(col)</code> skips NULLs (3 values) and <code>countDistinct</code> skips them too (a and b). '
      '<code>count("*")</code> would return 4.',
      code="df = spark.createDataFrame([('a',), ('a',), (None,), ('b',)], 'c STRING')\n"
           "r = df.agg(F.count('c').alias('n'), F.countDistinct('c').alias('d')).first()\nprint(r.n, r.d)",
      art=(G, 'agg-join'), check='spark'),
    Q('pyspark-006', 'Window functions', 'Intermediate', 'code', 'What does this print?',
      ['[10, 30, 60]', '[60, 60, 60]', '[10, 20, 30]', '[30, 50, 60]'], 0,
      'With an <code>orderBy</code> and no frame, the window runs from the start of the partition to the current row, '
      'so the sum is a running total.',
      code="df = spark.createDataFrame([('x', 1, 10), ('x', 2, 20), ('x', 3, 30)], 'k STRING, t INT, v INT')\n"
           "w = Window.partitionBy('k').orderBy('t')\nprint(sorted(r.s for r in df.select(F.sum('v').over(w).alias('s')).collect()))",
      art=(G, 'sql-fn'), check='spark'),
    Q('pyspark-007', 'Window functions', 'Advanced', 'code', 'You want the latest value of v for every row. What does this print?',
      ['[10, 20, 30]', '[30, 30, 30]', '[10, 10, 10]', '[None, 10, 20]'], 0,
      'The default frame ends at the current row, so <code>last</code> returns the current row\'s own value. '
      'Add <code>.rowsBetween(Window.unboundedPreceding, Window.unboundedFollowing)</code> to get 30 everywhere.',
      code="df = spark.createDataFrame([('x', 1, 10), ('x', 2, 20), ('x', 3, 30)], 'k STRING, t INT, v INT')\n"
           "w = Window.partitionBy('k').orderBy('t')\nprint([r.l for r in df.select(F.last('v').over(w).alias('l')).orderBy('t').collect()])",
      art=(G, 'sql-fn'), check='spark'),
    Q('pyspark-008', 'Columns and expressions', 'Intermediate', 'code', 'Column b is NULL. What does this print?',
      ['None x', 'x x', 'x- x', 'xNone x-None'], 0,
      '<code>concat</code> returns NULL if any input is NULL. <code>concat_ws</code> skips NULL inputs, so it returns just "x".',
      code="df = spark.createDataFrame([('x', None)], 'a STRING, b STRING')\n"
           "r = df.select(F.concat('a', 'b').alias('c1'), F.concat_ws('-', 'a', 'b').alias('c2')).first()\nprint(r.c1, r.c2)",
      art=(G, 'columns'), check='spark'),
    Q('pyspark-009', 'Deduplication', 'Beginner', 'code', 'What does this print?',
      ['2', '3', '4', '1'], 0,
      '<code>dropDuplicates(["k"])</code> keeps one row per distinct k: a and b. Which row it keeps is not guaranteed; '
      'use a window with <code>row_number</code> when you need the latest one.',
      code="df = spark.createDataFrame([('a', 1), ('a', 2), ('b', 3), ('a', 4)], 'k STRING, v INT')\nprint(df.dropDuplicates(['k']).count())",
      art=(G, 'filter-drop'), check='spark'),
    Q('pyspark-010', 'Unions', 'Advanced', 'code', 'The two DataFrames have the same columns in a different order. What does this print?',
      ['y', '2', 'None', 'It raises an AnalysisException'], 0,
      '<code>union</code> matches columns by position, not by name, so "y" lands in the id column (Spark widens the column '
      'to string). Use <code>unionByName</code> whenever column order might differ.',
      code="a = spark.createDataFrame([(1, 'x')], 'id INT, name STRING')\nb = spark.createDataFrame([('y', 2)], 'name STRING, id INT')\n"
           "print(a.union(b).collect()[1].id)",
      art=(G, 'agg-join'), check='spark'),
    Q('pyspark-011', 'Transformations and actions', 'Beginner', 'single', 'Which of these starts a Spark job?',
      ['df.select("a")', 'df.filter("a > 1")', 'df.withColumn("b", F.lit(1))', 'df.count()'], 3,
      'select, filter and withColumn are transformations: they only add to the plan. count is an action, so it makes Spark run the plan.',
      art=(G, 'architecture')),
    Q('pyspark-012', 'Shuffles', 'Intermediate', 'multi', 'Which of these normally cause a shuffle? Select all that apply.',
      ['groupBy("k").agg(...)', 'filter(...)', 'repartition(200)', 'withColumn(...)', 'distinct()'], [0, 2, 4],
      'Wide transformations move rows between partitions: grouping, repartitioning and distinct all need rows with the same key together. '
      'filter and withColumn work row by row inside each partition.',
      art=(G, 'architecture')),
    Q('pyspark-013', 'Partitioning', 'Intermediate', 'single',
      'A DataFrame has 1,000 small partitions and you want 50 before writing. Which is cheapest?',
      ['repartition(50)', 'coalesce(50)', 'repartition(50, "id")', 'spark.conf.set("spark.sql.shuffle.partitions", 50)'], 1,
      '<code>coalesce</code> merges existing partitions without a full shuffle. <code>repartition</code> shuffles every row; use it when '
      'partitions are skewed or you need more of them. The shuffle setting only affects later shuffles.',
      art=(G, 'partitioning')),
    Q('pyspark-014', 'Performance', 'Advanced', 'scenario',
      'A join on customer_id has 200 tasks. 199 finish in a minute; one runs for 40 minutes. What is the best first fix?',
      ['Double the executor memory', 'Turn on adaptive query execution\'s skew-join handling, and salt the hot key if it is still slow',
       'Increase spark.sql.shuffle.partitions to 2,000', 'Cache both tables before the join'], 1,
      'One slow task means one partition holds far more rows: a skewed key. AQE (on by default since Spark 3.2) can split skewed partitions; '
      'salting spreads a hot key over several partitions. More memory or more partitions leave the hot key in one task.',
      art=(G, 'tuning')),
    Q('pyspark-015', 'Performance', 'Intermediate', 'scenario',
      'A 20 MB country table is joined to a 2 TB fact table, and the plan shows a SortMergeJoin. What should you do?',
      ['Broadcast the small table with F.broadcast(countries)', 'Repartition the fact table by country first',
       'Convert both tables to CSV', 'Cache the fact table'], 0,
      'Broadcasting sends the small table to every executor, so the 2 TB table is joined in place with no shuffle. '
      'Spark does this by itself below spark.sql.autoBroadcastJoinThreshold (10 MB by default), so a 20 MB table needs a hint or a higher threshold.',
      art=(G, 'tuning')),
    Q('pyspark-016', 'Caching', 'Beginner', 'tf', 'True or false: df.cache() computes the DataFrame and stores it immediately.',
      None, 1,
      'False. cache is lazy: the data is stored the first time an action computes it. A common pattern is <code>df.cache(); df.count()</code>.',
      art=(G, 'memory')),
    Q('pyspark-017', 'Memory', 'Intermediate', 'scenario',
      'A job fails with an OutOfMemoryError in the driver right after df.collect() on a 300 GB table. What is the fix?',
      ['Give executors more memory', 'Write the result to storage (or use take/limit) instead of collecting it to the driver',
       'Increase spark.sql.shuffle.partitions', 'Use persist(MEMORY_AND_DISK)'], 1,
      'collect pulls every row into the driver\'s memory. Large results belong in a table or files; collect only small, bounded results.',
      art=(G, 'memory')),
    Q('pyspark-018', 'UDFs', 'Intermediate', 'single', 'Why are built-in functions usually faster than a Python UDF?',
      ['Python UDFs run only on the driver', 'Rows must be serialised to Python worker processes, and Catalyst cannot optimise inside the UDF',
       'UDFs disable partitioning', 'UDFs always run single-threaded across the whole cluster'], 1,
      'Each row crosses from the JVM to a Python process and back, and the optimizer treats the UDF as a black box. '
      'If you need Python, a vectorised pandas UDF moves data in Arrow batches and is much faster.',
      art=(G, 'udfs')),
    Q('pyspark-019', 'Reading and writing data', 'Intermediate', 'single',
      'A table is partitioned by the column event_date. Which filter lets Spark skip partition folders?',
      ["F.to_date('event_ts') == '2026-01-01'", "F.col('event_date') == '2026-01-01'",
       "F.year('event_ts') == 2026", "F.col('event_ts').cast('string').startswith('2026-01-01')"], 1,
      'Partition pruning works on the partition column itself. Filters on other columns can still benefit from file statistics, '
      'but they cannot skip partition folders.',
      art=(G, 'partition-optimization')),
    Q('pyspark-020', 'Arrays and explode', 'Intermediate', 'code', 'What does this print?',
      ['2 4', '2 2', '4 4', '3 4'], 0,
      '<code>explode</code> drops rows whose array is empty or NULL (2 rows out). <code>explode_outer</code> keeps them with a NULL '
      'element: 2 + 1 + 1 = 4.',
      code="df = spark.createDataFrame([(1, [1, 2]), (2, []), (3, None)], 'id INT, xs ARRAY<INT>')\n"
           "print(df.select(F.explode('xs')).count(), df.select(F.explode_outer('xs')).count())",
      art=(G, 'sql-fn'), check='spark'),
    Q('pyspark-021', 'Deduplication', 'Intermediate', 'code', 'You keep the latest row per id. What does this print?',
      ["['b', 'c']", "['a', 'c']", "['a', 'b', 'c']", "['b']"], 0,
      'row_number over each id ordered by ts descending gives 1 to the newest row. id 1 keeps b (ts 2) and id 2 keeps c.',
      code="df = spark.createDataFrame([(1, 1, 'a'), (1, 2, 'b'), (2, 5, 'c')], 'id INT, ts INT, v STRING')\n"
           "w = Window.partitionBy('id').orderBy(F.desc('ts'))\n"
           "out = df.withColumn('rn', F.row_number().over(w)).filter('rn = 1')\nprint(sorted(r.v for r in out.collect()))",
      art=(G, 'sql-fn'), check='spark'),
    Q('pyspark-022', 'Columns and expressions', 'Beginner', 'code', 'What does this print?',
      ["[None, 'big']", "['small', 'big']", "['', 'big']", "[False, 'big']"], 0,
      'A <code>when</code> with no <code>otherwise</code> returns NULL for rows that match no condition.',
      code="df = spark.createDataFrame([(5,), (15,)], 'x INT')\n"
           "print([r.b for r in df.select(F.when(F.col('x') > 10, 'big').alias('b')).orderBy('x').collect()])",
      art=(G, 'columns'), check='spark'),
    Q('pyspark-023', 'Aggregation', 'Beginner', 'code', 'Column v holds 10, NULL and 20. What does this print?',
      ['15.0', '10.0', 'None', '30.0'], 0,
      'avg ignores NULLs: (10 + 20) / 2 = 15.0. If NULL should count as zero, use <code>F.coalesce("v", F.lit(0))</code> first.',
      code="df = spark.createDataFrame([(10,), (None,), (20,)], 'v INT')\nprint(df.agg(F.avg('v')).first()[0])",
      art=(G, 'agg-join'), check='spark'),
    Q('pyspark-024', 'Spark architecture', 'Beginner', 'single', 'How many tasks does Spark run for a stage?',
      ['One per executor', 'One per core in the cluster', 'One per partition of the data the stage processes', 'Always 200'], 2,
      'A task processes one partition. The number of cores decides how many tasks run at the same time, not how many there are. '
      '200 is the default number of shuffle partitions, which applies after a shuffle.',
      art=(G, 'architecture')),
    Q('pyspark-025', 'Reading and writing data', 'Beginner', 'tf',
      'True or false: reading a CSV with inferSchema=True makes Spark read the data an extra time.',
      None, 0,
      'True. Spark scans the file to guess types before the real read. In production pass an explicit schema: it is faster and stops '
      'types changing when the data does.',
      art=(G, 'io')),
    Q('pyspark-026', 'Reading and writing data', 'Intermediate', 'scenario',
      'A daily job writes 20,000 files of 50 KB each, and every query on the table is slow. What do you change first?',
      ['Write fewer, larger files: repartition or coalesce before the write, or enable optimized writes and compaction on Delta',
       'Add more executors to the reading jobs', 'Switch the output to JSON', 'Partition the table by a high-cardinality id column'], 0,
      'Thousands of tiny files mean thousands of file opens and a large metadata load. Aim for files of roughly 128 MB to 1 GB. '
      'Partitioning by a high-cardinality column makes the problem worse.',
      art=(G, 'table-maintenance')),
    Q('pyspark-027', 'Structured Streaming', 'Intermediate', 'single', 'What does a watermark do in a streaming aggregation?',
      ['It sets how often micro-batches run', 'It tells Spark how late data can arrive, so old state can be dropped and windows finalised',
       'It stops duplicates from being written', 'It sets the checkpoint location'], 1,
      'Without a watermark Spark must keep state for every window forever, in case late data arrives. '
      '<code>withWatermark("ts", "10 minutes")</code> bounds that.',
      art=(G, 'streaming')),
    Q('pyspark-028', 'Structured Streaming', 'Advanced', 'multi', 'What does a Structured Streaming checkpoint store? Select all that apply.',
      ['The source offsets of each micro-batch', 'The state of stateful operations such as aggregations',
       'A copy of the output data', 'The commit log of completed batches'], [0, 1, 3],
      'The checkpoint is how a restarted query knows where it stopped and what state it had. The output lives in the sink. '
      'Never share one checkpoint between two queries.',
      art=(G, 'streaming')),
    Q('pyspark-029', 'Structured Streaming', 'Intermediate', 'single', 'What does trigger(availableNow=True) do?',
      ['Runs one micro-batch every second', 'Processes all data available when it starts, in one or more batches, and then stops',
       'Runs continuously with millisecond latency', 'Processes only the newest file'], 1,
      'availableNow gives incremental, exactly-once processing on a schedule: start the job, it catches up, it stops. '
      'It replaced Trigger.Once, which forced everything into one batch.',
      art=(G, 'streaming')),
    Q('pyspark-030', 'Performance', 'Advanced', 'tf',
      'True or false: with adaptive query execution on, Spark can merge many small shuffle partitions into fewer ones at run time.',
      None, 0,
      'True. AQE coalesces small post-shuffle partitions using real statistics, so a fixed spark.sql.shuffle.partitions value matters less.',
      art=(G, 'tuning')),
]
