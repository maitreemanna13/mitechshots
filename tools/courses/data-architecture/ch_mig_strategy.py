"""Chapter: Migration strategies and how to choose (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/strategies (pure Python; costs are
illustrative). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'migration-strategies',
    'title': 'Migration Strategies and How to Choose: The 7 Rs, Paths Over Time and Deadlines',
    'description': 'Choosing retire, retain, rehost, relocate, replatform, repurchase or refactor per workload, '
                   'and comparing migration paths over time against deadlines.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Strategy names follow AWS\'s 7 Rs (checked 2026-12-16); costs are illustrative.',
    'lab_minutes': 35,
    'prerequisites': ['Assessing a legacy data platform (this module).'],
    'objectives': [
        'Explain the 7 Rs and what each costs and delivers.',
        'Choose a strategy per workload with explicit, ordered rules.',
        'Compare migration paths by cumulative cost over time, including deadlines and double work.',
        'Explain when "rehost first, modernise later" is right, and when it is a trap.',
        'Present a portfolio decision that a steering group can sign.',
    ],
    'why': '<p>Calder Mutual\'s data centre contract ends in a year. One camp wanted to rewrite everything for Databricks, another to lift every server into EC2. Both treated the estate as one decision.</p>'
           '<p>The lab gives each of eight workloads its own strategy from ordered rules: one retire, one retain, one repurchase, two rehost, two replatform, one refactor. For the claims warehouse it compares three paths with illustrative costs. Refactoring directly misses the exit date and pays penalties. Rehosting first then refactoring is cheaper from month 13. Rehosting only is cheapest for 43 months but never delivers the change the business needs, and it falls behind after month 43. If the exit moved to month 18, refactoring directly would win.</p>',
    'roles': ['Data Architect', 'Migration Lead', 'Head of Data'],
    'outcomes': ['A strategy per workload.', 'A path comparison.', 'A portfolio decision.'],
    'concepts': {
        'simple': ul(
            '<strong>Retire</strong>: switch it off. <strong>Retain</strong>: keep it where it is for now.',
            '<strong>Rehost</strong>: lift and shift servers as they are (for example to EC2). <strong>Relocate</strong>: move a virtualised estate with little change.',
            '<strong>Replatform</strong>: move with targeted changes to managed services (a database to RDS, Hadoop jobs to EMR).',
            '<strong>Repurchase</strong>: replace with a SaaS product.',
            '<strong>Refactor</strong>: redesign for the target, for example rewriting a warehouse as a Databricks lakehouse.'),
        'intermediate': '''
<p><strong>Decide per workload, with ordered rules.</strong> Unused workloads are retired before anything else is considered; constraints (regulation, hard dependencies) force retain; commodity functions with a SaaS fit are repurchased; high-value workloads that must change are refactored; complex but stable ones are rehosted first; the rest are replatformed. Order matters, and every decision carries its reason, so it can be challenged.</p>
<p><strong>Each R has a cost profile.</strong> Rehost is fast and cheap up front with little saving afterwards; refactor is slow and expensive up front with the largest long-run saving and new capability; replatform sits between. The lab\'s monthly run costs (illustrative): on-premises 120k, rehosted 95k, refactored 55k.</p>''',
        'advanced': '''
<p><strong>Compare paths over time.</strong> Plot cumulative cost per path, including one-off migration costs, run costs, and penalties for missing deadlines. In the lab, refactoring directly takes 15 months and pays a 60k monthly penalty after the month-12 exit; rehosting first, then refactoring pays for a second move but escapes the penalty, and is cheaper from month 13.</p>
<p><strong>Watch the horizon.</strong> Over 36 months, rehost only looks cheapest (3,720k against 3,980k); over 60 months the refactor\'s lower run cost wins from month 43. Short horizons favour lift and shift; the business case must use a horizon matching the platform\'s life, and count capability, not only cost.</p>
<p><strong>Deadlines change answers.</strong> Moving the exit to month 18 makes refactoring directly the cheapest of the two modernising paths. Ask for the deadline\'s real flexibility before accepting double work.</p>''',
        'architect': '''
<p><strong>"Rehost then modernise" is a plan only if the second step is funded.</strong> Many organisations stop after the first step and run rehosted systems at cloud prices indefinitely. Put the second step in the business case with a date and owner, or choose a different path.</p>
<p><strong>Data platforms rarely rehost well.</strong> Warehouses and ETL tools moved as-is keep licences, scaling limits and operational burden. Replatforming (managed databases, EMR for Hadoop) or refactoring (lakehouse) usually pays for data; rehost suits supporting servers and time-boxed exits.</p>
<p><strong>Portfolio view.</strong> Present counts and effort by strategy, the paths for the largest workloads, assumptions and sensitivities (deadline, horizon, run costs), and what would change the decision.</p>''',
    },
    'diagrams': [
        {'id': 'paths', 'title': 'Cumulative cost of three paths',
         'caption': 'From the lab: illustrative USD k; data centre exit after month 12.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="pt-t pt-d" class="dg">
<title id="pt-t">Paths over time</title>
<desc id="pt-d">At month 36, refactor directly costs 4,035, rehost then refactor 3,980, and rehost only 3,720 thousand dollars. Rehost then refactor beats refactor directly from month 13 and beats rehost only from month 43.</desc>
<g class="dg-mut"><text x="10" y="40">refactor directly</text><text x="10" y="90">rehost, then refactor</text><text x="10" y="140">rehost only</text></g>
<rect class="dg-warn" x="180" y="26" width="404" height="22" rx="2"/><rect class="dg-acc" x="180" y="76" width="398" height="22" rx="2"/><rect class="dg-box" x="180" y="126" width="372" height="22" rx="2"/>
<g class="dg-txt"><text x="590" y="42">4,035</text><text x="584" y="92">3,980</text><text x="558" y="142">3,720</text></g>
<text class="dg-mut" x="10" y="190">at 36 months · rehost-then-refactor wins from month 13 vs direct, from month 43 vs rehost only</text></svg>'''},
        {'id': 'rs', 'title': 'Ordered rules for the 7 Rs',
         'caption': 'The first rule that applies decides; every decision keeps its reason.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Strategy rules</title>
<desc id="rs-d">If unused, retire. If it must stay, retain. If SaaS fits and it is not differentiating, repurchase. If high value and changing, refactor. If complex and stable, rehost first. If simple servers, rehost or relocate. Otherwise replatform.</desc>
<g class="dg-txt"><text x="10" y="30">1 unused?</text><text x="10" y="58">2 must stay?</text><text x="10" y="86">3 SaaS fits, not differentiating?</text><text x="10" y="114">4 high value and changing?</text><text x="10" y="142">5 complex and stable?</text><text x="10" y="170">6 simple servers?</text><text x="10" y="198">7 otherwise</text></g>
<g class="dg-mut"><text x="380" y="30">retire</text><text x="380" y="58">retain</text><text x="380" y="86">repurchase</text><text x="380" y="114">refactor</text><text x="380" y="142">rehost first</text><text x="380" y="170">rehost or relocate</text><text x="380" y="198">replatform</text></g>
<g class="dg-line"><line x1="300" y1="26" x2="370" y2="26"/><line x1="300" y1="54" x2="370" y2="54"/><line x1="300" y1="82" x2="370" y2="82"/><line x1="300" y1="110" x2="370" y2="110"/><line x1="300" y1="138" x2="370" y2="138"/><line x1="300" y1="166" x2="370" y2="166"/><line x1="300" y1="194" x2="370" y2="194"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Choose a strategy per workload and compare three migration paths over time against a deadline.',
        'setup': '<p>Python 3.10 or later; standard library only. Rules and costs are illustrative assumptions; replace them with your own.</p>',
        'steps': [
            '<strong>Run</strong> <code>python strategy_lab.py</code>. Which workload decision would you challenge, and with what evidence?',
            '<strong>Swap</strong> rules 3 and 4. Which workloads change strategy?',
            '<strong>Change</strong> the refactored run cost from 55k to 80k. Does modernising still pay within 60 months?',
            '<strong>Add</strong> a path "replatform" (8 months, 250k one-off, 75k a month afterwards) and compare.',
            '<strong>Find</strong> the latest exit month at which refactoring directly is still the dearer modernising path.',
            '<strong>Write</strong> the portfolio decision for the steering group.',
        ],
        'code': [
            tested('strategy.py: rules, paths, cumulative cost', 'strategies/strategy.py'),
            tested('strategy_lab.py', 'strategies/strategy_lab.py', 'strategies/strategy_lab'),
            tested('test_strategy.py', 'strategies/test_strategy.py'),
        ],
        'verify': ul('One retire, retain, repurchase and refactor; two rehost and two replatform.', 'At 36 months: 4,035, 3,980 and 3,720.', 'Breakevens at months 13 and 43.', 'With exit at 18, refactor directly costs 3,855.'),
        'extend': ul('Add discounting (a 6% annual rate) and compare present values.', 'Add risk: a 30% chance that refactoring takes 6 months longer.'),
    },
    'scenarios': [
        {'id': 'sc-lift', 'title': 'Lift and shift that never shifted again', 'industry': 'Insurance', 'kind': 'Strategy', 'context': 'A warehouse was rehosted to meet an exit date.', 'architecture': 'Licensed warehouse on EC2.', 'volume': 'Illustrative.',
         'problem': 'The planned refactor was never funded.', 'symptoms': ul('Cloud bills above on-premises costs.'), 'impact': 'No saving, same limits.',
         'investigation': ol('Reviewed the business case.'), 'root_cause': 'Second step not in the plan.', 'mitigation': 'Rightsizing.',
         'solution': 'Business cases include both steps with dates, owners and funding; or choose replatform.',
         'steps': ol('Fund both steps.', 'Set dates.', 'Track.'), 'code': snippet('Rule', '''rehost-then-refactor is a plan only if the refactor has a budget, owner and date''', 'text'),
         'alternatives': ul('Replatform directly.'), 'tradeoffs': 'Bigger first budget.', 'validation': 'Second-step milestone.', 'monitoring': 'Run cost against plan.',
         'interview': '"Temporary rehosts become permanent unless funded."'},
        {'id': 'sc-horizon', 'title': 'The business case with a short horizon', 'industry': 'Retail', 'kind': 'Business case', 'context': 'Options compared over 24 months.', 'architecture': 'Warehouse migration.', 'volume': 'Illustrative.',
         'problem': 'Lift and shift looked cheapest.', 'symptoms': ul('Refactor rejected on cost.'), 'impact': 'Higher run costs for years.',
         'investigation': ol('Extended the horizon to the platform life.'), 'root_cause': 'Horizon shorter than payback.', 'mitigation': 'Re-ran the case.',
         'solution': 'Horizon matching platform life, cumulative cost curves, breakeven months, and capability benefits.',
         'steps': ol('Set horizon.', 'Plot curves.', 'Report breakevens.'), 'code': snippet('Breakeven', '''breakeven("rehost, then refactor", "rehost only", horizon=60)   # month 43''', 'python'),
         'alternatives': ul('Present value analysis.'), 'tradeoffs': 'Longer forecasts are less certain.', 'validation': 'Sensitivity tests.', 'monitoring': 'Actuals against curve.',
         'interview': '"Short horizons favour lift and shift."'},
        {'id': 'sc-one', 'title': 'One strategy for the whole estate', 'industry': 'Banking', 'kind': 'Portfolio', 'context': 'Leadership mandated "refactor everything".', 'architecture': 'Mixed estate.', 'volume': 'Hundreds of workloads.',
         'problem': 'Low-value systems consumed rewrite effort.', 'symptoms': ul('Slow progress on critical systems.'), 'impact': 'Missed deadlines.',
         'investigation': ol('Classified workloads.'), 'root_cause': 'No per-workload decisions.', 'mitigation': 'Reprioritised.',
         'solution': 'Ordered rules per workload with reasons; refactor where value and change justify it.',
         'steps': ol('Classify.', 'Decide per workload.', 'Review exceptions.'), 'code': snippet('Rules', '''choose(workload)  # -> ('refactor', 'high value and changing: ...')''', 'python'),
         'alternatives': ul('Domain-by-domain decisions.'), 'tradeoffs': 'Mixed target estate.', 'validation': 'Steering sign-off.', 'monitoring': 'Strategy mix.',
         'interview': '"Decide per workload, not per estate."'},
    ],
    'questions': [
        Q(1, 'E', 'rs', 'Conceptual', 'List the 7 Rs.', 'Seven.', 'Retire, retain, rehost, relocate, replatform, repurchase, refactor.', 'Vocabulary.', 'Older 5 or 6 R lists.', 'Treating them as one choice.', 'Seven strategies.'),
        Q(2, 'E', 'first', 'Multiple choice', 'Which strategy is considered first?', 'Cheapest.', 'Retire: if it is not used, do not migrate it.', 'Scope.', 'Retain.', 'Starting with refactor.', 'Retire.', '#concepts',
          options=['Retire', 'Refactor', 'Rehost', 'Repurchase'], answer=0),
        Q(3, 'E', 'replat', 'Conceptual', 'What is replatforming?', 'Targeted change.', 'Moving with limited changes to managed services, such as a database to RDS or Hadoop jobs to EMR.', 'Middle path.', 'Rehost.', 'Confusing with refactor.', 'Managed with limited change.'),
        Q(4, 'E', 'repurchase', 'Conceptual', 'When is repurchase right?', 'SaaS.', 'When a SaaS product covers a non-differentiating function well enough.', 'Buy commodity.', 'Retain.', 'Rebuilding commodity.', 'Commodity with SaaS fit.'),
        Q(5, 'I', 'pen', 'Scenario', 'Refactor takes 15 months; the exit is month 12; penalty 60k a month. Penalty paid?', 'Months late.', '3 months × 60k = 180k.', 'Deadlines cost.', 'Negotiate the exit.', 'Ignoring penalties.', '180k.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write ordered rules returning a strategy and reason.', 'First match.', "def choose(w):\n    if not w['used']:\n        return 'retire', 'not used'\n    if w['onprem']:\n        return 'retain', 'must stay'\n    if w['saas'] and w['value'] <= 3:\n        return 'repurchase', 'SaaS fits'\n    if w['change'] and w['value'] >= 4:\n        return 'refactor', 'high value and changing'\n    return 'replatform', 'default'", 'Explainable.', 'Scoring models.', 'Unordered checks.', 'Ordered with reasons.', '#lab',
          output="('retire', 'not used') for an unused workload."),
        Q(7, 'I', 'horizon', 'Scenario', 'Why might lift and shift look cheapest in a business case?', 'Horizon.', 'Short horizons do not reach the payback of lower run costs; in the lab, refactoring pays only from month 43.', 'Long view.', 'Present value.', '24-month cases.', 'Horizon too short.', '#lab'),
        Q(8, 'I', 'data', 'Scenario', 'Why do warehouses rarely benefit from rehosting?', 'Same limits.', 'They keep licences, scaling limits and operations; savings come from managed or redesigned platforms.', 'Fit.', 'Time-boxed rehosts.', 'Assuming cloud is cheaper.', 'Same costs and limits.', '#concepts'),
        Q(9, 'A', 'two', 'Scenario', 'When is "rehost, then refactor" right?', 'Deadline.', 'When a hard deadline cannot be met by refactoring and the refactor is funded with a date and owner.', 'Conditional.', 'Negotiate deadline.', 'Unfunded second step.', 'Hard deadline, funded refactor.', '#lab'),
        Q(10, 'A', 'deadline', 'Scenario', 'The exit moves from month 12 to 18. What changes in the lab?', 'Penalty.', 'Refactoring directly pays no penalty and becomes the cheaper modernising path (3,855 vs 3,980).', 'Sensitivity.', 'Re-plan waves.', 'Keeping the old plan.', 'Direct refactor wins.', '#lab'),
        Q(11, 'A', 'retain', 'Scenario', 'A mainframe feed must stay. How do you plan around it?', 'Integration.', 'Retain it with a defined integration (CDC or file feed) to the cloud platform, and revisit at a set date.', 'Hybrid.', 'Mainframe offload tools.', 'Forcing migration.', 'Retain and integrate.', '#concepts'),
        Q(12, 'A', 'capability', 'Scenario', 'How do you count capability, not just cost?', 'Value.', 'Quantify what the change enables (new products, faster reporting, compliance) and include it alongside cost curves.', 'Business case.', 'Qualitative benefits.', 'Cost-only comparisons.', 'Value plus cost.', '#concepts'),
        Q(13, 'X', 'portfolio', 'Open-ended', 'What does a steering group need to sign a portfolio decision?', 'Summary.', 'Strategy per workload with reasons, effort and cost by strategy, path curves for big workloads, assumptions, sensitivities and what would change the decision.', 'Decision-ready.', 'Detailed appendix.', 'One slide of logos.', 'Reasons, costs, sensitivities.', '#concepts'),
        Q(14, 'X', 'risk', 'Open-ended', 'How does risk change the comparison of paths?', 'Variance.', 'Refactors have higher schedule risk; model delays (probability and length) and their penalties; a safer path can be worth a higher expected cost.', 'Risk-adjusted.', 'Monte Carlo.', 'Deterministic plans only.', 'Model delays.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Choose Calder Mutual\'s strategies.', 'Complete.', 'Retire the unused fraud rules; retain the mainframe feed with CDC; repurchase campaigns; rehost reporting VMs and finance reconciliation (time-boxed); replatform the policy mart and sandbox; rehost-then-refactor the claims warehouse given the month-12 exit, with the refactor funded; review if the exit moves.', 'Portfolio.', 'One strategy.', 'Cost-only.', 'Per-workload with paths.', '#lab'),
    ],
    'mistakes': [
        M('One strategy for everything', 'Simple message.', 'Wasted effort.', 'Per-workload rules.', 'Tiny estates.'),
        M('Unfunded second steps', 'Meet the deadline.', 'Permanent rehosts.', 'Fund both steps.', 'True short-life systems.'),
        M('Short horizons', 'Easier forecasts.', 'Wrong path chosen.', 'Platform-life horizon.', 'None.'),
        M('Ignoring deadlines', 'Ideal designs.', 'Penalties.', 'Model penalties.', 'No deadline.')],
    'decision': {'intro': 'Which R for which workload?', 'rows': [
        ('Unused', 'Retire', 'No value.'),
        ('Must stay', 'Retain', 'Constraint.'),
        ('Commodity with SaaS fit', 'Repurchase', 'Buy.'),
        ('High value, changing', 'Refactor', 'Capability.'),
        ('Stable, complex, deadline', 'Rehost then modernise (funded)', 'Speed.')]},
    'assessment': {
        'quiz': [
            Z('Mix', 'How many workloads were rehosted in the lab?', ['2', '1', '4', '0'], 'Finance and reporting.'),
            Z('36', 'Cheapest path at 36 months?', ['Rehost only', 'Refactor directly', 'Rehost, then refactor', 'All equal'], 'Short horizon.'),
            Z('43', 'When does rehost-then-refactor beat rehost only?', ['Month 43', 'Month 13', 'Never', 'Month 6'], 'Payback.'),
            Z('13', 'When does it beat refactor directly?', ['Month 13', 'Month 43', 'Month 36', 'Never'], 'Penalty.'),
            Z('18', 'With exit at 18, refactor directly costs at 36 months…', ['3,855', '4,035', '3,980', '3,720'], 'No penalty.'),
            Z('Order', 'Why is rule order important?', ['The first match decides', 'It is alphabetical', 'It is not', 'For speed'], 'Ordered rules.')],
        'assignment': '<p>For eight or more workloads you know, write ordered strategy rules with reasons, decide each, and for the largest workload compare at least three paths over a horizon matching its life, including deadlines and penalties. Report breakevens and the sensitivity to one key assumption.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rules 3, decisions 2, path comparison 3, sensitivity 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Seven Rs, decided per workload.', 'Retire first.', 'Ordered rules with reasons.', 'Cumulative cost over the right horizon.', 'Deadlines and penalties change answers.', 'Fund second steps.'],
        'terms': [('Rehost', 'Lift and shift.'), ('Replatform', 'Move with targeted changes.'), ('Refactor', 'Redesign for the target.'), ('Repurchase', 'Replace with SaaS.'), ('Breakeven', 'When one path becomes and stays cheaper.')],
        'configs': [('DC_EXIT_MONTH', 'strategy.py', 'Deadline'), ('PLANS', 'strategy.py', 'Path phases'), ('horizon', 'strategy.py', 'Comparison length')],
        'practices': ['Reasons with every decision.', 'Platform-life horizons.', 'Sensitivity on deadlines.', 'Funded second steps.'],
        'talking': ['Decide per workload, not per estate.', 'Short horizons favour lift and shift.', 'Temporary rehosts become permanent unless funded.']},
    'references': [
        {'title': 'AWS Prescriptive Guidance: migration strategies (7 Rs)', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/large-migration-guide/migration-strategies.html', 'version': 'current', 'note': 'Definitions.'},
        {'title': 'Microsoft Cloud Adoption Framework: migrate', 'url': 'https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migrate/', 'version': 'current', 'note': 'Comparable approach.'},
        {'title': 'Google Cloud: migration to Google Cloud, getting started', 'url': 'https://cloud.google.com/architecture/migration-to-gcp-getting-started', 'version': 'current', 'note': 'Migration types.'}],
}
