"""Chapter: Transformers, attention, tokens and context windows (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/attention (numpy and the Python standard
library). All text is generated. Model sizes in the lab are illustrative. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'transformers-attention-tokens',
    'title': 'Transformers, Attention, Tokens and Context Windows: What the Model Sees and What It Costs',
    'description': 'Build a BPE tokenizer and attention by hand, see why JSON costs more than CSV, and plan '
                   'context windows and KV-cache memory in tokens.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with numpy 2.x. Provider token counting shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['AI, machine learning, deep learning and generative AI (this module).', 'Basic numpy (arrays and matrix multiplication).'],
    'objectives': [
        'Explain tokens and byte-pair encoding, and estimate token cost for different kinds of text.',
        'Compute scaled dot-product attention, with and without a causal mask.',
        'Explain why transformers need positional information.',
        'Plan what fits in a context window, and what to leave out.',
        'Estimate KV-cache memory for long contexts, and explain why it limits serving.',
    ],
    'why': '<p>Fenwick Advisory\'s first LLM prototype sent whole JSON exports and every table schema with each question. It was slow and expensive, and it often missed details in the middle of long prompts. Nobody on the team could say what the model actually "sees" (tokens, not characters), or why one prompt cost three times another of similar length.</p>'
           '<p>The lab builds the pieces. A byte-level BPE tokenizer trained on 600 lines of data-engineering text turns a SQL query into 8 tokens. New English words cost 0.70 tokens per character, and a Hindi sentence 2.79, because the tokenizer never saw that script. The same 20 rows cost 941 tokens as JSON and 326 as CSV. Hand-built attention shows "it" looking at "job" with weight 0.90, and a causal mask hides later words. Without scaling, a single key takes weight 1.000 at dimension 512. Attention alone cannot see word order until positional encodings are added. A greedy budget keeps whole table schemas within 400 or 800 tokens. Finally, the KV cache of an illustrative model grows from 1.05 GB at 8,000 tokens to 16.78 GB at 128,000.</p>',
    'roles': ['Data Engineer', 'ML Engineer', 'Data Architect', 'AI Application Developer'],
    'outcomes': ['Token-aware prompt and data design.', 'An intuition for attention.', 'Context and memory budgets.'],
    'concepts': {
        'simple': ul(
            '<strong>Token</strong>: the unit a model reads and writes. Often a word piece, sometimes a whole word or a single byte.',
            '<strong>Tokenizer</strong>: splits text into tokens and maps them to numbers. Each model family has its own.',
            '<strong>Context window</strong>: the most tokens (prompt plus output) a model can handle in one request.',
            '<strong>Attention</strong>: how each token decides which other tokens to use when building its meaning.'),
        'intermediate': '''
<p><strong>Byte-pair encoding (BPE).</strong> Start from bytes. Repeatedly merge the most frequent neighbouring pair into a new token. Text like the training data becomes few, long tokens; unfamiliar text falls back to short pieces or single bytes. Any text can be encoded, and decoding is exact. Token counts therefore depend on the tokenizer: the same prompt has different counts on different models, so count with the provider\'s own counter.</p>
<p><strong>What costs tokens.</strong> Pricing and limits are per token. Repeated keys in JSON, long identifiers, whitespace and scripts the tokenizer saw rarely all add tokens. For tabular data, CSV or a compact table format is often far cheaper than JSON (65% fewer tokens in the lab). Send only the columns and rows the task needs.</p>
<p><strong>Attention.</strong> Each token makes a query (what am I looking for?), a key (what do I contain?) and a value (what do I pass on?). Weights are softmax(Q·K / √d), and the output is the weighted sum of values. Dividing by √d keeps the scores from growing with dimension, which would make softmax pick a single token.</p>''',
        'advanced': '''
<p><strong>Causal masking.</strong> A model that generates text must not look at future tokens. The mask sets scores above the diagonal to minus infinity, so their weights are zero. Generation then runs token by token, each new token attending to all earlier ones.</p>
<p><strong>Position.</strong> Attention compares every token with every other, regardless of order. Shuffle the input and you get the same outputs, shuffled. Transformers therefore add position information: sinusoidal encodings (original paper), learned positions, or rotary encodings in most current LLMs.</p>
<p><strong>Multi-head attention and layers.</strong> Real models run many attention heads in parallel, each with its own projections, and stack dozens of layers with feed-forward blocks between them. Different heads learn different relationships, such as syntax, references or copying.</p>
<p><strong>KV cache.</strong> During generation, the keys and values of earlier tokens are kept so they are not recomputed. Memory is 2 × layers × KV heads × head size × tokens × bytes. It grows linearly with context and is held for each concurrent request. Grouped-query attention (fewer KV heads than query heads) is one way models reduce it.</p>''',
        'architect': '''
<p><strong>Context is a budget, not a dumping ground.</strong> Long contexts cost money, slow the first token and can dilute attention. Studies have found that models often use information at the start and end of a long context better than in the middle. Retrieve and rank what matters (Module 17), put instructions and key facts where they are used best, and measure.</p>
<p><strong>Plan in tokens.</strong> Budget the system prompt, retrieved context, conversation history and expected output. Reserve output space, and drop or summarise lower-value items first. Track token counts per request as a metric, like row counts in a pipeline.</p>
<p><strong>Data format is a design choice.</strong> Data engineers control what goes into prompts: column selection, row sampling, CSV against JSON, shortened identifiers with a legend. These choices often save more than switching models.</p>''',
    },
    'diagrams': [
        {'id': 'attn', 'title': 'Where "it" looks',
         'caption': 'Attention weights from the hand-built example: "it" puts 0.90 of its weight on "job".',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="at-t at-d" class="dg">
<title id="at-t">Attention weights for the word it</title>
<desc id="at-d">The sentence the job read orders then it failed. The word it attends mostly to job with weight 0.90, failed 0.05 and the rest 0.01 each.</desc>
<text class="dg-txt" x="20" y="40">the</text><text class="dg-txt" x="90" y="40">job</text><text class="dg-txt" x="160" y="40">read</text><text class="dg-txt" x="240" y="40">orders</text><text class="dg-txt" x="330" y="40">then</text><text class="dg-txt" x="410" y="40">it</text><text class="dg-txt" x="470" y="40">failed</text>
<rect class="dg-acc" x="88" y="50" width="36" height="54"/><rect class="dg-box" x="470" y="98" width="36" height="6"/>
<text class="dg-mut" x="80" y="125">0.90</text><text class="dg-mut" x="470" y="125">0.05</text>
<g class="dg-line"><line x1="415" y1="45" x2="110" y2="48"/></g></svg>'''},
        {'id': 'cost', 'title': 'Tokens per character',
         'caption': 'Text unlike the tokenizer\'s training data costs more tokens.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="tc-t tc-d" class="dg">
<title id="tc-t">Token cost by kind of text</title>
<desc id="tc-d">SQL like the training text 0.15 tokens per character, English with new words 0.70, German 0.80, Hindi in Devanagari 2.79. Twenty rows cost 941 tokens as JSON and 326 as CSV.</desc>
<text class="dg-txt" x="20" y="30">SQL (seen)</text><rect class="dg-box" x="200" y="18" width="20" height="14"/><text class="dg-mut" x="230" y="30">0.15</text>
<text class="dg-txt" x="20" y="58">English, new words</text><rect class="dg-box" x="200" y="46" width="98" height="14"/><text class="dg-mut" x="308" y="58">0.70</text>
<text class="dg-txt" x="20" y="86">German</text><rect class="dg-box" x="200" y="74" width="112" height="14"/><text class="dg-mut" x="322" y="86">0.80</text>
<text class="dg-txt" x="20" y="114">Hindi</text><rect class="dg-acc" x="200" y="102" width="390" height="14"/><text class="dg-mut" x="540" y="140">2.79</text></svg>'''},
    ],
    'lab': {
        'goal': 'Train a tokenizer, measure token costs, compute attention by hand and plan a context budget.',
        'setup': '<p>Python 3.10 or later with numpy. Runs in seconds on a laptop.</p>',
        'steps': [
            '<strong>Run</strong> <code>python tfm_lab.py</code>. Which kind of text is most expensive, and why?',
            '<strong>Train</strong> the tokenizer with 50 merges instead of 200. How do the SQL and CSV counts change?',
            '<strong>Change</strong> the toy query matrix so that "it" attends to "orders" instead.',
            '<strong>Remove</strong> the √d scaling and rerun step 4. Explain what happens to training signals when one weight is 1.000.',
            '<strong>Compute</strong> the KV cache for 50 concurrent requests of 32,000 tokens on the illustrative model.',
        ],
        'code': [
            tested('tfm.py: BPE tokenizer, attention, positions, budgets, KV cache', 'attention/tfm.py'),
            tested('tfm_lab.py', 'attention/tfm_lab.py', 'attention/tfm_lab'),
            tested('test_tfm.py', 'attention/test_tfm.py'),
        ],
        'verify': ul('SQL query: 8 tokens; Hindi: 2.79 tokens per character.', 'JSON 941 against CSV 326 tokens.', '"it" puts 0.90 on "job"; KV cache 16.78 GB at 128,000 tokens.'),
        'extend': ul('Add a "middle-out" truncation strategy and compare what it keeps.', 'Implement two attention heads with different projections.'),
    },
    'scenarios': [
        {'id': 'sc-json', 'title': 'Prompts full of JSON', 'industry': 'Consulting', 'kind': 'Token cost', 'context': 'Prototype sends query results.', 'architecture': 'LLM API.', 'volume': '2,000 requests a day.',
         'problem': 'High cost and latency.', 'symptoms': ul('Long prompts.', 'Repeated keys.'), 'impact': 'Budget overrun.',
         'investigation': ol('Count tokens per part of the prompt.'), 'root_cause': 'JSON rows with repeated keys, all columns.', 'mitigation': 'Trim columns.',
         'solution': 'CSV or compact tables, only needed columns and rows, counted per request.',
         'steps': ol('Measure.', 'Reformat.', 'Track tokens as a metric.'),
         'code': snippet('Count tokens with the provider (untested)', '''import anthropic

client = anthropic.Anthropic()
count = client.messages.count_tokens(
    model="claude-opus-5-5",
    messages=[{"role": "user", "content": csv_rows + "\\n\\nWhich region grew fastest?"}],
)
print(count.input_tokens)''', 'python', 'untested'),
         'alternatives': ul('Summarise data before sending.'), 'tradeoffs': 'Less raw detail.', 'validation': 'Same answers, fewer tokens.', 'monitoring': 'Tokens per request.',
         'interview': '"Format is a cost lever: CSV is often far cheaper than JSON."'},
        {'id': 'sc-middle', 'title': 'Details lost in the middle', 'industry': 'Consulting', 'kind': 'Context use', 'context': '40 schemas in one prompt.', 'architecture': 'Long context.', 'volume': '1 prompt.',
         'problem': 'Model ignored a key constraint.', 'symptoms': ul('Wrong joins.'), 'impact': 'Bad SQL suggestions.',
         'investigation': ol('Move the constraint; compare.'), 'root_cause': 'Too much context; key fact in the middle.', 'mitigation': 'Repeat key constraint near the question.',
         'solution': 'Retrieve only relevant schemas; put key facts near the question; evaluate.',
         'steps': ol('Rank.', 'Trim.', 'Place.', 'Evaluate.'), 'code': snippet('Budget', '''kept, used = fit_budget(ranked_schemas, budget=800, count=count_tokens)''', 'python', 'illustrative'),
         'alternatives': ul('Bigger context window.'), 'tradeoffs': 'Retrieval errors.', 'validation': 'Eval set accuracy.', 'monitoring': 'Context size.',
         'interview': '"Bigger windows are not a reason to fill them."'},
        {'id': 'sc-kv', 'title': 'Self-hosted model ran out of GPU memory', 'industry': 'Consulting', 'kind': 'Serving', 'context': 'Open model on own GPU.', 'architecture': 'Self-hosted.', 'volume': '20 concurrent users.',
         'problem': 'Out-of-memory at long contexts.', 'symptoms': ul('Crashes at peak.'), 'impact': 'Outages.',
         'investigation': ol('KV cache estimate.'), 'root_cause': 'Long contexts × concurrency.', 'mitigation': 'Limit context.',
         'solution': 'Cap context per request, limit concurrency, use models with grouped-query attention, or managed APIs.',
         'steps': ol('Estimate.', 'Cap.', 'Load test.'), 'code': snippet('Estimate', '''bytes = 2 * layers * kv_heads * head_dim * tokens * 2   # 16-bit values''', 'python', 'illustrative'),
         'alternatives': ul('Managed API.'), 'tradeoffs': 'Shorter context.', 'validation': 'Load test passes.', 'monitoring': 'GPU memory.',
         'interview': '"KV cache memory grows with tokens and with concurrent requests."'},
    ],
    'questions': [
        Q(1, 'E', 'token', 'Conceptual', 'What is a token?', 'Unit.', 'The unit a model reads and writes: a word piece, word or byte, defined by its tokenizer.', 'Foundations.', 'A word.', 'Counting characters.', 'Tokenizer-defined.'),
        Q(2, 'E', 'window', 'Conceptual', 'What does the context window limit?', 'Total.', 'The total tokens of input and output in one request.', 'Foundations.', 'Output only.', 'Forgetting output.', 'Input plus output.'),
        Q(3, 'E', 'csv', 'Multiple choice', 'Which format usually costs fewer tokens for tables?', 'Repetition.', 'CSV, because JSON repeats keys on every row.', 'Cost.', 'JSON.', 'Defaulting to JSON.', 'Compact formats.', '#lab',
          options=['CSV', 'Pretty-printed JSON', 'XML', 'JSON with long keys'], answer=0),
        Q(4, 'E', 'counts', 'Conceptual', 'Why do token counts differ between models?', 'Tokenizer.', 'Each model family has its own tokenizer and vocabulary.', 'Tokens.', 'They do not.', 'One estimate for all.', 'Provider counter.'),
        Q(5, 'I', 'scale', 'Scenario', 'Why divide attention scores by √d?', 'Saturation.', 'Dot products grow with dimension; without scaling softmax puts nearly all weight on one token (1.000 at d=512 in the lab).', 'Attention.', 'Speed.', 'Unscaled scores.', 'Keep softmax soft.', '#lab'),
        Q(6, 'I', 'position', 'Scenario', 'Why does a transformer need positional information?', 'Order.', 'Attention is order-blind; shuffled inputs give shuffled but identical outputs.', 'Architecture.', 'It does not.', 'Assuming order is known.', 'Add positions.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write scaled dot-product attention with an optional causal mask.', 'Formula.', "import numpy as np\ndef attention(Q, K, V, causal=False):\n    s = Q @ K.T / np.sqrt(Q.shape[-1])\n    if causal:\n        s = s + np.triu(np.full(s.shape, -1e9), k=1)\n    w = np.exp(s - s.max(axis=1, keepdims=True))\n    w = w / w.sum(axis=1, keepdims=True)\n    return w @ V, w", 'Attention.', 'No mask.', 'Forgetting scaling.', 'Softmax of scaled scores.', '#lab',
          output='each row of w sums to 1; with causal=True, w above the diagonal is 0'),
        Q(8, 'I', 'kv', 'Coding', 'Estimate KV-cache bytes per request.', 'Formula.', 'def kv(layers, kv_heads, head_dim, tokens, b=2):\n    return 2 * layers * kv_heads * head_dim * tokens * b', 'Serving.', 'Ignore.', 'Forgetting keys and values.', '2 × ...', '#lab',
          output='kv(32, 8, 128, 128_000) / 1e9 -> 16.78 GB'),
        Q(9, 'A', 'budget', 'Scenario', 'You have 40 schemas and a 8,000-token budget. What do you do?', 'Select.', 'Rank schemas by relevance, include whole relevant ones, reserve output tokens, summarise or drop the rest.', 'Context.', 'Truncate blindly.', 'Cutting mid-schema.', 'Rank and fit.', '#lab'),
        Q(10, 'A', 'middle', 'Scenario', 'A constraint in the middle of a long prompt is ignored. Fixes?', 'Placement.', 'Shorten context, put key facts and instructions near the question, and test with an eval set.', 'Context.', 'Bigger model.', 'Filling the window.', 'Trim and place.', '#concepts'),
        Q(11, 'A', 'lang', 'Scenario', 'Users write in Hindi and English. What do you plan for?', 'Tokens.', 'Higher token counts for some scripts: budget, cost and latency per language; measure with the provider counter.', 'Cost.', 'Same cost.', 'English-only estimates.', 'Measure per language.', '#lab'),
        Q(12, 'A', 'gqa', 'Scenario', 'Why do many models use fewer KV heads than query heads?', 'Memory.', 'Grouped-query attention shares keys and values across heads, cutting KV-cache memory and speeding generation.', 'Architecture.', 'Accuracy.', 'Ignoring serving cost.', 'Smaller cache.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the prompt data layer for Fenwick\'s assistant.', 'Budget.', 'Token budget per section; retrieval and ranking of schemas; compact formats; column and row selection; provider token counting; metrics per request; eval set for quality versus size.', 'Synthesis.', 'Send everything.', 'No measurement.', 'Budgeted context.', '#concepts'),
        Q(14, 'X', 'long', 'Open-ended', 'A vendor offers a much bigger context window. Does it remove the need for retrieval?', 'Trade-offs.', 'No: cost, latency and attention dilution still grow with context; retrieval keeps prompts small and relevant. Very large windows help for whole-document tasks.', 'Strategy.', 'Yes.', 'Filling windows.', 'Use both wisely.', '#concepts'),
        Q(15, 'X', 'self', 'Technology selection', 'Self-host an open model or use an API for long contexts?', 'Serving.', 'Self-hosting needs GPU memory for weights plus KV cache per request and engineering effort; APIs move that to the provider. Decide on volume, privacy, cost and team skills.', 'Choice.', 'Always self-host.', 'Ignoring KV cache.', 'Measure needs.', '#concepts'),
    ],
    'mistakes': [
        M('Counting characters, not tokens', 'Easy.', 'Wrong cost and limits.', 'Provider token counter.', 'None.'),
        M('Sending JSON exports', 'Convenient.', 'Many extra tokens.', 'Compact formats, fewer columns.', 'Small data.'),
        M('Filling the whole window', 'Bigger is better.', 'Cost, latency, lost details.', 'Retrieve and rank.', 'Whole-document tasks.'),
        M('Forgetting output tokens', 'Focus on prompt.', 'Truncated answers.', 'Reserve output budget.', 'None.')],
    'decision': {'intro': 'Which lever for which context problem?', 'rows': [
        ('High token cost', 'Compact formats, fewer columns', 'Cheap fix.'),
        ('Too many documents', 'Retrieval and ranking', 'Relevance.'),
        ('Missed details', 'Shorter context, key facts near question', 'Attention.'),
        ('GPU memory limits', 'Cap context, GQA models, managed API', 'Serving.')]},
    'assessment': {
        'quiz': [
            Z('SQL', 'Tokens for the SQL query?', ['8', '55', '17', '28'], 'Seen text.'),
            Z('Hi', 'Tokens per character for Hindi?', ['2.79', '0.15', '0.70', '1.00'], 'Rare script.'),
            Z('CSV', 'CSV saving over JSON?', ['65%', '10%', '30%', '90%'], 'Repeated keys.'),
            Z('It', 'Weight from "it" to "job"?', ['0.90', '0.14', '0.05', '1.00'], 'Hand-built.'),
            Z('Pos', 'Shuffled input without positions gives?', ['Same outputs, shuffled', 'Different outputs', 'An error', 'Zeros'], 'Order-blind.'),
            Z('KV', 'KV cache at 128,000 tokens?', ['16.78 GB', '1.05 GB', '128 MB', '64 GB'], 'Linear in tokens.')],
        'assignment': '<p>Take a prompt your team uses with data in it. Count its tokens by part, propose a cheaper format and selection, and write a token budget with reserved output.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: token breakdown 3, cheaper format 3, budget 2, quality check 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Tokens, not characters.', 'BPE merges frequent pairs.', 'softmax(QK/√d)V.', 'Causal mask hides the future.', 'Positions give order.', 'KV cache grows with tokens.'],
        'terms': [('BPE', 'Byte-pair encoding.'), ('Query/key/value', 'Attention inputs.'), ('Causal mask', 'No looking ahead.'), ('Positional encoding', 'Order information.'), ('KV cache', 'Stored keys and values.')],
        'configs': [('merges', 'tfm.py', 'Tokenizer size'), ('causal', 'tfm.py', 'Mask'), ('budget', 'tfm.py', 'Context budget'), ('kv_heads', 'tfm.py', 'Cache size')],
        'practices': ['Count with the provider counter.', 'Compact data formats.', 'Reserve output tokens.', 'Track tokens per request.'],
        'talking': ['What the model sees is tokens.', 'Context is a budget.', 'Format choices cut cost.']},
    'references': [
        {'title': 'Vaswani et al.: Attention Is All You Need', 'url': 'https://arxiv.org/abs/1706.03762', 'version': '2017', 'note': 'Transformer and scaled dot-product attention.'},
        {'title': 'Sennrich et al.: Neural Machine Translation of Rare Words with Subword Units', 'url': 'https://arxiv.org/abs/1508.07909', 'version': '2016', 'note': 'BPE for NLP.'},
        {'title': 'Liu et al.: Lost in the Middle', 'url': 'https://arxiv.org/abs/2307.03172', 'version': '2023', 'note': 'How models use long contexts.'},
        {'title': 'Ainslie et al.: GQA', 'url': 'https://arxiv.org/abs/2305.13245', 'version': '2023', 'note': 'Grouped-query attention.'},
        {'title': 'Jay Alammar: The Illustrated Transformer', 'url': 'https://jalammar.github.io/illustrated-transformer/', 'version': 'current', 'note': 'Visual explanation.'},
        {'title': 'Claude API: token counting', 'url': 'https://platform.claude.com/docs/en/build-with-claude/token-counting', 'version': 'current', 'note': 'Provider token counts.'},
        {'title': 'Claude API: context windows', 'url': 'https://platform.claude.com/docs/en/build-with-claude/context-windows', 'version': 'current', 'note': 'Context limits.'}],
}
