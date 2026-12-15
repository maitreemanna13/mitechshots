"""Chapter: centralised, decentralised and multi-tenant platforms (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/multitenant. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'centralised-decentralised-multitenant',
    'title': 'Centralised, Decentralised and Multi-Tenant Platforms',
    'description': 'Choose between one platform and many, keep tenants apart, stop one tenant slowing the rest, and split the bill in '
                   'a way people accept.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library only). Isolation and scheduling ideas as in row-level security and fair schedulers.',
    'lab_minutes': 45,
    'prerequisites': ['Data mesh and data products (this module). Basic SQL views and permissions.'],
    'objectives': [
        'Compare a central platform, separate platforms and a shared multi-tenant platform.',
        'Choose an isolation model for tenants: shared tables, schema per tenant or database per tenant.',
        'Show how fair sharing and caps change waiting times for a small tenant.',
        'Split platform cost between tenants in a way that is fair and predictable.',
        'Decide what to centralise and what to leave to business units.',
    ],
    'why': '<p>Meridale runs businesses in the UK, Ireland and the Netherlands. Each wanted its own data platform. Head office wanted one. The compromise, one platform shared by all three, brought three new problems: Irish analysts could see UK sales, a UK month-end run made Irish reports wait an hour, and nobody agreed on who should pay what.</p>'
           '<p>This chapter is about the platform, not the data ownership of the mesh chapter. In the lab one shared store serves three business units. You see how a forgotten filter leaks data and how a gateway stops it. You see how the same jobs finish at minute 55, 15 or 6 for the smallest tenant, depending on the scheduling rule. And you see a bill split two ways.</p>',
    'roles': ['Data Architect', 'Platform Architect', 'Head of Data Platform', 'Security Architect'],
    'outcomes': ['An isolation model chosen for stated reasons.', 'Scheduling rules that protect small tenants.', 'A chargeback model people can predict.'],
    'concepts': {
        'simple': ul(
            '<strong>Centralised platform</strong>: one platform run by one team for the whole organisation.',
            '<strong>Decentralised platforms</strong>: each business unit runs its own.',
            '<strong>Multi-tenant platform</strong>: one platform, shared by several tenants that must be kept apart.',
            '<strong>Tenant</strong>: a group with its own data, users and budget, such as a business unit, a customer or a team.',
            '<strong>Noisy neighbour</strong>: a tenant whose heavy use slows the others down.'),
        'intermediate': '''
<p><strong>Three isolation models.</strong> In the pooled model all tenants share tables, told apart by a tenant column. It is cheap and a schema change runs once, but one missing filter shows everyone's data. A schema per tenant separates names and permissions more clearly. A database or account per tenant gives the strongest separation, and 300 tenants mean 300 migrations for every change.</p>
<p><strong>Never rely on people adding filters.</strong> In the lab an analyst in Ireland reads the shared table directly and gets 9 rows from 3 business units. Through a gateway that only lets each tenant name its own views, the same analyst gets 3 rows, and both the raw table and the UK view are refused. Real platforms do this with grants, row filters or row-level security, so that the rule holds for every tool.</p>
<p><strong>Central or decentral is not all or nothing.</strong> Most organisations centralise what must be the same or is expensive to repeat (identity, security, storage, catalogue, the platform itself) and decentralise what depends on local knowledge (pipelines, models, reports). Multi-tenancy is how one platform serves many owners.</p>''',
        'advanced': '''
<p><strong>Scheduling decides who waits.</strong> UK submits ten jobs of 10 minutes at minute 0; Ireland one job of 5 minutes at minute 1; there are 2 slots. First come, first served finishes Ireland at minute 55, after all UK work. A fair-share rule, which gives the next free slot to the tenant with the fewest running jobs, finishes Ireland at 15 and UK at 55 instead of 50. A cap of one slot per tenant finishes Ireland at 6, but UK now needs until minute 100, because the second slot stays empty while UK waits. Caps protect; they also waste capacity.</p>
<p><strong>Fair share with a floor and a ceiling.</strong> Production schedulers combine these: each tenant gets a guaranteed share, may borrow idle capacity, and gives it back when others need it. Spark\'s fair scheduler pools and YARN queues work this way. The guaranteed shares are a business decision written down as configuration.</p>
<p><strong>Cost needs a rule people can predict.</strong> A cost of 12,000 a month split purely by usage gives UK 9,000, Ireland 750 and the Netherlands 2,250. Splitting 30% equally, for the shared base that exists whoever uses it, gives 7,500, 1,725 and 2,775. Neither is "right". Pure usage can make small tenants look free and the platform look like a cost of the largest tenant. A base share pays for what everyone relies on. Agree the rule once, publish it, and keep it stable for a year.</p>''',
        'architect': '''
<p><strong>Choose isolation by risk and count.</strong> Few tenants with strong legal separation, such as different companies or regulators: separate databases or accounts. Many tenants with similar data and moderate risk: shared tables with enforced row filters, and tests that try to read across tenants. Schema per tenant sits between them. The blast radius changes too: one broken migration in a shared table hits all 300 tenants; in separate databases, one.</p>
<p><strong>Decentralise only with a reason.</strong> Separate platforms make sense when units have different regulators, very different needs, or are likely to be sold. Otherwise they multiply security work, upgrades, skills and cost, and make sharing harder. Ask what a business unit would do differently with its own platform; often the answer is "decide faster", which a well-run shared platform with self-service can also provide.</p>
<p><strong>Treat the platform as a product.</strong> Tenants are its customers. Publish what is offered, the guaranteed capacity, the isolation model, the cost rule and the support hours. Measure waiting time per tenant, not only total use, because the noisy-neighbour problem is invisible in averages.</p>
<p><strong>Test isolation like a feature.</strong> Each release, run queries as each tenant that try to read others' data and expect them to be refused. A leak found by a test costs a release; one found by a customer costs trust.</p>''',
    },
    'diagrams': [
        {'id': 'models', 'title': 'Three isolation models',
         'caption': 'The further right, the stronger the separation, and the more copies to change and run.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Pooled, schema per tenant and database per tenant</title>
<desc id="mt-d">Pooled: one table with a tenant column, one migration, a missing filter shows everyone. Schema per tenant: separate names and grants, one migration per tenant. Database per tenant: strongest separation, one migration and one set of operations per tenant.</desc>
<rect class="dg-warn" x="10" y="20" width="195" height="160" rx="4"/><rect class="dg-box" x="222" y="20" width="195" height="160" rx="4"/><rect class="dg-acc" x="434" y="20" width="196" height="160" rx="4"/>
<g class="dg-txt"><text x="22" y="46">pooled</text><text x="234" y="46">schema per tenant</text><text x="446" y="46">database per tenant</text></g>
<g class="dg-mut"><text x="22" y="76">one table, tenant column</text><text x="22" y="100">1 migration</text><text x="22" y="124">filter must never be missed</text><text x="22" y="148">cheapest</text><text x="234" y="76">names and grants apart</text><text x="234" y="100">1 migration per tenant</text><text x="234" y="124">shared compute</text><text x="234" y="148">middle ground</text><text x="446" y="76">strongest separation</text><text x="446" y="100">1 migration per tenant</text><text x="446" y="124">operations per tenant</text><text x="446" y="148">costliest</text></g></svg>'''},
        {'id': 'scheduling', 'title': 'When the smallest tenant finishes',
         'caption': 'From the lab: ten UK jobs and one Irish job on 2 slots, under three rules.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="sc-t sc-d" class="dg">
<title id="sc-t">Finish times under three scheduling rules</title>
<desc id="sc-d">First come, first served: Ireland finishes at minute 55, UK at 50. Fair share: Ireland at 15, UK at 55. At most one slot each: Ireland at 6, UK at 100.</desc>
<g class="dg-txt"><text x="10" y="40">first come, first served</text><text x="10" y="100">fair share</text><text x="10" y="160">at most 1 slot each</text></g>
<rect class="dg-warn" x="200" y="22" width="220" height="14"/><rect class="dg-box" x="200" y="40" width="200" height="14"/><rect class="dg-acc" x="200" y="82" width="60" height="14"/><rect class="dg-box" x="200" y="100" width="220" height="14"/><rect class="dg-acc" x="200" y="142" width="24" height="14"/><rect class="dg-warn" x="200" y="160" width="400" height="14"/>
<g class="dg-mut"><text x="428" y="34">Ireland 55</text><text x="408" y="52">UK 50</text><text x="268" y="94">Ireland 15</text><text x="428" y="112">UK 55</text><text x="232" y="154">Ireland 6</text><text x="520" y="152">UK 100</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Keep tenants apart in a shared store, compare three scheduling rules, and split a bill two ways.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>tenancy.py</code>. How does the gateway decide which names a tenant may use?',
            '<strong>Run</strong> <code>python tenant_lab.py</code>. What does part 1 show that a policy document cannot?',
            '<strong>Part 2</strong>: explain why the cap of one slot makes UK finish at minute 100.',
            '<strong>Write a better rule</strong>: a cap that applies only while another tenant is waiting. Where do Ireland and UK finish now?',
            '<strong>Part 3</strong>: which split would you defend to the Irish finance director, and which to the UK one?',
            '<strong>Part 4</strong>: for 3 tenants and for 300, which model would you choose, and why?',
        ],
        'code': [
            tested('tenancy.py: shared store, gateway, scheduler and chargeback', 'multitenant/tenancy.py'),
            tested('tenant_lab.py', 'multitenant/tenant_lab.py', 'multitenant/tenant_lab'),
            tested('test_tenant.py', 'multitenant/test_tenant.py'),
        ],
        'verify': ul('9 rows from the raw table, 3 through the gateway, two queries refused.', 'Ireland finishes at 55, 15 and 6; UK at 50, 55 and 100.', 'Chargeback adds up to 12,000 in both splits.', 'Shared table: 1 migration, 300 units at risk; per unit: 300 migrations, 1 at risk.'),
        'extend': ul('Add a guaranteed share per tenant, with borrowing of idle slots, and compare it with the three rules.', 'Log every refused query with tenant and time, and report attempts per tenant.'),
    },
    'scenarios': [
        {'id': 'sc-leak', 'title': 'The filter that was forgotten once', 'industry': 'Financial services', 'kind': 'Isolation', 'context': 'Several client companies shared one reporting platform.', 'architecture': 'Pooled tables with a client column; reports added the filter.', 'volume': 'Illustrative.',
         'problem': 'A client saw another client\'s totals in a new report.', 'symptoms': ul('A report built by a new developer lacked the filter.'), 'impact': 'A reportable data incident.',
         'investigation': ol('Checked how isolation was enforced: by convention in each report.'), 'root_cause': 'Isolation depended on every query being written correctly.', 'mitigation': 'Removed the report and informed both clients.',
         'solution': 'Row-level security on every pooled table, bound to the client of the logged-in user, and an automated test that tries to read across clients each release.',
         'steps': ol('Enforce in the platform, not in queries.', 'Bind to the user identity.', 'Test cross-tenant reads each release.', 'Log refusals.'), 'code': snippet('Row-level security in PostgreSQL', '''ALTER TABLE sales ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_only ON sales
  USING (tenant = current_setting('app.tenant'));'''),
         'alternatives': ul('A schema or database per client.'), 'tradeoffs': 'Policies must be tested for performance.', 'validation': 'A query without filter returns only the own tenant.', 'monitoring': 'Refused cross-tenant queries.',
         'interview': '"Isolation by convention lasts until the next new developer."'},
        {'id': 'sc-month-end', 'title': 'Month end for one, waiting for all', 'industry': 'Retail', 'kind': 'Noisy neighbour', 'context': 'Three business units shared one compute cluster.', 'architecture': 'One queue, first come, first served.', 'volume': 'Illustrative.',
         'problem': 'Small units\' reports were an hour late at UK month end.', 'symptoms': ul('Cluster use was high but not full on average.', 'Irish jobs waited behind dozens of UK jobs.'), 'impact': 'Irish management made decisions without numbers.',
         'investigation': ol('Measured waiting time per tenant, not total use.'), 'root_cause': 'A single queue let the largest tenant take all slots.', 'mitigation': 'Moved Irish jobs earlier.',
         'solution': 'Fair-share pools with a guaranteed share per unit and borrowing of idle capacity.',
         'steps': ol('Measure waiting time per tenant.', 'Agree guaranteed shares.', 'Configure pools.', 'Review shares each quarter.'), 'code': tested('Three scheduling rules', 'multitenant/tenancy.py'),
         'alternatives': ul('Separate clusters for the largest tenant.'), 'tradeoffs': 'The largest tenant finishes a little later.', 'validation': 'Replay month end: small tenants wait minutes, not an hour.', 'monitoring': 'Waiting time per tenant.',
         'interview': '"Averages hid the neighbour; waiting time per tenant showed it."'},
        {'id': 'sc-chargeback', 'title': 'The bill nobody accepted', 'industry': 'Manufacturing', 'kind': 'Cost', 'context': 'A central platform charged business units by query time.', 'architecture': 'Monthly chargeback from usage logs.', 'volume': 'Illustrative.',
         'problem': 'The largest unit threatened to build its own platform.', 'symptoms': ul('It paid 80% of costs, including the shared security and catalogue.', 'Small units paid almost nothing.'), 'impact': 'A decentralisation plan with higher total cost.',
         'investigation': ol('Separated fixed shared costs from usage costs.'), 'root_cause': 'All cost was charged by usage, including costs that did not depend on it.', 'mitigation': 'Froze charges for a quarter.',
         'solution': 'A published rule: a base share for shared services split equally, the rest by usage, fixed for a year and reviewed with all units.',
         'steps': ol('Separate fixed and variable costs.', 'Agree a base share.', 'Publish and fix the rule.', 'Show each unit its usage weekly.'), 'code': tested('Chargeback with a base share', 'multitenant/tenancy.py'),
         'alternatives': ul('Showback only: report costs, do not charge.'), 'tradeoffs': 'Small units pay more than before.', 'validation': 'Units can predict next month\'s bill.', 'monitoring': 'Cost per unit and month.',
         'interview': '"The rule mattered more than the numbers."'},
    ],
    'questions': [
        Q(1, 'E', 'tenant', 'Conceptual', 'What is a multi-tenant data platform?', 'One platform, many owners.', 'One platform shared by several tenants, such as business units or clients, whose data, users, capacity and costs must be kept apart.', 'Sharing saves cost; isolation keeps trust.', 'None needed.', 'Calling any shared cluster multi-tenant without isolation.', 'Shared platform, separated tenants.'),
        Q(2, 'E', 'isolation', 'Multiple choice', 'Which isolation model gives the strongest separation?', 'Most copies.', 'A database or account per tenant.', 'Nothing is shared but the provider.', 'None needed.', 'Assuming views alone are equally strong.', 'Separate everything, run everything separately.', '#concepts',
          options=['One shared table with a tenant column', 'A schema per tenant', 'A database or account per tenant', 'A view per tenant'], answer=2),
        Q(3, 'E', 'noisy', 'Conceptual', 'What is a noisy neighbour?', 'Shared capacity.', 'A tenant whose heavy use of shared capacity makes others wait or run slowly.', 'Shared resources need rules.', 'None needed.', 'Looking only at average use.', 'One tenant\'s peak is everyone\'s delay.'),
        Q(4, 'E', 'central', 'Conceptual', 'Name three things that are usually better centralised in a data platform.', 'Same or expensive.', 'Identity and access control, security and audit, storage and compute platform, catalogue and lineage, shared reference data.', 'They must be the same or are costly to repeat.', 'None needed.', 'Centralising pipelines that need local knowledge.', 'Centralise the common, distribute the specific.'),
        Q(5, 'I', 'enforce', 'Scenario', 'A pooled table has a tenant column. Reports add the filter. Why is this not enough, and what do you do?', 'Who writes the next query?', 'One forgotten filter shows all tenants\' data. Enforce isolation in the platform with row filters or row-level security tied to the user, give tenants only their own views, and test cross-tenant reads every release.', 'Isolation must not depend on every query.', 'Separate schemas or databases.', 'Relying on code review.', 'Enforce, do not trust.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'job_run(tenant, submitted_at, started_at). Write a query that gives each tenant\'s average and maximum wait in minutes.', 'Difference of times.', "SELECT tenant,\n       round(avg((julianday(started_at) - julianday(submitted_at)) * 1440), 1) AS avg_wait,\n       round(max((julianday(started_at) - julianday(submitted_at)) * 1440), 1) AS max_wait\nFROM job_run\nGROUP BY tenant\nORDER BY max_wait DESC;", 'Waiting per tenant shows noisy neighbours.', 'Percentiles instead of the maximum.', 'Looking only at total cluster use.', 'Measure waiting, per tenant.', '#scenarios',
          output="With one Irish job submitted 10:01 and started 10:50: ('ie', 49.0, 49.0)."),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that splits a monthly total into a shared part divided equally and the rest by usage hours.', 'Two parts.', "def chargeback(total, shared_share, usage):\n    shared = total * shared_share / len(usage)\n    used = total * (1 - shared_share)\n    hours = sum(usage.values())\n    return {t: round(shared + used * h / hours) for t, h in usage.items()}", 'The base share pays for what everyone uses.', 'Charge fixed costs by headcount.', 'Charging everything by usage.', 'Base plus usage.', '#lab',
          output="chargeback(12000, 0.3, {'uk': 600, 'ie': 50, 'nl': 150}) returns {'uk': 7500, 'ie': 1725, 'nl': 2775}."),
        Q(8, 'I', 'cap', 'Scenario', 'A cap of one slot per tenant made the small tenant fast but the large one twice as slow. Why, and what is better?', 'Idle slots.', 'The cap left a slot empty while the large tenant had work waiting. Better: a guaranteed share for each tenant, with borrowing of idle capacity that is given back when others need it.', 'Caps protect but waste capacity.', 'Priorities by job type.', 'Hard caps for everyone.', 'Guarantee, then lend.', '#lab'),
        Q(9, 'A', 'choose-model', 'Architecture design', 'You host analytics for 300 small client companies. Which isolation model do you choose?', 'Count and risk.', 'Usually pooled tables with enforced row-level security, because 300 migrations and 300 sets of operations are costly. Add tests that try to read across tenants, per-tenant encryption keys if required, and a separate database for any client that contractually needs it.', 'Count pushes towards pooling; risk towards separation.', 'Schema per tenant.', 'One database per client for 300 small clients without a reason.', 'Pool with enforcement, separate the exceptions.', '#concepts'),
        Q(10, 'A', 'decentralise', 'Scenario', 'A business unit wants its own platform. What do you ask?', 'What would change?', 'What would it do differently: different regulator, very different needs, a planned sale, or only faster decisions? Compare the full cost: security, upgrades, skills, sharing. If the reason is speed, fix self-service and capacity on the shared platform first.', 'Most reasons can be met without a new platform.', 'A dedicated workspace on the shared platform.', 'Saying yes or no without asking why.', 'Find the real reason.', '#concepts'),
        Q(11, 'A', 'blast', 'Scenario', 'A schema migration failed on a pooled table. What does that mean for the platform design?', 'Who is hit?', 'All tenants are affected at once. Test migrations on a copy, roll out in a way that can be undone, and consider separating the most critical tenants. Separate databases limit the blast radius but multiply migrations.', 'Pooling concentrates both savings and risk.', 'Canary tenants first.', 'Running migrations at night without a rollback.', 'Shared table, shared outage.', '#lab'),
        Q(12, 'A', 'product', 'Architecture design', 'What should a platform team publish to its tenants?', 'A product page.', 'What is offered, guaranteed capacity and how borrowing works, the isolation model, support hours, the cost rule, planned changes and a status page. Tenants should be able to plan without asking.', 'Tenants are customers.', 'A service catalogue.', 'Changing rules without notice.', 'Publish what tenants can rely on.', '#concepts'),
        Q(13, 'X', 'regulation', 'Architecture design', 'One tenant is regulated by a different authority and must keep data in another country. How does that change the design?', 'Exceptions.', 'Give that tenant separate storage and possibly compute in the required region, keep the shared control plane (identity, catalogue, policies) if allowed, and document the exception. Do not let one tenant\'s rule decide the design for all.', 'Exceptions can be isolated.', 'A separate platform only for that tenant.', 'Moving all tenants to the strictest model.', 'Separate the exception, share the rest.', '#concepts'),
        Q(14, 'X', 'measure', 'Open-ended', 'How would you show that a shared platform serves small tenants fairly?', 'Per tenant.', 'Report waiting time, failure rate and cost per tenant, not only totals. Agree targets for each, such as maximum wait at month end, and review them with tenants every quarter.', 'Averages hide small tenants.', 'Tenant surveys.', 'Reporting only total usage.', 'Measure what each tenant experiences.', '#concepts'),
        Q(15, 'X', 'org', 'Open-ended', 'Head office wants one platform, business units want their own. How do you reach a decision?', 'Criteria, not preferences.', 'Agree criteria first: legal separation, distinct needs, cost, speed of change, sharing between units. Score both options against them with real figures. Often the answer is one platform with strong tenancy and self-service, plus documented exceptions. Write the decision with reasons, and a date to review it.', 'A decision based on criteria survives changes of people.', 'A pilot with one unit on each model.', 'Deciding by seniority.', 'Agree criteria, then decide.', '#concepts'),
    ],
    'mistakes': [
        M('Isolation by convention', 'Reports have always added the filter.', 'A leak from one query.', 'Enforce in the platform.', 'None.'),
        M('One queue for all', 'It is the default.', 'Small tenants wait for large ones.', 'Fair share with guarantees.', 'One tenant only.'),
        M('Charging everything by usage', 'It seems fair.', 'Disputes and plans to leave.', 'A base share plus usage.', 'Showback without charging.'),
        M('A platform per unit by default', 'Units want control.', 'Many copies of the same work.', 'Ask for the real reason.', 'Legal or sale-related separation.')],
    'decision': {'intro': 'Which model for which situation?', 'rows': [
        ('Few tenants, legal separation', 'Database or account per tenant', 'Strongest isolation.'),
        ('Many similar tenants', 'Pooled with row-level security', 'One change, enforced filter.'),
        ('Many tenants, some sensitive', 'Pooled, plus separate for exceptions', 'Cost and risk balanced.'),
        ('Shared compute with peaks', 'Fair-share pools with guarantees', 'Protects small tenants.'),
        ('Unit wants own platform', 'Shared platform with self-service first', 'Unless there is a real reason.')]},
    'assessment': {
        'quiz': [
            Z('Leak', 'How many rows did the Irish analyst get from the raw table?', ['9, from 3 business units', '3', '0', '1'], 'No filter, all tenants.'),
            Z('Gateway', 'What did the gateway refuse?', ['The raw table and the UK view', 'The Irish view', 'Nothing', 'All joins'], 'Only the own view is allowed.'),
            Z('FIFO', 'When did Ireland finish under first come, first served?', ['Minute 55', 'Minute 15', 'Minute 6', 'Minute 100'], 'After all UK jobs.'),
            Z('Cap', 'Why did UK finish at minute 100 with the cap?', ['A slot stayed empty while UK waited', 'Ireland used both slots', 'Jobs failed', 'The cluster was smaller'], 'Caps waste idle capacity.'),
            Z('Cost', 'What did Ireland pay with a 30% base share?', ['1,725', '750', '4,000', '0'], '1,200 base plus 525 by usage.'),
            Z('Blast', 'How many units are hit by a failed migration on one shared table for 300 units?', ['300', '1', '3', '0'], 'Shared table, shared outage.')],
        'assignment': '<p>Design a shared platform for three to five tenants you know. Choose an isolation model and enforce it in code or with database permissions, with a test that tries to read across tenants. Simulate a peak with your own job mix and compare at least two scheduling rules by waiting time per tenant. Propose a chargeback rule and show it for one month. Add half a page on what you would keep central and what you would leave to the tenants.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: enforced isolation with test 3, scheduling comparison 3, chargeback 2, central and local split 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Centralise the common, distribute the specific.', 'Enforce isolation; never trust filters.', 'Measure waiting per tenant.', 'Guarantee, then lend idle capacity.', 'Base share plus usage, fixed for a year.'],
        'terms': [('Tenant', 'A group with its own data, users and budget.'), ('Pooled model', 'Shared tables with a tenant column.'), ('Row-level security', 'Rows filtered by the platform for each user.'), ('Noisy neighbour', 'One tenant slowing others.'), ('Chargeback', 'Charging tenants for platform cost.')],
        'configs': [('Isolation', 'pooled with row filters, or separate', 'By risk and count'), ('Scheduling', 'fair-share pools, guaranteed shares', 'With borrowing'), ('Cost rule', 'base share plus usage', 'Published, fixed for a year')],
        'practices': ['Test cross-tenant reads each release.', 'Publish what tenants can rely on.', 'Write down exceptions and their reasons.'],
        'talking': ['Isolation by convention lasts until the next new developer.', 'Averages hid the neighbour.', 'The rule mattered more than the numbers.']},
    'references': [
        {'title': 'PostgreSQL: row security policies', 'url': 'https://www.postgresql.org/docs/current/ddl-rowsecurity.html', 'version': 'current', 'note': 'Isolation enforced by the database for every query.'},
        {'title': 'Spark job scheduling: fair scheduler pools', 'url': 'https://spark.apache.org/docs/latest/job-scheduling.html', 'version': 'current', 'note': 'Sharing one Spark application between users with pools and weights.'},
        {'title': 'Architect multitenant solutions on Azure', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/overview', 'version': 'current', 'note': 'Isolation models, noisy neighbours and cost allocation.'}],
}
