"""Chapter: Technology and vendor selection, RFI and RFP evaluation (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/vendor_select (Python standard library).
Vendors A to D are fictional; scores, costs and weights are illustrative.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'technology-vendor-selection',
    'title': 'Technology and Vendor Selection: RFI and RFP Evaluation',
    'description': 'Run a defensible platform selection: knock-outs, weighted scoring, bias checks, weight sensitivity '
                   'and a proof of concept.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Procurement rules differ by organisation; follow your own policy.',
    'lab_minutes': 35,
    'prerequisites': ['Presenting and defending an architecture (previous chapter).', 'Total cost of ownership basics (next chapter goes deeper).'],
    'objectives': [
        'Plan a selection: RFI to build a long list, RFP for a short list, proof of concept for the finalists.',
        'Define criteria with weights and knock-out minimums before seeing vendor responses.',
        'Aggregate rater scores robustly and find disagreements that need calibration.',
        'Test the result for single-rater bias and weight sensitivity.',
        'Use proof-of-concept measurements to replace opinions on the criteria that decide the outcome.',
    ],
    'why': '<p>Platform choices last five to ten years and cost millions. They are also easy to bias: a favoured vendor, a persuasive demo, weights adjusted after scoring. A defensible selection fixes criteria and weights first, scores independently, checks its own robustness, and measures what matters most.</p>'
           '<p>The lab evaluates four data platform vendors with five raters. Vendor D has the second-best performance but fails the security knock-out. Among the rest, Vendor A leads Vendor B by 0.05 on rater scores and stays first in 80% of trials when every weight moves up to ±30%. One rater inflating Vendor C by two points makes it the winner on plain means; a trimmed mean keeps Vendor A first. A timed proof of concept on the real workload changes performance scores (B 4.6 to 4.9, A 3.8 to 3.4) and B becomes first in 82% of weight trials, with a condition: its exit and data-export terms scored 2.2 and must be negotiated.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Head of Data', 'Procurement Lead'],
    'outcomes': ['A selection plan and scoring model.', 'Robustness checks.', 'A recommendation with conditions.'],
    'concepts': {
        'simple': ul(
            '<strong>RFI</strong> (request for information): a light questionnaire to learn the market and build a long list.',
            '<strong>RFP</strong> (request for proposal): detailed requirements, pricing and terms from a short list.',
            '<strong>Knock-out criterion</strong>: a minimum a vendor must meet to stay in, whatever its other scores.',
            '<strong>Weighted scoring</strong>: each criterion has a weight; the total is the weighted average of scores.',
            '<strong>Proof of concept (PoC)</strong>: a time-boxed test of finalists on your own data and workload.'),
        'intermediate': '''
<p><strong>Sequence.</strong> RFI to 8 to 12 vendors, short list of 3 to 4 for the RFP, PoC for 2 to 3 finalists, then negotiation. Each stage has written criteria and an owner. Keep a log of every vendor contact.</p>
<p><strong>Criteria first.</strong> Define criteria, weights and knock-outs before reading responses, and get them signed off. Typical criteria for a data platform: functional fit, performance, security and compliance, operability, openness and exit, vendor viability, three-year cost. Knock-outs belong to things you cannot trade: security certification, data residency, minimum viability.</p>
<p><strong>Scoring.</strong> Raters score independently on a 1 to 5 scale with written anchors ("5: meets all requirements in production at a peer"). Cost is converted to a score (here 5 × cheapest TCO ÷ vendor TCO) so it can be weighted like the rest.</p>''',
        'advanced': '''
<p><strong>Disagreement and calibration.</strong> A standard deviation above about 0.75 between raters means they understood the criterion or the evidence differently. In the lab, Vendor B\'s security scores ranged from 2 to 5. Hold a calibration session on the evidence, then let raters re-score independently.</p>
<p><strong>Bias resistance.</strong> One rater adding two points to Vendor C on every criterion flipped the result on plain means. A trimmed mean (drop highest and lowest) kept the original order. Use trimmed means or medians with five or more raters, and look for raters who are consistently far from the rest for one vendor.</p>
<p><strong>Sensitivity.</strong> Move every weight randomly by ±30% many times and count how often each vendor wins. 80% means a robust lead; 55% means the weights are deciding, not the vendors. Close results call for a PoC on the criteria that separate the finalists.</p>''',
        'architect': '''
<p><strong>Measure what decides.</strong> The PoC should test the criteria that separate finalists, on your data, with success criteria written beforehand: query times on the top 20 workloads, ingestion at peak volume, security controls with your identity provider, exit (export everything to open formats). The PoC changed the winner in the lab.</p>
<p><strong>Conditions, not just a winner.</strong> The recommendation carries conditions for weaknesses: Vendor B\'s exit terms, data export tooling, price caps for years 4 and 5. Negotiation is part of architecture: get the conditions into the contract.</p>
<p><strong>Governance.</strong> Record criteria, weights, scores, calibration notes, sensitivity and PoC results in a decision record. A selection that can be audited survives leadership changes and vendor complaints.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'Selection funnel',
         'caption': 'Criteria and weights fixed before responses arrive.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="vf-t vf-d" class="dg">
<title id="vf-t">Vendor selection funnel</title>
<desc id="vf-d">Criteria and weights signed off first. RFI to about ten vendors produces a long list; RFP to four produces scores and knock-outs; a proof of concept with two or three finalists produces measurements; negotiation produces a contract with conditions.</desc>
<rect class="dg-acc" x="10" y="40" width="110" height="50"/><text class="dg-txt" x="20" y="62">criteria</text><text class="dg-mut" x="20" y="80">and weights</text>
<rect class="dg-box" x="140" y="20" width="120" height="90"/><text class="dg-txt" x="150" y="60">RFI</text><text class="dg-mut" x="150" y="80">~10 vendors</text>
<rect class="dg-box" x="280" y="30" width="120" height="70"/><text class="dg-txt" x="290" y="60">RFP</text><text class="dg-mut" x="290" y="80">4 scored</text>
<rect class="dg-box" x="420" y="40" width="110" height="50"/><text class="dg-txt" x="430" y="62">PoC</text><text class="dg-mut" x="430" y="80">2-3 measured</text>
<rect class="dg-acc" x="550" y="45" width="100" height="40"/><text class="dg-txt" x="560" y="70">contract</text>
<line class="dg-line" x1="120" y1="65" x2="140" y2="65"/><line class="dg-line" x1="260" y1="65" x2="280" y2="65"/><line class="dg-line" x1="400" y1="65" x2="420" y2="65"/><line class="dg-line" x1="530" y1="65" x2="550" y2="65"/></svg>'''},
        {'id': 'robust', 'title': 'How often each vendor ranks first',
         'caption': 'Weights moved up to ±30%, 2,000 trials.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="vr-t vr-d" class="dg">
<title id="vr-t">Weight sensitivity before and after PoC</title>
<desc id="vr-d">On rater scores, Vendor A ranks first in 80% of trials, B in 18%, C in 3%. After the proof of concept replaces performance scores with measurements, B ranks first in 82%, A in 14%, C in 4%.</desc>
<text class="dg-txt" x="10" y="28">rater scores</text><rect class="dg-acc" x="160" y="16" width="320" height="18"/><rect class="dg-box" x="480" y="16" width="72" height="18"/><rect class="dg-box" x="552" y="16" width="12" height="18"/><text class="dg-mut" x="160" y="52">A 80%   B 18%   C 3%</text>
<text class="dg-txt" x="10" y="88">after PoC</text><rect class="dg-box" x="160" y="76" width="56" height="18"/><rect class="dg-acc" x="216" y="76" width="328" height="18"/><rect class="dg-box" x="544" y="76" width="16" height="18"/><text class="dg-mut" x="160" y="112">A 14%   B 82%   C 4%</text></svg>'''},
    ],
    'lab': {
        'goal': 'Score four vendors with knock-outs and weights, find rater disagreement, test single-rater bias and weight sensitivity, and update the result with PoC measurements.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>rfp.py</code> holds criteria with weights and knock-outs, five raters\' 1 to 5 scores per vendor and criterion, three-year TCO, aggregation (mean and trimmed mean), knock-outs, weighted ranking, disagreement, bias injection, sensitivity by random weight changes, and PoC performance scores.</p>',
        'steps': [
            '<strong>Run</strong> <code>python rfp_lab.py</code>. Would you recommend Vendor A from step 3? Why or why not?',
            '<strong>Change</strong> the weight of openness and exit from 10 to 20 (taking 10 from functional fit) and re-run the PoC ranking.',
            '<strong>Inject</strong> a +1 bias for the business analyst on Vendor B and compare mean and trimmed mean.',
            '<strong>Write</strong> PoC success criteria for the two finalists before looking at any results.',
        ],
        'code': [
            tested('rfp.py: scoring, checks and PoC update', 'vendor_select/rfp.py'),
            tested('rfp_lab.py', 'vendor_select/rfp_lab.py', 'vendor_select/rfp_lab'),
            tested('test_rfp.py', 'vendor_select/test_rfp.py'),
            snippet('Scoring anchors (untested)', '''criterion: openness and exit
5: all data and metadata exportable to open formats with vendor tooling; contractual exit assistance
4: open table format storage; export tooling for metadata missing
3: export possible with custom work; no contractual support
2: proprietary storage; bulk export only at extra cost
1: no practical export''', 'yaml', 'untested'),
        ],
        'verify': ul('Vendor D excluded on security (2.6 < 3.0).', 'Rater ranking: A 3.897, B 3.850, C 3.780; A first in 80% of weight trials.',
                     'Disagreement: Vendor B security, sd 1.02.', 'Biased mean picks C; trimmed mean keeps A. PoC: B 3.895 first, 82% of trials; condition on exit terms.'),
        'extend': ul('Add a risk-adjusted TCO (price increases in years 4 and 5).', 'Add a second PoC criterion (ingestion at peak) and re-run sensitivity.'),
    },
    'scenarios': [
        {'id': 'sc-demo', 'title': 'Won by the demo', 'industry': 'Retail', 'kind': 'Bias', 'context': 'A vendor gave an impressive executive demo before the RFP.', 'architecture': 'Cloud data platform selection.', 'volume': 'Four vendors.',
         'problem': 'Weights were changed after scoring to favour the demo vendor.', 'symptoms': ul('Weight changes in the last week.', 'One rater far above others for one vendor.'), 'impact': 'Complaint from a losing vendor; selection re-run.',
         'investigation': ol('Compare weight versions.', 'Rater deviation by vendor.'), 'root_cause': 'Weights not frozen before scoring; no bias checks.', 'mitigation': 'Independent review.',
         'solution': 'Signed-off criteria and weights before responses, independent scoring with anchors, trimmed mean, deviation check, decision record.',
         'steps': ol('Freeze criteria.', 'Anchors.', 'Independent scoring.', 'Checks.', 'Record.'),
         'code': snippet('Rater deviation check (untested)', '''SELECT rater, vendor, AVG(score - avg_score) AS mean_deviation
FROM scores JOIN (SELECT vendor, criterion, AVG(score) AS avg_score FROM scores GROUP BY vendor, criterion) a
  USING (vendor, criterion)
GROUP BY rater, vendor HAVING ABS(AVG(score - avg_score)) > 0.8''', 'sql', 'untested'),
         'alternatives': ul('External evaluator.'), 'tradeoffs': 'More process.', 'validation': 'Same winner under trimmed mean and sensitivity.', 'monitoring': 'Audit trail.',
         'interview': '"Weights are frozen before anyone sees a response."'},
        {'id': 'sc-close', 'title': 'A 0.05 lead', 'industry': 'Banking', 'kind': 'Close result', 'context': 'Two finalists within 0.05 on weighted score.', 'architecture': 'Lakehouse platform.', 'volume': 'Three-year contract.',
         'problem': 'The steering committee asked whether the result was meaningful.', 'symptoms': ul('Small gap.', 'Performance scored from vendor claims.'), 'impact': 'Decision delayed.',
         'investigation': ol('Sensitivity analysis.', 'Which criteria separate the finalists?'), 'root_cause': 'Opinions on the deciding criterion.', 'mitigation': 'Extend the timeline by four weeks.',
         'solution': 'A four-week PoC on the top workloads with pre-written success criteria; re-score performance from measurements; re-run sensitivity.',
         'steps': ol('Success criteria.', 'PoC.', 'Re-score.', 'Sensitivity.', 'Recommend with conditions.'),
         'code': snippet('PoC success criteria (untested)', '''workloads: top 20 queries by cost, nightly ingestion at 2x peak
pass: p95 query time <= 8 s on 18 of 20; ingestion done by 05:00; SSO with our identity provider
exit test: export all tables and metadata to open formats within 48 h
evidence: scripts and timings in the repository, run by our engineers''', 'yaml', 'untested'),
         'alternatives': ul('Pick the cheaper one.'), 'tradeoffs': 'Four weeks and PoC cost.', 'validation': 'Winner first in 82% of weight trials.', 'monitoring': 'PoC results archived.',
         'interview': '"When weights decide, measure the criteria that separate the finalists."'},
        {'id': 'sc-lockin', 'title': 'The best product with the worst exit', 'industry': 'Healthcare', 'kind': 'Conditions', 'context': 'The winning platform scored low on openness.', 'architecture': 'Analytics platform.', 'volume': 'Patient data.',
         'problem': 'Concern about lock-in and future price rises.', 'symptoms': ul('Proprietary storage.', 'No exit clause.'), 'impact': 'Long-term risk.',
         'investigation': ol('Exit cost estimate.', 'Contract review.'), 'root_cause': 'Weakness accepted without a mitigation.', 'mitigation': 'None yet.',
         'solution': 'Contract conditions: data export in open formats, exit assistance, price caps for years 4 and 5; architecture: keep curated data in open table formats where possible.',
         'steps': ol('List weaknesses.', 'Condition per weakness.', 'Negotiate.', 'Verify in contract.'),
         'code': snippet('Conditions in the recommendation (untested)', '''Recommendation: Vendor B, subject to:
1. Contractual export of all data and metadata in open formats, tested annually
2. Exit assistance of 90 days at no extra cost
3. Price increase cap of 5% per year for years 4 and 5''', 'text', 'untested'),
         'alternatives': ul('Choose the more open runner-up.'), 'tradeoffs': 'Harder negotiation.', 'validation': 'Clauses signed.', 'monitoring': 'Annual exit test.',
         'interview': '"A winner comes with conditions for its weaknesses."'},
    ],
    'questions': [
        Q(1, 'E', 'rfi', 'Conceptual', 'What is the difference between an RFI and an RFP?', 'Stage.', 'RFI learns the market and builds a long list; RFP asks a short list for detailed proposals, pricing and terms.', 'Process.', 'Same thing.', 'Skipping the RFI.', 'Stages.'),
        Q(2, 'E', 'ko', 'Conceptual', 'What is a knock-out criterion?', 'Minimum.', 'A minimum a vendor must meet to stay in, regardless of other scores.', 'Criteria.', 'A low weight.', 'Trading off non-negotiables.', 'Minimum.'),
        Q(3, 'E', 'd', 'Multiple choice', 'Why was Vendor D excluded?', 'Knock-out.', 'Security and compliance 2.6, below the 3.0 minimum.', 'Lab.', 'Too expensive.', 'Weighting it away.', 'Knock-out.', '#lab',
          options=['Security below the 3.0 minimum', 'Highest cost', 'Lowest performance', 'Rater bias'], answer=0),
        Q(4, 'E', 'freeze', 'Conceptual', 'When should weights be fixed?', 'Before.', 'Before any response is read, with sign-off.', 'Governance.', 'After scoring.', 'Adjusting weights to a favourite.', 'Freeze.'),
        Q(5, 'I', 'trim', 'Scenario', 'One rater inflates one vendor. What protects the result?', 'Aggregation.', 'Trimmed mean or median with five or more raters, plus a deviation check per rater and vendor.', 'Bias.', 'Plain mean.', 'Ignoring outliers.', 'Trimmed.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the weighted score for one vendor.', 'Average.', 'def weighted_score(row, weights):\n    return sum(row[c] * w for c, w in weights.items()) / sum(weights.values())', 'Scoring.', 'Plain sum.', 'Unnormalised weights.', 'Weighted average.', '#lab',
          output='   Vendor A  3.897'),
        Q(7, 'I', 'sens', 'Scenario', 'Vendor A wins in 80% of weight trials. What does that tell you?', 'Robust.', 'The lead is fairly robust to weight choices; a result near 50% would mean the weights decide.', 'Sensitivity.', 'A is 80% better.', 'Misreading the number.', 'Robustness.', '#lab'),
        Q(8, 'I', 'calib', 'Conceptual', 'Raters gave Vendor B security 2, 3, 3, 4 and 5. What next?', 'Calibration.', 'Calibration session on the evidence and anchors, then independent re-scoring.', 'Process.', 'Average and move on.', 'Hiding disagreement.', 'Calibrate.', '#lab'),
        Q(9, 'A', 'poc', 'Architecture design', 'Design a PoC for two close finalists.', 'Deciding criteria.', 'Test the criteria that separate them on your data with pre-written pass criteria, run by your engineers, including an exit test; time-boxed.', 'PoC.', 'Vendor-run demos.', 'Criteria after results.', 'Pre-written.', '#scenarios'),
        Q(10, 'A', 'cost', 'Technology selection', 'How should cost enter the scoring?', 'Normalise.', 'Three-year TCO converted to a score (e.g. 5 × cheapest ÷ vendor), weighted like other criteria; show TCO separately too.', 'Cost.', 'Licence price only.', 'Ignoring years 2-3.', 'TCO score.', '#lab'),
        Q(11, 'A', 'conditions', 'Scenario', 'The winner scores 2.2 on openness. What do you recommend?', 'Conditions.', 'Recommend with conditions: export in open formats, exit assistance, price caps, annual exit tests.', 'Negotiation.', 'Pick the runner-up.', 'Ignoring weaknesses.', 'Conditions.', '#lab'),
        Q(12, 'A', 'anchors', 'Configuration', 'Why write scoring anchors?', 'Consistency.', 'They make a 4 mean the same to every rater and reduce disagreement.', 'Scoring.', 'They slow scoring.', 'Vague scales.', 'Anchors.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a selection process for an enterprise data platform.', 'End to end.', 'Requirements and criteria with sign-off, RFI, RFP with anchors and knock-outs, independent scoring, bias and sensitivity checks, PoC, negotiation with conditions, decision record.', 'Synthesis.', 'Pick the market leader.', 'No audit trail.', 'Process.', '#concepts'),
        Q(14, 'X', 'politics', 'Scenario', 'The CIO prefers a vendor that ranks third. How do you respond?', 'Evidence.', 'Show the criteria, scores, sensitivity and PoC results; ask which criterion or weight the CIO sees differently; if weights change, document why and re-run.', 'Influence.', 'Change scores quietly.', 'Hidden manipulation.', 'Transparent.', '#concepts'),
        Q(15, 'X', 'build', 'Open-ended', 'When should you build or assemble open-source components instead of buying?', 'Fit.', 'When the capability differentiates you, open components meet the need, you have the skills to operate them, and the total cost including people is lower; otherwise buy.', 'Strategy.', 'Always build.', 'Ignoring operating cost.', 'Build vs buy.', '#concepts'),
    ],
    'mistakes': [
        M('Changing weights after scoring', 'A favourite.', 'Indefensible result.', 'Freeze first.', 'Documented correction of an error.'),
        M('Plain means with few raters', 'Simple.', 'One rater decides.', 'Trimmed mean, deviation checks.', 'Many raters.'),
        M('Scoring performance from vendor claims', 'Quick.', 'Wrong winner.', 'PoC on your workload.', 'Clear-cut gaps.'),
        M('No knock-outs', 'Everything tradeable.', 'Insecure winner.', 'Knock-outs for non-negotiables.', 'None.'),
        M('Winner without conditions', 'Done.', 'Lock-in and price rises.', 'Conditions in contract.', 'None.'),
        M('Ignoring sensitivity', 'One number.', 'Fragile choice.', 'Weight trials.', 'Large gaps.')],
    'decision': {'intro': 'Which check for which risk?', 'rows': [
        ('Non-negotiable requirement', 'Knock-out minimum', 'Excludes regardless of other scores.'),
        ('Rater bias', 'Trimmed mean and deviation check', 'One person cannot decide.'),
        ('Close result', 'Sensitivity, then PoC', 'Measure the deciding criteria.'),
        ('Rater disagreement', 'Calibration session', 'Shared understanding.'),
        ('Winner with weaknesses', 'Contract conditions', 'Mitigate lock-in.')]},
    'assessment': {
        'quiz': [
            Z('KO', 'Which vendor failed a knock-out?', ['Vendor D', 'Vendor A', 'Vendor B', 'Vendor C'], 'Security.'),
            Z('Rank', 'Winner on rater scores?', ['Vendor A', 'Vendor B', 'Vendor C', 'Vendor D'], '3.897.'),
            Z('Sens', 'Vendor A first in what share of weight trials?', ['80%', '18%', '50%', '100%'], 'Robust lead.'),
            Z('Bias', 'Under the biased plain mean, who wins?', ['Vendor C', 'Vendor A', 'Vendor B', 'Vendor D'], 'One rater.'),
            Z('PoC', 'Winner after the PoC?', ['Vendor B', 'Vendor A', 'Vendor C', 'Vendor D'], 'Measured performance.'),
            Z('Cond', 'Condition for Vendor B?', ['Exit and data export terms', 'Lower performance', 'More raters', 'Security knock-out'], 'Openness 2.2.')],
        'assignment': '<p>For a technology decision you face, write criteria with weights, knock-outs and anchors; score at least three options with at least three raters; run the bias and sensitivity checks with the lab code; design a PoC for the finalists; and write the recommendation with conditions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: criteria and anchors 3, scoring and checks 3, PoC design 2, recommendation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['RFI, RFP, PoC, negotiation.', 'Freeze criteria and weights first.', 'Knock-outs for non-negotiables.', 'Trimmed mean and calibration.', 'Sensitivity before deciding.', 'Winner plus conditions.'],
        'terms': [('RFI', 'Market questionnaire.'), ('RFP', 'Detailed proposal request.'), ('Knock-out', 'Minimum to stay in.'), ('Trimmed mean', 'Mean without extremes.'), ('Sensitivity analysis', 'How results change with weights.')],
        'configs': [('CRITERIA', 'rfp.py', 'Weights and knock-outs'), ('SCORES', 'rfp.py', 'Rater scores'), ('TCO', 'rfp.py', 'Three-year cost'), ('POC_PERFORMANCE', 'rfp.py', 'Measured scores')],
        'practices': ['Scoring anchors.', 'Contact log for every vendor.', 'Pre-written PoC criteria.', 'Decision record with all scores.'],
        'talking': ['Weights are frozen first.', 'Measure what decides.', 'Winners come with conditions.']},
    'references': [
        {'title': 'UK Government: Technology Code of Practice', 'url': 'https://www.gov.uk/guidance/the-technology-code-of-practice', 'version': 'current', 'note': 'Open standards, avoiding lock-in, value for money.'},
        {'title': 'TOGAF Standard', 'url': 'https://www.opengroup.org/togaf', 'version': '10th edition', 'note': 'Architecture governance and opportunities and solutions.'},
        {'title': 'Saaty: Analytic Hierarchy Process (overview)', 'url': 'https://en.wikipedia.org/wiki/Analytic_hierarchy_process', 'version': 'current', 'note': 'Structured multi-criteria decisions.'},
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'Recording the selection decision.'}],
}
