"""Chapter: Master and reference data management (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/mdm_match (Python standard library).
All people, codes and figures are invented. Harbour Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'mdm-reference-data',
    'title': 'Master and Reference Data at Bank Scale: Probabilistic Matching, Hub Styles and Effective Dates',
    'description': 'Match customers across systems with Fellegi-Sunter weights, set merge and review thresholds, '
                   'choose an MDM hub style and keep reference data effective-dated.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Data is generated with a fixed seed.',
    'lab_minutes': 40,
    'prerequisites': ['Master data, reference data, semantic layers and data marts (Module 1).', 'Critical data elements (this module).'],
    'objectives': [
        'Score record pairs with probabilistic (Fellegi-Sunter) weights.',
        'Set auto-merge and clerical review thresholds from measured precision and recall.',
        'Use blocking, and see what it misses.',
        'Choose between registry, consolidation, coexistence and centralised hub styles.',
        'Keep reference data effective-dated so past reports can be rerun.',
    ],
    'why': '<p>Harbour Bank holds customers in its core banking, cards and web systems, with no shared key. The board\'s active-customer count depends on knowing which records are the same person. Rule-based matching (Module 1) works for clean data. At bank scale you need weights, thresholds and a review queue.</p>'
           '<p>The lab generates 1,224 records for 600 real customers, with typos, nicknames, house moves, swapped dates and 4% twins. Blocking on birth year cuts 748,476 comparisons to 14,528. With auto-merge at weight 12, 32 twin pairs are wrongly merged. Raising it to 16 removes every false merge, at the cost of 226 pairs for clerical review. A second blocking pass on surname and postcode recovers 7 of the pairs that blocking had missed.</p>',
    'roles': ['Data Architect', 'MDM Lead', 'Data Steward', 'Data Engineer'],
    'outcomes': ['A matching design with thresholds.', 'A hub-style decision.', 'An effective-dated reference data model.'],
    'concepts': {
        'simple': ul(
            '<strong>Master data</strong>: the core entities shared across the business: customers, products, accounts, counterparties.',
            '<strong>Reference data</strong>: controlled code lists: countries, currencies, industry codes, product types.',
            '<strong>Matching</strong>: deciding which records describe the same real thing.',
            '<strong>Golden record</strong>: the best combined view, with links back to each source record.'),
        'intermediate': '''
<p><strong>Fellegi-Sunter weights.</strong> For each field, <em>m</em> is the chance it agrees when two records are the same person, and <em>u</em> the chance it agrees when they are not. Agreement adds log2(m/u); disagreement adds log2((1-m)/(1-u)); a missing value adds nothing. Email agreement is worth +9.9 because different people almost never share one; first-name agreement only +3.9.</p>
<p><strong>Blocking.</strong> Comparing every pair is O(n<sup>2</sup>): 748,476 pairs for 1,224 records, and billions at bank scale. Blocking compares only records that share a key, here birth year. It is fast, but a pair with a typo in the key is never compared: 11 true pairs here. Use two or more blocking passes with different keys.</p>
<p><strong>Three outcomes.</strong> At or above the upper threshold, merge automatically. Between the thresholds, send to clerical review. Below the lower threshold, keep apart. Stewards work the review queue.</p>''',
        'advanced': '''
<p><strong>Choosing thresholds.</strong> Measure on labelled data. With auto-merge at 12, the 32 false merges are twins: same surname, birth date and address, different first name, and often no email. Their weight is 3.7 + 5.6 + 6.4 - 3.6 = 12.1. A false merge is worse than a missed match: it mixes two people\'s accounts, which is a privacy breach and a KYC problem. Raising the upper threshold to 16 removes all of them, and review grows from 127 to 226 pairs.</p>
<p><strong>Review capacity.</strong> The review queue is a staffing decision. If a steward reviews 200 pairs a day, 226 is about a day\'s work for this batch. Daily volume is what matters, so size it from new records each day.</p>
<p><strong>Reference data with effective dates.</strong> Codes change: in the lab K64 "Financial services" is split into K64.1 and K64.2 from 2025. Store valid-from and valid-to for every code. A 2024 report rerun today must use the 2024 codes. Mapping old codes forward is a separate, explicit step, never a silent overwrite.</p>''',
        'architect': '''
<p><strong>Hub styles.</strong> <em>Registry</em>: the hub keeps only the cross-reference and match results, and sources stay as they are (light, fast to start). <em>Consolidation</em>: the hub builds golden records for analytics, and sources are unchanged. <em>Coexistence</em>: golden records are published back to sources, which may still edit them. <em>Centralised</em>: master data is created in the hub only (strongest control, biggest change). Many banks start with consolidation in the lakehouse and move key attributes to coexistence later.</p>
<p><strong>In the lakehouse.</strong> Run matching as a pipeline over Delta tables. Keep a crosswalk table (source key to master key, with match weight and decision), golden records with survivorship rules, and a review table that stewards update. Every merge and split must be auditable and reversible.</p>
<p><strong>Governance.</strong> Master data needs owners per entity, survivorship rules agreed by those owners, a steward-run review queue, and quality measures on duplicates and false merges. Reference data needs one owner per code list and a change process with effective dates.</p>''',
    },
    'diagrams': [
        {'id': 'thresholds', 'title': 'Two thresholds, three outcomes',
         'caption': 'From the lab: upper 16, lower 4 gives no false merges and 226 pairs to review.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="th-t th-d" class="dg">
<title id="th-t">Match thresholds</title>
<desc id="th-d">Pairs scored below 4 are kept apart, between 4 and 16 go to clerical review, and 16 or above merge automatically. Twins score about 12 and fall into review.</desc>
<rect class="dg-box" x="20" y="40" width="160" height="50"/><text class="dg-txt" x="40" y="70">keep apart</text>
<rect class="dg-warn" x="180" y="40" width="260" height="50"/><text class="dg-txt" x="250" y="70">clerical review: 226</text>
<rect class="dg-acc" x="440" y="40" width="180" height="50"/><text class="dg-txt" x="460" y="70">auto-merge: 609</text>
<g class="dg-mut"><text x="170" y="110">4</text><text x="430" y="110">16</text><text x="300" y="130">twins score 12.1</text><text x="20" y="155">weight = sum of log2(m/u) for agreements and log2((1-m)/(1-u)) for disagreements</text></g>
<line class="dg-line" x1="345" y1="118" x2="345" y2="90"/></svg>'''},
        {'id': 'hubs', 'title': 'MDM hub styles',
         'caption': 'More control means more change to source systems.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="hb-t hb-d" class="dg">
<title id="hb-t">Hub styles</title>
<desc id="hb-d">Registry keeps cross-references only; consolidation builds golden records for analytics; coexistence publishes golden records back to sources; centralised creates master data only in the hub.</desc>
<rect class="dg-box" x="20" y="30" width="140" height="80"/><rect class="dg-acc" x="170" y="30" width="140" height="80"/><rect class="dg-box" x="320" y="30" width="140" height="80"/><rect class="dg-box" x="470" y="30" width="150" height="80"/>
<g class="dg-txt"><text x="35" y="55">registry</text><text x="185" y="55">consolidation</text><text x="335" y="55">coexistence</text><text x="485" y="55">centralised</text></g>
<g class="dg-mut"><text x="35" y="80">cross-reference</text><text x="35" y="98">only</text><text x="185" y="80">golden records</text><text x="185" y="98">for analytics</text><text x="335" y="80">published back</text><text x="335" y="98">to sources</text><text x="485" y="80">authored in hub</text><text x="485" y="98">only</text>
<text x="20" y="135">less control, less change</text><text x="470" y="135">more control, more change</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Match customers across three systems with weights and thresholds, and query effective-dated reference data.',
        'setup': '<p>Python 3.10 or later; standard library only. Data is generated with a fixed seed and true identities, so precision and recall can be measured.</p>',
        'steps': [
            '<strong>Run</strong> <code>python match_lab.py</code>. Which thresholds would you choose, and why?',
            '<strong>Calculate</strong> by hand the weight of a twin pair with no email. Check that it is about 12.1.',
            '<strong>Change</strong> the email u value to 0.05 (shared family emails). What happens to false merges?',
            '<strong>Set</strong> the twin share to 10%. How large must the review queue be?',
            '<strong>Add</strong> a code that is retired with no replacement. What should <code>current_code</code> return?',
        ],
        'code': [
            tested('match.py: weights, blocking, thresholds, reference data', 'mdm_match/match.py'),
            tested('match_lab.py', 'mdm_match/match_lab.py', 'mdm_match/match_lab'),
            tested('test_match.py', 'mdm_match/test_match.py'),
        ],
        'verify': ul('1,224 records for 600 customers; 785 true matching pairs.', 'Blocking: 14,528 pairs instead of 748,476.', 'Upper 12: 32 false merges. Upper 16: none, 226 to review.', 'Second blocking pass: missed 24 to 17.'),
        'extend': ul('Learn m and u from the data with expectation maximisation.', 'Run the same matching with Splink on Spark (untested here).'),
    },
    'scenarios': [
        {'id': 'sc-twins', 'title': 'The merged twins', 'industry': 'Banking', 'kind': 'False merge', 'context': 'Twins at the same address were merged.', 'architecture': 'Consolidation hub.', 'volume': '32 pairs in a sample.',
         'problem': 'One twin saw the other\'s accounts online.', 'symptoms': ul('Customer complaint.', 'Weights just above threshold.'), 'impact': 'Privacy breach.',
         'investigation': ol('Reviewed merges near the threshold.'), 'root_cause': 'Upper threshold too low; first-name disagreement outweighed.', 'mitigation': 'Split the records; reviewed near-threshold merges.',
         'solution': 'Raise the auto-merge threshold and send the band to clerical review; make merges reversible.',
         'steps': ol('Measure on labelled data.', 'Raise upper.', 'Staff review.'), 'code': snippet('Rule', '''weight >= 16 -> merge; 4 <= weight < 16 -> review; else keep apart''', 'text'),
         'alternatives': ul('Never auto-merge on name and address alone.'), 'tradeoffs': 'More review.', 'validation': 'False-merge rate on samples.', 'monitoring': 'Splits per month.',
         'interview': '"A false merge is worse than a missed match."'},
        {'id': 'sc-block', 'title': 'The typo in the blocking key', 'industry': 'Banking', 'kind': 'Recall', 'context': 'Birth year mistyped in one system.', 'architecture': 'Batch matching.', 'volume': '11 pairs.',
         'problem': 'Duplicates never compared.', 'symptoms': ul('Same customer twice in counts.'), 'impact': 'Overstated customer count.',
         'investigation': ol('Checked true pairs across blocks.'), 'root_cause': 'Single blocking key.', 'mitigation': 'Second pass.',
         'solution': 'Union of several blocking passes with different keys.',
         'steps': ol('Add surname and postcode pass.', 'Measure recall.'), 'code': snippet('Blocking', '''pairs(records, ('birth year', 'surname and postcode'))''', 'python'),
         'alternatives': ul('Phonetic keys.'), 'tradeoffs': 'More comparisons.', 'validation': 'Recall on labelled set.', 'monitoring': 'Duplicate rate.',
         'interview': '"Blocking trades recall for speed; use several keys."'},
        {'id': 'sc-codes', 'title': 'The rerun that changed history', 'industry': 'Banking', 'kind': 'Reference data', 'context': 'Industry codes updated in place.', 'architecture': 'Code table without dates.', 'volume': '1 code split.',
         'problem': 'A 2024 report rerun gave different sector totals.', 'symptoms': ul('Regulator asked why.'), 'impact': 'Credibility.',
         'investigation': ol('Compared code tables.'), 'root_cause': 'No effective dates.', 'mitigation': 'Restored the old version.',
         'solution': 'Effective-dated code lists; explicit forward mapping.',
         'steps': ol('Add valid_from and valid_to.', 'Query as of date.', 'Map forward explicitly.'), 'code': snippet('As of', '''SELECT label FROM industry WHERE code = :c AND valid_from <= :d AND :d < valid_to''', 'sql'),
         'alternatives': ul('Snapshot per report.'), 'tradeoffs': 'More complex joins.', 'validation': 'Rerun equality.', 'monitoring': 'Code changes.',
         'interview': '"Reference data needs dates, or history changes."'},
    ],
    'questions': [
        Q(1, 'E', 'master', 'Conceptual', 'What is the difference between master data and reference data?', 'Entities versus codes.', 'Master data describes core shared entities (customers, products); reference data is controlled code lists (countries, currencies, industry codes).', 'Foundations.', 'Transactional data.', 'Treating codes as master data.', 'Entities versus code lists.'),
        Q(2, 'E', 'golden', 'Conceptual', 'What is a golden record?', 'Best view.', 'The best combined record for one real entity, built with survivorship rules and linked to each source record.', 'MDM.', 'Single source.', 'Losing source links.', 'Best combined view.'),
        Q(3, 'E', 'block', 'Multiple choice', 'Why use blocking?', 'Pairs.', 'To avoid comparing every pair; only records sharing a key are compared.', 'Scale.', 'Sorted neighbourhood.', 'Comparing all pairs.', 'Fewer comparisons.', '#concepts',
          options=['To avoid comparing every pair of records', 'To encrypt records', 'To delete duplicates', 'To speed up queries'], answer=0),
        Q(4, 'E', 'outcomes', 'Conceptual', 'What are the three outcomes of probabilistic matching?', 'Thresholds.', 'Auto-merge above the upper threshold, clerical review between thresholds, keep apart below the lower.', 'Process.', 'Binary match.', 'One threshold only.', 'Merge, review, apart.'),
        Q(5, 'I', 'weight', 'Scenario', 'Email has m = 0.98 and u = 0.001. What is its agreement weight?', 'log2(m/u).', 'log2(980) ≈ 9.9.', 'Weights.', 'Natural log.', 'Using m alone.', 'About +9.9.', '#lab'),
        Q(6, 'I', 'twins', 'Scenario', 'Why are twins merged at an upper threshold of 12?', 'Sum.', 'Surname +3.7, birth date +5.6, postcode +6.4, first name -3.6, email missing: 12.1, just over 12.', 'Thresholds.', 'Exclude by first name.', 'Ignoring disagreement weights.', 'Weight 12.1.', '#lab'),
        Q(7, 'I', 'trade', 'Scenario', 'Raising the upper threshold from 12 to 16 removes 32 false merges and adds 99 reviews. Worth it?', 'Cost of error.', 'Yes: a false merge mixes two customers\' accounts, a privacy and KYC failure; review costs about half a steward-day.', 'Trade-off.', 'Lower threshold with sampling.', 'Optimising only for automation.', 'Yes.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write the pair weight for a dict of fields with (m, u), skipping missing values.', 'log2.', "def weight(a, b, fields):\n    w = 0.0\n    for f, (m, u) in fields.items():\n        if a[f] is None or b[f] is None:\n            continue\n        w += math.log2(m / u) if a[f] == b[f] else math.log2((1 - m) / (1 - u))\n    return w", 'Matching.', 'Splink.', 'Penalising missing values.', 'Sum of log weights.', '#lab',
          output='identical record without email -> 19.6'),
        Q(9, 'A', 'hub', 'Scenario', 'Harbour Bank wants one customer count for the board within six months. Which hub style?', 'Change.', 'Consolidation in the lakehouse: golden records for analytics without changing source systems; consider coexistence later for key attributes.', 'Architecture.', 'Registry.', 'Centralised first.', 'Consolidation.', '#concepts'),
        Q(10, 'A', 'dates', 'SQL', 'Write a query for the industry label of code :c as of date :d.', 'Effective dates.', "SELECT label FROM industry\nWHERE code = :c AND valid_from <= :d AND :d < valid_to;", 'Reference data.', 'Snapshots.', 'Overwriting codes.', 'As-of query.', '#concepts',
          output="('K64', '2024-12-31') -> Financial services\n('K64', '2025-06-30') -> no row"),
        Q(11, 'A', 'recall', 'Scenario', 'Recall is 96.9% with birth-year blocking. How do you improve it?', 'Blocking.', 'Add a second blocking pass on surname and postcode (or phonetic keys); union the pairs; re-measure. In the lab, missed pairs fall from 24 to 17.', 'Recall.', 'Lower thresholds.', 'Single key.', 'More blocking passes.', '#lab'),
        Q(12, 'A', 'audit', 'Scenario', 'A steward finds a wrong merge. What must the platform support?', 'Reversibility.', 'Splitting the golden record, restoring source links in the crosswalk, recording who and why, and re-propagating to consumers.', 'Controls.', 'Manual fix.', 'Irreversible merges.', 'Auditable splits.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s customer MDM on Databricks.', 'Components.', 'Source extracts to Delta; standardisation; multi-pass blocking; Fellegi-Sunter scoring; thresholds from labelled samples; crosswalk, golden record and review tables; steward review app; survivorship rules agreed by owners; audit of merges and splits; quality measures on duplicates and false merges.', 'Synthesis.', 'Commercial MDM.', 'Rules only.', 'Pipeline plus review.', '#concepts'),
        Q(14, 'X', 'tune', 'Open-ended', 'How do you set and maintain m and u values?', 'Learning.', 'Start from labelled samples or expectation maximisation; recompute as data changes (for example shared family emails raise u); monitor false-merge samples.', 'Tuning.', 'Fixed guesses.', 'Never retuning.', 'Learn and monitor.', '#lab'),
        Q(15, 'X', 'select', 'Technology selection', 'Build matching in the lakehouse or buy an MDM product?', 'Fit.', 'Build (for example Splink on Spark) when the need is analytical consolidation and the team can run it; buy when you need coexistence or centralised authoring, workflows and stewardship UI at scale.', 'Choice.', 'Hybrid.', 'Choosing by features.', 'Depends on hub style.', '#concepts'),
    ],
    'mistakes': [
        M('Auto-merging aggressively', 'Fewer reviews.', 'Privacy breaches.', 'Higher upper threshold, review band.', 'Low-risk entities.'),
        M('A single blocking key', 'Fast.', 'Missed duplicates.', 'Several passes.', 'Very clean keys.'),
        M('Overwriting reference codes', 'Simple tables.', 'History changes.', 'Effective dates.', 'Codes that never change.'),
        M('Irreversible merges', 'Simpler model.', 'Errors stick.', 'Crosswalk and audit.', 'None.')],
    'decision': {'intro': 'Which hub style?', 'rows': [
        ('Need one view for analytics fast', 'Consolidation', 'No source change.'),
        ('Only need cross-references', 'Registry', 'Lightest.'),
        ('Sources must use golden data', 'Coexistence', 'Publish back.'),
        ('Strict control of creation', 'Centralised', 'Most change.')]},
    'assessment': {
        'quiz': [
            Z('Pairs', 'Pairs compared after blocking?', ['14,528', '748,476', '1,224', '785'], 'Birth year.'),
            Z('FM', 'False merges with upper 12?', ['32', '0', '127', '11'], 'Twins.'),
            Z('Rev', 'Review pairs with upper 16, lower 4?', ['226', '127', '478', '0'], 'Band.'),
            Z('Email', 'Email agreement weight?', ['+9.9', '+3.9', '+5.6', '-3.6'], 'log2(0.98/0.001).'),
            Z('Miss', 'Missed pairs after the second blocking pass?', ['17', '24', '0', '11'], 'Recovered 7.'),
            Z('Ref', 'Label of K64 as of 2025-06-30?', ['None: it was replaced', 'Financial services', 'Banking', 'Holding companies'], 'Split in 2025.')],
        'assignment': '<p>Design matching for an entity you know: fields with m and u estimates, blocking keys, thresholds with expected review volume, hub style, survivorship rules and the reference data model with effective dates.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: weights 2, blocking 2, thresholds and review 3, hub style 1, reference data 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['m and u give field weights.', 'Block with several keys.', 'Two thresholds, three outcomes.', 'False merges are worse.', 'Choose hub style by change.', 'Effective-dated reference data.'],
        'terms': [('m probability', 'Agreement when the same entity.'), ('u probability', 'Agreement when different.'), ('Blocking', 'Comparing only within shared keys.'), ('Clerical review', 'Human decision on uncertain pairs.'), ('Effective date', 'Period a code is valid.')],
        'configs': [('FIELDS', 'match.py', 'm and u per field'), ('BLOCK_KEYS', 'match.py', 'Blocking passes'), ('INDUSTRY', 'match.py', 'Effective-dated codes')],
        'practices': ['Measure on labelled samples.', 'Staff the review queue.', 'Make merges reversible.', 'Owner per code list.'],
        'talking': ['A false merge is worse than a missed match.', 'Blocking trades recall for speed.', 'Reference data needs dates, or history changes.']},
    'references': [
        {'title': 'Fellegi and Sunter: A theory for record linkage (JASA, 1969)', 'url': 'https://doi.org/10.1080/01621459.1969.10501049', 'version': '1969', 'note': 'The model.'},
        {'title': 'Splink: probabilistic record linkage', 'url': 'https://moj-analytical-services.github.io/splink/', 'version': '4.x', 'note': 'Open source, runs on Spark.'},
        {'title': 'Databricks: entity resolution solution accelerator', 'url': 'https://www.databricks.com/solutions/accelerators/customer-entity-resolution', 'version': 'current', 'note': 'Lakehouse pattern.'}],
}
