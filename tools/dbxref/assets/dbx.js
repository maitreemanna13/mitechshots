/* Databricks guides: notebook download for practice exercises, and the cost estimator (Databricks Advanced). */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // ---------------------------------------------------------------- practice: download as a Databricks notebook (source format)
  // The file imports into a workspace (Workspace > Import) as a notebook: sample data cell(s), then the learner's code.
  var SEP = '\n\n# COMMAND ----------\n\n';
  function magic(kind, text) { return '# MAGIC ' + kind + '\n' + text.split('\n').map(function (l) { return l ? '# MAGIC ' + l : '# MAGIC'; }).join('\n'); }
  function notebook(d, code) {
    var cells = [magic('%md', '# ' + d.title + '\n\n' + d.ask)];
    if (d.setup) cells.push(magic('%sql', '-- Sample data for this exercise\n' + d.setup));
    if (d.pysetup) cells.push('# Setup\n' + d.pysetup);
    cells.push(d.lang === 'sql' ? magic('%sql', code) : code);
    return '# Databricks notebook source\n' + cells.join(SEP) + '\n';
  }
  $$('.dx-nb').forEach(function (b) {
    var q = b.closest('.sp-q'), data = $('.dx-nbdata', q), ta = $('textarea', q);
    if (!data || !ta) return;
    var d = JSON.parse(data.textContent);
    b.addEventListener('click', function () {
      var a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([notebook(d, ta.value)], { type: 'text/x-python' }));
      a.download = d.name + '.py';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    });
  });

  // ---------------------------------------------------------------- cost estimator
  var est = $('.dx-est');
  if (!est) return;
  var f = $('form', est), out = $('output', est), KEY = 'mt_dbx_cost';
  var num = function (n) { var v = parseFloat((f.elements[n] || {}).value); return isFinite(v) && v >= 0 ? v : 0; };
  function money(v, cur) {
    try { return new Intl.NumberFormat(undefined, { style: 'currency', currency: cur, maximumFractionDigits: v < 10 ? 2 : 0 }).format(v); }
    catch (e) { return cur + ' ' + v.toFixed(2); }
  }
  function calc() {
    var type = f.elements.compute.value, bundled = type === 'serverless' || type === 'sqlserverless';
    var workers = bundled ? 0 : num('workers'), hours = num('runtime') / 60, runs = num('runs'), days = num('days'), tb = num('tb');
    var infraHr = bundled ? 0 : num('driver') + workers * num('worker');          // cloud VM cost per hour (you pay the cloud provider)
    var dbuHr = num('dbu') * num('dbuhr');                                        // Databricks usage per hour (DBUs x rate)
    var run = (infraHr + dbuHr) * hours, day = run * runs, month = day * days, cur = f.elements.currency.value;
    $$('[data-classic]', est).forEach(function (el) { el.hidden = bundled; });
    var rows = [
      ['Infrastructure (cloud VMs) per run', bundled ? 'Included in the DBU rate' : money(infraHr * hours, cur)],
      ['Databricks usage (DBUs) per run', money(dbuHr * hours, cur)],
      ['Cost per run', money(run, cur)],
      ['Daily cost (' + runs + ' runs)', money(day, cur)],
      ['Monthly cost (' + days + ' days)', money(month, cur)],
      ['Cost per TB processed', tb > 0 ? money(run / tb, cur) : 'Enter TB per run']
    ];
    out.innerHTML = '<div class="py-tbl"><table><thead><tr><th>Result</th><th>Estimate</th></tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><th scope="row">' + r[0] + '</th><td>' + r[1] + '</td></tr>'; }).join('') + '</tbody></table></div>';
    var keep = {}; $$('input, select', f).forEach(function (el) { keep[el.name] = el.value; });
    try { localStorage.setItem(KEY, JSON.stringify(keep)); } catch (e) { /* private mode */ }
  }
  try { var s = JSON.parse(localStorage.getItem(KEY)) || {}; Object.keys(s).forEach(function (k) { if (f.elements[k]) f.elements[k].value = s[k]; }); } catch (e) { /* none saved */ }
  est.hidden = false;
  f.addEventListener('input', calc); f.addEventListener('submit', function (ev) { ev.preventDefault(); });
  var reset = $('.dx-reset', est);
  if (reset) reset.addEventListener('click', function () { f.reset(); calc(); });
  calc();
})();
