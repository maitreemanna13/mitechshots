"""AI Case Studies, part 2: multi-agent workflows, AI data governance, embedding pipelines, model gateway, content moderation.
Hypothetical designs with stated assumptions; Python examples run at build time (standard library only) and assert their results.
"""
from sysdesign.kit import chapter, case, p, h3, ul, ol, table, warn, py, untested, contract, arch

NOTE = p('A hypothetical design for interview practice and architecture study, not the architecture of any named company. Volumes, '
         'targets and prices are stated assumptions; replace them with your own numbers.')


# ------------------------------------------------------------------------------------------------ 7. Multi-agent workflow platform
def multi_agent():
    return chapter('sd-case-multi-agent', 'Case Study: Multi-Agent Workflow Platform', 'Expert', NOTE, case('magent',
        problem='An enterprise wants a platform on which teams build AI workflows that combine several agents and tools, for example "review a '
                'supplier contract": extract terms, check them against policy, look up the supplier\'s risk record, draft a summary and route it '
                'for approval. Design the shared platform, not one workflow.',
        clarify=ul('How many teams and workflows? Typical duration: seconds, minutes or days?', 'Which tools: internal APIs, documents, email, databases?',
                   'Which actions need human approval?', 'Which models are approved for which data classes?', 'Audit and retention requirements?',
                   'Do workflows need to survive deploys and restarts mid-run?'),
        functional=ul('Define workflows as graphs of agent and tool steps with typed inputs and outputs.', 'Register tools with schemas, owners and permission scopes.',
                      'Run workflows durably: pause for human approval, resume after restarts, retry failed steps.', 'Per-run budgets for steps, tokens, time and money.',
                      'Full trace of every model call, tool call and approval.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Durability', 'No run lost or duplicated across restarts and deploys'),
                            ('Safety', 'No side-effecting tool call without the configured approval'), ('Isolation', 'A workflow can only use the tools and data granted to it'),
                            ('Observability', 'Every run reconstructable from its trace')),
        assumptions=ul('200 workflows from 40 teams; 50,000 runs a day; a run averages 12 model calls and 8 tool calls.', 'About 5% of runs wait for a human approval for hours.',
                       'Average model call: 3,000 input and 400 output tokens.'),
        capacity=py('''
            runs = 50_000
            model_calls = runs * 12
            tool_calls = runs * 8
            tokens = model_calls * 3_400
            print(f"per day: {model_calls:,} model calls, {tool_calls:,} tool calls, {tokens / 1e9:.1f} B tokens")
            waiting = runs * 0.05
            print(f"runs parked waiting for approval at any time: ~{waiting:,.0f} -> state must live in a database, not in memory")
            events = runs * (12 + 8) * 2
            print(f"trace events per day: {events:,} (~{events * 2 / 1e6:.0f} GB at 2 KB each)")
            assert waiting > 1000
        '''),
        architecture=arch('Agent platform: a durable workflow engine runs graphs of agent and tool steps; a tool registry and policy service sit between agents and the world',
                          ('Build', 'Team -> Workflow definition: graph, agents, tools, budgets, approvals -> Review and evaluation suite -> Published version'),
                          ('Run', 'Trigger -> Workflow engine: durable state, retries -> Agent step: model via gateway -> Tool request -> Policy service: scopes, limits, approvals -> Tool adapters -> Systems'),
                          ('Oversight', 'Approval requests -> Approval inbox -> Engine resumes\nAll steps ~> Trace store ~> Evaluation, audit, cost reports')),
        api=contract('''
            POST /v1/workflows/contract-review/runs
            {"input": {"document_id": "doc-5521", "supplier_id": "S-1182"}, "idempotency_key": "ticket-88141"}
            202 Accepted {"run_id": "run-7f2", "status": "running"}

            GET  /v1/runs/run-7f2           -> {"status": "waiting_for_approval", "step": "send_to_legal", "cost_usd": 0.41}
            POST /v1/runs/run-7f2/approvals {"step": "send_to_legal", "decision": "approve", "by": "j.doe"}
        '''),
        data=table(('Store', 'Content'), ('Workflow registry', 'versioned graph definitions, owners, evaluation results'),
                   ('Run state', 'run id, current step, inputs and outputs per step, budgets used (event-sourced)'),
                   ('Tool registry', 'name, schema, owner, side effects, data classes, required approval'), ('Trace store', 'every model and tool call with inputs, outputs, cost; retention by data class')),
        components=[p('**Durable execution:** each step\'s result is recorded before the next starts, so a restart replays recorded results '
                      'instead of calling models or tools again. Tool calls with side effects carry idempotency keys.'),
                    p('**Policy between agents and tools:** agents request tool calls; the policy service checks the workflow\'s grants, '
                      'argument limits and approval rules, then calls the tool with the workflow\'s own credentials:'),
                    py('''
                        import json
                        GRANTS = {"contract-review": {"read_document": "read", "supplier_risk": "read", "send_to_legal": "write"}}

                        class Run:
                            def __init__(self, workflow, budget_usd):
                                self.workflow, self.budget, self.spent, self.log, self.done = workflow, budget_usd, 0.0, [], {}

                            def step(self, key, fn, cost):
                                if key in self.done:                          # replay after restart: no second call
                                    return self.done[key]
                                if self.spent + cost > self.budget:
                                    raise RuntimeError(f"budget exceeded at {key}")
                                self.spent += cost
                                self.done[key] = fn()
                                self.log.append(key)
                                return self.done[key]

                            def tool(self, name, approved=False):
                                kind = GRANTS[self.workflow].get(name)
                                if kind is None: return f"DENIED {name}: not granted"
                                if kind == "write" and not approved: return f"WAITING {name}: approval required"
                                return self.step(f"tool:{name}", lambda: f"{name} ok", cost=0.0)

                        run = Run("contract-review", budget_usd=1.00)
                        run.step("extract", lambda: {"term_months": 36, "liability_cap": "none"}, cost=0.12)
                        print(run.tool("read_document"), "|", run.tool("delete_document"), "|", run.tool("send_to_legal"))
                        run.step("extract", lambda: "SHOULD NOT RUN", cost=0.12)                 # simulated restart replays the record
                        print(run.tool("send_to_legal", approved=True), "| spent", run.spent, "| steps", run.log)
                        assert run.spent == 0.12 and run.done["extract"]["term_months"] == 36
                    '''),
                    p('**Agents as steps, not as the orchestrator:** the graph (code) decides the order; agents make bounded decisions inside '
                      'steps. A supervisor agent that picks the next step is allowed only where the graph marks it, with a step limit.'),
                    p('**Evaluation per workflow version:** scripted scenarios with expected trajectories and forbidden actions run before a '
                      'version is published (see agent evaluation in the Agentic AI guide).')],
        tech=table(('Layer', 'Options'), ('Durable execution', 'Temporal, AWS Step Functions, LangGraph with a database checkpointer'),
                   ('Tools', 'Internal APIs exposed through MCP servers or function adapters behind the policy service'),
                   ('Models', 'A model gateway with approved models per data class'), ('Tracing', 'OpenTelemetry-compatible tracing, MLflow tracing')),
        flow=ol('A procurement ticket starts a contract-review run with an idempotency key.', 'The extraction agent reads the document (allowed, read-only) and records terms.',
                'The policy agent compares terms with policy; the risk tool returns the supplier record.', 'The summary agent drafts a memo; the workflow requests approval to send it to legal.',
                'The engine parks the run; hours later an approver accepts; the run resumes and the tool sends the memo exactly once.'),
        scale=ul('Workers are stateless and scale on queue depth; parked runs cost only database rows.',
                 'Model capacity is shared through the gateway with per-team quotas; tool adapters have their own rate limits to protect downstream systems.'),
        failures=table(('Failure', 'Handling'), ('Worker crash mid-run', 'Another worker resumes from the last recorded step'),
                       ('Tool times out', 'Retry with the same idempotency key; after N attempts, fail the step and alert the owner'),
                       ('Agent loops', 'Step and budget limits end the run with a clear status'),
                       ('Injected instructions in a document', 'Tools are granted per workflow, writes need approval, and the approver sees the exact action')),
        correctness=ul('Exactly-once side effects through idempotency keys; deterministic replay of recorded step results.',
                       'Workflow versions pinned per run, so a run started on v3 finishes on v3.'),
        security=ul('Each workflow has its own identity and tool grants; tools act with the least privilege; approval rules per tool.',
                    'Traces hold sensitive data: access control and retention follow the highest data class in the run.'),
        observability=ul('Runs by status, step latency, approvals waiting and their age, cost per run, budget exhaustion, tool error rates, policy denials (an early warning of injection or bugs).'),
        dr=p('Run state in a replicated database; the engine can resume in another region from the replicated state; tool side effects are '
             'protected by idempotency keys during failover.'),
        cost=p('Model tokens dominate: budgets per run, smaller models for routine steps, caching of document extraction, and workflow-level cost reports to owners.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Control flow', 'An autonomous supervisor agent', 'A graph with agent steps', 'Graph: testable and auditable; supervisors only where marked'),
                        ('Tool access', 'Agents call tools directly', 'Through a policy service', 'Policy service: one place to enforce grants and approvals')),
        follow=[('Why not let one powerful agent do the whole contract review?', 'Harder to test, audit and bound; the graph makes each decision visible and lets each step use the smallest model and tools it needs.'),
                ('How do you avoid sending the memo twice after a crash?', 'The send tool takes an idempotency key derived from the run and step; replays return the recorded result.'),
                ('How do you roll out a new workflow version?', 'Run its scenario suite, shadow it on recent inputs, then route new runs to it while old runs finish on their version.'),
                ('An agent keeps getting denied a tool. What does it tell you?', 'A bug in the workflow definition, a missing grant, or an injection attempt; denials are monitored and investigated.'),
                ('How do agents talk to each other safely?', 'Through the engine with typed messages recorded in the trace, not free-form channels; each agent keeps its own permissions.')],
        principal=ul('A platform team owns the engine, policy service and evaluation tooling; domain teams own workflows, tools and their evaluation sets.',
                     'Governance: a risk tier per workflow decides required approvals, evaluation depth and review before publishing.'),
        summary=p('Workflows are versioned graphs run by a durable engine that records each step, so runs survive restarts and side effects '
                  'happen once. Agents make bounded decisions inside steps; every tool call passes a policy service that enforces per-workflow '
                  'grants, limits and human approvals. Budgets cap cost, and traces plus scenario suites make every version testable and auditable.')))


# ------------------------------------------------------------------------------------------------ 8. AI-powered data governance platform
def governance():
    return chapter('sd-case-ai-governance', 'Case Study: AI-Powered Data Governance Platform', 'Expert', NOTE, case('aigov',
        problem='A bank has 80,000 tables across a lakehouse and several warehouses. Design a platform that classifies columns containing personal '
                'or sensitive data, documents tables automatically, tracks lineage, and applies access policies from the classifications.',
        clarify=ul('Which data classes (PII, financial, health) and which regulations?', 'Can sample data be read for classification, and by what identity?',
                   'Who confirms classifications: data owners or stewards?', 'Must policies (masking, row filters) be applied automatically?',
                   'How fast must new tables be classified?', 'Can an external model see sample values?'),
        functional=ul('Scan new and changed tables; classify each column with a class and confidence.', 'Generate table and column descriptions for owners to approve.',
                      'Propagate classifications through lineage to derived tables.', 'Apply tag-based masking and access policies; report coverage.',
                      'Review queue for owners; audit trail of every decision.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Recall for sensitive classes', 'Very high: a missed PII column is the costly error'),
                            ('Freshness', 'New tables classified within 24 hours; before they are shared'), ('Safety', 'Sample values never leave the controlled environment'),
                            ('Auditability', 'Every tag traceable to evidence and approver')),
        assumptions=ul('80,000 tables, 1.6 million columns; 2,000 new or changed tables a day.', 'A sample of 1,000 values per column is enough to classify.',
                       'Stewards can review about 300 columns a day each.'),
        capacity=py('''
            columns, daily_tables, cols_per_table = 1_600_000, 2_000, 20
            daily_columns = daily_tables * cols_per_table
            print(f"initial backlog {columns:,} columns; steady state {daily_columns:,} columns/day")
            for auto_rate in (0.70, 0.90):
                review = daily_columns * (1 - auto_rate)
                print(f"auto-confirmed {auto_rate:.0%}: {review:,.0f} columns/day for review -> {review / 300:.0f} stewards")
            assert daily_columns * 0.1 / 300 < 20
        '''),
        architecture=arch('Governance platform: scanners classify in place, lineage propagates tags, owners confirm, the catalogue enforces policies from tags',
                          ('Discover', 'Catalogue change events ~> Scanner jobs inside each data platform -> Profile: names, types, sampled values'),
                          ('Classify', 'Profile -> Rules: patterns, checksums, dictionaries -> Model: column-name and context classifier -> Score and evidence'),
                          ('Decide and enforce', 'Score -> Auto-tag if confident, else Steward review -> Tags in catalogue -> Policies: masking, row filters\nLineage graph -> Propagate tags to derived columns')),
        api=contract('''
            GET /v1/columns/finance.payments.card_no/classification
            {"class": "PAYMENT_CARD", "confidence": 0.99, "status": "auto_confirmed",
             "evidence": {"pattern_match_rate": 0.97, "luhn_valid_rate": 0.96, "name_signal": "card_no"},
             "policy": "mask_all_but_last4", "propagated_to": ["finance_marts.daily_payments.card_no"]}
        '''),
        data=table(('Store', 'Content'), ('Catalogue', 'tables, columns, owners, tags, descriptions (system of record for policies)'),
                   ('Classification results', 'column, class, confidence, evidence (aggregates only, never raw samples), model version, status'),
                   ('Lineage graph', 'column-level edges from query logs and pipeline metadata'), ('Audit log', 'who confirmed or changed which tag, when')),
        components=[p('**Classify where the data lives:** scanners run inside each platform with a read-only identity and send back only '
                      'aggregate evidence (match rates, value lengths), never the values themselves.'),
                    p('**Signals combined:** value patterns with validation (checksums, formats), column names and comments, and neighbouring '
                      'columns. Each signal alone is weak; together they are reliable:'),
                    py('''
                        import re

                        def luhn(s):
                            d = [int(c) for c in s][::-1]
                            return sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(d)) % 10 == 0

                        def classify(name, values):
                            vals = [v for v in values if v]
                            email = sum(bool(re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[a-z]{2,}", v, re.I)) for v in vals) / len(vals)
                            digits = [re.sub(r"\\D", "", v) for v in vals]
                            card = sum(13 <= len(d) <= 19 and luhn(d) for d in digits) / len(vals)
                            name_hint = any(k in name.lower() for k in ("card", "pan", "email", "mail"))
                            if card > 0.9: return "PAYMENT_CARD", round(min(1, card + 0.05 * name_hint), 2)
                            if email > 0.9: return "EMAIL", round(min(1, email + 0.05 * name_hint), 2)
                            if name_hint: return "REVIEW", 0.5                   # the name suggests PII but values disagree
                            return "NONE", round(1 - max(card, email), 2)

                        cols = {"card_no": ["4111 1111 1111 1111", "5500 0000 0000 0004", "3782 822463 10005"],
                                "contact": ["a.b@example.com", "x@corp.example", "q@mail.example"],
                                "order_ref": ["4111111111111112", "1234567890123456", "9999999999999999"],
                                "email_opt_in": ["Y", "N", "Y"]}
                        for col, vals in cols.items():
                            print(f"{col:<13} {classify(col, vals)}")
                        assert classify("order_ref", cols["order_ref"])[0] == "NONE"
                        assert classify("email_opt_in", cols["email_opt_in"])[0] == "REVIEW"
                    ''', 'Order references that look like card numbers fail the checksum; a column named like PII with non-PII values goes to review.'),
                    p('**Lineage propagation:** a column derived from a PAYMENT_CARD column inherits the tag unless a known transformation (hashing, '
                      'aggregation) removes the risk, which a steward confirms.'),
                    p('**Generated documentation:** an LLM drafts table and column descriptions from names, types, lineage and aggregate profiles '
                      '(not raw values); owners approve or edit before they are published.')],
        tech=table(('Layer', 'Options'), ('Catalogue and policies', 'Unity Catalog tags with row filters and column masks, AWS Lake Formation tag-based access, other catalogues'),
                   ('Scanning', 'Spark or SQL jobs inside each platform'), ('Lineage', 'Catalogue lineage from query logs, OpenLineage events from pipelines'),
                   ('Models', 'Rules plus a small classifier; an LLM for descriptions, within data policies')),
        flow=ol('A new table finance.payments lands; a change event schedules a scan.', 'The scanner samples values in place and computes evidence; card_no matches card patterns with valid checksums.',
                'The column is auto-tagged PAYMENT_CARD; the masking policy applies immediately.', 'Lineage tags the derived mart column; a steward confirms the hashed copy as safe.',
                'An LLM drafts descriptions; the owner approves them.'),
        scale=ul('The initial backlog is a batch job spread across platforms; steady state is driven by change events.',
                 'Review load is the bottleneck: auto-confirm only high-confidence results and prioritise review by exposure (who can query the table).'),
        failures=table(('Failure', 'Handling'), ('Scanner cannot access a table', 'Mark as unclassified; unclassified tables are not shareable by policy'),
                       ('False negative (missed PII)', 'Sampling audits, user reports and periodic rescans with improved rules'),
                       ('Tag removed by mistake', 'Audit log and approval required to remove sensitive tags')),
        correctness=ul('Precision and recall per class measured on a labelled set of columns, weighted towards recall for sensitive classes.',
                       'Policies are applied from tags in the catalogue, so enforcement does not depend on the classifier being online.'),
        security=ul('Raw samples never leave the platform; the classifier sees aggregates; external models only see metadata if policy allows.',
                    'Separation of duties: the platform proposes, owners and stewards approve sensitive changes.'),
        observability=ul('Coverage (share of tables classified), review backlog and age, precision and recall per class, policy coverage on sensitive columns, unclassified tables in use.'),
        dr=p('Tags and policies live in the catalogue, which is backed up and replicated; classification results can be recomputed.'),
        cost=p('Scanning cost is bounded by sampling; reviewer time is the real cost, so improving precision at the same recall reduces it most.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Default for unclassified data', 'Open until classified', 'Restricted until classified', 'Restricted: the safe failure mode'),
                        ('Classifier', 'LLM on sample values', 'Rules + small model on aggregates', 'Rules and aggregates: no raw data leaves, cheaper, explainable')),
        follow=[('How do you measure recall if you do not know where all the PII is?', 'Label a stratified random sample of columns, seed known PII columns, and track misses found by audits.'),
                ('A column is named ssn but contains random IDs. What happens?', 'Values contradict the name, so it goes to review instead of being auto-tagged.'),
                ('How do you handle free-text columns with occasional PII?', 'Classify as possibly containing PII based on match rate, apply masking or redaction, and alert owners.'),
                ('Why use lineage?', 'Copies and derived tables inherit sensitivity; without lineage, PII spreads untagged.'),
                ('Would you send sample values to an external LLM to classify?', 'Not for sensitive platforms: aggregates and metadata are usually enough, and policies may forbid it.')],
        principal=ul('Make classification part of the platform contract: no table is shareable without a classification and an owner.',
                     'Report risk in business terms (sensitive columns exposed to how many people) to prioritise work.'),
        summary=p('Scanners run inside each platform, sample values in place and return aggregate evidence; rules with checksums, column names '
                  'and a small model classify columns, auto-tagging confident results and queueing the rest for stewards. Lineage propagates '
                  'tags to derived data, and the catalogue enforces masking and access from tags, with unclassified data restricted by default.')))


# ------------------------------------------------------------------------------------------------ 9. Large-scale embedding generation pipeline
def embeddings():
    return chapter('sd-case-embedding-pipeline', 'Case Study: Large-Scale Embedding Generation Pipeline', 'Expert', NOTE, case('embpipe',
        problem='A company needs embeddings for 2 billion text chunks (documents, products, tickets) for search and RAG, kept up to date as content '
                'changes, and must be able to re-embed everything when it adopts a better embedding model.',
        clarify=ul('Total volume and daily change rate?', 'Freshness target for changed content?', 'Self-hosted embedding model or an API, and why?',
                   'How often will the embedding model change?', 'Which consumers read the vectors, and do they need the old and new model at once?',
                   'Budget for a full re-embed?'),
        functional=ul('Embed new and changed chunks incrementally; delete vectors for deleted content.', 'Full re-embed with a new model into a parallel index, then switch.',
                      'Record the model version with every vector.', 'Expose vectors to indexes and offline consumers.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Freshness', 'Changed content embedded within 15 minutes P95'), ('Backfill', 'Full re-embed within 7 days'),
                            ('Correctness', 'No vector from model A compared with a query from model B'), ('Cost', 'Within the agreed GPU budget')),
        assumptions=ul('2 billion chunks of 256 tokens on average; 1% change daily.', 'One GPU embeds about 600 chunks of this length per second with a mid-size embedding model (an assumed load-test figure).',
                       '1,024-dimension vectors.'),
        capacity=py('''
            chunks, tokens, dim = 2e9, 256, 1024
            per_gpu = 600
            gpu_hours = chunks / per_gpu / 3600
            print(f"full re-embed: {gpu_hours:,.0f} GPU-hours -> {gpu_hours / (7 * 24):.0f} GPUs for 7 days")
            daily = chunks * 0.01
            print(f"daily changes: {daily / 1e6:.0f} M chunks -> {daily / per_gpu / 3600:.1f} GPU-hours per day")
            fp32_tb = chunks * dim * 4 / 1e12
            int8_tb = chunks * dim / 1e12
            print(f"storage: {fp32_tb:.1f} TB as float32, {int8_tb:.1f} TB as int8")
            assert 1 < gpu_hours / (7 * 24) < 1000
        ''', 'Throughput per GPU is an assumption; measure with your model, sequence length and batch size.'),
        architecture=arch('Embedding pipeline: change data drives incremental embedding; content hashes skip unchanged chunks; versioned vector tables feed indexes',
                          ('Changes', 'Source systems ~> Change events ~> Chunker: split, normalise, hash -> Skip if hash and model unchanged'),
                          ('Embed', 'Chunk queue ~> GPU workers: dynamic batching by length -> Vector table: chunk id, hash, model version, vector'),
                          ('Serve', 'Vector table ~> Index builders -> Search indexes per model version -> Alias switch\nVector table -> Offline consumers')),
        api=p('Internal APIs: an event contract for changed content (id, text location, operation, version), and a table contract for vectors '
              '(chunk_id, content_hash, model_version, vector, created_at). Consumers query by model version.'),
        data=table(('Store', 'Content', 'Notes'), ('Chunk table', 'chunk id, source id, text, content hash', 'Deterministic chunking so ids are stable'),
                   ('Vector table', 'chunk id, content hash, model version, vector', 'Partitioned by model version; Delta or Parquet'),
                   ('Index per model version', 'ANN index built from the vector table', 'Aliased as current')),
        components=[p('**Idempotent, incremental work:** a chunk is embedded only if its (content hash, model version) pair has no vector yet, '
                      'so replays and duplicate events cost nothing:'),
                    py('''
                        import hashlib
                        store = {}                                    # (chunk_id, model) -> (hash, vector)
                        calls = {"n": 0}

                        def embed(text):                              # stands in for a GPU batch call
                            calls["n"] += 1
                            return [len(text) % 7, text.count(" ")]

                        def upsert(chunk_id, text, model):
                            h = hashlib.sha256(text.encode()).hexdigest()[:12]
                            current = store.get((chunk_id, model))
                            if current and current[0] == h:
                                return "skip"
                            store[(chunk_id, model)] = (h, embed(text))
                            return "embedded"

                        events = [("c1", "refund within 30 days"), ("c2", "laptop policy"), ("c1", "refund within 30 days"),   # duplicate event
                                  ("c2", "laptop policy, updated"), ("c1", "refund within 30 days")]
                        print([upsert(cid, text, "emb-v1") for cid, text in events])
                        print("model calls:", calls["n"])
                        print("re-embed with emb-v2:", [upsert(cid, text, "emb-v2") for cid, text in [("c1", "refund within 30 days")]])
                        assert calls["n"] == 3 + 1
                    '''),
                    p('**Throughput:** batch by similar length to avoid padding waste, keep GPUs fed with a prefetching loader, and run the '
                      'tokenizer on CPUs in parallel.'),
                    p('**Model migration:** a new model writes to a new version partition; a new index is built; retrieval quality is compared on '
                      'the evaluation set; the alias switches only when the new index is complete. Queries must be embedded with the same model '
                      'as the index they search.')],
        tech=table(('Layer', 'Options'), ('Events and queues', 'Kafka, Kinesis, cloud queues'), ('Embedding', 'Open-weights embedding models on GPU workers, or an embedding API for smaller volumes'),
                   ('Storage', 'Lakehouse tables (Delta, Iceberg) for vectors'), ('Orchestration', 'Spark or Ray for backfills; streaming workers for incremental updates')),
        flow=ol('A product description changes; the change event reaches the chunker.', 'Two of five chunks have new hashes; only those are queued.',
                'GPU workers embed them in a batch and write rows with the model version.', 'The index builder applies the updates; the product is searchable with new text in minutes.'),
        scale=ul('10x content: more GPU workers; compressed vectors (int8 or product quantisation) for storage and indexes.',
                 'Backfills run at low priority on spare or spot capacity and checkpoint progress by partition.'),
        failures=table(('Failure', 'Handling'), ('GPU worker dies mid-batch', 'Messages are not acknowledged until vectors are written; another worker retries'),
                       ('Mixed model versions in one index', 'Prevented by design: indexes are built per version and queries carry the version'),
                       ('Poison input (huge or binary text)', 'Validation at the chunker; size limits; dead-letter queue')),
        correctness=ul('Deterministic chunking and content hashes make the pipeline idempotent; daily reconciliation compares source ids with vector ids to find gaps and orphans.'),
        security=ul('Vectors can leak information about their text: they inherit the source\'s access controls and deletion obligations.',
                    'Deleting content deletes its chunks and vectors in every version.'),
        observability=ul('Embedding lag, queue depth, chunks per second per GPU, skip rate (hash hits), reconciliation gaps, backfill progress, cost per million chunks.'),
        dr=p('Vector tables in replicated storage; indexes rebuildable from them without re-embedding; the chunk table allows a full re-embed if vectors are lost.'),
        cost=p('Skip unchanged chunks, pick the smallest embedding model that meets retrieval targets, compress vectors, and run backfills on cheaper capacity.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Embedding source', 'API per call', 'Self-hosted GPUs', 'Self-hosted at billions of chunks; APIs for small or spiky workloads'),
                        ('Model change', 'Re-embed in place', 'Parallel versioned index then switch', 'Parallel: no mixed-version index, instant rollback')),
        follow=[('Why not update vectors in place when you change models?', 'The index would mix incompatible vector spaces until the update finished, and rollback would be impossible.'),
                ('How do you know re-embedding was worth it?', 'Compare retrieval recall and nDCG of the old and new index on the labelled evaluation set before switching.'),
                ('How do you handle deletes?', 'Delete events remove chunks and vectors from every version and index; reconciliation catches misses.'),
                ('Throughput is half the expected value. Why?', 'Padding from mixed lengths, a CPU tokenizer bottleneck, small batches, or slow writes; profile each stage.'),
                ('Can you embed with a smaller model for queries?', 'Only if the models were trained to share a space; otherwise queries and documents must use the same model.')],
        principal=ul('One shared embedding platform and vector table format for search, RAG and recommendations, with a model upgrade calendar.'),
        summary=p('Changes flow through deterministic chunking with content hashes, so only new or changed chunks are embedded, idempotently, '
                  'on GPU workers that batch by length. Vectors are stored with their model version; each version gets its own index, and '
                  'model migrations re-embed into a parallel index that is evaluated and switched atomically.')))


# ------------------------------------------------------------------------------------------------ 10. AI model gateway and routing platform
def gateway():
    return chapter('sd-case-model-gateway', 'Case Study: AI Model Gateway and Routing Platform', 'Expert', NOTE, case('gateway',
        problem='Fifty internal teams call several hosted and self-hosted LLMs directly, each with its own keys, retries and logging. Design a gateway '
                'that gives them one API, routes to the right model, fails over between providers, enforces budgets and data policies, and '
                'reports cost per team.',
        clarify=ul('Which providers and models, and their contractual data terms?', 'Traffic volume and streaming share?', 'Who decides model choice: the caller or the gateway?',
                   'Data classes and which models may receive them?', 'Latency overhead allowed for the gateway?', 'Is response caching acceptable?'),
        functional=ul('One API (chat, embeddings) across providers, with streaming.', 'Virtual keys per team with budgets and rate limits.',
                      'Routing: explicit model, or a policy (cheapest model meeting a quality tier).', 'Fail-over and retries across providers or regions.',
                      'Data policy checks (for example no restricted data to external providers) and logging per policy.', 'Usage and cost reporting.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Overhead', 'Under 20 ms P95 added latency, excluding the model'), ('Availability', '99.99% for the gateway itself'),
                            ('Policy correctness', 'Restricted data never reaches a disallowed model'), ('Accounting', 'Cost per team within 1% of provider invoices')),
        assumptions=ul('3,000 requests per second at peak, 70% streamed.', 'Four providers or deployments, each with occasional outages and rate limits.',
                       'Prices per million tokens differ by model; figures below are placeholders.'),
        capacity=py('''
            peak_rps, stream_share, avg_stream_s = 3_000, 0.7, 12
            open_streams = peak_rps * stream_share * avg_stream_s
            print(f"concurrent open streams at peak: {open_streams:,.0f} -> async I/O, connection pooling, horizontal scaling")
            per_node = 5_000
            print(f"gateway nodes at 5,000 streams each, plus N+2: {int(-(-open_streams // per_node)) + 2}")
            assert open_streams > 20_000
        '''),
        architecture=arch('Model gateway: authenticate, apply policy, route with health and cost awareness, stream through, meter everything',
                          ('Request path', 'Team service -> Gateway: virtual key, rate limit, budget -> Policy: data class, allowed models -> Router: health, cost, tier -> Provider adapter -> Model'),
                          ('Reliability', 'Router -> Health tracker: errors, latency, rate-limit signals -> Circuit breakers\nRouter -> Fallback chain per tier'),
                          ('Accounting', 'Responses ~> Usage events ~> Ledger: tokens, cost per team ~> Reports, alerts')),
        api=contract('''
            POST /v1/chat/completions
            Authorization: Bearer vk_team_search_...
            X-Data-Class: internal
            {"model": "tier:standard", "messages": [...], "stream": true, "metadata": {"feature": "query-rewrite"}}

            Response headers: X-Model-Used: provider-b/model-m, X-Cost-Usd: 0.00042, X-Fallback: false
        '''),
        data=table(('Store', 'Content'), ('Key and policy store', 'virtual keys, team, budgets, allowed data classes and models'),
                   ('Model catalogue', 'models, providers, prices, context limits, data terms, quality tier, region'),
                   ('Usage ledger', 'request id, team, model, tokens, cost, latency, fallback flag'), ('Cache (optional)', 'exact-match responses for deterministic requests')),
        components=[p('**Routing with health:** each provider deployment has a circuit breaker fed by error rates, timeouts and rate-limit '
                      'responses. A tier maps to an ordered list of acceptable models; the router takes the first healthy one the policy allows:'),
                    py('''
                        class Breaker:
                            def __init__(self, threshold=3, cooldown=30):
                                self.fail, self.threshold, self.cooldown, self.open_until = 0, threshold, cooldown, -1
                            def ok(self, now): return now >= self.open_until
                            def record(self, success, now):
                                self.fail = 0 if success else self.fail + 1
                                if self.fail >= self.threshold:
                                    self.open_until, self.fail = now + self.cooldown, 0

                        CATALOGUE = {"a/large": {"external": True}, "b/large": {"external": True}, "self/medium": {"external": False}}
                        TIERS = {"standard": ["a/large", "b/large", "self/medium"]}
                        breakers = {m: Breaker() for m in CATALOGUE}

                        def route(tier, data_class, now):
                            for m in TIERS[tier]:
                                if data_class == "restricted" and CATALOGUE[m]["external"]:
                                    continue                                       # policy before health
                                if breakers[m].ok(now):
                                    return m
                            return None

                        for t in range(3):
                            breakers["a/large"].record(False, now=t)               # provider A starts failing
                        print("internal data, t=5: ", route("standard", "internal", 5))
                        print("restricted data:    ", route("standard", "restricted", 5))
                        print("internal data, t=40:", route("standard", "internal", 40))     # breaker half-opens after cooldown
                        assert route("standard", "restricted", 5) == "self/medium"
                    '''),
                    p('**Retries without duplicates:** retry only before any token has been streamed to the caller; after that, fail the stream and '
                      'let the caller decide. Budgets are checked before the call (estimated) and settled after (actual tokens).'),
                    p('**Policy:** the caller declares the data class (and scanners can verify it); restricted data goes only to models with '
                      'approved data terms or self-hosted ones; logging of prompts follows the data class.')],
        tech=table(('Layer', 'Options'), ('Gateway', 'Open-source LLM gateways and proxies, cloud API gateways with custom routing, Databricks AI Gateway'),
                   ('State', 'Redis for rate limits and budgets; a relational store for keys and catalogue'), ('Ledger', 'A stream into a warehouse for reporting')),
        flow=ol('The search team asks for tier standard with internal data.', 'The gateway checks the key, rate limit and budget, then the data policy.',
                'Provider A\'s breaker is open after timeouts, so the router picks provider B.', 'Tokens stream through; usage and cost are written to the ledger with fallback=true.'),
        scale=ul('Stateless nodes with async I/O scale horizontally; rate-limit and budget state in a fast shared store with local caching.',
                 'Regional gateways near callers and providers; the catalogue is replicated.'),
        failures=table(('Failure', 'Handling'), ('Provider outage', 'Breakers open; traffic moves to the next allowed model; alerts to owners'),
                       ('Gateway node failure', 'Load balancer removes it; in-flight streams fail and clients retry'),
                       ('Budget store unavailable', 'Fail open for a short window with local counters, or fail closed for strict tiers, by policy'),
                       ('Price change', 'Catalogue update; the ledger stores the price used per request')),
        correctness=ul('Daily reconciliation of the ledger with provider invoices; fallback responses flagged so quality monitoring can separate them.'),
        security=ul('Provider keys live only in the gateway; teams hold revocable virtual keys.', 'Data policy enforced centrally; audit log of policy decisions.',
                    'Prompts are not logged for restricted classes; logs that are kept have retention limits.'),
        observability=ul('Per model: latency, time to first token, errors, rate limits, breaker state; per team: spend against budget, fallback share, rejected requests by reason.'),
        dr=p('Active-active gateways in two regions; providers in multiple regions where contracts allow; configuration in version control and replicated stores.'),
        cost=p('The gateway makes cost visible per team and feature, enables routing to cheaper models by tier and caching, and stops runaway spend with budgets.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Who picks the model', 'Caller names a model', 'Caller names a tier', 'Both: explicit models for tested features, tiers for flexibility'),
                        ('Retries', 'Retry anywhere', 'Retry only before streaming starts', 'Before streaming: avoids duplicated partial output')),
        follow=[('Fallback to a different model changes answer quality. Is that acceptable?', 'Only within a tier whose models passed the feature\'s evaluation; otherwise fail clearly.'),
                ('How do you keep the gateway from becoming a bottleneck?', 'Stateless async nodes, local caches for keys and catalogue, and a fast shared store only for counters.'),
                ('A team overspends in one night. How do you prevent it?', 'Hard daily budgets, alerts at thresholds, and per-feature limits in the metadata.'),
                ('How do you add a new provider?', 'Adapter, catalogue entry with data terms and prices, evaluation per tier, then add it to tier lists.'),
                ('What do you cache?', 'Only deterministic requests (temperature 0) with identical inputs, keyed per team and data class, with short TTLs.')],
        principal=ul('The gateway as the control point for AI usage: cost, data policy, model lifecycle and vendor negotiation backed by real usage data.'),
        summary=p('One gateway authenticates teams with virtual keys, checks budgets and data policy, and routes each request by tier to the '
                  'first healthy allowed model using circuit breakers, retrying only before streaming starts. Every request is metered into a '
                  'ledger reconciled with provider invoices, giving cost per team and a single place to enforce data rules.')))


# ------------------------------------------------------------------------------------------------ 11. Real-time content moderation
def moderation():
    return chapter('sd-case-content-moderation', 'Case Study: Real-Time Content Moderation Platform', 'Expert', NOTE, case('moderation',
        problem='A social platform receives 50 million posts and comments a day (text and images). Design moderation that blocks clearly violating '
                'content before it is shown, sends borderline content to human reviewers, and handles appeals, across many languages.',
        clarify=ul('Policy categories and severity (spam, harassment, violence, illegal content)?', 'Latency budget before a post appears?',
                   'Human review capacity and languages?', 'Legal obligations: reporting, takedown deadlines, transparency reports?', 'Appeals process?',
                   'How fast do new abuse patterns appear?'),
        functional=ul('Score every post against policy categories before publication.', 'Block, allow, or allow with reduced distribution, by category thresholds.',
                      'Queue borderline items for human review, prioritised by severity and reach.', 'Appeals with a second review.', 'User reports feed review and training.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Latency', 'Decision within 300 ms P95 before publishing'), ('Severe harm', 'Very high recall for the most severe categories'),
                            ('False positives', 'Low block rate on legitimate posts, measured by appeal outcomes and audits'), ('Review SLA', 'High-severity reports reviewed within 1 hour')),
        assumptions=ul('50 million items a day, peak 3x average; 20% contain images.', 'About 1% violate some policy; reviewers handle 200 text items or 100 image items a day each.'),
        capacity=py('''
            items = 50e6
            peak = items / 86400 * 3
            print(f"peak {peak:,.0f} items/s")
            for review_share in (0.002, 0.005, 0.01):
                reviews = items * review_share
                print(f"review {review_share:.1%} of items: {reviews:,.0f}/day -> ~{reviews / 170:,.0f} reviewers")
            assert peak > 1000
        '''),
        architecture=arch('Moderation: fast classifiers decide most items before publication; humans review the uncertain and the reported; decisions train the models',
                          ('Inline (before publish)', 'Post -> Moderation API -> Hash match: known bad content -> Text and image classifiers -> Policy engine: thresholds per category -> Allow / limit / block'),
                          ('Review', 'Borderline, reports ~> Priority queue: severity x reach -> Reviewer tools -> Decision -> Enforcement and notifications'),
                          ('Learning', 'Decisions, appeals ~> Labelled data ~> Retraining and threshold tuning -> Classifiers\nNew abuse trends ~> Rules and hash lists')),
        api=contract('''
            POST /v1/moderate
            {"item_id": "p-99812", "author_id": "u-123", "text": "...", "image_urls": [...], "surface": "comment", "language": "auto"}

            200 OK
            {"decision": "limit", "categories": {"harassment": 0.71, "spam": 0.04}, "policy_version": "2026-12-01",
             "review_ticket": "r-5561"}
        '''),
        data=table(('Store', 'Content'), ('Hash lists', 'perceptual hashes of known violating images; text fingerprints of spam campaigns'),
                   ('Decisions', 'item, scores, policy version, decision, reviewer, appeal outcome'), ('Labelled data', 'reviewed items with categories, by language'),
                   ('Policy config', 'categories, thresholds, actions per surface and region, versioned')),
        components=[p('**Layered detection:** exact and perceptual hash matching catches known content cheaply; small fast classifiers score '
                      'every item; larger models or LLMs run only on uncertain items or reported ones, where latency matters less.'),
                    p('**Thresholds per category** come from precision and recall on labelled data, with different costs for each mistake: a '
                      'missed severe item costs far more than a wrongly limited spam post. Choosing a threshold by expected cost:'),
                    py('''
                        import random
                        random.seed(4)
                        # labelled validation scores for one category: violating items score higher on average
                        data = [(min(1, max(0, random.gauss(0.8, 0.12))), 1) for _ in range(300)] + \\
                               [(min(1, max(0, random.gauss(0.3, 0.15))), 0) for _ in range(2700)]

                        def at(threshold):
                            tp = sum(1 for s, y in data if s >= threshold and y)
                            fp = sum(1 for s, y in data if s >= threshold and not y)
                            fn = sum(1 for s, y in data if s < threshold and y)
                            return tp, fp, fn

                        def best(cost_fn, cost_fp):
                            options = [(cost_fn * at(t / 100)[2] + cost_fp * at(t / 100)[1], t / 100) for t in range(30, 96)]
                            return min(options)[1]

                        for name, cost_fn, cost_fp in [("spam", 1, 1), ("severe harm", 50, 1)]:
                            t = best(cost_fn, cost_fp)
                            tp, fp, fn = at(t)
                            print(f"{name:<12} threshold {t:.2f}: recall {tp / (tp + fn):.2f}, precision {tp / (tp + fp):.2f}")
                        assert best(50, 1) < best(1, 1)
                    ''', 'Synthetic scores; the method (pick the threshold that minimises expected cost) is what carries over.'),
                    p('**Review prioritisation:** queue order is severity times expected reach (followers, virality), so a harmful post going viral '
                      'is reviewed before a low-reach borderline comment.'),
                    p('**Adversarial adaptation:** abusers change spelling, embed text in images and coordinate accounts. Normalisation, OCR on '
                      'images, account-level signals and fast rule updates complement the models.')],
        tech=table(('Layer', 'Options'), ('Inline models', 'Small transformer or distilled classifiers on GPUs or CPUs; image classifiers'),
                   ('Hash matching', 'Perceptual hashing services and industry hash-sharing programmes where applicable'),
                   ('LLMs', 'For borderline items, policy explanations and reviewer assistance'), ('Queues and tools', 'Kafka, a review tool with policy guidance and audit')),
        flow=ol('A user posts a comment.', 'Hash matching finds nothing; the text classifier scores harassment at 0.71.', 'Policy for comments: between thresholds means limit distribution and queue for review.',
                'A reviewer confirms; the comment is removed and the author notified with the policy reference.', 'The decision becomes training data; the author appeals and a second reviewer upholds it.'),
        scale=ul('Inline classifiers scale horizontally and are sized for peak with headroom; larger models are asynchronous.',
                 'Review capacity is the hard limit: thresholds and prioritisation are tuned to it, with surge procedures for crises.'),
        failures=table(('Failure', 'Handling'), ('Classifier service down', 'Fail safe per surface: hold posts briefly, or publish with post-hoc review for low-risk surfaces'),
                       ('Surge (breaking news, coordinated attack)', 'Raise review priority for affected topics, temporary stricter thresholds, rate limits on new accounts'),
                       ('Model regression in one language', 'Per-language metrics on fresh labelled samples catch it; roll back')),
        correctness=ul('Precision and recall per category and language measured on fresh labelled samples, not only on the training distribution.',
                       'Policy version recorded with every decision, so decisions are explainable and appeals use the right rules.'),
        security=ul('Reviewer wellbeing and access controls; strict handling of illegal content and legal reporting duties.',
                    'Abusers probe the system: rate limits, account reputation, and not exposing scores to users.'),
        observability=ul('Prevalence estimates by category, decision rates, appeal overturn rates, review queue age by severity, latency, per-language quality.'),
        dr=p('Inline moderation in every serving region; policy config and hash lists replicated; the review queue is durable so no reported item is lost.'),
        cost=p('Run cheap layers first (hashes, small models) and expensive models only on the uncertain few percent; review labour is the largest cost, so precision at the review stage matters.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Timing', 'Moderate after publishing', 'Before publishing', 'Before for high-risk surfaces and new accounts; after for low-risk, trusted users'),
                        ('Models', 'One LLM for everything', 'Layered: hashes, small classifiers, LLM for the uncertain', 'Layered: latency and cost')),
        follow=[('How do you measure how much harmful content you miss?', 'Prevalence sampling: label a random sample of viewed content regularly and estimate the share that violates policy.'),
                ('How do you set thresholds per category?', 'From labelled data and the cost of each error type, within review capacity; revisit as models and abuse change.'),
                ('Moderation is much worse in one language. What do you do?', 'Per-language labelled data, multilingual models, native-speaker reviewers, and conservative thresholds until quality improves.'),
                ('How can an LLM help without being in the hot path?', 'Explaining policy matches to reviewers, triaging reports, and labelling candidates for training, with human checks.'),
                ('Users write "h@te" to evade filters. How do you respond?', 'Normalisation, character-level models, adversarial examples in training and fast rule updates.')],
        principal=ul('Transparency and accountability: published policies, appeal rates, and regular external audits.',
                     'Policy, operations and engineering share one measurement framework (prevalence, precision, appeal outcomes).'),
        summary=p('Every item passes cheap layers first (hash matching, then fast text and image classifiers) and a policy engine with per-category '
                  'thresholds chosen from labelled data and the cost of each error. Borderline and reported items go to reviewers ordered by '
                  'severity times reach; decisions and appeals become training data. Quality is tracked per category and language with '
                  'prevalence sampling.')))


def chapters():
    return [multi_agent(), governance(), embeddings(), gateway(), moderation()]
