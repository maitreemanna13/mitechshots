"""A fictional company handbook (Acme Analytics, invented for this site) used by the Vector Search and RAG guide.

Documents mix HR policy, IT and security, customer billing and data-platform runbooks, with deliberate traps for retrieval:
look-alike policies for different regions, an old version of a policy superseded by a new one, error codes that only keyword search
matches exactly, and questions the handbook cannot answer. Each query lists the document that answers it and a short phrase that the
answering passage must contain, so relevance can be judged for any chunking strategy.
"""

DOCS = [
 dict(id='hr-leave-uk', title='Parental leave (United Kingdom)', region='UK', updated='2026-03-01', text='''
## Eligibility
Employees on a UK contract are eligible for enhanced parental leave from their first day of employment. Agency workers and contractors are covered by statutory schemes only.

## Pay
Acme pays 20 weeks of parental leave at full salary, followed by 6 weeks at half salary. The remaining leave up to 52 weeks is unpaid.

## How to apply
Tell your manager and submit form HR-17 at least 8 weeks before the leave starts. Leave can start up to 11 weeks before the expected due date.
'''),
 dict(id='hr-leave-in', title='Parental leave (India)', region='IN', updated='2026-03-01', text='''
## Eligibility
Employees on an India contract who have worked for Acme for at least 80 days in the previous 12 months are eligible.

## Pay
Birth parents receive 26 weeks of leave at full salary. Other parents, including adoptive parents, receive 12 weeks at full salary.

## How to apply
Submit form HR-17 through the people portal at least 6 weeks before the leave starts, with the medical certificate or adoption order attached.
'''),
 dict(id='hr-expenses-2024', title='Travel and expenses policy (2024, superseded)', region='ALL', updated='2024-01-10', text='''
## Status
This version was replaced on 1 April 2026. It is kept for audit purposes only.

## Hotels
Hotel stays are reimbursed up to 150 USD per night in any city.

## Meals
Meals are reimbursed up to 50 USD per day while travelling.
'''),
 dict(id='hr-expenses-2026', title='Travel and expenses policy (2026)', region='ALL', updated='2026-04-01', text='''
## Hotels
Hotel stays are reimbursed up to 220 USD per night in tier-1 cities (London, New York, San Francisco, Singapore, Tokyo) and up to 160 USD per night elsewhere.

## Meals
Meals are reimbursed up to 75 USD per day while travelling. Alcohol is never reimbursed.

## Claims
Submit receipts in the expenses tool within 30 days of the trip. Claims older than 90 days are rejected automatically.
'''),
 dict(id='hr-remote', title='Remote and hybrid working', region='ALL', updated='2025-09-15', text='''
## Office days
Teams agree their own office days, with a minimum of two days per week in the office for employees within 50 km of an Acme office.

## Working abroad
You may work from another country for up to 20 working days per calendar year. Longer stays need approval from People Operations and Legal because of tax and visa rules.

## Equipment
Acme provides a laptop, a monitor and a 300 USD home-office allowance once per year.
'''),
 dict(id='hr-holiday', title='Annual holiday', region='ALL', updated='2025-11-01', text='''
## Allowance
Full-time employees receive 25 days of paid holiday per year plus public holidays. Part-time allowances are pro rata.

## Carry-over
Up to 5 unused days can be carried into the next year and must be used by 31 March.

## Booking
Book holiday in the people portal. Requests of more than 10 consecutive working days need approval at least 4 weeks in advance.
'''),
 dict(id='it-laptop', title='Laptops and travel with equipment', region='ALL', updated='2026-02-01', text='''
## Standard equipment
Engineers receive a 16 GB or 32 GB laptop depending on role. Laptops are replaced every three years.

## Travelling with a laptop
Laptops may be taken abroad for business trips. Before travelling to a country on the restricted list, request a loaner laptop from IT at least 10 days in advance; your own laptop must not be taken to those countries.

## Lost or stolen equipment
Report lost or stolen equipment to security@acme.example within 24 hours so the device can be wiped remotely.
'''),
 dict(id='it-password', title='Passwords and multi-factor authentication', region='ALL', updated='2025-06-20', text='''
## Passwords
Passwords must be at least 14 characters. Acme does not force periodic password changes; change your password only if you suspect it was exposed.

## Multi-factor authentication
Multi-factor authentication is mandatory for all systems. Hardware security keys are required for administrators; other employees may use an authenticator app.

## Locked accounts
After 10 failed attempts an account is locked for 30 minutes. The IT service desk can unlock it sooner after verifying your identity by video call.
'''),
 dict(id='it-access', title='Requesting access to systems', region='ALL', updated='2026-01-12', text='''
## Requests
Request access through the access portal. Each request names the system, the role and a business reason, and is approved by the system owner.

## Production data
Access to production customer data requires a completed data-protection training course and expires automatically after 90 days.

## Leavers
Managers must raise a leaver request on or before the last working day; all access is revoked within 4 hours of the leaver request being approved.
'''),
 dict(id='sec-incident', title='Reporting a security incident', region='ALL', updated='2025-12-03', text='''
## What to report
Report suspected phishing, malware, lost devices, leaked credentials and any unexpected access to customer data.

## How to report
Post in the #security-incident channel or email security@acme.example. For suspected data breaches, also page the on-call security engineer.

## Timelines
Security assesses every report within 1 hour during business hours. Confirmed personal-data breaches are reported to regulators within 72 hours where the law requires it.
'''),
 dict(id='sec-data-class', title='Data classification', region='ALL', updated='2025-08-08', text='''
## Levels
Data is classified as Public, Internal, Confidential or Restricted. Customer personal data is always Restricted.

## Handling Restricted data
Restricted data must stay in approved systems, must be encrypted at rest and in transit, and must never be pasted into external AI tools.

## Retention
Customer data is deleted 30 days after a customer closes their account, unless a legal hold applies.
'''),
 dict(id='bill-plans', title='Customer plans and pricing', region='ALL', updated='2026-05-01', text='''
## Plans
Acme sells three plans: Starter, Team and Enterprise. Starter includes 3 seats; Team includes 10 seats; Enterprise seats are negotiated.

## Overage
Data processed beyond the plan allowance is billed at 0.04 USD per GB on Team and 0.03 USD per GB on Enterprise. Starter workspaces are paused instead of billed.

## Annual billing
Customers who pay annually receive a 15 percent discount compared with monthly billing.
'''),
 dict(id='bill-refunds', title='Refunds and cancellations', region='ALL', updated='2026-05-01', text='''
## Trial and cancellations
Customers can cancel during the 14-day trial at no cost. Monthly plans can be cancelled at any time and stop at the end of the billing period.

## Refunds
Annual plans cancelled within 30 days of purchase receive a full refund. After 30 days, annual plans are not refunded but remain active until the end of the term.

## Duplicate charges
Duplicate charges are refunded automatically within 5 business days once the payments team confirms them.
'''),
 dict(id='bill-invoices', title='Invoices and tax', region='ALL', updated='2026-02-15', text='''
## Invoices
Invoices are issued on the first day of each billing period and are payable within 30 days.

## Tax details
Customers can add a VAT or GST number in workspace settings; invoices issued afterwards show it. Corrected invoices for past periods can be requested from billing@acme.example.

## Failed payments
If a card payment fails, Acme retries it after 3, 5 and 7 days. Workspaces are suspended 21 days after the first failed payment.
'''),
 dict(id='dp-dpl4012', title='Runbook: DPL-4012 schema drift', region='ALL', updated='2026-04-20', text='''
## Symptom
The ingestion job fails with error DPL-4012: "column count mismatch between source and target".

## Cause
A column was added, removed or renamed in the source table, and the target table has a fixed schema.

## Fix
Compare the source and target schemas with the schema-diff tool. For added columns, enable schema evolution on the connector and re-run the job. Renamed or removed columns need a migration reviewed by the data owner.
'''),
 dict(id='dp-dpl5003', title='Runbook: DPL-5003 connector timeout', region='ALL', updated='2026-04-20', text='''
## Symptom
Syncs fail with error DPL-5003: "connection timed out after 300 seconds".

## Cause
The source database is overloaded, a firewall blocks Acme's egress IP addresses, or a long-running query holds a lock.

## Fix
Check that Acme's egress IP addresses are allow-listed, then reduce the batch size to 50,000 rows and retry. If the source is overloaded, schedule the sync outside peak hours.
'''),
 dict(id='dp-dpl4015', title='Runbook: DPL-4015 duplicate primary keys', region='ALL', updated='2026-04-20', text='''
## Symptom
Incremental loads fail with error DPL-4015: "duplicate key value violates unique constraint".

## Cause
The source emitted the same row twice, usually because the incremental cursor column is not strictly increasing.

## Fix
Switch the load to merge (upsert) mode on the primary key, or choose a cursor column that only increases, such as an ingestion timestamp.
'''),
 dict(id='dp-freshness', title='Data freshness targets', region='ALL', updated='2026-03-10', text='''
## Targets
Dashboards built on the Gold layer are refreshed every hour. Finance tables are refreshed daily by 06:00 UTC.

## Monitoring
A freshness check alerts the owning team when a table is more than twice its target interval behind.

## Escalation
If finance tables are not ready by 07:00 UTC, the data on-call engineer pages the finance data owner.
'''),
 dict(id='dp-oncall', title='Data platform on-call', region='ALL', updated='2026-01-05', text='''
## Rota
The data platform on-call rota changes every Monday at 10:00 local time. Each engineer is on call for one week at a time.

## Response times
Severity 1 incidents must be acknowledged within 15 minutes and severity 2 within 1 hour.

## Handover
The outgoing engineer writes a handover note listing open incidents and risky changes planned for the week.
'''),
 dict(id='dp-backfill', title='Running a backfill', region='ALL', updated='2026-02-22', text='''
## Before you start
Backfills of more than 30 days of data need approval in the #data-changes channel because they compete with scheduled jobs for warehouse capacity.

## Running it
Run backfills in daily partitions from the oldest date forward, with at most 4 partitions in parallel.

## Afterwards
Run the row-count reconciliation check for every partition and post the results in the change request.
'''),
 dict(id='dp-retention', title='Warehouse table retention', region='ALL', updated='2025-10-30', text='''
## Raw layer
Raw ingested files are kept for 90 days and then deleted.

## Silver and Gold layers
Cleaned and aggregated tables are kept for 7 years for audit purposes.

## Time travel
Table snapshots for time travel are kept for 7 days, so accidental deletes can be undone within a week.
'''),
 dict(id='eng-deploy', title='Deploying services', region='ALL', updated='2026-03-18', text='''
## Change freeze
There are no production deployments on Fridays after 15:00 local time or during the end-of-year freeze from 20 December to 2 January.

## Pipeline
Every change needs one approving code review and a green build. Deployments roll out to 5 percent of traffic first and proceed automatically if error rates stay normal for 30 minutes.

## Rollback
Any engineer may roll back a deployment without approval if it causes an incident.
'''),
 dict(id='eng-ai-tools', title='Using AI coding assistants', region='ALL', updated='2026-06-01', text='''
## Approved tools
Only AI assistants listed on the approved-tools page may be used with Acme source code. Approved tools are configured not to retain or train on our data.

## What not to share
Never paste Restricted data, customer personal data, secrets or credentials into any AI tool, approved or not.

## Review
AI-generated code is reviewed like any other code; the author remains responsible for it.
'''),
 dict(id='office-london', title='London office guide', region='UK', updated='2025-07-07', text='''
## Getting in
The London office is open from 07:00 to 21:00 on weekdays. Visitors must be registered by their host a day in advance.

## Desks
Desks are booked in the workplace app; unbooked desks can be used after 10:00.

## Facilities
The office has showers, bike storage for 40 bikes and a quiet room on the third floor.
'''),
]

# question, id of the answering document, a phrase the answering passage contains (None: the handbook cannot answer)
QUERIES = [
 ('How many weeks of fully paid parental leave do UK employees get?', 'hr-leave-uk', '20 weeks'),
 ('Which form do I submit to request parental leave?', 'hr-leave-uk', 'HR-17'),
 ('How long is paid leave for adoptive parents in India?', 'hr-leave-in', '12 weeks'),
 ('What is the hotel limit per night in London?', 'hr-expenses-2026', '220 USD'),
 ('How much can I claim for food per day on a business trip?', 'hr-expenses-2026', '75 USD'),
 ('Can I get reimbursed for wine at a client dinner?', 'hr-expenses-2026', 'Alcohol is never reimbursed'),
 ('How long do I have to submit receipts after travelling?', 'hr-expenses-2026', 'within 30 days'),
 ('Can I work from Spain for a month?', 'hr-remote', '20 working days'),
 ('How many days a week must I be in the office?', 'hr-remote', 'two days per week'),
 ('How many unused holiday days roll over to next year?', 'hr-holiday', '5 unused days'),
 ('Can I take my work computer on a trip abroad?', 'it-laptop', 'taken abroad'),
 ('I lost my laptop at the airport, what do I do?', 'it-laptop', 'within 24 hours'),
 ('How long must my password be?', 'it-password', '14 characters'),
 ('My account got locked after typing the wrong password, when can I try again?', 'it-password', '30 minutes'),
 ('How quickly is access removed when someone leaves the company?', 'it-access', 'within 4 hours'),
 ('How long does access to production customer data last?', 'it-access', '90 days'),
 ('I clicked a suspicious link in an email, who should I tell?', 'sec-incident', '#security-incident'),
 ('Can I paste customer emails into ChatGPT to summarise them?', 'sec-data-class', 'never be pasted into external AI tools'),
 ('What discount do customers get for paying yearly?', 'bill-plans', '15 percent'),
 ('How much is overage per GB on the Team plan?', 'bill-plans', '0.04 USD'),
 ('A customer was charged twice, when will they get the money back?', 'bill-refunds', '5 business days'),
 ('Can an annual plan be refunded after two months?', 'bill-refunds', 'not refunded'),
 ('When is a workspace suspended after a failed card payment?', 'bill-invoices', '21 days'),
 ('What does DPL-4012 mean?', 'dp-dpl4012', 'column count mismatch'),
 ('How do I fix error DPL-5003?', 'dp-dpl5003', '50,000 rows'),
 ('The incremental load says duplicate key value violates unique constraint', 'dp-dpl4015', 'merge (upsert) mode'),
 ('By what time should finance tables be refreshed?', 'dp-freshness', '06:00 UTC'),
 ('How fast must a sev 1 page be acknowledged?', 'dp-oncall', '15 minutes'),
 ('Do I need approval to reload three months of history?', 'dp-backfill', 'more than 30 days'),
 ('How long are raw files kept in the lake?', 'dp-retention', '90 days'),
 ('Can I deploy to production on Friday evening?', 'eng-deploy', 'Fridays after 15:00'),
 ('Is there bike parking at the London office?', 'office-london', 'bike storage'),
 # the handbook does not answer these: a good system says so instead of guessing
 ('What is the company pension contribution?', None, None),
 ('How many parking spaces for cars does the Berlin office have?', None, None),
]
