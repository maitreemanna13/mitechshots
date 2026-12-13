/* Python reference (source: tools/pyref/assets/pyref.js): search, theme, progress, filters and the Python playground.
   Everything is stored in this browser only. Python runs in a module worker (assets/pyref-worker.mjs), started on the first run. */
(function () {
  'use strict';
  var V = (window.MT_PYREF || {}).v || '', P = window.MT_P, root = document.documentElement;
  var $ = function (s, n) { return (n || document).querySelector(s); };
  var $$ = function (s, n) { return Array.prototype.slice.call((n || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  // ---------------------------------------------------------------- saved state: { done: {key: time}, code: {question: text} }
  var KEY = 'mt_pyref_v1';
  function load() {
    var d; try { d = JSON.parse(get(KEY) || '{}'); } catch (e) { d = null; }
    if (!d || typeof d !== 'object') d = {};
    ['done', 'code'].forEach(function (k) { if (!d[k] || typeof d[k] !== 'object') d[k] = {}; });
    return d;
  }
  function save(d) { put(KEY, JSON.stringify(d)); }
  function isDone(k) { return !!load().done[k]; }
  function setDone(el, on) {
    var d = load(), k = el.getAttribute('data-key');
    if (on) d.done[k] = Date.now(); else delete d.done[k];
    save(d);
    // questions also go to My learning, which brings them back for revision
    if (P && P.setDone && k.indexOf('q:') === 0) P.setDone(el.getAttribute('data-url'), on, el.getAttribute('data-title'));
    paint();
  }
  function isBm(el) { return !!(P && P.isBookmarked(el.getAttribute('data-url'))); }

  function count(el) {
    var done = load().done, keys = el.getAttribute('data-keys'), pre = el.getAttribute('data-prefix');
    if (keys) return keys.split(',').filter(function (k) { return done[k]; }).length;
    return Object.keys(done).filter(function (k) { return k.indexOf(pre) === 0; }).length;
  }
  function paint() {
    $$('.py-topic, .py-q, .py-iq').forEach(function (el) {
      var on = isDone(el.getAttribute('data-key')), b = $('[data-act="done"]', el), bm = $('[data-act="bm"]', el), badge = $('.py-donebadge', el);
      if (b) {
        if (!b.hasAttribute('data-label')) b.setAttribute('data-label', b.textContent);
        b.hidden = false; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '✓ Completed' : b.getAttribute('data-label');
      }
      if (bm && P) { var m = isBm(el); bm.hidden = false; bm.setAttribute('aria-pressed', String(m)); bm.textContent = m ? '★ Bookmarked' : '☆ Bookmark'; }
      if (badge) badge.hidden = !on;
    });
    $$('.py-qi').forEach(function (el) { el.classList.toggle('is-done', isDone(el.getAttribute('data-key'))); });
    $$('.py-side a[data-t]').forEach(function (a) { a.classList.toggle('is-done', isDone('t:' + a.getAttribute('data-t'))); });
    $$('.py-toc a').forEach(function (a) {
      var n = document.getElementById(decodeURIComponent(a.hash.slice(1))), k = n && n.getAttribute('data-key');
      a.classList.toggle('is-done', !!k && isDone(k));
    });
    $$('.py-prog').forEach(function (el) { el.textContent = count(el) + ' of ' + el.getAttribute('data-total') + ' completed'; });
    $$('.py-bar1').forEach(function (el) {
      var p = Math.min(100, Math.round(100 * count(el) / el.getAttribute('data-total')));
      el.innerHTML = '<b style="width: ' + p + '%"></b>'; el.hidden = !p;
    });
    var st = $('.py-stats');
    if (st) {
      var d = load().done, t = 0, q = 0;
      Object.keys(d).forEach(function (k) { if (k[0] === 't') t++; else if (k[0] === 'q') q++; });
      st.hidden = !(t || q);
      st.innerHTML = '<span>Your progress:</span><span>' + t + ' of ' + st.getAttribute('data-total-t') + ' topics</span><span>' + q + ' of ' + st.getAttribute('data-total-q') + ' questions</span>';
    }
  }
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-act]');
    if (!b) return;
    var el = b.closest('[data-key]');
    if (!el) return;
    if (b.getAttribute('data-act') === 'done') setDone(el, b.getAttribute('aria-pressed') !== 'true');
    else if (P) { P.toggleBookmark({ url: el.getAttribute('data-url'), title: 'Python: ' + el.getAttribute('data-title'), kind: 'question', track: 'adv' }); paint(); }
  });

  // ---------------------------------------------------------------- theme and topic list
  var theme = $('.py-theme');
  function paintTheme() { var on = root.getAttribute('data-py-theme') === 'dark'; theme.textContent = on ? 'Light mode' : 'Dark mode'; theme.setAttribute('aria-pressed', String(on)); }
  if (theme) {
    theme.hidden = false; paintTheme();
    theme.addEventListener('click', function () {
      var on = root.getAttribute('data-py-theme') !== 'dark';
      if (on) root.setAttribute('data-py-theme', 'dark'); else root.removeAttribute('data-py-theme');
      put('mt_py_theme', on ? 'dark' : 'light'); paintTheme();
    });
  }
  var side = $('.py-side'), sideBtn = $('.py-sidebtn'), wide = window.matchMedia('(min-width: 1001px)');
  if (side && sideBtn) {
    var paintSide = function () { sideBtn.setAttribute('aria-expanded', String(wide.matches ? root.getAttribute('data-py-side') !== '0' : root.classList.contains('py-open'))); };
    var closeSide = function (focus) { root.classList.remove('py-open'); paintSide(); if (focus) sideBtn.focus(); };
    sideBtn.hidden = false; paintSide();
    sideBtn.addEventListener('click', function () {
      if (wide.matches) {
        var hide = root.getAttribute('data-py-side') !== '0';
        if (hide) root.setAttribute('data-py-side', '0'); else root.removeAttribute('data-py-side');
        put('mt_py_side', hide ? '0' : '1');
      } else { root.classList.add('py-open'); $('.py-sideclose', side).focus(); }
      paintSide();
    });
    $('.py-sideclose', side).addEventListener('click', function () { closeSide(true); });
    side.addEventListener('click', function (ev) { if (ev.target.closest('a')) closeSide(); });
    document.addEventListener('click', function (ev) { if (root.classList.contains('py-open') && !side.contains(ev.target) && !sideBtn.contains(ev.target)) closeSide(); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && root.classList.contains('py-open')) closeSide(true); });
    if (wide.addEventListener) wide.addEventListener('change', function () { closeSide(); });
    var cur = $('.py-side [aria-current]');
    if (cur && wide.matches) side.scrollTop = Math.max(0, cur.offsetTop - 120);
  }

  // ---------------------------------------------------------------- search
  var find = $('#py-find'), found = $('#py-found'), index = null, pick = -1;
  if (find) {
    find.disabled = false;
    if (window.innerWidth < 700) find.placeholder = 'Search';
    var loadIndex = function () { if (!index) index = fetch('assets/pyref-index.json?v=' + V).then(function (r) { return r.json(); }).catch(function () { index = null; return []; }); return index; };
    var closeFind = function () { found.hidden = true; find.setAttribute('aria-expanded', 'false'); find.removeAttribute('aria-activedescendant'); pick = -1; };
    var show = function () {
      var words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
      if (!words.length) { closeFind(); return; }
      loadIndex().then(function (rows) {
        var hits = [];
        rows.forEach(function (r, i) {
          var t = r.t.toLowerCase(), all = t + ' ' + r.k.toLowerCase() + ' ' + r.w.toLowerCase(), s = 0;
          for (var j = 0; j < words.length; j++) {
            if (all.indexOf(words[j]) < 0) return;
            s += t.indexOf(words[j]) === 0 ? 4 : t.indexOf(' ' + words[j]) >= 0 ? 3 : t.indexOf(words[j]) >= 0 ? 2 : 0;
          }
          hits.push([s + (r.u.indexOf('practice/') < 0 ? 1 : 0), i, r]);
        });
        hits.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
        pick = -1;
        found.innerHTML = hits.slice(0, 12).map(function (h, i) {
          return '<li role="option" id="py-f' + i + '" aria-selected="false"><a tabindex="-1" href="' + esc(h[2].u) + '">' + esc(h[2].t) + '<small>' + esc(h[2].k) + '</small></a></li>';
        }).join('') || '<li><p>Nothing found. Try a shorter word.</p></li>';
        found.hidden = false; find.setAttribute('aria-expanded', 'true');
      });
    };
    find.addEventListener('focus', loadIndex, { once: true });
    find.addEventListener('input', show);
    find.addEventListener('keydown', function (ev) {
      var opts = $$('[role="option"]', found);
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        if (!opts.length) return;
        ev.preventDefault();
        pick = (pick + (ev.key === 'ArrowDown' ? 1 : -1) + opts.length) % opts.length;
        opts.forEach(function (o, i) { o.setAttribute('aria-selected', String(i === pick)); });
        opts[pick].scrollIntoView({ block: 'nearest' }); find.setAttribute('aria-activedescendant', opts[pick].id);
      } else if (ev.key === 'Enter') { var o = opts[Math.max(0, pick)]; if (o && !found.hidden) { ev.preventDefault(); $('a', o).click(); closeFind(); } }
      else if (ev.key === 'Escape') { if (!found.hidden) ev.preventDefault(); closeFind(); }
    });
    found.addEventListener('click', function () { setTimeout(closeFind, 0); });
    document.addEventListener('click', function (ev) { if (!ev.target.closest('.py-search')) closeFind(); });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === '/' && !ev.ctrlKey && !ev.metaKey && !/^(INPUT|TEXTAREA|SELECT)$/.test((ev.target || {}).tagName)) { ev.preventDefault(); find.focus(); }
    });
  }

  // ---------------------------------------------------------------- "on this page"
  var links = $$('.py-toc a'), spot = links.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
  if (links.length) {
    var tick = null, spy = function () {
      tick = null; var at = -1;
      spot.forEach(function (n, i) { if (n && !n.hidden && n.getBoundingClientRect().top < 190) at = i; });
      links.forEach(function (a, i) { a.classList.toggle('is-on', i === at); });
      if (at >= 0) { var box = $('.py-toc'), a = links[at]; if (a.offsetTop < box.scrollTop || a.offsetTop > box.scrollTop + box.clientHeight - 40) box.scrollTop = a.offsetTop - 80; }
    };
    window.addEventListener('scroll', function () { if (!tick) tick = setTimeout(spy, 120); }, { passive: true });
    spy();
  }

  // ---------------------------------------------------------------- copy and download
  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise(function (ok, bad) {
      var a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0'; document.body.appendChild(a); a.select();
      try { if (document.execCommand('copy')) ok(); else bad(); } catch (e) { bad(e); } a.remove();
    });
  }
  function codeOf(ex) { var ed = $('.py-editor', ex); return ed ? ed.value : $('.py-code', ex).textContent; }
  $$('.py-copy, .py-dl, .py-run1').forEach(function (b) { b.hidden = false; });
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.py-copy, .py-dl, .py-run1');
    if (!b) return;
    var ex = b.closest('.py-ex');
    if (b.classList.contains('py-copy')) {
      copyText(codeOf(ex)).then(function () { b.textContent = 'Copied'; }, function () { b.textContent = 'Select and copy'; });
      setTimeout(function () { b.textContent = 'Copy'; }, 1800);
    } else if (b.classList.contains('py-dl')) {
      var own = b.closest('[id]'), a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([codeOf(ex) + '\n'], { type: 'text/x-python' })); a.download = (own ? own.id : 'example').replace(/-/g, '_') + '.py';
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    } else { mountExample(ex, b); }
  });

  // ---------------------------------------------------------------- Python engine
  var LIMIT = 20000, worker = null, ready = null, seq = 0, waiting = {};
  function engine() {
    if (worker) return ready;
    var w = worker = new Worker('assets/pyref-worker.mjs?v=' + V, { type: 'module' });
    ready = new Promise(function (resolve) {
      w.onmessage = function (ev) {
        var m = ev.data;
        if ('ready' in m) { if (!m.ready) drop(); resolve(m); return; }
        var f = waiting[m.id]; if (f) f(m);
      };
      w.onerror = function (ev) {
        if (ev.preventDefault) ev.preventDefault();
        if (worker === w) drop();
        resolve({ ready: false, error: 'The Python engine could not start. Check the connection, or try a current version of Chrome, Edge, Firefox or Safari.' });
        failAll('The Python engine stopped. Run the code again.');
      };
    });
    return ready;
  }
  function drop() { if (worker) { worker.terminate(); worker = null; ready = null; } }
  function failAll(text) { Object.keys(waiting).forEach(function (k) { var f = waiting[k]; delete waiting[k]; f({ error: text }); }); }
  function stopAll() { drop(); failAll('Stopped.'); if (startStop) { startStop(); startStop = null; } }
  var startStop = null;
  // status(text) is called while loading; resolves with { result } or { error }
  function python(msg, status) {
    var fresh = !worker;
    status(fresh ? 'Loading Python (about 13 MB the first time, then cached)…' : 'Running…');
    return Promise.race([engine(), new Promise(function (r) { startStop = function () { r({ ready: false, error: 'Stopped.' }); }; })]).then(function (st) {
      startStop = null;
      if (!st.ready) return { error: st.error };
      return new Promise(function (resolve) {
        var id = msg.id = ++seq, timer = null;
        function end(m) { clearTimeout(timer); delete waiting[id]; if (m.error && /fatal/i.test(m.error)) drop(); resolve(m); }
        waiting[id] = function (m) {
          if (m.phase === 'packages') { status('Downloading ' + m.names.join(', ') + ' (3 to 20 MB, once per visit)…'); return; }
          if (m.phase === 'run') {
            status('Running…');
            timer = setTimeout(function () { drop(); end({ error: 'Stopped after ' + LIMIT / 1000 + ' seconds. Is there an endless loop?' }); }, LIMIT);
            return;
          }
          end(m);
        };
        worker.postMessage(msg);
      });
    });
  }

  // ---------------------------------------------------------------- editor
  var TOKEN = new RegExp("(#[^\\n]*)|((?:[rbftuRBFTU]{0,2})(?:\"\"\"[\\s\\S]*?\"\"\"|\\'\\'\\'[\\s\\S]*?\\'\\'\\'|\"(?:[^\"\\\\\\n]|\\\\.)*\"|\\'(?:[^\\'\\\\\\n]|\\\\.)*\\'))|(@[A-Za-z_][\\w.]*)|\\b(False|None|True|and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield)\\b|\\b(abs|all|any|bool|bytes|dict|enumerate|filter|float|frozenset|getattr|hasattr|hash|id|input|int|isinstance|issubclass|iter|len|list|map|max|min|next|object|open|print|property|range|repr|reversed|round|set|setattr|slice|sorted|staticmethod|classmethod|str|sum|super|tuple|vars|zip)(?=\\()|\\b(\\d[\\d_]*(?:\\.\\d+)?(?:e-?\\d+)?)\\b", 'g'), CLS = ['', 'c', 's', 'd', 'k', 'b', 'n'];
  function highlight(code) {
    var out = '', pos = 0, m;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(code))) {
      if (!m[0]) { TOKEN.lastIndex++; continue; }
      for (var i = 1; i < CLS.length && m[i] === undefined; i++);
      out += esc(code.slice(pos, m.index)) + '<span class="' + (CLS[i] || '') + '">' + esc(m[0]) + '</span>';
      pos = m.index + m[0].length;
    }
    return out + esc(code.slice(pos));
  }
  function editor(ta, onRun) {
    var box = document.createElement('div'), back = document.createElement('pre'), esced = false;
    box.className = 'py-edwrap'; back.setAttribute('aria-hidden', 'true');
    ta.parentNode.insertBefore(box, ta); box.appendChild(back); box.appendChild(ta);
    function draw() { back.innerHTML = highlight(ta.value) + '\n'; sync(); }
    function sync() { back.style.transform = 'translate(' + -ta.scrollLeft + 'px,' + -ta.scrollTop + 'px)'; back.style.width = ta.scrollWidth + 'px'; back.style.height = ta.scrollHeight + 'px'; }
    box.style.overflow = 'hidden';
    function edit(text, a, b) { ta.setRangeText(text, a, b, 'end'); ta.dispatchEvent(new Event('input')); }
    ta.addEventListener('input', draw); ta.addEventListener('scroll', sync);
    ta.addEventListener('keydown', function (ev) {
      var a = ta.selectionStart, b = ta.selectionEnd, v = ta.value, start = v.lastIndexOf('\n', a - 1) + 1;
      if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter') { ev.preventDefault(); onRun(); return; }
      if (ev.key === 'Escape') { esced = true; return; }                       // Escape, then Tab leaves the editor
      if (ev.key === 'Tab' && !ev.altKey && !ev.ctrlKey) {
        if (esced) { esced = false; return; }
        ev.preventDefault();
        if (a !== b || ev.shiftKey) {                                         // indent or dedent the selected lines
          var block = v.slice(start, b), neu = ev.shiftKey ? block.replace(/^ {1,4}/gm, '') : block.replace(/^(?=.)/gm, '    ');
          ta.setRangeText(neu, start, b, a === b ? 'end' : 'select'); ta.dispatchEvent(new Event('input'));
        } else edit('    '.slice((a - start) % 4), a, b);
      } else if (ev.key === 'Enter' && !ev.shiftKey && !ev.altKey) {
        var line = v.slice(start, a), pad = line.match(/^\s*/)[0] + (/:\s*(#.*)?$/.test(line) ? '    ' : '');
        ev.preventDefault(); edit('\n' + pad, a, b);
      } else if (ev.key === 'Backspace' && a === b && a > start && /^ +$/.test(v.slice(start, a)) && (a - start) % 4 === 0) { ev.preventDefault(); edit('', a - 4, a); }
      if (ev.key !== 'Escape') esced = false;
    });
    draw();
    return { redraw: draw };
  }
  function button(text, cls) { var b = document.createElement('button'); b.type = 'button'; b.className = 'py-act ' + (cls || ''); b.textContent = text; return b; }
  function verdict(ok, title, more) { return '<div class="py-verdict' + (ok ? ' is-ok' : '') + '" role="status">' + esc(title) + (more ? '<span>' + esc(more) + '</span>' : '') + '</div>'; }
  function printed(t) { return t ? '<div class="py-olabel">Printed output</div><pre class="py-o" tabindex="0">' + esc(t) + '</pre>' : ''; }

  // buttons, status and result area below an editor; run(kind) returns a promise
  function panel(host, names, run, reset) {
    var acts = document.createElement('div'), res = document.createElement('div'), status = document.createElement('span'), stop = button('Stop'), busy = false, all = [];
    acts.className = 'py-pacts'; res.className = 'py-result'; status.className = 'py-status'; status.setAttribute('aria-live', 'polite');
    function go(i) {
      if (busy) return;
      busy = true; all.forEach(function (b) { b.disabled = true; }); stop.hidden = false;
      var t0 = 0;
      run(names[i][1], function (s) { status.textContent = s; if (s === 'Running…') t0 = Date.now(); }).then(function (html) {
        busy = false; all.forEach(function (b) { b.disabled = false; }); stop.hidden = true;
        status.textContent = t0 ? 'Finished in ' + ((Date.now() - t0) / 1000).toFixed(1) + ' s' : ''; res.innerHTML = html;
      });
    }
    names.forEach(function (n, i) { var b = button(n[0], i === names.length - 1 ? 'py-go' : ''); b.addEventListener('click', function () { go(i); }); all.push(b); acts.appendChild(b); });
    stop.hidden = true; stop.addEventListener('click', stopAll); acts.appendChild(stop);
    var r = button('Reset'); r.addEventListener('click', function () { if (reset()) { res.innerHTML = ''; status.textContent = ''; } }); acts.appendChild(r); all.push(r);
    acts.appendChild(status); host.appendChild(acts); host.appendChild(res);
    return { go: go, acts: acts };
  }

  // an example of the reference becomes an editor on the first Run
  function mountExample(ex, btn) {
    var pre = $('.py-code', ex), first = pre.textContent, ta = document.createElement('textarea'), box = document.createElement('div');
    ta.className = 'py-editor'; ta.value = first; ta.spellcheck = false; ta.setAttribute('wrap', 'off'); ta.setAttribute('autocapitalize', 'off'); ta.setAttribute('aria-label', 'Example code');
    ta.rows = Math.min(24, first.split('\n').length + 1);
    box.className = 'py-live'; pre.parentNode.insertBefore(box, pre); box.appendChild(ta); pre.hidden = true; btn.remove();
    var p = panel(box, [['▶ Run', 'script']], function (kind, status) {
      return python({ kind: 'script', code: ta.value }, status).then(function (m) {
        if (m.error) return verdict(false, m.error);
        var r = m.result;
        return (r.error ? verdict(false, r.error) : '') + (r.stdout ? printed(r.stdout.replace(/\s+$/, '')) : r.error ? '' : verdict(true, 'The code ran and printed nothing.'));
      });
    }, function () { ta.value = first; ed.redraw(); return true; });
    var ed = editor(ta, function () { p.go(0); });
    var label = $$('.py-olabel', ex).pop(); if (label && !label.closest('.py-live')) label.textContent = 'Recorded output';
    p.go(0);
  }

  // ---------------------------------------------------------------- coding questions
  $$('.py-play').forEach(function (box) {
    var q = box.closest('.py-q'), id = q.id, data = JSON.parse($('script', box).textContent), ta = $('.py-editor', box), starter = ta.value, timer = null;
    var old = load().code[id]; if (old) ta.value = old;
    function keep() { var d = load(); if (ta.value === starter) delete d.code[id]; else d.code[id] = ta.value; save(d); }
    ta.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(keep, 400); });
    window.addEventListener('pagehide', keep);
    var p = panel(box, [['▶ Run', 'run'], ['✓ Check', 'check']], function (kind, status) {
      var n = kind === 'run' ? data.shown : data.tests.length;
      return python({ kind: 'tests', code: ta.value, names: data.names, setup: data.setup, tests: data.tests.slice(0, n), expected: data.expected.slice(0, n), packages: data.packages }, status).then(function (m) {
        if (m.error) return verdict(false, m.error);
        var r = m.result, out = printed(r.stdout);
        if (r.error) return verdict(false, 'Your code did not run', r.error) + out;
        var ok = r.tests.filter(function (t) { return t.ok; }).length, html;
        if (ok === n && kind === 'check') { html = verdict(true, 'All ' + n + ' tests passed.', 'Completed. Compare your code with the solution below.'); if (!isDone('q:' + id)) setDone(q, true); }
        else if (ok === n) html = verdict(true, 'The example tests pass.', data.tests.length > n ? 'Press Check to run ' + (data.tests.length - n) + ' additional tests.' : 'Press Check to complete the question.');
        else html = verdict(false, ok + ' of ' + n + ' tests passed.', 'Compare the expected values with your results.');
        return html + '<div class="py-tbl py-tests py-res" tabindex="0"><table><thead><tr><th>Result</th><th>Test</th><th>Expected</th><th>Yours</th></tr></thead><tbody>' + r.tests.map(function (t, i) {
          var x = data.expected[i];
          return '<tr class="' + (t.ok ? 'is-ok' : 'is-fail') + '"><td>' + (t.ok ? '✓ pass' : '✗ fail') + '</td><td><code>' + esc(data.tests[i]) + '</code></td><td><code>' + esc('raises' in x ? x.raises + ' is raised' : x.repr) +
            '</code></td><td><code>' + esc('raises' in t ? t.message : t.repr) + '</code></td></tr>';
        }).join('') + '</tbody></table></div>' + out;
      });
    }, function () {
      if (ta.value !== starter && !window.confirm('Replace your code with the starter code?')) return false;
      ta.value = starter; ed.redraw(); keep(); return true;
    });
    var cp = button('Copy'); cp.addEventListener('click', function () { copyText(ta.value).then(function () { cp.textContent = 'Copied'; setTimeout(function () { cp.textContent = 'Copy'; }, 1500); }); });
    p.acts.insertBefore(cp, $('.py-status', p.acts));
    var ed = editor(ta, function () { p.go(0); });
  });
  $$('.py-hintb').forEach(function (b) {
    var list = $$('.py-hints li', b.closest('.py-q')), n = 0;
    b.hidden = false;
    b.addEventListener('click', function () {
      if (n < list.length) list[n++].hidden = false;
      if (n >= list.length) { b.disabled = true; b.textContent = 'No more hints'; } else b.textContent = 'Next hint';
    });
  });

  // ---------------------------------------------------------------- filters
  var form = $('.py-filters');
  if (form) {
    form.hidden = false;
    var items = $$('.py-q, .py-qi'), ctl = $$('[data-f]', form), none = $('.py-none');
    var apply = function () {
      var f = {}, done = load().done, n = 0;
      ctl.forEach(function (c) { if (c.value.trim()) f[c.getAttribute('data-f')] = c.value.trim(); });
      items.forEach(function (el) {
        var ok = Object.keys(f).every(function (k) {
          if (k === 'text') return el.textContent.toLowerCase().indexOf(f.text.toLowerCase()) >= 0;
          if (k === 'state') return f.state === 'bm' ? isBm(el) : (f.state === 'done') === !!done[el.getAttribute('data-key')];
          return el.getAttribute('data-' + k) === f[k];
        });
        el.hidden = !ok; if (ok) n++;
      });
      $$('.py-qgroup').forEach(function (g) { g.hidden = !$('.py-qi:not([hidden])', g); });
      $('output', form).textContent = n + (n === 1 ? ' question' : ' questions');
      none.hidden = n > 0;
      links.forEach(function (a, i) { a.parentNode.hidden = !!(spot[i] && spot[i].hidden); });
    };
    form.addEventListener('input', apply); form.addEventListener('submit', function (ev) { ev.preventDefault(); });
    apply();
    var rnd = $('.py-random');
    if (rnd) {
      rnd.hidden = false;
      rnd.addEventListener('click', function () {
        var left = items.filter(function (el) { return !el.hidden; }), open = left.filter(function (el) { return !isDone(el.getAttribute('data-key')); });
        if (open.length) left = open;
        if (left.length) $('a', left[Math.floor(Math.random() * left.length)]).click();
      });
    }
  }
  var openAll = $('.py-openall');
  if (openAll) {
    openAll.hidden = false;
    openAll.addEventListener('click', function () {
      var on = openAll.getAttribute('aria-pressed') !== 'true'; openAll.setAttribute('aria-pressed', String(on)); openAll.textContent = on ? 'Close all answers' : 'Open all answers';
      $$('.py-ans').forEach(function (d) { d.open = on; });
    });
  }

  // ---------------------------------------------------------------- cheat sheets
  var cf = $('#py-cfind');
  if (cf) {
    cf.parentNode.hidden = false;
    cf.addEventListener('input', function () {
      var w = cf.value.trim().toLowerCase(), n = 0;
      $$('.py-sheet').forEach(function (s) {
        var title = $('h2', s).textContent.toLowerCase().indexOf(w) >= 0, any = false;
        $$('tbody', s).forEach(function (b) {
          var rows = $$('tr:not(.py-cg)', b), hit = 0, head = $('.py-cg', b), group = title || !!(head && head.textContent.toLowerCase().indexOf(w) >= 0);
          rows.forEach(function (r) { var ok = !w || group || r.textContent.toLowerCase().indexOf(w) >= 0; r.hidden = !ok; if (ok) hit++; });
          b.hidden = !hit; if (hit) any = true; n += hit;
        });
        s.hidden = !any;
      });
      $('#py-ccount').textContent = w ? n + (n === 1 ? ' line' : ' lines') : '';
    });
    var pr = $('.py-print'); pr.hidden = false; pr.addEventListener('click', function () { window.print(); });
  }

  // ---------------------------------------------------------------- links into closed blocks
  function reveal() {
    var n; try { n = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { n = null; }
    if (!n) return;
    for (var p = n; p; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
    n.hidden = false; n.scrollIntoView({ behavior: 'instant' });
  }
  window.addEventListener('hashchange', reveal);
  paint();
  if (location.hash) setTimeout(reveal, 60);
})();
