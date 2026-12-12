"""Chapter: Kafka Connect and Schema Registry (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Kafka Connect documentation, the Apache Avro specification and schema registry
documentation; explanations, code, examples and diagrams are original. Lab code: tools/course_code/kafka_connect,
run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'kafka-connect-schema-registry',
    'title': 'Kafka Connect and Schema Registry',
    'description': 'Move data in and out of Kafka with Connect, transforms and dead letter queues, and evolve schemas '
                   'safely with registry compatibility modes.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Kafka Connect 3.x and 4.x; Avro schema resolution as in the Avro 1.11 specification; schema '
                'registry compatibility modes as implemented by Confluent Schema Registry and Apicurio Registry. Lab '
                'tested with Python 3.10; it does not need Kafka.',
    'lab_minutes': 45,
    'prerequisites': [
        'Kafka architecture and internals, and consumer groups and delivery semantics.',
        'Basic JSON and the idea of a schema.',
    ],
    'objectives': [
        'Describe Connect workers, connectors, tasks, converters and single message transforms.',
        'Configure error tolerance and a dead letter queue, and know which errors they cover.',
        'Decide whether a schema change is BACKWARD, FORWARD or FULL compatible, and why transitive modes matter.',
        'Explain the registry wire format and what happens when a producer bypasses it.',
        'Plan the upgrade order of producers and consumers for each compatibility mode.',
    ],
    'why': '<p>Most streaming platforms move data with Kafka Connect rather than hand-written consumers, and most '
           'production breakages in them are schema changes: a producer adds a required field and every consumer '
           'fails, or a field is renamed and silently becomes null.</p>'
           '<p>This chapter covers both halves. You will run a compatibility checker built on Avro\'s resolution '
           'rules and a sink model with the same transform and error-handling behaviour as Connect.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'A tested schema compatibility checker.',
        'Connector configuration for masking, renaming and dead letter queues.',
        'A schema change procedure you can apply to any topic.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Kafka Connect</strong> is a framework, shipped with Kafka, for copying data between Kafka and other
systems without writing consumers or producers.</p>
<ul>
<li>A <strong>source connector</strong> reads from a system (a database, files, an API) and writes to Kafka. A
<strong>sink connector</strong> reads from Kafka and writes to a system (a warehouse, object storage, a search
index).</li>
<li>A <strong>worker</strong> is a JVM process that runs connectors. A connector is split into
<strong>tasks</strong> that do the copying in parallel.</li>
<li>A <strong>converter</strong> turns Kafka bytes into Connect records and back (JSON, Avro, Protobuf).</li>
<li>A <strong>schema registry</strong> stores versions of each topic's schema and checks that new versions are
compatible with old ones, so producers and consumers can change at different times.</li>
</ul>''',
        'intermediate': '''
<p><strong>Distributed mode.</strong> Workers with the same <code>group.id</code> form a Connect cluster. They store
connector configs, source offsets and status in three internal Kafka topics, share tasks between them, and
rebalance when workers join or leave. You manage connectors through the REST API (for example
<code>POST /connectors</code>, <code>GET /connectors/&lt;name&gt;/status</code>).</p>
<p><strong>Single message transforms (SMTs)</strong> change each record between converter and connector:
<code>MaskField</code> replaces values with an empty value of the same type, <code>ReplaceField</code> drops or renames
fields, <code>InsertField</code> adds a static or metadata field. In the lab the card number becomes an empty string,
<code>src</code> becomes <code>channel</code>, and a <code>pipeline</code> field is added. Keep SMTs to simple,
per-record changes; joins and aggregations belong in a stream processor.</p>
<p><strong>Errors.</strong> By default (<code>errors.tolerance=none</code>) the first record that fails in the
converter or a transform stops the task. With <code>errors.tolerance=all</code> failing records are skipped, silently
unless you also set <code>errors.deadletterqueue.topic.name</code> (sink connectors) and
<code>errors.log.enable</code>. In the lab, two bad records out of five either stop the task, disappear, or land in the
dead letter queue with their offsets and error class.</p>''',
        'advanced': '''
<p><strong>Compatibility modes</strong> (the lab's table, checked against Avro resolution rules):</p>
<ul>
<li><strong>BACKWARD</strong> (the usual default): the new schema can read data written with the previous one. You may
delete fields and add fields <em>with defaults</em>. Upgrade consumers first.</li>
<li><strong>FORWARD</strong>: the previous schema can read data written with the new one. You may add fields and
delete fields that <em>had defaults</em>. Upgrade producers first.</li>
<li><strong>FULL</strong>: both. Only add or remove fields that have defaults. Upgrade in any order.</li>
<li><strong>*_TRANSITIVE</strong>: checked against every earlier version, not just the latest. In the lab, v3 drops a
default that v2 added: BACKWARD passes (v3 can read v2 data, which has the field), but BACKWARD_TRANSITIVE rejects it
because v3 cannot read v1 data. If topics keep data for longer than one schema version, or consumers replay from the
beginning, use a transitive mode.</li>
</ul>
<p><strong>Type changes</strong> are allowed only by Avro promotion (int to long, float or double; long to float or
double; float to double; string and bytes). <code>int</code> to <code>long</code> is BACKWARD but not FORWARD: an old
reader cannot read a long into an int. Changing <code>double</code> to <code>string</code> is rejected in every
mode.</p>
<p><strong>Wire format.</strong> Registry-aware serialisers prefix each message with a magic byte (0) and a 4-byte
schema ID, then the serialised data. Consumers fetch the writer's schema by ID and resolve it against their own reader
schema. A producer that writes plain JSON to the same topic breaks every registry deserialiser on that topic: the
first byte is not 0.</p>''',
        'architect': '''
<p><strong>Choose the mode per topic by who upgrades first.</strong> Event topics read by many teams usually use
BACKWARD_TRANSITIVE or FULL_TRANSITIVE: consumers can upgrade independently and replay old data. CDC topics follow
the source table: dropping a column is fine under BACKWARD, adding a NOT NULL column without a default is not, so
review database migrations against the registry rules before they run.</p>
<p><strong>Make the registry part of CI.</strong> Check schema changes against the registry's compatibility endpoint
in the pull request, not at deployment. Disable automatic schema registration in production producers
(<code>auto.register.schemas=false</code>) so only reviewed schemas are registered.</p>
<p><strong>Connect operations.</strong> Run connectors in distributed mode with replicated internal topics, monitor
task status (a failed task does not restart by itself unless you restart it), and send every sink connector's bad
records to a dead letter queue with context headers. <code>errors.tolerance</code> covers converter and transform
failures; failures inside the connector's own write (for example a database constraint) are handled by the connector
and its retry settings, so read each connector's documentation.</p>
<p><strong>Registry choice.</strong> Confluent Schema Registry (Confluent Community Licence) and Apicurio Registry
(Apache 2.0) both offer compatibility modes and a compatible serialiser API; managed clouds offer their own. The
concepts in this chapter apply to all of them.</p>''',
    },
    'diagrams': [
        {
            'id': 'connect-pipeline',
            'title': 'Inside a sink task',
            'caption': 'Converter and transform failures are covered by errors.tolerance; the dead letter queue keeps '
                       'what was skipped.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Sink task stages</title>
<desc id="cp-d">Kafka topic, then converter, then a chain of transforms (mask, rename, insert), then the sink connector writing to the target system. Records that fail in the converter or transforms go to a dead letter queue topic when errors tolerance is all.</desc>
<g class="dg-box"><rect x="10" y="40" width="90" height="46" rx="4"/><rect x="120" y="40" width="100" height="46" rx="4"/><rect x="240" y="40" width="160" height="46" rx="4"/><rect x="420" y="40" width="100" height="46" rx="4"/></g>
<rect class="dg-acc" x="540" y="40" width="90" height="46" rx="4"/>
<g class="dg-txt"><text x="20" y="67">topic</text><text x="130" y="67">converter</text><text x="250" y="60">transforms</text><text x="430" y="67">connector</text><text x="550" y="67">target</text></g>
<text class="dg-mut" x="250" y="78">mask, rename, insert</text>
<g class="dg-line"><line x1="100" y1="63" x2="120" y2="63"/><line x1="220" y1="63" x2="240" y2="63"/><line x1="400" y1="63" x2="420" y2="63"/><line x1="520" y1="63" x2="540" y2="63"/>
<path d="M170 86 V140 H230"/><path d="M320 86 V140 H300"/></g>
<rect class="dg-warn" x="230" y="125" width="70" height="30" rx="3"/><text class="dg-txt" x="243" y="145">DLQ</text>
<text class="dg-mut" x="10" y="170">errors.tolerance=all + errors.deadletterqueue.topic.name</text>
</svg>''',
        },
        {
            'id': 'compat-matrix',
            'title': 'Which change passes which mode',
            'caption': 'From the lab, each change checked against v1.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Compatibility matrix</title>
<desc id="cm-d">Add a field with a default: backward, forward and full all pass. Add a field without a default: backward fails, forward passes, full fails. Remove a field without a default: backward passes, forward fails, full fails. Change double to string: all fail. Change int to long: backward passes, forward and full fail.</desc>
<g class="dg-txt"><text x="330" y="24">BACKWARD</text><text x="440" y="24">FORWARD</text><text x="550" y="24">FULL</text></g>
<g class="dg-mut"><text x="10" y="54">add field with default</text><text x="10" y="88">add field, no default</text><text x="10" y="122">remove field, no default</text><text x="10" y="156">double to string</text><text x="10" y="190">int to long</text></g>
<g class="dg-acc"><rect x="330" y="38" width="80" height="24" rx="3"/><rect x="440" y="38" width="80" height="24" rx="3"/><rect x="550" y="38" width="80" height="24" rx="3"/>
<rect x="440" y="72" width="80" height="24" rx="3"/><rect x="330" y="106" width="80" height="24" rx="3"/><rect x="330" y="174" width="80" height="24" rx="3"/></g>
<g class="dg-warn"><rect x="330" y="72" width="80" height="24" rx="3"/><rect x="550" y="72" width="80" height="24" rx="3"/>
<rect x="440" y="106" width="80" height="24" rx="3"/><rect x="550" y="106" width="80" height="24" rx="3"/>
<rect x="330" y="140" width="80" height="24" rx="3"/><rect x="440" y="140" width="80" height="24" rx="3"/><rect x="550" y="140" width="80" height="24" rx="3"/>
<rect x="440" y="174" width="80" height="24" rx="3"/><rect x="550" y="174" width="80" height="24" rx="3"/></g>
</svg>''',
        },
        {
            'id': 'wire-format',
            'title': 'Registry wire format',
            'caption': 'Five bytes of header before the serialised data. The consumer looks up the writer schema by '
                       'ID.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="wf-t wf-d" class="dg">
<title id="wf-t">Message layout</title>
<desc id="wf-d">Byte 0 is the magic byte zero. Bytes 1 to 4 hold the schema ID as a big-endian integer, 42 in the lab. The rest is the serialised payload.</desc>
<rect class="dg-warn" x="10" y="40" width="70" height="44" rx="3"/>
<rect class="dg-acc" x="80" y="40" width="200" height="44" rx="3"/>
<rect class="dg-box" x="280" y="40" width="350" height="44" rx="3"/>
<g class="dg-txt"><text x="22" y="67">00</text><text x="92" y="67">00 00 00 2a</text><text x="292" y="67">payload (Avro, Protobuf or JSON)</text></g>
<g class="dg-mut"><text x="10" y="110">magic byte</text><text x="80" y="110">schema ID 42 (4 bytes, big-endian)</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Check schema changes against BACKWARD, FORWARD, FULL and transitive modes, decode the wire format, and '
                'run a sink with transforms and dead letter queue handling.',
        'setup': '<p>Python 3.9 or later. No Kafka, Connect or registry needed.</p>',
        'steps': [
            '<strong>Read <code>compat.py</code>.</strong> <code>can_read(reader, writer)</code> holds all the rules; '
            '<code>check</code> only decides which direction and which versions to test.',
            '<strong>Predict</strong> the table in section 1 before running.',
            '<strong>Run</strong> <code>python connect_lab.py</code>.',
            '<strong>Section 2:</strong> explain why only the transitive mode catches v3.',
            '<strong>Section 4:</strong> compare the three error-handling outcomes. Then run '
            '<code>python -m unittest test_connect.py</code>.',
        ],
        'code': [
            {'title': 'compat.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_connect/compat.py'},
            {'title': 'connect_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'kafka_connect/connect_model.py'},
            {'title': 'connect_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_connect/connect_lab.py',
             'output': 'kafka_connect/connect_lab'},
            {'title': 'test_connect.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_connect/test_connect.py'},
        ],
        'verify': '''<ul>
<li>Adding a field with a default passes all three modes; double to string fails all three.</li>
<li>Int to long passes BACKWARD only.</li>
<li>v3 passes BACKWARD and fails BACKWARD_TRANSITIVE.</li>
<li>The header bytes are <code>00 00 00 00 2a</code> for schema ID 42.</li>
<li>With a DLQ, 3 rows are written and 2 records are in the DLQ (offsets 2 and 4).</li>
</ul>''',
        'extend': '''<ul>
<li>Add nullable fields (a union with null) and their default rule.</li>
<li>Add the <code>FULL_TRANSITIVE</code> case and a rename (delete plus add) to the table.</li>
<li>Add a <code>Filter</code>-style transform that drops test records.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-required-field',
            'title': 'A new required field stops every consumer',
            'industry': 'E-commerce',
            'kind': 'Incident',
            'context': 'The checkout team added a required <code>merchant_id</code> to the order schema.',
            'architecture': 'Avro with a schema registry set to FORWARD; six consuming teams.',
            'volume': 'Illustrative.',
            'problem': 'The change registered (FORWARD allows adding fields), but a reprocessing job using the new '
                       'schema failed on older data.',
            'symptoms': '<ul><li>Deserialisation errors: missing field without default.</li></ul>',
            'impact': 'A backfill blocked for a day.',
            'investigation': '<ol><li>Check the compatibility mode.</li><li>Run the new schema as reader against '
                             'old versions.</li></ol>',
            'root_cause': 'FORWARD does not check that new readers can read old data; replay needs BACKWARD.',
            'mitigation': 'Register a version with a default for the field.',
            'solution': 'FULL_TRANSITIVE for shared event topics; new fields always with defaults; compatibility '
                        'check in CI.',
            'steps': '<ol><li>Change the subject mode.</li><li>Add CI checks.</li></ol>',
            'code': {'lang': 'json', 'status': 'illustrative', 'title': 'Field with a default (Avro)',
                     'src': '{"name": "merchant_id", "type": ["null", "string"], "default": null}'},
            'alternatives': '<ul><li>A new topic version for breaking changes.</li></ul>',
            'tradeoffs': 'Defaults must be meaningful for old data.',
            'validation': 'Read every historic version with the new schema in CI.',
            'monitoring': 'Deserialisation error rate per consumer.',
            'interview': '"Mode follows who upgrades and whether we replay; we use FULL_TRANSITIVE for shared '
                         'topics."',
        },
        {
            'id': 'sc-silent-drop',
            'title': 'Records quietly missing from the warehouse',
            'industry': 'Insurance',
            'kind': 'Data quality',
            'context': 'A JDBC sink was set to errors.tolerance=all after an outage caused by one bad record.',
            'architecture': 'Sink connector without a dead letter queue or error logging.',
            'volume': 'Illustrative.',
            'problem': 'A producer bug produced malformed records for two days; they were skipped without trace.',
            'symptoms': '<ul><li>Row counts lower than topic counts.</li></ul>',
            'impact': 'Claims missing from reports.',
            'investigation': '<ol><li>Compare topic offsets with rows written.</li></ol>',
            'root_cause': 'Tolerance without a dead letter queue or logging.',
            'mitigation': 'Replay the topic range into a corrected pipeline.',
            'solution': 'Always pair tolerance with a DLQ and context headers, alert on DLQ growth, and reconcile '
                        'counts.',
            'steps': '<ol><li>Add DLQ settings.</li><li>Alert.</li><li>Reconcile daily.</li></ol>',
            'code': {'lang': 'json', 'status': 'illustrative', 'title': 'Sink error handling',
                     'src': '''{
  "errors.tolerance": "all",
  "errors.deadletterqueue.topic.name": "dlq.claims-sink",
  "errors.deadletterqueue.context.headers.enable": "true",
  "errors.log.enable": "true"
}'''},
            'alternatives': '<ul><li>Fail fast and fix quickly, for small critical feeds.</li></ul>',
            'tradeoffs': 'DLQ needs an owner and a replay process.',
            'validation': 'Inject a bad record in test; it appears in the DLQ.',
            'monitoring': 'DLQ record rate, sink lag.',
            'interview': '"Tolerance without a DLQ is silent data loss."',
        },
        {
            'id': 'sc-mixed-producers',
            'title': 'One service writing plain JSON',
            'industry': 'Media',
            'kind': 'Incident',
            'context': 'A new service wrote JSON to a topic whose consumers used a registry deserialiser.',
            'architecture': 'Avro topic, several consumers.',
            'volume': 'Illustrative.',
            'problem': 'Consumers failed with unknown magic byte errors.',
            'symptoms': '<ul><li>Errors starting at the service\'s first deployment.</li></ul>',
            'impact': 'All consumers stopped.',
            'investigation': '<ol><li>Inspect the first bytes of failing records.</li></ol>',
            'root_cause': 'The producer bypassed the registry serialiser.',
            'mitigation': 'Skip the bad range with a DLQ or offset reset after review.',
            'solution': 'Topic-level ownership and producer ACLs; contract tests using the registry serialiser.',
            'steps': '<ol><li>Restrict write access.</li><li>Add contract tests.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Check the header',
                     'src': '''from compat import unframe
schema_id, payload = unframe(record_value)   # raises if the magic byte is not 0'''},
            'alternatives': '<ul><li>Separate topics per format.</li></ul>',
            'tradeoffs': 'Stricter onboarding.',
            'validation': 'Contract tests in CI.',
            'monitoring': 'Deserialisation errors.',
            'interview': '"One topic, one format, enforced by ACLs and contract tests."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['connect'], 'format': 'Conceptual',
         'q': 'What is the difference between a source and a sink connector?',
         'hint': 'Direction.', 'solution': 'Source connectors write into Kafka from a system; sink connectors write '
                                           'from Kafka to a system.',
         'why': 'Connect handles both directions.', 'alternatives': 'Custom producers and consumers.',
         'mistakes': 'Mixing them up in naming.', 'interview': 'Into Kafka versus out of Kafka.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['converter'], 'format': 'Conceptual',
         'q': 'What does a converter do?',
         'hint': 'Bytes.', 'solution': 'Converts between Kafka message bytes and Connect\'s record and schema '
                                       'objects.',
         'why': 'Connectors work with structured records.', 'alternatives': 'None.',
         'mistakes': 'Mismatched key and value converters.', 'interview': 'Serialisation layer.',
         'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['compat'], 'format': 'Multiple choice',
         'q': 'Under BACKWARD compatibility, which can you do?',
         'options': ['Add a field without a default', 'Delete a field', 'Change double to string',
                     'Rename a field'],
         'answer': 1, 'hint': 'New reader, old data.', 'solution': 'Delete a field.',
         'why': 'A new reader ignores fields it does not know.', 'alternatives': 'Add fields with defaults.',
         'mistakes': 'Adding required fields.', 'interview': 'Delete, or add with default.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['dlq'], 'format': 'Conceptual',
         'q': 'What is a dead letter queue in Connect?',
         'hint': 'Bad records.', 'solution': 'A topic where a sink connector sends records it could not convert or '
                                             'transform, when errors.tolerance=all.',
         'why': 'Keeps bad records for repair.', 'alternatives': 'Fail the task.',
         'mistakes': 'Tolerance without a DLQ.', 'interview': 'A parking topic for failed records.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['upgrade'], 'format': 'Scenario',
         'q': 'A subject uses FORWARD compatibility. Which do you upgrade first: producers or consumers?',
         'hint': 'Old readers, new data.', 'solution': 'Producers: old consumers can read the new data.',
         'why': 'FORWARD guarantees old readers work with new writers.', 'alternatives': 'FULL allows either.',
         'mistakes': 'Upgrading consumers first and assuming safety.', 'interview': 'FORWARD: producers first.',
         'related': ['#concepts']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['transitive'], 'format': 'Conceptual',
         'q': 'When do you need a transitive compatibility mode?',
         'hint': 'Old data.', 'solution': 'When data from more than one earlier version may be read by the new '
                                          'schema, for example long retention or replay from the start.',
         'why': 'Non-transitive checks only the latest version.', 'alternatives': 'Short retention.',
         'mistakes': 'Assuming pairwise checks chain.', 'interview': 'Replay needs transitive.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['smt'], 'format': 'Configuration',
         'q': 'Configure a sink to mask the card field and rename src to channel.',
         'hint': 'Two SMTs.',
         'solution': 'transforms=mask,rename; transforms.mask.type=org.apache.kafka.connect.transforms.MaskField$Value; '
                     'transforms.mask.fields=card; '
                     'transforms.rename.type=org.apache.kafka.connect.transforms.ReplaceField$Value; '
                     'transforms.rename.renames=src:channel',
         'why': 'Per-record changes at the edge.', 'alternatives': 'A stream processor.',
         'mistakes': 'Using Key instead of Value variants.', 'interview': 'Chain SMTs in order.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['types'], 'format': 'Debugging',
         'q': 'Changing a field from int to long was accepted, but old consumers fail. Why?',
         'hint': 'Direction.', 'solution': 'The subject is BACKWARD: new readers can read old ints as longs, but old '
                                           'readers cannot read new longs as ints.',
         'why': 'Promotion works one way.', 'alternatives': 'FULL mode would reject it.',
         'mistakes': 'Upgrading producers first under BACKWARD.', 'interview': 'Promotion is one-way.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['errors'], 'format': 'Debugging',
         'q': 'A sink has errors.tolerance=all and a DLQ, but a database constraint failure still stops the task. '
              'Why?',
         'hint': 'Stages.', 'solution': 'errors.tolerance covers converter and transform stages; failures in the '
                                        'connector\'s own write are handled by the connector and its retry settings.',
         'why': 'Different stage.', 'alternatives': 'Connector-specific error options.',
         'mistakes': 'Assuming the DLQ catches everything.', 'interview': 'Tolerance covers conversion and '
                                                                          'transforms.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using compat.py, check whether removing amount from V1 passes FULL.',
         'hint': 'check(mode, new, history).',
         'solution': 'from compat import check; V1 = [{"name": "id", "type": "string"}, '
                     '{"name": "amount", "type": "double"}]; print(bool(check("FULL", V1[:1], [V1])))',
         'output': 'True',
         'why': 'True means problems were found: old readers need amount, which has no default.',
         'alternatives': 'Give amount a default first.', 'mistakes': 'Reading True as compatible.',
         'interview': 'Removing a field needs a default for FULL.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['distributed'], 'format': 'Architecture design',
         'q': 'What state does a distributed Connect cluster keep, and where?',
         'hint': 'Three topics.', 'solution': 'Connector configs, source offsets and status, in three internal Kafka '
                                              'topics named by config.storage.topic, offset.storage.topic and '
                                              'status.storage.topic.',
         'why': 'Workers are stateless and replaceable.', 'alternatives': 'Standalone mode with a local offsets '
                                                                          'file.',
         'mistakes': 'Under-replicated internal topics.', 'interview': 'State in Kafka topics.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['registry'], 'format': 'Configuration',
         'q': 'Why disable auto.register.schemas in production producers?',
         'hint': 'Review.', 'solution': 'So only schemas reviewed and registered through CI reach the registry; '
                                        'producers then fail fast on unregistered changes.',
         'why': 'Governance.', 'alternatives': 'Registry access control.', 'mistakes': 'Leaving it on everywhere.',
         'interview': 'Register in CI, not at runtime.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['cdc'], 'format': 'Architecture design',
         'q': 'A CDC topic follows a database table. A migration adds a NOT NULL column without a default. What do '
              'you do?',
         'hint': 'Registry rules meet DDL.', 'solution': 'Review the migration against the topic\'s mode: under '
                                                         'BACKWARD, give the field a default in the generated schema '
                                                         '(or add the column as nullable first, backfill, then '
                                                         'tighten), so new readers can read old events.',
         'why': 'DDL becomes a schema change.', 'alternatives': 'A new topic version.',
         'mistakes': 'Running DDL without checking the registry.', 'interview': 'Treat DDL as a contract change.',
         'related': ['real-time-cdc/cdc-debezium']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'Kafka Connect or a custom consumer for loading a warehouse?',
         'hint': 'Operations versus control.', 'solution': 'Connect with a maintained sink when one exists: offsets, '
                                                           'scaling, retries and DLQ come built in. A custom consumer '
                                                           'when the logic needs joins, complex idempotency, or the '
                                                           'target has no sink.',
         'why': 'Less code to own.', 'alternatives': 'Stream processor writing to the target.',
         'mistakes': 'Heavy logic in SMTs.', 'interview': 'Connect for movement, processors for logic.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['governance'], 'format': 'Open-ended',
         'q': 'Design a schema change process for 200 topics owned by 20 teams.',
         'hint': 'Modes, CI, ownership.', 'solution': 'Default FULL_TRANSITIVE for shared topics, BACKWARD_TRANSITIVE '
                                                      'where only the owner reads; schemas in version control; CI '
                                                      'compatibility checks; auto-registration off; breaking changes '
                                                      'through new topic versions with a migration window; ownership '
                                                      'and consumers documented per topic.',
         'why': 'Contracts at scale.', 'alternatives': 'Per-team rules.',
         'mistakes': 'No ownership.', 'interview': 'Compatibility as code.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Tolerance without a DLQ', 'why': 'Silent data loss.', 'detect': 'Row counts below topic counts.',
         'instead': 'DLQ with context headers and alerts.', 'caveat': 'Fail fast is fine for small critical feeds.'},
        {'title': 'Non-transitive modes with long retention', 'why': 'Old data unreadable on replay.',
         'detect': 'Errors when reprocessing.', 'instead': 'Transitive modes.', 'caveat': 'Short-lived topics.'},
        {'title': 'Required fields added without defaults', 'why': 'Breaks BACKWARD readers.',
         'detect': 'Registry rejection or reader errors.', 'instead': 'Fields with defaults.', 'caveat': 'None.'},
        {'title': 'Business logic in SMTs', 'why': 'Hard to test and observe.', 'detect': 'Long transform chains.',
         'instead': 'A stream processor.', 'caveat': 'Simple masking and renaming suit SMTs.'},
    ],
    'decision': {
        'intro': 'Compatibility and Connect choices.',
        'rows': [
            ('Shared event topic, replayed', 'FULL_TRANSITIVE', 'Any upgrade order, any history.'),
            ('Consumers upgrade first', 'BACKWARD(_TRANSITIVE)', 'New readers read old data.'),
            ('Producers upgrade first', 'FORWARD(_TRANSITIVE)', 'Old readers read new data.'),
            ('Bad records must not stop a sink', 'errors.tolerance=all + DLQ', 'Kept for repair.'),
            ('Masking or renaming', 'SMTs', 'Simple per-record changes.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'FULL compatibility allows:', 'options': ['Adding or removing fields with defaults',
                                                            'Any change', 'Type changes', 'Renames'],
             'answer': 0, 'explain': 'Both directions must work.', 'topic': 'Compatibility'},
            {'q': 'The registry wire format starts with:', 'options': ['Magic byte 0 and a 4-byte schema ID',
                                                                      'The schema text', 'A timestamp', 'A CRC'],
             'answer': 0, 'explain': 'Five-byte header.', 'topic': 'Wire format'},
            {'q': 'Connect\'s default errors.tolerance is:', 'options': ['none', 'all', 'some', 'dlq'],
             'answer': 0, 'explain': 'Fail on the first error.', 'topic': 'Errors'},
            {'q': 'Distributed Connect stores offsets in:', 'options': ['A Kafka topic', 'A local file',
                                                                       'ZooKeeper only', 'The target system'],
             'answer': 0, 'explain': 'offset.storage.topic.', 'topic': 'Connect'},
            {'q': 'MaskField replaces a string value with:', 'options': ['An empty string', 'null', 'Asterisks',
                                                                        'A hash'],
             'answer': 0, 'explain': 'The empty value of the type.', 'topic': 'SMTs'},
            {'q': 'BACKWARD_TRANSITIVE checks a new schema against:', 'options': ['All earlier versions',
                                                                                 'The latest only', 'Nothing',
                                                                                 'Future versions'],
             'answer': 0, 'explain': 'Every previous version.', 'topic': 'Compatibility'},
        ],
        'assignment': '<p>Add nullable union fields and FULL_TRANSITIVE to the checker with tests. Then write the '
                      'compatibility policy for three of your topics, naming the mode, upgrade order and the CI '
                      'check.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, tests 2, policy 5. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Workers run connectors split into tasks.', 'Converter -> SMTs -> connector.',
                  'errors.tolerance covers conversion and transforms.', 'DLQ for sinks; alert on it.',
                  'BACKWARD: consumers first. FORWARD: producers first. FULL: any order.',
                  'Transitive for replayed topics.', 'Wire format: 0 + 4-byte ID + data.'],
        'terms': [('SMT', 'Single message transform.'), ('Converter', 'Bytes to Connect records and back.'),
                  ('Subject', 'Registry name for a schema history, usually <topic>-value.'),
                  ('Schema resolution', 'Reading data with a different but compatible schema.'),
                  ('DLQ', 'Dead letter queue topic for failed records.')],
        'configs': [('errors.tolerance', 'none (default)', 'all to skip failures'),
                    ('errors.deadletterqueue.topic.name', 'unset', 'Sink DLQ topic'),
                    ('errors.deadletterqueue.context.headers.enable', 'false (default)', 'Error context in headers'),
                    ('value.converter', 'worker setting', 'Serialisation format'),
                    ('auto.register.schemas', 'true (serialiser default)', 'false in production')],
        'practices': ['DLQ with alerts.', 'Transitive modes for replayed topics.', 'Compatibility checks in CI.',
                      'Simple SMTs only.'],
        'talking': ['Compatibility decides upgrade order.', 'Tolerance without a DLQ is silent loss.',
                    'Register schemas in CI.'],
    },
    'references': [
        {'title': 'Apache Kafka documentation: Kafka Connect',
         'url': 'https://kafka.apache.org/documentation/#connect', 'version': 'Kafka 4.x',
         'note': 'Workers, connectors, transforms, REST API and error handling.'},
        {'title': 'KIP-298: Error handling in Connect',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-298%3A+Error+Handling+in+Connect',
         'version': 'Kafka 2.0 onwards', 'note': 'errors.tolerance and dead letter queues, and their scope.'},
        {'title': 'Apache Avro specification: Schema resolution',
         'url': 'https://avro.apache.org/docs/1.11.1/specification/#schema-resolution', 'version': 'Avro 1.11',
         'note': 'Defaults, ignored fields and type promotion.'},
        {'title': 'Confluent documentation: Schema evolution and compatibility',
         'url': 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html',
         'version': 'current', 'note': 'Compatibility modes and upgrade order.'},
        {'title': 'Apicurio Registry documentation',
         'url': 'https://www.apicur.io/registry/docs/', 'version': 'current',
         'note': 'An Apache-licensed registry with compatibility rules.'},
    ],
}
