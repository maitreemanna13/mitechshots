"""The administrator analytics dashboard (/admin/) and the privacy page (/privacy/).

The dashboard page is a static shell: it holds no data and asks for the administrator key, which is checked by the Worker
(GET /v1/admin/report, see tools/feedback-worker/src/analytics.js). The key is kept in sessionStorage for the tab only.
Charts follow the site palette: one series per chart in the rust colour (validated for contrast on the paper surface), a
tooltip on every bar (hover and keyboard focus) and a table view under each chart.
"""

ADMIN_CSS = r'''
.ad { padding: 34px 0 70px; }
.ad h1 { margin: 0 0 6px; }
.ad-lede { color: var(--muted); max-width: 760px; margin: 0 0 22px; }
.ad-login { background: var(--paper); border: 1px solid var(--line); border-radius: 22px; padding: 22px 24px; max-width: 520px; }
.ad-login label { display: block; font-weight: 700; margin: 0 0 6px; }
.ad-login input[type=password] { width: 100%; min-height: 46px; padding: 8px 14px; border: 1.5px solid var(--line); border-radius: 12px; font: inherit; background: #fff; }
.ad-login .chk { display: flex; gap: 8px; align-items: flex-start; font-weight: 500; margin: 12px 0; color: var(--muted); }
.ad-err { color: #a3261b; font-weight: 600; }
.ad-bar { display: flex; flex-wrap: wrap; gap: 10px; align-items: end; margin: 0 0 18px; }
.ad-bar label { display: flex; flex-direction: column; gap: 3px; font-size: 12.5px; font-weight: 700; color: var(--muted); }
.ad-bar select, .ad-bar input { min-height: 40px; padding: 6px 10px; border: 1.5px solid var(--line); border-radius: 10px; background: var(--paper); color: var(--ink); font: inherit; font-size: 14.5px; }
.ad-bar label[hidden] { display: none; }
.ad-bar .btn-line { background: transparent; }
.ad-kpis { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; margin: 0 0 22px; }
.ad-kpi { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; }
.ad-kpi b { display: block; font: 700 28px/1.1 var(--serif, Georgia, serif); color: var(--ink); }
.ad-kpi span { display: block; font-weight: 700; font-size: 13.5px; color: var(--ink); margin-top: 4px; }
.ad-kpi small { display: block; color: var(--muted); font-size: 12.5px; margin-top: 2px; }
.ad-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
@media (max-width: 900px) { .ad-grid { grid-template-columns: 1fr; } }
.ad-card { background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 16px 18px; min-width: 0; overflow-x: auto; }
.ad-card h2 { font-size: 19px; margin: 0 0 2px; }
.ad-card > p { color: var(--muted); font-size: 13px; margin: 0 0 10px; }
.ad-card table { width: 100%; border-collapse: collapse; font-size: 14px; }
.ad-card th { text-align: left; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--muted); border-bottom: 1px solid var(--line); padding: 6px; }
.ad-card td { border-bottom: 1px solid var(--sand, #efe3d2); padding: 7px 6px; vertical-align: top; }
.ad-card td.n, .ad-card th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.ad-card td a { color: var(--ink); }
.ad-card td small { display: block; color: var(--muted); font-size: 12px; }
.ad-chart { position: relative; }
.ad-chart svg { display: block; width: 100%; height: auto; overflow: visible; }
.ad-chart .bar { fill: #a9471f; }
.ad-chart .bar:hover, .ad-chart .bar:focus { fill: #8a3716; outline: none; }
.ad-chart .grid line { stroke: #e3d3bd; stroke-width: 1; }
.ad-chart text { fill: #66594a; font-size: 11px; }
.ad-tip { position: absolute; pointer-events: none; background: #2b2117; color: #f6ede1; border-radius: 8px; padding: 6px 9px; font-size: 12.5px; white-space: nowrap; transform: translate(-50%, -110%); }
.ad-tip[hidden] { display: none; }
.ad-tip strong { display: block; font-size: 14px; }
.ad-card details { margin-top: 8px; font-size: 13.5px; }
.ad-note { color: var(--muted); font-size: 13px; margin-top: 18px; max-width: 900px; }
.ad-empty { color: var(--muted); font-style: italic; }
'''

ADMIN_JS = r'''
(function () {
  var app = document.getElementById('ad-app');
  if (!app) return;
  var API = app.getAttribute('data-api'), KEY = 'mt_admin_key';
  var cat = {}, rep = null;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function n(x) { return (x || 0).toLocaleString('en-GB'); }
  function pct(a, b) { return b ? Math.round(100 * a / b) + '%' : '—'; }
  function secs(s) { if (!s) return '—'; s = Math.round(s); return s < 60 ? s + ' s' : Math.floor(s / 60) + ' min ' + (s % 60) + ' s'; }
  function iso(d) { return d.toISOString().slice(0, 10); }
  function title(id) { var c = cat[id]; return c ? c[2] || id : id; }
  function link(id) { var c = cat[id]; return c && c[3] ? '<a href="' + esc(c[3]) + '">' + esc(title(id)) + '</a>' : esc(title(id)); }
  var TYPES = { guide: 'Study guide', post: 'Tech Shot article', dailyq: 'Daily Tech Shot', question: 'Interview question', challenge: 'Challenge',
                exercise: 'Exercise', roadmap: 'Roadmap', cert: 'Certification', quiz: 'Quiz', topic: 'Track page', hub: 'Hub', home: 'Home', calculator: 'Calculator' };
  var SOURCES = { google: 'Google (organic search)', linkedin: 'LinkedIn', direct: 'Direct or unknown', internal: 'Within MiTechShots (new session)',
                  'other-search': 'Other search engines', social: 'Other social networks', referral: 'Other websites' };
  function key() { try { return sessionStorage.getItem(KEY) || ''; } catch (e) { return ''; } }

  function login(msg) {
    app.innerHTML = '<form class="ad-login"><label for="ad-key">Administrator key</label><input id="ad-key" type="password" autocomplete="current-password" required>' +
      '<label class="chk"><input type="checkbox" id="ad-ex" checked> Don\'t count my own visits from this browser</label>' +
      (msg ? '<p class="ad-err" role="alert">' + esc(msg) + '</p>' : '') + '<button class="btn btn-rust" type="submit">Open dashboard</button></form>';
    app.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      try { sessionStorage.setItem(KEY, app.querySelector('#ad-key').value.trim()); } catch (x) {}
      if (app.querySelector('#ad-ex').checked && window.MTA) window.MTA.optOut(true);
      dashboard();
    });
  }

  var F = { range: '30', from: '', to: '', group: 'day', tech: '', type: '', id: '' };
  function dates() {
    if (F.range === 'custom' && F.from && F.to) return [F.from, F.to];
    return [iso(new Date(Date.now() - (+F.range - 1) * 86400000)), iso(new Date())];
  }
  function dashboard() {
    if (!key()) return login();
    var techs = {}, types = {};
    Object.keys(cat).forEach(function (id) { if (cat[id][1]) techs[cat[id][1]] = 1; types[cat[id][0]] = 1; });
    var opts = function (o) { return Object.keys(o).sort().map(function (k) { return '<option value="' + esc(k) + '">' + esc(TYPES[k] || k) + '</option>'; }).join(''); };
    app.innerHTML = '<div class="ad-bar" role="group" aria-label="Filters">' +
      '<label>Period<select id="f-range"><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option><option value="365">Last 12 months</option><option value="custom">Custom dates</option></select></label>' +
      '<label id="f-c1" hidden>From<input type="date" id="f-from"></label><label id="f-c2" hidden>To<input type="date" id="f-to"></label>' +
      '<label>Trend by<select id="f-group"><option value="day">Day</option><option value="week">Week</option><option value="month">Month</option></select></label>' +
      '<label>Technology<select id="f-tech"><option value="">All</option>' + opts(techs) + '</select></label>' +
      '<label>Content type<select id="f-type"><option value="">All</option>' + opts(types) + '</select></label>' +
      '<label>Article<input id="f-id" list="f-ids" placeholder="All articles" size="28"></label><datalist id="f-ids">' +
      Object.keys(cat).map(function (id) { return '<option value="' + esc(title(id)) + ' · ' + esc(id) + '">'; }).join('') + '</datalist>' +
      '<button type="button" class="btn btn-line" id="f-csv">Export CSV</button><button type="button" class="btn btn-line" id="f-out">Sign out</button></div>' +
      '<div id="ad-out" aria-live="polite"><p>Loading…</p></div>';
    var $ = function (s) { return app.querySelector(s); };
    $('#f-range').value = F.range; $('#f-group').value = F.group; $('#f-tech').value = F.tech; $('#f-type').value = F.type;
    function sync() {
      F.range = $('#f-range').value; F.group = $('#f-group').value; F.tech = $('#f-tech').value; F.type = $('#f-type').value;
      F.from = $('#f-from').value; F.to = $('#f-to').value;
      var v = $('#f-id').value, m = v.match(/ · ([a-z0-9-]+)$/); F.id = m ? m[1] : (cat[v] ? v : '');
      $('#f-c1').hidden = $('#f-c2').hidden = F.range !== 'custom';
      load();
    }
    ['#f-range', '#f-group', '#f-tech', '#f-type', '#f-from', '#f-to', '#f-id'].forEach(function (s) { $(s).addEventListener('change', sync); });
    $('#f-csv').addEventListener('click', csv);
    $('#f-out').addEventListener('click', function () { try { sessionStorage.removeItem(KEY); } catch (e) {} login(); });
    load();
  }
  function load() {
    var d = dates(), q = 'from=' + d[0] + '&to=' + d[1] + '&group=' + F.group + (F.tech ? '&tech=' + encodeURIComponent(F.tech) : '') +
      (F.type ? '&type=' + encodeURIComponent(F.type) : '') + (F.id ? '&id=' + encodeURIComponent(F.id) : '');
    var out = app.querySelector('#ad-out');
    out.setAttribute('aria-busy', 'true');
    fetch(API + '/v1/admin/report?' + q, { headers: { Authorization: 'Bearer ' + key() }, cache: 'no-store' })
      .then(function (r) {
        if (r.status === 401) { try { sessionStorage.removeItem(KEY); } catch (e) {} login('That key was not accepted.'); throw 0; }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (d) { rep = d; render(out); })
      .catch(function (e) { if (e !== 0) out.innerHTML = '<p class="ad-err" role="alert">The report could not be loaded (' + esc(e && e.message || e) + ').</p>'; })
      .then(function () { out.removeAttribute('aria-busy'); });
  }

  function tile(v, label, note) { return '<div class="ad-kpi"><b>' + v + '</b><span>' + esc(label) + '</span>' + (note ? '<small>' + esc(note) + '</small>' : '') + '</div>'; }
  function table(cols, rows, empty) {
    if (!rows.length) return '<p class="ad-empty">' + esc(empty || 'No data for this period.') + '</p>';
    return '<table><thead><tr>' + cols.map(function (c) { return '<th scope="col"' + (c[2] ? ' class="n"' : '') + '>' + esc(c[0]) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr>' + cols.map(function (c) { return '<td' + (c[2] ? ' class="n"' : '') + '>' + c[1](r) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>';
  }
  function card(h, note, body) { return '<section class="ad-card"><h2>' + esc(h) + '</h2>' + (note ? '<p>' + esc(note) + '</p>' : '') + body + '</section>'; }
  function art(r) { return link(r.id) + '<small>' + esc(TYPES[(cat[r.id] || [])[0]] || r.type || '') + (r.tech ? ' · ' + esc(r.tech) : '') + '</small>'; }

  // one series per chart (the heading names it, so no legend); every bar has a tooltip; the table is the text view
  function chart(series, field, label) {
    if (!series.length) return '<p class="ad-empty">No data for this period.</p>';
    var W = 640, H = 190, L = 40, B = 24, T = 8, max = Math.max.apply(null, series.map(function (s) { return s[field] || 0; })) || 1;
    var step = Math.max(1, Math.pow(10, Math.floor(Math.log10(max)))), top = Math.ceil(max / step) * step;
    if (top / step > 5) { step *= 2; top = Math.ceil(max / step) * step; }
    var bw = (W - L) / series.length, gap = Math.min(2, bw * 0.2), y = function (v) { return T + (H - T - B) * (1 - v / top); };
    var g = '<g class="grid">';
    for (var v = 0; v <= top; v += step) g += '<line x1="' + L + '" x2="' + W + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text x="' + (L - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + n(v) + '</text>';
    g += '</g>';
    var bars = series.map(function (s, i) {
      var v = s[field] || 0, x = L + i * bw + gap / 2, w = Math.max(1, bw - gap), yy = y(v), h = H - B - yy, r = Math.min(4, w / 2, h);
      var d = h <= 0 ? 'M' + x + ',' + (H - B) + 'h' + w + 'v-1h-' + w + 'Z'
        : 'M' + x + ',' + (H - B) + 'V' + (yy + r) + 'Q' + x + ',' + yy + ' ' + (x + r) + ',' + yy + 'H' + (x + w - r) + 'Q' + (x + w) + ',' + yy + ' ' + (x + w) + ',' + (yy + r) + 'V' + (H - B) + 'Z';
      return '<path class="bar" tabindex="0" role="img" aria-label="' + esc(s.k) + ': ' + v + ' ' + esc(label) + '" data-k="' + esc(s.k) + '" data-v="' + v + '" d="' + d + '"/>';
    }).join('');
    var lab = [0, Math.floor(series.length / 2), series.length - 1].filter(function (v, i, a) { return a.indexOf(v) === i; }).map(function (i) {
      return '<text x="' + (L + i * bw + bw / 2) + '" y="' + (H - 6) + '" text-anchor="middle">' + esc(series[i].k) + '</text>';
    }).join('');
    return '<div class="ad-chart"><svg viewBox="0 0 ' + W + ' ' + H + '" role="group" aria-label="' + esc(label) + ' by ' + F.group + '">' + g + bars + lab + '</svg><div class="ad-tip" hidden></div></div>' +
      '<details><summary>Show as a table</summary>' + table([['Period', function (s) { return esc(s.k); }], [label, function (s) { return n(s[field]); }, 1]], series) + '</details>';
  }
  function tips(root) {
    Array.prototype.forEach.call(root.querySelectorAll('.ad-chart'), function (c) {
      var tip = c.querySelector('.ad-tip');
      function show(e) {
        var b = e.target.closest && e.target.closest('.bar'); if (!b) return;
        var r = b.getBoundingClientRect(), cr = c.getBoundingClientRect();
        tip.innerHTML = '<strong>' + n(+b.getAttribute('data-v')) + '</strong>' + esc(b.getAttribute('data-k'));
        tip.style.left = (r.left - cr.left + r.width / 2) + 'px'; tip.style.top = (r.top - cr.top) + 'px'; tip.hidden = false;
      }
      c.addEventListener('pointerover', show); c.addEventListener('focusin', show);
      c.addEventListener('pointerleave', function () { tip.hidden = true; }); c.addEventListener('focusout', function () { tip.hidden = true; });
    });
  }

  // every day, week (from Monday) or month of the period, with zero where nothing was recorded
  function fill() {
    var map = {}, seen = {}, out = [];
    rep.series.forEach(function (s) { map[s.k] = s; });
    var key = rep.group === 'month' ? function (x) { return iso(x).slice(0, 7); }
      : rep.group === 'week' ? function (x) { var y = new Date(x); y.setUTCDate(y.getUTCDate() - ((y.getUTCDay() + 6) % 7)); return iso(y); }
      : function (x) { return iso(x); };
    for (var d = new Date(rep.from + 'T00:00:00Z'), end = new Date(rep.to + 'T00:00:00Z'); d <= end; d.setUTCDate(d.getUTCDate() + 1)) {
      var k = key(d);
      if (!seen[k]) { seen[k] = 1; out.push(map[k] || { k: k, views: 0, reads: 0, visitors: 0 }); }
    }
    return out;
  }
  function rows() {          // per-article rows with the period's likes and the current bookmark totals joined in
    var likes = {}, tot = {}, seen = {};
    rep.likes.forEach(function (x) { likes[x.id] = x; });
    rep.totals.forEach(function (x) { tot[x.id] = x; });
    var out = rep.content.map(function (r) {
      seen[r.id] = 1;
      return Object.assign({}, r, { likes: (likes[r.id] || {}).likes || 0, dislikes: (likes[r.id] || {}).dislikes || 0, bm_total: (tot[r.id] || {}).bookmarks || 0 });
    });
    rep.likes.forEach(function (x) {
      if (!seen[x.id] && cat[x.id]) out.push({ id: x.id, type: cat[x.id][0], tech: cat[x.id][1], views: 0, reads: 0, bookmarks: 0, shares: 0, quiz_starts: 0, quiz_done: 0,
                                                roadmaps: 0, resume: 0, likes: x.likes, dislikes: x.dislikes, bm_total: (tot[x.id] || {}).bookmarks || 0 });
    });
    if (!F.id && !F.type && !F.tech) rep.totals.forEach(function (x) {
      if (!seen[x.id] && !likes[x.id] && x.bookmarks && cat[x.id]) out.push({ id: x.id, type: cat[x.id][0], tech: cat[x.id][1], views: 0, reads: 0, bookmarks: 0,
        shares: 0, quiz_starts: 0, quiz_done: 0, roadmaps: 0, resume: 0, likes: 0, dislikes: 0, bm_total: x.bookmarks });
    });
    return out;
  }
  function render(out) {
    var k = rep.kpi, R = rows();
    var by = function (f) { return R.filter(function (r) { return r[f] > 0; }).sort(function (a, b) { return b[f] - a[f]; }).slice(0, 10); };
    var src = {}; rep.sources.forEach(function (s) { src[s.source] = s; });
    var att = k.quiz_starts || 0, done = k.quiz_done || 0, S = fill();
    out.innerHTML = '<div class="ad-kpis">' +
      tile(n(k.views), 'Page views', 'one per page per 30-minute session') +
      tile(n(k.visitors), 'Estimated unique visitors', 'browsers, not people: one person on two devices counts twice') +
      tile(n(k.returning), 'Returning visitors', 'first seen on an earlier day') +
      tile(n(k.accounts), 'Signed-in accounts', 'verified accounts; not part of the estimate above') +
      tile(n(k.reads), 'Engaged reads', pct(k.reads, k.views) + ' of views') +
      tile(secs(k.avg_secs), 'Average active reading time', 'per view: tab visible, reader active') +
      tile(k.avg_depth ? Math.round(k.avg_depth) + '%' : '—', 'Average scroll depth', 'furthest point reached in the content') +
      tile(n((src.google || {}).sessions), 'Sessions from Google', 'organic search') +
      tile(n((src.linkedin || {}).sessions), 'Sessions from LinkedIn', 'links and shared posts') +
      tile(n(k.shares), 'Share clicks', 'clicks on share buttons, not confirmed posts') +
      tile(n(k.bookmarks), 'Bookmarks added', n(k.unbookmarks) + ' removed') +
      tile(n(Math.max(att, done)), 'Quiz attempts', att ? pct(done, att) + ' of quiz-centre starts completed' : 'completed attempts') +
      tile(n(k.roadmaps), 'Roadmaps started', '') +
      tile(n(k.resume), 'MiResumeBuilder clicks', 'referral clicks from this site') +
      '</div><div class="ad-grid">' +
      card('Page views', 'by ' + F.group + ', ' + rep.from + ' to ' + rep.to, chart(S, 'views', 'page views')) +
      card('Engaged reads', 'by ' + F.group, chart(S, 'reads', 'engaged reads')) +
      card('Most viewed', '', table([['Article', art], ['Views', function (r) { return n(r.views); }, 1], ['Reads', function (r) { return n(r.reads); }, 1], ['Avg time', function (r) { return secs(r.avg_secs); }, 1]], by('views'))) +
      card('Most read', 'engaged reads', table([['Article', art], ['Reads', function (r) { return n(r.reads); }, 1], ['Read rate', function (r) { return pct(r.reads, r.views); }, 1], ['Avg depth', function (r) { return r.avg_depth ? r.avg_depth + '%' : '—'; }, 1]], by('reads'))) +
      card('Most liked', '"Was this helpful?" Yes votes cast or changed in the period', table([['Article', art], ['Yes', function (r) { return n(r.likes); }, 1], ['No', function (r) { return n(r.dislikes); }, 1]], by('likes'))) +
      card('Most bookmarked', 'bookmarked now (all time), and added in the period', table([['Article', art], ['Now', function (r) { return n(r.bm_total); }, 1], ['Period', function (r) { return n(r.bookmarks); }, 1]], by('bm_total'))) +
      card('Trending technologies', '', table([['Technology', function (r) { return esc(r.tech || 'Other'); }], ['Views', function (r) { return n(r.views); }, 1], ['Visitors', function (r) { return n(r.visitors); }, 1], ['Reads', function (r) { return n(r.reads); }, 1]], rep.techs.slice(0, 12))) +
      card('Traffic sources', 'where each session started', table([['Source', function (r) { return esc(SOURCES[r.source] || ('Campaign source: ' + r.source)); }], ['Sessions', function (r) { return n(r.sessions); }, 1], ['Views', function (r) { return n(r.views); }, 1], ['Reads', function (r) { return n(r.reads); }, 1]], rep.sources)) +
      card('Quizzes', 'attempts and completions', table([['Quiz', art], ['Started', function (r) { return n(r.quiz_starts); }, 1], ['Completed', function (r) { return n(r.quiz_done); }, 1], ['Completion', function (r) { return pct(r.quiz_done, r.quiz_starts); }, 1]],
        R.filter(function (r) { return r.quiz_starts || r.quiz_done; }).sort(function (a, b) { return (b.quiz_starts + b.quiz_done) - (a.quiz_starts + a.quiz_done); }).slice(0, 12))) +
      card('MiResumeBuilder referral clicks', 'by the page the click came from', table([['Page', art], ['Clicks', function (r) { return n(r.resume); }, 1]], by('resume'))) +
      card('Campaigns', 'links with utm_campaign', table([['Campaign', function (r) { return esc(r.utm_campaign) + '<small>' + esc(r.utm_source + ' / ' + r.utm_medium) + '</small>'; }], ['Sessions', function (r) { return n(r.sessions); }, 1], ['Views', function (r) { return n(r.views); }, 1]], rep.campaigns)) +
      card('Devices', '', table([['Device', function (r) { return esc(r.device); }], ['Sessions', function (r) { return n(r.sessions); }, 1], ['Views', function (r) { return n(r.views); }, 1]], rep.devices)) +
      '</div><p class="ad-note">An engaged read means the reader was active on the page for at least 30 seconds (12 for short pages and Tech Shot articles) ' +
      'and scrolled at least 60% of it (50% for short pages). It shows attention, not that the whole article was read or understood. ' +
      'Crawlers, automated browsers, Do Not Track, Global Privacy Control and opted-out browsers are not counted. ' +
      'Report generated ' + esc(rep.at.replace('T', ' ').slice(0, 16)) + ' UTC.</p>';
    tips(out);
  }
  function csv() {
    if (!rep) return;
    var q = function (v) { v = v == null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var cols = ['id', 'title', 'type', 'tech', 'views', 'reads', 'avg_secs', 'avg_depth', 'likes', 'dislikes', 'bookmarks', 'bm_total', 'shares', 'quiz_starts', 'quiz_done', 'roadmaps', 'resume'];
    var lines = [cols.join(',')].concat(rows().map(function (r) { return cols.map(function (c) { return q(c === 'title' ? title(r.id) : r[c]); }).join(','); }));
    lines.push('', 'period,views,reads,visitors');
    fill().forEach(function (s) { lines.push([s.k, s.views, s.reads, s.visitors].join(',')); });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv' }));
    a.download = 'mitechshots-analytics-' + rep.from + '-to-' + rep.to + '.csv';
    document.body.appendChild(a); a.click(); a.remove();
  }

  fetch('assets/feedback-ids.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (c) { cat = c; }, function () {})
    .then(function () { if (key()) dashboard(); else login(); });
})();
'''


def admin_body(api):
    return f'''
<main id="main" class="ad">
  <div class="container">
    <h1 class="display">Readership analytics</h1>
    <p class="ad-lede">Private dashboard for the site administrator. This page holds no data: it asks for the administrator key, and the analytics service checks it before returning any figures.</p>
    <div id="ad-app" data-api="{api.rstrip('/')}"><noscript>This dashboard needs JavaScript.</noscript></div>
  </div>
</main>
<script>{ADMIN_JS}</script>'''


def privacy_body(site, ga4_on):
    ga = ('<h2>Google Analytics (only if you agree)</h2><p>If you choose <strong>Allow analytics</strong>, Google Analytics 4 sets cookies and receives '
          'the pages you view and actions such as share clicks, bookmarks and completed quizzes, identified only by page and content type. '
          'Google signals and ad personalisation are switched off. If you choose <strong>No thanks</strong>, or never choose, Google Analytics is not loaded.</p>'
          if ga4_on else
          '<h2>Google Analytics</h2><p>Google Analytics is not used on this site at present. If it is added, it will only run after you agree in a cookie notice.</p>')
    return f'''
<main id="main" class="ts-page ts-post">
  <div class="container">
    <h1 class="display">Privacy</h1>
    <p class="ts-lede">{site} is free, has no adverts and does not sell or share data. This page explains what is collected and why.</p>
    <article class="ts-body">
      <h2>Your learning progress stays in your browser</h2>
      <p>Progress, bookmarks, quiz history, notes and goals are saved in your browser's local storage. They are not sent to us. Clearing your browser data removes them.</p>
      <h2>View and reading counts</h2>
      <p>To show how many people view and read each article, and to decide what to write next, the site records:</p>
      <ul>
        <li>which page was viewed, and whether it became an <em>engaged read</em> (at least 30 seconds of active reading and 60% of the page scrolled; less for short pages);</li>
        <li>active reading time and how far down the page you scrolled;</li>
        <li>actions on the site: share-button clicks, bookmarks, quiz attempts, roadmap starts and clicks to MiResumeBuilder;</li>
        <li>where the visit came from: the referring website's name only (for example google.com or linkedin.com) and any utm campaign tags in the link;</li>
        <li>the device category (mobile, tablet or desktop), not the device or browser itself.</li>
      </ul>
      <p>Your browser gets a random identifier, kept in local storage, so a visit is counted once and returning visits can be estimated. Only a salted one-way hash of it is stored; your IP address, name and email are not. A hash of the network address is kept for at most a day to stop the counts being inflated. If you are signed in, your account id is stored with the event so signed-in readers can be counted separately. The data is kept in a Cloudflare D1 database that only the site administrator can query.</p>
      <p>Nothing is recorded if your browser sends <strong>Do Not Track</strong> or <strong>Global Privacy Control</strong>, or if you turn counting off here:</p>
      <p><button type="button" class="btn btn-line" id="pv-opt">Don't count my visits</button> <span id="pv-state" aria-live="polite"></span></p>
      <h2>Page counts by GoatCounter</h2>
      <p>GoatCounter, a privacy-friendly analytics service, counts page loads and site events without cookies and without storing personal data.</p>
      {ga}
      <h2>"Was this helpful?" votes and sign-in</h2>
      <p>Votes are stored against the same hashed browser identifier, or your account if you are signed in, so each person votes once per page. Signing in is optional and handled by Clerk.</p>
    </article>
  </div>
</main>
<script>(function () {{
  var b = document.getElementById('pv-opt'), s = document.getElementById('pv-state');
  function on() {{ try {{ return localStorage.getItem('mt_noanalytics') === '1'; }} catch (e) {{ return false; }} }}
  function paint() {{ b.textContent = on() ? 'Count my visits again' : "Don't count my visits"; s.textContent = on() ? 'Visits from this browser are not counted.' : ''; }}
  b.addEventListener('click', function () {{
    var v = !on();
    if (window.MTA) window.MTA.optOut(v); else try {{ if (v) localStorage.setItem('mt_noanalytics', '1'); else localStorage.removeItem('mt_noanalytics'); }} catch (e) {{}}
    try {{ if (v) localStorage.setItem('mt_consent', 'denied'); }} catch (e) {{}}
    paint();
  }});
  paint();
}})();</script>'''
