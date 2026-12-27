"""Certification preparation pages: certifications/ (hub) and certifications/<exam>/ (study plan, checklist, readiness).

Built from tools/certs.py. Uses only the site's shared components (section-head, kicker, guide-card, btn, chip,
dash-track) and the roadmap boxes. Progress (checklist, plan days, start date) lives in the browser through MT_P.
"""
import html
import json

from quizbank import CERT_NAMES, SET_TECH
from build_quizzes import app_html

HUB = 'certifications/'
CERTS_REVIEWED = '17 December 2026'      # exam codes, sections and weights compared with each official exam guide (PDF or AWS docs)
LABELS = [(80, 'Looking ready'), (65, 'Nearly ready'), (40, 'Building up'), (0, 'Early days')]


def cert_url(e):
    return f'{HUB}{e["slug"]}/'


LENGTHS = (15, 30, 60)


def plan(e, L):
    """Day-by-day plan of L days. Before the final block, every 7th day is a weekly review and the rest are study days,
    shared out by domain weight (largest remainder). With fewer study days than topics, a day covers several topics.
    Final block: 7 days (two timed mocks, the two weakest domains, the official guide, final revision, rest), or 4 days for short plans.
    plan(e, weeks * 7) gives exactly the original weekly plan, so its day ids stay valid."""
    if L >= 28:
        final = [
            dict(kind='mock', title='Mock assessment 1: the full practice set, timed'),
            dict(kind='weak', title='Revise your weakest domain', n=0),
            dict(kind='weak', title='Revise your second-weakest domain', n=1),
            dict(kind='guide', title='Read the official exam guide again'),
            dict(kind='mock', title='Mock assessment 2: retake the practice set, timed'),
            dict(kind='final', title='Final revision: everything not ticked in the checklist'),
            dict(kind='rest', title='Rest, and check the exam-day arrangements'),
        ]
    else:
        final = [
            dict(kind='mock', title='Mock assessment: the full practice set, timed'),
            dict(kind='weak', title='Revise your weakest domain', n=0),
            dict(kind='final', title='Final revision: everything not ticked in the checklist'),
            dict(kind='rest', title='Rest, and check the exam-day arrangements'),
        ]
    R = L - len(final)
    slots = R - R // 7
    items = [(d, it) for d in e['domains'] for it in d['items']]
    queue = []
    if slots >= len(items):
        share = [slots * d['weight'] / 100 / len(d['items']) for d, _ in items]
        alloc = [max(1, int(x)) for x in share]
        order = sorted(range(len(items)), key=lambda i: share[i] - int(share[i]), reverse=True)
        i = 0
        while sum(alloc) < slots:                       # largest remainder first
            alloc[order[i % len(order)]] += 1
            i += 1
        while sum(alloc) > slots:                       # too many minimums: trim the biggest
            alloc[alloc.index(max(alloc))] -= 1
        for (d, it), n in zip(items, alloc):
            for p in range(n):
                queue.append(dict(kind='study', title=it['title'].rstrip('.'), dom=d, items=[it], p=p, parts=n,
                                  part=f'part {p + 1} of {n}' if n > 1 else ''))
    else:                                               # short plan: several topics a day, in outline order
        for k in range(slots):
            group = items[k * len(items) // slots:(k + 1) * len(items) // slots]
            queue.append(dict(kind='study', title='; '.join(it['title'].rstrip('.') for _, it in group), dom=group[0][0],
                              items=[it for _, it in group], p=0, parts=1, part=''))
    days, q, doms = [], iter(queue), []
    for n in range(1, R + 1):
        if n % 7 == 0:
            days.append(dict(kind='review', title='Weekly review', doms=doms)); doms = []
        else:
            x = next(q); days.append(x)
            if x['dom']['name'] not in doms:
                doms.append(x['dom']['name'])
    days += final
    for n, x in enumerate(days, 1):
        x['n'] = n
    return days, R


FINAL_CHECKS = [
    ('f1', 'Re-read the official exam guide about two weeks before the exam, in case it has changed.'),
    ('f2', 'Scored 80% or more on the practice set twice, on different days, with the timer on.'),
    ('f3', 'Read the explanation of every question you got wrong, and the guide section it links to.'),
    ('f4', 'Every item in the topic checklist is ticked, or you have decided to accept the gap.'),
    ('f5', 'Booked the exam and checked the ID and room or system requirements for test-centre or online delivery.'),
    ('f6', 'Planned your pace: flag hard questions, move on, and come back at the end.'),
]


def build(ns, exams, sections, quizzes, existing_certs):
    """exams: certs.EXAMS; quizzes: certs.PREP_SETS; existing_certs: other certification practice sets to list on the hub."""
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    guide_name = {g[0]: html.unescape(g[1]) for g in ns['GUIDES']}
    esc = html.escape
    pages = []

    errors = []
    for e in exams:
        assert abs(sum(d['weight'] for d in e['domains']) - 100) < 0.01, e['slug']
        for d in e['domains']:
            for it in d['items']:
                for link in it['links']:
                    f, a = link.split('#', 1)
                    if (f, a) not in sections:
                        errors.append(f'{e["slug"]} {it["id"]}: no section {link}')
        names = {d['name'] for d in e['domains']}
        qz = next(q for q in quizzes if q['slug'] == e['quiz'])
        errors += [f'{e["slug"]}: question domain "{q["domain"]}" is not an exam domain' for q in qz['questions'] if q['domain'] not in names]
    if errors:
        raise SystemExit('Certification errors:\n  ' + '\n  '.join(errors))

    def link_html(link):
        f, a = link.split('#', 1)
        return f'<a href="{url(f)}#{a}">{esc(sections[(f, a)])}</a><small>{esc(guide_name[f])}</small>'

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    def spec(e):
        return {'slug': e['slug'], 'quiz': e['quiz'],
                'domains': [{'name': d['name'], 'w': d['weight'], 'items': [it['id'] for it in d['items']]} for d in e['domains']]}

    def disclaimer(e):
        return (f'<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> This study plan, checklist and practice set are written by MiTechShots. '
                f'They are not affiliated with, endorsed by or sponsored by {e["vendor"]}, and the practice questions are not real exam questions. '
                f'{esc(e["name"])} is a trademark of its owner. Exam details were checked against the '
                f'<a href="{e["guide"]}" rel="noopener" target="_blank">official exam guide</a> on {ns["CERT_CHECKED"]}; '
                f'check the <a href="{e["official"]}" rel="noopener" target="_blank">official exam page</a> before you book.</p>')

    def card(e):
        n_items = sum(len(d['items']) for d in e['domains'])
        chips = ''.join(f'<span class="chip">{esc(c)}</span>' for c in e['chips'])
        return (f'<a class="guide-card cx-card" data-track="{e["track"]}" href="{cert_url(e)}" data-cert=\'{esc(json.dumps(spec(e)), quote=True)}\'>'
                f'<span class="strip"></span><span class="inner"><span class="tag">{esc(e["vendor"])} · {e["level"]}</span>'
                f'<h3 class="display">{esc(e["short"])}</h3>'
                f'<span class="rm-cardfacts">{esc(e["code"])} · {len(e["domains"])} domains · {n_items} topics · 15 to 60-day plans</span>'
                f'<p>{esc(e["intro"].split(". ")[0].rstrip("."))}.</p><span class="chips">{chips}</span>'
                f'<span class="rm-cardprog"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em data-cx-status>Not started</em></span></span>'
                f'<span class="foot"><span class="read">Open study plan</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>')

    # ------------------------------------------------------------------ one page per exam
    for e in exams:
        page = cert_url(e)
        e['cert_name'], e['qtech'] = CERT_NAMES[e['quiz']], SET_TECH[e['quiz']]
        facts = ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in e['facts'])
        dom_html = ''
        for i, d in enumerate(e['domains'], 1):
            items = ''.join(
                f'<li class="cx-item" id="t-{it["id"]}"><label class="cx-tick"><input type="checkbox" data-chk="{it["id"]}">'
                f'<span><strong>{esc(it["title"])}</strong><small>{esc(it["know"])}</small></span></label>'
                f'<div class="cx-links"><span>Study:</span><ul>' + ''.join(f'<li>{link_html(l)}</li>' for l in it['links']) + '</ul></div></li>'
                for it in d['items'])
            dom_html += (f'\n<section class="cx-dom" id="{d["id"]}"><div class="section-head"><div><span class="kicker">Domain {i} · {d["weight"]}% of scored content</span>'
                         f'<h3 class="display">{esc(d["name"])}</h3></div><p class="cx-dommeta" data-dom="{esc(d["name"])}">{len(d["items"])} topics</p></div>'
                         f'<ol class="cx-items">{items}</ol></section>')

        def render_plan(L, prefix):
            days, R = plan(e, L)
            groups = [days[i:min(i + 7, R)] for i in range(0, R, 7)] + [days[R:]]
            out = ''
            for gi, grp in enumerate(groups):
                rows = ''
                for x in grp:
                    if x['kind'] == 'study':
                        step = ('Read the linked sections and note what is new to you.' if x['p'] == 0 and x['parts'] > 1 else
                                'Recap: explain each point aloud without notes, then tick it in the checklist.' if x['p'] == x['parts'] - 1 and x['parts'] > 1 else
                                'Go deeper: draw the architecture or write the commands for each point.' if x['parts'] > 1 else
                                'Read the linked sections, then explain each point aloud and tick it.')
                        sub = (f'{esc(x["dom"]["name"])}{" · " + x["part"] if x["part"] else ""}. {step}'
                               + (f' Covers: {esc(" ".join(it["know"] for it in x["items"]))}' if x['p'] == 0 else ''))
                        seen, links = set(), []
                        for it in x['items']:
                            for l in it['links']:
                                if l not in seen:
                                    seen.add(l)
                                    links.append(f'<a href="{url(l.split("#")[0])}#{l.split("#")[1]}">{esc(sections[tuple(l.split("#", 1))])}</a>')
                        act = ' · '.join(links) + f' · <a href="{page}#t-{x["items"][0]["id"]}">tick it in the checklist</a>'
                    elif x['kind'] == 'review':
                        sub = 'Go back over this week: ' + esc('; '.join(x['doms'])) + '. Tick the checklist items you can now explain to someone else.'
                        act = f'<a href="{page}#practice">Practise these domains</a> · <a href="{page}#flashcards">flashcards</a>'
                    elif x['kind'] == 'mock':
                        sub = f'A full mock: all {e["nq"]} questions with the {e["minutes"]}-minute timer, no notes. Then read every explanation.'
                        act = f'<a href="{page}#practice">Start a mock exam</a> · <a href="{e["practice"]}">fixed practice set</a>'
                    elif x['kind'] == 'weak':
                        sub = '<span data-weak="' + str(x['n']) + '">Your readiness panel shows which domain this is.</span> Re-read its checklist topics and the linked guide sections.'
                        act = '<a href="' + page + '#readiness">See readiness by domain</a>'
                    elif x['kind'] == 'guide':
                        sub = 'Check the domains and weightings still match this plan, and note anything new.'
                        act = f'<a href="{e["guide"]}" rel="noopener" target="_blank">Official exam guide</a>'
                    elif x['kind'] == 'final':
                        sub = 'Go through every checklist item you have not ticked, the revision sheet and the exam-day checklist below.'
                        act = f'<a href="{page}#checklist">Topic checklist</a> · <a href="{page}#revision">revision sheet</a>'
                    else:
                        sub = 'Light reading only. Confirm the time, ID and room or system check.'
                        act = f'<a href="{page}#exam-day">Exam-day checklist</a>'
                    rows += (f'<li class="cx-day" data-day="{x["n"]}" data-kind="{x["kind"]}"><label class="cx-tick"><input type="checkbox" data-plan="{prefix}{x["n"]}">'
                             f'<span><em class="cx-date">Day {x["n"]}</em><strong>{esc(x["title"])}</strong><small>{sub}</small></span></label>'
                             f'<p class="cx-act">{act}</p></li>')
                last = gi == len(groups) - 1
                label = ('Final days: mocks and revision' if L < 28 else 'Final week: mocks and revision') if last else f'Week {gi + 1}'
                # a week is a learning stage: the shared GenAI stage card (site.css .ge-stage), still a <details> that opens
                out += (f'<details class="cx-week ge-stage ge-c{gi % 4 + 1}" data-week="{gi + 1}"{" open" if gi == 0 else ""}><summary>'
                        f'<span class="cx-wt"><span class="ge-sn">{gi + 1}</span><span>{label}</span></span>'
                        f'<small><span data-weekcount>0 of {len(grp)} done</span> · {len(grp)} days</small></summary><ol class="cx-days">{rows}</ol></details>')
            return out

        opts = [(str(L), f'{L} days', f'{L}-') for L in LENGTHS]
        if e.get('legacy_weeks'):
            opts.append(('legacy', f'{e["legacy_weeks"]} weeks (original plan)', ''))
        plans_html = ''.join(f'<div class="cx-plan" data-len="{k}"{"" if k == "30" else " hidden"}>'
                             f'{render_plan(int(k) if k != "legacy" else e["legacy_weeks"] * 7, pre)}</div>' for k, _, pre in opts)
        len_html = ''.join(f'<label class="qc-pill"><input type="radio" name="cx-len" value="{k}"{" checked" if k == "30" else ""}><span>{esc(t)}</span></label>'
                           for k, t, _ in opts)
        flash = [dict(id=it['id'], d=d['name'], t=it['title'], k=it['know']) for d in e['domains'] for it in d['items']]
        revision = ''.join(f'<h3>{esc(d["name"])} <small>{d["weight"]}%</small></h3><dl>' +
                           ''.join(f'<dt>{esc(it["title"])}</dt><dd>{esc(it["know"])}</dd>' for it in d['items']) + '</dl>'
                           for d in e['domains'])
        qcfg = dict(ctx='cert-' + e['slug'], name=e['short'], banks=[ns['QZ_FILES'][e['qtech']]],
                    techs={}, types=ns['QZ_TYPES'], cert=e['cert_name'], certSlug=e['slug'],
                    mock=dict(n=e['nq'], minutes=e['minutes']))
        qdata = json.dumps(qcfg, ensure_ascii=False).replace('</', '<' + chr(92) + '/')
        final = ''.join(f'<li><label class="cx-tick"><input type="checkbox" data-chk="{k}"><span>{esc(t)}</span></label></li>' for k, t in FINAL_CHECKS)
        others = ''.join(card(x) for x in exams if x is not e)
        P = {}
        P['ready'] = f"""    <div class="rm-progress cx-ready" id="readiness" data-cert='{esc(json.dumps(spec(e)), quote=True)}'>
      <div class="rm-progress-top"><strong>Readiness <span data-ready-label>· Early days</span></strong><span data-ready-pct>0%</span></div>
      <span class="dash-track" role="progressbar" aria-label="Exam readiness" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span style="width: 0%"></span></span>
      <ul class="cx-doms" data-ready-doms></ul>
      <div class="rm-actions">
        <a class="btn btn-rust" href="{page}#practice">Mock exam and practice</a>
        <a class="btn btn-line" href="{page}#plan">Daily study plan</a>
      </div>
      <p class="rm-saved">Readiness is an estimate from your checklist (40%) and your last practice score in each domain (60%), weighted like the exam.
        It is not a prediction of your result. Everything is saved in this browser only.</p>
    </div>

"""
        P['disc'] = f"""    {disclaimer(e)}

"""
        P['glance'] = f"""    <section class="cx-sec"><div class="section-head"><div><span class="kicker">The exam</span><h2 class="display">At a glance</h2></div>
      <p><a href="{e['guide']}" rel="noopener" target="_blank">{esc(e['guide_note'])}</a></p>
      <p class="ce-reviewed">Sections and weights last checked against the official guide: {CERTS_REVIEWED}</p></div>
      <dl class="cx-facts">{facts}</dl></section>

"""
        P['check'] = f"""    <section class="cx-sec" id="checklist"><div class="section-head"><div><span class="kicker">Topic-wise tracking</span><h2 class="display">Domains and topic checklist</h2></div>
      <p>The domains and weightings come from the official guide. Tick a topic when you can explain it without notes.</p></div>
      {dom_html}</section>

"""
        P['goal'] = f"""    <div class="rm-box cx-goal" id="goal"><strong>Daily goal</strong>
      <div class="qc-pills">{''.join(f'<label class="qc-pill"><input type="radio" name="cx-goal" value="{m}"><span>{m} min</span></label>' for m in (30, 60, 90))}</div>
      <p class="cx-goalnow" data-goal-now>Pick a daily study goal. Time on this site's study pages counts towards it.</p>
      <span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span></div>

"""
        P['plan'] = f"""    <section class="cx-sec" id="plan"><div class="section-head"><div><span class="kicker">15, 30 or 60 days · about an hour a day</span><h2 class="display">Daily study plan</h2></div>
      <p>Time is shared out by domain weight. Choose a length and a start date to see each day's date and today's task.</p></div>
      <div class="rm-box cx-start"><fieldset class="cx-len"><legend><strong>Plan length</strong></legend><div class="qc-pills">{len_html}</div></fieldset>
        <label for="cx-date"><strong>Start date</strong></label>
        <input type="date" id="cx-date"> <button type="button" class="btn btn-rust" data-plan-start>Start my plan</button>
        <button type="button" class="btn btn-line" data-plan-reset hidden>Reset the plan</button>
        <p class="cx-today" data-today hidden></p></div>
      {plans_html}</section>

"""
        P['practice'] = f"""    <section class="cx-sec" id="practice"><div class="section-head"><div><span class="kicker">Mock exams and domain practice</span><h2 class="display">Practice questions</h2></div>
      <p>Original questions tagged with this exam's domains. Take a timed mock, practise one domain, or retry the ones you got wrong.
        Your domain scores feed the readiness estimate above.</p></div>
      {app_html(qcfg, e['nq'], [(d, sum(1 for q in ns['QBANK'] if e['cert_name'] in q['certs'] and q['domain'] == d)) for d in sorted({q['domain'] for q in ns['QBANK'] if e['cert_name'] in q['certs']})], icon)}
      <p class="cx-fixed">Prefer a fixed order? The <a href="{e['practice']}">{e['nq']}-question practice set</a> has the same questions on one page, with the optional timer.</p></section>

"""
        P['flash'] = f"""    <section class="cx-sec" id="flashcards"><div class="section-head"><div><span class="kicker">{len(flash)} cards</span><h2 class="display">Flashcards</h2></div>
      <p>One card per checklist topic. Say the answer out loud, then flip.</p></div>
      <div class="cx-fc" data-cards="{esc(json.dumps(flash, ensure_ascii=False), quote=True)}">
        <p class="cx-fcmeta" data-fc-meta>Loading cards…</p>
        <div class="cx-card-fc" data-fc-card tabindex="0" aria-live="polite"></div>
        <div class="qc-actions"><button type="button" class="btn btn-line" data-fc="flip">Flip</button>
          <button type="button" class="btn btn-line" data-fc="again">Again</button>
          <button type="button" class="btn btn-rust" data-fc="know">I knew it</button>
          <label class="cx-fcopt"><input type="checkbox" data-fc-only> Only cards I don't know yet</label></div></div></section>

"""
        P['rev'] = f"""    <section class="cx-sec" id="revision"><div class="section-head"><div><span class="kicker">One page</span><h2 class="display">Revision notes</h2></div>
      <p>Every topic in a single sheet, for the last days before the exam.</p></div>
      <details class="rm-box cx-rev"><summary>Open the revision sheet</summary><div class="cx-revbody">{revision}</div>
        <p><button type="button" class="btn btn-line" onclick="window.print()">Print the sheet</button></p></details></section>

"""
        P['notes'] = f"""    <section class="cx-sec" id="notes"><div class="section-head"><div><span class="kicker">Only you can see these</span><h2 class="display">My notes</h2></div>
      <p>Saved in this browser and shown on My learning too.</p></div>
      <form class="rm-box cx-notes"><label for="cx-note" class="dash-muted">Add a note for this exam</label>
        <textarea id="cx-note" rows="3" maxlength="4000"></textarea>
        <button type="submit" class="btn btn-rust">Save note</button><ul class="cx-notelist" data-notes></ul></form></section>

"""
        P['day'] = f"""    <section class="cx-sec" id="exam-day"><div class="section-head"><div><span class="kicker">Before you sit it</span><h2 class="display">Exam-day revision checklist</h2></div></div>
      <ul class="rm-box cx-final">{final}</ul></section>

"""
        P['rel'] = f"""    <section class="rm-related"><div class="section-head"><div><span class="kicker">Keep going</span><h2 class="display">Related</h2></div></div>
      <p class="rm-home-all"><a class="btn btn-line" href="{e['roadmap']}">The matching learning roadmap</a> <a class="btn btn-line" href="{HUB}">All certifications</a></p>
      <div class="guides rm-hubgrid">{others}</div></section>
"""
        body = f"""
<main id="main" class="rm cx">
  <div class="container">
    {crumbs_html([('Home', ''), ('Certifications', HUB)])}
    <span class="kicker">Unofficial certification preparation</span>
    <h1 class="display">{esc(e['short'])} study plan</h1>
    <p class="rm-lede">{esc(e['intro'])}</p>
    <ul class="rm-facts">
      <li><strong>{esc(e['code'])}</strong></li>
      <li><strong>{len(e['domains'])}</strong> domains</li>
      <li><strong>15, 30 or 60</strong>-day plans</li>
      <li><strong>{e['nq']}</strong>-question mock exam</li>
      <li><strong>Free</strong>, no sign-up</li>
    </ul>

{"".join(P.values())}  </div>
</main>"""
        fam = next((f for f in (ns.get('AWS_SITE'), ns.get('DBX_SITE')) if f and e['slug'] in f.course_slugs), None)
        if fam:                                   # AWS and Databricks courses: certkit builds the home, study plan and quizzes pages
            pages += fam.cert_pages(e, P, qcfg, page)
            continue
        desc = (f'Free, unofficial {e["short"]} ({e["code"]}) preparation: 15, 30 and 60-day study plans, a checklist for every exam domain, '
                f'a timed {e["nq"]}-question mock exam, flashcards and a readiness score.')
        ld_obj = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': f'{e["short"]} study plan',
                  'description': desc, 'url': BASE_URL + page, 'inLanguage': 'en', 'isAccessibleForFree': True,
                  'learningResourceType': 'Study plan', 'educationalLevel': e['level'],
                  'teaches': [d['name'] for d in e['domains']]}
        code = '' if e['code'] in e['short'] else f' ({e["code"]})'      # no "Data Engineer Associate (Data Engineer Associate)"
        doc = head(f'{e["short"]}{code} free study plan · {SITE}', desc, page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Certifications', HUB), (e['short'], page)]))) + \
            f'\n<body data-track="{e["track"]}">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/certs.py'))

    # ------------------------------------------------------------------ hub
    more = ''.join(f'<a class="pr-card" href="{q["path"]}"><span class="lvl lvl-2">Practice set</span><strong>{esc(q["title"].split(":")[0])}</strong>'
                   f'<span>{len(q["questions"])} original scenario questions with explanations and a score per topic.</span>'
                   f'<small data-quiz-best="{q["slug"]}" data-total="{len(q["questions"])}">Not taken yet</small></a>' for q in existing_certs)
    desc = ('Free, unofficial certification preparation for AWS Solutions Architect Associate and Professional and Databricks Data Engineer '
            'Associate and Professional: 15, 30 and 60-day study plans, domain checklists, timed mock exams, flashcards and readiness tracking.')
    body = f"""
<main id="main" class="rm cx">
  <div class="container">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Certification preparation</span>
    <h1 class="display">Prepare for your next certification.</h1>
    <p class="rm-lede">Each plan follows the official exam guide's domains and weightings, with a topic checklist, 15, 30 or 60-day plans,
      timed mock exams and domain practice from original questions, flashcards, revision notes and a readiness score. Everything is free and saved in this browser.</p>
    <section class="rm-hubsec"><div class="section-head"><div><span class="kicker">{len(exams)} study plans</span><h2 class="display">Choose your exam</h2></div></div>
      <div class="guides rm-hubgrid">{''.join(card(e) for e in exams)}</div></section>
    <section class="cx-sec"><div class="section-head"><div><span class="kicker">Practice only</span><h2 class="display">More practice sets</h2></div>
      <p>Associate-level practice sets, without a study plan yet.</p></div><div class="pr-cards">{more}</div></section>
    <section class="rm-box rm-how"><h2>How this works</h2><ul>
      <li><strong>Unofficial.</strong> Plans and questions are written by MiTechShots. They are not real exam questions and we are not affiliated with AWS or Databricks.</li>
      <li><strong>Checked.</strong> Domains, weightings and exam facts were checked against each official exam guide on {ns["CERT_CHECKED"]}. Exams change: check before you book.</li>
      <li><strong>Readiness.</strong> 40% from your checklist and 60% from your latest practice score in each domain, weighted like the exam.</li>
      <li><strong>Private.</strong> Progress stays in this browser. No account is needed.</li>
    </ul></section>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MiTechShots certification preparation',
              'url': BASE_URL + HUB, 'numberOfItems': len(exams),
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': e['short'], 'url': BASE_URL + cert_url(e)}
                                  for i, e in enumerate(exams)]}
    doc = head(f'Certification preparation: AWS and Databricks, free · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Certifications', HUB)]))) + \
        f'\n<body data-track="cloud">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/certs.py'))

    catalog = [dict(spec(e), title=e['short'], url=cert_url(e)) for e in exams]
    return pages, catalog


CERT_JS = r'''
/* certification preparation: readiness, topic checklist and daily plan (saved in this browser) */
(function () {
  var P = window.MT_P;
  if (!P) return;
  function label(p) { return p >= 80 ? 'Looking ready' : p >= 65 ? 'Nearly ready' : p >= 40 ? 'Building up' : 'Early days'; }
  function spec(el) { try { return JSON.parse(el.getAttribute('data-cert')); } catch (e) { return null; } }
  // cards on the hub and the related lists
  Array.prototype.forEach.call(document.querySelectorAll('.cx-card'), function (a) {
    var s = spec(a); if (!s) return;
    var r = P.certReady(s);
    a.querySelector('.dash-track span').style.width = r.pct + '%';
    a.querySelector('[data-cx-status]').textContent = r.started ? 'Readiness ' + r.pct + '% · ' + label(r.pct) : 'Not started';
    if (r.started) a.classList.add('is-started');
  });
  var box = document.querySelector('.cx-ready') || document.querySelector('[data-cert-page]');   // course pages split across several URLs
  if (!box) return;
  var hasReady = box.classList.contains('cx-ready');
  var S = spec(box), slug = S.slug;
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parse(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function fmt(d) { return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }); }
  var dateIn = document.getElementById('cx-date'), startBtn = document.querySelector('[data-plan-start]'),
      resetBtn = document.querySelector('[data-plan-reset]'), todayP = document.querySelector('[data-today]');
  var esc = function (t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; };

  function planKey(c) {   // the chosen plan length; a plan started before the options existed keeps its original days
    var k = c.len || (Object.keys(c.plan).some(function (x) { return x.indexOf('-') < 0; }) ? 'legacy' : '30');
    return document.querySelector('.cx-plan[data-len="' + k + '"]') ? k : '30';
  }
  var planBox;
  function paint() {
    var c = P.cert(slug), r = P.certReady(S), key = planKey(c);
    Array.prototype.forEach.call(document.querySelectorAll('.cx-plan'), function (el) { el.hidden = el.getAttribute('data-len') !== key; });
    planBox = document.querySelector('.cx-plan[data-len="' + key + '"]');
    var radio = document.querySelector('input[name=cx-len][value="' + key + '"]'); if (radio) radio.checked = true;
    // readiness
    if (hasReady) {
    box.querySelector('[data-ready-pct]').textContent = r.pct + '%';
    box.querySelector('[data-ready-label]').textContent = '· ' + label(r.pct);
    var tr = box.querySelector('.dash-track'); tr.setAttribute('aria-valuenow', String(r.pct)); tr.firstChild.style.width = r.pct + '%';
    box.querySelector('[data-ready-doms]').innerHTML = r.domains.map(function (d) {
      var p = Math.round(100 * d.score);
      return '<li><span class="cx-dtop"><strong>' + esc(d.name) + '</strong><small>' + d.w + '% of exam · checklist ' + d.ticked + '/' + d.n +
        ' · practice ' + (d.quiz === null ? 'not taken' : Math.round(100 * d.quiz) + '%') + '</small></span>' +
        '<span class="dash-track" aria-hidden="true"><span style="width: ' + p + '%"></span></span></li>';
    }).join('');
    }
    // weakest domains for the final-week days (lowest score, ties broken by weight)
    var weak = r.domains.slice().sort(function (a, b) { return a.score - b.score || b.w - a.w; });
    Array.prototype.forEach.call(document.querySelectorAll('[data-weak]'), function (el) {
      var w = weak[+el.getAttribute('data-weak')];
      if (w) el.textContent = (r.taken ? 'Right now that is ' : 'Until you take the practice set, this is the domain with the fewest ticks: ') + w.name + '.';
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-dom]'), function (el) {
      var d = r.domains.filter(function (x) { return x.name === el.getAttribute('data-dom'); })[0];
      if (d) el.textContent = d.ticked + ' of ' + d.n + ' topics ticked';
    });
    // ticks
    Array.prototype.forEach.call(document.querySelectorAll('[data-chk]'), function (i) { i.checked = !!c.chk[i.getAttribute('data-chk')]; i.closest('li').classList.toggle('is-done', i.checked); });
    Array.prototype.forEach.call(document.querySelectorAll('[data-plan]'), function (i) { i.checked = !!c.plan[i.getAttribute('data-plan')]; i.closest('li').classList.toggle('is-done', i.checked); });
    // plan dates and today
    if (!planBox || !dateIn) return;
    var start = c.start && parse(c.start), now = new Date(); now.setHours(0, 0, 0, 0);
    var todayN = start ? Math.floor((now - start) / 86400000) + 1 : 0;
    dateIn.value = c.start || iso(now);
    startBtn.textContent = c.start ? 'Change the start date' : 'Start my plan';
    resetBtn.hidden = !c.start;
    Array.prototype.forEach.call(document.querySelectorAll('.cx-day.is-today'), function (li) { li.classList.remove('is-today'); li.removeAttribute('id'); });
    Array.prototype.forEach.call(planBox.querySelectorAll('.cx-day'), function (li) {
      var n = +li.getAttribute('data-day'), em = li.querySelector('.cx-date');
      if (start) { var dt = new Date(start.getTime()); dt.setDate(dt.getDate() + n - 1); em.textContent = 'Day ' + n + ' · ' + fmt(dt); }
      else em.textContent = 'Day ' + n;
      li.classList.toggle('is-today', n === todayN);
    });
    Array.prototype.forEach.call(planBox.querySelectorAll('.cx-week'), function (w) {
      var all = w.querySelectorAll('[data-plan]'), done = w.querySelectorAll('[data-plan]:checked').length;
      w.querySelector('[data-weekcount]').textContent = done + ' of ' + all.length + ' done';
      w.classList.toggle('is-done', all.length > 0 && done === all.length);
    });
    var total = planBox.querySelectorAll('.cx-day').length;
    if (start) {
      var t = planBox.querySelector('.cx-day.is-today');
      todayP.hidden = false;
      todayP.innerHTML = t ? 'Today is day ' + todayN + ' of ' + total + ': <a href="' + location.pathname + '#plan-today">' + esc(t.querySelector('strong').textContent) + '</a>' :
        todayN < 1 ? 'Your plan starts on ' + fmt(start) + '.' : 'Your ' + total + '-day plan has finished. Keep revising with the practice set.';
    } else todayP.hidden = true;
  }
  function openToday() {
    var t = planBox && planBox.querySelector('.cx-day.is-today');
    if (!t) return;
    var w = t.closest('details'); if (w) w.open = true;
    t.id = 'plan-today';
  }
  document.addEventListener('change', function (e) {
    var i = e.target;
    if (i.hasAttribute('data-chk')) P.certTick(slug, 'chk', i.getAttribute('data-chk'), i.checked);
    else if (i.hasAttribute('data-plan')) P.certTick(slug, 'plan', i.getAttribute('data-plan'), i.checked);
    else if (i.name === 'cx-len') { P.certSet(slug, 'len', i.value); paint(); openToday(); return; }
    else if (i.name === 'cx-goal') { P.certSet(slug, 'goal', +i.value); goal(); return; }
    else return;
    paint();
  });
  if (startBtn) startBtn.addEventListener('click', function () { if (dateIn.value) { P.certStart(slug, dateIn.value); paint(); openToday(); } });
  if (resetBtn) resetBtn.addEventListener('click', function () {
    if (window.confirm('Clear the start date and the ticked plan days? Your topic checklist is kept.')) { P.certStart(slug, null); paint(); }
  });
  // daily goal: minutes of study today (counted on study pages) against the chosen goal
  function goal() {
    var g = P.cert(slug).goal, box = document.querySelector('.cx-goal'); if (!box) return;
    var mins = Math.round(((P.data().time || {})[P.day()] || 0) / 60);
    Array.prototype.forEach.call(box.querySelectorAll('input[name=cx-goal]'), function (i) { i.checked = +i.value === g; });
    box.querySelector('[data-goal-now]').textContent = g ? 'Today: ' + mins + ' of ' + g + ' minutes' + (mins >= g ? '. Goal met, well done.' : '.') :
      'Pick a daily study goal. Time on this site\'s study pages counts towards it (today so far: ' + mins + ' min).';
    box.querySelector('.dash-track span').style.width = (g ? Math.min(100, Math.round(100 * mins / g)) : 0) + '%';
  }
  // flashcards
  var fc = document.querySelector('.cx-fc');
  if (fc) {
    var cards = JSON.parse(fc.getAttribute('data-cards')), order = cards.map(function (_, i) { return i; }), at = 0, flipped = false;
    var cardEl = fc.querySelector('[data-fc-card]'), only = fc.querySelector('[data-fc-only]');
    var deck = function () {
      var known = P.cert(slug).fc;
      return order.filter(function (i) { return !only.checked || !known[cards[i].id]; });
    };
    var draw = function () {
      var d = deck(), known = P.cert(slug).fc, nk = cards.filter(function (c) { return known[c.id]; }).length;
      fc.querySelector('[data-fc-meta]').textContent = nk + ' of ' + cards.length + ' cards known' + (d.length ? ' · card ' + (at % d.length + 1) + ' of ' + d.length : '');
      if (!d.length) { cardEl.innerHTML = '<p><strong>You know every card.</strong> Untick the filter to go through them again.</p>'; return; }
      var c = cards[d[at % d.length]];
      cardEl.innerHTML = '<small>' + esc(c.d) + '</small>' + (flipped ? '<p>' + esc(c.k) + '</p>' : '<strong>' + esc(c.t) + '</strong><span class="cx-fchint">Flip to check your answer</span>');
      cardEl.classList.toggle('is-back', flipped);
    };
    for (var i = order.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t0 = order[i]; order[i] = order[j]; order[j] = t0; }
    fc.addEventListener('click', function (e) {
      var b = e.target.closest('[data-fc]'), act = b ? b.getAttribute('data-fc') : (e.target.closest('[data-fc-card]') ? 'flip' : null);
      if (!act) return;
      var d = deck(); if (!d.length) return;
      if (act === 'flip') { flipped = !flipped; }
      else { P.certCard(slug, cards[d[at % d.length]].id, act === 'know'); flipped = false; if (act === 'again' || !only.checked) at++; }
      draw();
    });
    cardEl.addEventListener('keydown', function (e) { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); flipped = !flipped; draw(); } });
    only.addEventListener('change', function () { at = 0; flipped = false; draw(); });
    draw();
  }
  // personal notes for this exam (shared with the My learning notes)
  var nf = document.querySelector('.cx-notes');
  if (nf) {
    var here = location.pathname.replace(/^\//, ''), title = (document.querySelector('h1') || {}).textContent || '';
    var listNotes = function () {
      var ns = (P.data().notes || []).filter(function (n) { return n.url === here; });
      nf.querySelector('[data-notes]').innerHTML = ns.map(function (n) {
        return '<li><p>' + esc(n.text) + '</p><small>' + new Date(n.ts).toLocaleDateString('en-GB') + '</small> <button type="button" data-del="' + esc(n.id) + '">Delete</button></li>';
      }).join('');
    };
    nf.addEventListener('submit', function (e) {
      e.preventDefault();
      var ta = nf.querySelector('textarea'); if (!ta.value.trim()) return;
      P.addNote(ta.value.trim(), { url: here, title: title }); ta.value = ''; listNotes();
    });
    nf.addEventListener('click', function (e) { var b = e.target.closest('[data-del]'); if (b) { P.delNote(b.getAttribute('data-del')); listNotes(); } });
    listNotes();
  }
  goal();
  paint();
  openToday();
  if (location.hash === '#plan-today') { var t = document.getElementById('plan-today'); if (t) t.scrollIntoView(); }
})();
'''

CERT_CSS = r'''
.cx-goal { margin: 22px 0 0; display: grid; gap: 10px; }
.cx-goal .qc-pills { margin: 2px 0; }
.cx-goalnow { margin: 0; color: var(--muted); font-size: 15px; }
.cx-len { border: 0; padding: 0; margin: 0 0 14px; }
.cx-len legend { margin-bottom: 8px; }
.cx .qc { margin: 18px 0 0; }
.cx-fixed { font-size: 15px; color: var(--muted); }
.cx-fc { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px 24px; }
.cx-fcmeta { margin: 0 0 12px; color: var(--muted); font-size: 14px; }
.cx-card-fc { min-height: 170px; display: flex; flex-direction: column; justify-content: center; gap: 8px; padding: 24px; margin: 0 0 16px;
  border-radius: 18px; background: var(--cream); border: 1.5px solid var(--line); cursor: pointer; }
.cx-card-fc:focus-visible { outline: 2px solid var(--rust); outline-offset: 2px; }
.cx-card-fc small { font-weight: 700; font-size: 12px; letter-spacing: .12em; text-transform: uppercase; color: var(--rust); }
.cx-card-fc strong { font-family: var(--serif); font-size: 26px; line-height: 1.2; }
.cx-card-fc p { margin: 0; font-size: 17px; }
.cx-card-fc.is-back { background: var(--tint, #f6e1d5); }
.cx-fchint { font-size: 14px; color: var(--muted); }
.cx-fcopt { font-size: 15px; display: inline-flex; gap: 6px; align-items: center; }
.cx-rev summary { cursor: pointer; font-weight: 700; }
.cx-revbody h3 { font-family: var(--serif); font-size: 21px; margin: 20px 0 6px; }
.cx-revbody h3 small { font-family: var(--sans); font-size: 13px; color: var(--muted); }
.cx-revbody dt { font-weight: 700; margin-top: 8px; }
.cx-revbody dd { margin: 2px 0 0; color: var(--muted); font-size: 15.5px; }
.cx-notes { display: grid; gap: 10px; }
.cx-notes textarea { font: inherit; font-size: 16px; padding: 12px; border-radius: 12px; border: 1.5px solid var(--line); background: var(--cream); color: var(--ink); }
.cx-notes .btn { justify-self: start; border: 0; cursor: pointer; font-family: inherit; }
.cx-notelist { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.cx-notelist li { background: var(--cream); border-radius: 12px; padding: 10px 14px; }
.cx-notelist p { margin: 0 0 4px; white-space: pre-wrap; }
.cx-notelist button { background: none; border: 0; color: var(--rust); font: 700 13px var(--sans); cursor: pointer; }
@media print {
  .site-header, .site-footer, .cx-ready, .qz-disclaimer, .cx-sec:not(#revision), .rm-facts, .crumbs, .rm-related, .cx-goal { display: none !important; }
  .cx-rev > summary, .cx-rev .btn { display: none; }
}

/* certification preparation (shared tokens only) */
.cx-ready { max-width: 860px; }
.cx-doms { list-style: none; margin: 16px 0 0; padding: 0; display: grid; gap: 12px; }
.cx-dtop { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 12px; margin-bottom: 6px; font-size: 14.5px; }
.cx-dtop small { color: var(--muted); }
.cx-doms .dash-track { height: 8px; }
.cx .qz-disclaimer { max-width: 860px; margin-top: 22px; }
.cx-sec { margin-top: 52px; }
.cx-facts { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; margin: 0; }
.cx-facts div { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); padding: 16px 20px; }
.cx-facts dt { font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.cx-facts dd { margin: 6px 0 0; }
.cx-dom { margin-top: 34px; }
.cx-dom h3 { font-size: clamp(24px, 2.2vw, 30px); line-height: 1.1; margin: 8px 0 0; }
.cx-dommeta { margin: 0; }
.cx-items, .cx-days, .cx-final { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
.cx-item { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); padding: 18px 22px; scroll-margin-top: 96px; border-left: 6px solid var(--tile); }
.cx-item.is-done { border-left-color: var(--olive); }
.cx-tick { display: flex; gap: 14px; align-items: flex-start; cursor: pointer; }
.cx-tick input { flex-shrink: 0; width: 22px; height: 22px; margin: 2px 0 0; accent-color: var(--olive); cursor: pointer; }
.cx-tick span { display: grid; gap: 4px; }
.cx-tick strong { font-size: 17.5px; line-height: 1.3; }
.cx-tick small { color: var(--muted); font-size: 15px; line-height: 1.5; }
.is-done > .cx-tick strong { text-decoration: line-through; text-decoration-color: var(--olive); }
.cx-links { display: flex; gap: 10px; margin: 12px 0 0 36px; font-size: 14.5px; }
.cx-links > span { font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); padding-top: 2px; }
.cx-links ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
.cx-links small { display: block; color: var(--muted); font-size: 12.5px; }
.cx-start { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; margin-bottom: 18px; }
.cx-start input[type=date] { font: 600 15px var(--sans); padding: 10px 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--cream); color: var(--ink); }
.cx-start [hidden] { display: none !important; }
.cx-today { flex-basis: 100%; margin: 4px 0 0; font-weight: 600; }
.cx-week.ge-stage { padding: 0; margin-bottom: 12px; overflow: hidden; }
.cx-week > summary { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 16px 22px; cursor: pointer;
  font-family: var(--serif); font-weight: 800; font-size: 21px; color: var(--ge-ink); }
.cx-wt { display: inline-flex; align-items: center; gap: 10px; }
.cx-week > summary small { font: 600 13.5px var(--sans); color: var(--ge-ink); opacity: .8; text-align: right; }
.cx-week .cx-day { border-top-color: color-mix(in srgb, var(--ge-ink) 14%, transparent); }
.cx-days { padding: 0 22px 18px; gap: 0; }
.cx-day { padding: 14px 0; border-top: 1px solid var(--line); scroll-margin-top: 96px; }
.cx-day.is-today { background: var(--tint); margin: 0 -22px; padding: 14px 22px; border-radius: 12px; border-top-color: transparent; }
.cx-date { font-style: normal; font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.cx-day .cx-tick strong { font-size: 16.5px; }
.cx-day .cx-tick small { font-size: 14.5px; }
.cx-act { margin: 6px 0 0 36px; font-size: 14.5px; }
.cx-final { padding: 20px 24px; }
.cx-card em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); }
.cx-card .dash-track { height: 8px; }
.cx-card.is-started em { color: var(--rust); }
@media (max-width: 600px) { .cx-item { padding: 16px; } .cx-links, .cx-act { margin-left: 0; flex-direction: column; gap: 6px; }
  .cx-week > summary { padding: 14px 16px; font-size: 19px; } .cx-days { padding: 0 16px 14px; } .cx-day.is-today { margin: 0 -16px; padding: 14px 16px; } }
'''
