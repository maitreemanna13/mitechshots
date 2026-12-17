// Browser smoke tests for the built site: node tools/qa/smoke.mjs [base-url]   (default http://127.0.0.1:8766/)
// Serve the site first, e.g. python -m http.server 8766. Exit code 1 when a check fails.
// Checks: search (aliases, ranking, filters, keyboard), quiz (explanation actions, lesson round trip keeps the question),
// fixed links, the Python practice way back, theme switch, and console errors on every page it opens.
import { launch, sleep } from './cdp.mjs';

const base = process.argv[2] || 'http://127.0.0.1:8766/';
const page = await launch();
const errors = [];
page.on(m => {
  if (m.method === 'Runtime.exceptionThrown') errors.push(['exception', m.params.exceptionDetails.exception?.description?.split('\n')[0] || m.params.exceptionDetails.text]);
  if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error' && !/goatcounter|gc\.zgo|clerk|fonts\.g|mitechshots-feedback/.test((m.params.entry.url || '') + ' ' + (m.params.entry.text || ''))) errors.push(['console', (m.params.entry.text || '') + ' ' + (m.params.entry.url || '')]);
});
let failed = 0;
const ok = (name, cond, detail = '') => { console.log((cond ? 'PASS ' : 'FAIL ') + name + (detail ? '  (' + detail + ')' : '')); if (!cond) failed++; };
const ev = x => page.eval(x);

async function type(sel, text) {
  await ev(`(function(){ var i = document.querySelector(${JSON.stringify(sel)}); i.focus(); i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event('input', {bubbles:true})); })()`);
  await sleep(1800);
}
const results = () => ev(`[...document.querySelectorAll('#py-found [role=option] a')].map(a => a.textContent.trim().slice(0, 90))`);
const key = (k, sel = '#py-find') => ev(`document.querySelector(${JSON.stringify(sel)}).dispatchEvent(new KeyboardEvent('keydown', {key: ${JSON.stringify(k)}, bubbles: true}))`);

// ---------------------------------------------------------------- search
await page.goto(base + 'spark/performance/skew-aqe/', 2500);
await ev(`document.dispatchEvent(new KeyboardEvent('keydown', {key: '/', bubbles: true}))`);
ok('search: "/" focuses the search box', await ev(`document.activeElement && document.activeElement.id === 'py-find'`));
await type('#py-find', 'uc');
let r = await results();
ok('search: "uc" finds Unity Catalog', r.slice(0, 5).some(t => /unity catalog/i.test(t)), r[0]);
await type('#py-find', 'scd type 2');
r = await results();
ok('search: "scd type 2" finds SCD2 lessons', r.slice(0, 6).some(t => /scd ?(type )?2|slowly changing/i.test(t)), r.slice(0, 3).join(' | '));
await type('#py-find', 'aqe');
r = await results();
ok('search: "aqe" ranks Adaptive Query Execution near the top', r.slice(0, 5).some(t => /adaptive query execution|\baqe\b/i.test(t)), r[0]);
await type('#py-find', 'out of memory');
r = await results();
ok('search: "out of memory" also finds OOM pages', r.length > 0, r[0]);
await type('#py-find', 'adaptive query execution');
r = await results();
ok('search: exact title first', /adaptive query execution/i.test(r[0] || ''), r[0]);
ok('search: matches are highlighted', await ev(`!!document.querySelector('#py-found mark')`));
await ev(`(function(){ var s = document.querySelector('[data-f=Type]'); s.value = 'Interview'; s.dispatchEvent(new Event('change', {bubbles:true})); })()`);
await sleep(800);
const kinds = await ev(`[...document.querySelectorAll('#py-found small')].map(s => s.textContent)`);
ok('search: Type filter keeps interview results only', kinds.length > 0 && kinds.every(k => /Interview$/.test(k)), kinds[0]);
await ev(`(function(){ var s = document.querySelector('[data-f=Type]'); s.value = ''; s.dispatchEvent(new Event('change', {bubbles:true})); })()`);
await sleep(600);
await key('ArrowDown');
ok('search: arrow key selects a result', await ev(`!!document.querySelector('#py-found [aria-selected=true]')`));
await key('Escape');
ok('search: Escape closes the results', await ev(`document.querySelector('.py-fpanel').hidden`));

// ---------------------------------------------------------------- fixed links
await page.goto(base + 'spark/in-depth/dataframe-basics/', 1500);
const href = await ev(`(function(){ var a = [...document.querySelectorAll('a')].find(a => /Partition Optimi/i.test(a.textContent)); return a ? a.href : ''; })()`);
ok('links: Partition Optimization goes to the tuning lesson', /\/spark\/in-depth\/tuning-partitions\/#partition-optimization$/.test(href), href);

// ---------------------------------------------------------------- quiz: actions under the explanation, lesson round trip
await page.goto(base + 'quizzes/databricks/', 3000);
await ev(`(function(){ var f = document.querySelector('form.qc-setup'); var m = f.querySelector('input[name=mode][value=practice]'); if (m) m.checked = true;
  f.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true})); })()`);
await sleep(1500);
await ev(`(function(){ var o = document.querySelector('input[name=qc-o]'); o.checked = true; o.dispatchEvent(new Event('change', {bubbles:true})); })()`);
await ev(`document.querySelector('[data-act=check]').click()`);
await sleep(600);
const acts = await ev(`[...document.querySelectorAll('.qc-fb .qc-act')].map(a => a.firstChild.textContent.trim())`);
ok('quiz: explanation offers the lesson, similar questions and a bookmark',
   acts.includes('Practice similar questions') && acts.some(a => /^Bookmark/.test(a)) && acts.includes('Read detailed explanation'), acts.join(' | '));
const qid = await ev(`document.querySelector('.qc-q').getAttribute('data-id')`);
const lesson = await ev(`(function(){ var a = document.querySelector('.qc-fb a.qc-act[data-keep]'); return a ? a.getAttribute('href') : ''; })()`);
await ev(`document.querySelector('.qc-fb a.qc-act[data-keep]').click()`);
await sleep(2500);
ok('quiz: "Read detailed explanation" opens the lesson', (await ev('location.pathname + location.hash')).indexOf(lesson.split('#')[0]) > -1, lesson);
await page.send('Page.navigate', { url: base + 'quizzes/databricks/' });
await sleep(3500);
ok('quiz: coming back opens the same question', (await ev(`(document.querySelector('.qc-q') || {}).getAttribute ? document.querySelector('.qc-q').getAttribute('data-id') : ''`)) === qid, qid);
await page.goto(base + 'quizzes/databricks/#similar-' + encodeURIComponent(qid), 3000);
ok('quiz: "Practice similar questions" starts a short practice quiz', /Similar to/.test(await ev(`(document.querySelector('.qc-bar') || {}).textContent || ''`)));

// ---------------------------------------------------------------- Python practice way back, theme
await page.goto(base + 'Python%20Reference.html', 1500);
await page.goto(base + 'practice/python/', 1500);
ok('python practice: back link to the guide', /Back to the Python guide/.test(await ev(`(document.getElementById('pf-back') || {}).textContent || ''`)));
const t0 = await ev(`document.documentElement.getAttribute('data-theme')`);
await ev(`(document.querySelector('.hd-theme') || document.body).click()`);
await sleep(400);
ok('theme: the switch changes light/dark', t0 !== await ev(`document.documentElement.getAttribute('data-theme')`));
await ev(`(document.querySelector('.hd-theme') || document.body).click()`);

ok('no JavaScript errors on the pages opened', errors.length === 0, errors.slice(0, 3).map(e => e.join(': ')).join(' | '));
page.close();
process.exit(failed ? 1 : 0);
