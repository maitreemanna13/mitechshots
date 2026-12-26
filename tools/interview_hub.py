"""Interview prep hub (on interview-prep.html): six categories built from existing content, no new copies.

Links are 'Guide File.html#anchor' (checked against the guide section index at build time) or site paths.
"""
import html

DEQ = 'DE Interview Questions Reference.html'
SIQ = 'Streaming Interview Reference.html'

CATEGORIES = [
    ('technology', 'By technology', 'Questions and answers for each tool you will be asked about.', [
        ('SQL question bank (one page per question)', 'questions/sql/'), ('SQL interview questions', 'SQL Interview Questions Reference.html#joins'),
        ('Spark and Databricks', DEQ + '#spark'), ('Delta Lake deep dive', DEQ + '#delta-deep'), ('Kafka and Kinesis', DEQ + '#streaming'),
        ('Streaming: practice sets with explained answers', SIQ + '#compare-practice'),
        ('AWS and data lakes', DEQ + '#aws'), ('Python for data engineers', DEQ + '#python'), ('Data modelling and warehousing', DEQ + '#modeling'),
        ('Airflow FAQ', 'Apache Airflow Reference.html#faq'), ('Generative AI FAQ', 'Generative AI Reference.html#faq')]),
    ('roles', 'By role', 'What each role is expected to know, and the path to get there.', [
        ('FAANG interview preparation: companies, roles, behavioural and mocks', 'faang-interview-preparation/'),
        ('Role-specific preparation', DEQ + '#roles'), ('Behavioural questions', DEQ + '#behavioral'),
        ('Streaming interviews: 60 questions for six roles', SIQ + '#learning-map'),
        ('Data Engineer roadmap', 'roadmaps/data-engineer/'), ('Senior Data Engineer roadmap', 'roadmaps/senior-data-engineer/'),
        ('Data Architect roadmap', 'roadmaps/data-architect/'), ('Data Engineering Manager roadmap', 'roadmaps/data-engineering-manager/'),
        ('All 12 role roadmaps', 'roadmaps/')]),
    ('scenarios', 'Scenario-based', 'Open questions where you explain what you would do and why.', [
        ('Scenario and system design questions', DEQ + '#design'), ('Architect project questions', 'Data Architect Reference.html#project-questions'),
        ('AWS monitoring, cost and scenarios', DEQ + '#aws-ops'), ('Pipelines, incremental load and orchestration', DEQ + '#pipelines'),
        ('Daily tech challenge', 'challenges/')]),
    ('troubleshooting', 'Production troubleshooting', 'Slow jobs, failures, lag and bad data: how to find the cause.', [
        ('All production challenges', 'challenges/#archive'), ('Spark performance tuning', 'Spark Databricks Reference.html#tuning'),
        ('Spark memory and out-of-memory errors', 'Spark Databricks Reference.html#memory'),
        ('Kafka monitoring and consumer lag', 'Streaming Kafka Kinesis Reference.html#monitoring'),
        ('35 streaming incidents with root causes', 'Streaming Troubleshooting Reference.html#find-scenario'),
        ('Airflow reliability', 'Apache Airflow Reference.html#reliability'), ('Data quality checks', 'Data Architect Reference.html#quality')]),
    ('design', 'Architecture and system design', 'Choosing between patterns, and defending the trade-offs.', [
        ('Architecture design questions', 'Data Architect Reference.html#design-questions'), ('Trade-offs', 'Data Architect Reference.html#tradeoffs'),
        ('Choosing an architecture pattern', 'Data Architecture Patterns Reference.html#choosing'),
        ('Lambda and Kappa compared', 'Data Architecture Patterns Reference.html#compare'),
        ('Common architecture mistakes', 'Data Architect Reference.html#mistakes'), ('Data architecture quiz', 'quizzes/data-architecture/')]),
    ('mock', 'Mock interviews', 'Practise under time pressure. Live mock interviews with a person are not available yet; these timed sets are the closest.', [
        ('Weekly challenge: 20 harder questions, timed', 'quizzes/mixed/#weekly'), ('Mixed technical quiz in timed mode', 'quizzes/mixed/'),
        ('Daily quiz', 'quizzes/mixed/#daily'), ('Certification mock exams', 'certifications/')]),
]

CSS = '''
.ih-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.ih-cat { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px 24px; scroll-margin-top: 90px; }
.ih-cat h3 { font-size: 25px; margin: 0 0 6px; }
.ih-cat p { margin: 0 0 12px; color: var(--muted); font-size: 15.5px; }
.ih-cat ul { margin: 0; padding-left: 18px; display: grid; gap: 5px; }
.ih-cat a { font-weight: 700; }
'''


def render(sections, guide_files, site_paths, url):
    """sections: {(file, anchor)}; guide_files: set of guide files; site_paths: set of known site paths (e.g. 'roadmaps/')."""
    errors = []
    for _, _, _, links in CATEGORIES:
        for _, u in links:
            base, _, a = u.partition('#')
            if base.endswith('.html'):
                if base not in guide_files or (a and (base, a) not in sections):
                    errors.append(u)
            elif base not in site_paths:
                errors.append(u)
    if errors:
        raise SystemExit('Interview hub: broken links: ' + ', '.join(errors))

    def href(u):
        base, _, a = u.partition('#')
        return (url(base) if base.endswith('.html') else base) + (f'#{a}' if a else '')

    cards = ''.join(
        f'<section class="ih-cat" id="{k}"><h3 class="display">{html.escape(t)}</h3><p>{html.escape(d)}</p><ul>' +
        ''.join(f'<li><a href="{href(u)}">{html.escape(n)}</a></li>' for n, u in links) + '</ul></section>'
        for k, t, d, links in CATEGORIES)
    return ('<section class="section" id="hub" style="padding-bottom: 0;"><div class="container">'
            '<div class="section-head"><div><span class="kicker">Interview preparation</span><h2 class="display">Prepare by category</h2></div>'
            '<p>Six ways into the same material: pick the one that matches the interview you have coming up.</p></div>'
            f'<div class="ih-grid">{cards}</div></div></section>')
