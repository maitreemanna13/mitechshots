"""Reading aids on the study guides: syntax colours, collapsible chapters in the contents, and tools for question sets.

Added to assets/guide.js and to the guide style block by build_site.py. No library and no extra request.
Test: node tools/test_guide_ui.mjs
"""

# The tokenizer has no browser dependency, so the node test can load it alone.
HIGHLIGHT_JS = r'''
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
'''

JS = r'''
/* MiTechShots reading aids: syntax colours, chapters in the contents, question tools (tools/guide_ui.py) */
(function () {
  var all = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
''' + HIGHLIGHT_JS + r'''
  // ---- syntax colours with the CSS Custom Highlight API. The page's elements do not change, so copying,
  // searching and printing stay as they were. A browser without the API shows plain code, as before.
  var can = window.CSS && CSS.highlights && window.Highlight && window.StaticRange, sets = {}, seen = window.WeakSet ? new WeakSet() : null, io = null;
  function paint(pre) {
    var walk = document.createTreeWalker(pre, NodeFilter.SHOW_TEXT), nodes = [], text = '', nd;
    while ((nd = walk.nextNode())) { nodes.push([text.length, nd]); text += nd.data; }
    var rgb = (getComputedStyle(pre).color.match(/\d+/g) || [0]).map(Number);
    if (!nodes.length || rgb[0] < 180) return;          // dark text on a light box is program output, not code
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
    all('doc-page pre').forEach(function (p) {
      if (seen.has(p)) return;
      seen.add(p);
      if (io) io.observe(p); else paint(p);
    });
  }

  // ---- long guides: each chapter in the contents can open its own list of subsections
  var uid = 0;
  function chapters() {
    var toc = document.getElementById('mt-toc');
    if (!toc || toc.querySelector('.mt-toc-row, .mt-toc-hide')) return;
    var links = all('a[href^="#"]', toc), subs = {}, cur = null;
    if (links.length < 12) return;
    all('doc-page h2[id], doc-page h3[id]').forEach(function (h) {
      if (h.tagName === 'H2') { cur = h.id; subs[cur] = []; } else if (cur) subs[cur].push(h);
    });
    links.forEach(function (a) {
      var hs = subs[decodeURIComponent(a.getAttribute('href').slice(1))] || [];
      if (hs.length < 2) return;
      var row = document.createElement('div'), b = document.createElement('button'), ul = document.createElement('ul');
      row.className = 'mt-toc-row'; ul.className = 'mt-toc-sub'; ul.id = 'mt-toc-sub-' + (++uid); ul.hidden = true;
      b.type = 'button'; b.className = 'mt-toc-more';
      b.setAttribute('aria-label', 'Subsections of ' + a.textContent.trim());
      b.setAttribute('aria-controls', ul.id);
      hs.forEach(function (h) {
        var li = document.createElement('li'), s = document.createElement('a');
        s.href = '#' + h.id; s.textContent = h.textContent.trim(); li.appendChild(s); ul.appendChild(li);
      });
      function open(on) { ul.hidden = !on; b.setAttribute('aria-expanded', on ? 'true' : 'false'); }
      open(false);
      var mine = false;                                 // what the reader chose, restored when the filter is cleared
      b.addEventListener('click', function () { open(ul.hidden); mine = !ul.hidden; });
      a.parentNode.insertBefore(row, a);
      row.appendChild(a); row.appendChild(b); row.appendChild(ul);
      a.mtRow = row;
      a.mtFilter = function (q, hit) {                  // called by the contents filter
        var any = false;
        all('li', ul).forEach(function (li) {
          var ok = !q || li.textContent.toLowerCase().indexOf(q) !== -1;
          if (q && ok) any = true;
          li.style.display = ok || hit ? '' : 'none';
        });
        open(q ? any : mine);
        return hit || any;
      };
    });
    var title = toc.firstElementChild, t = document.createElement('button');
    t.type = 'button'; t.className = 'mt-toc-hide'; t.textContent = 'Hide'; t.setAttribute('aria-expanded', 'true');
    t.setAttribute('aria-label', 'Hide the contents');
    t.addEventListener('click', function () {
      var off = toc.classList.toggle('mt-toc-closed');
      t.textContent = off ? 'Show' : 'Hide';
      t.setAttribute('aria-label', (off ? 'Show' : 'Hide') + ' the contents'); t.setAttribute('aria-expanded', off ? 'false' : 'true');
    });
    title.appendChild(t);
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
    if (document.querySelector('doc-page .mt-qbar')) return;
    var groups = [], cur = null;
    all('doc-page h2[id], doc-page details').forEach(function (x) {
      if (x.tagName === 'H2') { cur = { h: x, ds: [] }; groups.push(cur); } else if (cur) cur.ds.push(x);
    });
    groups.forEach(function (g) { if (g.ds.length > 2) tools(g.h, g.ds); });
  }

  // ---- code and tables that scroll sideways can be reached with the Tab key and scrolled with the arrow keys
  var ro = null, watched = window.WeakSet ? new WeakSet() : null;
  function scrollers() {
    if (!window.ResizeObserver || !watched) return;
    // the observer reports after layout, also when a closed answer opens or the window changes its width
    if (!ro) ro = new ResizeObserver(function (es) {
      es.map(function (e) { return [e.target, e.target.scrollWidth > e.target.clientWidth + 1 && e.target.clientWidth > 0]; }).forEach(function (x) {
        if (x[1] && getComputedStyle(x[0]).overflowX !== 'visible') x[0].setAttribute('tabindex', '0'); else x[0].removeAttribute('tabindex');
      });
    });
    all('doc-page pre, doc-page table, doc-page .mt-scroll-x').forEach(function (x) {
      if (watched.has(x)) return;
      watched.add(x); ro.observe(x);
    });
  }

  function run() { colour(); questionSets(); chapters(); scrollers(); }
  var tries = 0;
  function ready() {                                    // the page runtime renders the guide late and may render it again
    if (!document.getElementById('mt-toc') && tries++ < 60) return setTimeout(ready, 100);
    [50, 1300, 3100].forEach(function (t) { setTimeout(run, t); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
})();
'''

CSS = '''
    ::highlight(mt-com) { color: #b9a78f; }
    ::highlight(mt-str) { color: #bfd69a; }
    ::highlight(mt-kw) { color: #f2a88a; }
    ::highlight(mt-num) { color: #f3cf85; }
    ::highlight(mt-fn) { color: #a9cbef; }
    ::highlight(mt-key) { color: #d8bdf2; }
    .mt-toc-row { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 0 2px; min-width: 0; }
    .mt-toc-row > a { flex: 1 1 0; min-width: 0; }
    .mt-toc-more { flex: 0 0 28px; height: 28px; padding: 0; border: 0; border-radius: 8px; background: transparent; color: #a9471f; cursor: pointer; }
    .mt-toc-more::before { content: ""; display: inline-block; width: 7px; height: 7px; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(-45deg); transition: transform .15s; }
    .mt-toc-more[aria-expanded="true"]::before { transform: rotate(45deg) translate(-2px, -2px); }
    .mt-toc-more:hover { background: #efe3d2; }
    .mt-toc-sub { flex: 0 0 100%; box-sizing: border-box; list-style: none; margin: 2px 0 8px; padding: 0 0 0 14px; border-left: 2px solid #e3d3bd; }
    .mt-toc-sub[hidden] { display: none; }
    doc-page .mt-toc-sub li { font-size: 13.5px !important; line-height: 1.4 !important; margin: 0; }
    .mt-toc-sub a { display: block; padding: 4px 6px; text-decoration: none; }
    .mt-toc-hide { float: right; margin: -4px 0 0 12px; padding: 4px 12px; font: 700 12px 'DM Sans', sans-serif; color: #a9471f; background: #fff; border: 1.5px solid #e3d3bd; border-radius: 999px; cursor: pointer; }
    @media screen and (min-width: 1240px) { .mt-toc-hide { display: none; } }
    @media screen and (max-width: 1239px) {
      #mt-toc.mt-toc-closed > *:not(:first-child) { display: none !important; }
      .mt-toc-more { flex-basis: 36px; height: 32px; }
    }
    .mt-qbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 18px 0 14px; }
    .mt-qbar button { font: 600 14px 'DM Sans', sans-serif; padding: 7px 14px; min-height: 36px; color: #2f2619; background: #fff; border: 1.5px solid #e3d3bd; border-radius: 999px; cursor: pointer; }
    .mt-qbar button:hover { border-color: #a9471f; }
    .mt-qbar button span { color: #66594a; font-weight: 500; }
    .mt-qbar button[aria-pressed="true"] { color: #fff; background: #a9471f; border-color: #a9471f; }
    .mt-qbar button[aria-pressed="true"] span { color: #fff; }
    .mt-qbar .mt-qall { color: #a9471f; }
    .mt-qstat { font-size: 14px; color: #66594a; }
    .mt-qbar button:focus-visible, .mt-toc-more:focus-visible, .mt-toc-hide:focus-visible { outline: 3px solid rgba(169,71,31,.45); outline-offset: 2px; }
    doc-page pre:focus-visible, doc-page table:focus-visible, .mt-scroll-x:focus-visible { outline: 3px solid #a9471f; outline-offset: 2px; }
    @media print { .mt-qbar, .mt-toc-more, .mt-toc-hide { display: none; } }
'''
