"""Chapter: From requirements to a system design (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/reqdesign. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'requirements-to-design',
    'title': 'From Requirements to a System Design',
    'description': 'Turning vague asks into measurable requirements, deriving design decisions from them, and '
                   'tracing every requirement to a component.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Method only; no product versions.',
    'lab_minutes': 30,
    'prerequisites': ['Module 9 is helpful but not required. Basic data platform components.'],
    'objectives': [
        'Separate functional requirements from quality requirements (latency, freshness, availability, retention).',
        'Rewrite vague requirements as measurable ones with a number, a unit and an owner.',
        'Derive design decisions from requirements with stated rules.',
        'Trace each requirement to components, and each component to requirements.',
        'Record decisions so others can review and revisit them.',
    ],
    'why': '<p>Calder Mutual asked for "a real-time, scalable claims data platform". Two teams produced two designs: one streamed everything, the other ran nightly batches. Both were defensible, because the request did not say what "real-time" meant, for whom, or what it was worth.</p>'
           '<p>The lab treats requirements as data. Seven of eight Calder Mutual requirements have a number, a unit and an owner; "reports must be fast" has none and is sent back. Explicit rules turn the rest into decisions: 60-second fraud scores need a streaming path, 24-hour finance freshness allows batch, 10-year retention needs an archive tier. A traceability check then finds a requirement no component meets (cross-region recovery) and a component no requirement asked for (a graph database).</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Technical Lead'],
    'outcomes': ['A requirements checklist.', 'Decision rules you can defend.', 'A traceability habit.'],
    'concepts': {
        'simple': ul(
            '<strong>Functional requirement</strong>: what the system does (ingest claims, score fraud, publish a dashboard).',
            '<strong>Quality requirement</strong>: how well it does it (within 60 seconds, 99.9% of the time, kept 10 years).',
            '<strong>Measurable</strong>: a number, a unit and a way to check it.',
            '<strong>Owner</strong>: the person who can confirm the requirement and accept trade-offs.',
            '<strong>Traceability</strong>: links from each requirement to the parts that meet it.'),
        'intermediate': '''
<p><strong>Ask the questions that change the design.</strong> For data platforms these are: volume (per day and at peak), latency or freshness (per consumer), retention, availability, recovery (RPO and RTO), access and privacy, quality expectations, and cost limits. Ask per consumer: fraud scoring and finance reporting have very different needs, and a single platform-wide number usually means the strictest one has been applied to everything.</p>
<p><strong>Make vague words concrete.</strong> "Real-time" becomes "fraud scores visible within 60 seconds of the claim event for 99% of events". "Scalable" becomes "handles 40 GB a day now and 120 GB a day in three years without redesign". "Secure" becomes specific controls. In the lab, "reports must be fast" fails three checks: a vague word with no number, no measurable target, and no owner.</p>
<p><strong>Record assumptions alongside requirements.</strong> "Peak is three times the average" or "events average 1 KB" are assumptions, not facts. Write them down so they can be checked and so capacity numbers can be recalculated when they change.</p>''',
        'advanced': '''
<p><strong>Rules, not taste.</strong> Write the reasoning from requirement to decision as explicit rules: latency under a few minutes needs a streaming path; freshness of hours allows batch; retention of many years needs a cheaper storage tier; regional recovery with minutes of loss needs cross-region replication. The thresholds are judgements, but writing them down makes them reviewable, and a change in a requirement shows which decisions to revisit.</p>
<p><strong>Trace both ways.</strong> A requirement with no component is a gap (in the lab, R8 regional recovery). A component with no requirement is cost without a reason (the graph database). Keep the trace in a simple table next to the design; review it whenever either side changes.</p>
<p><strong>Architecture decision records.</strong> For each significant decision record the context, the options considered, the decision, and its consequences. Short records written at the time are worth far more than a long document written afterwards.</p>''',
        'architect': '''
<p><strong>A repeatable design method.</strong> (1) Collect requirements per consumer and make them measurable. (2) State assumptions. (3) Estimate capacity (next chapter). (4) Derive decisions by rule and record them. (5) Draw the design at two levels: context (systems and users) and containers (stores, processors, services). (6) Trace requirements to components. (7) Walk through failures and growth. (8) Review with owners and adjust.</p>
<p><strong>Trade-offs belong to owners.</strong> Faster fraud scores cost more; longer retention costs more; stronger recovery costs more. Present options with costs and let the owner of each requirement choose, then record the choice.</p>
<p><strong>Interview framing.</strong> In system design interviews, spend the first minutes on requirements and numbers. Asking "how fresh, for whom, at what volume, with what loss tolerance" shows more judgement than any diagram drawn without them.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'From requirements to design',
         'caption': 'The method used through this module.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="rq-t rq-d" class="dg">
<title id="rq-t">Requirements to design flow</title>
<desc id="rq-d">Five steps left to right: collect per consumer, make measurable with number, unit and owner, derive decisions by rule, trace requirements to components, review trade-offs with owners. A loop returns from review to collect.</desc>
<rect class="dg-box" x="10" y="40" width="110" height="56" rx="6"/><rect class="dg-acc" x="135" y="40" width="110" height="56" rx="6"/><rect class="dg-box" x="260" y="40" width="110" height="56" rx="6"/><rect class="dg-box" x="385" y="40" width="110" height="56" rx="6"/><rect class="dg-warn" x="510" y="40" width="120" height="56" rx="6"/>
<g class="dg-line"><line x1="120" y1="68" x2="135" y2="68"/><line x1="245" y1="68" x2="260" y2="68"/><line x1="370" y1="68" x2="385" y2="68"/><line x1="495" y1="68" x2="510" y2="68"/><polyline points="570,96 570,130 65,130 65,96" fill="none"/></g>
<g class="dg-txt"><text x="20" y="64">collect</text><text x="145" y="64">measurable</text><text x="270" y="64">decide</text><text x="395" y="64">trace</text><text x="520" y="64">review</text></g>
<g class="dg-mut"><text x="20" y="84">per consumer</text><text x="145" y="80">number, unit,</text><text x="145" y="91">owner</text><text x="270" y="84">by stated rule</text><text x="395" y="84">both directions</text><text x="520" y="84">with owners</text><text x="250" y="145">revisit when anything changes</text></g></svg>'''},
        {'id': 'trace', 'title': 'Traceability finds gaps and waste',
         'caption': 'From the lab. R7 is not yet a requirement; R8 has no component; the graph database has no requirement.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="tr-t tr-d" class="dg">
<title id="tr-t">Requirements traced to components</title>
<desc id="tr-d">Requirements R1 to R6 link to components: event log and stream processor, warehouse batch loads, archive tier, masking policies and multi-zone API. R7 and R8 link to nothing. The graph database links to no requirement.</desc>
<g class="dg-txt"><text x="10" y="18">requirements</text><text x="380" y="18">components</text></g>
<rect class="dg-box" x="10" y="26" width="200" height="22" rx="3"/><rect class="dg-box" x="10" y="52" width="200" height="22" rx="3"/><rect class="dg-box" x="10" y="78" width="200" height="22" rx="3"/><rect class="dg-box" x="10" y="104" width="200" height="22" rx="3"/><rect class="dg-box" x="10" y="130" width="200" height="22" rx="3"/><rect class="dg-box" x="10" y="156" width="200" height="22" rx="3"/><rect class="dg-warn" x="10" y="182" width="200" height="22" rx="3"/><rect class="dg-warn" x="10" y="208" width="200" height="22" rx="3"/>
<g class="dg-mut"><text x="18" y="42">R1 volume 40 GB/day</text><text x="18" y="68">R2 fraud score 60 s</text><text x="18" y="94">R3 finance 24 h</text><text x="18" y="120">R4 retention 10 years</text><text x="18" y="146">R5 masking</text><text x="18" y="172">R6 API 99.9%</text><text x="18" y="198">R7 "fast": no number</text><text x="18" y="224">R8 RPO 15 min: no component</text></g>
<rect class="dg-box" x="380" y="30" width="250" height="24" rx="3"/><rect class="dg-box" x="380" y="62" width="250" height="24" rx="3"/><rect class="dg-box" x="380" y="94" width="250" height="24" rx="3"/><rect class="dg-box" x="380" y="126" width="250" height="24" rx="3"/><rect class="dg-box" x="380" y="158" width="250" height="24" rx="3"/><rect class="dg-warn" x="380" y="190" width="250" height="24" rx="3"/>
<g class="dg-mut"><text x="388" y="47">event log + stream processor</text><text x="388" y="79">warehouse batch loads</text><text x="388" y="111">archive tier</text><text x="388" y="143">masking policies</text><text x="388" y="175">multi-zone API</text><text x="388" y="207">graph database: no requirement</text></g>
<g class="dg-line"><line x1="210" y1="37" x2="380" y2="42"/><line x1="210" y1="37" x2="380" y2="74"/><line x1="210" y1="63" x2="380" y2="42"/><line x1="210" y1="89" x2="380" y2="74"/><line x1="210" y1="115" x2="380" y2="106"/><line x1="210" y1="141" x2="380" y2="138"/><line x1="210" y1="167" x2="380" y2="170"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check requirements for measurability, derive decisions by rule, and trace requirements to components.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>requirements.py</code>. Which checks does <code>problems()</code> make?',
            '<strong>Run</strong> <code>python reqdesign_lab.py</code>. Rewrite R7 so it passes, with a number, unit and owner.',
            '<strong>Change</strong> R2 to 10 minutes. Which decision disappears? What would you build instead?',
            '<strong>Add a rule</strong>: volume over 1 TB a day needs partitioned object storage and distributed compute.',
            '<strong>Fix the trace</strong>: add a component for R8 and remove or justify the graph database.',
            '<strong>Write</strong> one architecture decision record for the streaming path (context, options, decision, consequences).',
        ],
        'code': [
            tested('requirements.py: checks, rules and trace', 'reqdesign/requirements.py'),
            tested('reqdesign_lab.py', 'reqdesign/reqdesign_lab.py', 'reqdesign/reqdesign_lab'),
            tested('test_reqdesign.py', 'reqdesign/test_reqdesign.py'),
        ],
        'verify': ul('R7 is the only requirement flagged, for three reasons.', 'Six decisions are derived, including streaming for R2 and batch for R3.', 'Trace: R7 and R8 unmet; graph database serves nothing.'),
        'extend': ul('Load requirements from a CSV kept with the design documents.', 'Generate a Markdown traceability table for the design review.'),
    },
    'scenarios': [
        {'id': 'sc-realtime', 'title': 'Everything real-time', 'industry': 'Insurance', 'kind': 'Vague requirement', 'context': 'A sponsor asked for a real-time platform.', 'architecture': 'Proposed streaming for every source.', 'volume': 'Illustrative.',
         'problem': 'Costs and complexity far above what consumers needed.', 'symptoms': ul('Most consumers read data once a day.'), 'impact': 'A delayed, expensive project.',
         'investigation': ol('Asked each consumer how fresh and why.'), 'root_cause': 'One vague word applied to all consumers.', 'mitigation': 'Paused the streaming build-out.',
         'solution': 'Streaming only for fraud scoring (60 seconds); daily batch for finance and reporting.',
         'steps': ol('Per-consumer freshness.', 'Owner for each.', 'Decision record.'), 'code': snippet('Freshness by consumer', '''consumer        freshness   owner        why
fraud scoring   60 s        fraud team   stop payment before release
finance         24 h        finance      daily close
regulatory      7 days      compliance   monthly returns''', 'text'),
         'alternatives': ul('Micro-batch every 15 minutes.'), 'tradeoffs': 'Two paths to run.', 'validation': 'Consumers sign off.', 'monitoring': 'Freshness per consumer.',
         'interview': '"Real-time for whom, and how real?"'},
        {'id': 'sc-orphan', 'title': 'The database nobody asked for', 'industry': 'Retail', 'kind': 'Traceability', 'context': 'A design included a graph database "for future use".', 'architecture': 'Lakehouse plus several stores.', 'volume': 'Illustrative.',
         'problem': 'A component cost money and attention without a user.', 'symptoms': ul('No queries after six months.'), 'impact': 'Spend and operational load.',
         'investigation': ol('Traced components to requirements.'), 'root_cause': 'Speculative design.', 'mitigation': 'Scaled it down.',
         'solution': 'Removed; a decision record notes when to revisit (a confirmed relationship-query use case).',
         'steps': ol('Trace.', 'Remove orphans.', 'Record revisit conditions.'), 'code': snippet('Decision record', '''Decision: remove the graph database.
Context: no requirement uses it; no queries in six months.
Revisit when: a confirmed use case needs multi-hop relationship queries.''', 'text'),
         'alternatives': ul('Keep at minimum size.'), 'tradeoffs': 'Rebuild cost if needed later.', 'validation': 'No consumer affected.', 'monitoring': 'None.',
         'interview': '"Every component should answer to a requirement."'},
        {'id': 'sc-rpo', 'title': 'The recovery requirement nobody built', 'industry': 'Banking', 'kind': 'Gap', 'context': 'Risk required 15 minutes of maximum data loss in a regional outage.', 'architecture': 'Single-region platform.', 'volume': 'Illustrative.',
         'problem': 'An audit found no mechanism met the requirement.', 'symptoms': ul('Backups only within one region.'), 'impact': 'An audit finding.',
         'investigation': ol('Traced R8 to components: none.'), 'root_cause': 'The requirement was recorded but never traced.', 'mitigation': 'Cross-region backup copies.',
         'solution': 'Cross-region asynchronous replication with lag monitoring and a yearly failover test.',
         'steps': ol('Trace every requirement.', 'Build the mechanism.', 'Test it.'), 'code': snippet('Trace check in CI', '''unmet = [r for r in requirements if r.id not in served_ids]
assert not unmet, f"requirements with no component: {unmet}"''', 'python'),
         'alternatives': ul('Accept a longer RPO with the owner\'s sign-off.'), 'tradeoffs': 'Cost of a second region.', 'validation': 'Failover test.', 'monitoring': 'Replication lag.',
         'interview': '"A requirement nobody traced is a requirement nobody built."'},
    ],
    'questions': [
        Q(1, 'E', 'fr-nfr', 'Conceptual', 'What is the difference between a functional and a quality requirement?', 'What versus how well.', 'Functional: what the system does (ingest claims). Quality: how well (within 60 seconds, 99.9% available, kept 10 years).', 'Quality requirements drive architecture.', 'User stories with acceptance criteria.', 'Writing only functional ones.', 'What, then how well.'),
        Q(2, 'E', 'measurable', 'Multiple choice', 'Which requirement is designable as written?', 'Number, unit, owner.', '"Fraud scores visible within 60 seconds for 99% of events, owned by the fraud team."', 'It can be checked.', 'None.', 'Accepting "fast" or "scalable".', 'Number, unit, owner.', '#lab',
          options=['Fraud scores within 60 s for 99% of events, owned by the fraud team', 'Reports must be fast', 'The platform must be scalable', 'Data should be real-time'], answer=0),
        Q(3, 'E', 'owner', 'Conceptual', 'Why does each requirement need an owner?', 'Trade-offs.', 'Someone must confirm it and accept the cost and trade-offs it brings; without an owner nobody can relax or prioritise it.', 'Accountability.', 'A steering group.', 'Architects deciding alone.', 'Owners accept trade-offs.'),
        Q(4, 'E', 'trace', 'Conceptual', 'What does traceability catch?', 'Both directions.', 'Requirements with no component (gaps) and components with no requirement (waste).', 'Keeps design honest.', 'Reviews without a trace.', 'Tracing one direction only.', 'Gaps and orphans.'),
        Q(5, 'I', 'sql', 'SQL', 'Table requirements(id, target, unit, owner). List requirements that are not yet designable: no target, a target without a unit, or no owner.', 'Null checks.', "SELECT id\nFROM requirements\nWHERE target IS NULL\n   OR (target IS NOT NULL AND unit IS NULL)\n   OR owner IS NULL\nORDER BY id;", 'A review query.', 'Constraints on the table.', 'Checking only one field.', 'Find gaps before designing.', '#lab',
          output='With R1 (40, GB/day, ops), R2 (60, NULL, fraud) and R3 (NULL, NULL, NULL): R2 and R3.'),
        Q(6, 'I', 'coding', 'Coding', 'Write vague_words(text) returning the words from VAGUE = {"fast", "scalable", "real-time", "secure"} found in text, lower-cased, in order.', 'Tokenise.', "import re\n\nVAGUE = {'fast', 'scalable', 'real-time', 'secure'}\n\ndef vague_words(text):\n    return [w for w in re.findall(r'[a-z-]+', text.lower()) if w in VAGUE]", 'Catches common vague words.', 'A review checklist.', 'Splitting "real-time" into two words.', 'Flag words without numbers.', '#lab',
          output="'A fast, Scalable real-time API' gives ['fast', 'scalable', 'real-time']."),
        Q(7, 'I', 'perconsumer', 'Scenario', 'Why ask for freshness per consumer instead of one platform figure?', 'Different needs.', 'Consumers differ (fraud in seconds, finance daily); one figure forces the strictest need on everything and raises cost.', 'Right-size each path.', 'Tiers of service.', 'One number for all.', 'Per consumer.', '#scenarios'),
        Q(8, 'I', 'assumption', 'Conceptual', 'What is the difference between a requirement and an assumption?', 'Agreed versus guessed.', 'A requirement is agreed with an owner; an assumption is a working guess (peak is three times average, events are 1 KB) that must be recorded and checked.', 'Assumptions drive numbers.', 'Measure early.', 'Hiding assumptions in formulas.', 'Write assumptions down.', '#concepts'),
        Q(9, 'A', 'rules', 'Architecture design', 'Write three rules that turn data requirements into decisions.', 'If-then.', 'Latency under a few minutes: streaming path. Freshness of hours: scheduled batch. Retention over several years: archive tier with lifecycle rules. (Thresholds are judgements; state them.)', 'Reviewable reasoning.', 'Decision matrix.', 'Unstated taste.', 'If requirement, then decision.', '#lab'),
        Q(10, 'A', 'adr', 'Scenario', 'What should an architecture decision record contain?', 'Four parts.', 'Context, options considered, the decision, and its consequences (including when to revisit).', 'Memory for the team.', 'Design documents.', 'Recording only the decision.', 'Context, options, decision, consequences.', '#concepts'),
        Q(11, 'A', 'change', 'Scenario', 'Fraud latency relaxes from 60 seconds to 15 minutes. What do you do?', 'Re-run rules.', 'Re-check the rules: a micro-batch every few minutes may now meet it more cheaply; update the decision record and the trace; agree with the owner.', 'Requirements drive decisions.', 'Keep streaming for growth.', 'Leaving the design unchanged by habit.', 'Change requirement, revisit decision.', '#lab'),
        Q(12, 'A', 'interview', 'Open-ended', 'How do you start a data platform design interview?', 'Questions first.', 'Ask about consumers, volume and peaks, freshness per consumer, retention, availability, recovery, privacy and cost; write the numbers down; then design.', 'Shows judgement.', 'Start with a reference architecture.', 'Drawing boxes first.', 'Numbers before boxes.', '#concepts'),
        Q(13, 'X', 'conflict', 'Open-ended', 'Two owners give conflicting requirements (keep everything 10 years; delete personal data on request). How do you resolve it?', 'Both, by design.', 'Separate personal data from facts; keep non-personal history for 10 years; delete or anonymise personal data on request; record the legal basis and get both owners and legal to agree.', 'Design can satisfy both.', 'Escalate for a decision.', 'Picking one silently.', 'Separate and agree.', '#concepts'),
        Q(14, 'X', 'growth', 'Open-ended', 'How do you write a scalability requirement?', 'Numbers over time.', 'State current and expected volumes and users over a horizon (40 GB/day now, 120 in three years) and what must not change (latency, cost per GB), so growth can be tested.', 'Measurable scalability.', 'Load tests.', 'Writing "must scale".', 'Volumes over time.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Outline a requirements pack for the Calder Mutual claims platform.', 'Pack.', 'Consumers and use cases; measurable requirements with owners; assumptions; constraints (regulation, budget, skills); decision rules and records; context and container diagrams; traceability table; open questions.', 'Basis for the rest of the module.', 'A single slide.', 'Starting with technology choices.', 'Requirements, assumptions, rules, trace.', '#lab'),
    ],
    'mistakes': [
        M('Accepting vague words', 'Sounds agreed.', 'Two incompatible designs.', 'Number, unit, owner.', 'None.'),
        M('One requirement for all consumers', 'Simpler.', 'Over-built platform.', 'Per-consumer requirements.', 'Truly uniform needs.'),
        M('Speculative components', '"Might need it."', 'Cost without users.', 'Trace to requirements.', 'Cheap, reversible additions.'),
        M('Decisions without records', 'Quicker.', 'Repeated debates.', 'Short decision records.', 'Trivial choices.')],
    'decision': {'intro': 'Which requirement suggests which design element?', 'rows': [
        ('Latency of seconds', 'Streaming path', 'Batch cannot meet it.'),
        ('Freshness of hours', 'Scheduled batch', 'Simpler and cheaper.'),
        ('Retention of many years', 'Archive tier', 'Cheaper storage.'),
        ('Personal data', 'Masking and access control', 'Privacy.'),
        ('Regional recovery in minutes', 'Cross-region replication', 'Bounds loss.')]},
    'assessment': {
        'quiz': [
            Z('R7', 'Why did R7 fail the check?', ['Vague word, no target, no owner', 'Wrong unit', 'Duplicate', 'Too strict'], 'Three reasons.'),
            Z('R2', 'Which decision came from R2 (60 seconds)?', ['A streaming path', 'Batch loads', 'Archive tier', 'Masking'], 'Latency under 5 minutes.'),
            Z('R3', 'What does 24-hour freshness allow?', ['Scheduled batch', 'Only streaming', 'Nothing', 'Multi-region'], 'Batch is enough.'),
            Z('Gap', 'Which requirement had no component?', ['R8 regional recovery', 'R1 volume', 'R4 retention', 'R6 availability'], 'Not built.'),
            Z('Orphan', 'Which component served no requirement?', ['Graph database', 'Archive tier', 'Masking policies', 'Multi-zone API'], 'Waste.'),
            Z('Meas', 'What makes a requirement measurable?', ['A number, a unit and a way to check it', 'A diagram', 'A sponsor', 'A deadline'], 'Checkable.')],
        'assignment': '<p>Take a platform you know. Write eight requirements with numbers, units and owners, five assumptions, three decision rules and a traceability table. Mark any gaps and orphans, and write one decision record.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: requirements 3, rules 2, trace 3, decision record 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Ask per consumer.', 'Number, unit, owner.', 'Write assumptions down.', 'Derive decisions by stated rules.', 'Trace both ways.'],
        'terms': [('Quality requirement', 'How well the system works.'), ('Assumption', 'A recorded working guess.'), ('Traceability', 'Links between requirements and components.'), ('ADR', 'Architecture decision record.'), ('Orphan component', 'A part no requirement needs.')],
        'configs': [('requirements table', 'id, target, unit, owner', 'Reviewable list'), ('decision rules', 'condition, decision, reason', 'Explicit reasoning'), ('trace table', 'requirement, component', 'Gaps and orphans')],
        'practices': ['Questions before boxes.', 'Owners accept trade-offs.', 'Revisit decisions when requirements change.'],
        'talking': ['Real-time for whom, and how real?', 'Every component should answer to a requirement.', 'A requirement nobody traced is a requirement nobody built.']},
    'references': [
        {'title': 'AWS Well-Architected Framework', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html', 'version': 'current', 'note': 'Design principles and review questions.'},
        {'title': 'Google Cloud Architecture Framework', 'url': 'https://cloud.google.com/architecture/framework', 'version': 'current', 'note': 'Design considerations by pillar.'},
        {'title': 'ISO/IEC 25010 quality model', 'url': 'https://iso25000.com/index.php/en/iso-25000-standards/iso-25010', 'version': 'current', 'note': 'Vocabulary for quality requirements.'},
        {'title': 'C4 model', 'url': 'https://c4model.com/', 'version': 'current', 'note': 'Context and container diagrams.'},
        {'title': 'Architecture decision records', 'url': 'https://adr.github.io/', 'version': 'current', 'note': 'Templates and practice.'},
        {'title': 'arc42 overview', 'url': 'https://arc42.org/overview', 'version': 'current', 'note': 'A template for architecture documentation.'}],
}
