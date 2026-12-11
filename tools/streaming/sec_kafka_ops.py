"""Group 2d: Kafka security and governance, monitoring and tuning, and their practice set."""
from ui import *

LAYERS = svg(860, 250, 'Kafka security layers',
             'A client connects over a network path (VPC, private link), is encrypted with TLS, proves its identity with '
             'mTLS, SCRAM, OAuth or IAM, and is then authorised by ACLs or IAM policies per topic, group and transactional id. '
             'Data on disk is protected by volume or KMS encryption, and secrets come from a secret store.',
             box(20, 30, 150, 60, '1. Network', 'private subnets, SGs') +
             box(190, 30, 150, 60, '2. Encryption', 'TLS in transit') +
             box(360, 30, 150, 60, '3. Authentication', 'who are you?', '#fbe6d4', '#a9471f') +
             box(530, 30, 150, 60, '4. Authorisation', 'what may you do?', '#fbe6d4', '#a9471f') +
             box(700, 30, 140, 60, '5. Audit', 'who did what') +
             arrow(170, 60, 188, 60) + arrow(340, 60, 358, 60) + arrow(510, 60, 528, 60) + arrow(680, 60, 698, 60) +
             box(20, 140, 400, 80, 'Around the data', 'encryption at rest (disk / KMS) · secrets in a vault · PII masking', '#f6ede1') +
             box(440, 140, 400, 80, 'Around the contract', 'schemas, compatibility rules, owners, classification', '#f6ede1') +
             text(430, 240, 'Authentication is identity; authorisation is permission. Kafka needs both, configured separately.', 12.5))

AUTH = [
 ['TLS (one-way)', 'Encrypts traffic; the client verifies the broker certificate.', '<code>security.protocol=SSL</code>', 'Baseline for every non-local cluster. TLS disables zero-copy, so budget CPU.'],
 ['Mutual TLS', 'Client also presents a certificate; the principal comes from the certificate DN (mapped with <code>ssl.principal.mapping.rules</code>).', '<code>ssl.client.auth=required</code> on the listener', 'Service-to-service identity where a PKI already exists; certificate rotation is the operating cost.'],
 ['SASL/PLAIN', 'Username and password checked against a server-side callback. Only safe over TLS.', '<code>SASL_SSL</code> + <code>PLAIN</code>', 'Simple, but static credentials in config files; prefer SCRAM or OAuth.'],
 ['SASL/SCRAM', 'Salted challenge-response; the broker stores salted hashes. In KRaft, credentials live in the metadata log (created with <code>kafka-storage.sh format --add-scram</code> or <code>kafka-configs.sh</code>).', '<code>SCRAM-SHA-512</code>', 'Good default for self-managed clusters; MSK stores SCRAM secrets in Secrets Manager.'],
 ['SASL/OAUTHBEARER', 'Clients present OAuth 2 / OIDC access tokens from an identity provider.', '<code>OAUTHBEARER</code>', 'Central identity, short-lived tokens. MSK IAM for non-Java clients also uses this mechanism.'],
 ['SASL/GSSAPI (Kerberos)', 'Tickets from a Kerberos KDC (often Active Directory); the principal is the Kerberos principal.', '<code>GSSAPI</code>', 'Enterprises with existing Kerberos (Hadoop estates). Operationally heavy: keytabs, KDC availability, clock skew.'],
 ['AWS IAM (Amazon MSK)', 'SigV4-signed authentication; IAM policies also do authorisation (<code>kafka-cluster:*</code> actions).', '<code>AWS_MSK_IAM</code> (Java) or OAUTHBEARER', 'No passwords; roles for EC2, ECS, EKS, Lambda. Required for MSK Serverless.'],
]

CLIENT_PROPS = '''# client.properties: SASL/SCRAM over TLS; secrets resolved from the environment at start-up
security.protocol=SASL_SSL
sasl.mechanism=SCRAM-SHA-512
ssl.truststore.type=PEM
ssl.truststore.location=/etc/kafka/certs/ca.pem
config.providers=env
config.providers.env.class=org.apache.kafka.common.config.provider.EnvVarConfigProvider
sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required \\
  username="${env:KAFKA_USERNAME}" password="${env:KAFKA_PASSWORD}";'''

ACLS = '''# KRaft broker: server.properties
authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
super.users=User:platform-admin
# with no ACL on a resource, only super users can use it

# producer: write to the payments topic
kafka-acls.sh --bootstrap-server b1:9096 --command-config admin.properties --add \\
  --allow-principal User:card-platform --producer --topic payments.card.v1

# consumer: read the topic AND use its own group (both are needed)
kafka-acls.sh --bootstrap-server b1:9096 --command-config admin.properties --add \\
  --allow-principal User:ledger-writer --consumer --topic payments.card.v1 --group ledger-writer

# transactional producer: write any transactional id starting with its prefix
kafka-acls.sh --bootstrap-server b1:9096 --command-config admin.properties --add \\
  --allow-principal User:fraud-enricher --operation Write \\
  --transactional-id fraud-enricher- --resource-pattern-type prefixed

# multi-tenant: a team owns every topic with its prefix
kafka-acls.sh --bootstrap-server b1:9096 --command-config admin.properties --add \\
  --allow-principal User:team-cards --operation All \\
  --topic cards. --resource-pattern-type prefixed

kafka-acls.sh --bootstrap-server b1:9096 --command-config admin.properties --list --topic payments.card.v1'''

MSK_JAVA = '''# Java clients on Amazon MSK with IAM (aws-msk-iam-auth on the classpath), port 9098 inside AWS
security.protocol=SASL_SSL
sasl.mechanism=AWS_MSK_IAM
sasl.jaas.config=software.amazon.msk.auth.iam.IAMLoginModule required;
sasl.client.callback.handler.class=software.amazon.msk.auth.iam.IAMClientCallbackHandler'''

MSK_PY = '''"""Python producer on Amazon MSK with IAM auth. pip install confluent-kafka aws-msk-iam-sasl-signer-python"""
import os
from confluent_kafka import Producer
from aws_msk_iam_sasl_signer import MSKAuthTokenProvider

REGION = os.environ["AWS_REGION"]          # credentials come from the instance, task or pod role

def oauth_cb(_config):
    token, expiry_ms = MSKAuthTokenProvider.generate_auth_token(REGION)
    return token, expiry_ms / 1000         # librdkafka expects seconds

producer = Producer({
    "bootstrap.servers": os.environ["MSK_BOOTSTRAP_IAM"],   # b-1....:9098,b-2....:9098
    "security.protocol": "SASL_SSL",
    "sasl.mechanisms": "OAUTHBEARER",
    "oauth_cb": oauth_cb,
    "acks": "all",
})
producer.poll(0)                           # triggers the first token fetch
producer.produce("payments.card.v1", key="ACC-77310", value=b'{"transaction_id":"TXN-000184"}')
producer.flush(10)
'''

MSK_POLICY = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["kafka-cluster:Connect"],
      "Resource": "arn:aws:kafka:eu-west-1:111122223333:cluster/payments/*"
    },
    {
      "Effect": "Allow",
      "Action": ["kafka-cluster:DescribeTopic", "kafka-cluster:ReadData"],
      "Resource": "arn:aws:kafka:eu-west-1:111122223333:topic/payments/*/payments.card.v1"
    },
    {
      "Effect": "Allow",
      "Action": ["kafka-cluster:DescribeGroup", "kafka-cluster:AlterGroup"],
      "Resource": "arn:aws:kafka:eu-west-1:111122223333:group/payments/*/ledger-writer"
    }
  ]
}'''

GOVERN = [
 ['Encryption at rest', 'Apache Kafka has no built-in at-rest encryption: use encrypted volumes or file systems. Amazon MSK encrypts storage with KMS (AWS-owned or customer-managed key). For field-level protection, encrypt sensitive fields in the producer.'],
 ['Secret management', 'Never put passwords in properties files or images. Use config providers (<code>${env:…}</code>, <code>${file:…}</code>, or a vault provider), Kubernetes secrets, AWS Secrets Manager, or IAM roles with no secret at all.'],
 ['Network isolation', 'Brokers in private subnets; separate listeners for internal, replication and external traffic; security groups allowing only client subnets; PrivateLink for other VPCs and accounts.'],
 ['Multi-tenancy', 'Topic and group prefixes per team with prefixed ACLs; client quotas (<code>producer_byte_rate</code>, <code>consumer_byte_rate</code>, <code>request_percentage</code>) so one tenant cannot starve others; separate clusters when isolation or blast radius matters more than cost.'],
 ['Cross-account MSK', 'Multi-VPC private connectivity (built on PrivateLink) with a cluster policy listing the accounts allowed to connect; supports IAM, TLS and SASL/SCRAM. With IAM, the cluster policy can also grant data-plane actions.'],
 ['Schema governance and data contracts', 'Every topic has an owner, a registered schema, a compatibility mode, a PII classification and a retention class. Breaking changes go to a new versioned topic. CI checks compatibility before deploy (see Schema Registry).'],
 ['PII masking and tokenisation', 'Mask or tokenise at the producer or at ingestion (Connect <code>MaskField</code> SMT, a stream processor), so raw PII never lands in shared topics. Tokenisation keeps joinability (same input, same token) while the vault holds the mapping. Remember that retention and compaction decide how long PII stays in Kafka.'],
 ['Audit logging', 'The authorizer writes its allow and deny decisions to the <code>kafka.authorizer.logger</code> logger in the broker logging configuration; route it to a separate, retained audit log and set its level so the decisions you need (usually denials, and allows for sensitive topics) are captured. On MSK, ship broker logs to CloudWatch Logs, Firehose or S3; AWS CloudTrail records MSK API calls.'],
]

METRICS = [
 ['Under-replicated partitions', '<code>kafka.server:type=ReplicaManager,name=UnderReplicatedPartitions</code>', '0', 'Any non-zero for more than a few minutes'],
 ['Offline partitions', '<code>kafka.controller:type=KafkaController,name=OfflinePartitionsCount</code>', '0', 'Any non-zero: data unavailable'],
 ['Active controller', '<code>kafka.controller:type=KafkaController,name=ActiveControllerCount</code>', 'Exactly 1 across the cluster', '0 or more than 1'],
 ['ISR shrink and expand rate', '<code>kafka.server:type=ReplicaManager,name=IsrShrinksPerSec</code> / <code>IsrExpandsPerSec</code>', 'Near 0 outside restarts', 'Sustained shrinks: slow or failing followers'],
 ['Request handler idle', '<code>kafka.server:type=KafkaRequestHandlerPool,name=RequestHandlerAvgIdlePercent</code>', 'Well above 30%', 'Below about 20%: brokers CPU- or I/O-bound'],
 ['Network processor idle', '<code>kafka.network:type=SocketServer,name=NetworkProcessorAvgIdlePercent</code>', 'Well above 30%', 'Low: too many connections or small requests'],
 ['Throughput', '<code>kafka.server:type=BrokerTopicMetrics,name=BytesInPerSec</code> (and BytesOutPerSec)', 'Within the sized budget', 'Approaching NIC or disk limits'],
 ['Request latency', '<code>kafka.network:type=RequestMetrics,name=TotalTimeMs,request=Produce</code> (also FetchConsumer, FetchFollower)', 'Stable p99', 'p99 rising: check queue, local, remote time components'],
 ['KRaft quorum', '<code>kafka.server:type=raft-metrics</code>: current state, high watermark, commit latency', 'One leader, low commit latency', 'Leader changes or rising commit latency'],
 ['Consumer lag (client)', '<code>kafka.consumer:type=consumer-fetch-manager-metrics</code>, <code>records-lag-max</code>', 'Flat and small', 'Growing for longer than the backlog SLA'],
 ['Producer errors (client)', '<code>kafka.producer:type=producer-metrics</code>, <code>record-error-rate</code>, <code>request-latency-avg</code>', '0 errors', 'Any sustained error rate'],
 ['Host and JVM', 'CPU, disk used %, disk I/O wait, network, GC pause time, heap after GC', 'Disk under 70% full; short GC pauses', 'Disk filling, long GC pauses (they look like broker failures)'],
]

MSK_METRICS = [
 ['<code>ActiveControllerCount</code>, <code>OfflinePartitionsCount</code>, <code>UnderReplicatedPartitions</code>, <code>UnderMinIsrPartitionCount</code>', 'DEFAULT'],
 ['<code>KafkaDataLogsDiskUsed</code>, <code>CpuUser</code>, <code>BytesInPerSec</code>', 'DEFAULT'],
 ['Consumer lag: <code>MaxOffsetLag</code>, <code>SumOffsetLag</code>, <code>OffsetLag</code>, <code>EstimatedMaxTimeLag</code>, <code>EstimatedTimeLag</code>', 'Lag metrics (CloudWatch or Prometheus)'],
 ['Finer per-broker, per-topic and per-partition detail', 'PER_BROKER, PER_TOPIC_PER_BROKER, PER_TOPIC_PER_PARTITION (higher CloudWatch cost)'],
]

TREE = '''Consumer lag is growing
├─ Is input rate (BytesInPerSec) higher than usual?
│   ├─ yes → capacity problem: add consumers (up to the partition count), then partitions
│   └─ no  → consumers got slower ↓
├─ Is lag on ALL partitions or a FEW?
│   ├─ a few  → hot key or one slow instance: check per-partition bytes, key skew, that instance's GC/CPU
│   └─ all    → shared cause ↓
├─ Are rebalances frequent (group state, client logs "member … removed")?
│   └─ yes → processing exceeds max.poll.interval.ms, or pods restarting: fix batch time, static membership
├─ Is the sink slow (DB latency, throttling, HTTP 429)?
│   └─ yes → batch writes, raise sink capacity, add backpressure (pause/resume), don't just add consumers
├─ read_committed and lag stuck at one offset?
│   └─ yes → open transaction holding the LSO: kafka-transactions.sh --describe / abort
└─ Broker side: produce/fetch p99 up, RequestHandlerAvgIdlePercent low, under-replicated > 0?
    └─ yes → broker saturation or failing disk/follower: rebalance leaders, add brokers, replace disk'''

TUNING = [
 ['<span style="white-space: nowrap;">Producers</span>', 'Batching (<code>linger.ms</code>, <code>batch.size</code>), compression (<code>zstd</code>/<code>lz4</code>), <code>acks=all</code> with idempotence; watch <code>buffer.memory</code> exhaustion.'],
 ['<span style="white-space: nowrap;">Consumers</span>', '<code>fetch.min.bytes</code> and <code>max.partition.fetch.bytes</code> for throughput; batch sink writes; enough partitions for the parallelism you need.'],
 ['<span style="white-space: nowrap;">Brokers: threads</span>', 'Network threads (<code>num.network.threads</code>) handle sockets; I/O threads (<code>num.io.threads</code>) do disk work; replica fetchers (<code>num.replica.fetchers</code>) copy data. Raise when the idle-percent metrics fall, one at a time, and re-measure. Check your version\'s defaults before changing.'],
 ['<span style="white-space: nowrap;">Brokers: memory</span>', 'Modest JVM heap; leave the rest of RAM to the page cache, which serves recent reads.'],
 ['<span style="white-space: nowrap;">Brokers: disks</span>', 'Separate log directories across volumes; watch I/O wait. Tiered storage moves cold data off broker disks.'],
 ['<span style="white-space: nowrap;">Topics</span>', 'Right partition count (not "as many as possible"); segment size and retention; <code>min.insync.replicas=2</code> with RF 3.'],
 ['<span style="white-space: nowrap;">Leadership balance</span>', 'Preferred leaders are restored automatically by default; after broker changes, confirm leaders are spread evenly.'],
]

MONITOR_STACK = '''# Self-managed: expose JMX through the Prometheus JMX exporter Java agent on each broker
KAFKA_OPTS="-javaagent:/opt/jmx_prometheus_javaagent.jar=7071:/opt/kafka-broker-rules.yml"

# prometheus.yml: scrape brokers; alert rules on the metrics in the table above
- job_name: kafka
  static_configs:
    - targets: ["b1:7071", "b2:7071", "b3:7071"]

# Grafana: dashboards for cluster health, per-topic throughput and per-group lag.
# Consumer lag also from a lag exporter or `kafka-consumer-groups.sh --describe`.
# Amazon MSK: CloudWatch metrics (levels above), or open monitoring with Prometheus.'''

PRACTICE = [
 ('Beginner', 'Conceptual', 'What is the difference between authentication and authorisation in Kafka?',
  'Authentication establishes who the client is (mTLS certificate, SCRAM user, OAuth token, IAM role). Authorisation decides what that principal may do (ACLs or IAM policies on topics, groups, transactional ids, the cluster). A cluster can authenticate everyone and still deny most operations.'),
 ('Beginner', 'Multiple choice', 'Which security protocol encrypts traffic and authenticates with SASL? (a) PLAINTEXT (b) SSL (c) SASL_PLAINTEXT (d) SASL_SSL',
  '<strong>(d).</strong> (b) encrypts and can authenticate with certificates but not SASL; (c) authenticates with SASL but sends everything, including PLAIN passwords, unencrypted.'),
 ('Beginner', 'Conceptual', 'Which single metric best shows that a consumer application is falling behind?',
  'Consumer lag per partition (offset lag, or estimated time lag), and its trend. One large value is a backlog; steady growth means the consumer is slower than the input.'),
 ('Beginner', 'Multiple choice', 'Healthy value of ActiveControllerCount summed across the cluster? (a) 0 (b) 1 (c) one per broker (d) equal to the quorum size',
  '<strong>(b).</strong> Exactly one active controller. 0 means no controller (metadata changes impossible); more than 1 means a split or a measurement error.'),
 ('Intermediate', 'Configuration', 'A consumer gets authorisation errors although it has Read on the topic. What is missing?',
  'Read on its consumer group resource. Group consumers need Read (and Describe) on both the topic and the group, which the <code>--consumer --group</code> convenience flags in <code>kafka-acls.sh</code> grant together.'),
 ('Intermediate', 'Troubleshooting', 'UnderReplicatedPartitions is 40 and all are led by other brokers while broker 3 follows them. Where do you look?',
  'Broker 3 as a follower: disk I/O wait or a failing disk, network throughput, GC pauses, or replica fetcher errors in its logs. If it cannot catch up within <code>replica.lag.time.max.ms</code>, its replicas drop out of the ISR, so with min ISR 2 a second failure would block writes.'),
 ('Intermediate', 'Multiple response', 'Which are good ways to keep Kafka client secrets out of configuration files? (a) EnvVarConfigProvider (b) IAM roles with MSK IAM auth (c) base64 in the properties file (d) a vault-backed config provider',
  '<strong>(a), (b) and (d).</strong> Base64 is encoding, not protection.'),
 ('Intermediate', 'Conceptual', 'Why does enabling TLS raise broker CPU usage?',
  'Data must be encrypted in user space before it is sent, so the zero-copy (sendfile) path from page cache to socket no longer applies, and every byte is processed by the CPU.'),
 ('Advanced', 'Design', 'Design isolation for 12 teams sharing one cluster.',
  'Topic and group naming prefixes per team, with prefixed ACLs; per-principal quotas for produce and fetch bandwidth and request time; separate service principals per application; a self-service topic request that sets partitions, retention and schema rules; dashboards per tenant; and separate clusters for workloads whose failure must not affect others (regulated data, very high throughput).'),
 ('Advanced', 'Troubleshooting', 'Produce p99 latency doubled, BytesIn is unchanged, and RequestHandlerAvgIdlePercent fell from 60% to 15%. Likely causes?',
  'Brokers are spending more time per request: a disk getting slow (check I/O wait), more partitions or smaller batches per request (producer linger or batch changed), heavy consumers reading old data from disk instead of page cache, or TLS or compression added. Break down TotalTimeMs into local, remote and queue time to see where the time goes.'),
 ('Advanced', 'Configuration', 'You must give a Python service on EKS access to one MSK topic without any password. What do you configure?',
  'An IAM role for the pod (IRSA or EKS Pod Identity) with <code>kafka-cluster:Connect</code> on the cluster, <code>WriteData</code> or <code>ReadData</code> plus <code>DescribeTopic</code> on the topic ARN, and group actions for consumers. The client uses SASL_SSL with OAUTHBEARER and the MSK IAM signer library, port 9098.'),
 ('Advanced', 'Conceptual', 'Why can a GC pause on a broker look like a broker failure?',
  'A long pause stops heartbeats to the controller and stops followers fetching, so the broker can be fenced and its replicas removed from the ISR. Leaders move, then move back when it recovers. Symptoms look like flapping. Fix with a modest heap, a low-pause collector and monitoring GC pause times.'),
 ('Architect', 'Architecture', 'A regulator requires that card numbers never appear in Kafka topics readable by analytics teams. Outline the design.',
  'Tokenise or encrypt the PAN in the producing service (or a dedicated ingestion service) before the event reaches shared topics; keep the raw value only in a restricted topic or not at all; schema marks the field as sensitive; ACLs limit the restricted topic to the tokenisation service; retention on any raw topic is short; audit logs on access; and tests in CI fail if a schema contains an untagged PAN field.'),
 ('Architect', 'Architecture', 'Self-managed Kafka on Kubernetes or Amazon MSK for a bank with a small platform team?',
  'The deciding factors are operational capacity, compliance and cost at your scale. MSK removes broker patching, failure replacement, KRaft operations and storage scaling, and integrates IAM and KMS. Self-managed gives full version and configuration control and can cost less at very large scale with an experienced team. With a small team, the operational risk usually favours a managed service; validate with a cost model at your throughput and retention.'),
 ('Architect', 'Monitoring', 'Define the alert set you would page on for a production Kafka platform, and what you would only put on dashboards.',
  'Page on: offline partitions, no active controller, under-min-ISR partitions, sustained under-replication, disk above 80–85%, consumer time-lag above each critical pipeline\'s SLA, producer error rate on critical services. Dashboards only: throughput, request latency percentiles, idle percentages, ISR shrink rate, rebalance counts, per-topic bytes. Paging on symptoms that need human action avoids alert fatigue.'),
]


def security_section():
    blocks = [
     figure(LAYERS, 'Five layers from the network inwards, plus protection for the data itself and for its contract.'),
     h3('Authentication options'),
     table(['Mechanism', 'How it works', 'Setting', 'When to choose it'], AUTH),
     h3('A secure client configuration without hard-coded credentials'),
     code(CLIENT_PROPS, 'illustrative', 'properties', 'Kafka 3.5+ EnvVarConfigProvider'),
     h3('Authorisation with ACLs'),
     p('In KRaft clusters the <code>StandardAuthorizer</code> stores ACLs in the metadata log. Principals are allowed or denied operations (Read, Write, Create, Describe, Alter, All …) on resources: topics, consumer groups, transactional ids and the cluster. Patterns can be literal or prefixed.'),
     code(ACLS, 'illustrative', 'bash'),
     h3('Amazon MSK with IAM'),
     p('MSK brokers listen on 9098 for IAM inside AWS and 9198 for public access (9094/9194 for TLS, 9096/9196 for SCRAM, 9092 plaintext). IAM policies replace ACLs: actions such as <code>kafka-cluster:Connect</code>, <code>ReadData</code>, <code>WriteData</code> and <code>AlterGroup</code> on cluster, topic and group ARNs.'),
     code(MSK_JAVA, 'illustrative', 'properties', 'Java clients'),
     code(MSK_PY, 'static', 'python', 'Python clients'),
     code(MSK_POLICY, 'static', 'json', 'IAM policy for a consumer'),
     h3('Governance controls'),
     table(['Control', 'How'], GOVERN),
     refs([('Kafka security: SASL authentication', 'https://kafka.apache.org/44/security/authentication-using-sasl/'),
           ('Kafka security: authorization and ACLs', 'https://kafka.apache.org/44/security/authorization-and-acls/'),
           ('Amazon MSK: port information', 'https://docs.aws.amazon.com/msk/latest/developerguide/port-info.html'),
           ('Amazon MSK: IAM access control', 'https://docs.aws.amazon.com/msk/latest/developerguide/iam-access-control.html'),
           ('Amazon MSK: multi-VPC private connectivity', 'https://docs.aws.amazon.com/msk/latest/developerguide/aws-access-mult-vpc.html'),
           ('aws-msk-iam-auth (Java)', 'https://github.com/aws/aws-msk-iam-auth'),
           ('aws-msk-iam-sasl-signer-python', 'https://github.com/aws/aws-msk-iam-sasl-signer-python')]),
    ]
    return ('kafka-security', 'Security and Governance', blocks)


def monitoring_section():
    blocks = [
     p('Monitor in three layers: <strong>cluster health</strong> (is data safe and available?), <strong>performance</strong> (are brokers saturated?) and <strong>application flow</strong> (are producers succeeding and consumers keeping up?).'),
     h3('Metrics that matter'),
     table(['Signal', 'Metric (JMX MBean)', 'Healthy', 'Alert when'], METRICS),
     h3('Amazon MSK in CloudWatch'),
     table(['Metrics', 'Monitoring level'], MSK_METRICS),
     h3('Prometheus and Grafana'),
     code(MONITOR_STACK, 'illustrative', 'yaml'),
     h3('Troubleshooting decision tree: growing consumer lag'),
     code(TREE, 'illustrative', 'text'),
     h3('Tuning levers'),
     table(['Area', 'Levers'], TUNING),
     callout('Change one thing at a time', 'Kafka tuning is workload-specific. Record a baseline, change one setting, run the same load test (<code>kafka-producer-perf-test.sh</code>, <code>kafka-consumer-perf-test.sh</code> or production replay), and keep the change only if the metric you targeted improves without hurting another.', 'key'),
     refs([('Kafka operations: monitoring (MBeans)', 'https://kafka.apache.org/44/operations/monitoring/'),
           ('Amazon MSK: metrics and monitoring levels', 'https://docs.aws.amazon.com/msk/latest/developerguide/metrics-details.html'),
           ('Amazon MSK: consumer lag metrics', 'https://docs.aws.amazon.com/msk/latest/developerguide/consumer-lag.html')]),
    ]
    return ('kafka-monitoring', 'Monitoring, Tuning and Troubleshooting', blocks)


def practice_section():
    blocks = [
     p('Fifteen questions on security, governance, monitoring and tuning: four beginner, four intermediate, four advanced and three architect.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
    ]
    return ('kafka-ops-practice', 'Practice: Kafka Security and Operations', blocks)
