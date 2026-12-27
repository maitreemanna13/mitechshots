# GenAI & Applied AI Engineering Masterclass: audit and plan

Hub: `genai-engineering/` (built by `tools/build_genai.py`). Existing URLs are kept; `gen-ai.html`, the Generative AI
Engineer roadmap and the FAANG hub link to it.

## Rule: ML and data science content lives in the Learn section

Machine learning and data science material is written as Learn guides in the **Data Science & ML** track
(`tools/ml_cards.py`, generated with tested code and real outputs). The hub links to those guides; it never holds a
second copy.

## Audit: what exists and is reused

| Area | Existing material | Use |
|---|---|---|
| Python | Python Reference, Python for Data Engineers, `python/` reference, Python exercises | link |
| ML intro | Machine & Deep Learning guide (foundations, regression, classification, clustering, evaluation, ANN, CNN/RNN, features, tuning, imbalance, deployment) | keep as the beginner guide, link |
| GenAI | Generative AI guide (12 sections), GenAI for Data Engineers (11 sections) | link section by section |
| AI system design | `system-design/ai-genai-design/` (ML, RAG and agents chapters, plus 3 case studies) | link, extend later |
| Quizzes | `quizzes/generative-ai/` | link |
| Progress | `assets/progress.js` (MT_P), My learning | reuse (topics `ge-*`) |
| FAANG | `faang-interview-preparation/` | add an AI/ML/GenAI path |

## Gaps

(Before phase 1.) No maths-for-AI material; no in-depth ML engineering (SHAP, drift, feature stores, retraining); deep learning, NLP and
transformers only at intro level; nothing on fine-tuning, MCP, LLMOps serving (vLLM, KV cache, batching), AI security
(OWASP LLM), cloud AI paths, projects with runnable repos, a GenAI interview bank, or interactive tools.

## Phases

1. **Done (PR #24).** Hub frame with a tile tab grid; Learning Roadmap (9-stage path, 7 role paths with 30/60/90/180-day plans,
   hours and skip ticks); module pages for areas with real content; My Progress computed from ticks. New Learn guides:
   **Mathematics for AI** and **Machine Learning Engineering**. FAANG hub link.
2. **Done (phase 2).** Learn guides: **Deep Learning** (17 sections) and **NLP & Transformers** (15 sections; NumPy and PyTorch self-attention checked
   against `nn.MultiheadAttention`, RoPE, a tiny GPT trained on CPU). Hub tabs for both.
3. **Done (phase 3).** Generative AI track guides, run against a real open-weights model (SmolLM2-135M-Instruct) on CPU:
   **LLM Engineering** (prompting measured, structured outputs, tool loop, hallucination, retries, caching, serving, evaluation, routing),
   **Vector Search and RAG** (labelled fictional handbook in `tools/handbook.py`; chunking, FAISS indexes, BM25, hybrid, reranking, filters,
   abstention and answer metrics computed) and **Fine-Tuning LLMs** (LoRA from scratch and with PEFT, forgetting, NF4, QLoRA memory, DPO).
   Hub: new chapters appended to the LLM, vectors and RAG modules (tick ids are positional, so existing ticks keep their meaning) and a
   new Fine-Tuning module.
4. **Done (phase 4).** Generative AI track guides: **Agentic AI and MCP** (workflow patterns, LangGraph graphs with checkpoints and
   approval interrupts, memory with MiniLM, a supervisor graph, a real MCP server and client with the official Python SDK in-process and
   over stdio, tool poisoning and definition pinning, agent evaluation), **MLOps and LLMOps** (MLflow tracking, registry, aliases, prompt
   registry and tracing on SQLite; FastAPI with TestClient; shadow comparison of real models; bootstrap release gate; token budgets;
   KV-cache capacity; cloud services table) and **AI Security and Governance** (OWASP 2026 lists; prompt injection measured on SmolLM2;
   output handling; PII detection scored; tool policy engine; pickle vs safetensors; RAG poisoning; rate limiting; NIST AI RMF; EU AI Act;
   hash-chained audit log). Hub: agents chapters appended, new MLOps & LLMOps and AI Security & Governance modules; the roadmap's
   "planned" notes removed. Time-sensitive facts and their sources are in `tools/genai/SOURCES.md`; simulated traffic is labelled.
5. Split into three parts so depth is not traded for volume:
   - **5a, done.** AI system design: 11 new case studies on a new **AI Case Studies** track (`system-design/ai-case-studies/`), in the
     standard 23-step format with capacity maths and component sketches run at build time; with the 3 on the AI & GenAI Design page and
     fraud detection on the Data Engineering Design page, all 15 from the brief exist. Hub AI System Design module and FAANG design
     lists link them.
   - 5b. Interview bank (300+, by topic and level), quizzes (150+ with explanations, timed mocks) and cheat sheets.
   - 5c. Eight runnable projects with tests.
6. Interactive tools (gradient descent, attention, tokeniser, similarity, chunking, RAG simulator, token cost, GPU memory,
   prompt playground, model selection).

A tab appears only when its page has real content (no empty tabs).

## Testing

Every Python example runs at generation time (scikit-learn, NumPy, pandas, PyTorch CPU; from phase 3 also transformers, PEFT,
sentence-transformers and FAISS with models downloaded from Hugging Face; from phase 4 also mcp, langgraph, mlflow and fastapi) and its real output is shown. The machine has about 8 GB of
RAM: generate one guide at a time, or model jobs run out of memory;
examples that need a paid API or cloud are labelled untested. Then: full build, `check_links.py`, `content_checks.py`,
`smoke.mjs`, responsive check of the new templates, light and dark screenshots.
