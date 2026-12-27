
/* learner progress on guide pages */
(function () {
  var P = window.MT_P, page = window.MT_PAGE;
  if (!P || !page) return;
  P.visit(page);
  var st = document.createElement('style');
  st.textContent = ".mt-bm { margin-left: 14px; font: 700 12px 'DM Sans', sans-serif; letter-spacing: .08em; text-transform: uppercase;\n  color: var(--rust); background: transparent; border: 1.5px solid var(--line); border-radius: 999px; padding: 5px 12px; cursor: pointer; vertical-align: middle; }\n.mt-bm:hover, .mt-bm:focus-visible { border-color: var(--rust); }\n.mt-bm[aria-pressed=\"true\"] { background: var(--rust); border-color: var(--rust); color: var(--on-accent); }\n@media print { .mt-bm { display: none; } }";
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
    var heads = document.querySelectorAll('.gd h2[id]'), pick = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].getBoundingClientRect().top <= 160) pick = heads[i]; else break;
    }
    var id = pick ? pick.id : '';
    if (id && id !== last) { last = id; P.section(page.url, id, pick.textContent.replace(/\s+/g, ' ').trim()); }
  }
  window.addEventListener('scroll', function () { if (!timer) timer = setTimeout(track, 700); }, { passive: true });
})();

/* MiTechShots reading aids: syntax colours, question tools (tools/guide_ui.py) */
(function () {
  var all = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  function words(s) { var o = Object.create(null); s.split(' ').forEach(function (w) { o[w] = 1; }); return o; }
  var KW = {
    python: words('and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield True False None self match case'),
    sql: words('SELECT FROM WHERE GROUP BY ORDER HAVING LIMIT OFFSET JOIN LEFT RIGHT INNER OUTER FULL CROSS LATERAL ON USING AS WITH RECURSIVE UNION ALL EXCEPT INTERSECT DISTINCT INSERT INTO VALUES UPDATE SET DELETE MERGE MATCHED WHEN THEN ELSE END CASE AND OR NOT NULL IS IN EXISTS BETWEEN LIKE ILIKE CREATE REPLACE TABLE VIEW MATERIALIZED TEMPORARY TEMP INDEX SCHEMA DATABASE CATALOG EXTERNAL STREAM PIPE TASK FUNCTION PROCEDURE RETURNS LANGUAGE ALTER ADD COLUMN DROP IF TRUNCATE COPY UNLOAD GRANT REVOKE TO PRIMARY KEY FOREIGN REFERENCES UNIQUE CHECK DEFAULT CONSTRAINT PARTITION PARTITIONED CLUSTER CLUSTERED OVER ROWS RANGE PRECEDING FOLLOWING UNBOUNDED CURRENT ROW QUALIFY WINDOW ASC DESC NULLS FIRST LAST INTERVAL CAST TRUE FALSE BEGIN COMMIT ROLLBACK TRANSACTION EXPLAIN ANALYZE OPTIMIZE VACUUM ZORDER DESCRIBE SHOW USE FORMAT LOCATION OPTIONS TBLPROPERTIES WATERMARK FOR INT INTEGER BIGINT SMALLINT STRING VARCHAR CHAR TEXT DECIMAL NUMERIC DOUBLE FLOAT DATE TIMESTAMP TIMESTAMPTZ BOOLEAN ARRAY MAP STRUCT JSON JSONB SERIAL IDENTITY GENERATED ALWAYS ENFORCED'),
    java: words('abstract boolean break byte case catch class const continue def default do double else enum export extends false final finally float for function if implements import instanceof int interface let long new null object override package private protected public return sealed static string super switch this throw throws trait true try type val var void while with yield async await'),
    bash: words('if then else elif fi for in do done while case esac function export local return echo set source exit FROM RUN COPY WORKDIR ENV CMD ENTRYPOINT EXPOSE ARG USER'),
    hcl: words('resource provider variable module output terraform data locals true false null for in if'),
    yaml: words('true false null yes no True False'), json: words('true false null'), properties: words('true false')
  };
  // order matters: a comment or a string is taken whole before anything inside it
  var STR1 = '"(?:[^"\\\\\\n]|\\\\.)*"|\'(?:[^\'\\\\\\n]|\\\\.)*\'';
  var NUM = '\\b\\d[\\d_]*(?:\\.\\d+)?(?:[eE][+-]?\\d+)?\\b', WORD = '[A-Za-z_][\\w]*';
  function rx(com, str, key) { return new RegExp('(' + (com || '$^') + ')|(' + (str || '$^') + ')|(' + (key || '$^') + ')|(' + NUM + ')|(' + WORD + ')', 'gm'); }
  var HASH = '(?:^|(?<=\\s))#[^\\n]*';
  var RULES = {
    python: rx('#[^\\n]*', '[rbfuRBFU]{0,2}(?:"""[\\s\\S]*?"""|\'\'\'[\\s\\S]*?\'\'\'|' + STR1 + ')', '^\\s*@[\\w.]+'),
    sql: rx('--[^\\n]*|/\\*[\\s\\S]*?\\*/', '\'(?:[^\']|\'\')*\'', '\\{\\{[\\s\\S]*?\\}\\}|\\{%[\\s\\S]*?%\\}'),
    java: rx('//[^\\n]*|/\\*[\\s\\S]*?\\*/', STR1 + '|`(?:[^`\\\\]|\\\\.)*`', '@[A-Z]\\w*'),
    bash: rx(HASH, '"(?:[^"\\\\]|\\\\[\\s\\S])*"|(?<=[\\s=(,:]|^)\'[^\']*\'', '\\$\\{[^}\\n]*\\}|\\$\\w+|(?<=\\s)--?[A-Za-z][\\w-]*'),
    hcl: rx('(?:^|(?<=\\s))(?:#|//)[^\\n]*', STR1, '^\\s*[\\w-]+(?=\\s*=)'),
    yaml: rx(HASH, '(?<=[\\s\\[{,])(?:' + STR1 + ')', '^\\s*(?:- )*[\\w./$"-]+(?=:(?:\\s|$))'),
    json: rx('(?:^|(?<=\\s))//[^\\n]*', '"(?:[^"\\\\\\n]|\\\\.)*"(?!\\s*:)', '"(?:[^"\\\\\\n]|\\\\.)*"(?=\\s*:)'),
    properties: rx('^\\s*[#;][^\\n]*', '', '^\\s*[\\w.-]+(?=\\s*=)|^\\s*\\[[^\\]\\n]+\\]')
  };
  var ALIAS = { dockerfile: 'bash', sh: 'bash', shell: 'bash', ini: 'properties', scala: 'java', groovy: 'java', js: 'java' };

  // Older guides do not name the language. Guess only from clear signs; plain text and diagrams stay plain.
  function detect(t) {
    function n(re) { return (t.match(re) || []).length; }
    if (/[\u2500-\u257f\u25b6\u25bc\u2193\u2192]{2}/.test(t)) return null;
    var lines = t.split('\n').filter(function (l) { return l.trim(); }).length;
    if (/^\s*[\[{]/.test(t) && /"[\w$.:@-]+"\s*:/.test(t) && !/^\s*(?:import|from|def)\s/m.test(t)) return 'json';
    if (/^\s*(?:resource|provider|variable|module|terraform|output|data)\s+(?:"[^"]*"\s*)*\{/m.test(t)) return 'hcl';
    if (/^FROM \S+[:\w./-]+\s*$/m.test(t) && /^(?:RUN|COPY|CMD|WORKDIR|ENTRYPOINT) /m.test(t)) return 'bash';
    var score = {
      python: 3 * n(/^\s*(?:import [a-z_]\w*|from [\w.]+ import |def \w+\(|class \w+[^{]*:\s*$|@\w[\w.]*(?:\(|\s*$)|async def )/gm) +
              2 * n(/^\s*(?:for .+ in .+:|if .+:|elif .+:|else:|try:|except.*:|with .+:|while .+:|return\b.*)\s*(?:#.*)?$/gm) +
              2 * n(/^\s*print\(/gm) + n(/^\s*[a-z_][\w.\[\]"']*(?:, \w+)* = [^=;\n]*$/gm) + n(/^\s*\.\w+\(/gm) + n(/^[a-z_]\w*\.\w+\([^;{\n]*$/gm),
      sql: 3 * n(/^\s*(?:SELECT|INSERT INTO|CREATE |MERGE INTO|DELETE FROM|ALTER |UPDATE \w+|WITH \w+ AS|COPY |UNLOAD|GRANT |DROP |EXPLAIN|OPTIMIZE |VACUUM |CALL \w|SET \w|SHOW |DESCRIBE )/gm) +
           2 * n(/^\s*(?:FROM|WHERE|GROUP BY|ORDER BY|(?:LEFT |INNER |RIGHT |FULL |CROSS )?JOIN|HAVING|WHEN |VALUES|PARTITION BY|USING|ON )\b/gm) +
           (/^\s*select\b/m.test(t) && /^\s*from\b/m.test(t) ? 3 * n(/^\s*(?:select|from|where|with|group by|order by|(?:left |inner )?join)\b/gm) : 0),
      java: 3 * n(/^\s*(?:public|private|protected) |^\s*import (?:java|org|com|static)[\w.*]*;|^\s*(?:val|const|let) \w+|^\s*(?:pipeline|stage\(.*\)|steps|stages|agent)\s*\{?|=> \{/gm) + n(/;\s*$/gm),
      bash: 3 * n(/^\s*(?:#!\/|\$ |(?:sudo |)(?:aws|docker|kubectl|helm|git|pip|curl|cd|mkdir|chmod|export|hdfs|hadoop|spark-submit|databricks|dbt|terraform|airflow|npm|python|apt|apt-get|ssh|java|kafka-[\w-]+|systemctl|gcloud|az|crontab|yum|wget|tar|ls|cat|jps|[\w./-]+\.sh|echo) )/gm),
      yaml: 0
    };
    var keys = n(/^\s*(?:- )*[\w./$"-]+:(?:\s|$)/gm);
    if (keys >= 2 && keys >= lines * 0.5 && !/[;{]\s*$/m.test(t)) score.yaml = 3 * keys;
    var best = null;
    ['python', 'sql', 'java', 'bash', 'yaml'].forEach(function (k) { if (score[k] >= 2 && (!best || score[k] > score[best])) best = k; });
    return best;
  }

  // [start, end, type] for every coloured piece of the text
  function tokens(t, lang) {
    lang = ALIAS[lang] || lang;
    var re = RULES[lang], kw = KW[lang], out = [], m;
    if (!re) return out;
    re.lastIndex = 0;
    while ((m = re.exec(t))) {
      if (!m[0]) { re.lastIndex++; continue; }
      var a = m.index, b = a + m[0].length, type = m[1] ? 'com' : m[2] ? 'str' : m[3] ? 'key' : m[4] ? 'num' : null;
      if (type === 'key') a += m[0].length - m[0].replace(/^\s+/, '').length;
      if (m[5]) {
        if (kw[lang === 'sql' ? m[5].toUpperCase() : m[5]]) type = 'kw';
        else if (lang !== 'yaml' && lang !== 'bash' && lang !== 'properties' && t.charAt(b) === '(') type = 'fn';
      }
      if (type) out.push([a, b, type]);
    }
    return out;
  }

  // ---- syntax colours with the CSS Custom Highlight API. The page's elements do not change, so copying,
  // searching and printing stay as they were. A browser without the API shows plain code, as before.
  var can = window.CSS && CSS.highlights && window.Highlight && window.StaticRange, sets = {}, seen = window.WeakSet ? new WeakSet() : null, io = null;
  function paint(pre) {
    var walk = document.createTreeWalker(pre, NodeFilter.SHOW_TEXT), nodes = [], text = '', nd;
    while ((nd = walk.nextNode())) { nodes.push([text.length, nd]); text += nd.data; }
    if (!nodes.length) return;
    var lang = pre.getAttribute('data-lang') || detect(text), at = 0;
    if (!lang) return;
    tokens(text, lang).forEach(function (k) {
      while (at + 1 < nodes.length && nodes[at + 1][0] <= k[0]) at++;
      var s = nodes[at], e = s, j = at;
      while (j + 1 < nodes.length && nodes[j + 1][0] < k[1]) e = nodes[++j];
      if (!sets[k[2]]) { sets[k[2]] = new Highlight(); CSS.highlights.set('mt-' + k[2], sets[k[2]]); }
      sets[k[2]].add(new StaticRange({ startContainer: s[1], startOffset: k[0] - s[0], endContainer: e[1], endOffset: k[1] - e[0] }));
    });
  }
  function colour() {
    if (!can || !seen) return;
    if (!io && window.IntersectionObserver) io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); paint(e.target); } });
    }, { rootMargin: '1200px 0px' });
    all('.gd pre.py-code').forEach(function (p) {
      if (seen.has(p)) return;
      seen.add(p);
      if (io) io.observe(p); else paint(p);
    });
  }

  // ---- question sets: show one level, and open or close all answers
  var LEVELS = ['Beginner', 'Intermediate', 'Advanced', 'Architect'];
  function card(d) {                                    // the question box around an answer, with its level
    var c = d.parentNode, s = c && c.querySelector && c.querySelector('strong');
    if (!s || !/^Q\d+$/.test(s.textContent.trim()) || c.querySelectorAll('details').length !== 1) return null;
    var b = s.nextElementSibling, l = b ? b.textContent.trim() : '';
    return LEVELS.indexOf(l) < 0 ? null : { el: c, level: l, d: d };
  }
  function button(text, cls) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = cls; b.textContent = text;
    return b;
  }
  function tools(head, ds) {
    var cards = ds.map(card).filter(Boolean), isQ = cards.length === ds.length;
    var name = ds.every(function (d) { return /^show answer$/i.test(d.firstElementChild.textContent.trim()); }) ? 'answers' : 'details';
    var bar = document.createElement('div');
    bar.className = 'mt-qbar'; bar.setAttribute('role', 'group');
    bar.setAttribute('aria-label', isQ ? 'Question tools' : 'Section tools');
    var status = document.createElement('span');
    status.className = 'mt-qstat'; status.setAttribute('role', 'status');
    var toggle = button('', 'mt-qall');
    function visible() { return isQ ? cards.filter(function (c) { return c.el.style.display !== 'none'; }).map(function (c) { return c.d; }) : ds; }
    function closed() { return visible().some(function (d) { return !d.open; }); }
    function label() { toggle.textContent = (closed() ? 'Show all ' : 'Hide all ') + name; }
    toggle.addEventListener('click', function () {
      var on = closed();
      visible().forEach(function (d) { d.open = on; });
      label();
    });
    ds.forEach(function (d) { d.addEventListener('toggle', label); });
    var have = isQ ? LEVELS.filter(function (l) { return cards.some(function (c) { return c.level === l; }); }) : [];
    if (have.length > 1) {
      var btns = ['All'].concat(have).map(function (l) {
        var n = l === 'All' ? cards.length : cards.filter(function (c) { return c.level === l; }).length;
        var b = button(l + ' ', 'mt-qlvl'), s = document.createElement('span');
        s.textContent = n; b.appendChild(s);
        b.setAttribute('aria-pressed', l === 'All' ? 'true' : 'false');
        b.addEventListener('click', function () {
          btns.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
          cards.forEach(function (c) { c.el.style.display = l === 'All' || c.level === l ? '' : 'none'; });
          status.textContent = l === 'All' ? '' : 'Showing ' + n + ' of ' + cards.length;
          label();
        });
        bar.appendChild(b);
        return b;
      });
    }
    bar.appendChild(toggle); bar.appendChild(status);
    label();
    if (isQ) cards[0].el.parentNode.insertBefore(bar, cards[0].el);
    else {                                              // below the heading and its introduction
      var after = head.nextElementSibling && head.nextElementSibling.tagName === 'P' ? head.nextElementSibling : head;
      after.parentNode.insertBefore(bar, after.nextSibling);
    }
  }
  function questionSets() {
    if (document.querySelector('.gd .mt-qbar')) return;
    var groups = [], cur = null;
    all('.gd h2[id], .gd details').forEach(function (x) {
      if (x.tagName === 'H2') { cur = { h: x, ds: [] }; groups.push(cur); } else if (cur) cur.ds.push(x);
    });
    groups.forEach(function (g) { if (g.ds.length > 2) tools(g.h, g.ds); });
  }

  colour(); questionSets();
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
    Array.prototype.forEach.call(document.querySelectorAll('.gd h2[id], .gd h3[id]'), function (h) {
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
    var guide = document.querySelector('.gd');
    if (!document.querySelector('.sh-top')) {
      var top = bar(info); top.classList.add('sh-top');
      {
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
      var host = (function () {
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
    var st = document.createElement('style'); st.textContent = ".mt-eng { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px; margin: 6px 0 12px; color: var(--muted, #66594a);\n  font: 600 13.5px/1.4 'DM Sans', system-ui, sans-serif; letter-spacing: 0; text-transform: none; }\n.mt-eng[hidden] { display: none; }\n.mt-eng span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }\n.mt-eng svg { width: 15px; height: 15px; flex: none; opacity: .8; }\n#mt-meta .mt-eng { display: inline-flex; margin: 0 0 0 14px; vertical-align: middle; }\n.ts-meta .mt-eng { display: inline-flex; margin: 0 0 0 12px; }\n.tr-list { list-style: none; counter-reset: tr; margin: 0; padding: 0; display: grid; gap: 8px; }\n.tr-list li { counter-increment: tr; }\n.tr-list a { display: grid; grid-template-columns: 34px 1fr auto; align-items: center; gap: 4px 14px; padding: 12px 16px; background: var(--paper, #fcf8f2);\n  border: 1px solid var(--line, #e3d3bd); border-radius: 14px; color: var(--ink, #2f2619); text-decoration: none; }\n.tr-list a::before { content: counter(tr); font: 700 20px/1 var(--serif, Georgia, serif); color: var(--rust, #a9471f); grid-row: span 2; }\n.tr-list a:hover strong, .tr-list a:focus-visible strong { color: var(--rust, #a9471f); text-decoration: underline; }\n.tr-list small { color: var(--rust, #a9471f); font-weight: 700; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; }\n.tr-list strong { grid-column: 2; font-size: 16.5px; line-height: 1.35; }\n.tr-list .mt-eng { grid-column: 3; grid-row: 1 / span 2; margin: 0; justify-content: flex-end; }\n.tr-box { margin: 0 0 36px; }\n.tr-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 4px 12px; margin: 0 0 12px; }\n.tr-head h3 { margin: 0; font-size: 22px; }\n.tr-head p { margin: 0; color: var(--muted, #66594a); font-size: 13.5px; }\n@media (max-width: 600px) { .tr-list a { grid-template-columns: 28px 1fr; } .tr-list .mt-eng { grid-column: 2; grid-row: auto; justify-content: flex-start; } }\n.mt-consent { position: fixed; left: 16px; right: 16px; bottom: 16px; z-index: 60; max-width: 560px; margin: 0 auto; background: var(--paper, #fcf8f2);\n  color: var(--ink, #2f2619); border: 1px solid var(--line, #e3d3bd); border-radius: 16px; box-shadow: 0 10px 30px rgba(43,33,23,.18); padding: 16px 18px;\n  font: 15px/1.5 'DM Sans', system-ui, sans-serif; }\n.mt-consent p { margin: 0 0 10px; }\n.mt-consent a { color: var(--rust, #a9471f); }\n.mt-consent .acts { display: flex; gap: 8px; flex-wrap: wrap; }\n.mt-consent button { min-height: 40px; padding: 0 16px; border-radius: 999px; font: 700 14px 'DM Sans', system-ui, sans-serif; cursor: pointer;\n  border: 1.5px solid var(--rust, #a9471f); background: transparent; color: var(--rust, #a9471f); }\n.mt-consent button.yes { background: var(--rust, #a9471f); color: var(--on-accent, #fff); }\n@media print { .mt-eng, .mt-consent { display: none !important; } }"; document.head.appendChild(st);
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
