"""Group 5a: Apache Flink architecture for Kafka pipelines (brief section 5.1). Facts: SOURCES.md, Phase 4."""
from ui import *

FD = 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs'
FLINK_VERIFIED = '11 December 2026'
KAFKA = 'Streaming%20Kafka%20Kinesis%20Reference.html'

CLUSTER = svg(860, 360, 'A Flink session cluster running a Kafka job',
              'A client submits a job to the Dispatcher in the JobManager. The Dispatcher starts one JobMaster per job. '
              'The ResourceManager hands out task slots on two TaskManagers. Each TaskManager has two slots running '
              'chained source, map and window tasks that read from Kafka partitions and write to a sink.',
              box(20, 30, 140, 56, 'Client', 'flink run / SQL client') +
              arrow(162, 58, 228, 58, 'submit') +
              '<rect x="230" y="14" width="400" height="140" rx="14" fill="none" stroke="#a9471f" stroke-dasharray="6 5"/>' +
              text(430, 34, 'JobManager', 14, RUST_DARK, weight='700') +
              box(244, 46, 116, 56, 'Dispatcher', 'REST, web UI') +
              box(372, 46, 116, 56, 'JobMaster', 'one per job', '#fbe6d4', '#a9471f') +
              box(500, 46, 116, 56, 'ResourceManager', 'slots', size=12.5) +
              arrow(361, 74, 370, 74) +
              text(430, 132, 'schedules tasks, triggers checkpoints, restarts on failure', 12) +
              ''.join(
                  f'<rect x="{40 + 420 * i}" y="196" width="380" height="120" rx="14" fill="#fffdf9" stroke="#e3d3bd" stroke-width="1.5"/>' +
                  text(230 + 420 * i, 216, f'TaskManager {i + 1}', 13.5, INK, weight='700') +
                  box(56 + 420 * i, 228, 170, 70, f'Slot {2 * i + 1}', 'source → map → window', '#f6ede1', size=13) +
                  box(234 + 420 * i, 228, 170, 70, f'Slot {2 * i + 2}', 'source → map → window', '#f6ede1', size=13)
                  for i in range(2)) +
              arrow(430, 156, 230, 194, '', True) + arrow(430, 156, 650, 194, '', True) +
              text(430, 346, 'Kafka partitions are split across the source subtasks; parallelism 4 uses all 4 slots', 12.5))

BARRIERS = svg(860, 300, 'Aligned and unaligned checkpoint barriers',
               'Top: an aligned checkpoint. A window operator with two inputs waits until barrier n has arrived on both '
               'inputs, buffering records from the faster input, then snapshots its state. Bottom: an unaligned checkpoint. '
               'The barrier overtakes the buffered records, and those in-flight records are stored as part of the checkpoint.',
               text(20, 26, 'Aligned (default): wait for barrier n on every input, then snapshot', 13.5, INK, 'start', '700') +
               ''.join(box(20 + 52 * i, 44, 44, 36, l, fill=('#fbe6d4' if l == 'n' else CARD),
                           stroke=('#a9471f' if l == 'n' else BORDER), size=13) for i, l in enumerate(['e', 'd', 'n', 'c', 'b'])) +
               ''.join(box(20 + 52 * i, 92, 44, 36, l, fill=('#fbe6d4' if l == 'n' else CARD),
                           stroke=('#a9471f' if l == 'n' else BORDER), size=13) for i, l in enumerate(['z', 'y', 'x', 'w', 'n'])) +
               arrow(282, 62, 430, 80) + arrow(282, 110, 430, 92) +
               box(432, 56, 170, 56, 'Window operator', 'input 1 paused') +
               text(620, 74, 'records d, e wait in the buffer', 12, MUTED, 'start') +
               text(620, 94, 'snapshot once n arrives on input 2', 12, MUTED, 'start') +
               '<line x1="20" y1="148" x2="840" y2="148" stroke="#e3d3bd" stroke-width="1.5"/>' +
               text(20, 176, 'Unaligned: the barrier overtakes buffered records, which go into the checkpoint', 13.5, INK, 'start', '700') +
               ''.join(box(20 + 52 * i, 194, 44, 36, l, fill=('#fbe6d4' if l == 'n' else '#efe3d2' if l in 'xyz' else CARD),
                           stroke=('#a9471f' if l == 'n' else BORDER), size=13) for i, l in enumerate(['n', 'z', 'y', 'x', 'w'])) +
               arrow(282, 212, 430, 212) +
               box(432, 184, 170, 56, 'Window operator', 'snapshot at once') +
               text(620, 204, 'state + in-flight x, y, z are stored', 12, MUTED, 'start') +
               text(620, 224, 'faster under backpressure, more checkpoint I/O', 12, MUTED, 'start') +
               text(430, 284, 'Both give exactly-once state; they differ in how long a checkpoint takes under backpressure', 12.5))

GRAPH = svg(860, 250, 'From program to parallel tasks',
            'A program with a Kafka source, a map, a keyBy window and a sink becomes a dataflow. Source and map are '
            'chained into one task because they are connected one-to-one with the same parallelism. keyBy introduces '
            'a network shuffle, so the window runs as a separate task. Each task runs as several parallel subtasks.',
            box(20, 30, 150, 56, 'Kafka source') + arrow(172, 58, 198, 58) +
            box(200, 30, 120, 56, 'map') + arrow(322, 58, 348, 58, 'keyBy') +
            box(350, 30, 150, 56, 'window(1 min)') + arrow(502, 58, 528, 58) +
            box(530, 30, 130, 56, 'sink') +
            text(700, 62, 'logical dataflow', 12.5, MUTED, 'start') +
            '<rect x="14" y="112" width="312" height="118" rx="14" fill="none" stroke="#a9471f" stroke-dasharray="6 5"/>' +
            text(170, 132, 'task 1: chained source → map', 12.5, RUST_DARK, weight='700') +
            ''.join(box(26 + 100 * i, 144, 90, 40, f'subtask {i + 1}', size=12) for i in range(3)) +
            text(170, 214, 'one thread per subtask, no serialisation inside the chain', 11.5) +
            ''.join(arrow(116 + 100 * i, 186, 380 + 90 * j, 160, '', True) for i in range(0, 3, 2) for j in range(2)) +
            ''.join(box(350 + 90 * j, 144, 80, 40, f'window {j + 1}', size=12) for j in range(3)) +
            text(470, 214, 'shuffled by key', 11.5) +
            ''.join(box(640 + 0 * j, 144 + 0, 120, 40, 'sink subtasks', size=12) for j in range(1)) +
            arrow(612, 164, 638, 164) +
            text(700, 214, 'parallelism 3', 11.5))

COMPONENTS = [
 ['JobManager', 'Coordinates a cluster: schedules tasks, triggers checkpoints and reacts to failures. Made of the three parts below.'],
 ['Dispatcher', 'Provides the REST interface for submitting applications and runs the web UI; starts a new JobMaster for each submitted job.'],
 ['JobMaster', 'Manages the execution of a single JobGraph: deploys its tasks, collects checkpoint acknowledgements, restarts tasks after failures.'],
 ['ResourceManager', 'Allocates and provisions resources and manages task slots, the unit of resource scheduling. On Kubernetes or YARN it can start new TaskManagers.'],
 ['TaskManager', 'A worker process. Executes tasks, buffers and exchanges data streams between them, and holds local state.'],
 ['Task slot', 'A fixed share of a TaskManager\'s managed memory. Slots are not CPU-isolated; tasks in different slots of one TaskManager share the JVM.'],
 ['Parallelism', 'Number of parallel subtasks of an operator. A Kafka source with parallelism higher than the partition count leaves subtasks idle.'],
 ['Operator chaining', 'Operators connected one-to-one with the same parallelism are fused into one task: one thread, no serialisation between them.'],
 ['JobGraph and execution graph', 'The client turns the program into a JobGraph of chained tasks; the JobMaster expands it into a parallel execution graph with one vertex per subtask.'],
]

APIS = [
 ['DataStream API', 'Java, Python', 'Full control: per-record functions, keyed state, timers, side outputs, custom sources and sinks.', 'Stateful event processing, fraud rules, custom logic'],
 ['Table API', 'Java, Python', 'Relational operations as method calls on tables, compiled by the same planner as SQL.', 'Programs that mix relational steps with code'],
 ['Flink SQL', 'SQL client, Java, Python', 'Standard SQL over dynamic tables: windows, joins, aggregations, CDC, MATCH_RECOGNIZE.', 'Most ETL, aggregation and enrichment; the default choice'],
]

STATE = [
 ['Keyed state', 'Scoped to the current key after <code>keyBy</code> (ValueState, ListState, MapState, ReducingState, AggregatingState). Redistributed by key group on rescale.', 'Per-account balance, last-seen transaction id'],
 ['Operator state', 'Scoped to one parallel operator instance, not to a key. Used mainly by connectors, for example the Kafka source keeps its partition offsets here.', 'Source offsets, buffered sink records'],
 ['Broadcast state', 'The same state on every parallel instance, filled from a broadcast stream.', 'Rules or reference data pushed to all subtasks'],
 ['State TTL', 'A <code>StateTtlConfig</code> on a state descriptor expires entries. Update on create-and-write (default) or also on read; expired values are never returned by default. TTL is based on processing time only.', 'Dedup keys kept for 24 hours'],
]

BACKENDS = [
 ['<code>hashmap</code> (HashMapStateBackend)', 'Objects on the JVM heap', 'Limited by cluster memory', 'Full snapshots only', 'Small to medium state, lowest latency'],
 ['<code>rocksdb</code> (EmbeddedRocksDBStateBackend)', 'RocksDB on the TaskManager\'s local disk', 'Limited by disk', 'The only backend with incremental checkpoints', 'Large state, long windows, many keys'],
]

CP_VS_SP = [
 ['Purpose', 'Automatic recovery from unexpected failures', 'Planned operations: upgrades, rescaling, migrations, A/B tests'],
 ['Owner', 'Created, owned and released by Flink', 'Created, owned and deleted by the user; Flink never deletes them'],
 ['Format', 'State-backend specific (native)', 'Canonical by default (portable across backends); native format optional'],
 ['After the job stops', 'Deleted when the user cancels the job, unless retention is configured', 'Kept'],
 ['Change state backend', 'No', 'Yes, with a canonical savepoint'],
 ['Rescale', 'Yes', 'Yes'],
 ['Upgrade the job or Flink minor version', 'Aligned checkpoints yes; unaligned no', 'Yes'],
]

CONFIG = '''# conf/config.yaml (Flink 1.19+; the legacy flink-conf.yaml is deprecated and is not read by Flink 2.0)
execution.checkpointing.interval: 30 s          # checkpointing is off until this is set
execution.checkpointing.mode: EXACTLY_ONCE      # default; AT_LEAST_ONCE skips barrier alignment
execution.checkpointing.dir: s3://flink-state/checkpoints/payments
execution.checkpointing.unaligned.enabled: true # only with EXACTLY_ONCE and max-concurrent-checkpoints 1
execution.checkpointing.incremental: true       # used by the rocksdb backend
state.backend.type: rocksdb                     # default is hashmap
restart-strategy.type: exponential-delay        # the default once checkpointing is enabled
taskmanager.network.memory.buffer-debloat.enabled: true
'''


def architecture_section():
    blocks = [
     p('Flink is a distributed engine for stateful computations over unbounded and bounded streams. Spark Structured '
       'Streaming processes a stream as a series of small batches; Flink runs long-lived operators that process each '
       'record as it arrives and keep state next to the computation. This section covers the parts of the architecture '
       'that decide latency, correctness and recovery for a Kafka pipeline; sections 1 to 3 above give the short '
       'introduction.'),
     h3('The cluster'),
     figure(CLUSTER, 'A session cluster: one JobManager coordinates, TaskManagers do the work in task slots. In '
                     'application mode each job gets its own JobManager; on Kubernetes the ResourceManager can add '
                     'TaskManagers.'),
     table(['Component', 'What it does'], [[f'<strong>{a}</strong>', b] for a, b in COMPONENTS]),
     h3('From program to tasks'),
     figure(GRAPH, 'Chaining removes hand-offs between operators; a keyBy forces a network shuffle and starts a new '
                   'task. Each task runs as parallel subtasks spread over the slots.'),
     p('Two rules of thumb follow. Size slots so that one slot can run one full pipeline (by default every task of a '
       'job can share a slot), and do not set the source parallelism above the topic\'s partition count. Use '
       '<code>disable_chaining()</code> or <code>start_new_chain()</code> only to isolate a heavy operator.'),
     h3('Three APIs, one runtime'),
     table(['API', 'Languages', 'Model', 'Use it for'], APIS),
     h3('Time and watermarks'),
     ul(['<strong>Event time</strong> is the timestamp inside the record (for Kafka, usually a field such as '
         '<code>txn_ts</code> or the record timestamp). Results are deterministic and replays give the same answer.',
         '<strong>Processing time</strong> is the clock of the machine running the operator. Lowest latency, but '
         'results depend on when records happen to arrive.',
         '<strong>Watermarks</strong> are markers in the stream that say "no more records older than <em>t</em> are '
         'expected". A window ending at <em>t</em> fires when the watermark passes <em>t</em>. The usual strategy is '
         'bounded out-of-orderness: watermark = highest timestamp seen minus a fixed delay.',
         'With several Kafka partitions, each source subtask tracks a watermark per partition and emits the minimum. '
         'An idle partition holds back the watermark for everyone unless the strategy declares idleness '
         '(<code>with_idleness</code>).']),
     p(f'The <a href="{KAFKA}#watermarks">watermarks section</a> of the Apache Kafka reference compares Flink and Spark '
       'watermarks side by side.'),
     h3('State'),
     table(['Kind', 'Scope', 'Example'], STATE),
     h3('State backends'),
     table(['Backend', 'Where working state lives', 'State size', 'Checkpoints', 'Choose for'], BACKENDS),
     h3('Checkpoints, barriers and exactly-once state'),
     p('The JobManager periodically injects <strong>checkpoint barriers</strong> into the sources. A barrier flows with '
       'the records; when an operator has received barrier <em>n</em> on its inputs it snapshots its state, and the '
       'Kafka source snapshots the offsets it has read up to that barrier. When every operator has acknowledged, '
       'checkpoint <em>n</em> is complete. After a failure Flink restores every operator from the last complete '
       'checkpoint and the source rewinds to the stored offsets, so each record affects the state exactly once.'),
     figure(BARRIERS, 'Aligned checkpoints are the default. Unaligned checkpoints store in-flight records so a '
                      'barrier does not have to wait behind a full buffer.'),
     ul(['<strong>Exactly-once state is not exactly-once output.</strong> The sink must also cooperate: a transactional '
         'Kafka sink, an idempotent upsert, or a file sink that publishes files only on checkpoint. Section '
         '<a href="#flink-sinks">Flink sinks</a> lists the guarantee of each connector.',
         '<strong>AT_LEAST_ONCE</strong> checkpoint mode skips barrier alignment: lower latency, but records may be '
         'counted twice in state after a recovery.',
         '<strong>Unaligned checkpoints</strong> let barriers overtake buffered data and store that data in the '
         'checkpoint. They help when backpressure makes aligned checkpoints slow, at the cost of more checkpoint I/O. '
         'Limits: no concurrent unaligned checkpoints, and they cannot be used for a job upgrade or a Flink version '
         'upgrade (take a savepoint instead).',
         '<strong>Buffer debloating</strong> (<code>taskmanager.network.memory.buffer-debloat.enabled</code>) shrinks '
         'in-flight buffers automatically, so aligned checkpoints finish faster and unaligned ones are smaller.']),
     h3('Checkpoints and savepoints'),
     table(['', 'Checkpoint', 'Savepoint'], CP_VS_SP),
     h3('Backpressure and failure recovery'),
     p('When a sink or operator is slower than its input, its input buffers fill, upstream operators block on the '
       'network, and eventually the Kafka source reads more slowly. Nothing is dropped, and Kafka simply holds the '
       'unread records; consumer lag grows instead. The web UI shows, for every subtask, how much of each second it is '
       'busy, backpressured or idle. Backpressure travels upstream, so the bottleneck is usually the first task '
       'downstream of the backpressured ones that is busy rather than backpressured.'),
     p('On a task failure the restart strategy decides what happens. With checkpointing enabled the default is '
       '<code>exponential-delay</code>; <code>fixed-delay</code> and <code>failure-rate</code> are the alternatives, and '
       '<code>none</code> fails the job at once. The job restarts from the last completed checkpoint.'),
     h3('Configuration that matters for a Kafka job'),
     code(CONFIG, 'static', 'yaml', 'config.yaml'),
     note('From Flink 1.19 the configuration file is <code>config.yaml</code>. If a legacy <code>flink-conf.yaml</code> '
          'is present, Flink still prefers it; Flink 2.0 no longer reads it.'),
     refs([('Flink architecture', FD + '/concepts/flink-architecture/'),
           ('Checkpoints vs savepoints', FD + '/ops/state/checkpoints_vs_savepoints/'),
           ('Checkpointing under backpressure', FD + '/ops/state/checkpointing_under_backpressure/'),
           ('State backends', FD + '/ops/state/state_backends/'),
           ('Working with state (TTL)', FD + '/dev/datastream/fault-tolerance/state/'),
           ('Configuration reference', FD + '/deployment/config/')], FLINK_VERIFIED),
    ]
    return ('flink-architecture', 'Apache Flink Architecture for Kafka Pipelines', blocks)
