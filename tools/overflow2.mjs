// Usage: node measure.mjs <url> <css selector>  — prints widths of the element and its ancestors.
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const [url] = process.argv.slice(2);
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), 'edge-'));
const edge = spawn(EDGE, ['--headless=new', '--disable-gpu', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const kill = setTimeout(() => { edge.kill(); process.exit(2); }, 90000);
let target;
for (let i = 0; i < 50 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch { await sleep(200); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let id = 0; const pend = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url }); await sleep(7000);
await send('Runtime.evaluate', { expression: process.argv[3] || '0' }); await sleep(1500);
const expr = `(() => {
  const W = document.documentElement.clientWidth, out = [];
  for (const e of document.querySelectorAll('doc-page *')) {
    const r = e.getBoundingClientRect();
    if (r.right > W + 1 && r.width > 0) out.push(e.tagName + ' right=' + Math.round(r.right) + ' w=' + Math.round(r.width) + ' ' + (e.textContent || '').trim().slice(0, 50));
  }
  return 'viewport ' + W + ' scrollWidth ' + document.documentElement.scrollWidth + ' | ' + out.slice(0, 10).join(' || ');
})()`;
const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true });
console.log(r.result.exceptionDetails ? JSON.stringify(r.result.exceptionDetails).slice(0, 400) : r.result.result.value);
clearTimeout(kill); ws.close(); edge.kill(); process.exit(0);
