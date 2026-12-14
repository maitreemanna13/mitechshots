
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
    var loadIndex = function () { if (!index) index = fetch(src).then(function (r) { return r.json(); }).catch(function () { index = null; return []; }); return index; };
    var closeFind = function () { found.hidden = true; find.setAttribute('aria-expanded', 'false'); find.removeAttribute('aria-activedescendant'); pick = -1; };
    var hl = function (t, words) {
      var re = new RegExp('(' + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'ig');
      return t.split(re).map(function (x, i) { return i % 2 ? '<mark>' + esc(x) + '</mark>' : esc(x); }).join('');
    };
    var show = function () {
      var words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
      clear.hidden = !find.value;
      if (!words.length) { closeFind(); return; }
      loadIndex().then(function (rows) {
        var hits = [];
        rows.forEach(function (r, i) {
          var t = r.t.toLowerCase(), all = t + ' ' + r.k.toLowerCase() + ' ' + (r.w || '').toLowerCase(), s = 0;
          for (var j = 0; j < words.length; j++) {
            if (all.indexOf(words[j]) < 0) return;
            s += t.indexOf(words[j]) === 0 ? 4 : t.indexOf(' ' + words[j]) >= 0 ? 3 : t.indexOf(words[j]) >= 0 ? 2 : 0;
          }
          if (near && r.u.indexOf(near) === 0) s += 3;               // this guide first, then the rest of the site
          hits.push([s + (r.u.indexOf('practice/') < 0 ? 1 : 0), i, r]);
        });
        hits.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
        pick = -1;
        found.innerHTML = hits.slice(0, 12).map(function (h, i) {
          return '<li role="option" id="py-f' + i + '" aria-selected="false"><a tabindex="-1" href="' + esc(h[2].u) + '">' + hl(h[2].t, words) + '<small>' + esc(h[2].k) + '</small></a></li>';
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

  // ---------------------------------------------------------------- track pages: the guides that were opened in this browser
  var cards = $$('.py-cards a[data-guide]');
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
})();
