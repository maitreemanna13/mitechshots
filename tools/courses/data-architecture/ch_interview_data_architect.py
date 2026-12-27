"""Chapter: Interviews for data architects and senior data architects (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/interview_architect (Python standard library).
Prompts and prices are illustrative.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'interview-data-architect',
    'title': 'Interviews: Data Architect and Senior Data Architect',
    'description': 'How architect interviews work: requirements first, estimates said aloud, trade-offs, governance '
                   'and a checker for the classic estimation slips.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Architecture, modelling, governance and cost modules.', 'At least one capstone.'],
    'objectives': [
        'Describe the rounds in data architect loops and what each tests.',
        'Run a design conversation: requirements, estimates, options, decision, risks.',
        'Estimate volumes, rates, storage and cost aloud, and catch unit slips.',
        'Answer governance, security and cost questions as an architect, not a tool user.',
        'Present a past architecture and defend its decisions.',
    ],
    'why': '<p>Architect interviews test judgement more than recall. The interviewer wants to see you turn an unclear business need into requirements, size it, compare options, choose one with honest trade-offs, and show how it will be governed, secured, operated and paid for. Many strong engineers fail here by jumping to tools, or by producing numbers that are a thousand times wrong.</p>'
           '<p>The lab estimates three classic prompts. Clickstream for 50 million users is 2 billion events a day: 23.1 thousand a second on average and 69.4 thousand at peak, 2 TB a day raw and 243 TB stored over two years. A candidate who divided by 3,600 instead of 86,400, forgot the peak factor, wrote GB as TB and ignored compression ends up 6,000 times too high on storage. The checker names each slip from the ratio. The numbers also change the design: the clickstream and IoT prompts need partitioned logs; payments kept for seven years need a retention and legal-hold policy.</p>',
    'roles': ['Data Architect', 'Senior Data Architect', 'Enterprise Data Architect', 'Solutions Architect (Data)'],
    'outcomes': ['A design conversation pattern.', 'Fluent estimation.', 'A past-architecture presentation.'],
    'concepts': {
        'simple': ul(
            '<strong>Design conversation</strong>: requirements, estimates, options, decision, risks, in that order.',
            '<strong>Back-of-the-envelope estimate</strong>: a quick, rounded calculation said aloud to size a system.',
            '<strong>Peak factor</strong>: how much busier the busiest period is than the average.',
            '<strong>Unit slip</strong>: an error of 1,000 between KB, MB, GB and TB, or of 86,400 between days and seconds.',
            '<strong>Architecture walkthrough</strong>: presenting a system you designed and defending its decisions.'),
        'intermediate': '''
<p><strong>The rounds.</strong> A design round on a business problem; a data modelling round; a governance, security and compliance discussion; a walkthrough of a past architecture; a stakeholder or leadership round. Senior architect loops add strategy questions: target state, roadmap, build versus buy.</p>
<p><strong>Requirements first.</strong> Ask who uses the data, how fresh it must be, how much there is, how long it is kept, what regulations apply, and what success looks like. Write the answers down where the interviewer can see them; they become your decision criteria.</p>
<p><strong>Say the estimate aloud.</strong> "50 million users times 40 events is 2 billion a day; divided by 86,400 is about 23 thousand a second; three times that at peak." The interviewer follows the reasoning and can correct an assumption before it spreads.</p>''',
        'advanced': '''
<p><strong>Catching slips.</strong> Compare each result with a known anchor: 1 TB a day is about 12 MB a second; 100 thousand events a second is a busy but ordinary streaming system; a petabyte of object storage costs tens of thousands a month at list price. If a number feels wrong, its ratio to the right one is usually 1,000, 86,400, 24, 3,600, the peak factor or the compression ratio.</p>
<p><strong>Numbers drive design.</strong> Peak rates above tens of thousands a second suggest a partitioned log and autoscaled consumers; hundreds of terabytes suggest tiering and lifecycle rules; seven-year retention needs legal hold and deletion policies. Tie each design element to a number or requirement.</p>
<p><strong>Options and decision.</strong> Present two or three options with criteria from the requirements, choose one, say what you give up, and name what would make you revisit it. This is an ADR spoken aloud.</p>''',
        'architect': '''
<p><strong>Governance answers.</strong> Ownership by domain, classification and access by attribute, lineage, retention, quality SLAs, and how they are enforced in the platform rather than in documents.</p>
<p><strong>Walkthrough of past work.</strong> Ten minutes: the business problem, constraints, the architecture, two key decisions with alternatives, what went wrong, what you would change. Expect deep follow-ups on any box in your diagram.</p>
<p><strong>Senior architect signals.</strong> Target state and roadmap with sequencing, cost and value framed for executives, standards adopted by many teams, and decisions you chose not to make centrally.</p>''',
    },
    'diagrams': [
        {'id': 'conversation', 'title': 'The design conversation',
         'caption': 'Five steps, each written where the interviewer can see it.',
         'svg': '''<svg viewBox="0 0 660 100" role="img" aria-labelledby="da-t da-d" class="dg">
<title id="da-t">Architect design conversation</title>
<desc id="da-d">Requirements, then estimates, then two or three options, then a decision with trade-offs, then risks, governance and operations.</desc>
<rect class="dg-box" x="10" y="25" width="120" height="50"/><text class="dg-txt" x="20" y="55">requirements</text>
<rect class="dg-box" x="140" y="25" width="120" height="50"/><text class="dg-txt" x="150" y="55">estimates</text>
<rect class="dg-box" x="270" y="25" width="120" height="50"/><text class="dg-txt" x="280" y="55">options</text>
<rect class="dg-acc" x="400" y="25" width="120" height="50"/><text class="dg-txt" x="410" y="55">decision</text>
<rect class="dg-box" x="530" y="25" width="120" height="50"/><text class="dg-txt" x="540" y="55">risks, ops</text>
<line class="dg-line" x1="130" y1="50" x2="140" y2="50"/><line class="dg-line" x1="260" y1="50" x2="270" y2="50"/><line class="dg-line" x1="390" y1="50" x2="400" y2="50"/><line class="dg-line" x1="520" y1="50" x2="530" y2="50"/></svg>'''},
        {'id': 'slips', 'title': 'Estimation slips',
         'caption': 'The candidate\'s clickstream errors, from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="ds-t ds-d" class="dg">
<title id="ds-t">Estimation slips</title>
<desc id="ds-d">Average rate 24 times too high from mixing hours and days. Peak rate wrong by hours-days and missing peak factor. Raw volume 1000 times too high from a unit slip. Stored volume 6000 times too high from a unit slip and ignored compression.</desc>
<rect class="dg-box" x="10" y="10" width="150" height="110"/><text class="dg-txt" x="18" y="34">avg/s x24</text><text class="dg-mut" x="18" y="60">hours vs days</text>
<rect class="dg-box" x="175" y="10" width="150" height="110"/><text class="dg-txt" x="183" y="34">peak/s x8</text><text class="dg-mut" x="183" y="60">x24 and /3</text><text class="dg-mut" x="183" y="82">no peak factor</text>
<rect class="dg-box" x="340" y="10" width="150" height="110"/><text class="dg-txt" x="348" y="34">raw x1000</text><text class="dg-mut" x="348" y="60">GB written as TB</text>
<rect class="dg-acc" x="505" y="10" width="150" height="110"/><text class="dg-txt" x="513" y="34">stored x6000</text><text class="dg-mut" x="513" y="60">unit slip and</text><text class="dg-mut" x="513" y="82">no compression</text></svg>'''},
    ],
    'lab': {
        'goal': 'Estimate three architecture prompts, derive one aloud, and diagnose a candidate\'s slips from the ratios.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>estimate.py</code> holds three prompts with users, events, sizes, peak factors, compression and retention, an estimator, a slip checker that tries single and paired factors, and a number formatter.</p>',
        'steps': [
            '<strong>Run</strong> <code>python estimate_lab.py</code> and repeat the clickstream derivation aloud without looking.',
            '<strong>Add</strong> a prompt of your own (for example 5,000 stores sending sales every minute) and estimate it on paper first.',
            '<strong>Change</strong> the peak factor for IoT to 4. Does the design hint change?',
            '<strong>Add</strong> network egress cost to the estimator.',
        ],
        'code': [
            tested('estimate.py: estimator and slip checker', 'interview_architect/estimate.py'),
            tested('estimate_lab.py', 'interview_architect/estimate_lab.py', 'interview_architect/estimate_lab'),
            tested('test_estimate.py', 'interview_architect/test_estimate.py'),
            snippet('Anchors worth memorising (untested)', '''1 day = 86,400 s  (about 10^5)
1 TB/day ~ 12 MB/s
1 million/day ~ 12/s
1 billion/day ~ 12,000/s
1 KB x 1 billion = 1 TB
Object storage ~ 20-25 per TB-month at list price (check current pricing)''', 'text', 'untested'),
        ],
        'verify': ul('Clickstream: 2.0bn a day, 23.1k/s average, 69.4k/s peak, 243 TB stored, about 5.6k a month.', 'IoT: 200k/s average.', 'Candidate: x24, x24 and /3, x1000, x1000 and x6.', 'Design hints: partitioned logs for clickstream and IoT; retention policy for payments.'),
        'extend': ul('Add compute estimates (cores for a given throughput per core).', 'Add replication and backup multipliers.'),
    },
    'scenarios': [
        {'id': 'sc-tools', 'title': 'The candidate who started with Kafka', 'industry': 'Interviewing', 'kind': 'Design round', 'context': 'Prompt: design analytics for a ride-hailing company.', 'architecture': 'Design round.', 'volume': '60 minutes.',
         'problem': 'Tools named in the first minute; no requirements.', 'symptoms': ul('Interviewer asked "why?" repeatedly.'), 'impact': 'No hire.',
         'investigation': ol('Review the first ten minutes.'), 'root_cause': 'Habit from engineering interviews.', 'mitigation': 'Practise the conversation pattern.',
         'solution': 'Requirements and estimates first; tools only when an option needs them.',
         'steps': ol('Ask.', 'Write.', 'Estimate.', 'Options.', 'Decide.'),
         'code': snippet('Requirement questions (untested)', '''Who uses it and for what decisions?
How fresh: seconds, minutes, daily?
How much: users, events, sizes, growth?
How long kept, and which regulations apply?
What does success look like in six months?''', 'text', 'untested'),
         'alternatives': ul('Ask the interviewer to set requirements.'), 'tradeoffs': 'Slower start.', 'validation': 'Design tied to requirements.', 'monitoring': 'Mock feedback.',
         'interview': '"I will design to your requirements, so let me ask five questions first."'},
        {'id': 'sc-units', 'title': 'A petabyte that was a terabyte', 'industry': 'Interviewing', 'kind': 'Estimation', 'context': 'Storage estimate in a design round.', 'architecture': 'Estimation.', 'volume': 'Off by 1,000.',
         'problem': 'Design built for a petabyte; real need was a terabyte.', 'symptoms': ul('Over-engineered design.'), 'impact': 'Judgement questioned.',
         'investigation': ol('Re-derive aloud.'), 'root_cause': 'GB written as TB.', 'mitigation': 'Anchor checks.',
         'solution': 'Say each step aloud and compare with anchors.',
         'steps': ol('Derive.', 'Anchor.', 'Correct.'),
         'code': snippet('Self-check (untested)', '''2 billion events x 1 KB = 2 x 10^12 bytes = 2 TB   (not 2 PB)
2 TB/day / 86,400 s = about 23 MB/s                  (plausible for one log cluster)''', 'text', 'untested'),
         'alternatives': ul('Skip numbers.'), 'tradeoffs': 'Time.', 'validation': 'Anchors agree.', 'monitoring': 'Practice.',
         'interview': '"Let me sanity-check that: 1 TB a day is about 12 MB a second."'},
        {'id': 'sc-walk', 'title': 'The walkthrough with no decisions', 'industry': 'Interviewing', 'kind': 'Past work', 'context': 'Candidate presented a large platform diagram.', 'architecture': 'Walkthrough round.', 'volume': '30 boxes.',
         'problem': 'Described every box, defended none.', 'symptoms': ul('Follow-ups exposed gaps.'), 'impact': 'Down-levelled.',
         'investigation': ol('Count decisions explained.'), 'root_cause': 'Inventory instead of story.', 'mitigation': 'Restructure.',
         'solution': 'Ten minutes: problem, constraints, simplified diagram, two decisions with alternatives, a failure, what you would change.',
         'steps': ol('Simplify diagram.', 'Pick decisions.', 'Rehearse.'),
         'code': snippet('Walkthrough outline (untested)', '''1. Problem and constraints (1 min)
2. Architecture, 6-8 boxes (2 min)
3. Decision 1: options, choice, trade-off (2 min)
4. Decision 2 (2 min)
5. What went wrong and how we recovered (2 min)
6. What I would change now (1 min)''', 'text', 'untested'),
         'alternatives': ul('Show everything.'), 'tradeoffs': 'Less breadth.', 'validation': 'Follow-ups handled.', 'monitoring': 'Mock feedback.',
         'interview': '"Two decisions defended beat thirty boxes described."'},
    ],
    'questions': [
        Q(1, 'E', 'order', 'Conceptual', 'What is the order of a design conversation?', 'Five steps.', 'Requirements, estimates, options, decision, risks and operations.', 'Foundations.', 'Tools first.', 'Skipping requirements.', 'Order.'),
        Q(2, 'E', 'peak', 'Conceptual', 'Why include a peak factor?', 'Capacity.', 'Systems must handle the busiest period, not the average.', 'Estimation.', 'Average is enough.', 'Undersized systems.', 'Peak.'),
        Q(3, 'E', 'anchor', 'Multiple choice', 'Roughly how many MB a second is 1 TB a day?', 'Anchor.', 'About 12 MB a second.', 'Estimation.', '1 MB/s.', 'Unit slips.', 'Anchor.', '#lab',
          options=['About 12 MB/s', 'About 1 MB/s', 'About 120 MB/s', 'About 1 GB/s'], answer=0),
        Q(4, 'E', 'rounds', 'Conceptual', 'Which rounds are typical for data architects?', 'Rounds.', 'Design, modelling, governance and security, past-architecture walkthrough, stakeholder or leadership.', 'Process.', 'Coding only.', 'Unprepared walkthrough.', 'Rounds.'),
        Q(5, 'I', 'derive', 'Scenario', 'Derive the clickstream estimate aloud.', 'Steps.', '50m x 40 = 2bn a day; /86,400 = 23k/s; x3 = 69k/s peak; x1 KB = 2 TB/day; x730/6 = 243 TB.', 'Estimation.', 'Guess.', 'Silent maths.', 'Aloud.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Estimate rates, volume and cost from a prompt.', 'Formula.', "def estimate(p):\n    events_day = p['units'] * p['per_day']\n    avg_s = events_day / 86_400\n    raw_tb_day = events_day * p['bytes'] / 1e12\n    stored_tb = raw_tb_day * p['days'] / p['compression']\n    return dict(events_day=events_day, avg_per_s=avg_s, peak_per_s=avg_s * p['peak'],\n                raw_tb_day=raw_tb_day, stored_tb=stored_tb, cost_month=stored_tb * 1000 * 0.023)", 'Estimation.', 'Skip compression.', 'Unit slips.', 'Code.', '#lab',
          output='   clickstream       2.0bn    23.1k    69.4k        2.00        243             5.6k'),
        Q(7, 'I', 'slip', 'Scenario', 'A candidate\'s stored volume is 6,000 times too high. Why?', 'Ratio.', 'A unit slip (1,000) combined with ignored compression (6).', 'Estimation.', 'Bad luck.', 'Not checking ratios.', 'Ratio.', '#lab'),
        Q(8, 'I', 'drive', 'Conceptual', 'How do numbers change the design?', 'Thresholds.', 'High peak rates need partitioned logs; hundreds of TB need tiering; long retention needs legal hold policies.', 'Design.', 'They do not.', 'Numbers as decoration.', 'Drive.'),
        Q(9, 'A', 'options', 'Scenario', 'Present options for the clickstream analytics store.', 'Options.', 'Lakehouse tables with streaming ingest versus warehouse with micro-batches versus real-time OLAP for the freshest views; criteria from requirements; choose and state trade-offs.', 'Design.', 'One option.', 'No criteria.', 'Options.', '#concepts'),
        Q(10, 'A', 'governance', 'Scenario', 'Answer: "How would you govern customer data on this platform?"', 'Enforced.', 'Domain ownership, classification, attribute-based access, masking, lineage, retention and deletion enforced by the platform, audits.', 'Governance.', 'A policy document.', 'Unenforced rules.', 'Enforce.', '#concepts'),
        Q(11, 'A', 'buy', 'Scenario', 'Answer: "Build or buy a data catalog?"', 'Criteria.', 'Criteria: integration, lineage depth, cost, team capacity; usually buy or adopt open source, build glue; revisit triggers.', 'Strategy.', 'Always build.', 'No criteria.', 'Decide.', '#concepts'),
        Q(12, 'A', 'walk', 'Scenario', 'Structure a ten-minute walkthrough of your past architecture.', 'Story.', 'Problem, constraints, simplified diagram, two decisions with alternatives, failure, what you would change.', 'Presentation.', 'Every box.', 'No decisions.', 'Story.', '#scenarios'),
        Q(13, 'X', 'target', 'Architecture design', 'Answer: "Describe a target state for our data platform in three years."', 'Strategy.', 'Ask goals and pain first; capabilities not tools; sequenced roadmap with value early; standards; cost; what stays decentralised.', 'Senior architect.', 'Tool list.', 'Big bang.', 'Target.', '#concepts'),
        Q(14, 'X', 'payments', 'Architecture design', 'Design storage for seven years of payments (30m accounts).', 'Retention.', '120m transactions a day, about 123 TB stored; tiering, immutability, legal hold, deletion rules, access audit.', 'Design.', 'One hot table.', 'No retention policy.', 'Design.', '#lab'),
        Q(15, 'X', 'prepare', 'Open-ended', 'Plan preparation for a senior architect loop.', 'Plan.', 'Two walkthroughs, ten estimates aloud, three design mocks, governance answers, a target-state story.', 'Preparation.', 'Tool study.', 'No mocks.', 'Plan.', '#concepts'),
    ],
    'mistakes': [
        M('Starting with tools', 'Familiar.', 'No requirements.', 'Ask first.', 'Interviewer specifies tools.'),
        M('Silent estimation', 'Concentration.', 'Errors spread unseen.', 'Say each step.', 'None.'),
        M('Unit slips', 'Speed.', 'Wrong design scale.', 'Anchors.', 'None.'),
        M('One option only', 'Confidence.', 'No trade-offs shown.', 'Two or three options.', 'Trivial choices.'),
        M('Governance as documents', 'Easy.', 'Unenforced.', 'Platform enforcement.', 'None.'),
        M('Describing every box', 'Thorough.', 'No decisions defended.', 'Two decisions.', 'None.')],
    'decision': {'intro': 'What the numbers suggest in a design round.', 'rows': [
        ('Peak above tens of thousands a second', 'Partitioned log, autoscaled consumers', 'Throughput.'),
        ('Hundreds of TB stored', 'Tiering and lifecycle rules', 'Cost.'),
        ('Retention of seven years or more', 'Legal hold and deletion policy', 'Compliance.'),
        ('Small, steady volumes', 'A single well-sized system', 'Simplicity.')]},
    'assessment': {
        'quiz': [
            Z('Events', 'Clickstream events a day?', ['2.0bn', '50m', '23.1k', '17.3bn'], 'Users x events.'),
            Z('Peak', 'Clickstream peak per second?', ['69.4k', '23.1k', '200k', '555.6k'], 'x3.'),
            Z('Stored', 'Clickstream stored TB?', ['243', '182', '1,460', '2'], 'Compression 6.'),
            Z('Slip', 'Ratio for a GB/TB slip?', ['1,000', '86,400', '24', '6'], 'Units.'),
            Z('IoT', 'IoT average per second?', ['200k', '300k', '17.3bn', '20k'], 'Every 10 s.'),
            Z('Order', 'First step of the conversation?', ['Requirements', 'Tools', 'Diagram', 'Cost'], 'Ask first.')],
        'assignment': '<p>Record yourself answering one design prompt in 45 minutes using the conversation pattern, including an estimate said aloud. Then prepare a ten-minute walkthrough of your capstone with two defended decisions. Check your estimates with the lab.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: conversation pattern 4, estimate 3, walkthrough 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Requirements, estimates, options, decision, risks.', 'Say estimates aloud.', 'Check ratios: 1,000, 86,400, 24, peak, compression.', 'Numbers drive design.', 'Governance is enforced.', 'Walkthrough: two decisions.'],
        'terms': [('Peak factor', 'Busiest versus average.'), ('Anchor', 'Known reference number.'), ('Unit slip', 'Off by 1,000.'), ('Target state', 'Where the platform should be.'), ('Walkthrough', 'Past architecture story.')],
        'configs': [('PROMPTS', 'estimate.py', 'Inputs'), ('SLIPS', 'estimate.py', 'Known factors'), ('diagnose', 'estimate.py', 'Ratio checker'), ('STORAGE_PRICE_GB_MONTH', 'estimate.py', 'Illustrative')],
        'practices': ['Ten estimates aloud.', 'Two walkthroughs rehearsed.', 'Design mocks with a timer.', 'Memorise anchors.'],
        'talking': ['Let me ask five questions first.', '1 TB a day is about 12 MB a second.', 'Two decisions defended beat thirty boxes.']},
    'references': [
        {'title': 'Alex Xu: System Design Interview, back-of-the-envelope estimation', 'url': 'https://bytebytego.com/courses/system-design-interview/back-of-the-envelope-estimation', 'version': '2020', 'note': 'Estimation practice.'},
        {'title': 'Jeff Dean: Numbers everyone should know', 'url': 'https://gist.github.com/jboner/2841832', 'version': 'n/a', 'note': 'Latency anchors.'},
        {'title': 'TOGAF Standard', 'url': 'https://www.opengroup.org/togaf', 'version': '10', 'note': 'Architecture practice.'},
        {'title': 'Amazon S3 pricing', 'url': 'https://aws.amazon.com/s3/pricing/', 'version': 'current', 'note': 'Check storage prices.'}],
}
