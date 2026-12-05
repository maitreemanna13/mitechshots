(function () {
  // The page runtime renders the guide after this script may already have run, so wait for the contents box.
  var NAV = 96, tries = 0;
  function ready() {
    if (document.getElementById('mt-toc') || tries++ > 60) init(); else setTimeout(ready, 100);
  }
  function init() {
    deepLink();
    spy();
    copyButtons(); fixFrame(); wideTables();
    // the page runtime may re-render once more after load; repeat for any new elements
    setTimeout(function () { copyButtons(); fixFrame(); wideTables(); }, 1200);
    setTimeout(function () { copyButtons(); fixFrame(); wideTables(); }, 3000);
  }

  // a table wider than the column (many columns of sample data) scrolls sideways on its own
  function wideTables() {
    Array.prototype.forEach.call(document.querySelectorAll('doc-page table'), function (t) {
      var parent = t.parentNode;
      if (!parent || (parent.classList && parent.classList.contains('mt-scroll-x'))) return;
      // the visible column is the sheet's .fit box inside doc-page's shadow root, not doc-page itself
      var dp = document.querySelector('doc-page');
      var fit = dp && dp.shadowRoot && dp.shadowRoot.querySelector('.fit');
      var col = parent === dp && fit ? fit : parent;
      if (t.getBoundingClientRect().width <= col.getBoundingClientRect().width + 1) return;
      var wrap = document.createElement('div');
      wrap.className = 'mt-scroll-x';
      wrap.style.overflowX = 'auto';
      wrap.style.maxWidth = '100%';
      parent.insertBefore(wrap, t);
      wrap.appendChild(t);
    });
  }

  // The page runtime lays the sheet out with a table inside doc-page's shadow root. With automatic table
  // layout one long code line widens the whole sheet and the page scrolls sideways; fixed layout keeps the
  // sheet at the page width and lets the code block scroll on its own.
  function fixFrame() {
    var dp = document.querySelector('doc-page');
    var sr = dp && dp.shadowRoot;
    if (!sr || sr.getElementById('mt-frame-fix')) return;
    var st = document.createElement('style');
    st.id = 'mt-frame-fix';
    st.textContent = 'table.frame { table-layout: fixed; width: 100%; }';
    sr.appendChild(st);
  }

  // a Copy button on every code block
  function copyButtons() {
    Array.prototype.forEach.call(document.querySelectorAll('doc-page pre'), function (pre) {
      var parent = pre.parentNode;
      if (!parent || (parent.classList && parent.classList.contains('mt-code'))) return;
      var wrap = document.createElement('div');
      wrap.className = 'mt-code';
      parent.insertBefore(wrap, pre);
      wrap.appendChild(pre);
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'mt-copy'; b.textContent = 'Copy';
      b.setAttribute('aria-label', 'Copy code to clipboard');
      b.style.top = (pre.offsetTop + 10) + 'px';
      b.addEventListener('click', function () {
        var text = pre.innerText.replace(/\s+$/, '') + '\n';
        function done(ok) { b.textContent = ok ? 'Copied' : 'Press Ctrl+C'; setTimeout(function () { b.textContent = 'Copy'; }, 1600); }
        function fallback() {
          var r = document.createRange(); r.selectNodeContents(pre);
          var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
          var ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
          if (ok) sel.removeAllRanges();
          done(ok);
        }
        if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function () { done(true); }, fallback);
        else fallback();
      });
      wrap.appendChild(b);
    });
  }

  // deep link (e.g. from site search): scroll to the heading, re-check while late fonts/images shift the layout
  function deepLink() {
    var userMoved = false;
    ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(function (e) {
      window.addEventListener(e, function () { userMoved = true; }, { passive: true, once: true });
    });
    var flashed = null;
    function go(fresh) {
      var id = decodeURIComponent(location.hash.slice(1));
      var el = id && document.getElementById(id);
      if (!el) return;
      window.scrollTo(0, el.getBoundingClientRect().top + window.pageYOffset - NAV);
      if (fresh || el !== flashed) {   // the runtime may have re-rendered the heading since the last pass
        flashed = el;
        el.classList.add('mt-flash'); setTimeout(function () { el.classList.remove('mt-flash'); }, 2400);
      }
    }
    go(true);
    [300, 900, 1800, 3000].forEach(function (t) { setTimeout(function () { if (!userMoved) go(false); }, t); });
    window.addEventListener('hashchange', function () { go(true); });
  }

  // scrollspy: highlight the contents link of the section being read
  function spy() {
    var toc, links, heads, current = null, ticking = false;
    function collect() {   // re-read if the page runtime has re-rendered the contents box
      toc = document.getElementById('mt-toc');
      links = {}; heads = [];
      if (!toc) return;
      Array.prototype.forEach.call(toc.querySelectorAll('a[href^="#"]'), function (a) {
        var h = document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
        if (h) { links[h.id] = a; heads.push(h); }
      });
    }
    function update() {
      ticking = false;
      if (!toc || !document.body.contains(toc) || (heads[0] && !document.body.contains(heads[0]))) { collect(); current = null; }
      if (!heads.length) return;
      var y = Math.max(NAV + 40, window.innerHeight * 0.3), pick = null;
      for (var i = 0; i < heads.length; i++) {
        if (heads[i].getBoundingClientRect().top <= y) pick = heads[i]; else break;
      }
      var a = pick ? links[pick.id] : null;
      if (a === current) return;
      if (current) { current.classList.remove('mt-active'); current.removeAttribute('aria-current'); }
      current = a;
      if (!a) return;
      a.classList.add('mt-active'); a.setAttribute('aria-current', 'location');
      // keep the active link visible inside the sticky sidebar without moving the page
      if (toc.scrollHeight > toc.clientHeight + 4 && getComputedStyle(toc).position === 'fixed') {
        var top = a.offsetTop, h = toc.clientHeight;
        if (top < toc.scrollTop + 40 || top > toc.scrollTop + h - 60) toc.scrollTop = top - h / 3;
      }
    }
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; setTimeout(update, 60); } }, { passive: true });
    collect(); update(); setTimeout(update, 1000);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
})();

/* learner progress on guide pages */
(function () {
  var P = window.MT_P, page = window.MT_PAGE;
  if (!P || !page) return;
  P.visit(page);
  var st = document.createElement('style');
  st.textContent = ".mt-bm { margin-left: 14px; font: 700 12px 'DM Sans', sans-serif; letter-spacing: .08em; text-transform: uppercase;\n  color: #a9471f; background: transparent; border: 1.5px solid #e3d3bd; border-radius: 999px; padding: 5px 12px; cursor: pointer; vertical-align: middle; }\n.mt-bm:hover, .mt-bm:focus-visible { border-color: #a9471f; }\n.mt-bm[aria-pressed=\"true\"] { background: #a9471f; border-color: #a9471f; color: #fff; }\n@media print { .mt-bm { display: none; } }";
  document.head.appendChild(st);

  function label(btn, on) {
    btn.setAttribute('aria-pressed', String(on));
    btn.textContent = on ? '★ Bookmarked' : '☆ Bookmark';
  }
  function addButton() {
    var meta = document.getElementById('mt-meta');
    if (!meta || meta.querySelector('.mt-bm')) return;
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'mt-bm';
    label(b, P.isBookmarked(page.url));
    b.addEventListener('click', function () { label(b, P.toggleBookmark(page)); });
    meta.appendChild(b);
  }
  addButton(); setTimeout(addButton, 1200); setTimeout(addButton, 3000);

  // remember the section being read, for "continue where you left off"
  var last = '', timer = null;
  function track() {
    timer = null;
    var heads = document.querySelectorAll('doc-page h2[id]'), pick = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].getBoundingClientRect().top <= 160) pick = heads[i]; else break;
    }
    var id = pick ? pick.id : '';
    if (id && id !== last) { last = id; P.section(page.url, id, pick.textContent.replace(/\s+/g, ' ').trim()); }
  }
  window.addEventListener('scroll', function () { if (!timer) timer = setTimeout(track, 700); }, { passive: true });
})();

/* main navigation: disclosure menus, keyboard, phone menu, current section */
(function () {
  var nav = document.getElementById('site-nav');
  if (!nav || nav.getAttribute('data-ready')) return;
  nav.setAttribute('data-ready', '1');
  var tops = Array.prototype.slice.call(document.querySelectorAll('.mn-top'));
  function close(except) {
    tops.forEach(function (b) { if (b !== except) b.setAttribute('aria-expanded', 'false'); });
  }
  tops.forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = b.getAttribute('aria-expanded') !== 'true';
      close(b); b.setAttribute('aria-expanded', String(open));
    });
    b.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        e.preventDefault(); close(b); b.setAttribute('aria-expanded', 'true');
        var f = b.nextElementSibling && b.nextElementSibling.querySelector('a'); if (f) f.focus();
      }
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll('.mn-panel'), function (p) {
    p.addEventListener('keydown', function (e) {
      var links = Array.prototype.slice.call(p.querySelectorAll('a')), i = links.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); var n = links[(i + (e.key === 'ArrowDown' ? 1 : links.length - 1)) % links.length]; if (n) n.focus();
      }
    });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var open = tops.filter(function (b) { return b.getAttribute('aria-expanded') === 'true'; })[0];
    close(); if (open) open.focus();
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.mn-item')) close(); });
  var burger = document.querySelector('.mn-burger');
  if (burger) burger.addEventListener('click', function (e) {
    e.stopPropagation();
    var open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', function (e) {
    if (nav.classList.contains('open') && !e.target.closest('#site-nav')) { nav.classList.remove('open'); if (burger) burger.setAttribute('aria-expanded', 'false'); }
  });
  // the header search icon opens the home page search (index.html#search)
  function focusSearch() {
    if (location.hash !== '#search') return;
    var i = document.getElementById('guide-search');
    if (i) { i.scrollIntoView({ block: 'center' }); i.focus(); }
  }
  focusSearch(); window.addEventListener('hashchange', focusSearch);
  // current section: the longest nav link that is a prefix of this page; guide pages fall back to their track
  var here = decodeURI(location.pathname.replace(/^\//, '').replace(/index\.html$/, '')), best = null, bestLen = 0;
  Array.prototype.forEach.call(nav.querySelectorAll('.mn-panel a'), function (a) {
    var u = a.getAttribute('href').split('#')[0].replace(/index\.html$/, '');
    if (u && here.indexOf(u) === 0 && u.length > bestLen) { best = a; bestLen = u.length; }
  });
  var sec = best ? best.closest('.mn-item') : null;
  if (!sec && window.MT_PAGE && window.MT_PAGE.kind === 'guide') sec = nav.querySelector('.mn-item[data-sec="' + (window.MT_PAGE.track === 'interview' ? 'interview' : 'learn') + '"]');
  if (!sec && here === 'my-learning.html') sec = document.querySelector('.mn-prof');
  if (sec) sec.classList.add('is-current');
  Array.prototype.forEach.call(document.querySelectorAll('.mn-panel a'), function (a) {
    var h = a.getAttribute('href');
    if (h.indexOf('#') < 0 && h.replace(/index\.html$/, '') === here) a.setAttribute('aria-current', 'page');
  });
})();
