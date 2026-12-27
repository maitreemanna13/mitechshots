/* GenAI Engineering masterclass hub. Chapter and stage ticks use the site's progress store (assets/progress.js, window.MT_P) as completed
   topics, so they appear in My learning. The plan's role, time frame and "I already know this" choices are a planning convenience kept in
   one small localStorage key. Percentages are only ever ticked chapters divided by chapters. */
(function () {
  'use strict';
  var P = window.MT_P;
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var topics = function () { return P ? ((P.data() || {}).topics || {}) : {}; };
  var KEY = 'mt_genai_plan_v1';
  var state = { role: '', days: 90, skip: {} };
  try { var saved = JSON.parse(localStorage.getItem(KEY)); if (saved) state = saved; } catch (e) { /* storage unavailable: works for this visit */ }
  if (!state.skip) state.skip = {};
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* ignore */ } }

  // ---- ticks
  function counts() {
    var t = topics();
    $$('.ge-count[data-mod]').forEach(function (c) {
      var boxes = $$('.ge-chs[data-mod="' + c.getAttribute('data-mod') + '"] input[data-topic]');
      var n = boxes.filter(function (b) { return t[b.getAttribute('data-topic')]; }).length;
      c.textContent = n + ' of ' + boxes.length + ' done in this browser';
    });
  }
  if (P) {
    var t0 = topics();
    $$('.ge-tick input[data-topic]').forEach(function (b) {
      var id = b.getAttribute('data-topic');
      b.checked = !!t0[id];
      b.closest('.ge-tick').hidden = false;
      b.addEventListener('change', function () {
        P.setTopic(id, b.checked, { t: b.getAttribute('data-title'), u: b.getAttribute('data-url') });
        counts(); plan();
      });
    });
    counts();
  }

  // ---- skip toggles and the planner (roadmap page)
  $$('.ge-skip input[data-skip]').forEach(function (b) {
    var k = b.getAttribute('data-skip');
    b.checked = !!state.skip[k];
    b.closest('.ge-skip').hidden = false;
    b.addEventListener('change', function () { if (b.checked) state.skip[k] = 1; else delete state.skip[k]; save(); plan(); });
  });

  var box = document.querySelector('.ge-planner');
  var data = box ? JSON.parse(box.getAttribute('data-plan')) : null;
  var roleSel = document.getElementById('ge-role');
  function plan() {
    if (!box) return;
    var role = data.roles[roleSel.value];
    var t = topics(), rows = [], known = [], done = [], total = 0;
    data.stages.forEach(function (s) {
      var h = role.hours[s.key] || 0;
      if (!h) return;
      if (t['ge-stage-' + s.key]) { done.push(s.title); return; }
      if (state.skip[s.key]) { known.push(s.title); return; }
      rows.push({ s: s, h: h }); total += h;
    });
    $$('.ge-days button').forEach(function (b) { b.setAttribute('aria-pressed', String(+b.getAttribute('data-days') === state.days)); });
    var out = box.querySelector('.ge-plan');
    if (!rows.length) { out.innerHTML = '<p>Every stage on this path is completed or marked as known. Revise with the interview questions in each module.</p>'; return; }
    var weeks = state.days / 7, perWeek = total / weeks, cum = 0;
    var html = '<p><strong>' + esc(role.name) + ', ' + state.days + ' days:</strong> about ' + total + ' hours over ' + Math.round(weeks) +
      ' weeks, so roughly ' + Math.ceil(perWeek) + ' hours a week.</p>';
    if (perWeek > 20) html += '<p class="ge-warn">That is more than 20 hours a week. Choose a longer time frame, or mark stages you already know.</p>';
    html += '<div class="table-wrap"><table class="ge-tbl"><thead><tr><th>Weeks</th><th>Stage</th><th>Hours</th></tr></thead><tbody>';
    rows.forEach(function (r) {
      var a = Math.floor(cum / perWeek) + 1, b = Math.max(a, Math.ceil((cum + r.h) / perWeek - 1e-9));
      cum += r.h;
      html += '<tr><td>' + (a === b ? a : a + '–' + b) + '</td><td><a href="genai-engineering/roadmap/#stage-' + r.s.key + '">' + esc(r.s.title) +
        '</a></td><td>' + r.h + '</td></tr>';
    });
    html += '</tbody></table></div><p class="ge-meta">Focus: ' + esc(role.focus) + '</p>';
    if (done.length) html += '<p class="ge-meta">Completed, not in the plan: ' + done.map(esc).join(', ') + '.</p>';
    if (known.length) html += '<p class="ge-meta">Marked as known, not in the plan: ' + known.map(esc).join(', ') + '.</p>';
    out.innerHTML = html;
  }
  if (box) {
    if (state.role && data.roles[state.role]) roleSel.value = state.role;
    if ([30, 60, 90, 180].indexOf(state.days) < 0) state.days = 90;
    roleSel.addEventListener('change', function () { state.role = roleSel.value; save(); plan(); });
    $$('.ge-days button').forEach(function (b) {
      b.addEventListener('click', function () { state.days = +b.getAttribute('data-days'); save(); plan(); });
    });
    box.hidden = false;
    plan();
  }

  // ---- progress page
  var prog = document.querySelector('.ge-prog');
  if (prog) {
    if (!P) return;
    var mods = JSON.parse(prog.getAttribute('data-mods')), stages = JSON.parse(prog.getAttribute('data-stages')), t = topics();
    var html = '<ul class="ge-bars">', all = 0, ticked = 0;
    Object.keys(mods).forEach(function (k) {
      var m = mods[k], n = 0;
      for (var i = 1; i <= m.n; i++) if (t['ge-' + k + '-' + i]) n++;
      all += m.n; ticked += n;
      var pct = Math.round(100 * n / m.n);
      html += '<li><div class="ge-bar-h"><a href="' + esc(m.url) + '">' + esc(m.name) + '</a><span>' + n + ' of ' + m.n + ' chapters · ' + pct + '%</span></div>' +
        '<div class="ge-bar" role="img" aria-label="' + pct + '% of ' + esc(m.name) + ' done"><i style="width:' + pct + '%"></i></div></li>';
    });
    html += '</ul><p><strong>' + ticked + ' of ' + all + '</strong> chapters done across all modules.</p>';
    var sd = stages.filter(function (s) { return t['ge-stage-' + s.key]; });
    html += '<h3>Roadmap stages completed</h3>' + (sd.length
      ? '<ul>' + sd.map(function (s) { return '<li><a href="genai-engineering/roadmap/#stage-' + s.key + '">' + esc(s.title) + '</a></li>'; }).join('') + '</ul>'
      : '<p>None yet. Tick a stage as completed on the <a href="genai-engineering/roadmap/">roadmap</a>.</p>');
    prog.innerHTML = html;
  }
})();
