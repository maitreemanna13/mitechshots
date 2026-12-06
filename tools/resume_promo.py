"""ResumeBuilderPromo: a small, contextual MiResumeBuilder banner at the end of public pages.

Settings live in CONFIG below: change them and rebuild (there is no admin back end on this static site).
The banner is drawn by JavaScript after the "Was this helpful? / Share" block, so it never sits inside the content,
and on quiz pages it appears only with the result, after the quiz is finished.

Claims were checked against miresumebuilder.com (FAQ and pricing pages, 5 December 2026):
  - templates, unlimited edits, PDF and Word downloads (free sign-in to download) and the ATS checker are free;
  - the ATS check and keyword match run in the browser and are unlimited;
  - AI rewrites use credits: 5 free a day when signed in, 3 without an account. So the banner never says "unlimited AI".
Analytics: GoatCounter events with the public page key only (promo/view/..., promo/click/...).
"""
import json

CONFIG = {
    'enabled': True,                       # global switch
    # page types (share.py kinds) that show the banner; 'quiz' = only on the result, after the quiz is finished
    'kinds': {'guide': True, 'topic': True, 'roadmap': True, 'cert': True, 'quiz': True, 'challenge': True,
              'question': True, 'exercise': True, 'calculator': True, 'hub': True, 'home': True,
              'dailyq': True, 'post': True},       # dailyq (Daily Tech Shot day page) = with the result only, like quiz
    'base': 'https://www.miresumebuilder.com',
    'primary': {'text': 'Build Your Resume for Free', 'path': '/build'},
    'secondary': {'text': 'Check Your ATS Compatibility', 'path': '/ats-resume-checker'},
    'description': 'Turn your technical expertise into a professional, ATS-friendly resume with MiResumeBuilder.',
    'benefits': [
        '41 templates, unlimited edits and free PDF and Word downloads',
        'Unlimited ATS checks and job-keyword matching, run in your browser',
        'AI suggestions to sharpen your wording, with free daily credits',
    ],
    'byline': 'From the creator of MiTechShots.',
    'preview_img': '',                     # optional image URL for the resume preview; empty = built-in drawing
    'headline_default': "You've built your skills. Now build your resume.",
    # first match wins: (page type or technology, headline)
    'headlines': [
        ('kind:quiz', 'Scored well? Put those skills on your resume.'),
        ('kind:roadmap', 'Your next career milestone starts with a great resume.'),
        ('kind:cert', 'Showcase your certifications and technical skills.'),
        ('kind:question', 'Ready for your next interview? Upgrade your resume.'),
        ('interview', 'Ready for your next interview? Upgrade your resume.'),
        ('tech:PySpark', 'Turn your Spark expertise into a job-ready resume.'),
        ('tech:Apache Spark', 'Turn your Spark expertise into a job-ready resume.'),
        ('tech:SQL', 'Showcase your SQL skills with a professional resume.'),
        ('tech:Databricks', 'Highlight your Databricks expertise to recruiters.'),
        ('tech:Open table formats', 'Highlight your lakehouse expertise to recruiters.'),
        ('tech:AWS', 'Build a resume that showcases your cloud expertise.'),
        ('tech:Cloud', 'Build a resume that showcases your cloud expertise.'),
        ('tech:Data architecture', 'Build a resume that reflects your architectural expertise.'),
        ('tech:Python', 'Showcase your Python skills with a professional resume.'),
        ('tech:Generative AI', 'Show recruiters the AI work you can really do.'),
        ('tech:Streaming', 'Turn your streaming experience into a job-ready resume.'),
    ],
    'footer': 'Create professional resumes and check ATS compatibility.',
}

# MiResumeBuilder brand (its own CSS tokens): plum #702d55, rose #a45380, blush #f5dce6 / #fbeef4
CSS = r'''
/* MiResumeBuilder promotion (resume_promo.py) */
.rp { display: grid; grid-template-columns: 1fr 168px; gap: 28px; align-items: center; margin: 22px 0 8px; padding: 24px 28px;
  background: var(--paper, #fcf8f2); border: 1px solid var(--line, #e3d3bd); border-left: 5px solid #a45380; border-radius: var(--radius, 22px);
  font-family: var(--sans, 'DM Sans', system-ui, sans-serif); color: var(--ink, #2f2619); }
.rp-brand { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin-bottom: 8px; }
.rp-logo { font: 800 17px var(--serif, 'Fraunces', Georgia, serif); color: #702d55; letter-spacing: -.01em; }
.rp-logo b { color: #a45380; font-weight: 800; }
.rp-by { font-size: 12.5px; font-weight: 700; color: #702d55; background: #fbeef4; border-radius: 999px; padding: 3px 10px; }
.rp .rp-h { font: 800 24px/1.2 var(--serif, 'Fraunces', Georgia, serif); margin: 0 0 6px; color: var(--ink, #2f2619); }
.rp p { margin: 0 0 10px; color: var(--muted, #66594a); font-size: 15.5px; }
.rp ul { margin: 0 0 16px; padding: 0; list-style: none; display: grid; gap: 4px; font-size: 14.5px; }
.rp li { padding-left: 22px; position: relative; }
.rp li::before { content: ''; position: absolute; left: 3px; top: 6px; width: 9px; height: 5px; border: solid #a45380; border-width: 0 0 2px 2px; transform: rotate(-45deg); }
.rp-acts { display: flex; flex-wrap: wrap; gap: 10px; }
.rp-cta { display: inline-flex; align-items: center; box-sizing: border-box; height: 42px; padding: 0 18px; border-radius: 999px; border: 2px solid #702d55;
  font: 700 14.5px var(--sans, 'DM Sans', system-ui, sans-serif); text-decoration: none; }
.rp-cta.rp-1 { background: #702d55; color: #fff; }
.rp-cta.rp-1:hover, .rp-cta.rp-1:focus-visible { background: #5c2446; border-color: #5c2446; color: #fff; }
.rp-cta.rp-2 { background: transparent; color: #702d55; }
.rp-cta.rp-2:hover, .rp-cta.rp-2:focus-visible { background: #fbeef4; }
.rp-cta:focus-visible { outline: 3px solid #a45380; outline-offset: 2px; }
.rp-note { display: block; margin-top: 10px; font-size: 12.5px; color: var(--muted, #66594a); }
/* resume preview: fixed size, so nothing moves when it appears */
.rp-pv { width: 168px; height: 218px; border-radius: 10px; background: #fff; border: 1px solid #ecc4d5; box-shadow: 0 10px 26px rgba(112,45,85,.14);
  padding: 14px 13px; box-sizing: border-box; transform: rotate(2deg); overflow: hidden; }
.rp-pv img { display: block; width: 100%; height: 100%; object-fit: cover; }
.rp-pv i { display: block; height: 6px; border-radius: 3px; background: #ecc4d5; margin-bottom: 6px; }
.rp-pv .h { height: 11px; width: 70%; background: #702d55; }
.rp-pv .s { width: 45%; background: #a45380; margin-bottom: 12px; }
.rp-pv .t { width: 38%; height: 5px; background: #702d55; margin-top: 10px; }
.rp-pv .w { width: 92%; } .rp-pv .m { width: 76%; } .rp-pv .n { width: 58%; }
@media (max-width: 640px) { .rp { grid-template-columns: 1fr; padding: 20px 18px; } .rp-pv { display: none; } .rp .rp-h { font-size: 21px; } }
@media print { .rp { display: none !important; } }
'''

JS = r'''
/* ResumeBuilderPromo (resume_promo.py): after the share block, or with a quiz result; public page key only in analytics */
(function () {
  var C = __RP_CONFIG__;
  if (!C.enabled || window.MTResumePromo) return;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function info() {
    var m = document.querySelector('meta[name="mt-share"]');
    if (!m) return null;
    try { return JSON.parse(m.getAttribute('content')); } catch (e) { return null; }
  }
  function headline(d) {
    var title = (document.title || '').toLowerCase();
    for (var i = 0; i < C.headlines.length; i++) {
      var k = C.headlines[i][0];
      if ((k.indexOf('kind:') === 0 && d.k === k.slice(5)) || (k.indexOf('tech:') === 0 && d.c === k.slice(5)) ||
          (k.indexOf(':') < 0 && title.indexOf(k) >= 0)) return C.headlines[i][1];
    }
    return C.headline_default;
  }
  function slug(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function link(path, d, where) {
    return C.base + path + '?utm_source=mitechshots&utm_medium=referral&utm_campaign=resume_builder&utm_content=' +
      encodeURIComponent((d.p || 'page').replace(/-/g, '_')) + (where ? '&utm_term=' + where : '');
  }
  function count(path) {
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) { try { window.goatcounter.count({ path: path, title: path, event: true }); } catch (e) {} }
      else if (tries++ < 20) setTimeout(go, 500);
    })();
  }
  function build(d, where) {
    var tag = d.k + '/' + slug(d.c) + '/' + (d.p || 'page');
    var el = document.createElement('aside');
    el.className = 'rp';
    el.setAttribute('aria-label', 'MiResumeBuilder, a free resume builder from the creator of MiTechShots');
    el.innerHTML = '<div><div class="rp-brand"><span class="rp-logo">MiResume<b>Builder</b></span><span class="rp-by">' + esc(C.byline) + '</span></div>' +
      '<div class="rp-h" role="heading" aria-level="2">' + esc(headline(d)) + '</div><p>' + esc(C.description) + '</p>' +
      '<ul>' + C.benefits.map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') + '</ul>' +
      '<div class="rp-acts"><a class="rp-cta rp-1" data-rp="build" href="' + esc(link(C.primary.path, d, where)) + '" target="_blank" rel="noopener">' + esc(C.primary.text) + '</a>' +
      '<a class="rp-cta rp-2" data-rp="ats" href="' + esc(link(C.secondary.path, d, where)) + '" target="_blank" rel="noopener">' + esc(C.secondary.text) + '</a></div>' +
      '<small class="rp-note">Opens miresumebuilder.com in a new tab. Free to use; downloads need a free sign-in, and AI suggestions use free daily credits.</small></div>' +
      '<div class="rp-pv" aria-hidden="true">' + (C.preview_img ? '<img src="' + esc(C.preview_img) + '" alt="" loading="lazy" width="168" height="218">' :
        '<i class="h"></i><i class="s"></i><i class="w"></i><i class="m"></i><i class="t"></i><i class="w"></i><i class="n"></i><i class="m"></i><i class="t"></i><i class="w"></i><i class="m"></i><i class="w"></i><i class="n"></i>') + '</div>';
    el.addEventListener('click', function (e) {
      var a = e.target.closest('[data-rp]');
      if (a) { count('promo/click/' + a.getAttribute('data-rp') + '/' + tag); try { if (window.MTA) window.MTA.track('resume'); } catch (e2) {} }
    });
    // an impression = at least half the banner on screen, once per page view
    var seen = false;
    function view() { if (!seen) { seen = true; count('promo/view/' + tag); } }
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.isIntersecting) { view(); io.disconnect(); } }); }, { threshold: 0.5 });
      io.observe(el);
    }
    return el;
  }
  function placeEnd() {
    var d = info();
    if (!d || !C.kinds[d.k] || d.k === 'quiz' || d.k === 'dailyq' || document.querySelector('.rp')) return;
    var end = document.querySelector('.sh-end');
    if (end) end.parentNode.insertBefore(build(d, 'page_end'), end.nextSibling);
  }
  // quizzes: shown with the result only (build_quizzes.py and build_practice.py fire mt:quiz-result)
  document.addEventListener('mt:quiz-result', function (e) {
    var d = info();
    if (!d || !C.kinds.quiz || !e.detail || !e.detail.el) return;
    var old = document.querySelector('.rp');
    if (old && (d.k === 'quiz' || d.k === 'dailyq')) old.remove();
    if (document.querySelector('.rp')) return;
    e.detail.el.appendChild(build({ k: 'quiz', c: d.c, p: d.p }, 'quiz_result'));
  });
  window.MTResumePromo = { build: build };
  function start() { placeEnd(); [700, 1500, 3300, 6300].forEach(function (t) { setTimeout(placeEnd, t); }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
'''


def js():
    cfg = dict(CONFIG)
    cfg.pop('footer', None)
    return JS.replace('__RP_CONFIG__', json.dumps(cfg, ensure_ascii=False, separators=(',', ':')))


def footer_html():
    if not CONFIG['enabled']:
        return ''
    u = CONFIG['base'] + '/?utm_source=mitechshots&utm_medium=referral&utm_campaign=resume_builder&utm_content=footer'
    return (f'<div class="ft-products"><h4>Our products</h4><p><a href="{u}" target="_blank" rel="noopener">MiResumeBuilder</a>'
            f' — {CONFIG["footer"]}</p></div>')


FOOTER_CSS = '''
.ft-products { margin-top: 28px; padding-top: 20px; border-top: 1px solid var(--line); }
.ft-products h4 { margin: 0 0 6px; }
.ft-products p { margin: 0; color: var(--muted); font-size: 15px; }
.ft-products a { font-weight: 700; color: #702d55; }
'''
