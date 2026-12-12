"""Chapter: Databricks, EMR or Glue (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks, Amazon EMR and AWS Glue documentation; explanations, code, examples and diagrams are
original. The lab is a tested weighted-decision tool with sensitivity analysis in
tools/course_code/platform_decision; its weights and scores are a fictional team's judgements, not product ratings.
"""

CHAPTER = {
    'slug': 'databricks-emr-glue',
    'title': 'Choosing a Platform: Databricks, EMR or Glue',
    'description': 'Comparing Databricks, Amazon EMR and AWS Glue for a lakehouse, and making the choice with a '
                   'weighted decision matrix and sensitivity analysis.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Product documentation as of December 2026. Decision tool tested with Python 3.10.',
    'lab_minutes': 45,
    'prerequisites': ['The earlier chapters of this module.'],
    'objectives': [
        'Describe what Databricks, EMR and Glue each provide and what you operate yourself.',
        'Write criteria and a scoring rubric that fit your organisation, not a generic one.',
        'Compute a weighted decision and test how sensitive it is to each weight.',
        'Explain why the same products can rank differently for two organisations.',
        'Present a platform recommendation with its assumptions visible.',
    ],
    'why': '<p>Platform choices are usually argued from favourite features. A better approach writes down what '
           'matters, how much, and how each option scores against a rubric, then asks how wrong the weights would '
           'have to be before the answer changed. That turns an opinion into a decision others can check.</p>'
           '<p>The lab applies this to one fictional organisation: Databricks wins at 4.000, but a small batch-only '
           'team with the same scores picks Glue. The products did not change; the needs did.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Engineering Manager'],
    'outcomes': ['A tested decision tool with sensitivity analysis.', 'A comparison of the three platforms.',
                 'A decision record template.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Databricks</strong>: a managed data and AI platform built around Spark and Delta Lake, with Unity
Catalog governance, SQL warehouses, jobs and pipelines, available on AWS, Azure and Google Cloud.</li>
<li><strong>Amazon EMR</strong>: managed clusters running open-source engines such as Spark, Hive, Trino, Flink and
HBase; also EMR Serverless and EMR on EKS.</li>
<li><strong>AWS Glue</strong>: serverless data integration with Spark-based ETL jobs, crawlers, and the Glue Data
Catalog, which other AWS services (including EMR and Athena) can use as their metastore.</li>
</ul>''',
        'intermediate': '''
<p><strong>What you operate</strong> differs most. On Glue you write jobs and the service runs them. On EMR you
choose versions, instance types and scaling (less with EMR Serverless) and can install and tune open-source
components. On Databricks the platform manages runtimes and compute, and adds governance, SQL serving and
pipeline features of its own.</p>
<p><strong>Typical fits</strong>, not rules: Glue for scheduled batch ETL into an AWS lake with modest operational
staff; EMR for teams that want open-source engines and control, or already run Hadoop-style workloads; Databricks for
a single platform covering engineering, SQL analytics, streaming and governance, or for more than one cloud.</p>
<p><strong>Open table formats</strong> reduce lock-in: Delta Lake and Apache Iceberg tables can be read by more than
one engine, so storage can outlive the platform choice.</p>''',
        'advanced': '''
<p><strong>A weighted decision matrix</strong>: list criteria; give each a weight for your organisation; score each
option 1&ndash;5 against a written rubric; normalise the weights; sum. The lab's organisation weights governance (9)
and operational effort (8) highly, giving Databricks 4.000, EMR 3.511 and Glue 3.467.</p>
<p><strong>Sensitivity analysis</strong> asks how far each weight must move before the winner changes. Here,
governance, SQL and streaming weights can go anywhere from 0 to 50 without changing the answer; open-source
portability would need to rise from 4 to 15.5, and operational effort from 8 to 32.5. A decision that only flips under
implausible weights is robust; one that flips with a small change needs more evidence.</p>
<p><strong>Scores are judgements</strong>. They should come from a rubric ("5 = fine-grained access control,
lineage and audit across all workloads, built in") and from proofs of concept on your workloads, not from marketing
material.</p>''',
        'architect': '''
<p><strong>The decision record</strong>: context; criteria with weights and who set them; the rubric; scores with
evidence (proof-of-concept results, cost estimates for your volumes); totals; sensitivity; the recommendation; what
would change it; and a review date.</p>
<p><strong>Mixed estates are common</strong>: Glue Data Catalog plus EMR for some teams, Databricks for others, all on
open table formats in one lake. The decision then is about the default for new work and the integration points
(catalogue, identity, storage layout).</p>
<p><strong>Exit costs</strong>: estimate them for every option: data in open formats is cheap to move; jobs written
against proprietary features and governance rules expressed in one product's terms are not.</p>''',
    },
    'diagrams': [
        {
            'id': 'responsibility',
            'title': 'What you operate on each platform',
            'caption': 'More of the stack is yours on EMR clusters; less on Glue; Databricks adds platform features '
                       'on top of managed compute.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Operational responsibility</title>
<desc id="rs-d">Three columns. EMR on EC2: you choose versions, instances, scaling and components. Glue: you write jobs and set capacity; the service runs them. Databricks: you write jobs and choose compute types; the platform manages runtimes and adds governance, SQL warehouses and pipelines.</desc>
<g class="dg-box"><rect x="10" y="20" width="200" height="150" rx="4"/><rect x="220" y="20" width="200" height="150" rx="4"/><rect x="430" y="20" width="200" height="150" rx="4"/></g>
<g class="dg-txt"><text x="22" y="46">EMR on EC2</text><text x="232" y="46">Glue</text><text x="442" y="46">Databricks</text></g>
<g class="dg-mut"><text x="22" y="72">you: versions,</text><text x="22" y="92">instances, scaling,</text><text x="22" y="112">components</text><text x="22" y="140">(less on Serverless)</text>
<text x="232" y="72">you: jobs and</text><text x="232" y="92">capacity</text><text x="232" y="112">service: runs them</text>
<text x="442" y="72">you: jobs, compute</text><text x="442" y="92">type</text><text x="442" y="112">platform: runtimes,</text><text x="442" y="132">governance, SQL</text></g>
</svg>''',
        },
        {
            'id': 'totals',
            'title': 'Same scores, different organisations',
            'caption': 'From the lab: only the weights changed between the two rankings.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="tt-t tt-d" class="dg">
<title id="tt-t">Weighted totals for two organisations</title>
<desc id="tt-d">Organisation A: Databricks 4.000, EMR 3.511, Glue 3.467. Small batch-only team: Glue 3.939, Databricks 3.697, EMR 3.515.</desc>
<g class="dg-txt"><text x="10" y="24">Organisation A</text><text x="330" y="24">Small batch-only team</text></g>
<g class="dg-acc"><rect x="10" y="40" width="280" height="30" rx="3"/><rect x="330" y="40" width="276" height="30" rx="3"/></g>
<g class="dg-box"><rect x="10" y="85" width="246" height="30" rx="3"/><rect x="10" y="130" width="243" height="30" rx="3"/>
<rect x="330" y="85" width="259" height="30" rx="3"/><rect x="330" y="130" width="246" height="30" rx="3"/></g>
<g class="dg-txt"><text x="20" y="60">Databricks 4.000</text><text x="20" y="105">EMR 3.511</text><text x="20" y="150">Glue 3.467</text>
<text x="340" y="60">Glue 3.939</text><text x="340" y="105">Databricks 3.697</text><text x="340" y="150">EMR 3.515</text></g>
</svg>''',
        },
        {
            'id': 'sensitivity',
            'title': 'How far each weight must move',
            'caption': 'From the lab: the decision is robust to governance, SQL and streaming weights.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="se-t se-d" class="dg">
<title id="se-t">Sensitivity of the decision</title>
<desc id="se-d">Open-source portability flips the winner to EMR at weight 15.5 from 4. Skills flips to EMR at 17.5 from 6. Cost control flips to EMR at 28.5 from 6. Operational effort flips to Glue at 32.5 from 8. Governance, SQL and streaming never flip between 0 and 50.</desc>
<g class="dg-warn"><rect x="10" y="10" width="620" height="30" rx="3"/><rect x="10" y="47" width="620" height="30" rx="3"/></g>
<g class="dg-box"><rect x="10" y="84" width="620" height="30" rx="3"/><rect x="10" y="121" width="620" height="30" rx="3"/></g>
<rect class="dg-acc" x="10" y="158" width="620" height="30" rx="3"/>
<g class="dg-txt"><text x="20" y="30">portability 4 to 15.5: EMR</text><text x="20" y="67">skills 6 to 17.5: EMR</text>
<text x="20" y="104">cost control 6 to 28.5: EMR</text><text x="20" y="141">operational effort 8 to 32.5: Glue</text>
<text x="20" y="178">governance, SQL, streaming: no change from 0 to 50</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Make a platform decision explicit, then test how robust it is.',
        'setup': '<p>Python 3.10 or later. The weights and scores are a fictional team\'s judgements.</p>',
        'steps': [
            '<strong>Read</strong> <code>WEIGHTS</code> and <code>SCORES</code> in <code>decision_lab.py</code> and '
            'the rubric in this chapter.',
            '<strong>Run</strong> <code>python decision_lab.py</code>.',
            '<strong>Replace</strong> the weights with your organisation\'s and score the options against the rubric '
            'with evidence.',
            '<strong>Read</strong> the sensitivity output: which weights are close to flipping?',
            '<strong>Run</strong> <code>python -m unittest test_decision.py</code>.',
        ],
        'code': [
            {'title': 'decision.py', 'lang': 'python', 'status': 'tested', 'file': 'platform_decision/decision.py'},
            {'title': 'decision_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'platform_decision/decision_lab.py', 'output': 'platform_decision/decision_lab'},
            {'title': 'test_decision.py', 'lang': 'python', 'status': 'tested',
             'file': 'platform_decision/test_decision.py'},
            {'title': 'A rubric for one criterion', 'lang': 'markdown', 'status': 'illustrative',
             'src': '''## Governance and catalogue (score 1-5)
5  Fine-grained access (rows, columns), lineage and audit across all workloads, built in.
4  Table-level access, audit and lineage built in; fine-grained access with extra services.
3  Central catalogue; access control and audit through separate services you integrate.
2  Catalogue only; access control per engine.
1  No central catalogue.
Evidence required: proof-of-concept notes, documentation links, who scored it.'''},
        ],
        'verify': '''<ul>
<li>Databricks 4.000, EMR 3.511, Glue 3.467.</li>
<li>Flip points: portability 15.5, skills 17.5 and cost control 28.5 to EMR; operational effort 32.5 to Glue.</li>
<li>Small team: Glue 3.939 first.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a minimum-score rule: an option scoring 1 on any criterion weighted 8 or more is excluded.</li>
<li>Vary two weights at once and print the region where each option wins.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-glue-first',
            'title': 'A small team that did not need a platform',
            'industry': 'Charity', 'kind': 'Platform choice',
            'context': 'Two engineers loading nightly files into an S3 lake for reporting in another tool.',
            'architecture': 'Batch only; BI outside the platform.',
            'volume': 'Illustrative.',
            'problem': 'Choosing between three platforms.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>Weights from the team\'s needs.</li><li>Sensitivity.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Glue with the Glue Data Catalog and Iceberg tables; review in a year.',
            'steps': '<ol><li>Decision record.</li><li>Open table format.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s small-team ranking',
                     'src': 'Glue        3.939\nDatabricks  3.697\nEMR         3.515'},
            'alternatives': '<ul><li>Databricks if BI and streaming grow.</li></ul>',
            'tradeoffs': 'Fewer built-in features.',
            'validation': 'Operational time per month.',
            'monitoring': 'Needs against the record.',
            'interview': '"Weights come from the organisation; the same products rank differently."',
        },
        {
            'id': 'sc-hadoop-team',
            'title': 'A Hadoop team moving to the cloud',
            'industry': 'Telecoms', 'kind': 'Platform choice',
            'context': 'A team with deep Spark, Hive and HBase skills.',
            'architecture': 'On-premises Hadoop.',
            'volume': 'Illustrative.',
            'problem': 'Where to land.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>High weights on skills and portability.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'EMR for the lift, with Iceberg tables to keep later options open.',
            'steps': '<ol><li>Decision record.</li><li>Migration plan.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Why weights matter',
                     'src': 'open-source portability      at weight 15.5 (from 4) -> EMR'},
            'alternatives': '<ul><li>Databricks with a longer re-skilling plan.</li></ul>',
            'tradeoffs': 'More operations.',
            'validation': 'Migration milestones.',
            'monitoring': 'Operational effort.',
            'interview': '"Skills and portability can dominate; say so in the weights."',
        },
        {
            'id': 'sc-fragile',
            'title': 'A decision that flipped on review',
            'industry': 'Retail', 'kind': 'Governance',
            'context': 'A recommendation was presented with totals only.',
            'architecture': 'Decision matrix without sensitivity.',
            'volume': 'Not applicable.',
            'problem': 'A reviewer changed one weight slightly and the winner changed.',
            'symptoms': '<ul><li>Lost confidence in the recommendation.</li></ul>',
            'impact': 'Weeks of delay.',
            'investigation': '<ol><li>Ran sensitivity.</li></ol>',
            'root_cause': 'Close totals; no sensitivity shown.',
            'mitigation': 'Proof of concept on the close criteria.',
            'solution': 'Always present flip points; gather evidence where they are close.',
            'steps': '<ol><li>Sensitivity.</li><li>Evidence.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Flip point',
                     'src': "flip_point(WEIGHTS, SCORES, 'skills we already have')"},
            'alternatives': '<ul><li>Not applicable.</li></ul>',
            'tradeoffs': 'More analysis.',
            'validation': 'Decision survives review.',
            'monitoring': 'Not applicable.',
            'interview': '"Show how far the weights must move before the answer changes."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['glue'], 'format': 'Conceptual',
         'q': 'What is the Glue Data Catalog used for beyond Glue?', 'hint': 'Metastore.',
         'solution': 'As a metastore for other AWS services such as EMR and Athena.', 'why': 'Shared catalogue.',
         'alternatives': 'Hive metastore.', 'mistakes': 'Separate catalogues per engine.',
         'interview': 'Shared catalogue.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['emr'], 'format': 'Multiple choice',
         'q': 'Which offers the most control over open-source components?',
         'options': ['EMR on EC2', 'Glue', 'A SQL warehouse', 'None'], 'answer': 0, 'hint': 'Clusters.',
         'solution': 'EMR on EC2.', 'why': 'You choose components and configuration.',
         'alternatives': 'EMR Serverless.', 'mistakes': 'Not applicable.', 'interview': 'Control vs effort.',
         'related': ['#diagrams']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['dbx'], 'format': 'Conceptual',
         'q': 'Name two features Databricks adds beyond managed Spark.', 'hint': 'This module.',
         'solution': 'Unity Catalog governance and SQL warehouses (also pipelines, Photon, Auto Loader).',
         'why': 'Platform features.', 'alternatives': 'Not applicable.', 'mistakes': 'Just Spark.',
         'interview': 'Platform, not engine.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['method'], 'format': 'Conceptual',
         'q': 'What does sensitivity analysis tell you?', 'hint': 'Flip.',
         'solution': 'How much a weight must change before the recommendation changes.', 'why': 'Robustness.',
         'alternatives': 'Not applicable.', 'mistakes': 'Totals only.', 'interview': 'Flip points.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'What does this print with decision.py?', 'hint': 'Ties.',
         'solution': "from decision import totals, ranking\n"
                     "w = {'a': 1, 'b': 1}\n"
                     "s = {'P': {'a': 4, 'b': 2}, 'Q': {'a': 3, 'b': 3}}\n"
                     "print(totals(w, s)); print(ranking(w, s))",
         'output': "{'P': 3.0, 'Q': 3.0}\n['P', 'Q']",
         'why': 'Equal totals; ties ordered by name.', 'alternatives': 'Minimum-score rule to break ties.',
         'mistakes': 'Treating the first as a real winner.', 'interview': 'Ties need judgement.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['method'], 'format': 'Scenario',
         'q': 'Two options differ by 0.02. What do you do?', 'hint': 'Evidence.',
         'solution': 'Treat it as a tie; find the criteria driving the gap and gather proof-of-concept evidence '
                     'there.', 'why': 'Scores are judgements.', 'alternatives': 'Not applicable.',
         'mistakes': 'Declaring a winner.', 'interview': 'Close means unresolved.', 'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['formats'], 'format': 'Conceptual',
         'q': 'How do open table formats affect the decision?', 'hint': 'Exit.',
         'solution': 'They reduce lock-in: data stays readable by other engines, lowering exit cost.',
         'why': 'Storage outlives platforms.', 'alternatives': 'Proprietary formats.',
         'mistakes': 'Ignoring exit.', 'interview': 'Open formats keep options.',
         'related': ['lakehouse-databricks/iceberg-hudi-comparison']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['rubric'], 'format': 'Configuration',
         'q': 'Why write a rubric before scoring?', 'hint': 'Consistency.',
         'solution': 'So scores mean the same thing across options and scorers and can be checked.',
         'why': 'Reviewable.', 'alternatives': 'Gut feel.', 'mistakes': 'Unanchored scores.',
         'interview': 'Rubrics anchor scores.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['fit'], 'format': 'Technology selection',
         'q': 'Scheduled batch ETL into an S3 lake, two engineers, no streaming: first option to evaluate?',
         'hint': 'Operational effort.', 'solution': 'Glue, then confirm with a matrix.',
         'why': 'Low operations.', 'alternatives': 'EMR Serverless.', 'mistakes': 'Choosing by popularity.',
         'interview': 'Fit to needs.', 'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['fit'], 'format': 'Technology selection',
         'q': 'Engineering, BI and streaming on one governed platform across two clouds?',
         'hint': 'Multi-cloud.', 'solution': 'Databricks is a strong candidate; confirm with a matrix.',
         'why': 'Breadth and multi-cloud.', 'alternatives': 'Per-cloud services.', 'mistakes': 'Not applicable.',
         'interview': 'Breadth.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['method'], 'format': 'Debugging',
         'q': 'A matrix gives weight 10 to every criterion. What is wrong?', 'hint': 'Normalise.',
         'solution': 'Equal weights mean no priorities; the result is just the average score. Force trade-offs.',
         'why': 'Weights express priorities.', 'alternatives': 'Rank criteria first.',
         'mistakes': 'Everything matters.', 'interview': 'Priorities are choices.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['estate'], 'format': 'Architecture design',
         'q': 'How do you run Databricks and EMR side by side?', 'hint': 'Integration points.',
         'solution': 'Shared storage in open formats, an agreed catalogue strategy, common identity, and a default '
                     'for new work.', 'why': 'Mixed estates are common.', 'alternatives': 'One platform.',
         'mistakes': 'Duplicate copies.', 'interview': 'Integrate at storage and catalogue.',
         'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['record'], 'format': 'Open-ended',
         'q': 'What belongs in a platform decision record?', 'hint': 'Architect concepts.',
         'solution': 'Context, weighted criteria, rubric, evidenced scores, totals, sensitivity, recommendation, '
                     'what would change it, review date.', 'why': 'Reviewable.', 'alternatives': 'Slides.',
         'mistakes': 'No sensitivity.', 'interview': 'Decision records.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['exit'], 'format': 'Architecture design',
         'q': 'Estimate exit cost for each option.', 'hint': 'Data, code, governance.',
         'solution': 'Data in open formats: low; jobs using platform-specific APIs: medium to high; governance '
                     'rules and pipelines in product terms: high. List each with an effort estimate.',
         'why': 'Lock-in is a cost.', 'alternatives': 'Not applicable.', 'mistakes': 'Ignoring exit.',
         'interview': 'Price the exit.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['politics'], 'format': 'Scenario',
         'q': 'A senior stakeholder prefers the option that came second. What do you do?', 'hint': 'Weights.',
         'solution': 'Ask which weights or scores they would change, run the sensitivity, and show what it takes '
                     'for their option to win; decide on evidence.', 'why': 'Makes disagreement concrete.',
         'alternatives': 'Not applicable.', 'mistakes': 'Arguing features.', 'interview': 'Argue weights, not '
                                                                                         'features.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Choosing by favourite feature', 'why': 'Ignores priorities.', 'detect': 'No weights.',
         'instead': 'Weighted matrix.', 'caveat': 'None.'},
        {'title': 'Scores without a rubric', 'why': 'Uncheckable.', 'detect': 'Scorers disagree.',
         'instead': 'Rubric and evidence.', 'caveat': 'None.'},
        {'title': 'No sensitivity', 'why': 'Fragile decisions.', 'detect': 'Flips on review.',
         'instead': 'Flip points.', 'caveat': 'None.'},
        {'title': 'Ignoring exit cost', 'why': 'Lock-in.', 'detect': 'Proprietary everything.',
         'instead': 'Open formats; estimate exit.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Starting points to test with your own matrix, not conclusions.',
        'rows': [
            ('Small team, batch ETL on AWS', 'Glue', 'Low operations.'),
            ('Open-source engines and control', 'EMR', 'Configurable.'),
            ('Engineering, BI, streaming and governance together', 'Databricks', 'One platform.'),
            ('Multiple clouds', 'Databricks', 'Available on three clouds.'),
            ('Keep options open', 'Open table formats', 'Lower exit cost.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Weights should come from:', 'options': ['Your organisation\'s priorities', 'Vendors',
                                                           'Defaults', 'Random'],
             'answer': 0, 'explain': 'Fit.', 'topic': 'Method'},
            {'q': 'Sensitivity shows:', 'options': ['Weight changes that flip the winner', 'Prices', 'Benchmarks',
                                                    'Licences'],
             'answer': 0, 'explain': 'Robustness.', 'topic': 'Method'},
            {'q': 'Glue is:', 'options': ['Serverless data integration', 'A BI tool', 'A database', 'A queue'],
             'answer': 0, 'explain': 'Docs.', 'topic': 'Products'},
            {'q': 'EMR runs:', 'options': ['Open-source engines like Spark and Trino', 'Only Glue jobs',
                                           'Only SQL warehouses', 'Nothing'],
             'answer': 0, 'explain': 'Docs.', 'topic': 'Products'},
            {'q': 'Open table formats:', 'options': ['Lower exit cost', 'Raise lock-in', 'Remove governance',
                                                     'Need one engine'],
             'answer': 0, 'explain': 'Multi-engine.', 'topic': 'Exit'},
            {'q': 'In the lab the small team picks:', 'options': ['Glue', 'Databricks', 'EMR', 'None'],
             'answer': 0, 'explain': '3.939.', 'topic': 'Lab'},
        ],
        'assignment': '<p>Write a decision record for your organisation with weights, a rubric for every criterion, '
                      'evidenced scores and sensitivity; extend the tool with a minimum-score rule and tests.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: record 4, tool 3, tests 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Glue: serverless ETL and catalogue.', 'EMR: open-source engines, more control.',
                  'Databricks: platform features across clouds.', 'Weights from your priorities.',
                  'Rubric plus evidence.', 'Sensitivity before recommendation.'],
        'terms': [('Decision matrix', 'Weighted scoring of options.'), ('Rubric', 'What each score means.'),
                  ('Flip point', 'Weight at which the winner changes.'), ('Exit cost', 'Effort to leave a '
                                                                                        'platform.'),
                  ('EMR Serverless', 'EMR without managing clusters.'), ('Glue Data Catalog', 'Shared '
                                                                                             'metastore.')],
        'configs': [('Weights', '0-10', 'Priorities'), ('Scores', '1-5', 'Against rubric'),
                    ('Sensitivity range', '0-50', 'Flip search')],
        'practices': ['Decision records.', 'Proofs of concept on close criteria.', 'Open formats.',
                      'Review dates.'],
        'talking': ['Same products, different answers.', 'Argue weights, not features.', 'Price the exit.'],
    },
    'references': [
        {'title': 'Amazon EMR Management Guide: What is Amazon EMR?',
         'url': 'https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-what-is-emr.html', 'version': 'current',
         'note': 'EMR overview.'},
        {'title': 'Amazon EMR Serverless User Guide',
         'url': 'https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html',
         'version': 'current', 'note': 'Serverless option.'},
        {'title': 'AWS Glue Developer Guide: What is AWS Glue?',
         'url': 'https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html', 'version': 'current',
         'note': 'Glue overview and Data Catalog.'},
        {'title': 'Databricks documentation: What is Databricks?',
         'url': 'https://docs.databricks.com/aws/en/introduction/', 'version': 'current',
         'note': 'Platform overview.'},
    ],
}
