// Step 2 of the browser check: runs the jobs in the real worker (assets/pyref-worker.mjs) under Node and stores the result
// in tools/pyref/browser.json: which examples give the recorded output in Pyodide. Only those get a Run button.
//   python tools/pyref/browser_jobs.py jobs.json && node tools/pyref/browser_check.mjs jobs.json <folder for downloaded packages>
import { Worker } from 'node:worker_threads';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { join, dirname } from 'node:path';
import { tmpdir } from 'node:os';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..', '..');
const jobs = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const LIMIT = 10000;
// Node needs a folder path where the browser uses a URL; nothing else differs from the published worker.
const dist = join(root, 'assets', 'vendor', 'pyodide');
const copy = join(mkdtempSync(join(tmpdir(), 'pyref-')), 'worker.mjs');
writeFileSync(copy, readFileSync(join(root, 'assets', 'pyref-worker.mjs'), 'utf8')
  .replace("'./vendor/pyodide/pyodide.mjs'", JSON.stringify(pathToFileURL(join(dist, 'pyodide.mjs')).href))
  .replace("new URL('./vendor/pyodide/', import.meta.url).href", JSON.stringify(dist) + ', packageCacheDir: ' + JSON.stringify(process.argv[3])));
const shim = `import { parentPort } from 'node:worker_threads';
globalThis.self = globalThis; globalThis.postMessage = (m) => parentPort.postMessage(m);
parentPort.on('message', (data) => globalThis.onmessage({ data }));
await import(${JSON.stringify(pathToFileURL(copy).href)});`;
let w = null, started;
function start() {
  w = new Worker(new URL('data:text/javascript,' + encodeURIComponent(shim)), { stdout: true, stderr: true });
  started = new Promise((res) => w.on('message', function f(m) { if ('ready' in m) { w.off('message', f); res(m); } }));
  return started;
}
function call(msg) {
  return new Promise((res) => {
    let timer, t0;
    const f = (m) => {
      if (m.id !== msg.id) return;
      if (m.phase === 'run') { t0 = Date.now(); timer = setTimeout(() => { w.terminate(); w = null; res({ error: 'time limit' }); }, LIMIT); return; }
      if (m.phase) return;
      clearTimeout(timer); w.off('message', f); res({ ...m, ms: Date.now() - t0 });
    };
    w.on('message', f); w.postMessage(msg);
  });
}
const ok = {}, bad = [], differs = {};
let id = 0;
for (const j of jobs) {
  if (w && j.name.includes('#')) { w.terminate(); w = null; }            // like a first click: no package is loaded yet
  if (!w) { const s = await start(); if (!s.ready) throw new Error(s.error); }
  const r = await call({ id: ++id, kind: j.kind, code: j.code, names: j.names, setup: j.setup, tests: j.tests, expected: j.expected, packages: j.packages });
  let good, why = r.error;
  if (r.error && w) { w.terminate(); w = null; }       // the page also starts a new engine after a crash
  if (!r.error) {
    if (j.kind === 'script') {
      const got = r.result.stdout.split('\n').map((l) => l.trimEnd()).join('\n').replace(/^\n+|\n+$/g, '');
      good = got === (j.want || '').replace(/^\n+|\n+$/g, '') && (j.error ? r.result.error === j.error : !r.result.error);
      why = r.result.error || 'other output: ' + JSON.stringify(got.slice(0, 300));
    } else {
      const pass = !r.result.error && r.result.tests.every((t) => t.ok);
      good = pass === (j.want === 'pass');
      why = r.result.error || JSON.stringify(r.result.tests.map((t, i) => [t.ok, j.tests[i], t.repr || t.message]).filter((t) => !t[0]).slice(0, 2));
    }
  }
  // an example that runs, but prints sizes or timings that depend on the platform, is runnable too (2)
  if (!good && j.kind === 'script' && j.name.includes('#') && !r.error && !r.result.error) { differs[j.key] = 1; good = true; console.log('OTHER', j.name, why.slice(0, 160)); }
  if (good) ok[j.key] = Math.max(ok[j.key] || 0, r.ms); else { bad.push([j.name, why]); ok[j.key] = -1e9; }
}
if (w) w.terminate();
const res = {};
for (const k of Object.keys(ok).sort()) if (ok[k] >= 0) res[k] = differs[k] ? 2 : 1;
writeFileSync(join(here, 'browser.json'), JSON.stringify(res, null, 0).replace(/,/g, ',\n') + '\n');
for (const [n, why] of bad) console.log('NO', n, '|', String(why).replace(/\s+/g, ' ').slice(-260));
console.log(jobs.length, 'jobs,', bad.length, 'do not run in the browser; slowest', Object.entries(ok).sort((a, b) => b[1] - a[1]).slice(0, 5).join(' '));
