"""Data Science & ML track: in-depth guides written for the GenAI Engineering masterclass (genai-engineering/), which links to them.

Machine learning and data science material lives here, in the Learn section, so the masterclass never holds a second copy.
Each guide module runs its examples when the page is generated and embeds the real output. Generate with an interpreter that has
numpy, pandas, matplotlib, scikit-learn, pydantic, shap and torch (CPU); the
Generative AI guides (gen_*.py) also need transformers, peft, sentence-transformers, faiss-cpu, tiktoken and scipy (gen_agents: mcp and langgraph; gen_ops: mlflow and fastapi), and download models
from Hugging Face on first run. Generate one guide at a time on a machine with little RAM:
    <python> tools/ml_cards.py [module ...]
The build (build_site.py) only reads the generated guide sources in tools/guides/; it does not run these modules.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK = 'data-science'
G1, G2 = 'Foundations', 'Machine learning engineering'
GA = 'LLM engineering in depth'
GB = 'Agents, operations and security'

# module, file, title, card description, topics, group, page subtitle, letter
CARDS = [
 ('ml_math', 'Mathematics for AI Reference.html', 'Mathematics for AI',
  'NumPy and pandas preparation, vectors and matrices, similarity measures, eigenvectors and PCA, probability, Bayes, distributions, gradients and gradient descent, with every example run.',
  ['Linear algebra', 'Probability', 'Gradients'], G1,
  'The maths behind machine learning and LLMs, explained by running it: every formula comes with NumPy code and its real output, and no proofs.', 'M'),
 ('ml_dl', 'Deep Learning Reference.html', 'Deep Learning',
  'Neurons and activations, backpropagation by hand, losses, optimisers, initialisation, normalisation, PyTorch training loops, CNNs, RNNs and LSTMs, autoencoders, GANs, diffusion, transfer learning and GPUs.',
  ['PyTorch', 'Backpropagation', 'CNN / LSTM'], 'Deep learning',
  'How neural networks learn, built up from one neuron to CNNs, LSTMs and generative models, with every network trained in PyTorch and its real results shown.', 'D'),
 ('ml_nlp', 'NLP and Transformers Reference.html', 'NLP &amp; Transformers',
  'Text preprocessing, TF-IDF, word embeddings, BPE tokenisation, attention and self-attention in NumPy and PyTorch, positional encodings and RoPE, transformer blocks, BERT, GPT and T5, Mixture of Experts and a tiny GPT trained from scratch.',
  ['Attention', 'Tokenisers', 'GPT / BERT'], 'Deep learning',
  'The foundations of modern LLMs, from bag-of-words to a working transformer: every mechanism implemented, checked against PyTorch and explained with numbers.', 'N'),
 ('ml_eng', 'Machine Learning Engineering Reference.html', 'Machine Learning Engineering',
  'Learning types, splits, leakage and cross-validation, bias and variance, every core algorithm with scikit-learn, pipelines, tuning, SHAP, drift, feature stores, serving and retraining.',
  ['scikit-learn', 'XGBoost', 'Production ML'], G2,
  'From the bias-variance trade-off to models in production: each algorithm trained on realistic data with scikit-learn, compared, explained and monitored.', 'E'),
 # Generative AI track (the same generator; these guides run a real open-weights model on CPU)
 ('gen_llm', 'LLM Engineering Reference.html', 'LLM Engineering',
  'How an LLM produces text, tokens and cost, prompting measured on labelled data, structured outputs and validation, function calling, hallucination, retries and rate limits, caching, serving, evaluation and routing.',
  ['Structured outputs', 'Evaluation', 'Serving'], GA,
  'Building dependable features on language models, with every technique run against a real open-weights model and measured, including where it fails.', 'L'),
 ('gen_rag', 'Vector Search and RAG Reference.html', 'Vector Search &amp; RAG',
  'Embeddings, retrieval metrics, chunking strategies compared, FAISS indexes (IVF, HNSW, PQ), BM25 and hybrid search, cross-encoder reranking, filters and permissions, grounded answers, abstention and end-to-end evaluation.',
  ['Hybrid search', 'Reranking', 'RAG evaluation'], GA,
  'Retrieval-augmented generation built and measured end to end on a labelled corpus: every retrieval choice scored with recall, MRR and nDCG, and every answer checked.', 'V'),
 ('gen_ft', 'Fine-Tuning LLMs Reference.html', 'Fine-Tuning LLMs',
  'When to fine-tune, SFT data and loss masking, LoRA from scratch, a real LoRA fine-tune with PEFT, forgetting checks, int8, int4 and NF4 quantisation, QLoRA memory, DPO preference tuning and serving adapters.',
  ['LoRA / QLoRA', 'DPO', 'Quantisation'], GA,
  'Adapting open-weights models with LoRA, quantisation and preference tuning, with a real model fine-tuned and evaluated before and after.', 'F'),
 ('gen_agents', 'Agentic AI and MCP Reference.html', 'Agentic AI &amp; MCP',
  'Workflows versus agents, workflow patterns, LangGraph graphs with checkpoints and human approval, short- and long-term memory, supervisors, the Model Context Protocol with a real server and client, tool poisoning and pinning, and agent evaluation.',
  ['LangGraph', 'MCP', 'Agent evaluation'], GB,
  'Agents and tool-using workflows built with LangGraph and the official MCP Python SDK, with every graph, server and evaluation run and its real output shown.', 'A'),
 ('gen_ops', 'MLOps and LLMOps Reference.html', 'MLOps &amp; LLMOps',
  'The model lifecycle, MLflow experiment tracking, model registry and aliases, serving with FastAPI, canary and shadow releases, tracing LLM pipelines, prompt versioning, evaluation gates in CI, cost budgets, LLM serving capacity and cloud platforms.',
  ['MLflow', 'Tracing', 'Eval gates'], GB,
  'Taking models and LLM applications to production and keeping them healthy: tracking, registries, serving, tracing, evaluation gates and cost controls, all run.', 'O'),
 ('gen_sec', 'AI Security and Governance Reference.html', 'AI Security &amp; Governance',
  'The OWASP 2026 risk lists, prompt injection measured on a real model, output handling, PII redaction, excessive agency, model supply chain, RAG poisoning, unbounded consumption, red-teaming, NIST AI RMF and the EU AI Act.',
  ['Prompt injection', 'OWASP LLM Top 10', 'EU AI Act'], GB,
  'Attacks on LLM applications reproduced and defended against with measured results, and the frameworks and regulations that govern AI systems.', 'S'),
]
TRACK_OF = {m: 'gen-ai' for m in ('gen_llm', 'gen_rag', 'gen_ft', 'gen_agents', 'gen_ops', 'gen_sec')}
KICKER = {'gen-ai': 'Generative AI', TRACK: 'Data Science &amp; ML'}

ML_GUIDES = [(f, title, desc, topics, [TRACK_OF.get(mod, TRACK)], group)
             for mod, f, title, desc, topics, group, sub, letter in CARDS
             if os.path.exists(os.path.join(ROOT, 'tools', 'guides', f))]


def build(only=None):
    import importlib
    from docmerge import make_page
    CODE = '<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">'
    for mod, f, title, desc, topics, group, sub, letter in CARDS:
        if only and mod not in only:
            continue
        try:
            m = importlib.import_module(mod)
        except ModuleNotFoundError as e:
            if e.name == mod:
                continue
            raise
        sections = [(i, t, [b.replace('<code>', CODE) for b in blocks]) for i, t, blocks in m.sections()]
        make_page(ROOT, f, KICKER[TRACK_OF.get(mod, TRACK)], title, sub, sections, letter)
        print('built', f, len(sections), 'sections')


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    build(sys.argv[1:] or None)
