"""Content of the GenAI & Applied AI Engineering masterclass hub (tools/build_genai.py).

The hub curates: every chapter links to a section of an existing guide or page, and the build checks that the section exists.
Machine learning and data science chapters point at the Data Science & ML guides in the Learn section (tools/ml_cards.py).
Hours are planning estimates for a learner new to the topic, not measurements.
"""
PY = 'Python Reference.html'
MATH = 'Mathematics for AI Reference.html'
MLE = 'Machine Learning Engineering Reference.html'
MLB = 'Machine Learning Reference.html'
DL = 'Deep Learning Reference.html'
NLP = 'NLP and Transformers Reference.html'
GAI = 'Generative AI Reference.html'
GDE = 'GenAI for Data Engineers Reference.html'
SDAI = 'system-design/ai-genai-design/'
FG = 'faang-interview-preparation/'

# ---------------------------------------------------------------- modules (one hub tab each, when live)
# key, tab label, page title (two parts), lead, chapters: (title, what you learn, url)
MODULES = {
 'maths': dict(slug='maths/', tab='Mathematics for AI', t1='Mathematics', t2='for AI',
   lead='The maths behind models and LLMs, taught by running it: arrays and data preparation, vectors and matrices, similarity, eigenvectors, probability, '
        'Bayes, distributions, gradients and gradient descent, plus the Python that AI applications are built with.',
   why='Every later module uses these ideas: similarity search is a dot product, attention is a matrix multiplication, sampling is a probability '
       'distribution and training is gradient descent.',
   chapters=[
    ('NumPy: arrays, shapes and broadcasting', 'Shapes, vectorised operations and the broadcast bugs that make a model learn nothing.', (MATH, 'numpy')),
    ('pandas: cleaning and preparing data', 'Missing values, encoding and the order of steps that avoids leakage.', (MATH, 'pandas-prep')),
    ('Vectors, matrices and matrix multiplication', 'Dot products, norms, a neural network layer as a matrix product, and FLOP counts.', (MATH, 'linear-algebra')),
    ('Cosine, Euclidean and dot product similarity', 'Which measure to use for embeddings, and why normalised vectors make them agree.', (MATH, 'similarity')),
    ('Eigenvalues, eigenvectors and PCA', 'What A v = λ v means, and PCA from scratch in five lines.', (MATH, 'eigen')),
    ('Probability and statistics', 'Means versus percentiles, sampling and the margin of error on a test score.', (MATH, 'probability')),
    ('Conditional probability and Bayes\' theorem', 'Base rates, why most alerts are false alarms, and Naive Bayes from scratch.', (MATH, 'bayes')),
    ('Probability distributions, softmax and temperature', 'The distributions you meet in AI, and what the temperature setting actually does.', (MATH, 'distributions')),
    ('Derivatives, gradients and the chain rule', 'Numerical gradient checks and backpropagation through one neuron by hand.', (MATH, 'calculus')),
    ('Gradient descent from scratch', 'Fitting a line with no library, learning-rate limits and reading loss curves.', (MATH, 'gradient-descent')),
    ('Python for AI engineering', 'Type hints, Pydantic validation of model output, asyncio concurrency and retries with backoff.', (MATH, 'python-ai')),
    ('Interview questions', 'Ten questions on similarity, base rates, softmax, NaN losses and FLOPs.', (MATH, 'math-interview')),
   ],
   also=[('Python guide: pandas essentials', (PY, 'pandas')), ('Python guide: type hints', (PY, 'typing')),
         ('Python exercises in the browser', 'practice/python/exercises/')]),
 'ml': dict(slug='machine-learning/', tab='Machine Learning', t1='Machine Learning', t2='Engineering',
   lead='From the bias-variance trade-off to models in production: every core algorithm trained on the same realistic data set with scikit-learn, '
        'XGBoost and LightGBM, compared fairly, explained with SHAP, served behind a tested API and monitored for drift.',
   why='Most production AI systems still contain classic models (ranking, fraud, routing, churn), and LLM evaluation reuses the same discipline: '
       'clean splits, honest metrics, thresholds chosen from costs.',
   chapters=[
    ('Machine learning basics (beginner guide)', 'Regression, classification, clustering and evaluation at an introductory level.', (MLB, 'foundations')),
    ('Types of machine learning', 'Supervised, unsupervised, semi-supervised, self-supervised and reinforcement learning, and the churn data set.', (MLE, 'ml-types')),
    ('Splits, cross-validation and leakage', 'A demonstration where leakage turns random labels into 79% accuracy.', (MLE, 'ml-splits')),
    ('Bias, variance and regularisation', 'Underfitting and overfitting made visible, and what Ridge and Lasso change.', (MLE, 'ml-bias-variance')),
    ('Pipelines and feature engineering', 'ColumnTransformer pipelines, engineered features and feature selection.', (MLE, 'ml-pipelines')),
    ('Linear and logistic regression', 'Reading weights as odds, and why the linear baseline matters.', (MLE, 'ml-linear')),
    ('Trees, random forests and gradient boosting', 'Decision trees, Random Forest, XGBoost and LightGBM trained and compared.', (MLE, 'ml-trees')),
    ('SVM, KNN and Naive Bayes', 'Margin, neighbour and probabilistic models, and why scaling matters for distances.', (MLE, 'ml-svm-knn-nb')),
    ('Algorithm comparison and model selection', 'Same folds, same metric, and a comparison table of strengths and limits.', (MLE, 'ml-compare')),
    ('Evaluation metrics and thresholds', 'Precision, recall, ROC and PR AUC, calibration, and a threshold chosen from costs.', (MLE, 'ml-evaluation')),
    ('Missing data and imbalanced classes', 'Imputation choices, class weights and what they really change.', (MLE, 'ml-imbalance')),
    ('Hyperparameter tuning', 'Grid, random and Bayesian search, and why the best CV score is optimistic.', (MLE, 'ml-tuning')),
    ('Explainability: permutation importance, SHAP and LIME', 'Global and per-prediction explanations, and what they do not prove.', (MLE, 'ml-explain')),
    ('Clustering, PCA and anomaly detection', 'K-Means, DBSCAN, hierarchical clustering and Isolation Forest, with their failure modes.', (MLE, 'ml-unsupervised')),
    ('Production ML: serving, feature stores, drift and retraining', 'A tested FastAPI model service, PSI drift checks and retraining strategies.', (MLE, 'ml-production')),
    ('Interview questions', 'Fifteen questions from leakage to retraining design.', (MLE, 'ml-interview')),
   ],
   also=[('Beginner guide: neural networks', (MLB, 'neural')), ('Beginner guide: model deployment', (MLB, 'deployment')),
         ('ML system design chapter', SDAI + '#sd-ai-ml')]),
 'dl': dict(slug='deep-learning/', tab='Deep Learning', t1='Deep', t2='Learning',
   lead='How neural networks learn, from one neuron to CNNs, LSTMs, autoencoders and diffusion: backpropagation by hand and checked against PyTorch, '
        'optimisers, initialisation, normalisation, full training loops, transfer learning and GPU memory, with every network actually trained.',
   why='Transformers and LLMs are deep networks. Training failures, fine-tuning choices and GPU sizing all come back to the mechanics in this module.',
   chapters=[
    ('Perceptrons, neurons and networks', 'Weights, biases and why XOR needs a hidden layer.', (DL, 'dl-neurons')),
    ('Activation functions', 'ReLU, sigmoid, tanh, GELU and softmax, and where each saturates.', (DL, 'dl-activations')),
    ('Forward propagation and backpropagation', 'A 2-2-1 network by hand, checked against PyTorch autograd, and XOR learned.', (DL, 'dl-forward-backward')),
    ('Loss functions', 'MSE, cross-entropy and why you pass logits, not probabilities.', (DL, 'dl-losses')),
    ('Optimisers and learning-rate schedules', 'SGD, momentum and Adam on a steep valley; warm-up and cosine decay.', (DL, 'dl-optimisers')),
    ('Vanishing and exploding gradients', 'Gradient norms through 20 layers, and Xavier and He initialisation.', (DL, 'dl-gradients')),
    ('Normalisation, dropout and early stopping', 'BatchNorm versus LayerNorm, dropout modes and a full early-stopping loop.', (DL, 'dl-regularisation')),
    ('PyTorch essentials', 'Tensors, autograd, modules, data loaders and the five-line training step.', (DL, 'dl-pytorch')),
    ('Convolutional neural networks', 'A convolution by hand and a small CNN on handwritten digits.', (DL, 'dl-cnn')),
    ('RNN, LSTM and GRU', 'The adding problem: why a plain RNN fails across long gaps and gated cells do not.', (DL, 'dl-rnn')),
    ('Autoencoders and VAEs', 'Compression against PCA, and the reparameterisation trick.', (DL, 'dl-autoencoders')),
    ('GANs and diffusion models', 'The adversarial objective and the forward noising process in numbers.', (DL, 'dl-generative')),
    ('Transfer learning and fine-tuning', 'Frozen features, full fine-tuning and a real case of negative transfer.', (DL, 'dl-transfer')),
    ('PyTorch and TensorFlow', 'How the two frameworks compare, with the same model in Keras.', (DL, 'dl-tensorflow')),
    ('GPUs, memory and mixed precision', 'Bytes per parameter, bf16 versus fp16, and autocast.', (DL, 'dl-gpu')),
    ('Troubleshooting training', 'Overfit one batch first, and a symptom-to-fix table.', (DL, 'dl-troubleshooting')),
    ('Interview questions', 'Fifteen questions from backpropagation to GPU memory.', (DL, 'dl-interview')),
   ],
   also=[('Derivatives and the chain rule (maths)', (MATH, 'calculus')), ('Gradient descent from scratch (maths)', (MATH, 'gradient-descent')),
         ('Beginner guide: neural networks', (MLB, 'neural'))]),
 'nlp': dict(slug='nlp-transformers/', tab='NLP &amp; Transformers', t1='NLP and', t2='Transformers',
   lead='The foundations of modern LLMs, from bag-of-words to a working transformer: tokenisers, embeddings, attention, multi-head attention checked against '
        'PyTorch, positional encodings and RoPE, transformer blocks, BERT, GPT and T5, Mixture of Experts, the KV cache and a tiny GPT trained from scratch.',
   why='Every LLM behaviour that matters in engineering (token costs, context limits, latency, sampling settings) follows from the architecture in this module.',
   chapters=[
    ('Text preprocessing', 'Normalisation, stop words and stemming, and when transformers need none of it.', (NLP, 'nlp-preprocess')),
    ('Bag of words and TF-IDF', 'Keyword similarity and a TF-IDF ticket classifier.', (NLP, 'nlp-tfidf')),
    ('Word embeddings', 'From co-occurrence counts to Word2Vec to contextual vectors.', (NLP, 'nlp-embeddings')),
    ('Tokenisation: BPE, WordPiece and SentencePiece', 'Byte-pair encoding from scratch, and why token counts vary.', (NLP, 'nlp-tokenisers')),
    ('Sequence-to-sequence and the need for attention', 'Encoder-decoder RNNs, the bottleneck and teacher forcing.', (NLP, 'nlp-seq2seq')),
    ('Self-attention: queries, keys and values', 'Scaled dot-product attention with numbers, causal masks and the √d scale.', (NLP, 'nlp-attention')),
    ('Multi-head attention in PyTorch', 'A from-scratch layer that matches nn.MultiheadAttention exactly; MQA and GQA.', (NLP, 'nlp-multihead')),
    ('Positional encoding and RoPE', 'Sinusoidal encodings, and RoPE scores that depend only on relative position.', (NLP, 'nlp-positions')),
    ('The transformer block', "Residuals, normalisation and the feed-forward network, and GPT-2 small's 124M parameters counted.", (NLP, 'nlp-block')),
    ('BERT, GPT and T5', 'Encoder-only, decoder-only and encoder-decoder models and their training objectives.', (NLP, 'nlp-architectures')),
    ('Mixture of Experts', 'A top-2 router with a load-balancing loss; stored versus active parameters.', (NLP, 'nlp-moe')),
    ('Context windows and the KV cache', 'KV cache memory per token, prefill versus decode, and why output costs more.', (NLP, 'nlp-context')),
    ('Train a tiny GPT from scratch', 'A character-level GPT trained on CPU, and autoregressive generation.', (NLP, 'nlp-tiny-gpt')),
    ('Decoding: greedy, temperature, top-k and top-p', 'Each strategy implemented on real logits.', (NLP, 'nlp-decoding')),
    ('Interview questions', 'Fifteen questions from attention to the KV cache.', (NLP, 'nlp-interview')),
   ],
   also=[('Softmax and temperature (maths)', (MATH, 'distributions')), ('Matrix cost of attention (maths)', (MATH, 'linear-algebra')),
         ('What generative AI and LLMs are', (GAI, 'what')), ('LLM APIs: tokens, context and cost', (GDE, 'ai-llm-basics'))]),
 'llm': dict(slug='llm-engineering/', tab='LLM Engineering', t1='LLM', t2='Engineering',
   lead='How large language models behave and how to build reliable features on them: tokens, context and cost, prompting, calling a model from code, '
        'structured outputs and function calling, failure modes, evaluation and caching.',
   why='Most GenAI work is engineering around a model call: shaping the input, constraining and validating the output, and controlling latency and cost.',
   chapters=[
    ('What generative AI and LLMs are', 'Tokens, next-token prediction, context windows and model families.', (GAI, 'what')),
    ('LLM APIs: tokens, context and cost', 'Input and output tokens, stop reasons, and estimating the cost of a job before running it.', (GDE, 'ai-llm-basics')),
    ('Prompt engineering', 'Instructions, examples, roles and output formats that make prompts dependable.', (GAI, 'prompting')),
    ('Prompting for data work', 'Prompt patterns for classification, extraction and transformation tasks.', (GDE, 'ai-prompting')),
    ('Calling an LLM from Python', 'Requests, streaming, retries and timeouts from application code.', (GAI, 'api')),
    ('Structured outputs and function calling', 'JSON schemas, tool definitions and validating what comes back.', (GDE, 'ai-structured')),
    ('Structured extraction for pipelines', 'Turning documents into rows with validation and confidence handling.', (GAI, 'extraction')),
    ('Failure modes: hallucination and prompt injection', 'Why models invent facts, how injected instructions work, and the mitigations.', (GDE, 'ai-failures')),
    ('Cost, caching and performance', 'Prompt caching, batching, model choice and latency budgets.', (GAI, 'cost')),
    ('Evaluation, guardrails and safety', 'Test sets for prompts, automated checks and guardrails around the model.', (GAI, 'eval')),
    ('GenAI on cloud and data platforms', 'Where managed model services fit in a data platform.', (GAI, 'platforms')),
   ],
   also=[('Softmax, temperature and sampling (maths)', (MATH, 'distributions')), ('Pydantic validation of model output', (MATH, 'python-ai')),
         ('Generative AI interview questions', (GAI, 'faq'))]),
 'vectors': dict(slug='embeddings-vector-databases/', tab='Embeddings &amp; Vector DBs', t1='Embeddings and', t2='Vector Databases',
   lead='How text becomes vectors, how similarity search finds the nearest ones, and how to chunk, index and search documents at scale.',
   why='Retrieval quality decides RAG quality. Most poor answers trace back to chunking, the similarity measure or the index, not the language model.',
   chapters=[
    ('Similarity measures', 'Cosine, Euclidean and dot product, and when they agree.', (MATH, 'similarity')),
    ('Embeddings and vector search', 'What embeddings capture and how a vector search works.', (GAI, 'embeddings')),
    ('Embeddings and vector databases', 'Embedding models, dimensions, indexes and database choices.', (GDE, 'ai-embeddings')),
    ('Chunking and indexing strategies', 'Fixed, recursive and structure-aware chunking, overlap and metadata.', (GDE, 'ai-chunking')),
    ('Semantic search pipelines', 'Ingestion, embedding, indexing and query pipelines end to end.', (GDE, 'ai-search-pipeline')),
    ('Retrieval: keyword, vector and hybrid (design)', 'How retrieval is designed in a production RAG system.', SDAI + '#sd-ai-rag'),
   ],
   also=[('PCA and dimensionality (maths)', (MATH, 'eigen')), ('FLOPs and matrix shapes (maths)', (MATH, 'linear-algebra'))]),
 'rag': dict(slug='rag/', tab='RAG', t1='Retrieval-Augmented', t2='Generation',
   lead='Grounding model answers in your own documents: ingestion, chunking, retrieval, context construction, citations, evaluation, and the design of an '
        'enterprise-scale RAG platform.',
   why='RAG is the most common way to give an LLM current, private knowledge without retraining it, and the most common GenAI system design question.',
   chapters=[
    ('Retrieval-augmented generation', 'The RAG loop: retrieve, build the context, generate, cite.', (GAI, 'rag')),
    ('RAG for data engineers', 'Building the retrieval pipeline with the tools of a data platform.', (GDE, 'ai-rag')),
    ('Data engineering for GenAI', 'Ingestion, freshness, lineage and quality for documents.', (GAI, 'data-eng')),
    ('Chunking and indexing strategies', 'The chunking choices that most affect answer quality.', (GDE, 'ai-chunking')),
    ('GenAI and RAG system design', 'Ingestion, hybrid retrieval, grounding, security, evaluation and cost in one design.', SDAI + '#sd-ai-rag'),
    ('Case study: enterprise knowledge assistant', 'A full design with requirements, capacity, APIs, failures and follow-up questions.', SDAI + '#sd-case-enterprise-rag'),
   ],
   also=[('Evaluation, guardrails and safety', (GAI, 'eval')), ('Embeddings and vector databases module', 'genai-engineering/embeddings-vector-databases/')]),
 'agents': dict(slug='agentic-ai/', tab='Agentic AI', t1='Agentic', t2='AI',
   lead='From a single model call to tools, workflows and agents: function calling, the agent loop, when a deterministic workflow is the better design, '
        'and how to keep agents safe, observable and within budget.',
   why='Agents add autonomy and risk at the same time. Interviewers look for engineers who can say when not to use one, and how to bound one when they do.',
   chapters=[
    ('Tool use and agents', 'How a model requests tools and how the loop around it works.', (GAI, 'tools')),
    ('Tool usage and function-based agents', 'Defining tools, executing calls and returning results safely.', (GDE, 'ai-agents')),
    ('Task automation workflows', 'Deterministic workflows with model steps, and where they beat agents.', (GDE, 'ai-workflows')),
    ('Designing simple, dependable agent systems', 'Least privilege, budgets, human approval, idempotent tools and evaluation.', (GDE, 'ai-agent-design')),
    ('Agentic AI system design', 'Workflow or agent, core design elements and agentic data engineering.', SDAI + '#sd-ai-agents'),
    ('Case study: data engineering incident agent', 'A full design for an agent that investigates pipeline failures.', SDAI + '#sd-case-data-agent'),
   ],
   also=[('Retries, backoff and idempotency (Python)', (MATH, 'python-ai')), ('Failure modes: prompt injection', (GDE, 'ai-failures'))]),
 'design': dict(slug='ai-system-design/', tab='AI System Design', t1='AI and GenAI', t2='System Design',
   lead='Designing ML and GenAI systems the way senior and principal interviews expect: requirements, capacity, architecture, failure handling, security, '
        'cost and trade-offs, practised on full case studies.',
   why='At senior levels the model is a component. The interview tests whether you can design the system around it and defend the trade-offs.',
   chapters=[
    ('ML system design', 'Feature stores, training, registry, serving, monitoring and retraining.', SDAI + '#sd-ai-ml'),
    ('GenAI and RAG system design', 'Ingestion, retrieval, grounding, guardrails, evaluation and cost.', SDAI + '#sd-ai-rag'),
    ('Agentic AI system design', 'Workflows versus agents, tool permissions and observability.', SDAI + '#sd-ai-agents'),
    ('Case study: enterprise knowledge assistant (RAG)', 'Requirements to disaster recovery, with principal-level follow-ups.', SDAI + '#sd-case-enterprise-rag'),
    ('Case study: real-time recommendations', 'Candidate generation, ranking, feature freshness and latency budgets.', SDAI + '#sd-case-realtime-recs'),
    ('Case study: data engineering incident agent', 'An agent with read-only tools, approvals and audit.', SDAI + '#sd-case-data-agent'),
   ],
   also=[('System design hub', 'System Design Reference.html'), ('FAANG system design preparation', FG + 'system-design/'),
         ('Production ML: serving and drift', (MLE, 'ml-production'))]),
}
MODULE_ORDER = ['maths', 'ml', 'dl', 'nlp', 'llm', 'vectors', 'rag', 'agents', 'design']

# ---------------------------------------------------------------- the learning roadmap (9 stages)
# key, title, topics line, colour 1-4, module keys it opens, beginner hours, extra resources, in-depth status
STAGES = [
 dict(key='foundations', title='Python &amp; Mathematical Foundations', topics='NumPy, Pandas, probability, linear algebra', col=1, mods=['maths'], hours=40,
      res=[('Python guide', (PY, '')), ('Mathematics for AI', (MATH, ''))]),
 dict(key='ml', title='Machine Learning', topics='Algorithms, feature engineering, evaluation', col=2, mods=['ml'], hours=50,
      res=[('Machine Learning Engineering', (MLE, '')), ('Machine &amp; Deep Learning (beginner)', (MLB, ''))]),
 dict(key='dl', title='Deep Learning', topics='Neural networks, PyTorch, backpropagation', col=3, mods=['dl'], hours=45,
      res=[('Deep Learning guide', (DL, '')), ('Machine &amp; Deep Learning (beginner)', (MLB, 'neural'))]),
 dict(key='nlp', title='NLP &amp; Transformer Architecture', topics='Tokenisation, attention, embeddings, GPT, BERT', col=4, mods=['nlp'], hours=35,
      res=[('NLP &amp; Transformers guide', (NLP, '')), ('What LLMs are', (GAI, 'what'))]),
 dict(key='llm', title='Generative AI &amp; LLM Engineering', topics='Prompting, inference, structured outputs', col=1, mods=['llm'], hours=35, res=[]),
 dict(key='rag', title='Advanced RAG &amp; Fine-Tuning', topics='Vector search, reranking, LoRA, QLoRA', col=2, mods=['vectors', 'rag'], hours=45, res=[],
      next='Fine-tuning (LoRA, QLoRA, DPO, quantisation, GPU memory) and advanced retrieval (reranking, query rewriting, GraphRAG, RAG metrics) are planned modules.'),
 dict(key='agents', title='Agentic AI', topics='LangGraph, tool calling, MCP, agent workflows', col=3, mods=['agents'], hours=40, res=[],
      next='Framework walkthroughs (LangGraph and others) and a Model Context Protocol module are planned.'),
 dict(key='ops', title='Production AI &amp; LLMOps', topics='Deployment, evaluation, security, monitoring, cost', col=4, mods=[], hours=40,
      res=[('Production ML: serving, drift, retraining', (MLE, 'ml-production')), ('Evaluation, guardrails and safety', (GAI, 'eval')),
           ('Cost, caching and performance', (GAI, 'cost')), ('Failure modes and prompt injection', (GDE, 'ai-failures'))],
      next='Dedicated MLOps and LLMOps, and AI security and governance modules (serving with vLLM, KV cache, batching, OWASP LLM risks) are planned.'),
 dict(key='design', title='AI System Design &amp; FAANG Preparation', topics='Scalable architecture, projects, mock interviews', col=1, mods=['design'], hours=40,
      res=[('FAANG preparation hub', FG), ('AI / ML engineer role preparation', FG + 'roles/#ai-ml-engineer'), ('Mock interviews', FG + 'mock-interviews/')]),
]

# ---------------------------------------------------------------- role-based paths: stage key -> hours for this role (0 = skip)
ROLES = [
 dict(key='genai-app', name='GenAI Application Engineer',
      who='Software engineers building LLM features into products: chat, search, extraction and assistants.',
      pre='Python and HTTP APIs; basic SQL. No prior machine learning needed.',
      hours=dict(foundations=20, ml=15, dl=10, nlp=20, llm=35, rag=40, agents=35, ops=30, design=25),
      focus='Go deep on LLM engineering, RAG and agents; take maths and ML at the level needed to reason about embeddings and evaluation.'),
 dict(key='aiml', name='AI / ML Engineer',
      who='Engineers who train, evaluate and ship models, classic and generative.',
      pre='Python, NumPy and pandas; school-level algebra.',
      hours=dict(foundations=40, ml=50, dl=45, nlp=35, llm=25, rag=30, agents=20, ops=40, design=35),
      focus='The full path. Spend the most time on machine learning, deep learning and production.'),
 dict(key='de-genai', name='Data Engineer moving to GenAI',
      who='Data engineers who already run pipelines and want to build retrieval, extraction and agentic data workflows.',
      pre='Strong Python and SQL, pipelines and orchestration.',
      hours=dict(foundations=15, ml=25, dl=10, nlp=15, llm=30, rag=40, agents=30, ops=30, design=35),
      focus='Your data platform skills transfer to ingestion, chunking, indexing and evaluation. Skip the Python basics; focus on RAG, agents and LLMOps.'),
 dict(key='fde', name='Forward Deployed Engineer',
      who='Engineers who deploy AI products inside customer environments and adapt them to customer data and constraints.',
      pre='Python, APIs, cloud basics and customer-facing communication.',
      hours=dict(foundations=15, ml=15, dl=5, nlp=15, llm=35, rag=40, agents=40, ops=35, design=30),
      focus='Integration, retrieval over messy customer data, agents with real permissions, security reviews and troubleshooting in production.'),
 dict(key='senior', name='Senior AI Engineer',
      who='Engineers who own AI systems end to end and mentor others.',
      pre='Shipped at least one ML or LLM feature; comfortable with system design basics.',
      hours=dict(foundations=10, ml=25, dl=25, nlp=25, llm=25, rag=35, agents=30, ops=40, design=40),
      focus='Depth over breadth: evaluation, failure modes, cost and the trade-offs behind each design choice.'),
 dict(key='architect', name='AI Architect',
      who='Architects designing AI platforms, governance and reference architectures across teams.',
      pre='Solution or data architecture experience; cloud platforms.',
      hours=dict(foundations=10, ml=20, dl=10, nlp=20, llm=20, rag=30, agents=30, ops=40, design=50),
      focus='Platform choices, multi-tenant retrieval, security and governance, cost models and build-versus-buy decisions.'),
 dict(key='staff', name='Staff / Principal AI Engineer',
      who='Technical leaders setting AI direction across an organisation.',
      pre='Senior-level delivery of AI systems; leading cross-team designs.',
      hours=dict(foundations=5, ml=20, dl=20, nlp=25, llm=20, rag=30, agents=30, ops=40, design=50),
      focus='Strategy and judgement: when AI is the wrong tool, evaluation as a product, risk, cost at scale and organisation-wide platforms.'),
]
HORIZONS = [30, 60, 90, 180]
