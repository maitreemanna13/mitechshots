/* Databricks Data Engineer courses: interactive tools (source: tools/dbxcert/assets/dbx.js).
   Eight study tools on the shared tools page. Everything runs in the browser: nothing is sent anywhere and nothing connects to a workspace. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  function tool(id, html, init) { var t = $('.aw-tool[data-tool="' + id + '"] .aw-toolbody'); if (t) { t.innerHTML = html; init(t); } }
  function radios(name, legend, opts) {
    return '<fieldset><legend>' + legend + '</legend>' + opts.map(function (o, i) { return '<label><input type="radio" name="' + name + '" value="' + o[0] + '"' + (i === 0 ? ' checked' : '') + '> ' + o[1] + '</label>'; }).join('') + '</fieldset>';
  }
  function val(box, name) { var i = $('input[name="' + name + '"]:checked', box); return i ? i.value : ''; }
  function table(head, rows) {
    return '<div class="py-tbl"><table><thead><tr>' + head.map(function (h) { return '<th>' + h + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr>' + r.map(function (c) { return '<td>' + c + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>';
  }
  function ranked(list) {
    list.sort(function (a, b) { return b.s - a.s; });
    return '<ol class="aw-rank">' + list.filter(function (x) { return x.s > 0; }).slice(0, 4).map(function (x, i) {
      return '<li><strong>' + esc(x.n) + '</strong>' + (i === 0 ? ' · best fit' : '') + '<small>' + x.why.filter(Boolean).map(esc).join(' ') + '</small></li>'; }).join('') + '</ol>' +
      '<p class="aw-count">A study aid that scores the main trade-offs only. Check limits and current features in the official documentation.</p>';
  }

  // 1. Delta transaction log visualizer
  tool('delta-log', '<p>Each button writes one commit to the log, as Delta does. Click a commit to see the snapshot a reader gets with <code>VERSION AS OF</code> that version.</p>' +
    '<div class="dbx-row"><button type="button" class="btn btn-line" data-op="append">INSERT (adds 2 files)</button><button type="button" class="btn btn-line" data-op="update">UPDATE (rewrites 1 file)</button>' +
    '<button type="button" class="btn btn-line" data-op="delete">DELETE (rewrites 1 file)</button><button type="button" class="btn btn-line" data-op="optimize">OPTIMIZE (compacts)</button>' +
    '<button type="button" class="btn btn-line" data-op="vacuum">VACUUM (after retention)</button><button type="button" class="btn btn-line" data-op="reset">Start again</button></div>' +
    '<div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var log, n, sel, vacuumed;
      var reset = function () { log = [{ op: 'CREATE TABLE AS SELECT', add: ['part-001', 'part-002', 'part-003'], rm: [] }]; n = 3; sel = 0; vacuumed = []; };
      var snap = function (v) { var s = []; for (var i = 0; i <= v; i++) { s = s.concat(log[i].add).filter(function (f) { return log[i].rm.indexOf(f) < 0; }); } return s; };
      var nf = function () { n += 1; return 'part-' + ('00' + n).slice(-3); };
      var render = function () {
        var cur = snap(log.length - 1), at = snap(sel);
        var removed = []; log.forEach(function (c) { removed = removed.concat(c.rm); });
        var html = '<div class="dbx-log">' + log.map(function (c, v) {
          return '<div class="dbx-commit' + (v === sel ? ' is-sel' : '') + '" data-v="' + v + '" role="button" tabindex="0"><b>_delta_log/' + ('0000000000000000000' + v).slice(-20) + '.json</b> · ' + esc(c.op) + '<br>' +
            c.add.map(function (f) { return '<span class="dbx-add">add ' + f + '.parquet</span>'; }).join(' ') + ' ' + c.rm.map(function (f) { return '<span class="dbx-rm">remove ' + f + '.parquet</span>'; }).join(' ') + '</div>';
        }).join('') + '</div>';
        html += '<h3>Version ' + sel + ' snapshot (' + at.length + ' files)</h3><div class="dbx-files">' + at.map(function (f) { return '<span class="dbx-file">' + f + '</span>'; }).join('') + '</div>';
        var gone = at.filter(function (f) { return vacuumed.indexOf(f) >= 0; });
        if (gone.length) html += '<p class="dbx-no">Time travel to version ' + sel + ' now fails: VACUUM deleted ' + gone.join(', ') + '.</p>';
        html += '<p>Current version ' + (log.length - 1) + ' has ' + cur.length + ' files. Files marked removed but still on storage: ' +
          (removed.filter(function (f) { return vacuumed.indexOf(f) < 0 && cur.indexOf(f) < 0; }).join(', ') || 'none') + '. They stay until VACUUM runs after the retention period (7 days by default), which is what makes time travel possible.</p>' +
          '<p class="aw-count">Simplified: real logs also hold metadata, protocol and statistics, and write a checkpoint every so many commits; deletion vectors can avoid rewriting files for small deletes.</p>';
        $('.aw-tout', box).innerHTML = html;
      };
      box.addEventListener('click', function (e) {
        var b = e.target.closest('[data-op]'), c = e.target.closest('[data-v]');
        if (c) { sel = +c.getAttribute('data-v'); render(); return; }
        if (!b) return;
        var op = b.getAttribute('data-op'), cur = snap(log.length - 1);
        if (op === 'reset') reset();
        else if (op === 'append') log.push({ op: 'WRITE (append)', add: [nf(), nf()], rm: [] });
        else if ((op === 'update' || op === 'delete') && cur.length) { var f = cur[0]; log.push({ op: op === 'update' ? 'UPDATE' : 'DELETE', add: [nf()], rm: [f] }); }
        else if (op === 'optimize' && cur.length > 1) log.push({ op: 'OPTIMIZE', add: [nf()], rm: cur.slice() });
        else if (op === 'vacuum') { var all = []; log.forEach(function (x) { all = all.concat(x.rm); }); vacuumed = all.filter(function (f) { return cur.indexOf(f) < 0; }); log.push({ op: 'VACUUM END (no data change)', add: [], rm: [] }); }
        sel = op === 'reset' ? 0 : log.length - 1; render();
      });
      box.addEventListener('keydown', function (e) { if ((e.key === 'Enter' || e.key === ' ') && e.target.closest('[data-v]')) { e.preventDefault(); e.target.click(); } });
      reset(); render();
    });

  // 2. SCD Type 2 visualizer
  tool('scd2', '<p>Each line is one change event: <code>customer_id, sequence, segment, city</code>, or <code>customer_id, sequence, DELETE</code>. Events can be out of order: the sequence decides.</p>' +
    '<label class="py-vh" for="scd-in">Change events</label><textarea id="scd-in" rows="7" spellcheck="false">1, 1, retail, Pune\n2, 2, retail, Leeds\n1, 4, premium, Pune\n1, 3, retail, Mumbai\n2, 5, DELETE\n3, 6, private, Austin</textarea>' +
    '<div class="aw-qs">' + radios('track', 'Track history on', [['all', 'All columns'], ['segment', 'segment only (city changes update in place)']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var ev = [], bad = [];
        $('textarea', box).value.split('\n').forEach(function (l, i) {
          if (!l.trim()) return; var p = l.split(',').map(function (s) { return s.trim(); });
          if (p.length < 3 || isNaN(+p[1])) { bad.push(i + 1); return; }
          ev.push({ k: p[0], seq: +p[1], del: /^delete$/i.test(p[2]), seg: p[2], city: p[3] || '' });
        });
        ev.sort(function (a, b) { return a.seq - b.seq; });
        var track = val(box, 'track'), t1 = {}, t2 = [];
        ev.forEach(function (e) {
          if (e.del) { delete t1[e.k]; } else { t1[e.k] = e; }
          var open = t2.filter(function (r) { return r.k === e.k && r.end === null; })[0];
          if (e.del) { if (open) open.end = e.seq; return; }
          if (open && track === 'segment' && open.seg === e.seg) { open.city = e.city; return; }
          if (open) open.end = e.seq;
          t2.push({ k: e.k, seg: e.seg, city: e.city, start: e.seq, end: null });
        });
        var keys = Object.keys(t1).sort();
        $('.aw-tout', box).innerHTML = (bad.length ? '<p class="dbx-no">Lines ' + bad.join(', ') + ' were ignored (need id, sequence, value).</p>' : '') +
          '<h3>SCD Type 1: current state only</h3>' + table(['customer_id', 'segment', 'city'], keys.map(function (k) { return [esc(k), esc(t1[k].seg), esc(t1[k].city)]; })) +
          '<h3>SCD Type 2: history with validity</h3>' + table(['customer_id', 'segment', 'city', '__START_AT', '__END_AT'], t2.sort(function (a, b) { return a.k < b.k ? -1 : a.k > b.k ? 1 : a.start - b.start; }).map(function (r) {
            return [esc(r.k), esc(r.seg), esc(r.city), r.start, r.end === null ? '<em>NULL (current)</em>' : r.end]; })) +
          '<p class="aw-count">AUTO CDC fills __START_AT and __END_AT from the SEQUENCE BY column. A delete closes the open version in Type 2 and removes the row in Type 1. Simplified: one event per key and sequence.</p>';
      };
      box.addEventListener('input', calc); box.addEventListener('change', calc); calc();
    });

  // 3. Unity Catalog permission explorer
  var PRIVS = { cat: ['USE CATALOG', 'USE SCHEMA', 'SELECT', 'MODIFY', 'CREATE TABLE', 'OWNER'], sch: ['USE SCHEMA', 'SELECT', 'MODIFY', 'CREATE TABLE', 'OWNER'], tbl: ['SELECT', 'MODIFY', 'OWNER'] };
  var boxes = function (lvl) { return PRIVS[lvl].map(function (p) { return '<label><input type="checkbox" data-l="' + lvl + '" value="' + p + '"> ' + p + '</label>'; }).join(''); };
  tool('uc-perms', '<p>Tick what the group <strong>analysts</strong> has been granted at each level, then read what it can do. Grants on a parent are inherited by every current and future child.</p>' +
    '<ul class="dbx-tree"><li><span class="dbx-node">Catalog prod</span>' + boxes('cat') + '<ul><li><span class="dbx-node">Schema prod.cards</span>' + boxes('sch') +
    '<ul><li><span class="dbx-node">Table prod.cards.transactions</span>' + boxes('tbl') + '</li></ul></li></ul></li></ul><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var g = { cat: {}, sch: {}, tbl: {} };
        $$('input[data-l]:checked', box).forEach(function (i) { g[i.getAttribute('data-l')][i.value] = 1; });
        var catOwn = g.cat.OWNER, schOwn = catOwn || g.sch.OWNER, tblOwn = schOwn || g.tbl.OWNER;
        var useCat = catOwn || g.cat['USE CATALOG'], useSch = schOwn || g.sch['USE SCHEMA'] || g.cat['USE SCHEMA'];
        var has = function (p) { return tblOwn || g.tbl[p] || g.sch[p] || g.cat[p]; };
        var why = [];
        if (!useCat) why.push('USE CATALOG on prod is missing.');
        if (!useSch) why.push('USE SCHEMA on prod.cards (or on the catalog) is missing.');
        var row = function (action, ok, extra) { return [action, ok ? '<span class="dbx-ok">Yes</span>' : '<span class="dbx-no">No</span>', esc(ok ? extra[0] : extra[1])]; };
        var path = useCat && useSch;
        var rows = [
          row('SELECT from prod.cards.transactions', path && has('SELECT'), ['Access path and SELECT are in place' + (g.tbl.SELECT ? '.' : ' (inherited from a parent or ownership).'), why.concat(has('SELECT') ? [] : ['No SELECT on the table, schema or catalog.']).join(' ')]),
          row('INSERT, UPDATE, DELETE, MERGE on the table', path && has('MODIFY'), ['MODIFY with the access path.', why.concat(has('MODIFY') ? [] : ['No MODIFY on the table, schema or catalog.']).join(' ')]),
          row('CREATE TABLE in prod.cards', path && (schOwn || g.sch['CREATE TABLE'] || g.cat['CREATE TABLE']), ['CREATE TABLE on the schema or catalog, with the access path.', why.concat((schOwn || g.sch['CREATE TABLE'] || g.cat['CREATE TABLE']) ? [] : ['No CREATE TABLE on the schema or catalog.']).join(' ')]),
          row('GRANT SELECT on the table to someone else', tblOwn && path, ['Owners can manage grants (so can principals with MANAGE).', 'Only owners, principals with MANAGE and metastore admins can grant.'])];
        $('.aw-tout', box).innerHTML = table(['Action', 'Allowed?', 'Why'], rows) +
          '<p>Unity Catalog has no general DENY for its securables: effective access is the union of all grants, so to exclude someone, grant more narrowly or use a row filter, column mask or ABAC policy. Revoking at the table level does not remove access inherited from the schema or catalog.</p>' +
          '<p class="aw-count">Simplified model of the documented rules; MANAGE, BROWSE, functions, volumes and workspace bindings are left out.</p>';
      };
      box.addEventListener('change', calc); calc();
    });

  // 4. Ingestion method selector
  tool('ingest', '<div class="aw-qs">' + radios('src', 'Source', [['files', 'Files in cloud storage (S3)'], ['stream', 'Message bus (Kafka, Kinesis, Pub/Sub)'], ['db', 'Relational database (SQL Server, MySQL, PostgreSQL)'], ['saas', 'SaaS application (Salesforce, Workday …)'], ['local', 'A small file on my computer'], ['api', 'A REST API']]) +
    radios('freq', 'How often', [['once', 'Once'], ['batch', 'Scheduled batches'], ['cont', 'Continuously, low latency']]) +
    radios('cdc', 'Updates and deletes at the source must be applied?', [['no', 'No, new data only'], ['yes', 'Yes']]) +
    radios('copy', 'Copy the data into the lakehouse?', [['yes', 'Yes, ingest'], ['no', 'No, query it where it is']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var s = val(box, 'src'), f = val(box, 'freq'), c = val(box, 'cdc'), cp = val(box, 'copy');
        var L = [
          { n: 'Auto Loader (cloudFiles) in a job or pipeline', s: s === 'files' ? (f === 'once' ? 5 : 9) : 0, why: ['Incremental file discovery with a checkpoint, schema inference and evolution.', f === 'cont' ? 'Run it continuously on classic compute, or frequently with availableNow on serverless.' : 'Schedule with availableNow for batch.'] },
          { n: 'COPY INTO', s: s === 'files' ? (f === 'batch' ? 6 : f === 'once' ? 7 : 2) : 0, why: ['Idempotent SQL load that skips files already loaded.', 'Good for thousands of files; Auto Loader scales better for millions.'] },
          { n: 'Streaming from the bus (readStream kafka/kinesis/pubsub, or read_kafka in SQL)', s: s === 'stream' ? 9 : 0, why: ['Reads the topic incrementally with offsets in the checkpoint.', 'Keep raw payload and offsets in bronze.'] },
          { n: 'Lakeflow Connect database connector (CDC)', s: s === 'db' && cp === 'yes' ? (c === 'yes' ? 10 : 7) : 0, why: ['Managed gateway and ingestion pipeline apply inserts, updates and deletes.', 'Needs change tracking/CDC or logical replication at the source and a paid workspace.'] },
          { n: 'Lakehouse Federation (foreign catalog)', s: (s === 'db' && cp === 'no') ? 9 : (s === 'db' ? 3 : 0), why: ['Query in place with Unity Catalog governance; nothing is copied.', 'Heavy repeated workloads are better ingested.'] },
          { n: 'Lakeflow Connect managed SaaS connector', s: s === 'saas' ? 9 : 0, why: ['Managed, incremental ingestion from supported SaaS apps without code.'] },
          { n: 'Upload the file (add data UI) or a volume upload', s: s === 'local' ? 9 : 0, why: ['Creates a table from a small file in a few clicks, or stores it in a volume.'] },
          { n: 'Notebook task calling the API, landing JSON in a volume, scheduled by a job', s: s === 'api' ? 8 : 0, why: ['Python requests with secrets for credentials; then Auto Loader from the volume.'] },
          { n: 'JDBC read in a notebook', s: s === 'db' && cp === 'yes' ? (c === 'yes' ? 2 : 5) : 0, why: ['Simple for small tables and full reloads.', c === 'yes' ? 'Does not capture deletes without full comparisons.' : ''] }];
        $('.aw-tout', box).innerHTML = ranked(L);
      };
      box.addEventListener('change', calc); calc();
    });

  // 5. Watermark and late data visualizer
  tool('watermark', '<p>Events in arrival order, one per line as <code>HH:MM</code> event time. Each line is processed as its own micro-batch.</p>' +
    '<form class="aw-tform"><label>Window (minutes)<input name="w" type="number" min="1" value="10" style="width:6em"></label><label>Watermark delay (minutes)<input name="d" type="number" min="0" value="15" style="width:6em"></label></form>' +
    '<label class="py-vh" for="wm-in">Event times</label><textarea id="wm-in" rows="7" spellcheck="false">09:01\n09:04\n09:12\n09:24\n10:30\n09:05\n10:41</textarea><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var mm = function (s) { var m = s.trim().match(/^(\d{1,2}):(\d{2})$/); return m ? +m[1] * 60 + +m[2] : null; };
      var hm = function (x) { return ('0' + Math.floor(x / 60)).slice(-2) + ':' + ('0' + (x % 60)).slice(-2); };
      var calc = function () {
        var f = $('form', box), w = Math.max(1, +f.w.value || 10), d = Math.max(0, +f.d.value || 0);
        var maxSeen = null, wm = null, wins = {}, emitted = [], rows = [];
        $('textarea', box).value.split('\n').forEach(function (l) {
          var t = mm(l); if (t === null) return;
          var ws = Math.floor(t / w) * w, late = wm !== null && ws + w <= wm;
          rows.push([hm(t), wm === null ? '–' : hm(wm), hm(ws) + '–' + hm(ws + w), late ? '<span class="dbx-no">dropped (window already closed)</span>' : '<span class="dbx-ok">counted</span>']);
          if (!late) wins[ws] = (wins[ws] || 0) + 1;
          maxSeen = maxSeen === null ? t : Math.max(maxSeen, t);
          wm = maxSeen - d;
          Object.keys(wins).forEach(function (k) { if (+k + w <= wm && emitted.indexOf(+k) < 0) { emitted.push(+k); } });
        });
        $('.aw-tout', box).innerHTML = table(['Event time', 'Watermark when processed', 'Window', 'Result'], rows) +
          '<h3>Windows written in append mode</h3>' + (emitted.length ? table(['Window', 'Count'], emitted.sort(function (a, b) { return a - b; }).map(function (k) { return [hm(k) + '–' + hm(k + w), wins[k]]; })) : '<p>None yet: no window has closed.</p>') +
          '<p>Still open (kept in state): ' + (Object.keys(wins).filter(function (k) { return emitted.indexOf(+k) < 0; }).map(function (k) { return hm(+k) + '–' + hm(+k + w); }).join(', ') || 'none') + '.</p>' +
          '<p class="aw-count">Watermark = latest event time seen in earlier batches minus the delay. A window is final, written in append mode and removed from state when its end is at or before the watermark. Spark only guarantees to keep data within the delay; this tool shows the simple per-batch rule.</p>';
      };
      box.addEventListener('input', calc); box.addEventListener('submit', function (e) { e.preventDefault(); }); calc();
    });

  // 6. Delta optimization advisor
  tool('optimize', '<div class="aw-qs">' + radios('size', 'Table size', [['s', 'Under 10 GB'], ['m', '10 GB to 1 TB'], ['l', 'Over 1 TB']]) +
    radios('managed', 'Table type', [['m', 'Unity Catalog managed'], ['e', 'External']]) +
    radios('filter', 'Typical filters', [['hi', 'One or two high-cardinality columns (customer, card)'], ['date', 'Date ranges'], ['mix', 'Changing or several columns'], ['none', 'Mostly full scans']]) +
    radios('writes', 'Writes', [['append', 'Appends'], ['small', 'Many small streaming appends'], ['merge', 'Frequent MERGE or UPDATE'], ['delete', 'Row deletes (for example GDPR)']]) +
    radios('down', 'Downstream needs only changed rows?', [['no', 'No'], ['yes', 'Yes']]) + '</div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var sz = val(box, 'size'), mg = val(box, 'managed'), fl = val(box, 'filter'), wr = val(box, 'writes'), dn = val(box, 'down'), out = [];
        if (mg === 'm') out.push(['Predictive optimization', 'Lets Databricks run OPTIMIZE, VACUUM and statistics on managed tables when useful, instead of scheduled maintenance jobs.']);
        else out.push(['Scheduled OPTIMIZE and VACUUM, or convert to managed', 'External tables are not eligible for predictive optimization; ALTER TABLE ... SET MANAGED converts in place on supported runtimes.']);
        if (fl === 'mix' && mg === 'm') out.push(['CLUSTER BY AUTO', 'Predictive optimization picks and changes clustering keys from your query history.']);
        else if (fl === 'hi' || fl === 'mix') out.push(['Liquid clustering on the filter columns (up to four keys)', 'Improves data skipping; keys can change later without rewriting the table.']);
        else if (fl === 'date') out.push([sz === 'l' ? 'Liquid clustering on the date column (partitioning only if each partition stays well over 1 GB)' : 'Liquid clustering on the date column', 'Small partitions create small files; clustering gives skipping without that risk.']);
        else out.push(['No layout needed for full scans', 'Skipping cannot help queries that read everything; keep files compacted.']);
        if (sz === 's' && fl !== 'none') out.push(['Keep it simple', 'Tables under about 10 GB gain little from layout work; avoid partitioning.']);
        if (wr === 'small') out.push(['Compaction', mg === 'm' ? 'Predictive optimization compacts small files; consider a longer trigger interval.' : 'Enable auto compaction and optimized writes, and schedule OPTIMIZE.']);
        if (wr === 'merge' || wr === 'delete') out.push(['Deletion vectors', 'Updates and deletes mark rows instead of rewriting whole files; add clustering-column predicates to MERGE conditions for pruning.']);
        if (wr === 'delete') out.push(['Physical removal for erasure', 'After DELETE: REORG TABLE ... APPLY (PURGE), then VACUUM after the retention period.']);
        if (dn === 'yes') out.push(['Change data feed', 'Downstream jobs read only changed rows with table_changes or readChangeFeed.']);
        out.push(['Partitioning or ZORDER on new tables', sz === 'l' && fl === 'date' ? 'Only for very large tables with a low-cardinality date and partitions of at least 1 GB; not combinable with liquid clustering.' : 'Not recommended here; liquid clustering replaces both and cannot be combined with them.']);
        $('.aw-tout', box).innerHTML = '<ol class="aw-rank">' + out.map(function (o) { return '<li><strong>' + esc(o[0]) + '</strong><small>' + esc(o[1]) + '</small></li>'; }).join('') + '</ol>' +
          '<p class="aw-count">A study aid based on the documented recommendations. Measure with the query profile before and after any change; no setting guarantees a processing time.</p>';
      };
      box.addEventListener('change', calc); calc();
    });

  // 7. Job dependency simulator
  tool('job-dag', '<p>One task per line: <code>task: dependency, dependency | run_if</code>. Run if values: ALL_SUCCESS (default), AT_LEAST_ONE_SUCCESS, NONE_FAILED, ALL_DONE, AT_LEAST_ONE_FAILED, ALL_FAILED. Tick tasks to make them fail.</p>' +
    '<label class="py-vh" for="dag-in">Tasks</label><textarea id="dag-in" rows="7" spellcheck="false">bronze:\nsilver: bronze\ngold_daily: silver\ngold_segment: silver\nnotify_failure: gold_daily, gold_segment | AT_LEAST_ONE_FAILED\ncleanup: gold_daily, gold_segment | ALL_DONE</textarea>' +
    '<div class="dbx-files" data-fails></div><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var failing = {};
      var calc = function () {
        var T = {}, order = [], err = '';
        $('textarea', box).value.split('\n').forEach(function (l) {
          var m = l.match(/^\s*([\w.-]+)\s*:\s*([^|]*)(?:\|\s*(\w+))?\s*$/); if (!m) return;
          T[m[1]] = { deps: m[2].split(',').map(function (s) { return s.trim(); }).filter(Boolean), rule: (m[3] || 'ALL_SUCCESS').toUpperCase() };
        });
        Object.keys(T).forEach(function (k) { T[k].deps.forEach(function (d) { if (!T[d]) err = 'Task ' + k + ' depends on unknown task ' + d + '.'; }); });
        var level = {}, seen = {}, cyc = false;
        var lv = function (k, stack) { if (level[k] !== undefined) return level[k]; if (stack[k]) { cyc = true; return 0; } stack[k] = 1; var v = 0; T[k].deps.forEach(function (d) { if (T[d]) v = Math.max(v, lv(d, stack) + 1); }); delete stack[k]; level[k] = v; return v; };
        Object.keys(T).forEach(function (k) { lv(k, {}); });
        if (cyc) err = 'The graph has a cycle: jobs must be acyclic.';
        $('[data-fails]', box).innerHTML = Object.keys(T).map(function (k) { return '<label class="dbx-file"><input type="checkbox" data-fail="' + esc(k) + '"' + (failing[k] ? ' checked' : '') + '> ' + esc(k) + ' fails</label>'; }).join('');
        if (err) { $('.aw-tout', box).innerHTML = '<p class="dbx-no">' + esc(err) + '</p>'; return; }
        order = Object.keys(T).sort(function (a, b) { return level[a] - level[b]; });
        var st = {};
        order.forEach(function (k) {
          var d = T[k].deps.map(function (x) { return st[x]; }), ok = d.filter(function (s) { return s === 'ok'; }).length, bad = d.filter(function (s) { return s === 'fail' || s === 'upstream'; }).length;
          var run = !d.length || { ALL_SUCCESS: ok === d.length, AT_LEAST_ONE_SUCCESS: ok > 0, NONE_FAILED: bad === 0, ALL_DONE: true, AT_LEAST_ONE_FAILED: bad > 0, ALL_FAILED: bad === d.length }[T[k].rule];
          st[k] = run ? (failing[k] ? 'fail' : 'ok') : (bad ? 'upstream' : 'skip');
        });
        var label = { ok: '<span class="dbx-ok">Succeeded</span>', fail: '<span class="dbx-no">Failed</span>', upstream: '<span class="dbx-skip">Upstream failed (not run)</span>', skip: '<span class="dbx-skip">Excluded (condition not met)</span>' };
        var max = Math.max.apply(null, order.map(function (k) { return level[k]; }));
        var stages = '';
        for (var i = 0; i <= max; i++) stages += '<div class="dbx-stage"><h4>Can start together (stage ' + (i + 1) + ')</h4>' + order.filter(function (k) { return level[k] === i; }).map(function (k) { return esc(k) + ' ' + label[st[k]]; }).join(' · ') + '</div>';
        var rerun = order.filter(function (k) { return st[k] === 'fail' || st[k] === 'upstream'; });
        $('.aw-tout', box).innerHTML = stages + '<p><strong>Repair run would rerun:</strong> ' + (rerun.length ? rerun.map(esc).join(', ') : 'nothing; the run succeeded') + '. Tasks that succeeded are not rerun.</p>' +
          '<p class="aw-count">Simplified: a task whose dependency did not run is treated as failed upstream for ALL_SUCCESS and as a failure for the other rules; check the documented run-if behaviour for edge cases.</p>';
      };
      box.addEventListener('input', calc);
      box.addEventListener('change', function (e) { var c = e.target.getAttribute('data-fail'); if (c) { failing[c] = e.target.checked; calc(); } });
      calc();
    });

  // 8. Compute cost estimator (no built-in prices)
  tool('dbx-cost', '<p>Enter rates from the <a href="https://www.databricks.com/product/pricing" rel="noopener" target="_blank">official pricing pages</a> or your contract. No prices are built in, because they change by cloud, region, tier and agreement.</p>' +
    '<form class="aw-tform"><label>Compute<select name="kind"><option value="serverless">Serverless (jobs, notebooks, pipelines or SQL)</option><option value="classic">Classic job compute</option></select></label>' +
    '<label>DBUs per hour while running<input name="dbu" type="number" step="any" min="0" placeholder="from the pricing calculator"></label>' +
    '<label>Price per DBU (USD)<input name="rate" type="number" step="any" min="0" placeholder="enter price"></label>' +
    '<label>Hours per run<input name="hrs" type="number" step="any" min="0" value="0.5"></label><label>Runs per month<input name="runs" type="number" step="any" min="0" value="30"></label>' +
    '<label data-vm>Cloud VM cost per hour for the whole cluster (USD)<input name="vm" type="number" step="any" min="0" placeholder="from AWS pricing"></label></form><div class="aw-tout" aria-live="polite"></div>',
    function (box) {
      var calc = function () {
        var f = $('form', box), classic = f.kind.value === 'classic';
        $('[data-vm]', box).hidden = !classic;
        var hrs = (+f.hrs.value || 0) * (+f.runs.value || 0);
        if (f.dbu.value === '' || f.rate.value === '' || (classic && f.vm.value === '')) { $('.aw-tout', box).innerHTML = '<p>Enter DBUs per hour, the DBU price' + (classic ? ' and the VM cost' : '') + ' to see an estimate.</p>'; return; }
        var dbuCost = hrs * +f.dbu.value * +f.rate.value, vmCost = classic ? hrs * +f.vm.value : 0;
        $('.aw-tout', box).innerHTML = table(['Item', 'Monthly (USD)'], [['Databricks: ' + (hrs * +f.dbu.value).toFixed(1) + ' DBUs', dbuCost.toFixed(2)]]
          .concat(classic ? [['Cloud provider VMs: ' + hrs.toFixed(1) + ' cluster-hours', vmCost.toFixed(2)]] : []).concat([['<strong>Total</strong>', '<strong>' + (dbuCost + vmCost).toFixed(2) + '</strong>']])) +
          (classic ? '<p>Classic compute is billed twice: DBUs by Databricks and the instances by your cloud provider. Include start-up time and idle time before auto-termination in hours per run.</p>'
            : '<p>Serverless DBU rates include the compute infrastructure, so do not add EC2 costs as well: that would count the infrastructure twice. Storage and data transfer are billed separately.</p>') +
          '<p class="aw-count">An estimate from your inputs, not a quote. Discounts, committed-use contracts, storage, networking and idle time change the real bill; compare with system.billing.usage after a trial run.</p>';
      };
      box.addEventListener('input', calc); box.addEventListener('change', calc); box.addEventListener('submit', function (e) { e.preventDefault(); }); calc();
    });
})();
