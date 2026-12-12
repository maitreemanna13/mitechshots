"""Production scenarios 13-20: Spark Structured Streaming, Delta MERGE and MongoDB."""
from scenario import *


def spark_perf_section():
    b = [scenario(13, 'spark-batch-slow', 'Micro-batches take longer than the trigger interval', 'Spark',
        context='A telecom operator aggregates call records every 30 seconds. Since a price change, the network dashboard is ten minutes behind.',
        symptoms=['A warning in the driver log on every batch.', 'Each batch is larger than the one before.', 'Executors are mostly idle at the end of a batch.'],
        logs='''WARN ProcessingTimeExecutor: Current batch is falling behind. The trigger interval is 30000 milliseconds, but spent 47211 milliseconds
"numInputRows": 4120442, "inputRowsPerSecond": 91004, "processedRowsPerSecond": 87275,
"durationMs": {"addBatch": 44870, "getBatch": 11, "queryPlanning": 310, "walCommit": 640, "commitOffsets": 702, "triggerExecution": 47211}
stage 3: 200 tasks, median 0.4 s, max 31 s''',
        causes=['Input has grown past the capacity.', 'One skewed task.', 'A slow sink, or a MERGE into a table with many small files.', 'Too many shuffle partitions for small batches, or too few for large ones.'],
        steps=['In <code>durationMs</code>, find the large part: <code>addBatch</code>, so it is the work and not the commits.', 'In the Spark UI, compare the median and the maximum task: 0.4 s and 31 s.', 'Look at the key of the slow task.', 'Compare processed rows with input rows per second.'],
        root='The new price plan put millions of calls under one plan id. The aggregation by plan created one task with most of the data.',
        now='Set <code>maxOffsetsPerTrigger</code>, so batches stay predictable, and add executors until it has caught up.',
        fix='Aggregate in two steps: by (plan, salt), then by plan. Spark does partial aggregation before the shuffle, so also check that no UDF or <code>collect_list</code> prevents it.',
        conf='maxOffsetsPerTrigger=2500000\nspark.sql.shuffle.partitions=96        # fixed for the life of the checkpoint',
        change='''from pyspark.sql import functions as F


def plan_totals(calls, salts=16):
    """Two-step aggregation: the busy plan is divided over `salts` tasks first. For use inside foreachBatch."""
    part = (calls.withColumn('salt', F.pmod(F.xxhash64('call_id'), F.lit(salts)))
            .groupBy('plan_id', 'salt').agg(F.count('*').alias('n'), F.sum('seconds').alias('s')))
    return part.groupBy('plan_id').agg(F.sum('n').alias('calls'), F.sum('s').alias('seconds'))''',
        prevent=['Keep the normal batch under half of the trigger interval.', 'Test with the key distribution of a real day.'],
        monitor=['<code>triggerExecution</code> divided by the trigger interval.', 'Processed against input rows per second.', 'Longest task divided by the median task.'],
        why='A late batch makes the next one larger, so a small deficit grows until something breaks. The rate limit stops that spiral and makes the system honest: the backlog stays in Kafka, where it is visible and safe.',
        answer='I read durationMs to see which phase is slow, then the Spark UI for skew. I limit the batch size so it cannot spiral. Then I fix the cause: skew with a two-step aggregation, a slow sink, or plain lack of cores. I do not increase the trigger interval first, because it only hides the trend.')]
    b.append(scenario(15, 'spark-state-growth', 'The state store grows every day', 'Spark',
        context='An online shop removes duplicate click events. After three weeks the job needs twice the memory, then fails at night.',
        symptoms=['State rows only go up.', 'Batch duration grows slowly.', 'Executors are lost with out-of-memory errors.'],
        logs='''"stateOperators": [{"operatorName": "dedupe", "numRowsTotal": 1904220117, "numRowsRemoved": 0,
  "memoryUsedBytes": 301992345600, "numRowsDroppedByWatermark": 0}]
"eventTime": {}                     <- no watermark in the progress report''',
        causes=['No watermark, so state can never be removed.', 'The event-time column is not part of the deduplication keys.', 'A watermark that does not move, because of one idle partition or an event from the future.', 'A very long watermark.'],
        steps=['Look at <code>eventTime</code> in the progress: empty.', 'Read the query: <code>dropDuplicates(["event_id"])</code> without a watermark.', 'Calculate the steady state: events per second &times; seconds &times; bytes.'],
        root='Without a watermark, Spark must remember every event id for ever. The query was correct and unlimited.',
        now='Move to the RocksDB state store with more disk, to win some days. This needs a new checkpoint.',
        fix='Use <code>dropDuplicatesWithinWatermark</code> (Spark 3.5 and later) with a watermark as long as duplicates can be apart. State is then bounded. A changed operator cannot use the old checkpoint, so start a new one and remove overlapping duplicates with a keyed MERGE in the sink.',
        conf='spark.sql.streaming.stateStore.providerClass=org.apache.spark.sql.execution.streaming.state.RocksDBStateStoreProvider\nspark.sql.streaming.stateStore.rocksdb.changelogCheckpointing.enabled=true',
        change='''def unique_clicks(clicks):
    """Remember ids for at least 30 minutes of event time, then forget them."""
    return (clicks.withWatermark('event_time', '30 minutes')
            .dropDuplicatesWithinWatermark(['event_id']))''',
        prevent=['Review rule: every stateful operator needs a watermark or a TTL.', 'Reject events with a time in the future, because they push the watermark.'],
        monitor=['<code>numRowsTotal</code>: flat after warm-up is healthy.', '<code>numRowsRemoved</code> above 0.', 'Distance between the watermark and the current time.'],
        why='State is a promise to remember. Ask the business for how long, then calculate the size before you deploy. A limit for deduplication also means that a later duplicate passes, so the sink must be able to handle it.',
        answer='I check the state operator metrics. If rows are never removed, there is no effective watermark. I add one, or use dropDuplicatesWithinWatermark, and calculate the expected size: rate times duration times bytes. RocksDB moves state off the heap, but it does not fix unlimited growth. The change needs a new checkpoint, so the sink must be idempotent.'))
    b.append(scenario(16, 'spark-small-files', 'A streaming job creates thousands of small files', 'Spark',
        context='A news site streams page views to Delta every 10 seconds. Analysts complain that a query over one day takes four minutes.',
        symptoms=['Millions of files of a few kilobytes.', 'Queries spend most of their time listing files and opening them.', 'MERGE in the same table becomes slower each week.'],
        logs='''DESCRIBE DETAIL page_views_1201      <- a copy with one day of data
numFiles 2,764,800   sizeInBytes 61,203,283,968   (average 22 KB)
partitionColumns [event_date, country, page_type]
8,640 batches/day x 32 tasks x ~10 partition folders''',
        causes=['A short trigger, so little data per batch.', 'Too many partition columns.', 'Many tasks, each writing its own file per folder.', 'No compaction.'],
        steps=['Divide the size by the number of files.', 'Multiply batches &times; tasks &times; folders to see where the files come from.', 'Ask how fresh the data really needs to be.'],
        root='Three partition columns and a 10-second trigger. Each batch had about 7 MB and divided it into hundreds of files.',
        now='Run OPTIMIZE on the last days, then VACUUM with at least the default 7 days of retention.',
        fix='Analysts accept five minutes, so use a longer trigger. Partition by date only, and use clustering for the other columns. Let optimized writes or a <code>repartition</code> join small tasks, and compact on a schedule.',
        conf='delta.autoOptimize.optimizeWrite=true\ndelta.autoOptimize.autoCompact=true\ndelta.targetFileSize=134217728',
        change='''def write(batch, batch_id, path):
    """One file per date folder for a batch of this size. txnVersion keeps a retry from adding the rows again."""
    (batch.repartition(1, 'event_date').write.format('delta').mode('append')
     .option('txnAppId', 'page-views-v2').option('txnVersion', batch_id).save(path))


def start(views, path, checkpoint):
    return (views.writeStream.foreachBatch(lambda b, i: write(b, i, path))
            .option('checkpointLocation', checkpoint).trigger(processingTime='5 minutes').start())''',
        prevent=['Design rule: at least 128 MB per partition folder per day, better 1 GB.', 'Ask for the freshness requirement before choosing a trigger.'],
        monitor=['Average file size per table and day.', 'Files added per batch.', 'Last successful OPTIMIZE.'],
        why='Streaming writers want small, frequent commits, and readers want large files. Something must convert one into the other: a longer trigger, a compaction job or a table feature. Choose it deliberately, because object stores charge for requests and not only for bytes.',
        answer='Files per day are batches times tasks times partition folders. I reduce each factor: a trigger that matches the real freshness need, fewer output tasks, and only a date partition. Then I schedule OPTIMIZE, or use auto compaction, and VACUUM. The first question is whether anyone needs ten-second data.'))
    b.append(scenario(20, 'mongodb-bottleneck', 'MongoDB becomes the bottleneck of the stream', 'Spark and MongoDB',
        context='A food-delivery app updates order status in MongoDB for the customer\'s screen. At dinner time the status is eight minutes late, and the app itself becomes slow.',
        symptoms=['Batch time is almost all MongoDB writes.', 'Database CPU is at 95%, and normal app queries are slow.', 'More executors make it worse.'],
        logs='''"msg":"Slow query" ns: app.orders  update  planSummary: COLLSCAN  docsExamined: 8120443  nModified: 1  durationMillis: 2210
connections: 1,980 of 2,000     Spark: 400 tasks x 5 connections
addBatch 412,000 ms of 415,000 ms''',
        causes=['No index on the field used to find the document.', 'One update per event in place of one per document.', 'Too many parallel writers.', 'A shard key that sends all new orders to one shard.', 'A strict write concern across Regions.'],
        steps=['Read the slow query log: <code>COLLSCAN</code> means no index.', 'Count updates per order in one batch: about 6.', 'Compare the number of connections with the limit.'],
        root='The job matched on <code>order_number</code>, which had no index, and sent every intermediate status. 400 tasks then competed for the same database.',
        now='Create the index. Limit the writer to 16 tasks. The app recovers within minutes, and Kafka keeps the backlog.',
        fix='Keep only the last status per order in each batch, write in unordered bulks by <code>_id</code>, and limit the parallel writers to what the database can take beside the app\'s own load.',
        conf='# MongoDB Spark Connector\nmaxBatchSize=512\nordered=false\nidFieldList=_id\noperationType=replace',
        change='''from pyspark.sql import functions as F


def last_status(batch):
    """About 6 events per order become 1 write. `version` must increase with each status change."""
    return (batch.groupBy('order_id').agg(F.max_by(F.struct('status', 'updated_at', 'version'), 'version').alias('s'))
            .select(F.col('order_id').alias('_id'), 's.*'))


def write(batch, batch_id, writers=16):
    (last_status(batch).coalesce(writers).write.format('mongodb').mode('append')
     .option('database', 'app').option('collection', 'orders')
     .option('operationType', 'replace').option('idFieldList', '_id').save())''',
        prevent=['Explain every query pattern of a new writer before release.', 'Agree a write budget with the owner of the database.'],
        monitor=['Documents per second and latency per bulk.', 'Connections used, replication lag, cache pressure.', 'Batch share of the MongoDB write.'],
        why='Spark can always produce more load than an operational database accepts. Parallelism is therefore a limit that protects the sink. Reduce the writes first, make each one cheap with an index, and only then add capacity.',
        answer='I look at the database before I scale Spark. First the plan: an update without an index scans the collection. Then the volume: I reduce the batch to the last state per key. Then the concurrency: I limit writers. If the app shares the database, I protect it with that limit and let the backlog wait in Kafka.'))
    b.append(refs([('Structured Streaming: monitoring', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
                   ('Delta Lake: optimizations', 'https://docs.delta.io/latest/optimizations-oss.html'),
                   ('MongoDB Spark Connector: write configuration', 'https://www.mongodb.com/docs/spark-connector/current/batch-mode/batch-write-config/')], V))
    return ('spark-performance', 'Spark Scenarios: Speed, State and Sinks', b)


def spark_correct_section():
    b = [scenario(14, 'spark-checkpoint-lost', 'The Spark checkpoint is missing or corrupted', 'Spark',
        context='A cleaning job with a wrong prefix deletes part of a bucket. A bank\'s transaction stream does not start the next morning.',
        symptoms=['The query fails immediately at every start.', 'Data in the tables is fine.', 'Someone suggests "just delete the checkpoint".'],
        logs='''java.lang.IllegalStateException: Error reading delta file s3://bank-stream/chk/txn/state/0/3/811.delta of HDFSStateStoreProvider ...
  s3://bank-stream/chk/txn/state/0/3/811.delta does not exist
offsets/ 0..812 present    commits/ 0..811 present    state/ partly missing''',
        causes=['A lifecycle rule or a script deleted files.', 'Two queries use the same checkpoint location.', 'The storage is unavailable or access was removed.', 'The query changed in a way that the old state does not support.'],
        steps=['Is the storage reachable, or are files really missing? Do not delete anything.', 'Check for versions of the deleted objects: bucket versioning may bring them back.', 'List what remains: offsets, commits or state.', 'Find the last position in the output table.'],
        root='The cleaning job was meant for a temporary folder, but its prefix also matched the checkpoint. It deleted state files that the next batch must load.',
        now='Restore the deleted object versions. If that is impossible, start a new checkpoint from offsets that you know from the data, as shown below.',
        fix='Protect the checkpoint prefix: versioning, no lifecycle rule, delete permission for one role only. Store topic, partition and offset in Bronze, so the position can always be calculated.',
        conf='Exclude the checkpoint prefix from all lifecycle rules, and turn on bucket versioning with a 30-day limit for old versions.',
        change='''import json


def starting_offsets(rows):
    """rows: (topic, partition, highest offset in Bronze). Kafka expects the next offset to read."""
    start = {}
    for topic, partition, top in rows:
        start.setdefault(topic, {})[str(partition)] = top + 1
    return json.dumps(start, sort_keys=True)


# rows = spark.sql("SELECT topic, partition, max(offset) FROM bronze GROUP BY topic, partition").collect()
assert starting_offsets([('bank.txn.v1', 0, 88), ('bank.txn.v1', 1, 41)]) == '{"bank.txn.v1": {"0": 89, "1": 42}}\'''',
        prevent=['One checkpoint per query, named with a version.', 'Practise the loss of a checkpoint once a year.', 'Make every sink idempotent, so starting a little too early is safe.'],
        monitor=['A synthetic check that the checkpoint folder changes.', 'Audit events for deletes under the prefix.', 'Query restarts.'],
        why='The checkpoint is the only place where Spark stores its position; committed Kafka offsets are not used. So it is production data. New state starts empty: windows and duplicates around the restart need a decision. If completeness matters most, start earlier than the last offset and let the MERGE remove repeats. A partition that is missing from the JSON is an error, so include new ones.',
        answer='I first find out whether it is gone or only unreachable, and I try object versions. If it is lost, I create a new checkpoint and start from offsets stored in the output, a little earlier than needed, because the sinks are idempotent. Aggregation state must be rebuilt, so I start before the oldest open window. Deleting the checkpoint and starting from latest would lose data silently.')]
    b.append(scenario(17, 'partial-multi-sink', 'The job fails after writing to one of several sinks', 'Spark',
        context='One Spark job writes orders to Delta, then to a search index. The index cluster restarts, and the next day Delta has duplicate orders.',
        symptoms=['Duplicates in Delta, always from complete batches.', 'The search index has no duplicates.', 'The same batch id appears several times in the log.'],
        logs='''batch 4471  delta append ok (18,204 rows)
batch 4471  ERROR opensearch: Connection refused  -> query terminated
batch 4471  delta append ok (18,204 rows)          <- after the restart
batch 4471  opensearch ok''',
        causes=['<code>foreachBatch</code> repeats the whole batch after a failure.', 'The first write was a plain append.', 'Both sinks share one checkpoint.'],
        steps=['Group the duplicates by batch id.', 'Check which sink ran first.', 'Check whether the append has an idempotency option.'],
        root='The batch is committed only when all the writes have finished. The repeated batch appended the same rows to Delta again.',
        now='Delete the extra rows by batch id, or by duplicate order id, inside one Delta transaction.',
        fix='Add <code>txnAppId</code> and <code>txnVersion</code> to the Delta write, so a repeated batch is ignored. Better: give the search index its own query, so that its outage cannot stop the lake.',
        conf='One checkpoint and one query per destination.',
        change='''def to_delta(batch, batch_id, path):
    (batch.write.format('delta').mode('append')
     .option('txnAppId', 'orders-delta-v1')               # never reuse it with a new checkpoint
     .option('txnVersion', batch_id).save(path))


def to_search(batch, batch_id):
    (batch.write.format('opensearch').mode('append')
     .option('opensearch.mapping.id', 'order_id').save('orders'))       # same id: replace, not add


def start(df, path, chk):
    for name, write in (('delta', lambda b, i: to_delta(b, i, path)), ('search', to_search)):
        df.writeStream.queryName(name).foreachBatch(write).option('checkpointLocation', f'{chk}/{name}').start()''',
        prevent=['Test: fail the second sink on purpose, and compare row counts.', 'Review rule: no plain append inside <code>foreachBatch</code>.'],
        monitor=['Batch ids that run more than once.', 'Row count per sink for each hour.'],
        why='There is no transaction across two systems. Choose between one query with idempotent sinks, which is simple and shares failures, and one query per sink, which is isolated and costs more. A common trap: after creating a new checkpoint, batch ids start at 0 again, and an old <code>txnAppId</code> makes Delta ignore new data.',
        answer='foreachBatch is at-least-once: after a failure the complete batch runs again. So each write must be idempotent: txnAppId and txnVersion for Delta, the document id for the index. If the sinks have different availability, I separate them into independent queries. When I reset a checkpoint, I also change the txnAppId.'))
    b.append(scenario(18, 'merge-multiple-match', 'Delta MERGE fails because a key has several CDC changes', 'Spark and Delta',
        context='A retailer applies inventory changes to a Delta table. On a busy Friday the job stops.',
        symptoms=['MERGE fails, and the restart fails on the same batch.', 'It works on quiet days.', 'Smaller batches sometimes succeed.'],
        logs='''DeltaUnsupportedOperationException: [DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE] Cannot perform Merge as multiple
source rows matched and attempted to modify the same target row in the Delta table in possibly conflicting ways.
batch 901: 40,112 rows, 31,870 distinct sku
sku=K-11 lsn=5001 qty=9 | sku=K-11 lsn=5009 qty=8 | sku=K-11 lsn=5044 qty=7''',
        causes=['Several changes of one row in the same batch.', 'The MERGE condition does not contain the full key.', 'The source system sends duplicates.'],
        steps=['Compare rows with distinct keys in the batch.', 'Show one key with all its changes: they have different LSNs, so they are real changes.', 'Check whether the condition uses the complete primary key.'],
        root='The batch had three changes for one product. MERGE cannot know which one should win, so it stops.',
        now='Deploy the reduction below. The checkpoint still points to the failed batch, so nothing is lost.',
        fix='Keep one row per key, the one with the highest LSN, before the MERGE. Compare LSNs in the MERGE as well. For history tables, keep all changes and create one version for each.',
        conf='Lowering <code>maxOffsetsPerTrigger</code> only makes the error less frequent. Do not use it as the fix.',
        change='''from pyspark.sql import Window, functions as F


def latest_change(batch):
    """One row per sku. The LSN is the order of the source database; arrival time is not."""
    w = Window.partitionBy('sku').orderBy(F.col('lsn').desc(), F.col('kafka_offset').desc())
    return batch.withColumn('rn', F.row_number().over(w)).filter('rn = 1').drop('rn')


def upsert(target, batch, batch_id):
    (target.alias('t').merge(latest_change(batch).alias('s'), 't.sku = s.sku')
     .whenMatchedUpdateAll(condition='s.lsn > t.lsn')
     .whenNotMatchedInsertAll().execute())''',
        prevent=['A unit test with three changes of one key in one batch.', 'Never use <code>dropDuplicates(["sku"])</code> here: it keeps an arbitrary row.'],
        monitor=['Rows against distinct keys per batch.', 'MERGE metrics: updated and inserted rows.'],
        why='The error is helpful: some engines pick a row silently. The rule is the same for every upsert sink. Reduce to one row per key with an order that the source defines, then protect the target with the same order.',
        answer='A batch can hold several changes of the same key, and MERGE refuses an ambiguous update. I reduce the batch with row_number over the key, ordered by LSN descending, and keep row 1. I also add "source LSN greater than target LSN" to the update condition. dropDuplicates would keep a random change, so I do not use it.'))
    b.append(scenario(19, 'late-transactions', 'Transactions arrive after the watermark', 'Spark',
        context='A bus company calculates revenue per hour. Ticket machines in the mountains go online once a day, and their sales are missing from the report.',
        symptoms=['Stream totals are 2 to 4% below the accounting system.', 'The difference is always in the same regions.', 'No errors at all.'],
        logs='''"stateOperators": [{"operatorName": "stateStoreSave", "numRowsTotal": 5120, "numRowsDroppedByWatermark": 1833}]
"eventTime": {"max": "2026-12-01T14:59:58Z", "watermark": "2026-12-01T14:29:58Z"}
machine BM-31: event_time 2026-12-01T06:12:00Z, kafka timestamp 2026-12-01T15:00:04Z   (late by 8 h 48 min)''',
        causes=['The watermark is shorter than the real delay.', 'Devices with no connection for hours.', 'Wrong clocks or time zones.', 'One fast source pushes the watermark for all the others.'],
        steps=['Read <code>numRowsDroppedByWatermark</code>.', 'Measure the delay: broker time minus event time, by region, at the 50th, 99th and 100th percentile.', 'Ask finance when a total must be final.'],
        root='The watermark of 30 minutes was chosen for city machines. Mountain machines are up to 20 hours late, and Spark drops rows behind the watermark without an error.',
        now='Calculate the affected hours again from the raw table, and send the corrected totals.',
        fix='Keep the 30-minute watermark for the live view. Save all rows in Silver first, and recompute every hour that received late rows, as a second, correct result. Show both as "preliminary" and "final".',
        conf='The watermark stays at 30 minutes. A watermark of 24 hours would keep 24 hours of state and, in append mode, delay every result by a day.',
        change='''from pyspark.sql import functions as F


def recompute_touched_hours(spark, batch, silver_path):
    """Read the affected hours again from Silver, so a late sale corrects its own hour."""
    touched = batch.select(F.date_trunc('hour', 'event_time').alias('hour')).distinct()
    sales = spark.read.format('delta').load(silver_path).withColumn('hour', F.date_trunc('hour', 'event_time'))
    return (sales.join(F.broadcast(touched), 'hour')
            .groupBy('hour', 'region').agg(F.sum('amount').alias('revenue'), F.count('*').alias('tickets')))''',
        prevent=['Measure real delays before choosing a watermark.', 'Agree with the business: when is a number final?'],
        monitor=['Rows dropped by the watermark: alert above 0 if money is involved.', 'The 99th percentile of delay, per source.', 'Daily difference from the accounting system.'],
        why='A watermark is a trade between how long you wait and what you miss. No single value fits a live screen and an audit. Two outputs, a fast one and a correct one, are easier to defend than one compromise.',
        answer='Spark drops rows behind the watermark, and only a metric shows it. I measure the real lateness. If the tail is long, I do not extend the watermark to hours, because state and delay grow with it. I store all rows, keep the fast aggregate for screens, and recompute the affected windows from storage for the final number.'))
    b.append(refs([('Structured Streaming: watermarks and late data', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
                   ('Delta Lake: idempotent table writes', 'https://docs.delta.io/latest/delta-streaming.html'), ('Delta Lake: MERGE', 'https://docs.delta.io/latest/delta-update.html')], V))
    return ('spark-correctness', 'Spark Scenarios: Recovery and Correct Results', b)


SECTIONS = [spark_perf_section, spark_correct_section]
