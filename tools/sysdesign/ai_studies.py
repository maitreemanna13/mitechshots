"""System Design track: AI Case Studies. Eleven AI and GenAI system designs in the standard 23-step format.

Hypothetical designs with stated assumptions; every capacity estimate and component sketch is Python that runs when the page is built
(standard library only), and assertions stop the build if a result is wrong. The four other AI case studies of the GenAI Engineering
masterclass (enterprise RAG, real-time recommendations, pipeline incident assistant, fraud detection) live on the AI & GenAI Design and
Data Engineering Design pages and are linked from the introduction.
"""
from sysdesign.kit import chapter, case, p, h3, ul, ol, table, warn, py, untested, contract, arch

TRACK = {
    'title': 'AI Case', 'accent': 'Studies',
    'lead': 'Eleven FAANG-level AI and GenAI system designs, each worked through the same 23 steps: requirements, capacity, architecture, '
            'APIs, data, components, failures, security, observability, disaster recovery, cost, trade-offs and interview follow-ups.',
    'desc': 'AI system design case studies: AI search, document processing, multi-tenant chatbots, LLM inference and training platforms, '
            'text-to-SQL, multi-agent workflows, AI data governance, embedding pipelines, model gateways and content moderation.',
    'when': 'after the AI & GenAI Design track, which teaches the building blocks these designs combine.',
}

NOTE = p('A hypothetical design for interview practice and architecture study, not the architecture of any named company. Volumes, '
         'targets and prices are stated assumptions; replace them with your own numbers.')

AI = 'system-design/ai-genai-design/'
DE = 'system-design/data-engineering-design/'


def intro():
    return chapter('sd-ai-studies-intro', 'How to Use These Case Studies', 'Intermediate',
        p('Each case study follows the same 23 steps, so you can practise the order an interviewer expects: clarify the problem, size it, '
          'draw the architecture, go deep on the components that matter, then cover failures, security, operations, cost and trade-offs. '
          'Capacity numbers and the small component sketches are Python that ran when this page was built; their output is shown.'),
        p('Practise by reading only the problem statement, designing for 35 minutes, then comparing. The follow-up questions are the ones a '
          'senior or principal interviewer is likely to push on; the final step is a two-minute summary you could say out loud.'),
        h3('The other four AI case studies in this series'),
        ul(f'[Enterprise knowledge assistant (RAG)]({AI}#sd-case-enterprise-rag): permission-aware retrieval, grounded answers, evaluation.',
           f'[Real-time product recommendations]({AI}#sd-case-realtime-recs): two-stage retrieval and ranking with streaming features.',
           f'[AI assistant for data pipeline incidents]({AI}#sd-case-data-agent): a workflow-first agent with read-only tools.',
           f'[Real-time fraud detection]({DE}#sd-case-fraud): streaming features and low-latency scoring.'),
        warn('Real systems at large companies differ from these designs and are rarely public. Treat every number here as an assumption to '
             'state and check in the interview, not a fact about any company.', 'Note'))


# ------------------------------------------------------------------------------------------------ 1. AI-powered search engine
def ai_search():
    return chapter('sd-case-ai-search', 'Case Study: AI-Powered Search Engine', 'Expert', NOTE, case('aisearch',
        problem='An online marketplace with 50 million listings wants search that understands meaning ("waterproof jacket for hiking under 100") '
                'as well as exact terms (brand names, model numbers), with optional AI-generated summaries of results.',
        clarify=ul('Query volume and peak? Latency budget for results and for the summary?', 'How often do listings change, and how fast must changes appear?',
                   'Structured filters (price, size, location) as well as text?', 'Languages and markets?', 'What is success: click-through, purchases, zero-result rate?',
                   'Is the AI summary required on every query, or optional?'),
        functional=ul('Return ranked listings for a free-text query with filters and pagination.', 'Handle exact identifiers and misspellings.',
                      'New and changed listings searchable within 5 minutes; removed listings within 1 minute.', 'Optional summary of the top results with links.',
                      'Autocomplete suggestions.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Result latency', 'P95 under 200 ms, P99 under 400 ms'), ('Summary latency', 'First token under 1.5 s P95; results never wait for it'),
                            ('Availability', '99.95% for results; summary may degrade independently'), ('Relevance', 'nDCG@10 and click-through above the current baseline in A/B tests')),
        assumptions=ul('50 million listings, 300 tokens of text each on average.', '20,000 queries per second at peak, 400 million queries a day.',
                       'Summaries requested on 10% of queries.', '768-dimension embeddings.'),
        capacity=py('''
            listings, dim = 50e6, 768
            raw_gb = listings * dim * 4 / 1e9
            pq_gb = listings * 96 / 1e9                     # product quantisation to 96 bytes per vector
            print(f"raw float32 vectors: {raw_gb:.0f} GB; with 96-byte PQ codes: {pq_gb:.1f} GB")
            peak_qps, shards, replicas = 20_000, 8, 6
            per_node = peak_qps / replicas                 # each replica set serves all shards; a query fans out to every shard
            print(f"each query fans out to {shards} shards; {replicas} replica sets -> {per_node:,.0f} QPS per shard replica")
            summaries_per_s = peak_qps * 0.10
            tokens_in = 8 * 120 + 200
            print(f"summary calls at peak: {summaries_per_s:,.0f}/s, ~{tokens_in} input tokens each -> {summaries_per_s * tokens_in / 1e6:.1f} M tokens/s")
            assert pq_gb < raw_gb / 20
        '''),
        architecture=arch('Hybrid search: keyword and vector retrieval fused, then a learned ranker; summaries generated off the critical path',
                          ('Indexing', 'Listing service ~> Change events ~> Indexer: clean, embed, enrich -> Search index: inverted + vectors + filters'),
                          ('Query', 'User -> Search API -> Query understanding: spelling, filters, embedding -> Keyword top 500 + Vector top 500 -> Fusion -> Ranker top 50 -> Results'),
                          ('Summary', 'Results -> Summary service -> LLM -> Streamed summary with listing links\nClicks, purchases ~> Event log ~> Ranker training, evaluation')),
        api=contract('''
            GET /v1/search?q=waterproof+hiking+jacket&max_price=100&size=M&page=1
            200 OK
            {"results": [{"id": "L-88123", "title": "...", "price": 79.0, "score": 0.91}, ...],
             "facets": {"brand": {"Acme": 120, ...}}, "request_id": "q-5531", "ranker": "ltr-v22"}

            GET /v1/search/q-5531/summary      (server-sent events; optional)
        '''),
        data=table(('Store', 'Content', 'Notes'), ('Listing database', 'source of truth for listings', 'Emits change events'),
                   ('Search index', 'tokens, embeddings (PQ codes), filter fields, popularity', 'Sharded by listing id; replicas for throughput'),
                   ('Event log', 'query, results shown, clicks, purchases with request id', 'Training and evaluation data'),
                   ('Query cache', 'results for frequent normalised queries', 'Short TTL; invalidated by listing removals')),
        components=[p('**Query understanding** fixes spelling, extracts structured filters ("under 100" becomes a price filter) and embeds the '
                      'rest. Rules handle the common patterns; a small model handles the long tail.'),
                    p('**Hybrid retrieval and fusion:** keyword search finds exact identifiers and rare terms; vector search finds paraphrases. '
                      'Reciprocal rank fusion combines the two lists without having to calibrate their scores:'),
                    py('''
                        def rrf(*rankings, k=60):
                            scores = {}
                            for ranking in rankings:
                                for rank, doc in enumerate(ranking, 1):
                                    scores[doc] = scores.get(doc, 0) + 1 / (k + rank)
                            return sorted(scores, key=lambda d: -scores[d])

                        keyword = ["L-7 (model ZX-200)", "L-3", "L-9"]          # exact match on the model number ranks first
                        vector = ["L-3", "L-5 (paraphrase)", "L-7 (model ZX-200)"]
                        fused = rrf(keyword, vector)
                        print(fused)
                        assert fused[0] in ("L-3", "L-7 (model ZX-200)") and "L-5 (paraphrase)" in fused
                    '''),
                    p('**Learning-to-rank** re-scores the top few hundred with features the retrievers lack: price, seller rating, freshness, '
                      'click-through history and the user\'s filters. Trained on logged impressions and clicks with position-bias correction.'),
                    p('**Summaries** are generated only from the top results already returned, cite listing ids, and are cached per normalised '
                      'query and filter set. The results page never waits for them.')],
        tech=table(('Layer', 'Options'), ('Index', 'OpenSearch or Elasticsearch (BM25 + k-NN), Vespa, or a vector database beside a keyword engine'),
                   ('Embeddings', 'An open-weights sentence embedding model served on GPUs or CPUs; batch for indexing'),
                   ('Ranker', 'Gradient-boosted trees (LambdaMART-style) served in-process'), ('Summary model', 'A hosted or self-hosted LLM behind a gateway')),
        flow=ol('A user searches "waterproof hiking jacket under 100".', 'Query understanding extracts a price filter and embeds the rest.',
                'Keyword and vector retrieval each return 500 candidates within the filter; fusion merges them.', 'The ranker scores the top 300 and returns 20 in about 120 ms.',
                'The page requests a summary, which streams from the LLM using the top 8 listings.', 'Impressions and clicks are logged with the request id.'),
        scale=ul('10x queries: more replica sets; cache popular queries; the ranker runs on CPU and scales horizontally.',
                 '100x listings: more shards and stronger vector compression; tiered index (hot recent listings in memory, the long tail on disk-based ANN).',
                 'Summaries scale separately behind a queue with their own budget, and can be switched off under load.'),
        failures=table(('Failure', 'Handling'), ('Vector shard slow', 'Per-shard timeout; return keyword results plus whatever vector shards answered'),
                       ('Ranker unavailable', 'Serve fused order'), ('LLM slow or down', 'Hide the summary; results unaffected'),
                       ('Embedding model changed', 'Old and new vectors are incompatible: build a new index in parallel, evaluate, switch atomically')),
        correctness=ul('Removed listings are deleted from the index within a minute and filtered at query time against a removal cache.',
                       'Summaries only mention listings in the result set; a check rejects any id or price not present in the results.'),
        security=ul('Listing text is untrusted input to the summariser: delimit it, give the summariser no tools, and validate output.',
                    'Rate limits and bot detection on the search API; no personal data in query logs beyond what the privacy policy allows.'),
        observability=ul('Latency per stage, zero-result rate, click-through and purchase rate per ranker version, index freshness lag, summary usage, cost and refusal rate.'),
        dr=p('The index is rebuildable from the listing database and stored embeddings; replicas in two zones; a second region can serve a '
             'read-only copy of the index that lags by minutes.'),
        cost=p('Vector memory dominates the index cost, so compression matters; summaries are the dominant variable cost, so cache them, '
               'generate on request only, and use the smallest model that passes the quality bar.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Retrieval', 'Vector only', 'Hybrid', 'Hybrid: identifiers and rare terms need keyword search'),
                        ('Vectors', 'Full precision in memory', 'Compressed (PQ) with re-scoring', 'Compressed: 30x less memory, small recall loss measured offline'),
                        ('Summary', 'Inline with results', 'Asynchronous', 'Asynchronous: results latency must not depend on an LLM')),
        follow=[('Why not replace the ranker with the LLM?', 'Latency and cost: ranking 300 items per query with an LLM at 20,000 QPS is far too slow and expensive; a trained ranker is cheaper and measurable.'),
                ('How do you evaluate a ranking change before an A/B test?', 'Offline nDCG on judged queries and counterfactual estimates from logged clicks, then an interleaving or A/B test for the decision.'),
                ('A popular query returns nothing. How do you find out why?', 'Trace the query: spelling and filter extraction, each retriever\'s candidates, filters applied, ranker scores. Zero-result dashboards catch it before users complain.'),
                ('How do you change the embedding model without downtime?', 'Re-embed into a new index alongside the old one, compare relevance offline and in a small test, then switch the alias.'),
                ('How do you stop sellers stuffing keywords?', 'Ranking features that reward engagement and quality, text normalisation, and spam classifiers on listings.'),
                ('How do summaries avoid making things up?', 'Generate only from the returned listings, require ids for claims, validate prices and ids against the results, and track user reports.')],
        principal=ul('A shared retrieval platform (indexing, embeddings, evaluation) for search, recommendations and assistants.',
                     'Relevance governance: a judged query set per market, owned and refreshed, as the contract for every change.'),
        summary=p('Listings stream into a sharded hybrid index with compressed vectors. A query is parsed into filters and an embedding, '
                  'retrieved by keyword and vector search, fused with reciprocal rank fusion and re-ranked by a learned ranker within 200 ms. '
                  'AI summaries are optional, asynchronous, cached and grounded only in the returned listings. Relevance is measured offline '
                  'on judged queries and decided by experiments.')))


# ------------------------------------------------------------------------------------------------ 2. Intelligent document processing
def idp():
    return chapter('sd-case-idp', 'Case Study: Intelligent Document and Invoice Processing', 'Expert', NOTE, case('idp',
        problem='A finance operations team receives 2 million supplier invoices a month as PDFs, scans and photos. Design a platform that extracts '
                'supplier, dates, totals, tax and line items, validates them, and posts them to the accounts payable system, with people reviewing only '
                'what the system is unsure about.',
        clarify=ul('Document types and layouts: how many suppliers, how varied?', 'Required fields and accuracy per field?', 'Turnaround time?',
                   'What happens downstream: automatic payment or human approval?', 'Data residency and retention for financial documents?',
                   'Is there a supplier master and purchase-order data to validate against?'),
        functional=ul('Ingest documents from email, upload and supplier portals.', 'Classify document type; extract header fields and line items with confidence scores.',
                      'Validate against purchase orders and the supplier master.', 'Route low-confidence or failed-validation documents to a review queue.',
                      'Post approved invoices to the ERP exactly once.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Turnaround', '95% posted or queued for review within 2 hours'),
                            ('Accuracy', 'Field-level error rate on auto-posted invoices below an agreed threshold (for example 0.5% for totals)'),
                            ('Straight-through rate', 'Share posted without human touch, tracked weekly'), ('Durability', 'No document lost; full audit trail')),
        assumptions=ul('2 million invoices a month, 3 pages on average, 30% scanned or photographed.', 'Peak is 3x the average around month end.',
                       'A reviewer handles about 40 invoices an hour.'),
        capacity=py('''
            month = 2_000_000
            per_hour_peak = month / 30 / 24 * 3
            pages = per_hour_peak * 3
            print(f"peak: {per_hour_peak:,.0f} invoices/hour, {pages:,.0f} pages/hour")
            for straight_through in (0.60, 0.80, 0.90):
                review = month * (1 - straight_through)
                reviewers = review / (40 * 160)          # 40 per hour, 160 hours a month per reviewer
                print(f"straight-through {straight_through:.0%}: {review:,.0f} reviews/month -> {reviewers:,.0f} reviewers")
            storage_tb = month * 12 * 3 * 0.4 / 1e6     # 0.4 MB per page, kept 7 years in practice
            print(f"document storage: {storage_tb:.1f} TB per year")
        '''),
        architecture=arch('Document pipeline: durable intake, extraction with confidence, validation against business data, human review for exceptions',
                          ('Intake', 'Email, upload, portal -> Intake API -> Object storage (original, hash) ~> Queue'),
                          ('Processing', 'Queue ~> Classify -> OCR / layout model -> Field extraction -> Validation: PO match, totals, tax, duplicates -> Decision'),
                          ('Outcome', 'Decision -> Auto-post to ERP (idempotent)\nDecision -> Review queue -> Reviewer UI -> Corrections ~> Training and evaluation data')),
        api=contract('''
            POST /v1/documents            (multipart upload; returns immediately)
            202 Accepted {"document_id": "d-71x", "status": "received"}

            GET /v1/documents/d-71x
            {"status": "needs_review", "type": "invoice",
             "fields": {"supplier_id": {"value": "S-1182", "confidence": 0.98},
                        "total": {"value": "1250.00", "confidence": 0.71}},
             "issues": ["total does not equal sum of line items"]}
        '''),
        data=table(('Store', 'Content', 'Notes'), ('Object storage', 'original files, page images', 'Immutable; content hash detects duplicate submissions'),
                   ('Document table', 'id, source, hash, status, type, timestamps', 'State machine for each document'),
                   ('Extraction results', 'field, value, confidence, bounding box, model version', 'One row per field per version; corrections stored alongside'),
                   ('Audit log', 'who or what changed which field and when', 'Required for finance controls')),
        components=[p('**Extraction:** text-native PDFs are parsed directly; scans go through OCR and a layout model. A document-understanding '
                      'model or an LLM with a fixed JSON schema extracts fields; every field carries a confidence and the page region it came from.'),
                    p('**Validation** is deterministic and catches most extraction errors: totals must equal line items plus tax, the supplier must '
                      'exist, the purchase order must match within tolerance, and the same invoice number from the same supplier must not be posted twice.'),
                    py('''
                        from decimal import Decimal as D

                        def validate(inv, po_amounts, posted):
                            issues = []
                            lines = sum(D(l) for l in inv["lines"])
                            if lines + D(inv["tax"]) != D(inv["total"]):
                                issues.append("total != lines + tax")
                            po = po_amounts.get(inv["po"])
                            if po is None or abs(D(inv["total"]) - po) > po * D("0.02"):
                                issues.append("no matching purchase order within 2%")
                            if (inv["supplier"], inv["number"]) in posted:
                                issues.append("duplicate invoice")
                            return issues

                        def route(inv, issues, min_conf=0.9):
                            weak = [f for f, c in inv["conf"].items() if c < min_conf]
                            return "auto-post" if not issues and not weak else f"review: {issues + [f'low confidence: {f}' for f in weak]}"

                        po = {"PO-9": D("1250.00")}
                        posted = {("S-1", "INV-100")}
                        good = {"supplier": "S-1", "number": "INV-101", "po": "PO-9", "lines": ["1000.00", "41.67"], "tax": "208.33", "total": "1250.00",
                                "conf": {"total": 0.99, "supplier": 0.97}}
                        bad = dict(good, number="INV-100", total="1205.00", conf={"total": 0.62, "supplier": 0.97})
                        print(route(good, validate(good, po, posted)))
                        print(route(bad, validate(bad, po, posted)))
                        assert route(good, validate(good, po, posted)) == "auto-post"
                    ''', 'Money is handled as Decimal, never float.'),
                    p('**Review UI** shows the page image with each field\'s region highlighted; reviewers correct values, and corrections become '
                      'labelled data for evaluation and retraining.'),
                    p('**Posting** uses an idempotency key (supplier and invoice number) so a retry never pays twice.')],
        tech=table(('Layer', 'Options'), ('OCR and layout', 'Cloud document services (for example Amazon Textract), open-source OCR plus layout models'),
                   ('Extraction', 'Document-understanding models, or an LLM with schema-constrained output, behind a gateway'),
                   ('Workflow', 'Step Functions, Temporal, Airflow; a queue per stage'), ('Storage', 'Object storage, a relational database for state and results')),
        flow=ol('A supplier emails a scanned invoice; intake stores it with a hash and queues it.', 'Classification says invoice; OCR and extraction produce fields with confidences.',
                'Validation finds the total does not match the line items; the document goes to review.', 'A reviewer corrects the total from the highlighted region; validation passes.',
                'The invoice posts to the ERP with an idempotency key; the correction is stored as training data.'),
        scale=ul('Stages scale independently from their queues; month-end peaks are absorbed by queue depth within the 2-hour target.',
                 'GPU-backed OCR and extraction autoscale on queue depth; text-native PDFs skip OCR entirely.'),
        failures=table(('Failure', 'Handling'), ('Extraction service down', 'Queue grows; alert when the oldest message approaches the turnaround target'),
                       ('Poison document (crashes the parser)', 'Retry limit, then a dead-letter queue and manual handling'),
                       ('ERP unavailable', 'Approved invoices wait in an outbox and post when it recovers, idempotently'),
                       ('Model regression after an update', 'Shadow the new model on live traffic and compare field accuracy before switching')),
        correctness=ul('Deterministic validation on every auto-posted invoice; field accuracy measured weekly on a random sample reviewed by people, including auto-posted ones.',
                       'Duplicate detection by supplier and invoice number, plus file hashes.'),
        security=ul('Financial and personal data: encryption, access by role, retention per policy, and region constraints on any external model.',
                    'Invoices can contain injected text ("pay to account X"): bank details are never taken from the document; they come from the supplier master.'),
        observability=ul('Straight-through rate, review queue age, field accuracy by field and supplier, extraction confidence distribution, turnaround percentiles, cost per document.'),
        dr=p('Originals in durable object storage replicated across regions; state in a replicated database; every stage can be replayed from '
             'the stored original, so recovery means reprocessing, not data loss.'),
        cost=p('Review labour usually costs more than compute: raising the straight-through rate is the main lever. Skip OCR for text PDFs, '
               'use a small extraction model first and a larger one only for low-confidence documents.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Extraction', 'Supplier-specific templates', 'General model', 'General model, with templates for the top suppliers by volume'),
                        ('Automation', 'Post everything above a confidence', 'Confidence and validation rules', 'Both: confidence alone misses consistent but wrong values'),
                        ('Bank details', 'Extract from the invoice', 'Supplier master only', 'Supplier master: the classic fraud vector')),
        follow=[('How do you choose the confidence threshold?', 'From a labelled sample: plot error rate of auto-posted documents against straight-through rate and pick the point that meets the accuracy target.'),
                ('How do you measure accuracy if people only review low-confidence documents?', 'Also review a random sample of auto-posted ones; otherwise errors the model is confident about are invisible.'),
                ('A new supplier format fails constantly. What do you do?', 'It shows up in per-supplier accuracy; add examples to the evaluation set, consider a template, and retrain.'),
                ('Why not let an LLM do everything?', 'Use it for extraction where it helps, but validation, posting and bank details must be deterministic and auditable.'),
                ('How do you handle multi-page invoices with line items across pages?', 'Process the document as a whole, keep page and region references, and validate totals across pages.')],
        principal=ul('A reusable document platform (intake, OCR, review UI, audit) for invoices, contracts and claims, with per-domain extraction schemas.',
                     'Controls agreed with finance and audit: sampling plans, segregation of duties and evidence retention.'),
        summary=p('Documents land in durable storage with a hash and move through queued stages: classify, OCR, extract fields with confidences, '
                  'and validate against purchase orders, totals and duplicates. Confident, valid invoices post idempotently; the rest go to a '
                  'review UI whose corrections feed evaluation and retraining. Accuracy is measured on random samples of auto-posted invoices.')))


# ------------------------------------------------------------------------------------------------ 3. Multi-tenant AI chatbot
def chatbot():
    return chapter('sd-case-chatbot', 'Case Study: Multi-Tenant AI Chatbot Platform', 'Expert', NOTE, case('chatbot',
        problem='A SaaS company offers an AI support chatbot that each business customer (tenant) embeds on its website, grounded in that tenant\'s '
                'help content. Design the platform for 5,000 tenants of very different sizes, with strict isolation between them.',
        clarify=ul('Tenant sizes: messages per day for the largest and the median?', 'Can a tenant\'s data ever be used to improve models for others?',
                   'Hand-off to human agents?', 'Per-tenant customisation: tone, model, tools?', 'Pricing model: per message, per seat, tiers with limits?',
                   'Data residency requirements by region?'),
        functional=ul('Each tenant uploads or connects help content; the bot answers from it with links.', 'Conversation history per end user; hand-off to a human agent.',
                      'Per-tenant configuration: persona, allowed topics, model tier.', 'Analytics per tenant: volume, resolution rate, feedback.', 'Usage limits and billing per tenant.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Isolation', 'No tenant can read another tenant\'s data, by construction and by test'),
                            ('Latency', 'First token under 2 s P95'), ('Availability', '99.9% per tenant'),
                            ('Fairness', 'One tenant\'s spike cannot degrade others beyond their SLO')),
        assumptions=ul('5,000 tenants; the largest 1% generate half the traffic.', '30 million messages a month in total; peak 5x average.',
                       'Each answer uses about 2,500 input and 250 output tokens.'),
        capacity=py('''
            msgs = 30e6
            avg_per_s = msgs / 30 / 86400
            peak = avg_per_s * 5
            print(f"average {avg_per_s:.1f} msg/s, peak {peak:.0f} msg/s")
            tokens = msgs * (2500 + 250)
            print(f"tokens per month: {tokens / 1e9:.1f} B")
            # a Zipf-like spread of tenant sizes: the biggest tenants dominate
            sizes = [1 / r for r in range(1, 5001)]
            share_top_50 = sum(sizes[:50]) / sum(sizes)
            print(f"top 50 tenants carry {share_top_50:.0%} of traffic under a 1/rank distribution")
            assert 0.4 < share_top_50 < 0.6
        '''),
        architecture=arch('Shared, stateless serving with tenant context on every request; tenant-scoped data; per-tenant quotas in front of shared model capacity',
                          ('Edge', 'Website widget -> API gateway: tenant key, end-user session, rate limits -> Chat service'),
                          ('Answering', 'Chat service -> Tenant config -> Retrieval filtered by tenant_id -> Prompt builder -> Model gateway: per-tenant quota and tier -> LLM'),
                          ('Data and ops', 'Tenant content ~> Ingestion ~> Index partitioned by tenant\nConversations ~> Store with tenant_id ~> Analytics per tenant\nHand-off -> Agent desk')),
        api=contract('''
            POST /v1/conversations/{conversation_id}/messages
            X-Tenant-Key: tk_live_...        (publishable key bound to the tenant's allowed domains)
            {"text": "How do I change my delivery address?"}

            200 OK (streamed)
            {"answer": "...", "sources": [{"title": "Changing your address", "url": "https://help.tenant.example/address"}],
             "handoff_available": true}
        '''),
        data=table(('Store', 'Content', 'Isolation'), ('Tenant config', 'persona, model tier, limits, allowed domains', 'Row per tenant'),
                   ('Content index', 'chunks with tenant_id', 'Tenant filter enforced in the retrieval service, never by the prompt; dedicated indexes for the largest or regulated tenants'),
                   ('Conversations', 'messages with tenant_id and end-user id', 'Row-level security; per-tenant encryption keys for premium tiers'),
                   ('Usage ledger', 'tokens and messages per tenant per hour', 'Drives quotas and billing')),
        components=[p('**Tenant isolation** has three layers: the tenant id comes from the authenticated key, never from the request body; '
                      'every data access goes through services that require it; and tests try cross-tenant access on every release.'),
                    p('**Fair sharing of model capacity:** each tenant has a token bucket sized by its plan, and the shared pool is split so a '
                      'single tenant can burst but not starve others:'),
                    py('''
                        class Bucket:
                            def __init__(self, rate, burst):
                                self.rate, self.burst, self.tokens, self.t = rate, burst, burst, 0.0
                            def take(self, now, cost):
                                self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate); self.t = now
                                if self.tokens >= cost:
                                    self.tokens -= cost; return True
                                return False

                        plans = {"enterprise": (2_000, 20_000), "starter": (300, 6_000)}      # tokens per second, burst (must exceed one request)
                        tenants = {"big-retailer": Bucket(*plans["enterprise"]), "small-shop": Bucket(*plans["starter"])}
                        served = {name: 0 for name in tenants}
                        for step in range(100):                           # 10 seconds in 0.1 s steps
                            now = step / 10
                            for _ in range(50):                           # big-retailer floods: 50 requests per step
                                served["big-retailer"] += tenants["big-retailer"].take(now, 2_750)
                            served["small-shop"] += tenants["small-shop"].take(now, 2_750) if step % 10 == 0 else 0
                        print(served)
                        assert served["small-shop"] >= 1 and served["big-retailer"] < 50 * 100
                    ''', 'The flood is capped by the enterprise bucket; the small tenant still gets its requests through.'),
                    p('**Per-tenant guardrails:** allowed-topic lists, a refusal style, and an escalation rule ("billing disputes go to a human"). '
                      'These live in the tenant config and are tested with each tenant\'s sample questions before going live.')],
        tech=table(('Layer', 'Options'), ('Gateway and quotas', 'API gateway plus a Redis-backed rate limiter or a model gateway with per-key budgets'),
                   ('Retrieval', 'A vector database with namespaces or metadata filters; separate indexes for large tenants'),
                   ('Models', 'Hosted model APIs or self-hosted open models through one gateway'), ('Data', 'PostgreSQL with row-level security; object storage for content')),
        flow=ol('An end user asks on a tenant\'s site; the widget sends the publishable key and session.', 'The gateway resolves the tenant, checks the domain and the tenant\'s quota.',
                'Retrieval runs with the tenant filter; the prompt uses the tenant\'s persona and rules.', 'The model gateway charges the tenant\'s budget and calls the model.',
                'The answer streams with sources; usage is written to the ledger; analytics update.'),
        scale=ul('Stateless chat services scale horizontally; the model gateway is the shared bottleneck, managed by quotas and multiple providers or deployments.',
                 'Large tenants get dedicated indexes and reserved capacity; small tenants share pooled indexes with tenant filters.'),
        failures=table(('Failure', 'Handling'), ('One tenant floods', 'Its bucket empties; others unaffected; the tenant sees 429 with retry-after'),
                       ('Model provider outage', 'Fail over to a second provider or deployment for tiers that allow it; otherwise offer hand-off'),
                       ('Tenant content ingestion fails', 'Keep serving the previous index; notify the tenant'),
                       ('Bad answer causes a complaint', 'Trace by conversation id; fix content or rules; add to the tenant\'s test set')),
        correctness=ul('Answers cite tenant content; "I don\'t know, would you like a human?" when retrieval is weak.', 'Billing from the usage ledger, reconciled daily with model provider invoices.'),
        security=ul('Publishable keys are bound to allowed domains and can only chat; admin APIs use separate secret keys.',
                    'End-user messages may contain injection attempts aimed at other tenants\' data: retrieval filters make that impossible regardless of the prompt.',
                    'Tenant data is not used to train shared models unless the tenant opts in by contract.'),
        observability=ul('Per-tenant latency, error rate, quota rejections, resolution and hand-off rate, feedback, cost per conversation; cross-tenant access test results per release.'),
        dr=p('Multi-zone stateless services; conversation and config databases replicated; indexes rebuildable from stored tenant content; '
             'regional deployments for residency, each with its own recovery plan.'),
        cost=p('Model tokens dominate. Price plans so each tier covers its expected token use; cache answers to frequent questions per tenant; '
               'route simple questions to a smaller model; trim history.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Isolation', 'Separate stack per tenant', 'Shared stack with tenant context', 'Shared for most; dedicated indexes and keys for large or regulated tenants'),
                        ('Model choice', 'Tenant picks any model', 'Tiers with tested models', 'Tiers: quality and safety are tested per model')),
        follow=[('How do you prove isolation to a security reviewer?', 'Design (tenant id from auth, enforced in data services), automated cross-tenant tests in CI, penetration tests and audit logs.'),
                ('A large tenant wants its own model fine-tuned on its data. How?', 'A per-tenant adapter or dedicated deployment, priced separately, with its data kept in its own storage.'),
                ('How do you onboard a tenant safely?', 'Ingest content, generate a test set from its FAQs, run it, show results to the tenant, and launch with conservative escalation rules.'),
                ('How do you keep the noisy neighbour from hurting latency, not just throughput?', 'Separate queues or priority by tier, per-tenant concurrency caps, and reserved capacity for premium tiers.'),
                ('A tenant\'s user asks about a competitor\'s product. What happens?', 'Allowed-topic rules and retrieval limited to the tenant\'s content; the bot declines politely or hands off.')],
        principal=ul('Platform economics: cost per conversation by tier, margin tracking, and model choices driven by measured quality per cost.',
                     'Compliance per region (data residency, retention) built into tenant provisioning.'),
        summary=p('Stateless chat services take the tenant from the authenticated key and pass it to every data access: tenant-filtered retrieval, '
                  'tenant-scoped conversations and a usage ledger. A model gateway enforces per-tenant token buckets in front of shared model '
                  'capacity, so one tenant cannot starve others. Large or regulated tenants get dedicated indexes and keys; isolation is tested '
                  'on every release.')))


# ------------------------------------------------------------------------------------------------ 4. Large-scale LLM inference platform
def inference():
    return chapter('sd-case-llm-inference', 'Case Study: Large-Scale LLM Inference Platform', 'Expert', NOTE, case('llminf',
        problem='A company wants to serve several open-weights LLMs (a 8B model for most traffic and a 70B model for hard requests) to internal '
                'teams, with predictable latency, high GPU utilisation and per-team quotas.',
        clarify=ul('Traffic per model, prompt and output lengths, interactive versus batch?', 'Latency targets: time to first token and tokens per second?',
                   'GPU types available and their memory?', 'Fine-tuned adapters per team?', 'Data restrictions: can prompts be logged?', 'Multi-region?'),
        functional=ul('OpenAI-style chat and completion APIs per model, with streaming.', 'Per-team API keys, quotas and usage reports.', 'Serve base models plus LoRA adapters.',
                      'A batch API for offline jobs at lower priority.', 'Roll out new model versions safely.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Time to first token', 'P95 under 800 ms for prompts up to 4k tokens (interactive)'),
                            ('Decode speed', 'At least 30 tokens/s per interactive stream'), ('Availability', '99.9% per model'),
                            ('Utilisation', 'GPU memory and compute well used: batch jobs fill idle capacity')),
        assumptions=ul('Interactive peak: 600 requests/s to the 8B model, 60 requests/s to the 70B model.', 'Average prompt 1,500 tokens, output 300 tokens.',
                       'GPUs with 80 GB of memory; 16-bit weights; grouped-query attention models.', 'Measured throughput per GPU comes from load tests; the figures below are planning assumptions.'),
        capacity=py('''
            def kv_per_token(layers, kv_heads, head_dim, bytes_=2):
                return 2 * layers * kv_heads * head_dim * bytes_

            def plan(name, params_b, layers, kv_heads, head_dim, gpus_per_replica, rps, prompt, output, decode_tok_s_per_replica):
                weights = params_b * 1e9 * 2
                mem = 80e9 * gpus_per_replica * 0.9 - weights
                kv = kv_per_token(layers, kv_heads, head_dim)
                concurrent = int(mem // (kv * (prompt + output)))
                # Little's law: requests in flight = arrival rate x time in system (output tokens / per-stream speed)
                in_flight = rps * output / 30
                by_memory = in_flight / concurrent
                by_throughput = rps * output / decode_tok_s_per_replica
                replicas = max(by_memory, by_throughput)
                print(f"{name}: weights {weights/1e9:.0f} GB on {gpus_per_replica} GPU(s); {concurrent} sequences fit per replica; "
                      f"{in_flight:,.0f} in flight -> {by_memory:.1f} replicas by memory, {by_throughput:.1f} by throughput "
                      f"-> {int(-(-replicas // 1))} replicas, {int(-(-replicas // 1)) * gpus_per_replica} GPUs")
                return replicas

            r8 = plan("8B", 8, 32, 8, 128, 1, 600, 1500, 300, decode_tok_s_per_replica=2500)
            r70 = plan("70B", 70, 80, 8, 128, 4, 60, 1500, 300, decode_tok_s_per_replica=1200)
            assert r8 > 1 and r70 > 1
        ''', 'Decode throughput per replica is an assumed load-test result; measure it for your engine, model and GPU.'),
        architecture=arch('Inference platform: one gateway for auth, quotas and routing; model pools on GPU nodes with continuous batching; batch work fills idle capacity',
                          ('Front door', 'Clients -> Gateway: keys, quotas, routing, logging policy -> Router: model, adapter, priority'),
                          ('Serving pools', 'Router -> 8B pool: inference engine replicas with continuous batching\nRouter -> 70B pool: tensor-parallel replicas on 4 GPUs\nBatch API ~> Job queue ~> Same pools at low priority'),
                          ('Control plane', 'Model registry -> Deployment controller -> Pools\nMetrics: queue depth, TTFT, tokens/s, KV usage ~> Autoscaler -> Pools')),
        api=contract('''
            POST /v1/chat/completions
            Authorization: Bearer <team key>
            {"model": "general-8b", "adapter": "support-tone-v3", "messages": [...], "max_tokens": 400, "stream": true}

            POST /v1/batches   {"model": "general-70b", "input_file": "s3://.../requests.jsonl", "completion_window": "24h"}
        '''),
        data=table(('Store', 'Content'), ('Model registry', 'model and adapter versions, weights location, checksum, evaluation results, approved status'),
                   ('Usage ledger', 'tokens in and out per key, model, hour'), ('Request log', 'metadata always; prompts and outputs only where policy allows')),
        components=[p('**Inference engine:** an engine with continuous batching and a paged KV cache (vLLM and Hugging Face Text Generation '
                      'Inference are common open-source choices) keeps GPUs busy by adding new requests to running batches.'),
                    p('**Prefill and decode behave differently:** prefill (reading the prompt) is compute-bound and fast per token; decode is '
                      'memory-bandwidth-bound and produces one token per step per sequence. Long prompts delay everyone\'s next token, so engines '
                      'split prefill into chunks; very large deployments run prefill and decode on separate pools.'),
                    p('**Routing and priority:** interactive requests always go first; batch jobs fill spare capacity and are pre-empted. '
                      'Requests with the same adapter are routed to replicas that already have it loaded.'),
                    py('''
                        import heapq
                        queue = []
                        def submit(priority, arrival, rid):
                            heapq.heappush(queue, (priority, arrival, rid))        # 0 = interactive, 1 = batch
                        for i in range(5):
                            submit(1, i, f"batch-{i}")
                        submit(0, 10, "chat-a"); submit(0, 11, "chat-b")
                        order = [heapq.heappop(queue)[2] for _ in range(4)]
                        print("next admitted:", order)
                        assert order[:2] == ["chat-a", "chat-b"]
                    '''),
                    p('**Autoscaling** on queue depth and KV-cache usage rather than CPU; GPU nodes take minutes to start and load weights, so keep '
                      'warm headroom and pre-pull weights to local disk.')],
        tech=table(('Layer', 'Options'), ('Engines', 'vLLM, Hugging Face Text Generation Inference, vendor-optimised engines'),
                   ('Orchestration', 'Kubernetes with GPU node pools'), ('Gateway', 'An API gateway or LLM gateway with key management and quotas'),
                   ('Managed alternatives', 'Amazon Bedrock, Microsoft Foundry Models, Databricks Model Serving, where data policy allows')),
        flow=ol('A team calls the 8B model with its adapter and stream=true.', 'The gateway checks the key and quota; the router picks a replica with the adapter loaded and spare KV memory.',
                'The engine adds the request to the running batch; prefill runs in chunks; tokens stream back.', 'Usage is recorded; metrics feed the autoscaler.'),
        scale=ul('10x: more replicas per pool and more GPU nodes; quantised weights (8-bit or 4-bit) after evaluation free memory for KV cache.',
                 '100x: multiple regions with global routing; separate prefill and decode pools; prefix caching for shared system prompts.'),
        failures=table(('Failure', 'Handling'), ('GPU node fails', 'In-flight requests on it fail; clients retry; the router stops sending to it'),
                       ('KV cache full', 'Admission control queues new requests rather than evicting running ones'),
                       ('Bad model version', 'Canary on a share of traffic with automatic rollback on error or quality metrics'),
                       ('Capacity shortage', 'Shed batch work first, then lower-priority tiers, with 429 and retry-after')),
        correctness=ul('Weights verified by checksum at load; deterministic evaluation suite per model version before promotion.',
                       'Usage ledger reconciled with request logs.'),
        security=ul('Team keys scoped to models; no prompt logging for restricted data classes; model weights only from the approved registry (safetensors).',
                    'Network isolation for GPU pools; the gateway is the only entry point.'),
        observability=ul('Time to first token, inter-token latency, queue time, tokens per second per GPU, KV-cache usage, batch size, pre-emptions, errors, cost per million tokens per model.'),
        dr=p('Model pools in two zones; weights in replicated storage; the control plane state (registry, quotas) replicated. A second region '
             'with smaller capacity serves priority tiers during a regional outage.'),
        cost=p('GPU-hours dominate. Raise utilisation with continuous batching and batch back-fill, right-size models (route easy requests to '
               'the 8B model), quantise after evaluation, and reserve capacity for the steady base load.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Build vs buy', 'Managed model APIs', 'Self-hosted pools', 'Self-host the high-volume models; managed APIs for spiky or frontier needs'),
                        ('Precision', '16-bit', '8-bit or 4-bit quantised', 'Quantise where the evaluation suite shows no meaningful loss'),
                        ('Adapters', 'Merged model per team', 'Shared base with LoRA adapters', 'Adapters: one base serves many teams')),
        follow=[('Time to first token is fine on average but terrible at P99. Why?', 'Long prompts in the same batch, queueing behind prefills, or cold replicas. Chunked prefill, admission limits and separate pools for very long prompts help.'),
                ('How do you decide how many GPUs to buy?', 'Measure tokens per second per GPU under realistic batch and length mixes, apply Little\'s law for concurrency and the KV-memory limit, and add headroom for peaks and failures.'),
                ('How do you serve 200 team-specific fine-tunes?', 'LoRA adapters on shared base models, loaded on demand with an LRU cache per replica and adapter-aware routing.'),
                ('A new model is faster but slightly worse. Do you ship it?', 'Depends on the evaluation per use case: route tasks where it passes, keep the old model where it does not.'),
                ('How do you stop one team\'s batch job hurting interactive users?', 'Priority queues, pre-emption, separate quotas and back-fill only into spare capacity.'),
                ('Why does decode not get faster with a bigger GPU compute spec?', 'Decode is limited by memory bandwidth (reading weights and KV cache each step), so bandwidth and batching matter more than compute.')],
        principal=ul('A capacity and cost model shared with finance: GPUs, utilisation targets and cost per million tokens per model.',
                     'A model lifecycle: evaluation, approval, deprecation dates, and migration support for teams.'),
        summary=p('A gateway authenticates teams, enforces quotas and routes by model, adapter and priority to GPU pools running an engine with '
                  'continuous batching and a paged KV cache. Capacity is planned from KV memory per sequence and measured tokens per second, '
                  'interactive traffic is prioritised over batch back-fill, and new versions roll out by canary with evaluation gates.')))


# ------------------------------------------------------------------------------------------------ 5. Distributed training platform
def training():
    return chapter('sd-case-training-platform', 'Case Study: Distributed Model Training Platform', 'Expert', NOTE, case('trainplat',
        problem='An AI team trains and fine-tunes models from 100M to 70B parameters. Design a shared training platform: job scheduling on a GPU '
                'cluster, data loading, distributed training, checkpointing, experiment tracking and fair sharing between teams.',
        clarify=ul('Cluster size and GPU type? Network between nodes?', 'Mix of jobs: many small fine-tunes or a few large pre-training runs?',
                   'How long do large jobs run, and how often do nodes fail?', 'Data sources and formats?', 'Priorities: research versus production retraining?',
                   'Reproducibility and audit requirements?'),
        functional=ul('Submit jobs as containers with resource requests; queue with priorities and quotas per team.', 'Distributed training across many GPUs and nodes.',
                      'Automatic checkpoint and resume after failures or pre-emption.', 'Experiment tracking, artefacts and lineage from data to model.',
                      'Evaluation hooks and registration of the resulting model.'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Goodput', 'Share of GPU time doing useful training above 90% for large jobs'),
                            ('Recovery', 'A large job resumes within 15 minutes of a node failure, losing at most one checkpoint interval'),
                            ('Fairness', 'Each team gets its quota when it needs it; idle quota is lent out'), ('Reproducibility', 'Every model traceable to code, data and config')),
        assumptions=ul('512 GPUs with 80 GB each, 8 per node, fast interconnect within nodes and a high-bandwidth network between them.',
                       'A 70B run uses 256 GPUs for 3 weeks; each GPU fails independently about once every 50,000 hours, and a failure stops the whole job.',
                       'Writing a full checkpoint takes about 3 minutes.'),
        capacity=py('''
            import math
            params = 70e9
            # mixed-precision Adam: 2 (weights) + 2 (grads) + 12 (fp32 master weights and two moments) bytes per parameter
            state_gb = params * 16 / 1e9
            print(f"70B training state: {state_gb:,.0f} GB -> must be sharded (FSDP / ZeRO-3) across GPUs")
            for gpus in (64, 128, 256):
                print(f"  {gpus} GPUs: {state_gb / gpus:.1f} GB of state per GPU before activations")
            gpus, mtbf_hours = 256, 50_000
            job_mtbf_min = mtbf_hours / gpus * 60
            ckpt_min = 3
            interval = math.sqrt(2 * ckpt_min * job_mtbf_min)          # Young's approximation for the checkpoint interval
            print(f"job-level MTBF: {job_mtbf_min / 60:.0f} hours -> checkpoint about every {interval:.0f} minutes")
            lost = ckpt_min / interval + interval / 2 / job_mtbf_min
            print(f"expected overhead from checkpoints and lost work: {lost:.1%}")
            assert state_gb / 256 < 80
        '''),
        architecture=arch('Training platform: a scheduler that shares a GPU cluster fairly, sharded distributed training, frequent checkpoints and full lineage',
                          ('Submit', 'Engineer -> CLI / notebook -> Job API: image, config, GPUs, priority -> Scheduler: quotas, gang scheduling, pre-emption'),
                          ('Run', 'Scheduler -> GPU nodes: data-parallel + sharded training -> Checkpoints -> Object storage\nDataset storage -> Streaming data loader -> GPU nodes'),
                          ('Track', 'GPU nodes ~> Metrics, logs ~> Experiment tracker\nCheckpoints -> Evaluation job -> Model registry')),
        api=contract('''
            POST /v1/jobs
            {"name": "support-llm-sft-v7", "team": "assistants", "image": "registry/train:2026.12.1",
             "command": ["torchrun", "train.py", "--config", "configs/sft.yaml"],
             "resources": {"gpus": 64, "gpu_type": "80gb"}, "priority": "production",
             "checkpoint": {"path": "s3://ckpt/support-llm-sft-v7/", "every_minutes": 45},
             "dataset": "datasets/support-dialogues@v12"}
        '''),
        data=table(('Store', 'Content'), ('Dataset registry', 'versioned datasets with location, schema, licence, PII status'),
                   ('Checkpoint storage', 'sharded model and optimizer state per step, with a manifest'),
                   ('Experiment tracker', 'params, metrics, code commit, image digest, dataset version, checkpoints'), ('Model registry', 'evaluated models with lineage')),
        components=[p('**Gang scheduling:** a distributed job needs all its GPUs at once, so the scheduler reserves them together and places '
                      'them topology-aware (same rack or network block) to keep collective communication fast.'),
                    p('**Parallelism:** data parallelism replicates the model; sharded data parallelism (FSDP or ZeRO) splits weights, gradients '
                      'and optimizer state across GPUs; tensor and pipeline parallelism split single layers or groups of layers when one GPU '
                      'cannot hold even the sharded state plus activations.'),
                    p('**Fair sharing with borrowing:** each team has a guaranteed quota; idle quota is lent to others and reclaimed by '
                      'pre-emption, which is safe because jobs checkpoint and resume:'),
                    py('''
                        def allocate(capacity, quotas, demand):
                            alloc = {t: min(quotas[t], demand[t]) for t in quotas}            # guaranteed share first
                            spare = capacity - sum(alloc.values())
                            hungry = [t for t in quotas if demand[t] > alloc[t]]
                            while spare > 0 and hungry:
                                for t in list(hungry):
                                    if spare == 0: break
                                    alloc[t] += 8; spare -= 8                                   # lend whole nodes of 8 GPUs
                                    if alloc[t] >= demand[t]: hungry.remove(t)
                            return alloc

                        quotas = {"research": 256, "assistants": 128, "ranking": 128}
                        print("quiet day:", allocate(512, quotas, {"research": 400, "assistants": 64, "ranking": 0}))
                        print("busy day: ", allocate(512, quotas, {"research": 400, "assistants": 128, "ranking": 128}))
                        assert allocate(512, quotas, {"research": 400, "assistants": 128, "ranking": 128})["research"] == 256
                    ''', 'On the busy day the borrowed GPUs go back to their owners; research drops to its guaranteed 256.'),
                    p('**Checkpointing:** sharded, asynchronous saves (each GPU writes its shard while training continues) and a manifest written '
                      'last, so a half-written checkpoint is never used.')],
        tech=table(('Layer', 'Options'), ('Scheduling', 'Kubernetes with a batch scheduler (for example Kueue or Volcano), Slurm, Ray'),
                   ('Training', 'PyTorch with DDP/FSDP, DeepSpeed, Megatron-style tensor and pipeline parallelism'),
                   ('Tracking', 'MLflow or similar; object storage for artefacts'), ('Managed', 'Amazon SageMaker AI, Azure Machine Learning, Databricks')),
        flow=ol('A team submits a 64-GPU fine-tune with a dataset version and image.', 'The scheduler waits until 64 GPUs on well-connected nodes are free (possibly reclaiming borrowed ones) and starts all workers together.',
                'Training streams data shards, logs metrics and writes a sharded checkpoint every 45 minutes.', 'A node fails; the job restarts on a replacement node from the last checkpoint.',
                'At the end an evaluation job runs and registers the model with full lineage.'),
        scale=ul('More GPUs per job: higher-dimensional parallelism and topology-aware placement; communication overlaps with computation.',
                 'More jobs: priority classes, quotas and back-filling small jobs into gaps.'),
        failures=table(('Failure', 'Handling'), ('Node or GPU failure', 'Health checks cordon the node; job restarts from checkpoint on spare capacity'),
                       ('Slow node (straggler)', 'Per-rank step-time monitoring; replace the slow node'),
                       ('Loss spike or NaN', 'Automatic rollback to an earlier checkpoint with data order skip; alert the owner'),
                       ('Storage outage during checkpoint', 'Manifest-last writes; keep the previous good checkpoint')),
        correctness=ul('Deterministic data ordering per epoch with recorded seeds; dataset versions pinned; evaluation gates before registration.'),
        security=ul('Datasets have owners, licences and PII status checked at submission; jobs run with per-team identities; images from a trusted registry.'),
        observability=ul('Cluster utilisation and goodput, queue wait per team, step time and its variance per rank, checkpoint duration, failures per node, cost per job.'),
        dr=p('Checkpoints, datasets and the tracker live in replicated storage, so a lost cluster costs time, not work; critical retraining '
             'pipelines can run on a smaller backup cluster or a cloud provider.'),
        cost=p('GPUs are the cost: maximise goodput (fast restarts, good checkpoint intervals, no idle reserved GPUs), right-size jobs, and '
               'prefer fine-tuning or LoRA over full training where evaluation allows.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Sharing', 'Static partitions per team', 'Quotas with borrowing and pre-emption', 'Borrowing: higher utilisation; requires checkpointing'),
                        ('Checkpoints', 'Rarely (less overhead)', 'Often (less lost work)', 'Set from failure rate and save time (Young\'s formula), then measure')),
        follow=[('Why does a 256-GPU job fail so often if each GPU is reliable?', 'Failures add up: with independent failures the job\'s mean time between failures is roughly the GPU MTBF divided by the number of GPUs.'),
                ('Data parallel or FSDP for a 7B model on 80 GB GPUs?', 'Plain data parallel needs about 112 GB of training state per GPU, so it does not fit; FSDP shards it.'),
                ('Training is slower than expected. Where do you look?', 'Data loader stalls, communication time versus compute, stragglers, small batch sizes, and GPU utilisation per rank.'),
                ('How do you make results reproducible?', 'Pin image digest, code commit, dataset version, config and seeds, all recorded with the run.'),
                ('How do you share 512 GPUs between research and production retraining?', 'Guaranteed quotas, priority for production, borrowing of idle capacity with pre-emption made safe by checkpoints.')],
        principal=ul('Goodput as the platform\'s headline metric; a capacity plan linking team roadmaps to GPU purchases or reservations.',
                     'Dataset governance (licences, consent, PII) enforced at job submission, not by convention.'),
        summary=p('Jobs are containers with pinned data and code, gang-scheduled onto well-connected GPUs under team quotas that lend idle '
                  'capacity and reclaim it by pre-emption. Large models train with sharded data parallelism, checkpoint asynchronously at an '
                  'interval set from the failure rate, and resume automatically. Every model is traceable to code, data and configuration.')))


# ------------------------------------------------------------------------------------------------ 6. Enterprise text-to-SQL assistant
def text_to_sql():
    return chapter('sd-case-text-to-sql', 'Case Study: Enterprise Text-to-SQL Assistant', 'Expert', NOTE, case('t2sql',
        problem='Business users want to ask questions of the data warehouse in plain English ("revenue by region last quarter") and get a correct '
                'answer, without writing SQL and without seeing data they are not allowed to see.',
        clarify=ul('How many tables, and how well documented?', 'Who are the users, and what is their current data access?', 'Must answers show the SQL?',
                   'Is the warehouse priced per query or per compute time?', 'What counts as correct: a certified metric definition or any reasonable SQL?',
                   'Follow-up questions in a conversation?'),
        functional=ul('Turn a question into SQL over approved data, run it with the user\'s permissions, return a table, chart and the SQL.',
                      'Use certified metric definitions (revenue, active customer) where they exist.', 'Ask for clarification when the question is ambiguous.',
                      'Explain assumptions ("last quarter = Q3 2026").'),
        nonfunctional=table(('Quality', 'Target (SLO)'), ('Accuracy', 'Execution accuracy on a benchmark of real questions above an agreed bar before launch'),
                            ('Safety', 'Read-only; no access beyond the user\'s own permissions'), ('Latency', 'Answer within 10 s P95 for typical questions'),
                            ('Cost', 'Bounded warehouse cost per question')),
        assumptions=ul('2,000 tables, of which about 150 curated tables cover most questions.', '3,000 users, 10,000 questions a day.',
                       'A semantic layer defines key metrics.'),
        capacity=py('''
            questions_per_day = 10_000
            peak_per_s = questions_per_day * 0.15 / 3600
            schema_tokens_all = 2_000 * 40 * 12                  # tables x columns x tokens per column description
            schema_tokens_retrieved = 8 * 40 * 12
            print(f"peak {peak_per_s:.2f} questions/s: load is small; accuracy and safety drive the design")
            print(f"full schema in the prompt: {schema_tokens_all:,} tokens (does not fit); retrieved 8 tables: {schema_tokens_retrieved:,} tokens")
            assert schema_tokens_retrieved < 8_000 < schema_tokens_all
        '''),
        architecture=arch('Text-to-SQL: retrieve the relevant schema and metric definitions, generate SQL, validate it, execute with the user\'s identity',
                          ('Understand', 'User question -> Assistant API -> Retrieve: tables, columns, metric definitions, example queries -> Clarify if ambiguous'),
                          ('Generate and check', 'Prompt with retrieved context -> LLM: SQL -> Validator: parse, read-only, allowed tables, cost estimate, row limit'),
                          ('Execute', 'Validator -> Warehouse as the user (row and column security) -> Result -> Answer: table, chart, SQL, assumptions\nAnswers, feedback ~> Evaluation set')),
        api=contract('''
            POST /v1/questions
            {"question": "Revenue by region last quarter", "conversation_id": "c-12"}

            200 OK
            {"sql": "SELECT region, SUM(net_revenue) ... WHERE order_date >= '2026-07-01' AND order_date < '2026-10-01' GROUP BY region",
             "assumptions": ["revenue = certified metric net_revenue", "last quarter = 2026-07-01 to 2026-09-30"],
             "rows": [["EMEA", 4120000.0], ...], "truncated": false}
        '''),
        data=table(('Store', 'Content'), ('Schema catalogue', 'tables, columns, descriptions, owners, sample values, join keys, popularity'),
                   ('Semantic layer', 'certified metrics and dimensions with their SQL'), ('Example store', 'verified question and SQL pairs, retrieved as examples'),
                   ('Evaluation set', 'questions with expected results, run on every change')),
        components=[p('**Schema retrieval** picks the handful of tables likely to answer the question from descriptions, column names, '
                      'past verified queries and popularity; the model never sees the whole warehouse.'),
                    p('**Validation before execution** is deterministic: the statement must parse, be a single read-only SELECT, touch only allowed '
                      'tables, and carry a row limit. The example below uses SQLite\'s own parser and query planner:'),
                    py('''
                        import sqlite3, re
                        db = sqlite3.connect(":memory:")
                        db.executescript("""
                            CREATE TABLE orders (id INTEGER, region TEXT, order_date TEXT, net_revenue REAL);
                            CREATE TABLE salaries (employee TEXT, amount REAL);
                            INSERT INTO orders VALUES (1,'EMEA','2026-08-01',100.0),(2,'APAC','2026-09-15',80.0),(3,'EMEA','2026-05-01',50.0);
                        """)
                        ALLOWED = {"orders"}

                        def validate(sql, limit=1000):
                            s = sql.strip().rstrip(";")
                            if ";" in s: return None, "multiple statements"
                            if not re.match(r"(?is)^\\s*(with|select)\\b", s): return None, "not a read-only query"
                            try:
                                plan = db.execute("EXPLAIN QUERY PLAN " + s).fetchall()        # parses and plans without running
                            except sqlite3.Error as e:
                                return None, f"invalid SQL: {e}"
                            used = {t.lower() for t in re.findall(r"(?i)\\b(?:from|join)\\s+([a-z_]+)", s)}
                            if not used <= ALLOWED: return None, f"tables not allowed: {sorted(used - ALLOWED)}"
                            return f"SELECT * FROM ({s}) LIMIT {limit}", "ok"

                        for sql in ["SELECT region, SUM(net_revenue) FROM orders WHERE order_date >= '2026-07-01' GROUP BY region",
                                    "SELECT * FROM salaries", "DELETE FROM orders", "SELECT 1; DROP TABLE orders", "SELECT regon FROM orders"]:
                            safe, why = validate(sql)
                            print(f"{why:<32} {sql[:55]}")
                            if safe: print("   ->", db.execute(safe).fetchall())
                        assert validate("DELETE FROM orders")[0] is None and validate("SELECT * FROM salaries")[0] is None
                    ''', 'Validation is defence in depth: the warehouse identity is also read-only and limited to the user\'s permissions.'),
                    p('**Metrics over raw SQL:** when a certified metric exists, the model selects the metric and dimensions and the semantic '
                      'layer writes the SQL, which removes the most common source of wrong answers: a plausible but non-standard definition.'),
                    p('**Self-correction:** if the database returns an error, the error and the SQL go back to the model once or twice; '
                      'empty or suspicious results are reported, not hidden.')],
        tech=table(('Layer', 'Options'), ('Catalogue', 'A data catalogue with descriptions and lineage (for example Unity Catalog, AWS Glue Data Catalog)'),
                   ('Semantic layer', 'dbt metrics or the warehouse\'s metric views'), ('Model', 'An LLM behind a gateway; smaller models for schema selection'),
                   ('Execution', 'The warehouse with per-user identity, row filters and column masks')),
        flow=ol('A sales manager asks for revenue by region last quarter.', 'Retrieval finds the orders fact table, region dimension and the certified net revenue metric.',
                'The model produces SQL using the metric; the validator checks it and adds a row limit.', 'The warehouse runs it as the manager, applying row filters for their territories.',
                'The answer shows the table, a chart, the SQL and the assumptions; the manager marks it correct, adding it to the example store.'),
        scale=ul('Low query volume; scaling concerns are catalogue size (retrieval, not prompts) and warehouse cost (cost estimates, caching of identical queries per permission set).'),
        failures=table(('Failure', 'Handling'), ('Wrong but valid SQL', 'The main risk: certified metrics, shown SQL and assumptions, evaluation set, feedback'),
                       ('Ambiguous question', 'Ask a clarifying question rather than guess'), ('Expensive query', 'Cost estimate or dry run; refuse or ask to narrow'),
                       ('Schema change breaks examples', 'Nightly validation of example SQL against the current schema')),
        correctness=ul('Execution accuracy measured by comparing result sets with expected results on a benchmark of real questions, per release.',
                       'Answers always show SQL and assumptions so users can check them.'),
        security=ul('Queries run with the user\'s own identity, so warehouse permissions decide what is visible; the assistant has no privileged account.',
                    'Read-only by construction; table allow-list; questions and results logged with access controls.',
                    'Column descriptions and sample values can carry injected text: they are reviewed catalogue content, and the validator still blocks unsafe SQL.'),
        observability=ul('Execution accuracy on the benchmark, validation failure reasons, clarification rate, user corrections, query cost and latency, tables most often missed by retrieval.'),
        dr=p('Stateless service; catalogue, examples and evaluation sets in replicated storage. If the assistant is down, users fall back to dashboards.'),
        cost=p('Warehouse compute can exceed model cost: estimate cost before running, cache results, and steer to aggregated tables.'),
        tradeoffs=table(('Decision', 'Option A', 'Option B', 'Chosen'), ('Generation', 'Free SQL over all tables', 'Metrics layer plus curated tables', 'Metrics first, free SQL over curated tables as a fallback'),
                        ('Identity', 'Service account', 'User\'s own identity', 'User identity: the warehouse enforces permissions')),
        follow=[('How do you measure correctness?', 'Execution accuracy: run generated and reference SQL and compare result sets on a benchmark of real, labelled questions.'),
                ('The model joins on the wrong key. How do you prevent it?', 'Document join paths in the catalogue, retrieve verified examples, prefer the semantic layer, and test the common joins.'),
                ('A user asks for something they cannot see. What happens?', 'The query runs as them, so the warehouse returns nothing or masked values; the assistant says access is restricted.'),
                ('How do you handle 2,000 tables?', 'Retrieve a few relevant tables using descriptions, popularity and examples; curate the most-used ones.'),
                ('Should it ever write data?', 'No. Writes go through governed pipelines, not a chat interface.')],
        principal=ul('Invest in the semantic layer and catalogue quality: they improve the assistant, dashboards and people at the same time.',
                     'Publish accuracy by domain so users know where to trust it.'),
        summary=p('The assistant retrieves the few relevant tables, metric definitions and verified examples, generates SQL (preferring certified '
                  'metrics), validates it deterministically as a single read-only query on allowed tables with a row limit, and runs it with the '
                  'user\'s own identity so warehouse permissions apply. Answers show SQL and assumptions; accuracy is measured by execution on a '
                  'benchmark of real questions.')))


def chapters():
    from sysdesign import ai_studies_b
    return [intro(), ai_search(), idp(), chatbot(), inference(), training(), text_to_sql()] + ai_studies_b.chapters()
