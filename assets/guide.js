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

/* sharing, post generator and feedback (share.py): public page URLs only, nothing about the visitor */
(function () {
  if (window.MTShare) return;
  var SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
  var IC = {
    li: '<svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.1c.5-1 1.8-2 3.8-2 4 0 4.8 2.6 4.8 6V21h-4v-5.6c0-1.3 0-3-1.9-3s-2.1 1.4-2.1 2.9V21H9z"/></svg>',
    wa: SVG + '<path d="M20.5 11.8a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.3-4.3A8.5 8.5 0 1 1 20.5 11.8z"/><path d="M9.2 8.6c-.3 2.9 3.2 6.4 6.2 6.2l.8-1.5-1.9-1-.9.8c-.9-.4-2-1.5-2.4-2.4l.8-.9-1-1.9z"/></svg>',
    link: SVG + '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>',
    share: SVG + '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>',
    more: SVG + '<path d="M6 9l6 6 6-6"/></svg>',
    up: SVG + '<path d="M7 10v11H3V10z"/><path d="M7 10l4-8a3 3 0 0 1 3 3v4h5.5a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.1 21H7"/></svg>',
    down: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="transform: rotate(180deg)"><path d="M7 10v11H3V10z"/><path d="M7 10l4-8a3 3 0 0 1 3 3v4h5.5a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.1 21H7"/></svg>',
    post: SVG + '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>'
  };
  var canNative = !!navigator.share && window.matchMedia && matchMedia('(pointer: coarse)').matches;

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function meta(n, prop) { var m = document.querySelector('meta[' + (prop ? 'property' : 'name') + '="' + n + '"]'); return m ? m.getAttribute('content') : ''; }

  // the current page, from its own head tags (the same ones social networks read)
  function pageInfo() {
    var raw = meta('mt-share');
    if (!raw) return null;
    var d; try { d = JSON.parse(raw); } catch (e) { return null; }
    // the image path is made relative so it loads (and downloads) from this site, including test copies
    return { url: meta('og:url', true), title: meta('og:title', true), desc: meta('og:description', true),
             img: meta('og:image', true).replace(/^https:\/\/mitechshots\.com\//, ''),
             kind: d.k, label: d.l, tech: d.c, tags: d.g, hook: d.h, cta: d.a, key: d.p };
  }

  // analytics: one GoatCounter event per action, path = action/detail/technology/page (public page path only)
  function count(path, title) {
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) {
        try { window.goatcounter.count({ path: path, title: title || path, event: true }); } catch (e) {}
      } else if (tries++ < 20) setTimeout(go, 500);
    })();
  }
  function pagePath(u) { try { return new URL(u).pathname; } catch (e) { return location.pathname; } }
  function track(action, info, hash) {
    hash = hash || info.hash || '';
    try {
      var A = window.MTA, id = info.key ? (info.key === 'home' ? 'homepage' : info.key) : A && A.page && A.page.id;
      if (A && action.indexOf('share/') === 0) A.track('share', id, { method: action.slice(6) });
      if (A && action === 'feedback/up') A.track('like', id);
    } catch (e) {}
    count(action + '/' + (info.tech || 'other').replace(/\s+/g, '-').toLowerCase() + pagePath(info.url) + (hash || ''), action);
  }

  function withUtm(u, source, medium, hash) {
    return u + (u.indexOf('?') < 0 ? '?' : '&') + 'utm_source=' + source + '&utm_medium=' + (medium || 'social') + '&utm_campaign=share' + (hash || '');
  }
  function links(info, hash) {
    hash = hash || info.hash || '';
    var e = encodeURIComponent, t = info.title;
    function u(src, med) { return e(withUtm(info.url, src, med, hash)); }
    return {
      linkedin: 'https://www.linkedin.com/sharing/share-offsite/?url=' + u('linkedin'),
      whatsapp: 'https://wa.me/?text=' + e(t + ' ' + withUtm(info.url, 'whatsapp', 'social', hash)),
      x: 'https://twitter.com/intent/tweet?url=' + u('x') + '&text=' + e(t),
      facebook: 'https://www.facebook.com/sharer/sharer.php?u=' + u('facebook'),
      telegram: 'https://t.me/share/url?url=' + u('telegram') + '&text=' + e(t),
      reddit: 'https://www.reddit.com/submit?url=' + u('reddit') + '&title=' + e(t),
      email: 'mailto:?subject=' + e(t) + '&body=' + e((info.desc ? info.desc + '\n\n' : '') + withUtm(info.url, 'email', 'email', hash))
    };
  }
  function post(info) {
    return info.hook + '\n\n' + info.desc + '\n\n' + info.cta + '\n\n' + withUtm(info.url, 'linkedin', 'social', info.hash || '') + '\n\n' + info.tags;
  }

  var toastT;
  function toast(msg, extra) {
    var el = document.querySelector('.sh-toast');
    if (!el) { el = document.createElement('div'); el.className = 'sh-toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.innerHTML = esc(msg) + (extra || '');
    el.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { el.hidden = true; }, 5000);
  }
  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (ok, bad) {
      var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : bad(); } catch (e) { bad(e); }
      ta.remove();
    });
  }
  function copyLink(info, hash, msg) {
    hash = hash || info.hash || '';
    var link = withUtm(info.url, 'copy', 'share', hash);
    copy(link).then(function () { toast(msg || 'Link copied'); }, function () { toast('Copy this link: ' + info.url + (hash || '')); });
    track('share/copy-link', info, hash);
  }
  function nativeShare(info, hash) {
    hash = hash || info.hash || '';
    track('share/native', info, hash);
    return navigator.share({ title: info.title, text: info.desc, url: withUtm(info.url, 'native', 'share', hash) }).catch(function () {});
  }

  // ---- the button bar
  var menuId = 0;
  function bar(info, opts) {
    opts = opts || {};
    var L = links(info), id = 'sh-menu-' + (++menuId);
    var el = document.createElement('div');
    el.className = 'sh-bar';
    el.setAttribute('role', 'group');
    el.setAttribute('aria-label', 'Share this page');
    el.innerHTML = (opts.label === false ? '' : '<span class="sh-lbl">Share</span>') +
      (canNative ? '<button type="button" class="sh-b sh-native" data-sh="native">' + IC.share + '<span class="sh-t">Share</span></button>' : '') +
      '<a class="sh-b sh-pri" data-sh="linkedin" href="' + esc(L.linkedin) + '" target="_blank" rel="noopener" aria-label="Share on LinkedIn">' + IC.li + '<span class="sh-t">LinkedIn</span></a>' +
      '<a class="sh-b" data-sh="whatsapp" href="' + esc(L.whatsapp) + '" target="_blank" rel="noopener" aria-label="Share on WhatsApp">' + IC.wa + '<span class="sh-t">WhatsApp</span></a>' +
      '<button type="button" class="sh-b" data-sh="copy" aria-label="Copy link">' + IC.link + '<span class="sh-t">Copy link</span></button>' +
      '<div class="sh-more"><button type="button" class="sh-b" aria-expanded="false" aria-haspopup="true" aria-controls="' + id + '">' +
      '<span class="sh-t">More</span>' + IC.more + '</button><div class="sh-menu" id="' + id + '" hidden>' +
      '<button type="button" data-sh="post">Create a LinkedIn post…</button><hr>' +
      ['x', 'facebook', 'telegram', 'reddit', 'email'].map(function (k) {
        var name = { x: 'X (Twitter)', facebook: 'Facebook', telegram: 'Telegram', reddit: 'Reddit', email: 'Email' }[k];
        return '<a data-sh="' + k + '" href="' + esc(L[k]) + '"' + (k === 'email' ? '' : ' target="_blank" rel="noopener"') + '>' + name + '</a>';
      }).join('') + (navigator.share && !canNative ? '<button type="button" data-sh="native">More apps…</button>' : '') + '</div></div>';
    var moreBtn = el.querySelector('.sh-more > button'), menu = el.querySelector('.sh-menu');
    function close(focus) { menu.hidden = true; moreBtn.setAttribute('aria-expanded', 'false'); if (focus) moreBtn.focus(); }
    moreBtn.addEventListener('click', function () {
      var open = menu.hidden;
      menu.hidden = !open; moreBtn.setAttribute('aria-expanded', String(open));
      if (open) { var f = menu.querySelector('a, button'); if (f) f.focus(); }
    });
    menu.addEventListener('keydown', function (e) {
      var items = Array.prototype.slice.call(menu.querySelectorAll('a, button')), i = items.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); close(true); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
    });
    document.addEventListener('click', function (e) { if (!menu.hidden && !el.querySelector('.sh-more').contains(e.target)) close(false); });
    el.addEventListener('click', function (e) {
      var a = e.target.closest('[data-sh]');
      if (!a) return;
      var k = a.getAttribute('data-sh');
      if (k === 'copy') { copyLink(info); return; }
      if (k === 'native') { e.preventDefault(); close(false); nativeShare(info); return; }
      if (k === 'post') { close(false); dialog(info); return; }
      track('share/' + k, info);     // a click, not a confirmed post
      if (k !== 'linkedin' && k !== 'whatsapp') close(false);
    });
    return el;
  }

  // ---- post generator
  function dialog(info) {
    var dlg = document.getElementById('sh-dlg');
    if (!dlg) {
      dlg = document.createElement('dialog');
      dlg.id = 'sh-dlg'; dlg.className = 'sh-dlg';
      dlg.setAttribute('aria-labelledby', 'sh-dlg-h');
      document.body.appendChild(dlg);
      dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
    }
    var L = links(info), text = post(info), file = (info.img || '').split('/').pop();
    dlg.innerHTML = '<div class="sh-dlg-in"><div class="sh-dlg-top"><h2 id="sh-dlg-h">Share this ' + esc((info.label || 'page').toLowerCase()) + '</h2>' +
      '<button type="button" class="sh-x" aria-label="Close">×</button></div>' +
      '<div class="sh-card"><img src="' + esc(info.img) + '" alt="Social preview: ' + esc(info.title) + '" width="1200" height="630">' +
      '<div><small>mitechshots.com</small><strong>' + esc(info.title) + '</strong><span>' + esc(info.desc) + '</span></div></div>' +
      '<label for="sh-post">Suggested post (edit it as you like)</label><textarea id="sh-post">' + esc(text) + '</textarea>' +
      '<label for="sh-url">Direct link</label><div class="sh-url"><input id="sh-url" readonly value="' + esc(info.url) + '">' +
      '<button type="button" class="sh-b" data-a="link">' + IC.link + 'Copy link</button></div>' +
      '<div class="sh-acts"><button type="button" class="sh-b sh-pri" data-a="li">' + IC.li + 'Copy text and open LinkedIn</button>' +
      '<button type="button" class="sh-b" data-a="text">Copy post text</button>' +
      '<a class="sh-b" data-a="img" href="' + esc(info.img) + '" download="' + esc(file) + '">Download image</a></div>' +
      '<p class="sh-note">LinkedIn does not let other sites fill in your post, so the text is copied for you to paste. Nothing is posted until you press Post on LinkedIn.</p>' +
      '<div class="sh-more-row"></div></div>';
    var row = dlg.querySelector('.sh-more-row'), b = bar(info, { label: false });
    b.querySelector('[data-sh="post"]').remove(); b.querySelector('.sh-menu hr').remove();
    b.setAttribute('aria-label', 'Share on other platforms');
    row.appendChild(b);
    var ta = dlg.querySelector('#sh-post');
    dlg.querySelector('.sh-x').onclick = function () { dlg.close(); };
    dlg.querySelector('.sh-acts').addEventListener('click', function (e) {
      var a = e.target.closest('[data-a]');
      if (!a) return;
      var k = a.getAttribute('data-a');
      if (k === 'text') { copy(ta.value).then(function () { toast('Post text copied'); }); track('share/copy-post', info); }
      if (k === 'img') track('share/image-download', info);
      if (k === 'li') {
        copy(ta.value).then(function () { toast('Post text copied. Paste it into LinkedIn.'); }, function () {});
        window.open(L.linkedin, '_blank', 'noopener');
        track('share/linkedin-post', info);
      }
    });
    dlg.querySelector('[data-a="link"]').onclick = function () { copyLink(info); };
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
    ta.focus(); ta.setSelectionRange(0, 0); ta.scrollTop = 0;
  }

  // ---- feedback ("Was this helpful?"): shared vote counts from the feedback API (tools/feedback-worker, Cloudflare D1).
  // The database is the only source of the counts; this browser remembers just an anonymous id and its own last vote.
  var FB = 'mt_feedback_v1', FB_API = 'https://mitechshots-feedback.mitechshots.workers.dev', fbState = {}, fbViews = {};
  function fbGet() { try { return JSON.parse(localStorage.getItem(FB)) || {}; } catch (e) { return {}; } }
  function fbRemember(id, v) { var all = fbGet(); if (v) all[id] = v; else delete all[id]; try { localStorage.setItem(FB, JSON.stringify(all)); } catch (e) {} }
  function fbId(info) { return info.key === 'home' ? 'homepage' : info.key; }
  function visitorId() {
    var v; try { v = localStorage.getItem('mt_vid'); } catch (e) {}
    if (!v || !/^[A-Za-z0-9_-]{16,64}$/.test(v)) {
      var a = new Uint8Array(16); (window.crypto || window.msCrypto).getRandomValues(a);
      v = btoa(String.fromCharCode.apply(null, a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
      try { localStorage.setItem('mt_vid', v); } catch (e) {}
    }
    return v;
  }
  // signed in: the Clerk session token lets the server count the vote against the account
  function fbHeaders(post) {
    var h = post ? { 'Content-Type': 'application/json' } : {};
    try {
      if (window.Clerk && window.Clerk.session && window.Clerk.session.getToken)
        return window.Clerk.session.getToken().then(function (t) { if (t) h.Authorization = 'Bearer ' + t; return h; }, function () { return h; });
    } catch (e) {}
    return Promise.resolve(h);
  }
  function fbPaint(id) { (fbViews[id] || []).forEach(function (f) { f(); }); }
  function fbLoad(id) {
    if (fbState[id]) return;
    var s = fbState[id] = { up: 0, down: 0, mine: null, ready: false, failed: false, busy: false, msg: '', err: false };
    fbHeaders(false).then(function (h) {
      return fetch(FB_API + '/v1/feedback?id=' + encodeURIComponent(id) + '&vid=' + visitorId(), { headers: h, cache: 'no-store' });
    }).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (d) { if (s.busy) return; s.up = d.up; s.down = d.down; s.mine = d.mine; s.ready = true; s.failed = false; fbRemember(id, d.mine); fbPaint(id); })
      .catch(function () { s.failed = true; fbPaint(id); });
  }
  function fbVote(id, v, info) {
    var s = fbState[id];
    if (!s || s.busy) return;
    var prev = { up: s.up, down: s.down, mine: s.mine }, next = s.mine === v ? null : v;   // the same button again removes the vote
    // optimistic update, rolled back below if the server does not confirm it
    if (s.mine) s[s.mine] = Math.max(0, s[s.mine] - 1);
    if (next) s[next]++;
    s.mine = next; s.busy = true; s.msg = 'Saving…'; s.err = false; fbPaint(id);
    fbHeaders(true).then(function (h) {
      return fetch(FB_API + '/v1/feedback', { method: 'POST', headers: h, cache: 'no-store', body: JSON.stringify({ id: id, vote: next, vid: visitorId() }) });
    }).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (d) {
        s.up = d.up; s.down = d.down; s.mine = d.mine; s.ready = true; s.failed = false; s.busy = false; s.err = false;
        s.msg = !d.mine ? 'Your vote was removed.' : d.mine === 'up' ? 'Thanks! Glad it helped.' : 'Thanks for telling us. We use this to decide what to improve first.';
        fbRemember(id, d.mine); fbPaint(id);
        if (d.mine) track('feedback/' + d.mine, info);
      })
      .catch(function (e) {
        s.up = prev.up; s.down = prev.down; s.mine = prev.mine; s.busy = false; s.err = true; s.retry = v;
        s.msg = e && e.message === '429' ? 'Too many votes in a short time. Please wait a minute, then try again.'
                                        : 'Your vote could not be saved. Please try again.';
        fbPaint(id);
      });
  }
  // the Yes / No buttons with their counts; several on one page with the same id stay in step
  function feedback(info, id, opts) {
    opts = opts || {};
    id = id || fbId(info);
    var el = document.createElement('div');
    el.className = 'sh-fb' + (opts.compact ? ' sh-fb-c' : '');
    el.innerHTML = (opts.heading === false ? '' : '<div class="sh-h" role="heading" aria-level="2">Was this content helpful?</div>') +
      (opts.label ? '<span class="sh-fb-l">' + esc(opts.label) + '</span>' : '') +
      '<button type="button" class="sh-b" data-fb="up" aria-pressed="false">' + IC.up + '<span>Yes</span><span class="sh-n" hidden></span></button>' +
      '<button type="button" class="sh-b" data-fb="down" aria-pressed="false">' + IC.down + '<span>No</span><span class="sh-n" hidden></span></button>' +
      '<p class="sh-fb-msg" aria-live="polite"></p>';
    var msg = el.querySelector('.sh-fb-msg');
    if (!FB_API) {        // no feedback API configured (local copies): buttons work, but nothing claims to be saved centrally
      var was = fbGet()[id];
      Array.prototype.forEach.call(el.querySelectorAll('[data-fb]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-fb') === was)); });
      el.addEventListener('click', function (e) {
        var b = e.target.closest('[data-fb]'); if (!b) return;
        fbRemember(id, b.getAttribute('data-fb'));
        Array.prototype.forEach.call(el.querySelectorAll('[data-fb]'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        msg.textContent = 'Vote counts are not available on this copy of the site.';
      });
      return el;
    }
    function paint() {
      var s = fbState[id];
      ['up', 'down'].forEach(function (k) {
        var b = el.querySelector('[data-fb="' + k + '"]'), n = b.querySelector('.sh-n');
        b.setAttribute('aria-pressed', String(s.mine === k));
        b.disabled = s.busy;
        n.hidden = !s.ready;
        n.textContent = s.ready ? s[k] : '';
        b.setAttribute('aria-label', (k === 'up' ? 'Yes, helpful' : 'No, not helpful') +
          (s.ready ? ': ' + s[k] + (s[k] === 1 ? ' vote' : ' votes') : '') + (s.mine === k ? ' (your vote, select again to remove it)' : ''));
      });
      msg.textContent = s.msg || (s.failed && !s.ready ? 'Vote counts could not be loaded right now.' : '');
      msg.classList.toggle('is-err', !!s.err);
      if (s.err) {
        var r = document.createElement('button');
        r.type = 'button'; r.className = 'sh-retry'; r.textContent = 'Try again';
        r.addEventListener('click', function () { fbVote(id, s.retry, info); });
        msg.appendChild(document.createTextNode(' ')); msg.appendChild(r);
      }
    }
    (fbViews[id] = fbViews[id] || []).push(paint);
    fbLoad(id);
    paint();
    el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-fb]');
      if (b && !b.disabled) fbVote(id, b.getAttribute('data-fb'), info);
    });
    return el;
  }

  // ---- feedback and sharing block at the end of the page
  function endBlock(info) {
    var el = document.createElement('section');
    el.className = 'sh-end';
    el.setAttribute('aria-label', 'Feedback and sharing');
    el.appendChild(feedback(info));
    var sh = document.createElement('div');
    sh.className = 'sh-end-share';
    sh.innerHTML = '<p>Found this useful? Share it with your network.</p>';
    sh.appendChild(bar(info, { label: false }));
    el.appendChild(sh);
    return el;
  }

  // ---- section links (guides): copy or share a link to one heading
  function sectionButtons(info) {
    Array.prototype.forEach.call(document.querySelectorAll('doc-page h2[id], doc-page h3[id]'), function (h) {
      if (h.querySelector('.sh-sec')) return;
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'sh-sec';
      b.setAttribute('aria-label', 'Link to this section: ' + h.textContent.trim());
      b.innerHTML = IC.link;
      b.addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation();
        var hash = '#' + h.id, sec = { url: info.url, title: h.textContent.trim() + ' · ' + info.title, desc: info.desc, tech: info.tech };
        if (canNative) { nativeShare(sec, hash); return; }
        var L = links(sec, hash);
        copyLink(sec, hash, 'Link to this section copied');
        var t = document.querySelector('.sh-toast');
        if (t) t.innerHTML += '<a href="' + esc(L.linkedin) + '" target="_blank" rel="noopener">LinkedIn</a><a href="' + esc(L.whatsapp) + '" target="_blank" rel="noopener">WhatsApp</a>';
      });
      h.appendChild(b);
    });
  }

  // ---- visits that arrive from a shared link (counted once per page view, no identifiers)
  function referral() {
    var q = new URLSearchParams(location.search), src = q.get('utm_source'), med = q.get('utm_medium') || '';
    var seen = null; try { seen = localStorage.getItem('mt_seen'); localStorage.setItem('mt_seen', '1'); } catch (e) {}
    if (!src || !/^(social|share|email)$/.test(med)) return;
    src = src.replace(/[^a-z0-9-]/gi, '').slice(0, 20).toLowerCase();
    count('referral/' + (seen ? 'returning' : 'new') + '/' + src + location.pathname, 'referral');
    var engaged = false;
    setTimeout(function () {
      if (!engaged && document.visibilityState === 'visible') { engaged = true; count('referral/engaged/' + src + location.pathname, 'referral engaged'); }
    }, 30000);
  }

  // ---- placement
  function place() {
    var info = pageInfo();
    if (!info) return;
    var guide = document.querySelector('doc-page');
    if (!document.querySelector('.sh-top')) {
      var top = bar(info); top.classList.add('sh-top');
      var metaEl = document.getElementById('mt-meta');
      if (guide && metaEl) metaEl.appendChild(top);
      else if (!guide) {
        // below the title and its description: skip decorative marks (aria-hidden svg), then take one paragraph
        var h1 = document.querySelector('main h1');
        if (h1) {
          var after = h1, n = h1.nextElementSibling;
          while (n && n.tagName.toLowerCase() === 'svg' && n.getAttribute('aria-hidden') === 'true') { after = n; n = n.nextElementSibling; }
          if (n && n.tagName === 'P') after = n;
          after.parentNode.insertBefore(top, after.nextSibling);
        }
      }
    }
    if (!document.querySelector('.sh-end')) {
      var host = guide || (function () {
        var m = document.querySelector('main'); if (!m) return null;
        var kids = Array.prototype.filter.call(m.children, function (c) { return c.classList.contains('container') || c.tagName === 'SECTION'; });
        var last = kids[kids.length - 1];
        if (last && last.tagName === 'SECTION') last = last.querySelector('.container') || last;
        return last || m;
      })();
      if (host) host.appendChild(endBlock(info));
    }
    if (guide) sectionButtons(info);
  }

  window.MTShare = { bar: bar, dialog: dialog, links: links, post: post, copy: copy, toast: toast, track: track, withUtm: withUtm,
                     feedback: feedback };
  function start() {
    referral();
    place();
    if (document.querySelector('doc-page') || !document.querySelector('main')) {   // guides render late and may re-render
      [500, 1300, 3100, 6000].forEach(function (t) { setTimeout(place, t); });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

/* ResumeBuilderPromo (resume_promo.py): after the share block, or with a quiz result; public page key only in analytics */
(function () {
  var C = {"enabled":true,"kinds":{"guide":true,"topic":true,"roadmap":true,"cert":true,"quiz":true,"challenge":true,"question":true,"exercise":true,"calculator":true,"hub":true,"home":true,"dailyq":true,"post":true},"base":"https://www.miresumebuilder.com","primary":{"text":"Build Your Resume for Free","path":"/build"},"secondary":{"text":"Check Your ATS Compatibility","path":"/ats-resume-checker"},"description":"Turn your technical expertise into a professional, ATS-friendly resume with MiResumeBuilder.","benefits":["41 templates, unlimited edits and free PDF and Word downloads","Unlimited ATS checks and job-keyword matching, run in your browser","AI suggestions to sharpen your wording, with free daily credits"],"byline":"From the creator of MiTechShots.","preview_img":"","headline_default":"You've built your skills. Now build your resume.","headlines":[["kind:quiz","Scored well? Put those skills on your resume."],["kind:roadmap","Your next career milestone starts with a great resume."],["kind:cert","Showcase your certifications and technical skills."],["kind:question","Ready for your next interview? Upgrade your resume."],["interview","Ready for your next interview? Upgrade your resume."],["tech:PySpark","Turn your Spark expertise into a job-ready resume."],["tech:Apache Spark","Turn your Spark expertise into a job-ready resume."],["tech:SQL","Showcase your SQL skills with a professional resume."],["tech:Databricks","Highlight your Databricks expertise to recruiters."],["tech:Open table formats","Highlight your lakehouse expertise to recruiters."],["tech:AWS","Build a resume that showcases your cloud expertise."],["tech:Cloud","Build a resume that showcases your cloud expertise."],["tech:Data architecture","Build a resume that reflects your architectural expertise."],["tech:Python","Showcase your Python skills with a professional resume."],["tech:Generative AI","Show recruiters the AI work you can really do."],["tech:Streaming","Turn your streaming experience into a job-ready resume."]]};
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

/* readership analytics: views, engaged reads, public counts, Trending (tools/analytics.py) */
(function () {
  if (window.MTA) return;
  var API = 'https://mitechshots-feedback.mitechshots.workers.dev', GA4 = '';
  var CFG = { secs: 30, depth: 60, shortSecs: 12, shortDepth: 50, shortMins: 3 };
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
  function content() { return document.querySelector('doc-page') || document.querySelector('main'); }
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
    var st = document.createElement('style'); st.textContent = ".mt-eng { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px; margin: 6px 0 12px; color: var(--muted, #66594a);\n  font: 600 13.5px/1.4 'DM Sans', system-ui, sans-serif; letter-spacing: 0; text-transform: none; }\n.mt-eng[hidden] { display: none; }\n.mt-eng span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }\n.mt-eng svg { width: 15px; height: 15px; flex: none; opacity: .8; }\n#mt-meta .mt-eng { display: inline-flex; margin: 0 0 0 14px; vertical-align: middle; }\n.ts-meta .mt-eng { display: inline-flex; margin: 0 0 0 12px; }\n.tr-list { list-style: none; counter-reset: tr; margin: 0; padding: 0; display: grid; gap: 8px; }\n.tr-list li { counter-increment: tr; }\n.tr-list a { display: grid; grid-template-columns: 34px 1fr auto; align-items: center; gap: 4px 14px; padding: 12px 16px; background: var(--paper, #fcf8f2);\n  border: 1px solid var(--line, #e3d3bd); border-radius: 14px; color: var(--ink, #2f2619); text-decoration: none; }\n.tr-list a::before { content: counter(tr); font: 700 20px/1 var(--serif, Georgia, serif); color: var(--rust, #a9471f); grid-row: span 2; }\n.tr-list a:hover strong, .tr-list a:focus-visible strong { color: var(--rust, #a9471f); text-decoration: underline; }\n.tr-list small { color: var(--rust, #a9471f); font-weight: 700; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; }\n.tr-list strong { grid-column: 2; font-size: 16.5px; line-height: 1.35; }\n.tr-list .mt-eng { grid-column: 3; grid-row: 1 / span 2; margin: 0; justify-content: flex-end; }\n.tr-box { margin: 0 0 36px; }\n.tr-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 4px 12px; margin: 0 0 12px; }\n.tr-head h3 { margin: 0; font-size: 22px; }\n.tr-head p { margin: 0; color: var(--muted, #66594a); font-size: 13.5px; }\n@media (max-width: 600px) { .tr-list a { grid-template-columns: 28px 1fr; } .tr-list .mt-eng { grid-column: 2; grid-row: auto; justify-content: flex-start; } }\n.mt-consent { position: fixed; left: 16px; right: 16px; bottom: 16px; z-index: 60; max-width: 560px; margin: 0 auto; background: var(--paper, #fcf8f2);\n  color: var(--ink, #2f2619); border: 1px solid var(--line, #e3d3bd); border-radius: 16px; box-shadow: 0 10px 30px rgba(43,33,23,.18); padding: 16px 18px;\n  font: 15px/1.5 'DM Sans', system-ui, sans-serif; }\n.mt-consent p { margin: 0 0 10px; }\n.mt-consent a { color: var(--rust, #a9471f); }\n.mt-consent .acts { display: flex; gap: 8px; flex-wrap: wrap; }\n.mt-consent button { min-height: 40px; padding: 0 16px; border-radius: 999px; font: 700 14px 'DM Sans', system-ui, sans-serif; cursor: pointer;\n  border: 1.5px solid var(--rust, #a9471f); background: transparent; color: var(--rust, #a9471f); }\n.mt-consent button.yes { background: var(--rust, #a9471f); color: #fff; }\n@media print { .mt-eng, .mt-consent { display: none !important; } }"; document.head.appendChild(st);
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
