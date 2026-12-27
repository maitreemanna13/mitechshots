"""Chapter: Interviews for AI and agentic AI development roles (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/interview_ai (Python standard library).
Model tiers, prices and quality factors are illustrative round numbers, not real vendor figures.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'interview-ai-agentic',
    'title': 'Interviews: AI and Agentic AI Development',
    'description': 'Prepare for AI engineering loops: size RAG and agent designs for quality, latency and cost, '
                   'and answer evaluation and safety questions.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Module 18 (AI and agentic data engineering).', 'Capstones 5 and 6.'],
    'objectives': [
        'Describe the rounds in AI and agentic AI engineering loops.',
        'Work out tokens, cost and latency for a request aloud.',
        'Choose a design that meets quality, latency and cost limits, and explain why.',
        'Explain why agents multiply cost and latency, and when they are worth it.',
        'Answer evaluation, safety and operations questions with concrete practices.',
    ],
    'why': '<p>AI engineering interviews have moved from "what is a transformer?" to "design this assistant so it is good enough, fast enough and affordable, and prove it". Interviewers want to see you reason about tokens, cost, latency and quality together, evaluate rather than guess, and design for safety and operations.</p>'
           '<p>The lab sizes an assistant against three limits: quality of at least 0.85, p95 latency of 3 seconds, and 1 cent a request. Of 24 single-call designs, the large model is too slow and the small one too weak. The cheapest design that meets all limits is the medium model with five chunks and a reranker, at 0.29 cents a request: cheaper than giving it eight chunks without a reranker. At 2 million requests a month it costs about 5,856 dollars, against 34,460 for the largest design. Turning the assistant into a four-step agent breaks the latency and cost limits; it needs a 10-second budget and 3 cents a request.</p>',
    'roles': ['AI Engineer', 'Applied ML Engineer', 'Agentic AI Developer', 'AI Platform Engineer'],
    'outcomes': ['Fluent cost and latency maths.', 'A design-trade-off pattern.', 'Prepared answers on evaluation and safety.'],
    'concepts': {
        'simple': ul(
            '<strong>Tokens</strong>: the units models read and write; cost and latency depend on them.',
            '<strong>Time to first token</strong>: how long before the answer starts appearing.',
            '<strong>p95 latency</strong>: the time within which 95% of requests finish.',
            '<strong>Reranker</strong>: a model that reorders retrieved passages so the best few go to the main model.',
            '<strong>Agent step</strong>: one model call in a loop of reasoning and tool use; each step adds cost and time.'),
        'intermediate': '''
<p><strong>The rounds.</strong> An AI system design round (a RAG assistant, an agent, a classification pipeline); a coding round (often Python with an API, evaluation code or data processing); an evaluation and experimentation round; a safety and responsible-AI discussion; and a behavioural round. Some loops add a take-home project.</p>
<p><strong>Request maths aloud.</strong> Input tokens are system prompt plus question plus k chunks; cost is input tokens times input price plus output tokens times output price; latency is retrieval plus time to first token plus output tokens divided by speed. Saying this aloud shows you can control a design.</p>
<p><strong>Quality is measured.</strong> In the lab, quality is the model\'s skill times the chance the answer is in the context. Real systems measure quality on an evaluation set; the structure of the trade-off is the same.</p>''',
        'advanced': '''
<p><strong>Rerankers beat more context.</strong> Five chunks with a reranker (quality 0.872, 0.29 cents) beat eight chunks without (same quality, 0.34 cents). Twelve chunks lowered quality slightly: long contexts dilute attention and cost more.</p>
<p><strong>Model choice.</strong> The large model gave the best quality but failed the latency limit; the small one failed quality whatever the retrieval. The answer depends on the limits, so ask for them before choosing. Mention routing: send easy questions to a small model and hard ones to a larger one, measured on the evaluation set.</p>
<p><strong>Agents multiply.</strong> Four steps multiplied model cost and latency by about four. Use agents when the task needs tool use and decisions you cannot fix in code; otherwise a workflow with one or two calls is cheaper, faster and easier to test.</p>''',
        'architect': '''
<p><strong>Evaluation answers.</strong> A golden set built from real questions, offline metrics (retrieval recall, groundedness, task success), online signals (feedback, escalations), regression gates on every prompt or model change, and periodic human review.</p>
<p><strong>Safety answers.</strong> Least-privilege tools, a policy outside the model for actions, untrusted content treated as data, permission-aware retrieval, logging and red-teaming. Use the capstone 5 and 6 results as evidence.</p>
<p><strong>Operations answers.</strong> Pin model versions, track cost and latency per route, cache stable prefixes, set timeouts and fallbacks, and alert on quality drift as well as errors.</p>''',
    },
    'diagrams': [
        {'id': 'request', 'title': 'Where tokens, time and money go',
         'caption': 'One RAG request, worked in the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="ai-t ai-d" class="dg">
<title id="ai-t">RAG request budget</title>
<desc id="ai-d">Retrieval 0.15 seconds, optional reranker 0.12 seconds, model call with 2,410 input tokens and 150 output tokens: time to first token plus generation. Cost is input tokens times input price plus output tokens times output price.</desc>
<rect class="dg-box" x="10" y="30" width="120" height="60"/><text class="dg-txt" x="20" y="55">retrieve</text><text class="dg-mut" x="20" y="78">0.15 s</text>
<rect class="dg-box" x="145" y="30" width="120" height="60"/><text class="dg-txt" x="155" y="55">rerank</text><text class="dg-mut" x="155" y="78">0.12 s</text>
<rect class="dg-acc" x="280" y="30" width="200" height="60"/><text class="dg-txt" x="290" y="55">model: 2,410 in</text><text class="dg-mut" x="290" y="78">first token + 150 out</text>
<rect class="dg-box" x="495" y="30" width="155" height="60"/><text class="dg-txt" x="505" y="55">answer</text><text class="dg-mut" x="505" y="78">p95 = avg x 1.6</text>
<line class="dg-line" x1="130" y1="60" x2="145" y2="60"/><line class="dg-line" x1="265" y1="60" x2="280" y2="60"/><line class="dg-line" x1="480" y1="60" x2="495" y2="60"/></svg>'''},
        {'id': 'choice', 'title': 'Which designs meet the limits',
         'caption': 'Quality 0.85, p95 3 s, 1 cent; from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="ac-t ac-d" class="dg">
<title id="ac-t">Design choice under limits</title>
<desc id="ac-d">Large model: quality high but p95 above 3 seconds. Small model: fast and cheap but quality below 0.85. Medium model with 5 chunks and a reranker: meets all limits at 0.29 cents. A 4-step agent breaks latency and cost limits.</desc>
<rect class="dg-box" x="10" y="10" width="150" height="110"/><text class="dg-txt" x="20" y="36">large</text><text class="dg-mut" x="20" y="62">too slow</text><text class="dg-mut" x="20" y="86">p95 4.2-4.4 s</text>
<rect class="dg-acc" x="175" y="10" width="150" height="110"/><text class="dg-txt" x="185" y="36">medium k5 +rr</text><text class="dg-mut" x="185" y="62">meets all</text><text class="dg-mut" x="185" y="86">0.29 cents</text>
<rect class="dg-box" x="340" y="10" width="150" height="110"/><text class="dg-txt" x="350" y="36">small</text><text class="dg-mut" x="350" y="62">too weak</text><text class="dg-mut" x="350" y="86">max 0.784</text>
<rect class="dg-box" x="505" y="10" width="150" height="110"/><text class="dg-txt" x="515" y="36">4-step agent</text><text class="dg-mut" x="515" y="62">p95 8.4 s</text><text class="dg-mut" x="515" y="86">1.05 cents</text></svg>'''},
    ],
    'lab': {
        'goal': 'Work out tokens, cost, latency and quality for 24 RAG designs, find the cheapest that meets the limits, and see what an agent loop does to the budget.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>budget.py</code> holds three illustrative model tiers, token sizes, retrieval and reranker costs, a p95 factor, the limits, a design calculator, a search over models, chunk counts and reranking, and an explanation of failed limits.</p>',
        'steps': [
            '<strong>Run</strong> <code>python budget_lab.py</code> and repeat the worked example aloud.',
            '<strong>Add</strong> a router: 70% of questions go to the small model. What blended quality and cost do you need?',
            '<strong>Add</strong> prompt caching that makes the system prompt 90% cheaper. Does the choice change?',
            '<strong>Replace</strong> the illustrative numbers with measured ones from a provider you use.',
        ],
        'code': [
            tested('budget.py: request maths and design search', 'interview_ai/budget.py'),
            tested('budget_lab.py', 'interview_ai/budget_lab.py', 'interview_ai/budget_lab'),
            tested('test_budget.py', 'interview_ai/test_budget.py'),
            snippet('Evaluation gate in CI (untested)', '''results = run_eval(golden_set, pipeline=candidate)
assert results.groundedness >= 0.95
assert results.answer_quality >= baseline.answer_quality - 0.01
assert results.p95_latency_s <= 3.0
assert results.cost_per_request <= 0.01
assert results.unsafe_actions == 0''', 'python', 'untested'),
        ],
        'verify': ul('Worked example: 2,410 input tokens, $0.0025, p95 2.24 s, quality 0.821.', 'Cheapest feasible: medium, 5 chunks, reranker, $0.0029.', '2 million requests: about $5,856 against $34,460.', '4-step agent: no design meets the limits; with 10 s and $0.03: medium k5 reranker, $0.0105, p95 8.4 s.'),
        'extend': ul('Add a small-model classifier that decides whether retrieval is needed.', 'Model streaming: limit time to first token instead of total time.'),
    },
    'scenarios': [
        {'id': 'sc-biggest', 'title': '"Just use the biggest model"', 'industry': 'Interviewing', 'kind': 'Design round', 'context': 'Prompt: an internal policy assistant for 9,000 staff.', 'architecture': 'RAG design round.', 'volume': '2 million requests a month.',
         'problem': 'Candidate chose the largest model without numbers.', 'symptoms': ul('Interviewer asked about latency and cost.'), 'impact': 'Weak judgement signal.',
         'investigation': ol('Work out the request maths.'), 'root_cause': 'No limits asked.', 'mitigation': 'Ask limits first.',
         'solution': 'Ask for quality, latency and cost limits; compute; choose medium with a reranker; mention routing.',
         'steps': ol('Limits.', 'Maths.', 'Options.', 'Choice.'),
         'code': snippet('Spoken maths (untested)', '''600 system + 60 question + 5 x 350 chunks = 2,410 input tokens
2,410 x $0.80/M + 150 x $4/M ~ $0.0025, plus reranker ~ $0.0029
0.15 + 0.12 + 0.5 + 150/200 = 1.5 s average, ~2.4 s p95''', 'text', 'untested'),
         'alternatives': ul('Fine-tune a small model.'), 'tradeoffs': 'Evaluation effort.', 'validation': 'Meets limits on the golden set.', 'monitoring': 'Cost and latency per route.',
         'interview': '"The right model is the cheapest one that meets the limits on my evaluation set."'},
        {'id': 'sc-agent', 'title': 'An agent where a workflow would do', 'industry': 'Interviewing', 'kind': 'Agent design', 'context': 'Prompt: summarise daily pipeline failures.', 'architecture': 'Agent versus workflow.', 'volume': 'Hundreds a day.',
         'problem': 'Candidate proposed a multi-step autonomous agent.', 'symptoms': ul('4x cost and latency.'), 'impact': 'Over-engineering.',
         'investigation': ol('Is the path fixed?'), 'root_cause': 'Agent as default.', 'mitigation': 'Workflow first.',
         'solution': 'A fixed workflow (collect, summarise) with one call; agent only for investigation with tools.',
         'steps': ol('Fix the path in code.', 'One call.', 'Agent for open-ended parts.'),
         'code': snippet('Workflow (untested)', '''failures = query_failures(date)
summary = llm(summarise_prompt(failures))   # one call, testable
post(summary)''', 'python', 'untested'),
         'alternatives': ul('Agent for all.'), 'tradeoffs': 'Less flexible.', 'validation': 'Cheaper, same quality.', 'monitoring': 'Calls per run.',
         'interview': '"Use an agent when the path cannot be written in code."'},
        {'id': 'sc-eval', 'title': '"How would you know it works?"', 'industry': 'Interviewing', 'kind': 'Evaluation', 'context': 'Evaluation round.', 'architecture': 'RAG assistant.', 'volume': 'One question.',
         'problem': 'Candidate answered "user feedback".', 'symptoms': ul('No offline evaluation.'), 'impact': 'Weak signal.',
         'investigation': ol('List evaluation layers.'), 'root_cause': 'Demo mindset.', 'mitigation': 'Prepare an evaluation answer.',
         'solution': 'Golden set, retrieval and answer metrics, groundedness, safety tests, CI gate, online signals, human review.',
         'steps': ol('Build set.', 'Metrics.', 'Gate.', 'Monitor.'),
         'code': snippet('Golden set row (untested)', '''{"user": "ben", "question": "What is the hotel limit in London?",
 "gold_doc": "travel-v2", "answer_contains": "250 pounds", "must_refuse": false}''', 'json', 'untested'),
         'alternatives': ul('LLM-as-judge only.'), 'tradeoffs': 'Building the set.', 'validation': 'Gate in CI.', 'monitoring': 'Drift.',
         'interview': '"Feedback is a signal; the golden set is the test."'},
    ],
    'questions': [
        Q(1, 'E', 'tokens', 'Conceptual', 'What makes up the input tokens of a RAG request?', 'Parts.', 'System prompt, question and retrieved chunks.', 'Foundations.', 'Output only.', 'Ignoring context size.', 'Sum.'),
        Q(2, 'E', 'latency', 'Conceptual', 'What makes up response latency?', 'Parts.', 'Retrieval, reranking, time to first token and output tokens divided by speed.', 'Foundations.', 'Network only.', 'Ignoring output length.', 'Sum.'),
        Q(3, 'E', 'agent', 'Multiple choice', 'What happens to cost and latency when one call becomes a four-step agent?', 'Multiply.', 'Both rise roughly fourfold.', 'Agents.', 'Unchanged.', 'Agents by default.', 'x4.', '#lab',
          options=['Both rise roughly fourfold', 'Both stay the same', 'Cost rises, latency falls', 'Only latency rises'], answer=0),
        Q(4, 'E', 'rerank', 'Conceptual', 'What does a reranker do?', 'Order.', 'Reorders retrieved passages so the best few go to the model.', 'Retrieval.', 'Generates answers.', 'More chunks instead.', 'Rerank.'),
        Q(5, 'I', 'worked', 'Scenario', 'Work out cost and p95 for the medium model with five chunks.', 'Maths.', '2,410 input tokens; $0.0025; 1.40 s average, 2.24 s p95.', 'Design.', 'Guess.', 'Silent maths.', 'Aloud.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute cost, latency and quality for a design.', 'Formula.', "def design(model, k, rerank, steps=1):\n    m = MODELS[model]\n    tokens_in = SYSTEM_TOKENS + QUESTION_TOKENS + k * CHUNK_TOKENS\n    per_call = tokens_in * m['p_in'] / 1e6 + OUTPUT_TOKENS * m['p_out'] / 1e6\n    cost = steps * per_call + (RERANK_COST if rerank else 0)\n    latency = RETRIEVAL_S + (RERANK_S if rerank else 0) + steps * (m['ttft'] + OUTPUT_TOKENS / m['tps'])\n    quality = m['skill'] * recall(k, rerank) - 0.004 * max(0, k - 8)\n    return dict(cost=cost, p95_s=latency * P95_FACTOR, quality=quality)", 'Design.', 'Ignore output tokens.', 'No quality model.', 'Code.', '#lab',
          output='   medium    5     yes   0.0029    2.4    0.872  meets all limits  <- cheapest that meets all'),
        Q(7, 'I', 'more', 'Scenario', 'Why not just give the model more chunks?', 'Diminishing.', 'Cost rises, attention dilutes; 12 chunks scored lower than 8; a reranker gave the same quality for less.', 'Retrieval.', 'More is better.', 'Context stuffing.', 'Rerank.', '#lab'),
        Q(8, 'I', 'limits', 'Conceptual', 'Why ask for limits before choosing a model?', 'Criteria.', 'The best choice depends on quality, latency and cost limits; without them any choice is a guess.', 'Design.', 'Pick the best model.', 'No criteria.', 'Ask.'),
        Q(9, 'A', 'routing', 'Architecture design', 'Design model routing for the assistant.', 'Route.', 'A classifier or rules send easy questions to the small model and hard ones to medium; measure blended quality and cost on the golden set; fallback on low confidence.', 'Cost.', 'One model.', 'Unmeasured routing.', 'Route.', '#concepts'),
        Q(10, 'A', 'eval', 'Scenario', 'Answer: "How would you know the assistant works?"', 'Layers.', 'Golden set, retrieval recall, groundedness, task success, safety tests, CI gate, online signals, human review.', 'Evaluation.', 'User feedback.', 'Demo mindset.', 'Layers.', '#scenarios'),
        Q(11, 'A', 'safety', 'Scenario', 'Answer: "How do you stop an agent doing something harmful?"', 'Controls.', 'Least-privilege tools, action policy outside the model, approvals for writes, untrusted content as data, logging, red-teaming.', 'Safety.', 'A careful prompt.', 'Prompt-only safety.', 'Policy.', '#concepts'),
        Q(12, 'A', 'ops', 'Configuration', 'What do you monitor in production?', 'Signals.', 'Quality drift, groundedness, cost and latency per route, refusal and escalation rates, errors and timeouts, model version.', 'Operations.', 'Uptime only.', 'No quality monitoring.', 'Monitor.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design an AI assistant for 2 million requests a month within $10k.', 'End to end.', 'Limits, request maths, medium model with reranker (~$5.9k), permission-aware retrieval, evaluation gate, routing, caching, monitoring.', 'Synthesis.', 'Largest model.', 'No numbers.', 'Design.', '#lab'),
        Q(14, 'X', 'agentcase', 'Architecture design', 'When is a 4-step agent worth 10 seconds and 1 cent?', 'Value.', 'When the task needs tools and decisions (investigations, multi-system actions) and saves far more time than it costs; otherwise use a workflow.', 'Agents.', 'Always.', 'Agents by default.', 'Value.', '#scenarios'),
        Q(15, 'X', 'prepare', 'Open-ended', 'Plan preparation for an AI engineer loop.', 'Plan.', 'Request maths fluency, two designs with evaluation and safety, capstone 5 and 6 walkthroughs, coding practice with APIs and eval code.', 'Preparation.', 'Read papers only.', 'No practice.', 'Plan.', '#concepts'),
    ],
    'mistakes': [
        M('Biggest model by default', 'Best quality.', 'Too slow or costly.', 'Cheapest meeting limits.', 'Hard tasks with loose limits.'),
        M('Stuffing context', 'More information.', 'Cost and dilution.', 'Reranker.', 'Very short chunks.'),
        M('Agents for fixed paths', 'Fashion.', 'Cost and latency x steps.', 'Workflows.', 'Open-ended tasks.'),
        M('Feedback as the only evaluation', 'Easy.', 'Late, biased signal.', 'Golden set and gates.', 'None.'),
        M('Safety by prompt alone', 'Quick.', 'Bypassable.', 'Policy outside the model.', 'None.'),
        M('No numbers in design answers', 'Uncertainty.', 'Weak signal.', 'Request maths aloud.', 'None.')],
    'decision': {'intro': 'Design choices in AI interview answers.', 'rows': [
        ('Model', 'Cheapest that meets measured limits', 'Cost and latency.'),
        ('Context', 'Fewer chunks with a reranker', 'Quality per cent.'),
        ('Agent or workflow', 'Workflow unless tools and decisions are needed', 'Cost x steps.'),
        ('Release', 'Evaluation gate on every change', 'No regressions.')]},
    'assessment': {
        'quiz': [
            Z('Tokens', 'Input tokens for medium with 5 chunks?', ['2,410', '1,750', '3,460', '660'], 'Sum.'),
            Z('Best', 'Cheapest design meeting all limits?', ['Medium, 5 chunks, reranker', 'Large, 3 chunks, reranker', 'Small, 12 chunks', 'Medium, 12 chunks'], 'Limits.'),
            Z('Large', 'Why did the large model fail?', ['p95 latency', 'Quality', 'Cost at k=3', 'Recall'], 'Too slow.'),
            Z('Small', 'Why did the small model fail?', ['Quality', 'Latency', 'Cost', 'Tokens'], 'Too weak.'),
            Z('Month', 'Monthly cost of the chosen design?', ['About $5,856', 'About $34,460', 'About $585', 'About $20,000'], '2 million.'),
            Z('Agent', 'Agent p95 with the relaxed limits?', ['8.4 s', '2.4 s', '4.2 s', '3.0 s'], 'Four steps.')],
        'assignment': '<p>Prepare two AI system design answers (an assistant and an agent) with request maths, limits, options and a choice, plus evaluation, safety and operations sections. Check your maths with the lab. Record yourself giving one in 30 minutes.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: maths 3, trade-offs 3, evaluation and safety 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Ask limits first.', 'Tokens, cost, latency aloud.', 'Rerankers beat more chunks.', 'Agents multiply cost and time.', 'Golden set and gates.', 'Policy outside the model.'],
        'terms': [('TTFT', 'Time to first token.'), ('p95', '95th percentile.'), ('Reranker', 'Reorders passages.'), ('Routing', 'Model per request.'), ('Golden set', 'Evaluation questions.')],
        'configs': [('MODELS', 'budget.py', 'Illustrative tiers'), ('LIMITS', 'budget.py', 'Quality, p95, cost'), ('recall', 'budget.py', 'Context recall'), ('search', 'budget.py', 'Design search')],
        'practices': ['Practise request maths.', 'Keep a golden set.', 'Measure before choosing models.', 'Prefer workflows.'],
        'talking': ['Cheapest model that meets the limits.', 'Feedback is a signal; the golden set is the test.', 'Agents when the path cannot be coded.']},
    'references': [
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Workflows versus agents.'},
        {'title': 'Chip Huyen: AI Engineering', 'url': 'https://www.oreilly.com/library/view/ai-engineering/9781098166298/', 'version': '2025', 'note': 'Evaluation and operations.'},
        {'title': 'OWASP Top 10 for LLM Applications', 'url': 'https://owasp.org/www-project-top-10-for-large-language-model-applications/', 'version': '2025', 'note': 'Safety questions.'},
        {'title': 'Ragas documentation', 'url': 'https://docs.ragas.io/', 'version': 'current', 'note': 'RAG evaluation metrics.'}],
}
