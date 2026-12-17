"""Chapter: Case study, an architecture recommender (Module 16 project).

Original explanations, examples and diagrams. Tested code: tools/course_code/arch_recommender (Python standard library).
The writer model is a local deterministic stand-in; a hosted model is shown as an untested snippet.
Fenwick Advisory and all clients are fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'architecture-recommender-case-study',
    'title': 'Case Study: An Architecture Recommender That Turns Requirements into Validated Recommendations',
    'description': 'Build the Module 16 project: extract requirements, score patterns with rules, draft with a model, '
                   'validate drafts, route to review and evaluate.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Hosted-model writer shown as an untested snippet.',
    'lab_minutes': 60,
    'prerequisites': ['All earlier chapters of this module.', 'Data architecture patterns from Modules 3 to 9 help.'],
    'objectives': [
        'Design an LLM application where code makes decisions and the model writes.',
        'Turn free-text briefs into validated requirements, asking questions instead of guessing.',
        'Score architecture patterns with explicit hard constraints and soft trade-offs.',
        'Validate generated drafts for grounding, structure, citations and required controls.',
        'Evaluate the whole system against expert decisions and route uncertain cases to people.',
    ],
    'why': '<p>Fenwick Advisory\'s architects spend days turning client briefs into first-draft recommendations. The firm wants an assistant that drafts them, but a wrong recommendation costs a client money and Fenwick its reputation. The design rule is simple: the model may read and write, but explicit rules decide, checks verify, and people approve anything uncertain.</p>'
           '<p>The lab runs seven fictional client briefs through the pipeline. Extraction finds every field except one budget, which becomes a question. The rules reject patterns that break hard constraints and score the rest: CDC into a warehouse is rejected for Aster Mobility because it has no database sources and needs five-second freshness. Two first drafts are rejected: one claims a nightly Airflow batch for a five-second requirement, the other names a product outside the chosen pattern and omits required privacy and EU controls. The tool agrees with a senior architect on 6 of 7 clients. The seventh needs a pattern missing from the knowledge base, and it was already flagged for human review.</p>',
    'roles': ['Data Architect', 'AI Application Developer', 'Solution Architect', 'Engineering Manager'],
    'outcomes': ['A working recommender design.', 'Decision rules separate from generation.', 'An evaluation and review process.'],
    'concepts': {
        'simple': ul(
            '<strong>Requirements schema</strong>: the facts every recommendation needs, such as freshness, volume, sources, team, budget and data rules.',
            '<strong>Hard constraint</strong>: a rule a pattern must meet, such as seconds-level freshness needing streaming.',
            '<strong>Soft trade-off</strong>: a score adjustment, such as complexity for a small team or cost over budget.',
            '<strong>Human review</strong>: a person approves when rules raise risks, data is missing or checks fail.'),
        'intermediate': '''
<p><strong>Pipeline.</strong> Extract requirements to a schema (chapter 4); validate types and required fields; turn missing facts into questions. Score patterns with rules. Retrieve pattern documents for citations (chapters 3 and 7). Ask the model to write from that context only. Check the draft. Decide: ready, human review, needs input or no fit.</p>
<p><strong>Why rules decide.</strong> Architecture choices must be explainable and repeatable. Rules can state why a pattern was rejected ("no event sources"), are easy to review and test, and do not change when a model version changes (chapter 6). The model adds value where rules do not: reading messy briefs and writing clear prose.</p>
<p><strong>Retrieval informs, it does not decide.</strong> In the lab, retrieval\'s top pattern matches the rules for 4 of 7 clients. For Halden Energy it suggests CDC, which the rules reject because there is no database source. Similarity is not suitability.</p>''',
        'advanced': '''
<p><strong>Draft checks.</strong> Every draft must have the required sections, cite the chosen pattern, mention every required control (personal data, residency), name only components of the chosen pattern, and not contradict the requirements. Failed drafts are retried with the problems listed; repeated failures go to a person (chapter 8).</p>
<p><strong>Review routing.</strong> Send a recommendation to review when the rules record risks (over budget, complex for the team), when questions are open, or when checks still fail. In the lab, three of seven go to review, including the one the tool got wrong.</p>
<p><strong>Evaluation.</strong> Compare decisions with expert labels, not just draft quality. Disagreements are the most useful output: Halden Energy shows a gap in the knowledge base (micro-batch lakehouse), not a model failure.</p>''',
        'architect': '''
<p><strong>Production design.</strong> Put the writer behind the gateway (chapter 11) with a data-class policy: client briefs are confidential. Redact personal data (chapter 10). Version the rules, pattern library, prompts and evaluation set together, and run the evaluation in CI (Module 15). Log every step for audit.</p>
<p><strong>Ownership.</strong> Architects own the pattern library and rules, like a design authority. Each new pattern needs a document, hard constraints, cost model and evaluation cases. The tool is a junior colleague whose work is checked, not an oracle.</p>
<p><strong>Measuring value.</strong> Track time to first draft, review edits, agreement with final decisions and client outcomes. Expand automation only where evidence supports it.</p>''',
    },
    'diagrams': [
        {'id': 'pipeline', 'title': 'Recommender pipeline',
         'caption': 'The model reads and writes; rules decide; checks verify; people approve uncertain cases.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Architecture recommender pipeline</title>
<desc id="rp-d">Brief goes to extraction and validation, which may raise questions; rules score patterns; retrieval supplies citations; the model writes a draft; checks validate it with retries; the result is ready, human review, needs input or no fit; everything is logged.</desc>
<rect class="dg-box" x="10" y="40" width="90" height="45"/><text class="dg-txt" x="25" y="67">brief</text>
<rect class="dg-box" x="120" y="40" width="100" height="45"/><text class="dg-txt" x="130" y="60">extract</text><text class="dg-mut" x="130" y="77">+ questions</text>
<rect class="dg-acc" x="240" y="40" width="100" height="45"/><text class="dg-txt" x="250" y="60">rules</text><text class="dg-mut" x="250" y="77">score, reject</text>
<rect class="dg-box" x="360" y="40" width="90" height="45"/><text class="dg-txt" x="370" y="60">model</text><text class="dg-mut" x="370" y="77">writes</text>
<rect class="dg-acc" x="470" y="40" width="70" height="45"/><text class="dg-txt" x="478" y="67">checks</text>
<rect class="dg-box" x="560" y="40" width="70" height="45"/><text class="dg-txt" x="566" y="67">review</text>
<rect class="dg-box" x="240" y="120" width="100" height="35"/><text class="dg-txt" x="250" y="142">pattern KB</text>
<g class="dg-line"><line x1="100" y1="62" x2="120" y2="62"/><line x1="220" y1="62" x2="240" y2="62"/><line x1="340" y1="62" x2="360" y2="62"/><line x1="450" y1="62" x2="470" y2="62"/><line x1="540" y1="62" x2="560" y2="62"/>
<line x1="290" y1="85" x2="290" y2="120"/><polyline points="505,85 505,105 405,105 405,85" fill="none"/></g>
<text class="dg-mut" x="410" y="118">retry</text><text class="dg-mut" x="360" y="175">audit log of every step</text></svg>'''},
        {'id': 'eval', 'title': 'Evaluation against an architect',
         'caption': 'Six of seven match; the mismatch was already routed to review.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="ev-t ev-d" class="dg">
<title id="ev-t">Evaluation results</title>
<desc id="ev-d">Of seven clients, six match the expert. Four are ready, three go to human review, including Halden Energy, the only mismatch.</desc>
<rect class="dg-acc" x="20" y="30" width="360" height="30"/><text class="dg-txt" x="30" y="50">6 match the expert</text>
<rect class="dg-box" x="380" y="30" width="60" height="30"/><text class="dg-txt" x="386" y="50">1 differs</text>
<rect class="dg-box" x="20" y="80" width="240" height="30"/><text class="dg-txt" x="30" y="100">4 ready</text>
<rect class="dg-acc" x="260" y="80" width="180" height="30"/><text class="dg-txt" x="270" y="100">3 human review</text>
<text class="dg-mut" x="450" y="100">includes the mismatch</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run the architecture recommender on seven briefs, inspect every stage and evaluate it against an expert.',
        'setup': '<p>Python 3.10 or later; standard library only. The writer is a local deterministic stand-in with two scripted bad drafts, so no paid API is needed. All clients and figures are fictional; costs are illustrative.</p>',
        'steps': [
            '<strong>Run</strong> <code>python recommender_lab.py</code>. Why is Orrin Labs sent to review even though its pattern matches the expert?',
            '<strong>Add</strong> a <code>micro-batch-lakehouse</code> pattern with hard constraints for 5 to 60 minutes from events. Does Halden Energy now match?',
            '<strong>Write</strong> a new brief with a contradiction (daily refresh but "real-time alerts") and see what happens.',
            '<strong>Add</strong> a draft check that every risk from the rules appears in the Risks section.',
            '<strong>Replace</strong> <code>LocalModel</code> with the untested hosted writer when you have access, and rerun the evaluation.',
        ],
        'code': [
            tested('recommender.py: patterns, extraction, rules, retrieval, writer, checks, evaluation data', 'arch_recommender/recommender.py'),
            tested('recommender_lab.py', 'arch_recommender/recommender_lab.py', 'arch_recommender/recommender_lab'),
            tested('test_recommender.py', 'arch_recommender/test_recommender.py'),
        ],
        'verify': ul('Orrin Labs: one question about the budget.', 'Two first drafts rejected; 9 writer calls.', 'Retrieval agrees with the rules for 4 of 7.', '6 of 7 match the expert; 3 of 7 to human review.'),
        'extend': ul('Output an architecture decision record (ADR) per recommendation.', 'Add cost ranges instead of point estimates.'),
    },
    'scenarios': [
        {'id': 'sc-oracle', 'title': 'The assistant that decided alone', 'industry': 'Consulting', 'kind': 'Design', 'context': 'First prototype asked the model "what architecture should they use?".', 'architecture': 'Single prompt, free text.', 'volume': 'Pilot with 20 briefs.',
         'problem': 'Different answers on reruns; confident but unjustified choices.', 'symptoms': ul('Architects disagree with half.', 'No reasons for rejections.'), 'impact': 'Pilot paused.',
         'investigation': ol('Rerun the same briefs.', 'Compare with experts.'), 'root_cause': 'Decision left to generation.', 'mitigation': 'Manual drafts.',
         'solution': 'Rules decide with explicit constraints; the model extracts and writes; checks and review gate the output.',
         'steps': ol('Schema.', 'Rules.', 'Checks.', 'Evaluate.'),
         'code': snippet('A hosted writer with the same interface (untested)', '''import json
import anthropic

class ClaudeWriter:
    name = "claude-writer"

    def __init__(self):
        self.client, self.calls = anthropic.Anthropic(), 0

    def write(self, prompt, context):
        self.calls += 1
        resp = self.client.messages.create(
            model="claude-opus-5-5",
            max_tokens=2000,
            system=("Write an architecture recommendation using only the JSON context. Use the sections "
                    "## Recommendation, ## Why, ## Risks, ## Open questions. Cite patterns as [kb/<id>]. "
                    "Do not name products that are not in the context."),
            messages=[{"role": "user", "content": prompt + "\\n" + json.dumps(context)}],
        )
        return "".join(b.text for b in resp.content if b.type == "text")''', 'python', 'untested'),
         'alternatives': ul('Template-only drafts.'), 'tradeoffs': 'Rules need maintenance.', 'validation': 'Expert agreement.', 'monitoring': 'Review edits.',
         'interview': '"The model writes; the rules decide; people approve."'},
        {'id': 'sc-gap', 'title': 'Halden Energy and the missing pattern', 'industry': 'Utilities', 'kind': 'Knowledge', 'context': 'Ten-minute meter data from events.', 'architecture': 'Four patterns in the library.', 'volume': '400 GB a day.',
         'problem': 'Tool recommends streaming; the architect prefers micro-batch.', 'symptoms': ul('Disagreement in evaluation.'), 'impact': 'Over-engineered proposal if unreviewed.',
         'investigation': ol('Compare the rejected options.', 'Check the library.'), 'root_cause': 'Pattern library gap.', 'mitigation': 'Review flagged it already.',
         'solution': 'Add a micro-batch lakehouse pattern with constraints, cost model and evaluation cases.',
         'steps': ol('Document pattern.', 'Rules.', 'Eval cases.'), 'code': snippet('New pattern entry', '''PATTERNS['micro-batch-lakehouse'] = {'title': 'Micro-batch lakehouse', 'components': [...], 'complexity': 2, ...}''', 'python', 'illustrative'),
         'alternatives': ul('Manual exception.'), 'tradeoffs': 'Library upkeep.', 'validation': 'Halden matches; others unchanged.', 'monitoring': 'Disagreement rate.',
         'interview': '"Disagreements with experts are backlog items for the knowledge base."'},
        {'id': 'sc-draft', 'title': 'A draft that contradicted the brief', 'industry': 'Mobility', 'kind': 'Quality', 'context': 'Five-second fraud alerts.', 'architecture': 'Model-written drafts.', 'volume': 'Every brief.',
         'problem': 'Draft proposes a nightly Airflow batch and omits privacy controls.', 'symptoms': ul('Caught by checks.'), 'impact': 'None, because it was blocked.',
         'investigation': ol('Read check results.'), 'root_cause': 'Writer error.', 'mitigation': 'Retry with problems listed.',
         'solution': 'Keep grounding, contradiction and required-control checks; route repeated failures to review.',
         'steps': ol('Checks.', 'Retry.', 'Review.'), 'code': snippet('Check', '''if req_seconds <= 60 and re.search(r"nightly|daily batch", draft, re.I): problems.append("contradiction")''', 'python', 'illustrative'),
         'alternatives': ul('Structured output then templated prose.'), 'tradeoffs': 'Extra calls.', 'validation': 'Seeded bad drafts in tests.', 'monitoring': 'Rejected draft rate.',
         'interview': '"Seed known-bad drafts to prove the checks work."'},
    ],
    'questions': [
        Q(1, 'E', 'split', 'Conceptual', 'What does the model do in this design, and what does code do?', 'Split.', 'The model reads briefs and writes drafts; code validates, scores, decides and checks.', 'Design.', 'Model decides.', 'Oracle design.', 'Split roles.'),
        Q(2, 'E', 'missing', 'Conceptual', 'What happens when a brief lacks the budget?', 'Question.', 'The field stays empty and becomes a question; the case goes to review.', 'Extraction.', 'Guess a budget.', 'Invented facts.', 'Ask.', '#lab'),
        Q(3, 'E', 'hard', 'Multiple choice', 'Freshness of 5 seconds from events. Which pattern passes the hard constraints?', 'Rules.', 'Only streaming.', 'Rules.', 'Batch lakehouse.', 'Ignoring constraints.', 'Streaming.', '#lab',
          options=['Streaming pipeline', 'Batch lakehouse', 'CDC into a warehouse', 'Data mesh'], answer=0),
        Q(4, 'E', 'review', 'Conceptual', 'Name three triggers for human review.', 'Risk.', 'Risks from rules (over budget, complexity), open questions, or drafts still failing checks.', 'Process.', 'Never.', 'Full automation.', 'Triggers.', '#lab'),
        Q(5, 'I', 'retrieval', 'Scenario', 'Retrieval suggests CDC for Halden Energy. Why not use it?', 'Constraints.', 'CDC needs database sources; Halden has only events. Similarity is not suitability.', 'Retrieval.', 'Trust retrieval.', 'Similarity as decision.', 'Rules decide.', '#lab'),
        Q(6, 'I', 'draftfail', 'Scenario', 'Why were two first drafts rejected?', 'Checks.', 'One claimed a nightly Airflow batch for a five-second need and omitted privacy controls; the other named a product outside the pattern and omitted required controls.', 'Validation.', 'Style.', 'Unchecked drafts.', 'Grounding checks.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Extract freshness in seconds from text like "within 5 seconds" or "every 15 minutes".', 'Regex.', "import re\ndef freshness(t):\n    t = t.lower()\n    if m := re.search(r'within (\\d+) seconds', t): return int(m.group(1))\n    if m := re.search(r'every (\\d+) minutes', t): return int(m.group(1)) * 60\n    if 'every hour' in t: return 3600\n    if 'daily' in t: return 86400\n    return None", 'Extraction.', 'Guess.', 'Defaulting silently.', 'None when missing.', '#lab',
          output='Aster: 5; Brightwell: 900; Orrin: 3600'),
        Q(8, 'I', 'coding2', 'Coding', 'Flag products in a draft that are not in the allowed components.', 'Sets.', "import re\ndef foreign(draft, allowed, known):\n    return sorted(p for p in known if re.search(rf'\\b{p}\\b', draft) and p not in allowed)", 'Grounding.', 'Trust the draft.', 'Unchecked products.', 'Allowlist.', '#lab',
          output="Quarry first draft: ['Snowflake']"),
        Q(9, 'A', 'eval', 'Scenario', 'The tool matches the expert on 6 of 7. Is that good enough to automate?', 'Evidence.', 'Not alone: seven cases are few, and the mismatch was caught by review. Grow the evaluation set and keep review for flagged cases.', 'Evaluation.', 'Yes.', 'Small samples.', 'More evidence.', '#lab'),
        Q(10, 'A', 'gap', 'Scenario', 'How do you handle an expert disagreement like Halden Energy?', 'Backlog.', 'Treat it as a knowledge-base gap: add the pattern, rules, cost model and evaluation cases, and re-run the set.', 'Ownership.', 'Ignore.', 'Blaming the model.', 'Improve library.', '#lab'),
        Q(11, 'A', 'rules', 'Scenario', 'Why encode hard constraints in code rather than the prompt?', 'Reliability.', 'Code is testable, repeatable and explainable; prompts can be ignored or vary across model versions.', 'Design.', 'Prompts suffice.', 'Unenforced rules.', 'Code.', '#concepts'),
        Q(12, 'A', 'conf', 'Scenario', 'Client briefs are confidential. What changes in production?', 'Policy.', 'Writer behind the gateway with confidential-class policy; redaction; audit; retention limits.', 'Security.', 'Nothing.', 'Any provider.', 'Policy routing.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the production version of this recommender.', 'Components.', 'Intake with redaction; extraction with schema and questions; versioned rules and pattern library; retrieval for citations; writer via gateway; draft checks with retries; review queue; ADR output; evaluation in CI; audit and metrics.', 'Synthesis.', 'One prompt.', 'No review.', 'End to end.', '#concepts'),
        Q(14, 'X', 'value', 'Open-ended', 'How would you show this tool is worth it?', 'Metrics.', 'Time to first draft, review edits, agreement with final decisions, client outcomes and cost, compared with the manual process.', 'Value.', 'Usage counts.', 'Vanity metrics.', 'Outcome metrics.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Would you build this with an agent framework?', 'Fit.', 'Not necessarily: it is a fixed workflow, so plain code with a model call is simpler and easier to test; agents suit open-ended tasks (Module 18).', 'Decision.', 'Always agents.', 'Over-engineering.', 'Simplest fit.', '#concepts'),
    ],
    'mistakes': [
        M('Letting the model choose the architecture', 'Impressive demo.', 'Unrepeatable, unexplained choices.', 'Rules decide.', 'Brainstorming.'),
        M('Filling missing facts with defaults', 'Smooth output.', 'Wrong recommendations.', 'Ask questions.', 'Clearly labelled assumptions.'),
        M('Trusting retrieval similarity', 'Looks relevant.', 'Unsuitable patterns.', 'Hard constraints.', 'Citations.'),
        M('Evaluating drafts but not decisions', 'Easy to read.', 'Fluent wrong advice.', 'Expert labels.', 'None.')],
    'decision': {'intro': 'Who owns each step?', 'rows': [
        ('Reading messy briefs', 'Model, with schema validation', 'Language.'),
        ('Choosing patterns', 'Rules owned by architects', 'Explainable.'),
        ('Writing the draft', 'Model, with checks', 'Prose.'),
        ('Approving uncertain cases', 'People', 'Accountability.')]},
    'assessment': {
        'quiz': [
            Z('Match', 'Matches with the expert?', ['6 of 7', '7 of 7', '4 of 7', '3 of 7'], 'Halden differs.'),
            Z('Review', 'Sent to human review?', ['3 of 7', '0 of 7', '7 of 7', '1 of 7'], 'Risks or questions.'),
            Z('Draft', 'Rejected first drafts?', ['2', '0', '7', '9'], 'Aster and Quarry.'),
            Z('Retr', 'Retrieval agrees with the rules for?', ['4 of 7', '7 of 7', '6 of 7', '0 of 7'], 'Similarity is not suitability.'),
            Z('Q', 'Question raised for Orrin Labs?', ['Monthly budget', 'Sources', 'Freshness', 'Team size'], 'Missing in brief.'),
            Z('Gap', 'Halden Energy reveals?', ['A missing pattern', 'A model bug', 'Bad extraction', 'A cost error'], 'Knowledge gap.')],
        'assignment': '<p>Extend the recommender for your own domain: define the requirements schema, three to five patterns with hard constraints and cost models, draft checks, review triggers and an evaluation set of at least ten briefs with expert labels.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: schema 2, rules 3, checks 2, evaluation 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['The model reads and writes.', 'Rules decide, with reasons.', 'Missing facts become questions.', 'Retrieval informs, it does not decide.', 'Check drafts for grounding and controls.', 'Review uncertain cases.', 'Evaluate decisions against experts.'],
        'terms': [('Hard constraint', 'Must-pass rule.'), ('Soft trade-off', 'Score adjustment.'), ('Pattern library', 'Documented architectures.'), ('Review trigger', 'Condition for a person.'), ('Expert label', 'Reference decision.')],
        'configs': [('PATTERNS', 'recommender.py', 'Pattern library'), ('score', 'recommender.py', 'Rules'), ('check_draft', 'recommender.py', 'Draft checks'), ('EXPERT', 'recommender.py', 'Evaluation labels')],
        'practices': ['Version rules, patterns and prompts together.', 'Seed bad drafts in tests.', 'Track disagreements.', 'Produce ADRs.'],
        'talking': ['Model writes, rules decide, people approve.', 'Disagreements improve the library.', 'Similarity is not suitability.']},
    'references': [
        {'title': 'Anthropic: Building effective agents', 'url': 'https://www.anthropic.com/engineering/building-effective-agents', 'version': '2024', 'note': 'Workflows before agents.'},
        {'title': 'Architectural Decision Records', 'url': 'https://adr.github.io/', 'version': 'current', 'note': 'Recording decisions and reasons.'},
        {'title': 'Zhamak Dehghani: Data Mesh Principles and Logical Architecture', 'url': 'https://martinfowler.com/articles/data-mesh-principles.html', 'version': '2020', 'note': 'One of the patterns.'},
        {'title': 'Apache Iceberg documentation', 'url': 'https://iceberg.apache.org/docs/latest/', 'version': 'current', 'note': 'Open table format in the lakehouse patterns.'}],
}
