"""Chapter: Docker and Kubernetes for data workloads (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/containers (Python standard library
models of the build cache and the scheduler). Real Dockerfiles and manifests are untested snippets.
Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'docker-kubernetes',
    'title': 'Docker and Kubernetes for Data Workloads: Layers, Requests, Limits and Evictions',
    'description': 'Order Dockerfile layers for fast rebuilds, then size Kubernetes requests and limits so batch jobs '
                   'schedule, avoid OOM kills and survive node pressure.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 models (tested). Docker, Kubernetes 1.30+ and Spark on Kubernetes shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['CI/CD with GitHub Actions, Jenkins and AWS (this module).', 'Memory management, garbage collection and out-of-memory errors (Module 2) helps.'],
    'objectives': [
        'Explain images, layers and the build cache, and order a Dockerfile so that code changes rebuild quickly.',
        'Explain how the scheduler uses requests, and what limits do at run time.',
        'Recognise OOM kills and CPU throttling, and size memory for JVM workloads such as Spark.',
        'Use QoS classes and requests to decide what survives node memory pressure.',
        'Know when containers on Kubernetes suit a data workload, and when a managed service is better.',
    ],
    'why': '<p>Kestrel Freight moved its nightly loaders into containers on Kubernetes. Builds took minutes for a one-line change. Two jobs sat Pending all night. A dedupe job was killed with no error in its own log, and an analyst\'s notebook kept getting evicted. None of these is a code bug: they come from how images are built and how Kubernetes schedules and enforces resources.</p>'
           '<p>The lab models both. Copying requirements and installing them before copying source cuts rebuild time for four commits from 400 s to 116 s. With 14 GiB requests on two 32 GiB nodes, two jobs go Pending until the autoscaler adds a node. A job using twice its CPU limit is throttled to 40 minutes instead of 20, and one that passes its memory limit is OOM-killed. On a node whose pods request 28 GiB but use 33 GiB, the notebook with no requests is evicted first, and the Guaranteed Spark executors keep running.</p>',
    'roles': ['Data Platform Engineer', 'Data Engineer', 'DevOps Engineer'],
    'outcomes': ['Fast, small images.', 'Right-sized pods.', 'A clear view of when to use Kubernetes.'],
    'concepts': {
        'simple': ul(
            '<strong>An image</strong> packages code and dependencies in layers; <strong>a container</strong> is a running image.',
            '<strong>Kubernetes</strong> runs containers in <strong>pods</strong> on a cluster of nodes.',
            '<strong>Requests</strong> are what a pod is guaranteed and what the scheduler uses to place it.',
            '<strong>Limits</strong> cap what it may use: over the memory limit it is killed; over the CPU limit it is slowed.'),
        'intermediate': '''
<p><strong>Layer order.</strong> Each instruction makes a layer whose cache key depends on the layers before it and the files it copies. With <code>COPY . /app</code> first, any code change invalidates the 95-second <code>pip install</code>. Copying <code>requirements.txt</code>, installing, and only then copying <code>src</code> rebuilds in 5 seconds unless dependencies change (commit 4). Multi-stage builds keep compilers out of the final image.</p>
<p><strong>Scheduling uses requests, not usage.</strong> Two executors requesting 14 GiB fill a 32 GiB node on paper, even if they use 12. Pods that fit nowhere stay <em>Pending</em> until capacity appears; the lab\'s autoscaler adds one node. Requests set too high waste money; set too low, nodes overcommit.</p>
<p><strong>Limits at run time.</strong> Memory over the limit means the kernel kills the container (OOMKilled, exit 137), often with nothing in the application log. CPU over the limit means throttling: the same work takes longer (40 minutes instead of 20).</p>''',
        'advanced': '''
<p><strong>QoS and eviction.</strong> Guaranteed: requests equal limits for CPU and memory. Burstable: some requests. BestEffort: none. Under node memory pressure, the kubelet ranks pods by whether their usage exceeds their requests, then by priority, then by how far over they are. BestEffort pods have zero requests, so they go first in practice. The lab\'s notebook is evicted and the Guaranteed executors survive. Give critical batch pods Guaranteed QoS and a priority class.</p>
<p><strong>JVM memory.</strong> A Spark executor\'s container needs heap plus off-heap overhead (network buffers, Python workers, native libraries). Spark on Kubernetes adds <code>spark.executor.memoryOverhead</code> (by default a share of executor memory) to the pod\'s request. Too little overhead gives OOM kills that look random.</p>
<p><strong>Right-sizing.</strong> Measure actual usage over several runs. Set memory request and limit equal, at the observed peak plus a margin. Set CPU requests near the typical use, and either no CPU limit or a generous one for batch, since throttling only slows work.</p>''',
        'architect': '''
<p><strong>When Kubernetes fits.</strong> Many small services and jobs, a platform team to run it, portability between clouds, or shared GPUs. For Spark-heavy batch, managed services (Databricks, EMR Serverless, EMR on EKS, Glue) remove the cluster operations. The lab\'s problems are exactly the ones they absorb.</p>
<p><strong>Images as artefacts.</strong> Build once in CI, tag with the commit and digest, scan for vulnerabilities, push to a registry such as Amazon ECR, and deploy by digest (chapter 2). Pin base images and dependency versions for reproducible builds.</p>
<p><strong>Batch patterns.</strong> Kubernetes Jobs with backoff limits and TTLs; CronJobs for schedules; namespaces and ResourceQuotas per team; node pools for memory-heavy work; spot nodes for retryable batch with Guaranteed pods on on-demand nodes.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'Layer order and rebuild time',
         'caption': 'From the lab: four later commits rebuild in 400 s or 116 s depending on order.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ly-t ly-d" class="dg">
<title id="ly-t">Dockerfile layer order</title>
<desc id="ly-d">Left: FROM, COPY everything, pip install, compile; any change rebuilds pip install: 400 seconds. Right: FROM, COPY requirements, pip install, COPY src, compile; code changes rebuild only the last two layers: 116 seconds.</desc>
<g class="dg-txt"><text x="20" y="25">COPY . first: 400 s</text><text x="340" y="25">requirements first: 116 s</text></g>
<rect class="dg-box" x="20" y="35" width="260" height="22"/><text class="dg-mut" x="28" y="51">FROM python:3.12-slim</text>
<rect class="dg-warn" x="20" y="60" width="260" height="22"/><text class="dg-mut" x="28" y="76">COPY . /app  (changes every commit)</text>
<rect class="dg-warn" x="20" y="85" width="260" height="22"/><text class="dg-mut" x="28" y="101">RUN pip install  (95 s, every time)</text>
<rect class="dg-warn" x="20" y="110" width="260" height="22"/><text class="dg-mut" x="28" y="126">RUN compileall</text>
<rect class="dg-box" x="340" y="35" width="280" height="22"/><text class="dg-mut" x="348" y="51">FROM python:3.12-slim</text>
<rect class="dg-box" x="340" y="60" width="280" height="22"/><text class="dg-mut" x="348" y="76">COPY requirements.txt  (cached)</text>
<rect class="dg-box" x="340" y="85" width="280" height="22"/><text class="dg-mut" x="348" y="101">RUN pip install  (cached)</text>
<rect class="dg-warn" x="340" y="110" width="280" height="22"/><text class="dg-mut" x="348" y="126">COPY src</text>
<rect class="dg-warn" x="340" y="135" width="280" height="22"/><text class="dg-mut" x="348" y="151">RUN compileall</text></svg>'''},
        {'id': 'node', 'title': 'Requests, usage and eviction on node-1',
         'caption': 'Pods request 28 GiB but use 33 GiB of 32; the BestEffort notebook is evicted.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="nd-t nd-d" class="dg">
<title id="nd-t">Node memory pressure</title>
<desc id="nd-d">Node-1 has 32 GiB. spark-exec-1 and spark-exec-2 request 14 GiB each and use 12 GiB each; the notebook requests nothing and uses 9 GiB. Total use 33 GiB triggers eviction of the notebook.</desc>
<rect class="dg-box" x="20" y="40" width="210" height="40"/><text class="dg-txt" x="30" y="65">spark-exec-1 12 GiB</text>
<rect class="dg-box" x="230" y="40" width="210" height="40"/><text class="dg-txt" x="240" y="65">spark-exec-2 12 GiB</text>
<rect class="dg-warn" x="440" y="40" width="160" height="40"/><text class="dg-txt" x="450" y="65">notebook 9 GiB</text>
<line class="dg-line" x1="580" y1="30" x2="580" y2="95"/><text class="dg-mut" x="520" y="110">32 GiB node</text>
<text class="dg-mut" x="20" y="130">Guaranteed, Guaranteed, BestEffort -> notebook evicted first</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare Dockerfile layer orders, then schedule, run and evict pods for a nightly batch.',
        'setup': '<p>Python 3.10 or later; standard library only. These are teaching models; Docker and a cluster are not needed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python k8s_lab.py</code>. Why does commit 4 rebuild <code>pip install</code> even with the good Dockerfile?',
            '<strong>Explain</strong> why load-shipments and dedupe-events were Pending although both nodes had free memory.',
            '<strong>Fix</strong> dedupe-events so it is not OOM-killed. What should its request and limit be?',
            '<strong>Give</strong> the notebook a 4 GiB request. Is it still evicted? Why?',
            '<strong>Remove</strong> the CPU limit from load-shipments. What happens to its runtime and to its neighbours?',
        ],
        'code': [
            tested('k8s.py: build cache, scheduler, limits, eviction, autoscaler', 'containers/k8s.py'),
            tested('k8s_lab.py', 'containers/k8s_lab.py', 'containers/k8s_lab'),
            tested('test_k8s.py', 'containers/test_k8s.py'),
        ],
        'verify': ul('Rebuild time for commits 2-5: 400 s against 116 s.', 'Two pods Pending; autoscaler adds 1 node.', 'load-shipments throttled to 40 min; dedupe-events OOMKilled; notebook evicted.'),
        'extend': ul('Add PriorityClass to the model and use it in eviction.', 'Model a multi-stage build and its final image size.'),
    },
    'scenarios': [
        {'id': 'sc-image', 'title': 'The four-minute rebuild', 'industry': 'Logistics', 'kind': 'Build speed', 'context': 'Loader image.', 'architecture': 'Docker builds in CI.', 'volume': '30 builds a day.',
         'problem': 'Slow builds.', 'symptoms': ul('pip install every build.'), 'impact': 'Slow feedback.',
         'investigation': ol('Build log cache misses.'), 'root_cause': 'COPY . before install.', 'mitigation': 'Reorder.',
         'solution': 'Dependencies first, multi-stage, pinned base image.',
         'steps': ol('Reorder.', 'Multi-stage.', 'Cache in CI.'),
         'code': snippet('Dockerfile (untested)', '''FROM python:3.12-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=build /install /usr/local
COPY src ./src
USER 10001
ENTRYPOINT ["python", "-m", "src.load"]''', 'text', 'untested'),
         'alternatives': ul('Prebuilt base image with dependencies.'), 'tradeoffs': 'Base image upkeep.', 'validation': 'Cache hit rate.', 'monitoring': 'Build time.',
         'interview': '"Put what changes least at the top of the Dockerfile."'},
        {'id': 'sc-oom', 'title': 'The job that died silently', 'industry': 'Logistics', 'kind': 'OOM kill', 'context': 'Dedupe job.', 'architecture': 'Kubernetes Job.', 'volume': '5 GiB working set.',
         'problem': 'Job restarts, no error.', 'symptoms': ul('Exit code 137.', 'Reason OOMKilled.'), 'impact': 'Late data.',
         'investigation': ol('kubectl describe pod.'), 'root_cause': 'Memory limit 3 GiB.', 'mitigation': 'Raised limit.',
         'solution': 'Measure peak, set request = limit with margin; alert on OOMKilled.',
         'steps': ol('Measure.', 'Right-size.', 'Alert.'),
         'code': snippet('Kubernetes Job (untested)', '''apiVersion: batch/v1
kind: Job
metadata: {name: dedupe-events, namespace: data-batch}
spec:
  backoffLimit: 2
  ttlSecondsAfterFinished: 86400
  template:
    spec:
      restartPolicy: Never
      priorityClassName: batch-critical
      containers:
        - name: dedupe
          image: 123456789012.dkr.ecr.eu-west-2.amazonaws.com/dedupe@sha256:<digest>
          resources:
            requests: {cpu: "1", memory: 6Gi}
            limits: {cpu: "1", memory: 6Gi}''', 'yaml', 'untested'),
         'alternatives': ul('Stream in smaller batches.'), 'tradeoffs': 'Larger nodes.', 'validation': 'Peak under limit.', 'monitoring': 'OOMKilled count.',
         'interview': '"Exit code 137 with an empty log is usually the memory limit."'},
        {'id': 'sc-spark', 'title': 'Spark executors on Kubernetes', 'industry': 'Logistics', 'kind': 'Sizing', 'context': 'Spark on EKS.', 'architecture': 'spark-submit to Kubernetes.', 'volume': '20 executors.',
         'problem': 'Random executor losses.', 'symptoms': ul('Executors OOMKilled.'), 'impact': 'Retries, late jobs.',
         'investigation': ol('Pod memory vs heap.'), 'root_cause': 'Overhead too small for PySpark workers.', 'mitigation': 'More overhead.',
         'solution': 'Size pod memory = heap + overhead; Guaranteed QoS; dedicated node pool.',
         'steps': ol('Measure.', 'Set overhead.', 'Node pool.'), 'code': snippet('spark-submit (untested)', '''spark-submit --master k8s://https://<api-server> --deploy-mode cluster \\
  --conf spark.executor.instances=20 \\
  --conf spark.executor.memory=10g \\
  --conf spark.executor.memoryOverhead=3g \\
  --conf spark.kubernetes.executor.request.cores=4 \\
  --conf spark.kubernetes.container.image=<registry>/spark-jobs@sha256:<digest> \\
  local:///opt/app/job.py''', 'bash', 'untested'),
         'alternatives': ul('EMR on EKS.', 'Databricks.'), 'tradeoffs': 'Cluster operations.', 'validation': 'No OOM over a week.', 'monitoring': 'Executor losses.',
         'interview': '"Pod memory is heap plus overhead."'},
    ],
    'questions': [
        Q(1, 'E', 'image', 'Conceptual', 'What is the difference between an image and a container?', 'Template and instance.', 'An image is a layered, read-only package; a container is a running instance of it.', 'Foundations.', 'Same thing.', 'Confusing them.', 'Template vs running.'),
        Q(2, 'E', 'request', 'Multiple choice', 'What does the scheduler use to place a pod?', 'Requests.', 'The pod\'s resource requests against each node\'s unreserved capacity.', 'Scheduling.', 'Actual usage.', 'Limits.', 'Requests.', '#concepts',
          options=['Resource requests', 'Actual usage', 'Limits only', 'Image size'], answer=0),
        Q(3, 'E', 'oom', 'Conceptual', 'What happens when a container exceeds its memory limit?', 'Killed.', 'It is OOM-killed (exit 137); the application may log nothing.', 'Limits.', 'Slowed down.', 'Looking only at app logs.', 'Killed.'),
        Q(4, 'E', 'cpu', 'Conceptual', 'What happens when a container exceeds its CPU limit?', 'Throttled.', 'It is throttled: it runs slower but is not killed.', 'Limits.', 'Killed.', 'Confusing CPU and memory.', 'Slowed.'),
        Q(5, 'I', 'order', 'Scenario', 'Every build reinstalls dependencies. Why, and how do you fix it?', 'Cache.', 'COPY . before pip install invalidates the install layer on any change; copy requirements first, install, then copy source.', 'Builds.', 'Bigger CI machines.', 'COPY . first.', 'Dependencies first.', '#lab'),
        Q(6, 'I', 'pending', 'Scenario', 'Pods are Pending though nodes show free memory. Why?', 'CPU or fit.', 'Another resource (CPU) is fully requested, or no single node has enough of both; the scheduler places by requests, per node.', 'Scheduling.', 'Bug.', 'Looking at memory only.', 'All requested resources.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function returning a pod\'s QoS class.', 'Rules.', "def qos(pod):\n    req, lim = pod.get('requests', {}), pod.get('limits', {})\n    if not req and not lim:\n        return 'BestEffort'\n    if lim and req == lim and set(lim) == {'cpu', 'memory'}:\n        return 'Guaranteed'\n    return 'Burstable'", 'QoS.', 'Priority classes.', 'Partial Guaranteed.', 'Requests equal limits.', '#lab',
          output="qos({'requests': {'cpu': 4, 'memory': 14336}, 'limits': {'cpu': 4, 'memory': 14336}}) -> 'Guaranteed'"),
        Q(8, 'I', 'evict', 'Scenario', 'Which pod is evicted first under node memory pressure?', 'Ranking.', 'Pods whose usage exceeds requests, then by priority; BestEffort pods (no requests) are first in practice.', 'Eviction.', 'Newest pod.', 'No requests on important pods.', 'Over-request first.', '#lab'),
        Q(9, 'A', 'jvm', 'Scenario', 'Spark executors are OOM-killed although heap is fine. Why?', 'Overhead.', 'Container memory must cover heap plus overhead (off-heap, Python workers, native buffers); raise memoryOverhead.', 'Spark.', 'More heap.', 'Ignoring overhead.', 'Heap plus overhead.', '#concepts'),
        Q(10, 'A', 'size', 'Scenario', 'How do you set requests and limits for a batch job?', 'Measure.', 'Measure peak memory over runs; memory request = limit at peak plus margin; CPU request near typical, CPU limit generous or absent.', 'Sizing.', 'Guess.', 'Copying defaults.', 'Measure then set.', '#concepts'),
        Q(11, 'A', 'when', 'Scenario', 'Kubernetes or a managed Spark service for nightly ETL?', 'Fit.', 'Managed (Databricks, EMR Serverless, Glue) unless you already run Kubernetes well and need portability or many small services.', 'Architecture.', 'Always Kubernetes.', 'Running clusters without a platform team.', 'Managed first.', '#concepts'),
        Q(12, 'A', 'digest', 'Scenario', 'Why deploy images by digest rather than tag?', 'Immutable.', 'Tags can move; a digest identifies exact bytes, so what was tested is what runs.', 'Delivery.', 'latest tag.', 'Mutable tags.', 'Digest.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Kestrel Freight\'s container platform for batch data jobs.', 'Components.', 'CI builds multi-stage images, scans and pushes to ECR by digest; namespaces and quotas per team; Jobs and CronJobs with backoff and TTL; Guaranteed QoS and priority for critical jobs; node pools (memory-heavy, spot for retryable); autoscaler; OOM and Pending alerts; managed Spark for heavy jobs.', 'Synthesis.', 'One namespace.', 'BestEffort everything.', 'Images, sizing, isolation.', '#concepts'),
        Q(14, 'X', 'spot', 'Open-ended', 'Should batch pods run on spot nodes?', 'Trade-off.', 'Retryable, idempotent jobs yes, with checkpoints; critical-path or long non-restartable jobs on on-demand nodes; spread executors to limit loss.', 'Cost.', 'Never.', 'Non-idempotent jobs on spot.', 'Idempotent ones.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which AWS options run containerised data jobs?', 'Stack.', 'Amazon EKS (with EMR on EKS for Spark), ECS with Fargate for simple jobs, AWS Batch for queued batch, ECR for images; Databricks or EMR Serverless when Spark is the main engine.', 'Tooling.', 'EC2 only.', 'Kubernetes for everything.', 'Match workload.', '#concepts'),
    ],
    'mistakes': [
        M('COPY . before installing', 'Simple.', 'Slow builds.', 'Dependencies first.', 'Tiny images.'),
        M('No requests', 'Easy.', 'Evicted first, noisy neighbours.', 'Set requests.', 'Throwaway pods.'),
        M('Memory limit below peak', 'Packing.', 'OOM kills.', 'Measure peak plus margin.', 'None.'),
        M('Kubernetes for everything', 'Uniform.', 'Operations burden.', 'Managed services where they fit.', 'Platform teams with scale.')],
    'decision': {'intro': 'Which setting for which goal?', 'rows': [
        ('Fast builds', 'Dependencies before source; multi-stage', 'Cache.'),
        ('Reliable placement', 'Accurate requests', 'Scheduler.'),
        ('No OOM kills', 'Memory request = limit at peak + margin', 'Kernel kill.'),
        ('Survive pressure', 'Guaranteed QoS and priority', 'Eviction order.')]},
    'assessment': {
        'quiz': [
            Z('Build', 'Rebuild time for commits 2-5 with good order?', ['116 s', '400 s', '5 s', '101 s'], 'Cache.'),
            Z('Pend', 'Pods Pending before autoscaling?', ['2', '0', '1', '4'], 'CPU full.'),
            Z('Nodes', 'Nodes added?', ['1', '2', '0', '3'], 'Autoscaler.'),
            Z('Thr', 'load-shipments runtime?', ['40 min', '20 min', 'OOMKilled', '10 min'], 'Throttled.'),
            Z('Oom', 'Which pod was OOMKilled?', ['dedupe-events', 'spark-exec-1', 'notebook', 'load-shipments'], 'Limit 3 GiB.'),
            Z('Evict', 'Evicted under pressure?', ['ad-hoc-notebook', 'spark-exec-1', 'spark-exec-2', 'none'], 'BestEffort.')],
        'assignment': '<p>For a containerised data job you know, write the Dockerfile layer plan, the requests and limits with how you measured them, the QoS and priority choice, and when you would move it to a managed service.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: image 2, sizing 3, QoS and priority 2, platform choice 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Layer order: least-changing first.', 'Scheduler uses requests.', 'Memory over limit: killed.', 'CPU over limit: throttled.', 'BestEffort evicted first.', 'Pod memory = heap + overhead.'],
        'terms': [('Layer', 'Cached build step.'), ('Request', 'Guaranteed share; used for placement.'), ('Limit', 'Cap enforced at run time.'), ('QoS class', 'Guaranteed, Burstable, BestEffort.'), ('OOMKilled', 'Killed for exceeding memory limit.')],
        'configs': [('requests/limits', 'pod spec', 'Resources'), ('spark.executor.memoryOverhead', 'Spark', 'Off-heap'), ('backoffLimit', 'Job spec', 'Retries')],
        'practices': ['Deploy by digest.', 'Scan images.', 'Alert on OOMKilled and Pending.', 'Quotas per namespace.'],
        'talking': ['Put what changes least at the top.', 'Exit 137 with an empty log is the memory limit.', 'Pod memory is heap plus overhead.']},
    'references': [
        {'title': 'Docker: build cache', 'url': 'https://docs.docker.com/build/cache/', 'version': 'current', 'note': 'Layer invalidation.'},
        {'title': 'Docker: multi-stage builds', 'url': 'https://docs.docker.com/build/building/multi-stage/', 'version': 'current', 'note': 'Smaller images.'},
        {'title': 'Kubernetes: resource management for pods and containers', 'url': 'https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/', 'version': 'current', 'note': 'Requests and limits.'},
        {'title': 'Kubernetes: pod quality of service classes', 'url': 'https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/', 'version': 'current', 'note': 'QoS.'},
        {'title': 'Kubernetes: node-pressure eviction', 'url': 'https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/', 'version': 'current', 'note': 'Eviction ranking.'},
        {'title': 'Apache Spark: running on Kubernetes', 'url': 'https://spark.apache.org/docs/latest/running-on-kubernetes.html', 'version': 'latest', 'note': 'Executor pods.'},
        {'title': 'Amazon EMR on EKS', 'url': 'https://docs.aws.amazon.com/emr/latest/EMR-on-EKS-DevelopmentGuide/emr-eks.html', 'version': 'current', 'note': 'Managed Spark on Kubernetes.'}],
}
