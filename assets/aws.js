/* Certification course engine, shared by the AWS Solutions Architect and Databricks Data Engineer courses (source: tools/awscert/assets/aws.js).
   window.MT_AWS may set: ck (course key store), def (default course), sk, mk, pk (scenario, mock and planner stores), scoreNote.
   Knowledge checks, filters, the compare picker, the keyword decoder, scenario practice, the mock exam engine, My Progress,
   the study planner and the architect tools. Everything is stored in this browser only; nothing is sent anywhere. */
(function () {
  'use strict';
  var A = window.MT_AWS || {}, P = window.MT_P;
  var $ = function (s, n) { return (n || document).querySelector(s); };
  var $$ = function (s, n) { return Array.prototype.slice.call((n || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parseDay(s) { var p = String(s).split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function today0() { var d = new Date(); d.setHours(0, 0, 0, 0); return d; }
  function fmtDay(d) { return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }); }
  function clock(s) { s = Math.max(0, Math.round(s)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return (h ? h + ':' + pad(m) : m) + ':' + pad(s % 60); }
  function same(a, b) { a = (a || []).slice().sort(); b = (b || []).slice().sort(); return a.length === b.length && a.every(function (x, i) { return x === b[i]; }); }
  function pct(a, b) { return b ? Math.round(100 * a / b) : 0; }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function params() { try { return new URLSearchParams(location.search); } catch (e) { return { get: function () { return null; } }; } }
  function fetchJSON(u, cb) {
    fetch('/' + u.replace(/^\//, '')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(cb)
      .catch(function () { cb(null); });
  }
  function doneKeys(store) { var d = get(store); return (d && d.done) || {}; }

  // ---------------------------------------------------------------- course switch (shared pages) and course tabs
  var CK = A.ck || 'mt_aws_course';
  function course() { return A.course || get(CK) || A.def || 'saa'; }
  if (A.course) put(CK, A.course);
  function retarget() {
    var k = course(), c = A.courses && A.courses[k];
    if (!c) return;
    $$('[data-ctab]').forEach(function (a) {
      var h = a.getAttribute('href');
      Object.keys(A.courses).forEach(function (x) { h = h.replace('certifications/' + A.courses[x].slug + '/', 'certifications/' + c.slug + '/'); });
      a.setAttribute('href', h);
    });
    $$('.aw-switch [data-course]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-course') === k)); });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.aw-switch [data-course]');
    if (b) { put(CK, b.getAttribute('data-course')); retarget(); }
  });
  if (!A.course) retarget();

  // ---------------------------------------------------------------- knowledge checks
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.aw-go'); if (!b) return;
    var box = b.closest('.aw-check'), ans = box.getAttribute('data-ans').split(',').map(Number);
    var picked = $$('input', box).filter(function (i) { return i.checked; }).map(function (i) { return +i.value; });
    var res = $('.aw-res', box);
    if (!picked.length) { res.hidden = false; res.className = 'aw-res'; res.textContent = 'Choose an answer first.'; return; }
    var ok = same(picked, ans);
    $$('.aw-opts li', box).forEach(function (li, i) {
      li.classList.toggle('is-right', ans.indexOf(i) > -1);
      li.classList.toggle('is-wrong', picked.indexOf(i) > -1 && ans.indexOf(i) < 0);
    });
    res.hidden = false; res.className = 'aw-res ' + (ok ? 'ok' : 'no');
    res.textContent = ok ? 'Correct.' : 'Not quite: the correct answer is highlighted.';
    var w = $('.aw-why', box); if (w) { w.hidden = false; w.open = !ok; }
  });
  document.addEventListener('change', function (e) {   // multi-answer checks: cap at the number to choose
    var i = e.target; if (!i.closest || !i.closest('.aw-check') || i.type !== 'checkbox') return;
    var box = i.closest('.aw-check'), need = box.getAttribute('data-ans').split(',').length;
    if (i.checked && $$('input:checked', box).length > need) i.checked = false;
  });

  // ---------------------------------------------------------------- print buttons
  document.addEventListener('click', function (e) { if (e.target.closest('[data-print]')) window.print(); });

  // ---------------------------------------------------------------- services directory filter
  var sq = $('#aw-q');
  if (sq) {
    var lv = '';
    var runFilter = function () {
      var q = sq.value.trim().toLowerCase(), n = 0;
      $$('.aw-card').forEach(function (c) {
        var show = (!q || c.getAttribute('data-w').indexOf(q) > -1) && (!lv || c.getAttribute('data-lv').indexOf(lv) > -1);
        c.hidden = !show; if (show) n++;
      });
      $$('.aw-cat').forEach(function (s) { s.hidden = !$$('.aw-card', s).some(function (c) { return !c.hidden; }); });
      var cnt = $('.aw-filter [data-count]'); if (cnt) cnt.textContent = n + ' service' + (n === 1 ? '' : 's') + ' shown';
    };
    sq.addEventListener('input', runFilter);
    $$('.aw-filter [data-lv]').forEach(function (b) {
      b.addEventListener('click', function () {
        lv = b.getAttribute('data-lv');
        $$('.aw-filter [data-lv]').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        runFilter();
      });
    });
    var q0 = params().get('q'); if (q0) sq.value = q0;
    runFilter();
  }
  // cheat sheet filter
  var cq = $('#aw-cq');
  if (cq) cq.addEventListener('input', function () {
    var q = cq.value.trim().toLowerCase();
    $$('.aw-sheets .pr-card').forEach(function (c) { c.hidden = q && c.getAttribute('data-w').indexOf(q) < 0 && c.textContent.toLowerCase().indexOf(q) < 0; });
  });
  // pattern filter (?svc=id from a service card)
  var pf = $('[data-patfilter]');
  if (pf) {
    var ps = params().get('svc');
    if (ps) {
      var shown = 0;
      $$('.aw-pat').forEach(function (c) { var on = (' ' + c.getAttribute('data-svc') + ' ').indexOf(' ' + ps + ' ') > -1; c.hidden = !on; if (on) shown++; });
      pf.hidden = false;
      pf.innerHTML = shown + ' pattern' + (shown === 1 ? '' : 's') + ' use this service. <a href="' + location.pathname + '">Show all patterns</a>';
    }
  }

  // ---------------------------------------------------------------- compare picker
  var pick = $('.aw-picker');
  if (pick) {
    var PD = JSON.parse($('.aw-pickdata', pick).textContent), out = $('.aw-pickout', pick), sels = $$('[data-pick]', pick);
    var drawPick = function () {
      var ids = sels.map(function (s) { return s.value; }).filter(Boolean).filter(function (v, i, a) { return a.indexOf(v) === i; });
      if (ids.length < 2) { out.innerHTML = '<p class="aw-count">Choose at least two services.</p>'; return; }
      var head = '<tr><th scope="col">Attribute</th>' + ids.map(function (i) { return '<th scope="col"><a href="/' + PD.svc[i].u + '">' + esc(PD.svc[i].n) + '</a></th>'; }).join('') + '</tr>';
      var rows = PD.attrs.map(function (a) {
        if (!ids.some(function (i) { return PD.svc[i].a[a[0]]; })) return '';
        return '<tr><th scope="row">' + esc(a[1]) + '</th>' + ids.map(function (i) {
          var v = PD.svc[i].a[a[0]];
          return '<td>' + (v ? (v.length > 1 ? '<ul>' + v.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul>' : v[0]) : '<em>Not applicable</em>') + '</td>';
        }).join('') + '</tr>';
      }).join('');
      out.innerHTML = '<div class="py-tbl" tabindex="0"><table><thead>' + head + '</thead><tbody>' + rows + '</tbody></table></div>';
      try { history.replaceState(null, '', location.pathname + '?a=' + ids.join(',') + '#picker'); } catch (e) {}
    };
    sels.forEach(function (s) { s.addEventListener('change', drawPick); });
    var pre = (params().get('a') || '').split(',').filter(function (x) { return PD.svc[x]; });
    pre.slice(0, 3).forEach(function (x, i) { sels[i].value = x; });
    drawPick();
  }

  // ---------------------------------------------------------------- exam keyword decoder
  var dec = $('.aw-decoder');
  if (dec) {
    var DD = JSON.parse($('.aw-decdata', dec).textContent), ta = $('#aw-dectext', dec), dout = $('.aw-decout', dec);
    $('[data-decode]', dec).addEventListener('click', function () {
      var text = ta.value, low = text.toLowerCase(), hits = [], spans = [];
      Object.keys(DD).forEach(function (id) {
        DD[id].m.forEach(function (m) {
          var at = low.indexOf(m);
          while (at > -1) { spans.push([at, at + m.length, id]); if (hits.indexOf(id) < 0) hits.push(id); at = low.indexOf(m, at + m.length); }
        });
      });
      if (!text.trim()) { dout.innerHTML = '<p>Paste a question first.</p>'; return; }
      spans.sort(function (a, b) { return a[0] - b[0] || b[1] - a[1]; });
      var html = '', pos = 0;
      spans.forEach(function (s) { if (s[0] < pos) return; html += esc(text.slice(pos, s[0])) + '<mark title="' + esc(DD[s[2]].n) + '">' + esc(text.slice(s[0], s[1])) + '</mark>'; pos = s[1]; });
      html += esc(text.slice(pos));
      dout.innerHTML = hits.length ? '<p class="aw-dechl">' + html + '</p><h3>Requirements found</h3><ul>' + hits.map(function (id) {
        return '<li><a href="' + location.pathname + '#' + id + '">“' + esc(DD[id].n) + '”</a></li>'; }).join('') + '</ul><p>Now check which option meets <em>all</em> of them together.</p>' :
        '<p>No requirement phrases recognised. Look for words about cost, effort, availability, latency, security and recovery time.</p>';
    });
  }

  // ---------------------------------------------------------------- question rendering shared by scenarios and mock results
  function optsHtml(q, name, picked, reveal) {
    var multi = q.ty === 'multi';
    return '<ol class="aw-opts" type="A">' + q.o.map(function (o, i) {
      var cls = reveal ? (q.a.indexOf(i) > -1 ? 'is-right' : (picked || []).indexOf(i) > -1 ? 'is-wrong' : '') : '';
      return '<li class="' + cls + '"><label><input type="' + (multi ? 'checkbox' : 'radio') + '" name="' + name + '" value="' + i + '"' +
        ((picked || []).indexOf(i) > -1 ? ' checked' : '') + (reveal ? ' disabled' : '') + '> <span>' + o + '</span></label></li>';
    }).join('') + '</ol>';
  }
  function explainHtml(q) {
    var wrong = q.o.map(function (_, i) { return i; }).filter(function (i) { return q.a.indexOf(i) < 0; });
    var links = (q.rf ? ['<a href="/' + q.rf[0] + '">' + esc(q.rf[1]) + '</a>'] : []).concat((q.sv || []).map(function (s) { return '<a href="/' + s[1] + '">' + esc(s[0]) + '</a>'; }))
      .concat((q.dc || []).map(function (d) { return '<a href="' + esc(d[0]) + '" rel="noopener" target="_blank">' + esc(d[1]) + '</a>'; }));
    return '<div class="aw-sexp"><h4>Why the answer is right</h4><p>' + q.y + '</p>' +
      '<h4>Why the other options are wrong</h4><ul>' + wrong.map(function (i, n) { return '<li><strong>' + 'ABCDEFGH'[i] + '.</strong> ' + (q.w[n] || '') + '</li>'; }).join('') + '</ul>' +
      (q.ar ? '<h4>' + esc(A.arLabel || 'Architecture') + '</h4><p>' + q.ar + '</p>' : '') +
      (q.tp ? '<h4>Exam tip</h4><p>' + q.tp + '</p>' : '') +
      (q.kw && q.kw.length ? '<h4>Exam keywords</h4><p>' + q.kw.map(function (k) { return '<span class="py-chip">' + esc(k) + '</span>'; }).join(' ') + '</p>' : '') +
      (links.length ? '<h4>Revise</h4><p>' + links.join(' · ') + '</p>' : '') + '</div>';
  }
  function codeHtml(q) { return q.cd ? '<pre class="aw-qcode"><code>' + esc(q.cd.body) + '</code></pre>' : ''; }
  function reqHtml(q) {
    return (q.pb ? '<p>' + q.pb + '</p>' : '') + (q.rq || q.cn ? '<div class="aw-reqs">' +
      (q.rq ? '<div><h4>Requirements</h4><ul>' + q.rq.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul></div>' : '') +
      (q.cn ? '<div><h4>Constraints</h4><ul>' + q.cn.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul></div>' : '') + '</div>' : '');
  }

  // ---------------------------------------------------------------- scenario practice
  var SK = A.sk || 'mt_awsscen_v1';
  var scen = $('.aw-scen');
  if (scen) {
    var exam = scen.getAttribute('data-exam'), QS = [], shownN = 10;
    var st = function () { var d = get(SK) || {}; d[exam] = d[exam] || {}; return d; };
    var F = {}; $$('.aw-sfilter [data-f]').forEach(function (s) { F[s.getAttribute('data-f')] = s; });
    var sp = params();
    if (sp.get('dom') && F.dom) F.dom.value = sp.get('dom');
    if (sp.get('svc') && F.svc) { F.svc.value = sp.get('svc'); if (F.kind) F.kind.value = ''; }
    if (sp.get('kind') === 'all' && F.kind) F.kind.value = '';
    var match = function (q) {
      var k = F.kind ? F.kind.value : 'scenario';
      return (!F.dom.value || q.d === F.dom.value) && (!F.svc.value || q.s.indexOf(F.svc.value) > -1) && (!F.df.value || q.df === F.df.value) &&
        (!F.tg.value || q.tg.indexOf(F.tg.value) > -1) && (k === '' || (k === 'scenario' ? !!q.pb : q.ty === 'multi'));
    };
    var card = function (q) {
      var s = st()[exam][q.id], done = s && s.sub;
      return '<article class="aw-sq" id="' + esc(q.id) + '" data-id="' + esc(q.id) + '"><div class="aw-sqmeta"><span>Domain ' + q.d + '</span><span>Task ' + esc(q.t) + '</span>' +
        '<span>' + q.df + '</span>' + (q.ty === 'multi' ? '<span>Multiple response</span>' : '') +
        (s ? '<span class="' + (s.first ? 'is-ok' : 'is-no') + '">First try: ' + (s.first ? 'correct' : 'incorrect') + '</span>' : '') + '</div>' +
        reqHtml(q) + '<h3>' + q.q + (q.ty === 'multi' ? ' <em>(Choose ' + q.a.length + '.)</em>' : '') + '</h3>' + codeHtml(q) +
        optsHtml(q, 'sq-' + q.id, done ? s.a : null, !!done) +
        (done ? '<p class="aw-res ' + (same(s.a, q.a) ? 'ok">Correct.' : 'no">Incorrect: the correct answer is highlighted.') + '</p>' + explainHtml(q) +
          '<button type="button" class="btn btn-line" data-again>Try again</button>' :
          '<button type="button" class="btn btn-rust" data-submit>Submit answer</button><span class="aw-res" data-msg></span>') + '</article>';
    };
    var draw = function () {
      var list = QS.filter(match), cnt = $('.aw-sfilter [data-count]');
      var s = st()[exam], tried = list.filter(function (q) { return s[q.id]; }), ok = tried.filter(function (q) { return s[q.id].first; });
      if (cnt) cnt.textContent = list.length + ' question' + (list.length === 1 ? '' : 's') + ' · ' + tried.length + ' attempted · first-try accuracy ' + pct(ok.length, tried.length) + '%';
      scen.innerHTML = list.slice(0, shownN).map(card).join('') + (list.length > shownN ? '<p><button type="button" class="btn btn-line aw-more-btn" data-more>Show 10 more (' + (list.length - shownN) + ' left)</button></p>' : '') +
        (list.length ? '' : '<p>No questions match these filters.</p>');
    };
    Object.keys(F).forEach(function (k) { F[k].addEventListener('change', function () { shownN = 10; draw(); }); });
    scen.addEventListener('change', function (e) {
      var i = e.target, art = i.closest('.aw-sq'); if (!art || i.type !== 'checkbox') return;
      var q = QS.filter(function (x) { return x.id === art.getAttribute('data-id'); })[0];
      if (i.checked && $$('input:checked', art).length > q.a.length) { i.checked = false; $('[data-msg]', art).textContent = 'Choose ' + q.a.length + '. Clear one first.'; }
    });
    scen.addEventListener('click', function (e) {
      if (e.target.closest('[data-more]')) { shownN += 10; draw(); return; }
      var art = e.target.closest('.aw-sq'); if (!art) return;
      var id = art.getAttribute('data-id'), q = QS.filter(function (x) { return x.id === id; })[0], d = st();
      if (e.target.closest('[data-submit]')) {
        var a = $$('input:checked', art).map(function (x) { return +x.value; });
        if (a.length !== (q.ty === 'multi' ? q.a.length : 1)) { $('[data-msg]', art).textContent = q.ty === 'multi' ? 'Choose ' + q.a.length + ' answers.' : 'Choose an answer.'; return; }
        var prev = d[exam][id];
        d[exam][id] = { a: a, sub: 1, ok: same(a, q.a), first: prev ? prev.first : same(a, q.a), ts: Date.now(), n: (prev ? prev.n : 0) + 1 };
        put(SK, d);
        try { P && P.event && P.event('aws-scenario'); } catch (x) {}
      } else if (e.target.closest('[data-again]')) { d[exam][id].sub = 0; d[exam][id].a = []; put(SK, d); }
      else return;
      art.outerHTML = card(q);
      var n = document.getElementById(id); if (n) n.scrollIntoView({ block: 'nearest' });
    });
    fetchJSON(scen.getAttribute('data-src'), function (data) {
      if (!data) { scen.innerHTML = '<p>The questions could not load. Check your connection and reload the page.</p>'; return; }
      QS = data; draw();
      if (location.hash) { var h = location.hash.slice(1), idx = QS.filter(match).map(function (q) { return q.id; }).indexOf(h); if (idx >= shownN) { shownN = idx + 1; draw(); } var n = document.getElementById(h); if (n) n.scrollIntoView(); }
    });
  }

  // ---------------------------------------------------------------- full mock exams
  var MK = A.mk || 'mt_awsmock_v1';
  var mockApp = $('.aw-mockapp');
  if (mockApp) {
    var M = null, QM = [], tick = null;
    var ms = function () { var d = get(MK) || {}; d.cur = d.cur || {}; d.res = d.res || {}; return d; };
    var save = function () { var d = ms(); d.cur[M.id] = M; put(MK, d); };
    var best = function () {
      var d = ms();
      $$('.aw-mockcard').forEach(function (c) {
        var id = c.getAttribute('data-mock'), r = d.res[id] || [], cur = d.cur[id], b = $('[data-start]', c);
        $('[data-best]', c).textContent = r.length ? 'Last: ' + pct(r[r.length - 1].ok, r[r.length - 1].n) + '% · best ' + Math.max.apply(null, r.map(function (x) { return pct(x.ok, x.n); })) + '% · ' + r.length + ' attempt' + (r.length > 1 ? 's' : '') : 'Not taken yet';
        b.textContent = cur ? 'Resume (' + clock(cur.left) + ' left)' : r.length ? 'Retake' : 'Start';
      });
    };
    var stopT = function () { if (tick) clearInterval(tick); tick = null; };
    var bar = function () {
      var answered = Object.keys(M.ans).length, low = M.left < 600;
      return '<div class="aw-mbar"><strong>' + esc(M.title) + '</strong><span class="aw-clock' + (low ? ' is-low' : '') + '" role="timer" aria-label="Time left">' + clock(M.left) + '</span>' +
        '<span>' + answered + ' of ' + M.ids.length + ' answered · ' + Object.keys(M.flag).length + ' flagged</span>' +
        '<span><button type="button" data-m="review">Review</button> <button type="button" data-m="pause">Save and exit</button></span></div>';
    };
    var dots = function (mode) {
      return '<div class="aw-dots" role="group" aria-label="Question navigator">' + M.ids.map(function (id, i) {
        var c = (M.ans[id] ? ' is-ans' : '') + (M.flag[id] ? ' is-flag' : '') + (i === M.i && mode !== 'review' ? ' is-here' : '');
        return '<button type="button" class="' + c + '" data-go="' + i + '" aria-label="Question ' + (i + 1) + (M.ans[id] ? ', answered' : '') + (M.flag[id] ? ', flagged' : '') + '">' + (i + 1) + '</button>';
      }).join('') + '</div>';
    };
    var byId = {};
    var showQ = function () {
      var id = M.ids[M.i], q = byId[id];
      M.seen = Date.now();
      mockApp.innerHTML = bar() + '<div class="aw-mq"><p class="aw-count">Question ' + (M.i + 1) + ' of ' + M.ids.length + '</p>' + reqHtml(q) +
        '<h3 id="aw-mqt" tabindex="-1">' + q.q + '</h3>' + codeHtml(q) + (q.ty === 'multi' ? '<p class="qc-hint">Choose ' + q.a.length + '.</p>' : '') +
        optsHtml(q, 'mq', M.ans[id], false).replace('class="aw-opts"', 'class="aw-opts aw-mopts"') +
        '<label class="aw-flagl"><input type="checkbox" data-flag' + (M.flag[id] ? ' checked' : '') + '> Flag for review</label>' +
        '<div class="aw-mnav"><button type="button" class="btn btn-line" data-m="prev"' + (M.i ? '' : ' disabled') + '>Previous</button>' +
        (M.i + 1 < M.ids.length ? '<button type="button" class="btn btn-rust" data-m="next">Next</button>' : '<button type="button" class="btn btn-rust" data-m="review">Review and submit</button>') + '</div></div>' + dots();
      var t = $('#aw-mqt'); if (t) t.focus();
    };
    var spend = function () { if (M && M.seen) { var id = M.ids[M.i]; M.tq[id] = (M.tq[id] || 0) + (Date.now() - M.seen) / 1000; M.seen = Date.now(); } };
    var review = function () {
      spend(); M.view = 'review'; save();
      var un = M.ids.filter(function (id) { return !M.ans[id]; }).length, fl = Object.keys(M.flag).length;
      mockApp.innerHTML = bar() + '<div class="aw-mq aw-review"><h2>Review your answers</h2><p>' + (M.ids.length - un) + ' answered, ' + un + ' unanswered, ' + fl + ' flagged. ' +
        'Select a number to go back to a question. Unanswered questions count as incorrect.</p>' + dots('review') +
        '<p><button type="button" class="btn btn-line" data-m="back">Back to the questions</button> <button type="button" class="btn btn-rust" data-m="submit">Submit the exam</button></p></div>';
    };
    var finish = function (timeUp) {
      spend(); stopT();
      var dom = {}, ok = 0;
      M.ids.forEach(function (id) { var q = byId[id], g = same(M.ans[id], q.a); if (g) ok++; dom[q.d] = dom[q.d] || [0, 0, q.dn]; dom[q.d][1]++; if (g) dom[q.d][0]++; });
      var rec = { ts: Date.now(), ok: ok, n: M.ids.length, sec: Math.round(M.total - M.left), dom: dom, ans: M.ans, tq: M.tq, ids: M.ids, timeUp: !!timeUp };
      var d = ms(); d.res[M.id] = (d.res[M.id] || []).concat([rec]).slice(-10); delete d.cur[M.id]; put(MK, d);
      try { P && P.event && P.event('aws-mock-finish'); } catch (x) {}
      result(M.id, rec, M.title);
      M = null; best();
    };
    var result = function (id, rec, title) {
      var p = pct(rec.ok, rec.n);
      var doms = Object.keys(rec.dom).sort().map(function (k) { var x = rec.dom[k]; return '<tr><td>Domain ' + k + ': ' + esc(x[2]) + '</td><td>' + x[0] + ' / ' + x[1] + '</td><td>' + pct(x[0], x[1]) + '%</td></tr>'; }).join('');
      var slow = rec.ids.slice().sort(function (a, b) { return (rec.tq[b] || 0) - (rec.tq[a] || 0); }).slice(0, 5);
      var items = rec.ids.map(function (qid, i) {
        var q = byId[qid]; if (!q) return '';
        var g = same(rec.ans[qid], q.a);
        return '<details><summary>' + (g ? '✓' : '✗') + ' Question ' + (i + 1) + ' · domain ' + q.d + ' · ' + Math.round(rec.tq[qid] || 0) + ' s</summary>' + reqHtml(q) + '<p><strong>' + q.q + '</strong></p>' + codeHtml(q) +
          optsHtml(q, 'r-' + qid, rec.ans[qid], true) + explainHtml(q) + '</details>';
      }).join('');
      mockApp.hidden = false;
      mockApp.innerHTML = '<div class="aw-mq aw-mres"><h2>' + esc(title) + ': result</h2>' + (rec.timeUp ? '<p><strong>Time ran out, so the exam was submitted automatically.</strong></p>' : '') +
        '<p class="aw-big">' + p + '%</p><p>' + rec.ok + ' of ' + rec.n + ' correct in ' + clock(rec.sec) + '. This is your raw percentage. ' + (A.scoreNote || 'It does not convert to an AWS scaled score and does not predict a pass.') + '</p>' +
        '<h3>Results by domain</h3><div class="py-tbl"><table><thead><tr><th>Domain</th><th>Correct</th><th>Score</th></tr></thead><tbody>' + doms + '</tbody></table></div>' +
        '<h3>Time</h3><p>Average ' + Math.round(rec.sec / rec.n) + ' s a question. Longest: ' + slow.map(function (q) { return 'Q' + (rec.ids.indexOf(q) + 1) + ' (' + Math.round(rec.tq[q] || 0) + ' s)'; }).join(', ') + '.</p>' +
        '<h3>Every question with its explanation</h3>' + items +
        '<p><button type="button" class="btn btn-rust" data-retake="' + esc(id) + '">Retake this mock</button> <a class="btn btn-line" href="' + location.pathname.replace(/mock-exams\/.*$/, 'progress/') + '">See my progress</a></p></div>';
      mockApp.scrollIntoView();
    };
    var run = function () {
      stopT();
      tick = setInterval(function () {
        if (document.hidden || !M) return;
        M.left -= 1;
        var c = $('.aw-clock', mockApp); if (c) { c.textContent = clock(M.left); c.classList.toggle('is-low', M.left < 600); }
        if (M.left % 10 === 0) { spend(); save(); }
        if (M.left <= 0) finish(true);
      }, 1000);
    };
    var start = function (card, fresh) {
      var id = card.getAttribute('data-mock'), d = ms();
      fetchJSON(card.getAttribute('data-src'), function (data) {
        if (!data) { mockApp.hidden = false; mockApp.innerHTML = '<p>The mock could not load. Check your connection and reload.</p>'; return; }
        QM = data; byId = {}; QM.forEach(function (q) { byId[q.id] = q; });
        M = !fresh && d.cur[id] && d.cur[id].ids.every(function (x) { return byId[x]; }) ? d.cur[id] :
          { id: id, title: $('h3', card).textContent, ids: shuffle(QM.map(function (q) { return q.id; })), ans: {}, flag: {}, tq: {}, i: 0,
            total: +card.getAttribute('data-min') * 60, left: +card.getAttribute('data-min') * 60 };
        $('.aw-mocks').hidden = true; mockApp.hidden = false;
        save(); run(); if (M.view === 'review') review(); else showQ();
        mockApp.scrollIntoView();
      });
    };
    document.addEventListener('click', function (e) {
      var s = e.target.closest('.aw-mockcard [data-start]');
      if (s) { var card = s.closest('.aw-mockcard'), cur = ms().cur[card.getAttribute('data-mock')]; start(card, !cur); return; }
      var rt = e.target.closest('[data-retake]');
      if (rt) { start($('.aw-mockcard[data-mock="' + rt.getAttribute('data-retake') + '"]'), true); return; }
      if (!M || !mockApp.contains(e.target)) return;
      var g = e.target.closest('[data-go]');
      if (g) { spend(); M.i = +g.getAttribute('data-go'); M.view = ''; save(); showQ(); return; }
      var b = e.target.closest('[data-m]'); if (!b) return;
      var m = b.getAttribute('data-m');
      if (m === 'next' || m === 'prev') { spend(); M.i += m === 'next' ? 1 : -1; save(); showQ(); }
      else if (m === 'review') review();
      else if (m === 'back') { M.view = ''; save(); showQ(); }
      else if (m === 'pause') { spend(); save(); stopT(); M = null; mockApp.hidden = true; $('.aw-mocks').hidden = false; best(); }
      else if (m === 'submit') {
        var un = M.ids.filter(function (id) { return !M.ans[id]; }).length;
        if (window.confirm(un ? un + ' question' + (un > 1 ? 's are' : ' is') + ' unanswered. Submit anyway?' : 'Submit the exam?')) finish(false);
      }
    });
    mockApp.addEventListener('change', function (e) {
      if (!M) return;
      var id = M.ids[M.i], q = byId[id], i = e.target;
      if (i.hasAttribute('data-flag')) { if (i.checked) M.flag[id] = 1; else delete M.flag[id]; save(); $('.aw-mbar', mockApp).outerHTML = bar(); return; }
      if (i.name !== 'mq') return;
      var picked = $$('input[name=mq]:checked', mockApp).map(function (x) { return +x.value; });
      if (q.ty === 'multi' && picked.length > q.a.length) { i.checked = false; picked = picked.filter(function (x) { return x !== +i.value; }); }
      if (picked.length) M.ans[id] = picked; else delete M.ans[id];
      save();
      $('.aw-mbar', mockApp).outerHTML = bar();
      var dd = $('.aw-dots', mockApp); if (dd) dd.outerHTML = dots();
    });
    best();
    var last = params().get('result');
    if (last) { var d0 = ms(), r0 = d0.res[last]; if (r0 && r0.length) { var cd = $('.aw-mockcard[data-mock="' + last + '"]'); fetchJSON(cd.getAttribute('data-src'), function (data) { if (!data) return; data.forEach(function (q) { byId[q.id] = q; }); result(last, r0[r0.length - 1], $('h3', cd).textContent); }); } }
  }

  // ---------------------------------------------------------------- progress model (dashboard, course panel, planner)
  function quizDomains(slug, names) {   // latest five course quizzes, by domain name
    var out = {};
    if (!P || !P.qc) return out;
    var h = (P.qc().h || []).filter(function (r) { return r.ctx === 'cert-' + slug; }).slice(-5);
    h.forEach(function (r) { Object.keys(r.top || {}).forEach(function (t) { out[t] = out[t] || [0, 0]; out[t][0] += r.top[t][0]; out[t][1] += r.top[t][1]; }); });
    return out;
  }
  function model(spec, qs) {
    var done = doneKeys(spec.store), sc = (get(SK) || {})[spec.key] || {}, md = get(MK) || { res: {} }, qd = quizDomains(spec.slug);
    var byQ = {}; (qs || []).forEach(function (q) { byQ[q.id] = q; });
    var lastMock = null;
    (spec.mocks || []).forEach(function (n) { var r = (md.res || {})[spec.key + '-' + n] || []; r.forEach(function (x) { if (!lastMock || x.ts > lastMock.ts) lastMock = x; }); });
    var doms = spec.domains.map(function (d) {
      var t = d.topics.length, dn = d.topics.filter(function (k) { return done[k]; }).length;
      var s = [0, 0];
      Object.keys(sc).forEach(function (id) { var q = byQ[id]; if (q && q.d === d.id) { s[1]++; if (sc[id].first) s[0]++; } });
      var qz = qd[d.name] || [0, 0];
      var pr = [s[0] + qz[0], s[1] + qz[1]];
      var mk = lastMock && lastMock.dom[d.id] ? lastMock.dom[d.id] : null;
      var cov = t ? dn / t : 0, acc = pr[1] ? pr[0] / pr[1] : null, mock = mk ? mk[0] / mk[1] : null;
      var score = 0.4 * cov + 0.4 * (acc || 0) + 0.2 * (mock === null ? (acc || 0) : mock);
      return { id: d.id, name: d.name, w: d.w, total: t, done: dn, cov: cov, acc: acc, prn: pr[1], mock: mock, score: score };
    });
    var ready = Math.round(100 * doms.reduce(function (a, d) { return a + d.score * d.w / 100; }, 0));
    var ans = Object.keys(sc).length + Object.keys(qd).reduce(function (a, k) { return a + qd[k][1]; }, 0);
    var right = Object.keys(sc).filter(function (k) { return sc[k].first; }).length + Object.keys(qd).reduce(function (a, k) { return a + qd[k][0]; }, 0);
    return { doms: doms, ready: ready, done: done, sc: sc, md: md, lastMock: lastMock, answered: ans, right: right };
  }
  function nextLesson(spec, done) { var n = (spec.next || []).filter(function (x) { return !done[x[0]]; }); return n[0] || null; }

  // course dashboard on the Overview page
  var cp = $('[data-course-panel]');
  if (cp) {
    var cs = JSON.parse(cp.getAttribute('data-course-panel')), dk = doneKeys(cs.store);
    var dn = cs.next.filter(function (x) { return dk[x[0]]; }).length, nx = nextLesson(cs, dk);
    $('[data-cp-done]', cp).textContent = dn;
    $('.aw-cprog .dash-track span', cp).style.width = pct(dn, cs.total) + '%';
    if (nx) $('[data-cp-next]', cp).innerHTML = 'Recommended next lesson: <a href="/' + nx[2] + '">' + esc(nx[1]) + '</a>';
    else if (cs.total) $('[data-cp-next]', cp).textContent = 'Every lesson is completed. Keep revising with mocks and cheat sheets.';
    if (dn && nx) { $('[data-cp-start]', cp).hidden = true; var cb = $('[data-cp-continue]', cp); cb.hidden = false; cb.setAttribute('href', '/' + nx[2]); }
  }

  // My Progress
  var dash = $('.aw-dash');
  if (dash) {
    var DS = JSON.parse(dash.getAttribute('data-spec')), CU = '/certifications/' + DS.slug + '/';
    fetchJSON(DS.practice, function (qs) {
      var m = model(DS, qs || []), total = DS.domains.reduce(function (a, d) { return a + d.topics.length; }, 0);
      var tdone = DS.domains.reduce(function (a, d) { return a + d.topics.filter(function (k) { return m.done[k]; }).length; }, 0);
      var labsDone = DS.labs.filter(function (l) { return m.done['l:' + l]; }).length;
      var mocksTaken = DS.mocks.filter(function (n) { return ((m.md.res || {})[DS.key + '-' + n] || []).length; }).length;
      var streak = P && P.streak ? P.streak() : 0;
      var weak = m.doms.slice().sort(function (a, b) { return a.score - b.score || b.w - a.w; }).slice(0, 2);
      var strong = m.doms.filter(function (d) { return d.score > 0; }).sort(function (a, b) { return b.score - a.score || b.w - a.w; })[0];
      var nx = nextLesson(DS, m.done);
      var wrongIds = Object.keys(m.sc).filter(function (k) { return !m.sc[k].ok; });
      var revise = DS.next.filter(function (x) { var t = m.done[x[0]]; if (!t) return false; var days = (Date.now() - t) / 864e5; return days > 6; })
        .sort(function (a, b) { return m.done[a[0]] - m.done[b[0]]; }).slice(0, 5);
      dash.innerHTML = '<ul class="aw-kpis">' +
        '<li><strong>' + pct(tdone, total) + '%</strong><span>course completed (' + tdone + ' of ' + total + ' lessons)</span></li>' +
        '<li><strong>' + m.answered + '</strong><span>questions answered (first tries and course quizzes)</span></li>' +
        '<li><strong>' + (m.answered ? pct(m.right, m.answered) + '%' : '–') + '</strong><span>accuracy</span></li>' +
        '<li><strong>' + mocksTaken + ' / ' + DS.mocks.length + '</strong><span>full mocks taken' + (m.lastMock ? ' · last ' + pct(m.lastMock.ok, m.lastMock.n) + '%' : '') + '</span></li>' +
        '<li><strong>' + labsDone + ' / ' + DS.labs.length + '</strong><span>labs completed</span></li>' +
        '<li><strong>' + streak + '</strong><span>day study streak</span></li>' +
        '<li><strong>' + m.ready + '%</strong><span>readiness estimate (internal, see below)</span></li></ul>' +
        '<section class="rm-box"><h2>Domain progress</h2><ul class="aw-dbars">' + m.doms.map(function (d) {
          return '<li><strong>Domain ' + d.id + ': ' + esc(d.name) + '</strong> <small>' + d.w + '% of the exam · lessons ' + d.done + '/' + d.total +
            ' · practice ' + (d.acc === null ? 'not started' : Math.round(100 * d.acc) + '% of ' + d.prn) + ' · mock ' + (d.mock === null ? 'not taken' : Math.round(100 * d.mock) + '%') +
            ' · estimate ' + Math.round(100 * d.score) + '%</small><span class="dash-track" aria-hidden="true"><span style="width: ' + Math.round(100 * d.score) + '%"></span></span></li>';
        }).join('') + '</ul></section>' +
        '<section class="rm-box"><h2>What to do next</h2><ul>' +
        (strong ? '<li>Strongest domain so far: domain ' + strong.id + ', ' + esc(strong.name) + ' (estimate ' + Math.round(100 * strong.score) + '%).</li>' : '') +
        (nx ? '<li>Next lesson: <a href="/' + nx[2] + '">' + esc(nx[1]) + '</a></li>' : '<li>All lessons completed.</li>') +
        weak.map(function (d) { return '<li>Weak area: domain ' + d.id + ', ' + esc(d.name) + '. <a href="/' + DS.quiz + '?dom=' + d.id + '#quiz-modes">Practise it</a> · <a href="' + CU + 'scenarios/?dom=' + d.id + '">scenarios</a></li>'; }).join('') +
        (wrongIds.length ? '<li>' + wrongIds.length + ' scenario question' + (wrongIds.length > 1 ? 's' : '') + ' still answered wrong: ' + wrongIds.slice(0, 6).map(function (id) { return '<a href="' + CU + 'scenarios/?kind=all#' + esc(id) + '">' + esc(id) + '</a>'; }).join(', ') + '</li>' : '') +
        (revise.length ? '<li>Revise (completed over a week ago): ' + revise.map(function (x) { return '<a href="/' + x[2] + '">' + esc(x[1]) + '</a>'; }).join(' · ') + '</li>' : '') +
        (mocksTaken < DS.mocks.length && tdone > total / 2 ? '<li>Take a full mock exam: <a href="' + CU + 'mock-exams/">mock exams</a></li>' : '') +
        '<li>Your plan: <a href="/' + DS.plan + '">study plan</a></li></ul></section>' +
        (m.lastMock ? '<section class="rm-box"><h2>Mock history</h2><ul>' + DS.mocks.map(function (n) {
          var r = (m.md.res || {})[DS.key + '-' + n] || [];
          return '<li>Mock ' + n + ': ' + (r.length ? r.map(function (x) { return pct(x.ok, x.n) + '% (' + new Date(x.ts).toLocaleDateString('en-GB') + ')'; }).join(', ') + ' · <a href="' + CU + 'mock-exams/?result=' + DS.key + '-' + n + '">review the last attempt</a>' : 'not taken') + '</li>';
        }).join('') + '</ul></section>' : '');
    });
  }

  // ---------------------------------------------------------------- personal study planner
  var PK = A.pk || 'mt_awsplan_v1';
  var pl = $('.aw-planner');
  if (pl) {
    var PS = JSON.parse(pl.getAttribute('data-planner'));
    var ps = function () { var d = get(PK) || {}; return d[PS.key] || null; };
    var psave = function (v) { var d = get(PK) || {}; d[PS.key] = v; put(PK, d); };
    var form = function (v) {
      v = v || {};
      var opt = function (vals, cur, lab) { return vals.map(function (x) { return '<option value="' + x + '"' + (String(cur) === String(x) ? ' selected' : '') + '>' + lab(x) + '</option>'; }).join(''); };
      return '<form class="aw-pform" data-pform>' +
        '<label>Plan length<select name="len">' + opt([15, 30, 60, 90, 'exam'], v.len || 30, function (x) { return x === 'exam' ? 'Until my exam date' : x + ' days'; }) + '</select></label>' +
        '<label>Minutes a day<select name="mpd">' + opt([30, 60, 90, 'custom'], v.custom ? 'custom' : (v.mpd || 30), function (x) { return x === 'custom' ? 'Custom' : x + ' minutes'; }) + '</select></label>' +
        '<label>Custom minutes<input type="number" name="cm" min="15" max="480" step="5" value="' + (v.custom ? v.mpd : 45) + '"></label>' +
        '<label>Start date<input type="date" name="start" value="' + (v.start || iso(today0())) + '"></label>' +
        '<label>Exam date (optional)<input type="date" name="exam" value="' + (v.exam || '') + '"></label>' +
        (PS.accel ? '<label class="aw-pfast"><input type="checkbox" name="fast"' + (v.fast ? ' checked' : '') + '> Accelerated path for experienced Spark and Databricks engineers: skip the lessons in domains where you already score 80% or more (at least 4 answers). ' +
          '<a href="/' + PS.quiz + '?mode=diagnostic#quiz-modes">Take the diagnostic first</a> so the plan knows what you have mastered. Small domains get only one or two diagnostic questions, so add a domain quiz for any domain you want to skip.</label>' : '') +
        '<button type="submit" class="btn btn-rust">' + (v.start ? 'Rebuild my plan' : 'Build my plan') + '</button></form>';
    };
    var weakOrder = function () {   // domains by need: lowest course quiz score first, then by exam weight
      var qd = quizDomains(PS.slug);
      return PS.doms.slice().sort(function (a, b) {
        var sa = qd[a.name] && qd[a.name][1] ? qd[a.name][0] / qd[a.name][1] : 1, sb = qd[b.name] && qd[b.name][1] ? qd[b.name][0] / qd[b.name][1] : 1;
        return sa - sb || b.w - a.w;
      });
    };
    var mastered = function (v) {   // accelerated path: domains scored >= 80% over at least 4 course-quiz answers
      var out = {}; if (!PS.accel || !v.fast) return out;
      var qd = quizDomains(PS.slug);
      PS.doms.forEach(function (d) { var s = qd[d.name]; if (s && s[1] >= 4 && s[0] / s[1] >= 0.8) out[d.id] = d.name; });
      return out;
    };
    var build = function (v) {
      var skip = mastered(v), start = parseDay(v.start), days = v.len === 'exam' ? Math.max(1, Math.round((parseDay(v.exam) - start) / 864e5)) : +v.len;
      var mpd = +v.mpd, learn = Math.round(mpd / 2), prac = Math.round(mpd / 3), rev = mpd - learn - prac;
      var done = doneKeys(PS.store);
      var order = [];
      PS.doms.forEach(function (d) { d.items.forEach(function (it) { if ((!v.skipDone || !done[it[0]]) && !skip[d.id]) order.push({ k: it[0], t: it[1], u: it[2], m: it[3], d: d.id }); }); });
      var finalDays = Math.max(2, Math.min(PS.mocks.length + 3, Math.round(days * 0.2)));
      var studyDays = Math.max(1, days - finalDays);
      var need = order.reduce(function (a, x) { return a + x.m; }, 0), have = 0;
      var plan = [], q = order.slice(), weak = weakOrder();
      for (var n = 1; n <= days; n++) {
        var items = [];
        if (n <= studyDays && n % 7 === 0) {
          items.push(['rev', 'Weekly revision: go back over this week\'s lessons, then retry your incorrect answers', '/' + PS.quiz + '#quiz-modes']);
          items.push(['prac', 'Weak-area quiz (domain ' + weak[0].id + ': ' + weak[0].name + ')', '/' + PS.quiz + '?dom=' + weak[0].id + '#quiz-modes']);
        } else if (n <= studyDays) {
          items.push(['rev', rev + ' min: spaced repetition (the topics listed under “Revise today”) or flashcards', '']);
          var budget = learn, doms = {};
          while (q.length && (budget > 0 || !items.some(function (i) { return i[0] === 'learn'; }))) {
            var x = q[0]; if (budget < x.m * 0.6 && items.some(function (i) { return i[0] === 'learn'; })) break;
            q.shift(); budget -= x.m; have += x.m; doms[x.d] = 1;
            items.push(['learn', x.t, '/' + x.u, x.k]);
          }
          if (!Object.keys(doms).length) items.push(['learn', 'Catch-up or a lab from the labs page', '/' + PS.labs]);
          var dd = Object.keys(doms)[0] || weak[0].id;
          items.push(['prac', prac + ' min: practice questions for domain ' + dd, '/' + PS.quiz + '?dom=' + dd + '#quiz-modes']);
        } else {
          var f = n - studyDays, mocks = PS.mocks.length;
          if (n === days) items.push(['rev', 'Exam eve: last-day cheat sheet only, then rest', '/' + PS.cheat]);
          else if (f <= mocks) items.push(['mock', 'Full mock exam ' + PS.mocks[f - 1] + ' (' + PS.minutes + ' min; save and resume if you need two sittings), then read every explanation', '/' + PS.mock]);
          else items.push(['rev', 'Revise your two weakest domains and every incorrect answer', '/' + PS.quiz + '#quiz-modes']);
          if (n !== days) items.push(['prac', 'Scenario practice on your weakest domain (' + weak[0].name + ')', '/' + PS.scen + '?dom=' + weak[0].id]);
        }
        plan.push(items);
      }
      return { skip: skip, days: days, plan: plan, short: q.length, need: need, mpd: mpd, learn: learn };
    };
    var render = function () {
      var v = ps();
      if (!v) { pl.innerHTML = '<h2>My study plan</h2><p>Choose a length, the minutes you have each day and, if you have booked it, your exam date. ' +
        'With 30 minutes a day the split is 5 minutes of revision, 15 of learning and 10 of practice. Domains you score lowest on in the course quizzes get practice first.</p>' + form(); return; }
      var B = build(v), start = parseDay(v.start), now = today0(), todayN = Math.floor((now - start) / 864e5) + 1;
      var ticks = v.ticks || {}, warn = [];
      if (v.exam) {
        var left = Math.round((parseDay(v.exam) - now) / 864e5);
        if (left < 0) warn.push('Your exam date has passed. Set a new date or start a new plan.');
        else if (left < 15) warn.push('Only ' + left + ' day' + (left === 1 ? '' : 's') + ' to the exam: focus on mocks, weak domains and the last-day cheat sheet.');
        var end = new Date(start.getTime()); end.setDate(end.getDate() + B.days - 1);
        if (v.len !== 'exam' && end > parseDay(v.exam)) warn.push('This plan ends on ' + fmtDay(end) + ', after your exam. Choose a shorter plan or “Until my exam date”.');
      }
      if (PS.accel && v.fast) {
        var sk = Object.keys(B.skip);
        warn.push(sk.length ? 'Accelerated path: lessons skipped for domain' + (sk.length > 1 ? 's ' : ' ') + sk.map(function (id) { return id + ' (' + B.skip[id] + ')'; }).join(', ') +
          ', where your quiz score is 80% or more. Practice and mocks still cover every domain. Rebuild the plan after more quizzes to update this.' :
          'Accelerated path: no domain is mastered yet (80% or more over at least 4 answers), so no lessons are skipped. Take the diagnostic, then rebuild the plan.');
      }
      if (B.short) warn.push(B.short + ' lesson' + (B.short > 1 ? 's do' : ' does') + ' not fit (about ' + Math.round(B.need / 60) + ' hours of lessons, ' + B.learn + ' learning minutes a day). Add minutes a day or choose a longer plan.');
      // behind schedule: learning items on past days not ticked and not completed
      var done = doneKeys(PS.store), behind = 0;
      B.plan.forEach(function (items, i) { if (i + 1 < todayN) items.forEach(function (it, j) { if (it[0] === 'learn' && it[3] && !done[it[3]] && !ticks[(i + 1) + '-' + j]) behind++; }); });
      var recovery = behind ? '<div class="aw-pwarn" role="status">You are ' + behind + ' lesson' + (behind > 1 ? 's' : '') + ' behind. Recovery plan: add 15 minutes a day for the next ' + Math.min(14, behind * 2) +
        ' days, or rebuild the plan from today (completed lessons are skipped). <button type="button" class="btn btn-line" data-replan>Rebuild from today</button></div>' : '';
      // spaced repetition: completed topics due 1, 3, 7 or 14 days after completion
      var due = [];
      PS.doms.forEach(function (d) { d.items.forEach(function (it) { var t = done[it[0]]; if (!t) return; var age = Math.floor((now - new Date(t).setHours(0, 0, 0, 0)) / 864e5); if ([1, 3, 7, 14, 30].indexOf(age) > -1) due.push(it); }); });
      var countdown = v.exam ? (function () { var l = Math.round((parseDay(v.exam) - now) / 864e5); return l >= 0 ? '<strong>' + l + '</strong> day' + (l === 1 ? '' : 's') + ' to your exam · ' : ''; })() : '';
      var tdone = 0, tall = 0;
      var weeks = [];
      B.plan.forEach(function (items, i) {
        var n = i + 1, dt = new Date(start.getTime()); dt.setDate(dt.getDate() + i);
        var lis = items.map(function (it, j) {
          var id = n + '-' + j, on = !!ticks[id] || (it[3] && done[it[3]]); tall++; if (on) tdone++;
          var lab = { rev: 'Revise', learn: 'Learn', prac: 'Practise', mock: 'Mock' }[it[0]];
          return '<li class="' + (on ? 'is-done' : '') + '"><label><input type="checkbox" data-tick="' + id + '"' + (on ? ' checked' : '') + '> <span><strong>' + lab + ':</strong> ' +
            (it[2] ? '<a href="' + esc(it[2]) + '">' + esc(it[1]) + '</a>' : esc(it[1])) + '</span></label></li>';
        }).join('');
        var w = Math.floor(i / 7);
        weeks[w] = (weeks[w] || '') + '<div class="aw-pday' + (n === todayN ? ' is-today" id="plan-day-today' : '') + '"><h4>Day ' + n + ' · ' + fmtDay(dt) + (n === todayN ? ' · today' : '') + '</h4><ul>' + lis + '</ul></div>';
      });
      var curW = Math.max(0, Math.min(weeks.length - 1, Math.floor((todayN - 1) / 7)));
      pl.innerHTML = '<h2>My study plan</h2><p>' + countdown + B.days + '-day plan, ' + B.mpd + ' minutes a day from ' + fmtDay(start) + ' · ' + tdone + ' of ' + tall + ' tasks done · ' +
        (P && P.streak ? P.streak() + '-day streak' : '') + '</p>' +
        '<span class="dash-track" aria-hidden="true"><span style="width: ' + pct(tdone, tall) + '%"></span></span>' +
        warn.map(function (w) { return '<p class="aw-pwarn" role="status">' + esc(w) + '</p>'; }).join('') + recovery +
        '<h3>Revise today (spaced repetition)</h3>' + (due.length ? '<ul>' + due.slice(0, 8).map(function (it) { return '<li><a href="/' + it[2] + '">' + esc(it[1]) + '</a></li>'; }).join('') + '</ul>' :
          '<p class="aw-count">Nothing due. Topics come back 1, 3, 7, 14 and 30 days after you mark them completed.</p>') +
        weeks.map(function (h, i) { return '<details class="aw-pweek"' + (i === curW ? ' open' : '') + '><summary>Week ' + (i + 1) + '</summary>' + h + '</details>'; }).join('') +
        '<div class="aw-pnotes"><h3>Plan notes</h3><textarea rows="3" maxlength="3000" data-pnote placeholder="What to revisit, questions to look up…">' + esc(v.note || '') + '</textarea></div>' +
        '<details><summary>Change the plan</summary>' + form(v) + '<p><button type="button" class="btn btn-line" data-pclear>Delete this plan</button></p></details>';
    };
    pl.addEventListener('submit', function (e) {
      e.preventDefault();
      var f = e.target, old = ps() || {};
      var custom = f.mpd.value === 'custom', mpd = custom ? Math.max(15, Math.min(480, +f.cm.value || 30)) : +f.mpd.value;
      if (f.len.value === 'exam' && !f.exam.value) { window.alert('Add your exam date, or choose a fixed length.'); return; }
      psave({ len: f.len.value === 'exam' ? 'exam' : +f.len.value, mpd: mpd, custom: custom, start: f.start.value || iso(today0()), exam: f.exam.value || '', ticks: {}, note: old.note || '', skipDone: !!old.start, fast: !!(f.fast && f.fast.checked) });
      render();
    });
    pl.addEventListener('change', function (e) {
      var t = e.target.getAttribute && e.target.getAttribute('data-tick'); if (!t) return;
      var v = ps(); v.ticks = v.ticks || {}; if (e.target.checked) v.ticks[t] = Date.now(); else delete v.ticks[t]; psave(v);
      e.target.closest('li').classList.toggle('is-done', e.target.checked);
    });
    pl.addEventListener('input', function (e) { if (e.target.hasAttribute('data-pnote')) { var v = ps(); v.note = e.target.value; psave(v); } });
    pl.addEventListener('click', function (e) {
      if (e.target.closest('[data-replan]')) { var v = ps(); v.start = iso(today0()); v.ticks = {}; v.skipDone = true; if (v.len !== 'exam') v.len = Math.max(15, v.len); psave(v); render(); }
      if (e.target.closest('[data-pclear]') && window.confirm('Delete your study plan? Completed lessons stay completed.')) { var d = get(PK) || {}; delete d[PS.key]; put(PK, d); render(); }
    });
    render();
  }

  // ---------------------------------------------------------------- architect tools
  function tool(id, html, init) { var t = $('.aw-tool[data-tool="' + id + '"] .aw-toolbody'); if (t) { t.innerHTML = html; init(t); } }
  function radios(name, legend, opts) {
    return '<fieldset><legend>' + legend + '</legend>' + opts.map(function (o, i) { return '<label><input type="radio" name="' + name + '" value="' + o[0] + '"' + (i === 0 ? ' checked' : '') + '> ' + o[1] + '</label>'; }).join('') + '</fieldset>';
  }
  function val(box, name) { var i = $('input[name="' + name + '"]:checked', box); return i ? i.value : ''; }
  function ranked(list) {
    list.sort(function (a, b) { return b.s - a.s; });
    return '<ol class="aw-rank">' + list.slice(0, 4).map(function (x, i) { return '<li><strong>' + esc(x.n) + '</strong>' + (i === 0 ? ' · best fit' : '') + '<small>' + x.why.filter(Boolean).join(' ') + '</small></li>'; }).join('') + '</ol>' +
      '<p class="aw-count">A study aid: it scores the main trade-offs only. Check limits and pricing in the official documentation.</p>';
  }

  // 1. CIDR and subnet calculator
  tool('cidr', '<form class="aw-tform"><label>VPC or subnet CIDR<input name="c" value="10.0.0.0/16" size="18" spellcheck="false"></label>' +
    '<label>Split into subnets of /<input name="p" type="number" min="16" max="28" value="20" style="width:5em"></label><button class="btn btn-rust">Calculate</button></form><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var ip2n = function (s) { var p = s.split('.').map(Number); if (p.length !== 4 || p.some(function (x) { return !(x >= 0 && x <= 255) || isNaN(x); })) return null; return ((p[0] << 24) >>> 0) + (p[1] << 16) + (p[2] << 8) + p[3]; };
      var n2ip = function (n) { return [n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255].join('.'); };
      var calc = function () {
        var f = $('form', box), out = $('.aw-tout', box), m = f.c.value.trim().match(/^([\d.]+)\/(\d+)$/), np = +f.p.value;
        if (!m) { out.innerHTML = '<p>Enter a CIDR block such as 10.0.0.0/16.</p>'; return; }
        var ip = ip2n(m[1]), pre = +m[2];
        if (ip === null || pre < 0 || pre > 32) { out.innerHTML = '<p>That is not a valid IPv4 CIDR block.</p>'; return; }
        var size = Math.pow(2, 32 - pre), net = Math.floor(ip / size) * size;
        var notes = [];
        if (net !== ip) notes.push('The address is not the start of the block: the network address is ' + n2ip(net) + '.');
        if (pre < 16 || pre > 28) notes.push('AWS allows VPC and subnet blocks from /16 to /28.');
        var priv = (net >>> 24 === 10) || (net >>> 20 === 0xAC1) || (net >>> 16 === 0xC0A8) || (net >>> 22 === (100 << 2 | 1));
        if (!priv) notes.push('This is not an RFC 1918 private range (10/8, 172.16/12, 192.168/16) or 100.64/10: avoid public ranges for a VPC.');
        var html = '<div class="py-tbl"><table><tbody><tr><th>Network</th><td>' + n2ip(net) + '/' + pre + '</td></tr><tr><th>Range</th><td>' + n2ip(net) + ' to ' + n2ip(net + size - 1) + '</td></tr>' +
          '<tr><th>Addresses</th><td>' + size.toLocaleString() + '</td></tr><tr><th>Usable in an AWS subnet</th><td>' + (pre <= 28 ? (size - 5).toLocaleString() + ' (AWS reserves 5: network, VPC router, DNS, future use, broadcast)' : 'too small for a subnet') + '</td></tr></tbody></table></div>';
        if (np >= pre && np <= 28) {
          var sub = Math.pow(2, 32 - np), cnt = size / sub;
          html += '<h3>' + cnt.toLocaleString() + ' subnets of /' + np + ' (' + (sub - 5) + ' usable addresses each)</h3><div class="py-tbl"><table><thead><tr><th>#</th><th>CIDR</th><th>First usable</th><th>Last usable</th></tr></thead><tbody>' +
            Array.apply(null, Array(Math.min(cnt, 64))).map(function (_, i) { var s = net + i * sub; return '<tr><td>' + (i + 1) + '</td><td>' + n2ip(s) + '/' + np + '</td><td>' + n2ip(s + 4) + '</td><td>' + n2ip(s + sub - 2) + '</td></tr>'; }).join('') +
            '</tbody></table></div>' + (cnt > 64 ? '<p class="aw-count">First 64 shown.</p>' : '');
        } else if (np < pre) notes.push('The subnet prefix must be the same as or longer than the block prefix.');
        out.innerHTML = (notes.length ? '<ul>' + notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul>' : '') + html;
      };
      box.addEventListener('submit', function (e) { e.preventDefault(); calc(); }); calc();
    });

  // 2. Disaster recovery selector
  tool('dr', '<div class="aw-qs">' + radios('rto', 'Recovery time objective (how long can the workload be down?)', [['24', 'Hours to a day'], ['4', 'A few hours'], ['0.5', 'Minutes (under an hour)'], ['0', 'Near zero']]) +
    radios('rpo', 'Recovery point objective (how much data can you lose?)', [['24', 'Up to a day'], ['1', 'Up to an hour'], ['0.1', 'Minutes'], ['0', 'Near zero']]) +
    radios('bud', 'Budget for standby resources', [['low', 'As low as possible'], ['mid', 'Moderate'], ['high', 'Business-critical: cost is secondary']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var rto = +val(box, 'rto'), rpo = +val(box, 'rpo'), bud = val(box, 'bud');
        var S = [
          { n: 'Backup and restore', rto: 24, rpo: 24, c: 0, why: ['Cheapest: only backups (AWS Backup, snapshots, S3 replication) in the recovery Region.', 'Recovery means provisioning everything from IaC and restoring data: hours.'] },
          { n: 'Pilot light', rto: 4, rpo: 0.1, c: 1, why: ['Data is replicated continuously (for example Aurora Global Database or DynamoDB global tables); core infrastructure exists but compute is off or minimal.', 'Recovery: start and scale compute, switch DNS. Tens of minutes to hours.'] },
          { n: 'Warm standby', rto: 0.5, rpo: 0.1, c: 2, why: ['A scaled-down but working copy runs in the recovery Region and can take traffic.', 'Recovery: scale out and fail over with Route 53 or Application Recovery Controller. Minutes.'] },
          { n: 'Multi-site active/active', rto: 0, rpo: 0, c: 3, why: ['Full capacity in two or more Regions serving traffic; data replicated with near-zero lag.', 'Highest cost and complexity: conflict handling and global routing are needed.'] }];
        var bc = { low: 0, mid: 2, high: 3 }[bud];
        S.forEach(function (s) {
          s.s = 10 - (s.rto > rto ? 6 : 0) - (s.rpo > rpo ? 6 : 0) - Math.max(0, s.c - bc) * 2 - s.c * 0.5;
          if (s.rto > rto) s.why.push('Too slow for your RTO.'); if (s.rpo > rpo) s.why.push('Loses more data than your RPO allows.');
          if (s.c > bc) s.why.push('Costs more than your standby budget.');
        });
        $('.aw-tout', box).innerHTML = ranked(S) + '<p>Within one Region, Multi-AZ deployments handle the loss of an Availability Zone; these strategies are for losing a Region.</p>';
      };
      box.addEventListener('change', calc); calc();
    });

  // 3. Compute service selector
  tool('service', '<div class="aw-qs">' + radios('wl', 'Workload', [['web', 'Web app or API'], ['event', 'Event-driven functions'], ['batch', 'Batch or scheduled jobs'], ['legacy', 'Needs OS access or licences']]) +
    radios('pkg', 'Packaging', [['any', 'No preference'], ['ctr', 'Containers'], ['code', 'Code only']]) +
    radios('run', 'Longest single run', [['short', 'Under 15 minutes'], ['long', 'Longer or always on']]) +
    radios('ops', 'Operations', [['none', 'Least operational overhead'], ['k8s', 'We standardise on Kubernetes'], ['ctl', 'Full control']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var wl = val(box, 'wl'), pkg = val(box, 'pkg'), run = val(box, 'run'), ops = val(box, 'ops');
        var L = [
          { n: 'AWS Lambda', s: (wl === 'event' ? 4 : wl === 'web' ? 2 : 0) + (run === 'short' ? 2 : -6) + (ops === 'none' ? 2 : 0) + (pkg === 'ctr' ? 0 : 1) - (wl === 'legacy' ? 6 : 0), why: ['Pay per request, scales to zero, no servers.', run === 'long' ? 'Hard limit of 15 minutes per invocation.' : ''] },
          { n: 'Amazon ECS on AWS Fargate', s: (pkg === 'ctr' ? 3 : 1) + (wl === 'web' || wl === 'batch' ? 2 : 0) + (ops === 'none' ? 2 : 0) - (ops === 'k8s' ? 2 : 0) - (wl === 'legacy' ? 3 : 0), why: ['Containers without managing instances; long-running tasks are fine.'] },
          { n: 'Amazon EKS', s: (ops === 'k8s' ? 5 : -1) + (pkg === 'ctr' ? 2 : 0) - (ops === 'none' ? 2 : 0), why: ['Managed Kubernetes control plane: choose it when teams already use Kubernetes tooling.'] },
          { n: 'Amazon EC2 with Auto Scaling', s: (wl === 'legacy' ? 5 : 1) + (ops === 'ctl' ? 3 : 0) - (ops === 'none' ? 2 : 0), why: ['Full OS control, any software or licence; you patch and manage it.'] },
          { n: 'AWS Batch', s: (wl === 'batch' ? 4 : -3) + (run === 'long' ? 1 : 0), why: ['Queues and runs batch jobs on managed compute (including Fargate and Spot).'] },
          { n: 'AWS App Runner', s: (wl === 'web' ? 3 : -3) + (ops === 'none' ? 2 : 0) + (pkg !== 'any' ? 1 : 0) - (run === 'short' ? 0 : 0), why: ['Simplest path from code or a container image to a scaled HTTPS service.'] },
          { n: 'AWS Elastic Beanstalk', s: (wl === 'web' ? 2 : 0) + (pkg === 'code' ? 1 : 0) + (ops === 'ctl' ? 1 : 0), why: ['Managed platform for classic web apps on EC2 that you can still customise.'] }];
        $('.aw-tout', box).innerHTML = ranked(L);
      };
      box.addEventListener('change', calc); calc();
    });

  // 4. S3 storage class selector
  tool('storage', '<div class="aw-qs">' + radios('acc', 'How often is the data read?', [['hot', 'Frequently'], ['month', 'About once a month'], ['qtr', 'A few times a year'], ['year', 'Rarely: compliance or archive'], ['unk', 'Unknown or changing']]) +
    radios('ret', 'How fast must a read return?', [['ms', 'Milliseconds'], ['min', 'Minutes to a few hours'], ['hrs', '12 hours or more is fine']]) +
    radios('az', 'Can it be lost if one Availability Zone is lost?', [['no', 'No: keep it across AZs'], ['yes', 'Yes: it can be recreated']]) +
    radios('lat', 'Single-digit millisecond latency for compute in one AZ?', [['no', 'No'], ['yes', 'Yes']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var acc = val(box, 'acc'), ret = val(box, 'ret'), az = val(box, 'az'), lat = val(box, 'lat');
        var L = [
          { n: 'S3 Standard', s: (acc === 'hot' ? 5 : 0) + (ret === 'ms' ? 1 : 0), why: ['Frequent access, no retrieval fee, multi-AZ.'] },
          { n: 'S3 Intelligent-Tiering', s: (acc === 'unk' ? 6 : 1) + (ret === 'ms' ? 1 : 0), why: ['Moves objects between access tiers automatically for a small monitoring fee per object; no retrieval fees.'] },
          { n: 'S3 Standard-IA', s: (acc === 'month' ? 5 : 0) + (ret === 'ms' ? 1 : -2) + (az === 'yes' ? -1 : 0), why: ['Infrequent access with millisecond reads; retrieval fee and 30-day minimum.'] },
          { n: 'S3 One Zone-IA', s: (acc === 'month' ? 4 : 0) + (az === 'yes' ? 2 : -8) + (ret === 'ms' ? 1 : 0), why: ['Cheaper than Standard-IA but stored in one AZ: only for data you can recreate.'] },
          { n: 'S3 Glacier Instant Retrieval', s: (acc === 'qtr' ? 5 : 0) + (ret === 'ms' ? 1 : 0), why: ['Archive pricing with millisecond reads for data read about once a quarter; 90-day minimum.'] },
          { n: 'S3 Glacier Flexible Retrieval', s: (acc === 'year' ? 3 : acc === 'qtr' ? 1 : 0) + (ret === 'min' ? 3 : ret === 'hrs' ? 1 : -8), why: ['Retrieval from minutes (expedited) to hours; 90-day minimum.'] },
          { n: 'S3 Glacier Deep Archive', s: (acc === 'year' ? 4 : 0) + (ret === 'hrs' ? 4 : -8), why: ['Lowest storage price; retrieval within 12 to 48 hours; 180-day minimum.'] },
          { n: 'S3 Express One Zone', s: (lat === 'yes' ? 8 : -4) + (az === 'yes' ? 1 : -4), why: ['Directory buckets in one AZ for the lowest latency to co-located compute.'] }];
        $('.aw-tout', box).innerHTML = ranked(L) + '<p>Combine classes with S3 Lifecycle rules to move objects as they age.</p>';
      };
      box.addEventListener('change', calc); calc();
    });

  // 5. Database selector
  tool('database', '<div class="aw-qs">' + radios('m', 'Data model', [['rel', 'Relational with joins and transactions'], ['kv', 'Key-value or document, known access patterns'], ['graph', 'Highly connected (graph)'], ['ts', 'Time series'], ['dw', 'Analytics over large history'], ['cache', 'Cache or session store']]) +
    radios('sc', 'Scale and traffic', [['mod', 'Moderate and steady'], ['spiky', 'Spiky or unpredictable'], ['huge', 'Very high request rates']]) +
    radios('g', 'Global users writing in several Regions?', [['no', 'No'], ['yes', 'Yes']]) +
    radios('ops', 'Engine needs', [['any', 'No preference'], ['compat', 'Must stay compatible with MySQL, PostgreSQL or MongoDB'], ['comm', 'Commercial engine (Oracle, SQL Server)']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var m = val(box, 'm'), sc = val(box, 'sc'), g = val(box, 'g'), ops = val(box, 'ops');
        var L = [
          { n: 'Amazon Aurora', s: (m === 'rel' ? 5 : -4) + (sc !== 'mod' ? 1 : 0) + (g === 'yes' ? 1 : 0) + (ops === 'compat' ? 1 : 0) - (ops === 'comm' ? 3 : 0), why: ['MySQL and PostgreSQL compatible, storage replicated six ways across three AZs, up to 15 read replicas; Global Database for cross-Region reads and DR.'] },
          { n: 'Aurora Serverless v2', s: (m === 'rel' ? 4 : -4) + (sc === 'spiky' ? 3 : 0) - (ops === 'comm' ? 3 : 0), why: ['Capacity scales in fine steps with demand: good for variable relational workloads.'] },
          { n: 'Amazon RDS', s: (m === 'rel' ? 4 : -4) + (ops === 'comm' ? 4 : 0) + (sc === 'mod' ? 1 : 0), why: ['Managed MySQL, PostgreSQL, MariaDB, Oracle, SQL Server and Db2 with Multi-AZ.'] },
          { n: 'Amazon DynamoDB', s: (m === 'kv' ? 5 : -3) + (sc === 'huge' ? 3 : sc === 'spiky' ? 2 : 0) + (g === 'yes' ? 3 : 0) - (ops === 'compat' ? 2 : 0), why: ['Serverless key-value and document store with single-digit ms latency at any scale; global tables for multi-Region writes.'] },
          { n: 'Amazon DocumentDB', s: (m === 'kv' ? 2 : -3) + (ops === 'compat' ? 3 : 0), why: ['MongoDB-compatible document database.'] },
          { n: 'Amazon Neptune', s: m === 'graph' ? 8 : -5, why: ['Graph database for relationships: fraud rings, recommendations, knowledge graphs.'] },
          { n: 'Amazon Timestream', s: m === 'ts' ? 8 : -5, why: ['Purpose-built for time-series data such as IoT and metrics.'] },
          { n: 'Amazon Redshift', s: m === 'dw' ? 8 : -5, why: ['Columnar data warehouse for SQL analytics across large history.'] },
          { n: 'Amazon ElastiCache', s: (m === 'cache' ? 7 : -3) + (sc === 'huge' ? 1 : 0), why: ['In-memory cache (Valkey, Redis OSS, Memcached) in front of a database.'] },
          { n: 'Amazon MemoryDB', s: m === 'cache' ? 5 : m === 'kv' ? 1 : -4, why: ['Durable in-memory database when the cache is also the system of record.'] }];
        $('.aw-tout', box).innerHTML = ranked(L);
      };
      box.addEventListener('change', calc); calc();
    });

  // 6. Cost comparison calculator (prices are entered by the learner; none are built in)
  tool('cost', '<p>Enter prices from the <a href="https://aws.amazon.com/pricing/" rel="noopener" target="_blank">official pricing pages</a> for your Region. No prices are built in, because they change and differ by Region.</p>' +
    '<form class="aw-tform"><label>Preset<select name="pre"><option value="">Blank</option><option value="nat">NAT gateway vs gateway endpoint for S3 traffic</option>' +
    '<option value="sp">On-Demand vs Savings Plan for steady compute</option><option value="s3">S3 Standard vs Standard-IA</option></select></label></form>' +
    '<div class="aw-costab"></div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var PRE = { '': [[['Item 1', '', 1]], [['Item 1', '', 1]]],
        nat: [[['NAT gateway hours (per hour)', '', 730], ['NAT data processed (per GB)', '', 1000]], [['Gateway endpoint (no hourly charge)', '0', 1], ['Data through the endpoint (per GB)', '0', 1000]]],
        sp: [[['On-Demand instance (per hour)', '', 730]], [['Savings Plan rate (per hour)', '', 730]]],
        s3: [[['Standard storage (per GB-month)', '', 5000]], [['Standard-IA storage (per GB-month)', '', 5000], ['IA retrieval (per GB)', '', 500]]] };
      var tab = $('.aw-costab', box);
      var rowsHtml = function (side, rows) {
        return '<h3>Option ' + side + '</h3><div class="py-tbl"><table><thead><tr><th>Item</th><th>Unit price (USD)</th><th>Units a month</th><th>Monthly</th></tr></thead><tbody>' +
          rows.map(function (r) { return '<tr><td><input data-n value="' + esc(r[0]) + '" aria-label="Item"></td><td><input data-p type="number" step="any" min="0" value="' + esc(r[1]) + '" placeholder="enter price" aria-label="Unit price"></td>' +
            '<td><input data-q type="number" step="any" min="0" value="' + r[2] + '" aria-label="Units"></td><td data-t>–</td></tr>'; }).join('') +
          '</tbody></table></div><button type="button" class="btn btn-line" data-add="' + side + '">Add a row</button>';
      };
      var load = function (k) { tab.innerHTML = '<div data-side="A">' + rowsHtml('A', PRE[k][0]) + '</div><div data-side="B">' + rowsHtml('B', PRE[k][1]) + '</div>'; calc(); };
      var calc = function () {
        var tot = {}, missing = 0;
        $$('[data-side]', tab).forEach(function (s) {
          var t = 0;
          $$('tbody tr', s).forEach(function (r) {
            var p = $('[data-p]', r).value, q = +$('[data-q]', r).value || 0;
            if (p === '') { missing++; $('[data-t]', r).textContent = '–'; return; }
            var v = +p * q; t += v; $('[data-t]', r).textContent = v.toFixed(2);
          });
          tot[s.getAttribute('data-side')] = t;
        });
        $('.aw-tout', box).innerHTML = missing ? '<p>Enter every unit price to compare (' + missing + ' missing).</p>' :
          '<p><strong>Option A:</strong> ' + tot.A.toFixed(2) + ' USD a month · <strong>Option B:</strong> ' + tot.B.toFixed(2) + ' USD a month · ' +
          (tot.A === tot.B ? 'the same.' : 'option ' + (tot.A < tot.B ? 'A' : 'B') + ' is cheaper by ' + Math.abs(tot.A - tot.B).toFixed(2) + ' USD a month (' + (12 * Math.abs(tot.A - tot.B)).toFixed(2) + ' a year).') + '</p>' +
          '<p class="aw-count">Your prices, your assumptions. Data transfer, requests and support are easy to forget: add them as rows.</p>';
      };
      box.addEventListener('input', calc);
      box.addEventListener('change', function (e) { if (e.target.name === 'pre') load(e.target.value); });
      box.addEventListener('click', function (e) { var b = e.target.closest('[data-add]'); if (!b) return; var tb = $('[data-side="' + b.getAttribute('data-add') + '"] tbody', tab), tmp = document.createElement('tbody'); tmp.innerHTML = rowsHtml('', [['New item', '', 1]]).match(/<tr>.*<\/tr>/)[0]; tb.appendChild(tmp.firstChild); calc(); });
      load('');
    });

  // 7. Architecture decision challenge (questions from the architecture patterns and the keyword decoder)
  var chd = $('.aw-chdata');
  if (chd) tool('challenge', '<div class="aw-chq"></div><p><button type="button" class="btn btn-line" data-chnext>Another challenge</button> <span class="aw-count" data-chscore></span></p>', function (box) {
    var CH = JSON.parse(chd.textContent), order = shuffle(CH.map(function (_, i) { return i; })), at = 0, sc = [0, 0];
    var draw = function () {
      var c = CH[order[at % order.length]];
      $('.aw-chq', box).innerHTML = '<p class="aw-count">From: <a href="/' + c.u + '">' + esc(c.from) + '</a></p><div class="aw-check" data-ans="' + c.a.join(',') + '"><p class="aw-cq"><strong>' + c.q + '</strong>' +
        (c.a.length > 1 ? ' <em>(Choose ' + c.a.length + '.)</em>' : '') + '</p><ol class="aw-opts" type="A">' + c.o.map(function (o, i) {
          return '<li><label><input type="' + (c.a.length > 1 ? 'checkbox' : 'radio') + '" name="ch" value="' + i + '"> <span>' + o + '</span></label></li>'; }).join('') +
        '</ol><button type="button" class="py-act aw-go">Check</button><div class="aw-res" hidden></div><details class="aw-why" hidden><summary>Show explanation</summary><p>' + c.x + '</p></details></div>';
    };
    box.addEventListener('click', function (e) {
      if (e.target.closest('[data-chnext]')) { at++; draw(); return; }
      if (e.target.closest('.aw-go')) { setTimeout(function () { var r = $('.aw-res', box); if (r && !r.hasAttribute('data-counted') && /ok|no/.test(r.className)) { r.setAttribute('data-counted', '1'); sc[1]++; if (/ ok/.test(r.className)) sc[0]++; $('[data-chscore]', box).textContent = sc[0] + ' of ' + sc[1] + ' right this session'; } }, 0); }
    });
    draw();
  });
})();
