/* FAANG preparation hub. Ticks use the site's progress store (assets/progress.js, window.MT_P), so they appear in My learning:
   problem and case-study ticks are completed questions (MT_P.setDone), checklist lines are completed topics (MT_P.setTopic).
   The readiness self-assessment keeps its ratings in one small localStorage key; it is a planning aid, not progress tracking. */
(function () {
  'use strict';
  var P = window.MT_P;
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var page = location.pathname.replace(/^\//, '');

  function sectionUrl(el) {
    var s = el.closest('[id]');
    return page + (s && s.id ? '#' + s.id : '');
  }

  function counts() {
    $$('.fg-count[data-set]').forEach(function (c) {
      var boxes = $$('.fg-tbl[data-set="' + c.getAttribute('data-set') + '"] .fg-done');
      if (!boxes.length) return;
      var n = boxes.filter(function (b) { return b.checked; }).length;
      c.textContent = n + ' of ' + boxes.length + ' marked done in this browser';
      c.hidden = false;
    });
  }

  if (P) {
    $$('.fg-done').forEach(function (b) {
      var url = b.getAttribute('data-url');
      b.checked = P.isDone(url);
      b.hidden = false;
      var lab = b.closest('.fg-sddone'); if (lab) lab.hidden = false;
      b.addEventListener('change', function () { P.setDone(url, b.checked, b.getAttribute('data-title')); counts(); });
    });
    counts();
    var topics = (P.data() || {}).topics || {};
    $$('.fg-check input[data-topic]').forEach(function (b) {
      var id = b.getAttribute('data-topic');
      b.checked = !!topics[id];
      b.hidden = false;
      b.addEventListener('change', function () {
        P.setTopic(id, b.checked, { t: b.getAttribute('data-title'), u: b.getAttribute('data-url') || sectionUrl(b) });
      });
    });
  }

  // ---- readiness self-assessment
  var box = document.querySelector('.fg-assess');
  if (!box) return;
  var KEY = 'mt_faang_assess_v1';
  var weights = JSON.parse(box.getAttribute('data-weights'));
  var dims = JSON.parse(box.getAttribute('data-dims'));
  var role = document.getElementById('fg-role');
  var out = document.querySelector('.fg-summary');
  var state = { role: '', r: {} };
  try { state = JSON.parse(localStorage.getItem(KEY)) || state; } catch (e) { /* storage unavailable: still works for this visit */ }
  if (!state.r) state.r = {};
  if (state.role && weights[state.role]) role.value = state.role;

  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* ignore */ } }
  function name(k) { var f = box.querySelector('.fg-dim[data-dim="' + k + '"] legend'); return f ? f.textContent : k; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function render() {
    var w = weights[role.value] || '';
    var focus = [], next = [], rated = 0;
    dims.forEach(function (k, i) {
      var f = box.querySelector('.fg-dim[data-dim="' + k + '"]');
      f.classList.toggle('is-high', w[i] === 'H');
      var v = state.r[k];
      if (v) rated++;
      if (v && v <= 2 && w[i] === 'H') focus.push(name(k));
      else if (v && v <= 2) next.push(name(k));
    });
    if (!rated) { out.innerHTML = ''; return; }
    var html = '<h3>Your plan for ' + esc(role.value) + '</h3><p>' + rated + ' of ' + dims.length + ' dimensions rated.</p>';
    if (focus.length) html += '<p><strong>Work on first</strong> (high weight for this role, rated 1 or 2): ' + focus.map(esc).join(', ') + '.</p>';
    if (next.length) html += '<p><strong>Then</strong> (rated 1 or 2): ' + next.map(esc).join(', ') + '.</p>';
    if (!focus.length && !next.length) html += '<p>No dimension is rated below 3. Keep practising with timed mock interviews.</p>';
    html += '<p class="fg-small">An educational self-evaluation to plan preparation; it does not predict interview outcomes.</p>';
    out.innerHTML = html;
  }

  dims.forEach(function (k) {
    $$('input[name="fg-' + k + '"]', box).forEach(function (r) {
      if (String(state.r[k]) === r.value) r.checked = true;
      r.addEventListener('change', function () { state.r[k] = +r.value; save(); render(); });
    });
  });
  role.addEventListener('change', function () { state.role = role.value; save(); render(); });
  render();
})();
