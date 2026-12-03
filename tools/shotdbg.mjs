// Usage: node shotsec.mjs <url> <width> <height> <prefix> "<text1>|<offset>" ...   scrolls to the element containing text, plus offset
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const [url, w, h, prefix, ...targets] = process.argv.slice(2);
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), 'edge-'));
const edge = spawn(EDGE, ['--headless=new', '--disable-gpu', '--hide-scrollbars', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const kill = setTimeout(() => { edge.kill(); process.exit(2); }, 90000);
let target;
for (let i = 0; i < 50 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch { await sleep(200); } }
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let id = 0; const pend = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: 1, mobile: +w < 600 });
await send('Page.navigate', { url }); await sleep(7000);
await send('Runtime.evaluate', { expression: `document.querySelector('.mt-wall')?.remove(); document.documentElement.style.overflow=''` });
let n = 0;
const dbg = await send("Runtime.evaluate", {returnByValue: true, expression: `(() => { const im = document.querySelector("img[src*=architecture]"); if (!im) return "no img"; let out = [], e = im; for (let i = 0; i < 8 && e; i++, e = e.parentElement) { const cs = getComputedStyle(e); out.push(e.tagName + "." + (e.className||"") + " w=" + Math.round(e.getBoundingClientRect().width) + " disp=" + cs.display + " maxw=" + cs.maxWidth + " minw=" + cs.minWidth); } return out.join("
"); })()`}); console.log(dbg.result.result.value);
for (const t of targets) {
  const [text, off = '0'] = t.split('|');
  const r = await send('Runtime.evaluate', { returnByValue: true, expression: `(() => { const el = [...document.querySelectorAll('h2,h3,p,strong,td')].find(e => e.textContent.trim().includes(${JSON.stringify(text)})); if (!el) return 'missing'; window.scrollTo(0, el.getBoundingClientRect().top + scrollY - 80 + ${+off}); return Math.round(scrollY) + ' overflowX=' + (document.documentElement.scrollWidth > innerWidth); })()` });
  await sleep(1500); await send("Runtime.evaluate", { expression: `(() => { const el = [...document.querySelectorAll("h2,h3,p,strong,td")].find(e => e.textContent.trim().includes(${JSON.stringify(text)})); window.scrollTo(0, el.getBoundingClientRect().top + scrollY - 80 + ${+off}); })()` }); await sleep(800);
  const s = await send('Page.captureScreenshot', { format: 'png' });
  const out = `${prefix}${++n}.png`; writeFileSync(out, Buffer.from(s.result.data, 'base64'));
  console.log(out, text, r.result.result.value);
}
clearTimeout(kill); ws.close(); edge.kill(); process.exit(0);
