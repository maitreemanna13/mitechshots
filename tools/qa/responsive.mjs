// Layout check of representative page templates at 8 widths, light and dark:
//   node tools/qa/responsive.mjs [base-url] [--shots <folder>] [--axe <path to axe.min.js>]
// For each page × width × theme: horizontal overflow (and the widest element causing it), failed same-site requests,
// JavaScript errors, the header staying at the top after scrolling, and (with --axe) WCAG 2 A/AA violations.
import { launch, sleep } from './cdp.mjs';
import { writeFileSync, readFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
const base = args.find(a => /^https?:/.test(a)) || 'http://127.0.0.1:8766/';
const shots = args.includes('--shots') ? args[args.indexOf('--shots') + 1] : '';
const axe = args.includes('--axe') ? readFileSync(args[args.indexOf('--axe') + 1], 'utf8') : '';
export const PAGES = [
  ['home', ''], ['track', 'data-engineering.html'], ['guide', 'Python%20Reference.html'], ['python lesson', 'python/pandas/'],
  ['spark lesson', 'spark/performance/skew-aqe/'], ['legacy chapter', 'spark/in-depth/sizing-cores/'], ['databricks lesson', 'databricks/lakeflow/'],
  ['question bank', 'python/practice/fundamentals/'], ['practice home', 'practice/python/'], ['exercise', 'practice/python/exercises/'],
  ['quiz centre', 'quizzes/databricks/'], ['exam page', 'certifications/aws-solutions-architect-associate/'], ['aws service', 'certifications/aws-architect/services/s3/'],
  ['dbx course', 'certifications/databricks-data-engineer-professional/'], ['dbx tools', 'certifications/databricks-data-engineer/tools/'],
  ['dbx lab', 'certifications/databricks-data-engineer-professional/labs/watermark-lab/'], ['dbx plan', 'certifications/databricks-data-engineer-associate/study-plan/'],
  ['roadmap', 'roadmaps/databricks-data-engineer/'], ['system design hub', 'System%20Design%20Reference.html'], ['system design track', 'system-design/high-level-design/'], ['faang hub', 'faang-interview-preparation/'], ['faang coding', 'faang-interview-preparation/coding/'], ['faang readiness', 'faang-interview-preparation/revision/'],
  ['interview hub', 'interview-prep.html'], ['my learning', 'my-learning.html'], ['404', '404.html'],
];
const WIDTHS = [320, 375, 390, 768, 1024, 1366, 1440, 1920];
const IGNORE = /goatcounter|gc\.zgo|clerk|fonts\.g|mitechshots-feedback|workers\.dev/;

const page = await launch();
let errs = [], failedReq = [], urls = {};
page.on(m => {
  if (m.method === 'Runtime.exceptionThrown') errs.push(m.params.exceptionDetails.exception?.description?.split('\n')[0] || m.params.exceptionDetails.text);
  if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error' && !IGNORE.test((m.params.entry.url || '') + m.params.entry.text)) errs.push(m.params.entry.text);
  if (m.method === 'Network.requestWillBeSent') urls[m.params.requestId] = m.params.request.url;
  if (m.method === 'Network.loadingFailed' && !m.params.canceled && !IGNORE.test(urls[m.params.requestId] || '')) failedReq.push(m.params.errorText + ' ' + (urls[m.params.requestId] || m.params.requestId));
  if (m.method === 'Network.responseReceived' && m.params.response.status >= 400 && !IGNORE.test(m.params.response.url)) failedReq.push(m.params.response.status + ' ' + m.params.response.url);
});
const rows = [];
if (shots) mkdirSync(shots, { recursive: true });
for (const theme of ['light', 'dark']) {
  for (const [name, path] of PAGES) {
    for (const w of WIDTHS) {
      errs = []; failedReq = [];
      await page.size(w, w < 700 ? 760 : 900);
      await page.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: theme }] });
      await page.goto(base + path, 1200);
      const res = await page.eval(`(function () {
        var W = document.documentElement.clientWidth, over = document.documentElement.scrollWidth - W, worst = null, wv = 0;
        if (over > 1) document.querySelectorAll('body *').forEach(function (e) {
          var r = e.getBoundingClientRect(); if (!r.width) return;
          var s = getComputedStyle(e); if (s.position === 'fixed' || e.closest('[hidden], .py-fpanel, details:not([open])')) return;
          var x = r.right - W; if (x > wv && !e.closest('pre, .py-tbl, table, [tabindex="0"]')) { wv = x; worst = e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '') ; }
        });
        window.scrollTo(0, 1600);
        var h = document.querySelector('header, .hd, #site-nav'), top = h ? Math.round(h.getBoundingClientRect().top) : null;
        window.scrollTo(0, 0);
        return { over: Math.max(0, over), worst: worst, theme: document.documentElement.getAttribute('data-theme'), headerTop: top, h1: !!document.querySelector('h1') };
      })()`);
      let violations = '';
      if (axe && (w === 375 || w === 1366)) {
        await page.eval(axe);
        const v = await page.eval(`axe.run(document, { runOnly: ['wcag2a', 'wcag2aa'] }).then(r => r.violations.map(v => v.id + ':' + v.nodes.length).join(' '))`);
        violations = v || '';
      }
      if (shots && (w === 375 || w === 1366)) writeFileSync(join(shots, `${name.replace(/\W+/g, '-')}-${w}-${theme}.png`), await page.shot());
      rows.push({ name, path, w, want: theme, ...res, errors: [...new Set(errs)].slice(0, 3), failed: [...new Set(failedReq)].slice(0, 3), axe: violations });
    }
  }
}
page.close();
const bad = rows.filter(r => r.over > 1 || r.errors.length || r.failed.length || r.theme !== r.want || (r.axe && r.axe.length));
console.log(`checked ${rows.length} page loads (${PAGES.length} templates × ${WIDTHS.length} widths × 2 themes)`);
console.log(`horizontal overflow: ${rows.filter(r => r.over > 1).length}; JS errors: ${rows.filter(r => r.errors.length).length}; failed requests: ${rows.filter(r => r.failed.length).length}; theme mismatch: ${rows.filter(r => r.theme !== r.want).length}`);
if (axe) console.log(`axe WCAG 2 A/AA: ${rows.filter(r => r.axe).length} of ${rows.filter(r => r.w === 375 || r.w === 1366).length} audited loads have violations`);
for (const r of bad) console.log(`  ${r.name} ${r.w}px ${r.want}: ${r.over > 1 ? 'overflow ' + r.over + 'px (' + r.worst + ') ' : ''}${r.errors.join(' | ')} ${r.failed.join(' | ')} ${r.axe ? 'axe: ' + r.axe : ''}`);
writeFileSync(args.includes('--json') ? args[args.indexOf('--json') + 1] : 'responsive-report.json', JSON.stringify(rows, null, 1));
process.exit(rows.some(r => r.over > 1 || r.errors.length) ? 1 : 0);
