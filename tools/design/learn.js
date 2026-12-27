
/* theme switch and the shared parts of learning pages: topic list, search box, "on this page", code tools (tools/design/learn.js) */
(function () {
  'use strict';
  if (window.MT_LEARN) return; window.MT_LEARN = true;
  var root = document.documentElement;
  var $ = function (s, n) { return (n || document).querySelector(s); };
  var $$ = function (s, n) { return Array.prototype.slice.call((n || document).querySelectorAll(s)); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  // ---------------------------------------------------------------- theme. The inline script in <head> sets it before the first paint.
  function dark() { return root.getAttribute('data-theme') === 'dark'; }
  function setTheme(t) {
    if ((t === 'dark') === dark()) return;
    root.setAttribute('data-theme', t);
    var m = $('meta[name="theme-color"]'); if (m) m.setAttribute('content', t === 'dark' ? '#1b1510' : '#f6ede1');
    document.dispatchEvent(new CustomEvent('mt:theme', { detail: t }));
  }
  $$('[data-theme-toggle]').forEach(function (b) {
    b.addEventListener('click', function () {
      var t = dark() ? 'light' : 'dark', calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      put('mt_theme', t);
      if (document.startViewTransition && !calm) document.startViewTransition(function () { setTheme(t); }); else setTheme(t);
    });
  });
  // the choice also reaches other open tabs; without a saved choice the page follows the system
  window.addEventListener('storage', function (e) { if (e.key === 'mt_theme' && e.newValue) setTheme(e.newValue); });
  var sys = window.matchMedia('(prefers-color-scheme: dark)');
  if (sys.addEventListener) sys.addEventListener('change', function () { if (!get('mt_theme')) setTheme(sys.matches ? 'dark' : 'light'); });

  // ---------------------------------------------------------------- topic list: a column on wide screens, a drawer on small ones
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
    document.addEventListener('keydown', function (ev) {
      if (!root.classList.contains('py-open')) return;
      if (ev.key === 'Escape') closeSide(true);
      else if (ev.key === 'Tab') {                                   // the drawer keeps the focus while it is open
        var f = $$('a, button, input, summary', side).filter(function (x) { return x.offsetParent; }), a = f[0], z = f[f.length - 1];
        if (ev.shiftKey && document.activeElement === a) { ev.preventDefault(); z.focus(); } else if (!ev.shiftKey && document.activeElement === z) { ev.preventDefault(); a.focus(); }
      }
    });
    if (wide.addEventListener) wide.addEventListener('change', function () { closeSide(); });
    var cur = $('.py-side [aria-current]');
    if (cur && wide.matches) side.scrollTop = Math.max(0, cur.offsetTop - 120);
  }

  // chapters of this page in the topic list: filter, subsections, and the chapter being read
  var chaps = side ? $$('[data-ch]', side) : [];
  if (chaps.length) {
    $$('.sd-more', side).forEach(function (b) {
      b.hidden = false;
      b.addEventListener('click', function () { b.setAttribute('aria-expanded', String(b.getAttribute('aria-expanded') !== 'true')); });
    });
    var filter = $('.sd-filter', side), none = $('.sd-none', side);
    if (filter) {
      filter.hidden = false;
      filter.addEventListener('input', function () {
        var q = filter.value.trim().toLowerCase(), n = 0;
        chaps.forEach(function (li) {
          var own = $('a', li).textContent.toLowerCase().indexOf(q) >= 0, any = false, more = $('.sd-more', li);
          $$('ul li', li).forEach(function (s) { var hit = s.textContent.toLowerCase().indexOf(q) >= 0; if (q && hit) any = true; s.hidden = !(own || hit); });
          li.hidden = !(own || any); if (!li.hidden) n++;
          if (more) more.setAttribute('aria-expanded', String(!!q && any && !own));
        });
        none.hidden = n > 0;
      });
      filter.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') { var li = chaps.filter(function (x) { return !x.hidden; })[0]; if (li) $('a', li).click(); }
        else if (ev.key === 'Escape' && filter.value) { ev.stopPropagation(); filter.value = ''; filter.dispatchEvent(new Event('input')); }
      });
    }
  }

  // ---------------------------------------------------------------- "on this page" and the chapter highlight
  function target(a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); }
  function keepInView(box, a) { if (a.offsetTop < box.scrollTop + 30 || a.offsetTop > box.scrollTop + box.clientHeight - 60) box.scrollTop = a.offsetTop - box.clientHeight / 3; }
  var toc = $('.py-toc'), links = $$('.py-toc a[href*="#"]:not([data-ext])'), spot = links.map(target), heads = chaps.map(function (li) { return target($('a', li)); });
  if (links.length || heads.length) {
    var tick = null, nowCh = -1, byCh = toc && !!$('.tc-page', toc);
    var last = function (list) { var at = -1; for (var i = 0; i < list.length; i++) if (list[i] && !list[i].hidden && list[i].getBoundingClientRect().top < 190) at = i; return at; };
    var spy = function () {
      tick = null;
      if (heads.length) {
        var c = last(heads);
        if (c !== nowCh) {
          nowCh = c;
          chaps.forEach(function (li, i) { var a = $('a', li); li.classList.toggle('is-here', i === c); if (i === c) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); });
          if (c >= 0 && wide.matches) keepInView(side, $('a', chaps[c]));
          if (byCh) {
            var id = c >= 0 ? chaps[c].getAttribute('data-ch') : '', any = false;
            $$('li[data-of]', toc).forEach(function (li) { var on = li.getAttribute('data-of') === id; li.classList.toggle('tc-off', !on); if (on) any = true; });
            $('.tc-page', toc).classList.toggle('tc-off', !any);
          }
        }
      }
      var at = last(spot);
      links.forEach(function (a, i) { a.classList.toggle('is-on', i === at && !a.closest('.tc-off')); });
      if (at >= 0 && toc) { var a = links[at]; if (a.offsetTop < toc.scrollTop || a.offsetTop > toc.scrollTop + toc.clientHeight - 40) toc.scrollTop = a.offsetTop - 80; }
    };
    window.addEventListener('scroll', function () { if (!tick) tick = setTimeout(spy, 120); }, { passive: true });
    spy();
  }

  // ---------------------------------------------------------------- search box: the index is loaded on first use
  var find = $('#py-find'), found = $('#py-found'), index = null, pick = -1;
  if (find) {
    find.disabled = false;
    if (window.innerWidth < 700) find.placeholder = 'Search';
    var src = find.getAttribute('data-index'), near = find.getAttribute('data-near') || '';
    var clear = document.createElement('button');
    clear.type = 'button'; clear.className = 'py-clear'; clear.textContent = '×'; clear.hidden = true; clear.setAttribute('aria-label', 'Clear the search');
    clear.addEventListener('click', function () { find.value = ''; closeFind(); clear.hidden = true; find.focus(); });
    find.parentNode.appendChild(clear);
    // Global search: this area's index first, then every other index of the site (loaded once, on first use).
    var ALL = ['assets/learn-index.json', 'assets/pyref-index.json', 'assets/sparkref-index.json', 'assets/dbx-index.json', 'assets/dbxa-index.json', 'assets/aws-index.json'];
    var ownSrc = src.split('?')[0];
    var abs = function (u) { return /^(\/|https?:|#)/.test(u) ? u : '/' + u; };
    var getJson = function (u) { return fetch(u).then(function (r) { return r.ok ? r.json() : []; }).catch(function () { return []; }); };
    var loadIndex = function () {
      if (!index) index = Promise.all([getJson(src)].concat(ALL.filter(function (u) { return u !== ownSrc; }).map(getJson))).then(function (lists) {
        var seen = {}, rows = [];
        lists.forEach(function (l, n) { l.forEach(function (r) { var u = abs(r.u); if (seen[u + '|' + r.t]) return; seen[u + '|' + r.t] = 1;
          rows.push({ t: r.t, k: r.k || '', w: r.w || '', u: u, own: n === 0 }); }); });
        return rows;
      });
      return index;
    };
    // the same idea under different names: a search for one finds the others
    var ALIAS = [['scd2', 'scd 2', 'scd type 2', 'type 2 scd', 'slowly changing dimension type 2', 'slowly changing dimension', 'slowly changing dimensions'],
      ['aqe', 'adaptive query execution'], ['uc', 'unity catalog'],
      ['dlt', 'delta live tables', 'lakeflow spark declarative pipelines', 'lakeflow declarative pipelines', 'spark declarative pipelines', 'declarative pipelines', 'sdp'],
      ['cdc', 'change data capture'], ['cdf', 'change data feed'], ['oom', 'out of memory', 'outofmemory', 'outofmemoryerror'],
      ['de', 'data engineering', 'data engineer'], ['dbx', 'databricks'], ['k8s', 'kubernetes'], ['iac', 'infrastructure as code'],
      ['rag', 'retrieval augmented generation', 'retrieval-augmented generation'], ['etl', 'extract transform load'], ['s3', 'amazon s3', 'simple storage service']];
    var wre = function (v) { return new RegExp('(^|[^a-z0-9])' + v.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?=$|[^a-z0-9])', 'i'); };
    var parse = function (q) {
      var groups = [], rest = ' ' + q + ' ';
      ALIAS.forEach(function (g) {
        var hit = g.slice().sort(function (a, b) { return b.length - a.length; }).filter(function (v) { return wre(v).test(rest); })[0];
        if (hit) { groups.push({ typed: hit, all: g, res: g.map(wre) }); rest = rest.replace(wre(hit), ' '); }
      });
      return { groups: groups, words: rest.split(/\s+/).filter(Boolean) };
    };
    // filters: technology, kind of page, difficulty (read from the address and the label of each row)
    var techOf = function (r) {
      var s = (r.u + ' ' + r.k).toLowerCase();
      return /aws|amazon|saa-c|sap-c|certifications\/aws/.test(s) ? 'AWS' : /databricks|delta%20lake|delta lake|unity|lakeflow/.test(s) ? 'Databricks'
        : /spark|pyspark/.test(s) ? 'Spark' : /python|pyref|pandas/.test(s) ? 'Python' : /sql/.test(s) ? 'SQL'
        : /kafka|kinesis|stream|flink/.test(s) ? 'Streaming' : /airflow|dbt|devops|git|jenkins|kubernetes/.test(s) ? 'Tools'
        : /architect|model|warehouse|lake/.test(s) ? 'Architecture' : /ai|llm|genai|generative/.test(s) ? 'AI' : 'Other';
    };
    var kindOf = function (r) {
      var s = (r.u + ' ' + r.k).toLowerCase();
      return /certifications\/|saa-c|sap-c|exam/.test(s) ? 'Certification' : /interview/.test(s) ? 'Interview'
        : /practice|question|exercise|lab\b|quiz|project/.test(s) ? 'Practice' : 'Reference';
    };
    var levelOf = function (r) { var m = /\b(beginner|easy|intermediate|advanced|expert)\b/i.exec(r.k + ' ' + r.w); return m ? m[1].replace(/^easy$/i, 'Beginner').replace(/^./, function (c) { return c.toUpperCase(); }) : ''; };
    var panel = document.createElement('div'), bar = document.createElement('div');
    panel.className = 'py-fpanel'; panel.hidden = true;
    bar.className = 'py-fbar'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Filter the results');
    var sel = function (name, opts) { return '<label class="py-vh" for="py-f-' + name + '">' + name + '</label><select id="py-f-' + name + '" data-f="' + name + '"><option value="">' + opts[0] + '</option>' +
      opts.slice(1).map(function (o) { return '<option>' + o + '</option>'; }).join('') + '</select>'; };
    bar.innerHTML = sel('Technology', ['All technologies', 'Python', 'SQL', 'Spark', 'Databricks', 'AWS', 'Streaming', 'Architecture', 'Tools', 'AI']) +
      sel('Type', ['All types', 'Reference', 'Interview', 'Practice', 'Certification']) + sel('Difficulty', ['Any level', 'Beginner', 'Intermediate', 'Advanced', 'Expert']);
    found.parentNode.insertBefore(panel, found); panel.appendChild(bar); panel.appendChild(found); found.hidden = false;
    bar.addEventListener('change', function () { show(); });
    var closeFind = function () { panel.hidden = true; find.setAttribute('aria-expanded', 'false'); find.removeAttribute('aria-activedescendant'); pick = -1; };
    var hl = function (t, words) {
      if (!words.length) return esc(t);
      var re = new RegExp('(' + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'ig');
      return t.split(re).map(function (x, i) { return i % 2 ? '<mark>' + esc(x) + '</mark>' : esc(x); }).join('');
    };
    var show = function () {
      var q = find.value.toLowerCase().trim();
      clear.hidden = !find.value;
      if (!q) { closeFind(); return; }
      var P = parse(q), f = {};
      $$('select', bar).forEach(function (s) { f[s.getAttribute('data-f')] = s.value; });
      loadIndex().then(function (rows) {
        var hits = [];
        rows.forEach(function (r, i) {
          var t = r.t.toLowerCase(), all = t + ' ' + r.k.toLowerCase() + ' ' + r.w.toLowerCase();
          for (var j = 0; j < P.words.length; j++) if (all.indexOf(P.words[j]) < 0) return;
          for (var g = 0; g < P.groups.length; g++) if (!P.groups[g].res.some(function (x) { return x.test(all); })) return;
          if (f.Technology && techOf(r) !== f.Technology) return;
          if (f.Type && kindOf(r) !== f.Type) return;
          if (f.Difficulty && levelOf(r) !== f.Difficulty) return;
          var inTitle = P.words.every(function (w) { return t.indexOf(w) >= 0; }), typed = P.groups.every(function (g) { return wre(g.typed).test(t); }),
              viaAlias = P.groups.every(function (g) { return g.res.some(function (x) { return x.test(t); }); });
          var exact = t.replace(/^\d+[.)]\s*/, '') === q || (P.groups.length === 1 && !P.words.length && P.groups[0].all.indexOf(t) > -1);
          // 1 exact title, 2 every word in the title or heading, 3 the title has an acronym or synonym, then full text
          var s = exact ? 1000 : inTitle && typed ? 600 + (t.indexOf(P.words[0] || P.groups[0].typed) === 0 ? 50 : 0) : inTitle && viaAlias ? 400 : 100;
          var kind = kindOf(r);
          s += kind === 'Practice' ? 30 : kind === 'Interview' ? 20 : kind === 'Reference' ? 25 : 10;   // a lesson before practice, before interview
          if (/exercise|practice/i.test(r.k) && s < 400) s += 15;                                       // full-text matches: coding exercises first
          if (r.own) s += 8;                                                                           // this area of the site first among equals
          if (near && r.u.indexOf('/' + near) === 0) s += 4;
          hits.push([s, i, r, kind]);
        });
        hits.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
        pick = -1;
        var marks = P.words.concat([].concat.apply([], P.groups.map(function (g) { return g.all; })));
        found.innerHTML = hits.slice(0, 15).map(function (h, i) {
          return '<li role="option" id="py-f' + i + '" aria-selected="false"><a tabindex="-1" href="' + esc(h[2].u) + '">' + hl(h[2].t, marks) +
            '<small>' + esc(h[2].k) + ' · ' + h[3] + '</small></a></li>';
        }).join('') || '<li><p>Nothing found. Try a shorter word' + (bar.querySelector('select option:checked:not([value=""])') ? ' or clear a filter' : '') + '.</p></li>';
        if (hits.length > 15) found.insertAdjacentHTML('beforeend', '<li><p>' + (hits.length - 15) + ' more: add a word or use a filter.</p></li>');
        panel.hidden = false; find.setAttribute('aria-expanded', 'true');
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
      } else if (ev.key === 'Enter') { var o = opts[Math.max(0, pick)]; if (o && !panel.hidden) { ev.preventDefault(); $('a', o).click(); closeFind(); } }
      else if (ev.key === 'Escape') { if (!panel.hidden) ev.preventDefault(); closeFind(); }
    });
    found.addEventListener('click', function () { setTimeout(closeFind, 0); });
    document.addEventListener('click', function (ev) { if (!ev.target.closest('.py-search')) closeFind(); });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === '/' && !ev.ctrlKey && !ev.metaKey && !/^(INPUT|TEXTAREA|SELECT)$/.test((ev.target || {}).tagName)) { ev.preventDefault(); find.focus(); }
    });
  }

  // ---------------------------------------------------------------- track pages: the guides that were opened in this browser
  var cards = $$('.py-cards a[data-guide], .dsa-cards a[data-guide]');
  if (cards.length) {
    var seen = {}; try { seen = JSON.parse(get('mt_progress_v1')).seen || {}; } catch (e) {}
    cards.forEach(function (a) { if (seen[a.getAttribute('data-guide')]) a.classList.add('is-seen'); });
  }

  // ---------------------------------------------------------------- code and tables that scroll sideways can be reached with the Tab key
  if (window.ResizeObserver) {
    // the observer reports after layout, also when a closed answer opens or the window changes its width
    var ro = new ResizeObserver(function (es) {
      es.map(function (e) { return [e.target, e.target.clientWidth > 0 && e.target.scrollWidth > e.target.clientWidth + 1]; }).forEach(function (x) {
        if (x[1]) x[0].setAttribute('tabindex', '0'); else x[0].removeAttribute('tabindex');
      });
    });
    $$('.py pre, .py .py-tbl, .py .cr-table, .py .sx-tbl, .py .qa-table').forEach(function (x) { ro.observe(x); });
  }

  // ---------------------------------------------------------------- code blocks of the guides: copy, collapse, full screen
  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise(function (ok, bad) {
      var a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0'; document.body.appendChild(a); a.select();
      try { if (document.execCommand('copy')) ok(); else bad(); } catch (e) { bad(e); } a.remove();
    });
  }
  function leave(ex) {
    ex.classList.remove('gd-full'); root.classList.remove('gd-lock');
    var b = $('[data-code="full"]', ex); b.textContent = 'Full screen'; b.setAttribute('aria-pressed', 'false'); b.focus();
  }
  $$('[data-code]').forEach(function (b) { b.hidden = false; });
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-code]'); if (!b) return;
    var ex = b.closest('.py-ex'), pre = $('pre', ex), act = b.getAttribute('data-code');
    if (act === 'copy') {
      copyText(pre.textContent.replace(/\s+$/, '') + '\n').then(function () { b.textContent = 'Copied'; }, function () { b.textContent = 'Select and copy'; });
      setTimeout(function () { b.textContent = 'Copy'; }, 1800);
    } else if (act === 'fold') {
      var shut = ex.classList.toggle('gd-fold'); b.textContent = shut ? 'Expand' : 'Collapse'; b.setAttribute('aria-expanded', String(!shut));
    } else if (ex.classList.contains('gd-full')) leave(ex);
    else { ex.classList.add('gd-full'); root.classList.add('gd-lock'); b.textContent = 'Close'; b.setAttribute('aria-pressed', 'true'); }
  });
  document.addEventListener('keydown', function (ev) { var ex = ev.key === 'Escape' && $('.gd-full'); if (ex) leave(ex); });

  /* wide or tall code and tables: reachable with Tab, so the arrow keys can scroll them */
  function reach(n) { $$('pre, .qa-table', n).forEach(function (x) { if ((x.scrollWidth > x.clientWidth + 1 || x.scrollHeight > x.clientHeight + 1) && !x.hasAttribute('tabindex') && !x.closest('[aria-hidden="true"]')) x.tabIndex = 0; }); }
  window.addEventListener('load', function () { var m = $('main'); if (m) reach(m); });
  document.addEventListener('toggle', function (ev) { if (ev.target.open && ev.target.closest('main')) reach(ev.target); }, true);

  /* learning stages (design_system.stages): Completed is a My learning topic, "I already know this" is kept apart and never
     counts as done. Day ticks inside a stage (saved by the section's own script) complete the stage when all are ticked. */
  var P = window.MT_P, stageLis = $$('ol.ge-stages > li.ge-stage');
  if (P && P.isKnown && stageLis.length) {
    var paintStage = function (li) {
      var d = P.data(), t = $('.ge-tick input', li), k = $('.ge-skip input', li), inner = $$('.ge-days input[data-topic]', li);
      var n = inner.filter(function (b) { return d.topics[b.getAttribute('data-topic')]; }).length;
      // no box and no day ticks: the section's own script decides (course modules are complete when every chapter is)
      var done = t ? !!d.topics[t.getAttribute('data-topic')] : inner.length ? n === inner.length : li.classList.contains('is-done');
      var known = !done && !!(k && d.known[k.getAttribute('data-known')]);
      li.classList.toggle('is-done', done);
      li.classList.toggle('is-known', known);
      var st = $('.ge-state', li); if (st) st.textContent = done ? 'Completed' : known ? 'Already known' : '';
      var c = $('[data-stage-count]', li); if (c && inner.length) c.textContent = ' · ' + n + ' of ' + inner.length + ' done';
    };
    stageLis.forEach(function (li) {
      var d = P.data(), t = $('.ge-tick input', li), k = $('.ge-skip input', li);
      if (t) {
        var id = t.getAttribute('data-topic');
        t.checked = !!d.topics[id];
        t.closest('label').hidden = false;
        t.addEventListener('change', function () {
          P.setTopic(id, t.checked, { t: t.getAttribute('data-title'), u: t.getAttribute('data-url') });
          paintStage(li);
        });
      }
      if (k) {
        var kid = k.getAttribute('data-known');
        k.checked = !!d.known[kid];
        k.closest('label').hidden = false;
        k.addEventListener('change', function () { P.setKnown(kid, k.checked); paintStage(li); });
      }
      // the section script saves day ticks on the same change event: paint after it
      $$('.ge-days input[data-topic]', li).forEach(function (b) { b.addEventListener('change', function () { setTimeout(function () { paintStage(li); }, 0); }); });
      paintStage(li);
    });
  }
})();
