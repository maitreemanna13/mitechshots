"""Chapter: AI, machine learning, deep learning and generative AI (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/genai_basics (numpy and the Python
standard library). All messages are generated. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'ai-ml-dl-genai',
    'title': 'AI, Machine Learning, Deep Learning and Generative AI: One Task, Four Approaches',
    'description': 'Rules, logistic regression, a small neural network and a next-word model on one data '
                   'engineering task, to show what each approach can and cannot do.',
    'level': 'F', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with numpy 2.x. No external models or paid APIs.',
    'lab_minutes': 35,
    'prerequisites': ['Python for data engineering basics.', 'No machine learning background needed.'],
    'objectives': [
        'Tell AI, machine learning, deep learning and generative AI apart, with an example of each.',
        'Explain how a model learns weights from labelled examples, and why it fails on new wording.',
        'Explain what a language model does: predict the next token, then sample.',
        'Explain how temperature changes generated text, and why fluent output can be false.',
        'Choose the simplest approach that meets a data engineering need.',
    ],
    'why': '<p>Fenwick Advisory\'s on-call engineers spend hours sorting pipeline failure messages into causes: schema, network, memory or permission. Someone proposed "using AI". The architect\'s first job is to ask which kind of AI. Hand-written rules, a trained classifier, a neural network and a large language model have very different costs, failure modes and data needs.</p>'
           '<p>The lab tries all four on 400 generated training messages and 200 test messages. Ten keyword rules score only 0.605, because the first matching rule wins and words overlap between causes. Logistic regression (336 weights) and a one-hidden-layer network (1,412 weights) both score 1.000 on messages like the training data. On ten hand-written messages with new wording, they drop to 0.700 and 0.800, and rules to 0.200. Given a message with no known words at all, the network still answers. Finally, a bigram language model generates log lines. At low temperature they are repetitive; at higher temperature 146 of 200 samples are new sentences. Some, such as "access denied for exceeding memory limits", read fluently but describe nothing real.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Analytics Engineer', 'Technical Lead'],
    'outcomes': ['A clear vocabulary for AI discussions.', 'A feel for how models learn and fail.', 'A rule of thumb for choosing an approach.'],
    'concepts': {
        'simple': ul(
            '<strong>AI</strong>: any system that performs tasks we associate with intelligence. Hand-written rules count.',
            '<strong>Machine learning (ML)</strong>: the system learns its rules (weights) from examples instead of a person writing them.',
            '<strong>Deep learning (DL)</strong>: ML with many layers of learned features (neural networks).',
            '<strong>Generative AI</strong>: models that produce new content (text, code, images) rather than only a label.'),
        'intermediate': '''
<p><strong>How learning works.</strong> Turn each message into numbers (here, which vocabulary words it contains). Start with random weights, predict, measure the error against the labels, and adjust the weights a little to reduce it (gradient descent). Repeat. Logistic regression learns one weight per word per class. A neural network adds a hidden layer that learns combinations of words.</p>
<p><strong>Generalisation.</strong> A model is only as good as its training data. On test messages built from the same templates, both learned models are perfect. On new wording ("oom killer terminated the driver"), they know none of the words, yet they still pick a class. Confidence scores help, but only if someone checks them.</p>
<p><strong>Simplest first.</strong> On this task the neural network is four times bigger than logistic regression and only slightly better on unseen wording. Start simple, measure, and add complexity only when it pays.</p>''',
        'advanced': '''
<p><strong>Language models.</strong> A language model assigns probabilities to the next token, given the tokens so far. The lab\'s bigram model looks only at the previous word: after "connection" it predicts "refused" 0.6 and "reset" 0.4. Large language models (LLMs) do the same task with billions of weights and thousands of tokens of context (next chapter). This is why they handle new wording far better than a model trained on 400 messages.</p>
<p><strong>Sampling and temperature.</strong> Generation picks the next token from the predicted distribution. Low temperature sharpens it towards the most likely tokens (repetitive, safe). High temperature flattens it (varied, more errors). Temperature 0 is close to always taking the top token.</p>
<p><strong>Fluent is not true.</strong> The model only learned which words follow which. "access denied for exceeding memory limits" is a fluent mix of two real templates that describes no real failure. LLMs make the same kind of error at a much higher level of fluency. This is the root of hallucination (chapter 8).</p>''',
        'architect': '''
<p><strong>Choosing an approach.</strong> Rules: transparent, cheap, brittle; good when the patterns are few and stable. Classic ML: needs labelled data, cheap to run, good for fixed label sets at high volume. Deep learning: needs more data and compute; good for images, audio and text at scale. LLMs: no training needed for many tasks and good with new wording, but they are slower and cost more per call, their output varies, and it needs validation.</p>
<p><strong>Combinations win.</strong> A common production design: rules for the obvious cases, a cheap classifier for the bulk, and an LLM for the rare and new cases, with a confidence threshold that routes to a person. The same pattern appears in model routing (chapter 6).</p>
<p><strong>Data engineering is the foundation.</strong> Every approach depends on data: labelled examples, vocabularies, evaluation sets, logs of predictions and corrections. Version that data and test it, like any other pipeline output.</p>''',
    },
    'diagrams': [
        {'id': 'nest', 'title': 'AI, ML, DL and generative AI',
         'caption': 'Each is a subset of the one before; generative AI is mostly built with deep learning.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="nest-t nest-d" class="dg">
<title id="nest-t">Nested fields of AI</title>
<desc id="nest-d">Artificial intelligence contains machine learning, which contains deep learning, which contains generative models such as large language models. Hand-written rules are AI but not machine learning.</desc>
<rect class="dg-box" x="10" y="10" width="620" height="200"/><text class="dg-txt" x="22" y="32">AI: rules, search, planning ...</text>
<rect class="dg-box" x="150" y="45" width="470" height="155"/><text class="dg-txt" x="162" y="67">machine learning: logistic regression, trees</text>
<rect class="dg-box" x="290" y="80" width="320" height="110"/><text class="dg-txt" x="302" y="102">deep learning: neural networks</text>
<rect class="dg-acc" x="420" y="115" width="180" height="65"/><text class="dg-txt" x="432" y="140">generative AI</text><text class="dg-mut" x="432" y="160">LLMs</text>
<text class="dg-mut" x="22" y="190">lab rules: 0.605</text></svg>'''},
        {'id': 'results', 'title': 'Test versus unseen wording',
         'caption': 'All three classifiers lose accuracy when the wording changes.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="res-t res-d" class="dg">
<title id="res-t">Accuracy on test and unseen wording</title>
<desc id="res-d">Rules 0.605 on test and 0.200 on unseen wording. Logistic regression 1.000 and 0.700. Neural network 1.000 and 0.800.</desc>
<text class="dg-txt" x="20" y="30">rules</text><rect class="dg-box" x="200" y="18" width="242" height="14"/><rect class="dg-acc" x="200" y="34" width="80" height="14"/>
<text class="dg-txt" x="20" y="75">logistic regression</text><rect class="dg-box" x="200" y="63" width="400" height="14"/><rect class="dg-acc" x="200" y="79" width="280" height="14"/>
<text class="dg-txt" x="20" y="120">neural network</text><rect class="dg-box" x="200" y="108" width="400" height="14"/><rect class="dg-acc" x="200" y="124" width="320" height="14"/>
<text class="dg-mut" x="450" y="30">outline: test, filled: unseen</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare rules, logistic regression, a small neural network and a bigram language model on failure messages.',
        'setup': '<p>Python 3.10 or later with numpy (<code>pip install numpy</code>). No GPU, no downloads.</p>',
        'steps': [
            '<strong>Run</strong> <code>python basics_lab.py</code>. Why do the rules score only 0.605 on messages from known templates?',
            '<strong>Reorder</strong> the rules so that "denied" and "permission" are checked first. What happens to accuracy?',
            '<strong>Add</strong> three of the unseen messages to the training data and retrain. Which unseen ones now pass?',
            '<strong>Change</strong> the temperature to 0.05 and 5.0 and describe the output.',
            '<strong>Explain</strong> to a colleague why "access denied for exceeding memory limits" is a small hallucination.',
        ],
        'code': [
            tested('basics.py: data, rules, logistic regression, neural network, bigram model', 'genai_basics/basics.py'),
            tested('basics_lab.py', 'genai_basics/basics_lab.py', 'genai_basics/basics_lab'),
            tested('test_basics.py', 'genai_basics/test_basics.py'),
        ],
        'verify': ul('Rules 0.605; both learned models 1.000 on test.', 'Unseen wording: 0.200, 0.700, 0.800.', '146 of 200 samples are new sentences.'),
        'extend': ul('Add a confidence threshold that routes low-confidence messages to a person.', 'Replace the bag of words with word counts and compare.'),
    },
    'scenarios': [
        {'id': 'sc-triage', 'title': 'Triage of failure messages', 'industry': 'Consulting', 'kind': 'Approach choice', 'context': 'On-call team sorts failures by hand.', 'architecture': 'Pipeline logs.', 'volume': 'Hundreds a day.',
         'problem': 'Slow triage.', 'symptoms': ul('Hours of reading logs.'), 'impact': 'Longer outages.',
         'investigation': ol('Label a sample.', 'Try rules, then a classifier.'), 'root_cause': 'No automation.', 'mitigation': 'Rules for top patterns.',
         'solution': 'Rules for known patterns, a classifier for the bulk, an LLM or a person for low-confidence cases.',
         'steps': ol('Label 400 messages.', 'Train and measure.', 'Add threshold routing.'),
         'code': snippet('Routing by confidence', '''probs = model.predict_proba(message)
label = probs.argmax() if probs.max() >= 0.8 else 'needs review\'''', 'python', 'illustrative'),
         'alternatives': ul('An LLM for everything.'), 'tradeoffs': 'Labelling effort.', 'validation': 'Accuracy on unseen wording.', 'monitoring': 'Share sent to review.',
         'interview': '"Pick the simplest approach that handles the wording you will really see."'},
        {'id': 'sc-drift', 'title': 'New wording after an upgrade', 'industry': 'Consulting', 'kind': 'Generalisation', 'context': 'Spark upgrade changed messages.', 'architecture': 'Trained classifier.', 'volume': 'All messages.',
         'problem': 'Accuracy fell.', 'symptoms': ul('More misrouted alerts.'), 'impact': 'Slower response.',
         'investigation': ol('Unknown-word rate.'), 'root_cause': 'Training data from old wording.', 'mitigation': 'Route unknowns to review.',
         'solution': 'Monitor unknown-word rate; retrain from corrected labels.',
         'steps': ol('Detect.', 'Relabel.', 'Retrain.'), 'code': snippet('Unknown-word rate', '''unknown = sum(t not in vocab for t in tokens) / len(tokens)''', 'python', 'illustrative'),
         'alternatives': ul('LLM fallback for unknown wording.'), 'tradeoffs': 'Cost.', 'validation': 'Unseen set.', 'monitoring': 'Unknown-word rate.',
         'interview': '"Models do not know what they do not know."'},
        {'id': 'sc-gen', 'title': 'Generated runbook steps', 'industry': 'Consulting', 'kind': 'Generative risk', 'context': 'Idea: generate fixes from logs.', 'architecture': 'Language model.', 'volume': 'Pilot.',
         'problem': 'Fluent but wrong steps.', 'symptoms': ul('Plausible nonsense.'), 'impact': 'Risky fixes.',
         'investigation': ol('Compare to real runbooks.'), 'root_cause': 'Next-word prediction without grounding.', 'mitigation': 'Human review.',
         'solution': 'Ground generation in real runbooks (RAG, Module 17) and validate outputs.',
         'steps': ol('Ground.', 'Validate.', 'Review.'), 'code': snippet('Rule', '''never execute generated steps without review and a matching runbook''', 'text'),
         'alternatives': ul('Search over runbooks.'), 'tradeoffs': 'Less flexible.', 'validation': 'Reviewer agreement.', 'monitoring': 'Rejected suggestions.',
         'interview': '"Fluent is not the same as true."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'How do AI, ML and deep learning relate?', 'Nesting.', 'ML is a kind of AI that learns from data; deep learning is ML with multi-layer neural networks.', 'Foundations.', 'Same thing.', 'Calling rules ML.', 'Nested.'),
        Q(2, 'E', 'gen', 'Conceptual', 'What makes a model generative?', 'Output.', 'It produces new content, such as text, by sampling, not only a label.', 'Foundations.', 'Size.', 'Confusing with classifiers.', 'Produces content.'),
        Q(3, 'E', 'temp', 'Multiple choice', 'What does a higher temperature do?', 'Sampling.', 'Makes output more varied and less predictable.', 'Generation.', 'More accurate.', 'Thinking it adds knowledge.', 'Flatter distribution.', '#lab',
          options=['Makes output more varied', 'Makes output more accurate', 'Makes the model larger', 'Makes the model faster'], answer=0),
        Q(4, 'E', 'learn', 'Conceptual', 'What does "training" change?', 'Weights.', 'The weights, adjusted step by step to reduce error on labelled examples.', 'Learning.', 'The code.', 'Thinking rules are written.', 'Weights.'),
        Q(5, 'I', 'unseen', 'Scenario', 'Why did accuracy fall on unseen wording?', 'Vocabulary.', 'The models only know words from 400 template messages; new words carry no learned weight.', 'Generalisation.', 'Bad code.', 'Testing on training-like data only.', 'Representative data.', '#lab'),
        Q(6, 'I', 'rules', 'Scenario', 'Why do the rules score 0.605?', 'Order.', 'First match wins and words overlap ("column" appears in permission messages), so the order of rules causes errors.', 'Rules.', 'Too few rules.', 'Ignoring overlap.', 'Order matters.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write softmax that is safe for large inputs.', 'Shift.', "import numpy as np\ndef softmax(z):\n    z = z - z.max(axis=1, keepdims=True)\n    e = np.exp(z)\n    return e / e.sum(axis=1, keepdims=True)", 'Maths.', 'Plain exp.', 'Overflow.', 'Subtract max.', '#lab',
          output='softmax([[1, 2, 3, 1000]]) -> [[0., 0., 0., 1.]] with no overflow'),
        Q(8, 'I', 'bigram', 'Coding', 'Compute next-word probabilities from bigram counts.', 'Normalise.', "def next_probs(counts, word):\n    c = counts[word]\n    total = sum(c.values())\n    return {w: n / total for w, n in c.items()}", 'Language models.', 'Raw counts.', 'Not normalising.', 'Divide by total.', '#lab',
          output="next_probs(counts, 'connection') -> {'refused': 0.6, 'reset': 0.4}"),
        Q(9, 'A', 'confidence', 'Scenario', 'A message has no known words but gets a label. What do you add?', 'Threshold.', 'A confidence threshold and an unknown-word check that route to a person or a stronger model.', 'Design.', 'Trust output.', 'No abstain path.', 'Route low confidence.', '#lab'),
        Q(10, 'A', 'nn', 'Scenario', 'The network is 4x bigger and slightly better on unseen wording. Use it?', 'Trade-off.', 'Only if the gain matters at your volume and cost; measure on realistic data first.', 'Choice.', 'Always bigger.', 'Size worship.', 'Measure.', '#lab'),
        Q(11, 'A', 'halluc', 'Scenario', 'Why did the bigram model produce a false log line?', 'Mechanism.', 'It joins likely word pairs with no notion of truth; LLMs do the same at higher fluency.', 'Hallucination.', 'Bug.', 'Assuming understanding.', 'Next-token prediction.', '#lab'),
        Q(12, 'A', 'llm', 'Scenario', 'Why might an LLM handle new wording better than the lab classifier?', 'Pretraining.', 'It was trained on huge text corpora, so it has seen many ways of saying the same thing.', 'LLMs.', 'Magic.', 'Assuming perfection.', 'Broad pretraining.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design failure triage for Fenwick Advisory.', 'Layers.', 'Rules for known patterns, a classifier for bulk, LLM for low-confidence or new wording, human review below threshold, logging of predictions and corrections for retraining.', 'Synthesis.', 'LLM only.', 'No feedback loop.', 'Layered.', '#concepts'),
        Q(14, 'X', 'when', 'Open-ended', 'When would you not use generative AI?', 'Fit.', 'Fixed labels at high volume, strict determinism or audit needs, or where rules already work; generative AI adds cost and variability.', 'Strategy.', 'Never.', 'Using it everywhere.', 'Fit to need.', '#concepts'),
        Q(15, 'X', 'data', 'Technology selection', 'What data assets does any of these approaches need?', 'Assets.', 'Labelled examples, an evaluation set with realistic wording, prediction logs and corrections, versioned like pipeline data.', 'Data.', 'None.', 'No eval set.', 'Versioned data.', '#concepts'),
    ],
    'mistakes': [
        M('Testing on data like the training set only', 'Easy.', 'Overestimates accuracy.', 'Unseen-wording set.', 'None.'),
        M('Trusting every prediction', 'Simple.', 'Confident errors.', 'Thresholds and review.', 'Low-risk tasks.'),
        M('Starting with the biggest model', 'Impressive.', 'Cost without gain.', 'Simplest first.', 'Proven need.'),
        M('Treating fluent output as true', 'Reads well.', 'Hallucinations.', 'Ground and validate.', 'None.')],
    'decision': {'intro': 'Which approach for which need?', 'rows': [
        ('Few stable patterns', 'Rules', 'Transparent and cheap.'),
        ('Fixed labels, lots of examples', 'Classic ML', 'Cheap at volume.'),
        ('Images, audio, rich text at scale', 'Deep learning', 'Learns features.'),
        ('New wording, open-ended output', 'LLM with validation', 'Broad knowledge.')]},
    'assessment': {
        'quiz': [
            Z('Rules', 'Rules accuracy on test?', ['0.605', '1.000', '0.200', '0.800'], 'First match wins.'),
            Z('LR', 'Logistic regression on unseen wording?', ['0.700', '1.000', '0.200', '0.800'], 'New words.'),
            Z('NN', 'Neural network size?', ['1,412 weights', '336 weights', '10 keywords', '83 words'], 'Hidden layer.'),
            Z('P', 'P("refused" | "connection")?', ['0.6', '0.4', '1.0', '0.5'], 'Counts.'),
            Z('Novel', 'New sentences in 200 samples at temperature 1.0?', ['146', '200', '0', '54'], 'Recombination.'),
            Z('Gen', 'Generative models produce?', ['New content by sampling', 'Only labels', 'Rules', 'Database rows only'], 'Definition.')],
        'assignment': '<p>Pick a task from your work, describe how rules, classic ML and an LLM would each solve it, what data each needs, and which you would start with.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: three approaches 4, data needs 3, choice and reasoning 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['AI ⊃ ML ⊃ DL ⊃ most generative AI.', 'Training adjusts weights.', 'Test on realistic, unseen data.', 'Models answer even when they should not.', 'LLMs predict the next token.', 'Fluent is not true.'],
        'terms': [('Weight', 'Learned number.'), ('Gradient descent', 'Step-by-step error reduction.'), ('Softmax', 'Scores to probabilities.'), ('Language model', 'Next-token probabilities.'), ('Temperature', 'Sampling randomness.')],
        'configs': [('RULES', 'basics.py', 'Keyword rules'), ('hidden', 'basics.py', 'Hidden layer size'), ('temperature', 'basics.py', 'Sampling'), ('UNSEEN', 'basics.py', 'New wording set')],
        'practices': ['Simplest approach first.', 'Realistic evaluation set.', 'Confidence thresholds.', 'Log predictions and corrections.'],
        'talking': ['Which kind of AI?', 'Models do not know what they do not know.', 'Generation is sampling.']},
    'references': [
        {'title': 'Google: Machine Learning Crash Course', 'url': 'https://developers.google.com/machine-learning/crash-course', 'version': 'current', 'note': 'ML basics.'},
        {'title': 'Jurafsky and Martin: Speech and Language Processing (3rd ed. draft)', 'url': 'https://web.stanford.edu/~jurafsky/slp3/', 'version': '3rd ed. draft', 'note': 'N-gram language models, logistic regression.'},
        {'title': 'Goodfellow, Bengio and Courville: Deep Learning', 'url': 'https://www.deeplearningbook.org/', 'version': '2016', 'note': 'Neural networks.'},
        {'title': 'scikit-learn: linear models', 'url': 'https://scikit-learn.org/stable/modules/linear_model.html', 'version': 'stable', 'note': 'Logistic regression in practice.'},
        {'title': 'NumPy documentation', 'url': 'https://numpy.org/doc/stable/', 'version': '2.x', 'note': 'Arrays used in the lab.'}],
}
