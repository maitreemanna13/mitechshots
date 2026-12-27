"""Preparation roadmaps (15, 30, 45 and 90 days). Every step links to an existing chapter; the build fails on an unknown id."""
from sysdesign.kit import p, h3

ROADMAPS = [
    ('15-day roadmap: interview in two weeks', 'For engineers who know the basics and need a focused refresh.', [
        ('Days 1–2', ['sd-iv-method', 'sd-capacity', 'sd-iv-cheatsheets'], 'Learn the method; practise estimation daily from here on.'),
        ('Days 3–4', ['sd-caching', 'sd-databases', 'sd-cap'], 'Core building blocks and consistency.'),
        ('Days 5–6', ['sd-messaging', 'sd-reliability', 'sd-case-url-shortener'], 'First full case study, timed at 45 minutes.'),
        ('Days 7–8', ['sd-case-rate-limiter', 'sd-case-news-feed'], 'Two more cases; say your design aloud.'),
        ('Days 9–10', ['sd-case-chat', 'sd-case-ticket-booking'], 'Real-time and strong consistency cases.'),
        ('Days 11–12', ['sd-iv-patterns', 'sd-iv-q-core'], 'Pattern recognition and question practice.'),
        ('Days 13–14', ['sd-iv-mocks', 'sd-iv-trouble-services'], 'Mock interviews and troubleshooting.'),
        ('Day 15', ['sd-iv-capacity'], 'Light review and estimation drills.'),
    ]),
    ('30-day roadmap: software engineer', 'Fundamentals, distributed systems, HLD and LLD.', [
        ('Week 1', ['sd-intro', 'sd-performance', 'sd-capacity', 'sd-networking', 'sd-load-balancing', 'sd-caching'], 'Fundamentals with the examples run in your head.'),
        ('Week 2', ['sd-databases', 'sd-storage-internals', 'sd-cap', 'sd-replication', 'sd-consensus', 'sd-messaging'], 'Storage and distributed systems.'),
        ('Week 3', ['sd-arch-patterns', 'sd-api-design', 'sd-case-url-shortener', 'sd-case-rate-limiter', 'sd-case-news-feed', 'sd-case-chat'], 'HLD patterns and cases.'),
        ('Week 4', ['sd-oo-design', 'sd-patterns-behavioural', 'sd-concurrency', 'sd-lld-classic', 'sd-iv-mocks', 'sd-iv-q-core'], 'LLD, then mocks and questions.'),
    ]),
    ('45-day roadmap: data engineer', 'Distributed foundations, then data platform design in depth.', [
        ('Days 1–7', ['sd-intro', 'sd-capacity', 'sd-caching', 'sd-databases', 'sd-storage-internals'], 'Foundations.'),
        ('Days 8–14', ['sd-cap', 'sd-replication', 'sd-messaging', 'sd-dist-transactions', 'sd-reliability'], 'Distributed systems for data.'),
        ('Days 15–24', ['sd-de-platform', 'sd-de-ingestion', 'sd-de-processing', 'sd-de-streaming', 'sd-de-lakehouse', 'sd-de-modelling'], 'Core data engineering design.'),
        ('Days 25–31', ['sd-de-orchestration', 'sd-de-governance', 'sd-de-security-dr', 'sd-de-cost', 'sd-cloud-aws'], 'Operating a platform.'),
        ('Days 32–39', ['sd-case-cdc-framework', 'sd-case-batch-1tb', 'sd-case-fraud', 'sd-case-risk-reporting', 'sd-lld-data-frameworks'], 'Case studies and data LLD.'),
        ('Days 40–45', ['sd-iv-q-data', 'sd-iv-trouble-data', 'sd-iv-mocks', 'sd-iv-capacity'], 'Questions, troubleshooting, mocks.'),
    ]),
    ('90-day roadmap: senior to principal architect', 'Everything, with emphasis on trade-offs, operations and organisation-level design.', [
        ('Month 1', ['sd-intro', 'sd-performance', 'sd-capacity', 'sd-caching', 'sd-databases', 'sd-dist-fundamentals', 'sd-cap', 'sd-replication', 'sd-consensus', 'sd-dist-transactions', 'sd-reliability', 'sd-security', 'sd-observability'], 'Deep foundations: be able to teach each chapter.'),
        ('Month 2', ['sd-arch-patterns', 'sd-api-design', 'sd-storage-arch', 'sd-case-news-feed', 'sd-case-ticket-booking', 'sd-de-platform', 'sd-de-streaming', 'sd-de-lakehouse', 'sd-de-governance', 'sd-case-cdc-framework', 'sd-case-risk-reporting'], 'Architecture and data platforms; write a design document for one case.'),
        ('Month 3', ['sd-cloud-aws', 'sd-cloud-multi', 'sd-cloud-deploy', 'sd-ai-ml', 'sd-ai-rag', 'sd-ai-agents', 'sd-case-enterprise-rag', 'sd-iv-method', 'sd-iv-mocks', 'sd-iv-trouble-services', 'sd-iv-trouble-data'], 'Cloud, AI systems and interview polish; focus on the principal-level extensions in each case.'),
    ]),
]


def html(chapter_url):
    """Each roadmap as learning stages (design_system.plan_stages, the shared GenAI stage design). Ticks are My learning topics."""
    import design_system as ds
    from build_sysdesign import load_tracks, HUB_URL
    from sysdesign.kit import inline
    titles = {c['id']: c['title'] for t in load_tracks() for c in t['chapters']}
    out = [p('Pick the roadmap closest to your time and role. Each step links to the chapters to study; the case studies are best done '
             'on paper against a timer before reading the model answer. Tick a stage when it is done, or mark one you already know.')]
    for n, (title, lead, rows) in enumerate(ROADMAPS, 1):
        out.append(h3(title))
        out.append(p(lead))
        out.append(ds.plan_stages(f'sd-rm{n}', title.split(':')[0], [
            (when, inline(focus), 'Study: ' + inline(' · '.join(f'[{titles[c]}]({chapter_url(c)})' for c in cids)),
             f'{len(cids)} {"chapter" if len(cids) == 1 else "chapters"}') for when, cids, focus in rows], HUB_URL + '#roadmaps'))
    return ''.join(out)
