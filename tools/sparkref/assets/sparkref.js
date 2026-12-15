/* Apache Spark guide (source: tools/sparkref/assets/sparkref.js). Progress, bookmarks, hints and filters of question lists come from
   assets/pyref.js (storage key mt_sparkref_v1); theme, topic list and site search from tools/design/learn.js.
   This file adds: practice editor and self-check, interview filters with random and revision modes, troubleshooting search,
   function directory, configuration and cheat sheet search, executor layout checker, recently viewed pages, copy-link buttons.
   Everything is stored in this browser only. Spark itself never runs in the browser. */
(function () {
  'use strict';
  var $ = function (s, n) { return (n || document).querySelector(s); };
  var $$ = function (s, n) { return Array.prototype.slice.call((n || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise(function (ok, bad) {
      var a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0'; document.body.appendChild(a); a.select();
      try { document.execCommand('copy') ? ok() : bad(); } catch (e) { bad(e); } a.remove();
    });
  }
  function download(name, text) {
    var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/x-python' })); a.download = name;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function flash(b, text, back) { b.textContent = text; setTimeout(function () { b.textContent = back; }, 1600); }
  function words(q) { return q.toLowerCase().split(/\s+/).filter(Boolean); }
  function hasAll(text, ws) { text = text.toLowerCase(); return ws.every(function (w) { return text.indexOf(w) >= 0; }); }
  var page = window.MT_PAGE || {};

  // ---------------------------------------------------------------- current tab visible on narrow screens
  var cur = $('.sp-tabs [aria-current]');
  if (cur && cur.scrollIntoView) { var ul = cur.closest('ul'); ul.scrollLeft = cur.offsetLeft - ul.clientWidth / 2 + cur.clientWidth / 2; }

  // ---------------------------------------------------------------- recently viewed and "continue learning"
  var SEEN = 'mt_sparkref_seen';
  if (page.url) {
    var seen = get(SEEN, []).filter(function (x) { return x && x.u !== page.url; });
    seen.unshift({ u: page.url, t: String(page.title || '').replace(/ · .*$/, ''), at: Date.now() });
    put(SEEN, seen.slice(0, 8));
  }
  var cont = $('.sp-continue');
  if (cont) {
    var list = get(SEEN, []).filter(function (x) { return x.u !== page.url; });
    if (list.length) {
      cont.innerHTML = '<p><strong>Continue learning:</strong> <a class="btn btn-rust" href="' + esc(list[0].u) + '">' + esc(list[0].t) + '</a></p>' +
        (list.length > 1 ? '<p class="sp-recent"><span>Recently viewed:</span> ' + list.slice(1, 6).map(function (x) { return '<a href="' + esc(x.u) + '">' + esc(x.t) + '</a>'; }).join(' · ') + '</p>' : '');
      cont.hidden = false;
    }
  }

  // ---------------------------------------------------------------- copy a link to a topic, question or incident
  $$('[data-url] > .py-acts, [data-url] .py-acts').forEach(function (acts) {
    var host = acts.closest('[data-url]'), b = document.createElement('button');
    b.type = 'button'; b.className = 'py-act sp-link'; b.textContent = 'Copy link';
    b.addEventListener('click', function () {
      var u = new URL(host.getAttribute('data-url'), location.origin + '/').href;
      copyText(u).then(function () { flash(b, 'Link copied', 'Copy link'); }, function () { flash(b, 'Copy failed', 'Copy link'); });
    });
    acts.appendChild(b);
  });

  // ---------------------------------------------------------------- expand or collapse every detail on the page
  $$('.sp-openall').forEach(function (b) {
    var sel = b.getAttribute('data-sel') || '.py-body details.py-more', label = b.textContent;
    b.hidden = false;
    b.addEventListener('click', function () {
      var on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Collapse all' : label;
      $$(sel).forEach(function (d) { if (!d.closest('[hidden]')) d.open = on; });
    });
  });

  // ---------------------------------------------------------------- practice: editor, self-check, download, reset
  var CODE = 'mt_sparkref_code', saved = get(CODE, {});
  $$('.sp-edit').forEach(function (box) {
    var q = box.closest('.sp-q'), id = q.id, ta = $('textarea', box), first = ta.defaultValue, timer;
    if (saved[id]) ta.value = saved[id];
    function keep() { var d = get(CODE, {}); if (ta.value === first) delete d[id]; else d[id] = ta.value; put(CODE, d); }
    ta.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(keep, 400); });
    ta.addEventListener('keydown', function (ev) {
      if (ev.key === 'Tab' && !ev.shiftKey && !ev.ctrlKey && !ev.altKey && ta.selectionStart === ta.selectionEnd) {
        ev.preventDefault(); ta.setRangeText('    ', ta.selectionStart, ta.selectionEnd, 'end'); ta.dispatchEvent(new Event('input'));
      }
    });
    var acts = $('.sp-pacts', box), self = $('.sp-self', box);
    acts.hidden = false;
    $('.sp-copy', box).addEventListener('click', function (ev) { var b = ev.target; copyText(ta.value).then(function () { flash(b, 'Copied', 'Copy'); }); });
    $('.sp-dl', box).addEventListener('click', function () { download(id.replace(/-/g, '_') + '.py', ta.value); });
    $('.sp-reset', box).addEventListener('click', function () {
      if (ta.value !== first && !window.confirm('Replace your code with the starter code?')) return;
      ta.value = first; keep(); self.hidden = true;
    });
    $('.sp-check', box).addEventListener('click', function () {
      var want = $('.sp-want', q), rows = want ? $$('tbody tr', want).length : 0, cols = want ? $$('thead th', want).map(function (t) { return t.textContent; }) : [];
      var empty = ta.value.trim() === first.trim();
      self.innerHTML = '<div class="py-verdict' + (empty ? '' : ' is-ok') + '" role="status">' +
        (empty ? 'Write your solution first: the code is still the starter code.' : 'Self-check: run your code on your computer and compare.') + '<span>' +
        (want ? 'Expected: ' + rows + (rows === 1 ? ' row' : ' rows') + ' with the columns ' + esc(cols.join(', ')) + '. Row order does not matter unless the question asks for a sort.' : 'Expected: the printed lines shown above.') +
        '</span></div><ul class="sp-checklist"><li>Same column names and types?</li><li>Same number of rows, including null handling?</li><li>No Python UDF, collect() or loop where a built-in works?</li></ul>' +
        (empty ? '' : '<div class="py-pacts"><button type="button" class="py-act py-go sp-match">My output matches: mark completed</button><button type="button" class="py-act sp-showsol">Compare with the solution</button></div>');
      self.hidden = false;
      var m = $('.sp-match', self), s = $('.sp-showsol', self);
      if (m) m.addEventListener('click', function () { var d = $('[data-act="done"]', q); if (d && d.getAttribute('aria-pressed') !== 'true') d.click(); m.disabled = true; m.textContent = '✓ Completed'; });
      if (s) s.addEventListener('click', function () { var d = $('.py-sol', q); d.open = true; d.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    });
  });

  // ---------------------------------------------------------------- interview: filters, random question, revision mode
  var iform = $('.sp-ifilters');
  if (iform) {
    var cards = $$('.py-iq'), ictl = $$('[data-i]', iform), inone = $('.py-none'), P = window.MT_P;
    var KEYS = 'mt_sparkref_v1';
    function done() { try { return (JSON.parse(localStorage.getItem(KEYS)) || {}).done || {}; } catch (e) { return {}; } }
    function visible() { return cards.filter(function (c) { return !c.hidden; }); }
    function apply() {
      var f = {}, d = done(), n = 0;
      ictl.forEach(function (c) { if (c.value.trim()) f[c.getAttribute('data-i')] = c.value.trim(); });
      cards.forEach(function (el) {
        var ok = Object.keys(f).every(function (k) {
          if (k === 'text') return hasAll(el.textContent, words(f.text));
          if (k === 'state') return f.state === 'bm' ? !!(P && P.isBookmarked(el.getAttribute('data-url'))) : (f.state === 'done') === !!d[el.getAttribute('data-key')];
          return el.getAttribute('data-' + k) === f[k];
        });
        el.hidden = !ok; if (ok) n++;
      });
      $$('.sp-icat').forEach(function (s) { s.hidden = !$('.py-iq:not([hidden])', s); });
      $('output', iform).textContent = n + (n === 1 ? ' question' : ' questions');
      inone.hidden = n > 0;
    }
    iform.hidden = false;
    iform.addEventListener('input', apply); iform.addEventListener('submit', function (ev) { ev.preventDefault(); });
    apply();
    var rand = $('.sp-rand'), rev = $('.sp-revise'), card = $('.sp-card'), order = [], pos = 0;
    function pick() {
      var left = visible(), d = done(), open = left.filter(function (c) { return !d[c.getAttribute('data-key')]; });
      if (open.length) left = open;
      return left.length ? left[Math.floor(Math.random() * left.length)] : null;
    }
    rand.hidden = false;
    rand.addEventListener('click', function () {
      var c = pick(); if (!c) return;
      $$('.py-iq.is-picked').forEach(function (x) { x.classList.remove('is-picked'); });
      c.classList.add('is-picked'); $('.py-ans', c).open = false; c.scrollIntoView({ behavior: 'smooth', block: 'center' }); $('h3', c).setAttribute('tabindex', '-1'); $('h3', c).focus({ preventScroll: true });
    });
    function show() {
      var c = order[pos];
      if (!c) { card.innerHTML = '<p><strong>Round finished.</strong> ' + order.length + ' questions revised.</p><div class="py-pacts"><button type="button" class="py-act py-go" data-r="again">Start again</button></div>'; return; }
      card.innerHTML = '<p class="sp-cnum">Question ' + (pos + 1) + ' of ' + order.length + ' · ' + esc(c.getAttribute('data-cat')) + '</p><h3>' + $('h3', c).innerHTML + '</h3>' +
        '<div class="sp-cans" hidden>' + $('.py-ans', c).innerHTML.replace(/<summary>.*?<\/summary>/, '') + '</div>' +
        '<div class="py-pacts"><button type="button" class="py-act py-go" data-r="show">Show answer</button><button type="button" class="py-act" data-r="knew" hidden>I knew it</button><button type="button" class="py-act" data-r="next">Next</button></div>';
    }
    rev.hidden = false;
    rev.addEventListener('click', function () {
      var on = rev.getAttribute('aria-pressed') !== 'true';
      rev.setAttribute('aria-pressed', String(on)); rev.textContent = on ? 'Leave revision mode' : 'Revision mode';
      document.body.classList.toggle('sp-revising', on); card.hidden = !on;
      if (on) { order = visible().sort(function () { return Math.random() - 0.5; }); pos = 0; show(); card.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    });
    card.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-r]'); if (!b) return;
      var r = b.getAttribute('data-r');
      if (r === 'show') { $('.sp-cans', card).hidden = false; b.hidden = true; $('[data-r="knew"]', card).hidden = false; }
      else if (r === 'knew') { var d = $('[data-act="done"]', order[pos]); if (d && d.getAttribute('aria-pressed') !== 'true') d.click(); pos++; show(); }
      else if (r === 'next') { pos++; show(); }
      else if (r === 'again') { order = visible().sort(function () { return Math.random() - 0.5; }); pos = 0; show(); }
    });
  }

  // ---------------------------------------------------------------- troubleshooting search
  var tform = $('.sp-tsearch');
  if (tform) {
    var incs = $$('.sp-inc'), tq = $('#sp-tq'), tg = $('#sp-tg'), tn = $('#sp-tn'), tnone = $('.py-none');
    var tapply = function () {
      var ws = words(tq.value), g = tg.value, n = 0;
      incs.forEach(function (el) {
        var ok = (!g || el.getAttribute('data-group') === g) && (!ws.length || hasAll(el.getAttribute('data-words') + ' ' + el.textContent, ws));
        el.hidden = !ok; if (ok) n++;
        if (ws.length && ok && n <= 3) el.open = true;
      });
      $$('.sp-igroup').forEach(function (s) { s.hidden = !$('.sp-inc:not([hidden])', s); });
      tn.textContent = n + (n === 1 ? ' incident' : ' incidents'); tnone.hidden = n > 0;
    };
    tform.hidden = false;
    tform.addEventListener('input', tapply); tform.addEventListener('submit', function (ev) { ev.preventDefault(); });
    var q0 = new URLSearchParams(location.search).get('q'); if (q0) tq.value = q0;
    tapply();
  }

  // ---------------------------------------------------------------- function directory (loaded on demand)
  var ft = $('.sp-ftable');
  if (ft) {
    var fq = $('#sp-fq'), fk = $('#sp-fk'), fn = $('#sp-fn'), body = $('tbody', ft), data = [];
    $('.sp-fdir').hidden = false;
    fq.value = new URLSearchParams(location.search).get('q') || '';
    var fapply = function () {
      var ws = words(fq.value), k = fk.value, rows = data.filter(function (f) {
        return (!k || f.kind === k) && (!ws.length || hasAll(f.name + ' ' + f.what, ws));
      });
      var exact = fq.value.trim().toLowerCase();
      rows.sort(function (a, b) { return (b.name.toLowerCase() === exact) - (a.name.toLowerCase() === exact) || (b.name.toLowerCase().indexOf(exact) === 0) - (a.name.toLowerCase().indexOf(exact) === 0); });
      body.innerHTML = rows.slice(0, 300).map(function (f) {
        return '<tr><th scope="row"><a href="' + esc(f.url) + '" target="_blank" rel="noopener"><code>' + esc(f.name) + '</code></a></th><td>' + esc(f.kind) + '</td><td>' + esc(f.what) + '</td><td>' + esc(f.since) + '</td></tr>';
      }).join('');
      fn.textContent = rows.length + (rows.length === 1 ? ' match' : ' matches') + (rows.length > 300 ? ' (first 300 shown: type more to narrow)' : '');
    };
    fn.textContent = 'Loading…';
    fetch(ft.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (d) { data = d.items; fapply(); }, function () { fn.textContent = 'Could not load the directory.'; });
    fq.addEventListener('input', fapply); fk.addEventListener('change', fapply);
    $('.sp-fdir').addEventListener('submit', function (ev) { ev.preventDefault(); });
  }

  // ---------------------------------------------------------------- search in tables and lists (configuration, cheat sheets)
  var cf = $('#sp-cfind');
  if (cf) {
    cf.parentNode.hidden = false;
    var rowsOf = cf.getAttribute('data-rows'), cc = $('#sp-ccount');
    cf.addEventListener('input', function () {
      var ws = words(cf.value), n = 0;
      $$(rowsOf).forEach(function (r) { var ok = !ws.length || hasAll(r.textContent, ws); r.hidden = !ok; if (ok) n++; });
      $$('.sp-sheet, .sp-cfg').forEach(function (s) {
        var any = !!$(rowsOf.split(',').map(function (x) { return x.trim().replace(/^\.sp-(sheet|cfg)\s+/, '') + ':not([hidden])'; }).join(','), s);
        s.hidden = ws.length > 0 && !any && !hasAll(($('h2', s) || s).textContent, ws);
        var h = s.previousElementSibling; if (h && h.tagName === 'H2' && s.classList.contains('sp-cfg')) h.hidden = s.hidden;
      });
      cc.textContent = ws.length ? n + (n === 1 ? ' line' : ' lines') : '';
    });
  }
  $$('.py-print').forEach(function (b) { b.hidden = false; b.addEventListener('click', function () { window.print(); }); });

  // ---------------------------------------------------------------- project download
  $$('.sp-dlproj').forEach(function (b) {
    var d = JSON.parse($('.sp-proj', b.parentNode).textContent);
    b.hidden = false; b.addEventListener('click', function () { download(d.name, d.code); });
  });

  // ---------------------------------------------------------------- executor layout checker
  var form = $('.sp-cform');
  if (form) {
    var out = $('.sp-cout');
    form.hidden = false;
    var calc = function () {
      var v = {}; $$('input', form).forEach(function (i) { v[i.name] = parseFloat(i.value); });
      var bad = [], warn = [];
      ['nodes', 'ncores', 'nmem', 'ecores', 'emem'].forEach(function (k) { if (!(v[k] > 0)) bad.push('Enter a positive value for every field.'); });
      if (bad.length) { out.innerHTML = '<div class="py-verdict" role="status">' + bad[0] + '</div>'; return; }
      var over = Math.max(0.384, v.emem * (v.factor || 0)), cont = v.emem + over + (v.py || 0);
      var useC = v.ncores - (v.oscores || 0), useM = v.nmem - (v.osmem || 0);
      var byC = Math.floor(useC / v.ecores), byM = Math.floor(useM / cont), per = Math.min(byC, byM), total = per * v.nodes;
      if (v.ecores > useC) bad.push('An executor asks for ' + v.ecores + ' cores, but a node has only ' + useC + ' after the OS share.');
      if (cont > useM) bad.push('An executor container needs ' + cont.toFixed(1) + ' GB (heap ' + v.emem + ' + overhead ' + over.toFixed(1) + (v.py ? ' + Python ' + v.py : '') + '), but a node has only ' + useM + ' GB after the OS share.');
      if (v.tcpus > v.ecores) bad.push('spark.task.cpus (' + v.tcpus + ') is larger than the executor cores (' + v.ecores + '): no task can ever run.');
      if (v.ecores > 5) warn.push('More than 5 cores per executor often slows I/O and GC. 4 to 5 is a common starting point.');
      if (v.emem > 31) warn.push('Heaps above about 31 GB lose compressed object pointers. Two smaller executors usually do better.');
      if (!bad.length && byC > byM) warn.push('Memory limits the layout: ' + (byC - byM) + ' core group(s) per node stay idle. Lower executor memory or overhead to use them.');
      if (!bad.length && byM > byC && (useM - per * cont) > cont) warn.push('About ' + (useM - per * cont).toFixed(0) + ' GB per node is unused. You can raise executor memory.');
      if ((v.factor || 0) < 0.1) warn.push('Overhead below 10% is risky; PySpark jobs often need 20 to 40%.');
      if (bad.length) { out.innerHTML = '<div class="py-verdict" role="status">This layout can never start.<span>' + bad.map(esc).join('<br>') + '</span></div>'; return; }
      var slots = Math.floor(v.ecores / v.tcpus), cores = total * v.ecores, mpc = (v.emem * 1024 - 300) * 0.6 / slots;
      var cmd = 'spark-submit --num-executors ' + Math.max(1, total - 1) + ' --executor-cores ' + v.ecores + ' --executor-memory ' + v.emem + 'g' +
        ' --conf spark.executor.memoryOverhead=' + Math.ceil(over * 1024) + 'm' + (v.py ? ' --conf spark.executor.pyspark.memory=' + v.py + 'g' : '') +
        (v.tcpus > 1 ? ' --conf spark.task.cpus=' + v.tcpus : '') + ' --conf spark.sql.shuffle.partitions=' + Math.max(200, cores * 3) + ' job.py';
      out.innerHTML = '<div class="py-verdict is-ok" role="status">' + per + ' executor' + (per === 1 ? '' : 's') + ' per node, ' + total + ' in total (' + cores + ' cores for tasks).' +
        '<span>Container: ' + cont.toFixed(1) + ' GB = heap ' + v.emem + ' GB + overhead ' + over.toFixed(1) + ' GB' + (v.py ? ' + Python ' + v.py + ' GB' : '') +
        '. Unified memory per executor about ' + Math.round((v.emem * 1024 - 300) * 0.6) + ' MB, about ' + Math.round(mpc) + ' MB of execution memory per running task. One executor slot is left for the driver in cluster mode.</span></div>' +
        (warn.length ? '<ul class="sp-warn">' + warn.map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') + '</ul>' : '') +
        '<div class="py-ex"><div class="py-bar"><span>spark-submit (starting point)</span><span><button type="button" class="py-b sp-cmdcopy">Copy</button></span></div><pre class="py-code" tabindex="0"><code>' + esc(cmd) + '</code></pre></div>';
      $('.sp-cmdcopy', out).addEventListener('click', function (ev) { var b = ev.target; copyText(cmd).then(function () { flash(b, 'Copied', 'Copy'); }); });
    };
    form.addEventListener('input', calc); form.addEventListener('submit', function (ev) { ev.preventDefault(); });
    calc();
  }
})();
