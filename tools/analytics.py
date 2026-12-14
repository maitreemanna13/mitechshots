"""Readership analytics for MiTechShots: page views, engaged reads, public engagement counts, Trending, optional GA4.

The counts live in the feedback Worker's D1 database (tools/feedback-worker, src/analytics.js); this browser never holds the
source of truth. What the page does:

  - one "view" when the page is first actually visible (not when a card for it appears on another page);
  - an "engaged read" once the reader has been active for READ_SECS seconds AND scrolled READ_DEPTH percent of the content
    (lower for short pages and Tech Shot insights); time only runs while the tab is visible and the reader was active in the
    last minute. It is a signal of attention, not proof that anyone read or understood the whole page;
  - an "end" summary (active seconds, furthest scroll) when the reader leaves, sent with navigator.sendBeacon;
  - learning actions (share clicks, bookmarks, quiz attempts, roadmap starts, MiResumeBuilder clicks) via window.MTA.track.

Events are queued and sent together (at most one request every few seconds, and one when the page is hidden), as text/plain
so the browser needs no CORS preflight. Nothing is sent for automated browsers, Do Not Track / Global Privacy Control, or a
browser that opted out (localStorage mt_noanalytics = 1, set on /privacy/ or by an administrator on /admin/).
"""
import json
import os

READ_SECS, READ_DEPTH = 30, 60           # engaged read thresholds for a normal article (configurable here)
SHORT_SECS, SHORT_DEPTH = 12, 50         # short pages (under SHORT_MINS minutes) and Tech Shot insights
SHORT_MINS = 3
# Google Analytics 4: empty = off. Set the measurement id (G-XXXXXXXXXX) here or with MT_GA4_ID when building.
GA4_ID = os.environ.get('MT_GA4_ID', '').strip()

ANALYTICS_CSS = r'''
.mt-eng { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px; margin: 6px 0 12px; color: var(--muted, #66594a);
  font: 600 13.5px/1.4 'DM Sans', system-ui, sans-serif; letter-spacing: 0; text-transform: none; }
.mt-eng[hidden] { display: none; }
.mt-eng span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
.mt-eng svg { width: 15px; height: 15px; flex: none; opacity: .8; }
#mt-meta .mt-eng { display: inline-flex; margin: 0 0 0 14px; vertical-align: middle; }
.ts-meta .mt-eng { display: inline-flex; margin: 0 0 0 12px; }
.tr-list { list-style: none; counter-reset: tr; margin: 0; padding: 0; display: grid; gap: 8px; }
.tr-list li { counter-increment: tr; }
.tr-list a { display: grid; grid-template-columns: 34px 1fr auto; align-items: center; gap: 4px 14px; padding: 12px 16px; background: var(--paper, #fcf8f2);
  border: 1px solid var(--line, #e3d3bd); border-radius: 14px; color: var(--ink, #2f2619); text-decoration: none; }
.tr-list a::before { content: counter(tr); font: 700 20px/1 var(--serif, Georgia, serif); color: var(--rust, #a9471f); grid-row: span 2; }
.tr-list a:hover strong, .tr-list a:focus-visible strong { color: var(--rust, #a9471f); text-decoration: underline; }
.tr-list small { color: var(--rust, #a9471f); font-weight: 700; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; }
.tr-list strong { grid-column: 2; font-size: 16.5px; line-height: 1.35; }
.tr-list .mt-eng { grid-column: 3; grid-row: 1 / span 2; margin: 0; justify-content: flex-end; }
.tr-box { margin: 0 0 36px; }
.tr-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 4px 12px; margin: 0 0 12px; }
.tr-head h3 { margin: 0; font-size: 22px; }
.tr-head p { margin: 0; color: var(--muted, #66594a); font-size: 13.5px; }
@media (max-width: 600px) { .tr-list a { grid-template-columns: 28px 1fr; } .tr-list .mt-eng { grid-column: 2; grid-row: auto; justify-content: flex-start; } }
.mt-consent { position: fixed; left: 16px; right: 16px; bottom: 16px; z-index: 60; max-width: 560px; margin: 0 auto; background: var(--paper, #fcf8f2);
  color: var(--ink, #2f2619); border: 1px solid var(--line, #e3d3bd); border-radius: 16px; box-shadow: 0 10px 30px rgba(43,33,23,.18); padding: 16px 18px;
  font: 15px/1.5 'DM Sans', system-ui, sans-serif; }
.mt-consent p { margin: 0 0 10px; }
.mt-consent a { color: var(--rust, #a9471f); }
.mt-consent .acts { display: flex; gap: 8px; flex-wrap: wrap; }
.mt-consent button { min-height: 40px; padding: 0 16px; border-radius: 999px; font: 700 14px 'DM Sans', system-ui, sans-serif; cursor: pointer;
  border: 1.5px solid var(--rust, #a9471f); background: transparent; color: var(--rust, #a9471f); }
.mt-consent button.yes { background: var(--rust, #a9471f); color: var(--on-accent, #fff); }
@media print { .mt-eng, .mt-consent { display: none !important; } }
'''

ANALYTICS_JS = r'''
/* readership analytics: views, engaged reads, public counts, Trending (tools/analytics.py) */
(function () {
  if (window.MTA) return;
  var API = '__MT_FEEDBACK_API__', GA4 = '__MT_GA4__';
  var CFG = { secs: __READ_SECS__, depth: __READ_DEPTH__, shortSecs: __SHORT_SECS__, shortDepth: __SHORT_DEPTH__, shortMins: __SHORT_MINS__ };
  var READING = { guide: 1, post: 1, dailyq: 1, question: 1, challenge: 1, roadmap: 1, cert: 1, exercise: 1 };
  var SHOWN = { guide: 1, post: 1, dailyq: 1, question: 1, challenge: 1, roadmap: 1, cert: 1, exercise: 1, quiz: 1 };
  var GA_NAMES = { view: 'article_view', read: 'article_engaged_read', share: 'article_share_click', like: 'article_like',
                   bookmark: 'article_bookmark', quiz_done: 'quiz_completed', roadmap: 'roadmap_started', resume: 'resume_builder_click' };

  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} return null; }
  function meta(n, prop) { var m = document.querySelector('meta[' + (prop ? 'property' : 'name') + '="' + n + '"]'); return m ? m.getAttribute('content') : ''; }
  function rid(n) {
    var a = new Uint8Array(n || 16); (window.crypto || window.msCrypto).getRandomValues(a);
    return btoa(String.fromCharCode.apply(null, a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  // the content id of a page address, the same rule as tools/share.py key_for()
  function idFor(u) {
    var p; try { p = decodeURIComponent(String(u || '').replace(/^https?:\/\/[^\/]+\//, '').split('#')[0].split('?')[0]); } catch (e) { p = String(u || ''); }
    p = p.replace(/(^|\/)index\.html$/, '').replace(/\.html$/, '').replace(/^\/+|\/+$/g, '');
    var k = p.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'home';
    return k === 'home' ? 'homepage' : k;
  }

  // ---- this page
  var page = null;
  (function () {
    var raw = meta('mt-share'); if (!raw) return;
    try { var d = JSON.parse(raw); page = { id: d.p === 'home' ? 'homepage' : d.p, type: d.k, tech: d.c }; } catch (e) {}
  })();

  var off = !API || navigator.webdriver || navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl === true ||
            ls('mt_noanalytics') === '1' || /^(localhost|127\.)/.test(location.hostname) && API.indexOf('127.0.0.1') < 0 && API.indexOf('localhost') < 0;

  // ---- identity: a random browser id (shared with the feedback votes) and a 30-minute session that remembers its entry source
  function vid() {
    var v = ls('mt_vid');
    if (!v || !/^[A-Za-z0-9_-]{16,64}$/.test(v)) { v = rid(16); ls('mt_vid', v); }
    return v;
  }
  function session() {
    var s = null, now = Date.now();
    try { s = JSON.parse(ls('mt_sess') || 'null'); } catch (e) {}
    if (!s || !s.id || now - (s.at || 0) > 1800000) {
      var q = new URLSearchParams(location.search), ref = '';
      try { ref = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) {}
      s = { id: rid(16), src: { ref: ref, us: q.get('utm_source') || '', um: q.get('utm_medium') || '', uc: q.get('utm_campaign') || '' } };
    }
    s.at = now; ls('mt_sess', JSON.stringify(s));
    return s;
  }
  var token = '';
  function refreshToken() {
    try {
      if (window.Clerk && window.Clerk.session && window.Clerk.session.getToken)
        window.Clerk.session.getToken().then(function (t) { token = t || ''; }, function () {});
    } catch (e) {}
  }

  // ---- sending: queued, batched, retried once (the server ignores duplicates, so a retry can never count twice)
  var queue = [], timer = null;
  function flush(beacon) {
    if (timer) { clearTimeout(timer); timer = null; }
    if (!queue.length || off) { queue = []; return; }
    var s = session(), ev = queue.splice(0, 20);
    var body = JSON.stringify({ vid: vid(), sid: s.id, src: s.src, tok: token || undefined, ev: ev });
    if (beacon && navigator.sendBeacon) {
      try { if (navigator.sendBeacon(API + '/v1/events', new Blob([body], { type: 'text/plain' }))) { if (queue.length) flush(true); return; } } catch (e) {}
    }
    var tries = 0;
    (function go() {
      fetch(API + '/v1/events', { method: 'POST', body: body, keepalive: body.length < 60000, headers: { 'Content-Type': 'text/plain' } })
        .then(function (r) { if (!r.ok && r.status >= 500 && tries++ < 1) setTimeout(go, 3000); })
        .catch(function () { if (tries++ < 1) setTimeout(go, 3000); });
    })();
    if (queue.length) flush(beacon);
  }
  function later(ms) { if (!timer) timer = setTimeout(function () { flush(false); }, ms); }

  // ---- Google Analytics 4 (only when a measurement id is configured AND the visitor agreed)
  function gaOn() { return GA4 && ls('mt_consent') === 'granted' && !off; }
  function gaLoad() {
    if (!gaOn() || window.gtag) return;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA4, { anonymize_ip: true, allow_google_signals: false, allow_ad_personalization_signals: false });   // the one page_view
    var s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA4);
    document.head.appendChild(s);
  }
  function ga(kind, id, extra) {
    if (!gaOn() || !window.gtag || !GA_NAMES[kind]) return;
    var p = { content_id: id };            // ids and categories only: never names, emails, resume text or free text
    if (page && id === page.id) { p.content_type = page.type; p.tech = page.tech; }
    if (extra && extra.method) p.method = String(extra.method).slice(0, 30);
    try { window.gtag('event', GA_NAMES[kind], p); } catch (e) {}
  }
  function consent() {
    if (!GA4 || off || ls('mt_consent') || document.querySelector('.mt-consent')) return;
    var el = document.createElement('div');
    el.className = 'mt-consent'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Analytics cookies');
    el.innerHTML = '<p>May we use Google Analytics cookies to see which articles help readers? It is off unless you agree. ' +
      '<a href="privacy/">Privacy</a></p><div class="acts"><button type="button" class="yes">Allow analytics</button><button type="button" class="no">No thanks</button></div>';
    el.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      ls('mt_consent', b.classList.contains('yes') ? 'granted' : 'denied');
      el.remove(); gaLoad();
      if (gaOn() && page) ga('view', page.id);
    });
    document.body.appendChild(el);
  }

  // ---- the public API used by the rest of the site
  function track(kind, id, extra) {
    id = id || (page && page.id);
    if (!id || off) return;
    var e = { k: kind, c: id };
    if (kind !== 'view' && kind !== 'read' && kind !== 'end' && kind !== 'roadmap') e.n = rid(12);
    if (extra && extra.s != null) { e.s = extra.s; e.d = extra.d; }
    if (kind !== 'like') { queue.push(e); later(kind === 'view' ? 300 : 2500); }
    ga(kind, id, extra);
  }
  window.MTA = { track: track, idFor: idFor, page: page, off: function () { return !!off; },
                 optOut: function (on) { ls('mt_noanalytics', on ? '1' : null); off = !!on; } };

  // ---- reading measurement on this page
  var active = 0, lastInput = Date.now(), maxDepth = 0, readSent = false, viewSent = false, sentEnd = 0, need = null;
  function content() { return document.querySelector('.gd') || document.querySelector('main'); }
  function thresholds() {
    if (need) return need;
    var el = content(); if (!el) return null;
    var words = (el.textContent || '').split(/\s+/).length, mins = words / 200;
    var short = mins < CFG.shortMins || (page && page.type === 'post');
    need = { secs: short ? CFG.shortSecs : CFG.secs, depth: short ? CFG.shortDepth : CFG.depth };
    return need;
  }
  function depth() {
    var el = content(); if (!el) return 0;
    var r = el.getBoundingClientRect(), h = r.height || 1;
    if (h <= innerHeight) return 100;
    return Math.max(0, Math.min(100, Math.round((innerHeight - r.top) / h * 100)));
  }
  function readKey() { return 'mt_read_' + (page && page.id) + '_' + session().id; }
  function check() {
    var t = thresholds(); if (!t || readSent || !page || !READING[page.type]) return;
    if (active >= t.secs && maxDepth >= t.depth) {
      readSent = true;
      var k = readKey(); try { if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, '1'); } catch (e) {}
      track('read', page.id, { s: active, d: maxDepth });
    }
  }
  function sendEnd() {
    if (!viewSent || active - sentEnd < 5) return;
    sentEnd = active;
    queue = queue.filter(function (e) { return e.k !== 'end'; });
    queue.push({ k: 'end', c: page.id, s: active, d: maxDepth });
    flush(true);
  }
  function view() {
    if (viewSent || !page || document.visibilityState !== 'visible') return;
    viewSent = true;
    track('view', page.id);
  }

  // ---- public engagement counts on content pages
  var IC = {
    eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H2z"/><path d="M22 5h-7a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h8z"/></svg>',
    up: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 10v11H3V10z"/><path d="M7 10l4-8a3 3 0 0 1 3 3v4h5.5a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.1 21H7"/></svg>',
    mark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg>',
    quiz: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 12l3 3 5-6"/></svg>'
  };
  function fmt(n) { return n >= 10000 ? Math.round(n / 1000) + 'k' : n >= 1000 ? (n / 1000).toFixed(1).replace(/\.0$/, '') + 'k' : String(n); }
  function item(icon, n, one, many) { return '<span title="' + n + ' ' + (n === 1 ? one : many) + '">' + IC[icon] + fmt(n) + ' ' + (n === 1 ? one : many) + '</span>'; }
  function statsHtml(c, type) {
    if (!c || !c.views) return '';
    var h = item('eye', c.views, 'view', 'views');
    if (READING[type] && c.reads) h += item('book', c.reads, 'engaged read', 'engaged reads');
    if (c.likes) h += item('up', c.likes, 'like', 'likes');
    if (c.bookmarks) h += item('mark', c.bookmarks, 'bookmark', 'bookmarks');
    var att = Math.max(c.quiz_starts || 0, c.quiz_done || 0);
    if (att && (type === 'quiz' || type === 'cert' || type === 'dailyq')) h += item('quiz', att, 'quiz attempt', 'quiz attempts');
    return h;
  }
  var counts = null;
  function place() {
    if (!counts || !page || document.querySelector('.mt-eng[data-own]')) return;
    var html = statsHtml(counts, page.type); if (!html) return;
    var el = document.createElement('span');
    el.className = 'mt-eng'; el.setAttribute('data-own', ''); el.setAttribute('aria-label', 'Engagement on this page');
    el.innerHTML = html;
    var metaEl = document.getElementById('mt-meta'), ts = document.querySelector('main .ts-meta');
    if (metaEl) {                     // guides: after "N min read"
      var bm = metaEl.querySelector('.mt-bm, .sh-top');
      metaEl.insertBefore(el, bm || null);
    } else if (ts) ts.appendChild(el);
    else {
      var top = document.querySelector('main .sh-top'), h1 = document.querySelector('main h1');
      var p = document.createElement('p'); p.className = 'mt-eng'; p.setAttribute('data-own', ''); p.setAttribute('aria-label', 'Engagement on this page'); p.innerHTML = html;
      if (top) top.parentNode.insertBefore(p, top);
      else if (h1) { var n = h1.nextElementSibling; (n && n.tagName === 'P' ? n : h1).insertAdjacentElement('afterend', p); }
      else return;
    }
  }
  function loadCounts() {
    if (!API || !page || !SHOWN[page.type]) return;
    fetch(API + '/v1/counts?ids=' + encodeURIComponent(page.id), { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { counts = d && d[page.id]; place(); [800, 2500, 6000].forEach(function (t) { setTimeout(place, t); }); })
      .catch(function () {});
  }

  // ---- home page: Trending on MiTechShots (last 7 days), or nothing extra when there is not enough data yet
  function trending() {
    var sec = document.getElementById('recent');
    if (!API || !sec || !page || page.id !== 'homepage') return;
    fetch(API + '/v1/trending', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.enough || !d.items || !d.items.length || sec.querySelector('.tr-list')) return;
      var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
      var box = document.createElement('div');
      box.innerHTML = '<div class="tr-head"><h3 class="display">Trending on MiTechShots</h3><p>Most viewed in the last 7 days</p></div><ol class="tr-list">' +
        d.items.map(function (x) {
          return '<li><a href="' + esc(x.url) + '"><small>' + esc(x.tech || x.type) + '</small><strong>' + esc(x.title) + '</strong><span class="mt-eng">' +
            item('eye', x.views, 'view', 'views') + (x.mins ? '<span>' + x.mins + ' min read</span>' : '') + '</span></a></li>';
        }).join('') + '</ol>';
      box.className = 'tr-box';
      var head = sec.querySelector('.section-head') || sec.querySelector('.recent-grid');   // above "Recently published"
      head.parentNode.insertBefore(box, head);
    }).catch(function () {});
  }

  function start() {
    var st = document.createElement('style'); st.textContent = __ANALYTICS_CSS__; document.head.appendChild(st);
    loadCounts(); trending();
    if (off || !page) return;
    refreshToken(); setTimeout(refreshToken, 4000);
    gaLoad(); consent();
    view();
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') { view(); lastInput = Date.now(); } else sendEnd();
    });
    window.addEventListener('pagehide', sendEnd);
    ['scroll', 'keydown', 'pointerdown', 'pointermove', 'wheel', 'touchstart'].forEach(function (t) {
      window.addEventListener(t, function () { lastInput = Date.now(); }, { passive: true });
    });
    var tick = 0;
    setInterval(function () {      // one second of active reading: visible tab, reader active in the last minute
      if (document.visibilityState !== 'visible' || Date.now() - lastInput > 60000) return;
      active++;
      if (++tick % 2 === 0) { var d = depth(); if (d > maxDepth) maxDepth = d; }
      check();
    }, 1000);
    window.addEventListener('scroll', function () { var d = depth(); if (d > maxDepth) maxDepth = d; }, { passive: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
'''


def build_js(api):
    js = ANALYTICS_JS
    for k, v in {'__MT_FEEDBACK_API__': api.rstrip('/'), '__MT_GA4__': GA4_ID, '__READ_SECS__': str(READ_SECS),
                 '__READ_DEPTH__': str(READ_DEPTH), '__SHORT_SECS__': str(SHORT_SECS), '__SHORT_DEPTH__': str(SHORT_DEPTH),
                 '__SHORT_MINS__': str(SHORT_MINS), '__ANALYTICS_CSS__': json.dumps(ANALYTICS_CSS.strip())}.items():
        js = js.replace(k, v)
    return js
