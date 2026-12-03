(function () {
  // The page runtime renders the guide after this script may already have run, so wait for the contents box.
  var NAV = 96, tries = 0;
  function ready() {
    if (document.getElementById('mt-toc') || tries++ > 60) init(); else setTimeout(ready, 100);
  }
  function init() {
    deepLink();
    spy();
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
