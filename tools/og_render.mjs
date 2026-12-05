// Draw the social preview cards (1200x630 PNG) listed in tools/og_cards.json into assets/og/<key>.png.
// Uses headless Microsoft Edge through the DevTools protocol (no npm packages). Only cards whose content
// changed since the last run (tools/og_hashes.json) are drawn again, so a rebuild leaves the images untouched.
// Usage: node tools/og_render.mjs <site root> [--all]
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const root = process.argv[2] || '.';
const all = process.argv.includes('--all');
const cards = JSON.parse(readFileSync(join(root, 'tools', 'og_cards.json'), 'utf8'));
const hashFile = join(root, 'tools', 'og_hashes.json');
const done = existsSync(hashFile) ? JSON.parse(readFileSync(hashFile, 'utf8')) : {};
const outDir = join(root, 'assets', 'og');
mkdirSync(outDir, { recursive: true });
const todo = cards.filter(c => all || done[c.key] !== c.hash || !existsSync(join(outDir, c.key + '.png')));
if (!todo.length) { console.log(`og cards: ${cards.length} up to date`); process.exit(0); }

const EDGES = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/microsoft-edge', '/usr/bin/google-chrome', '/usr/bin/chromium'];
const EDGE = process.env.MT_BROWSER || EDGES.find(p => existsSync(p));
if (!EDGE) { console.error('og cards: no Edge or Chrome found'); process.exit(1); }

const font = f => readFileSync(join(root, 'tools', 'og-fonts', f)).toString('base64');
const PAGE = `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: 'Fraunces'; font-weight: 800; src: url(data:font/woff2;base64,${font('fraunces-800-latin.woff2')}) format('woff2'); }
@font-face { font-family: 'DM Sans'; font-weight: 400 700; src: url(data:font/woff2;base64,${font('dmsans-latin.woff2')}) format('woff2'); }
* { box-sizing: border-box; margin: 0; }
html, body { width: 1200px; height: 630px; overflow: hidden; }
body { background: #f6ede1; color: #2f2619; font-family: 'DM Sans', sans-serif; position: relative; }
.dots { position: absolute; inset: 0; background-image: radial-gradient(#e3d3bd 1.4px, transparent 1.6px); background-size: 26px 26px;
  -webkit-mask-image: linear-gradient(110deg, transparent 52%, #000 85%); mask-image: linear-gradient(110deg, transparent 52%, #000 85%); }
.wrap { position: absolute; inset: 0; padding: 56px 64px 0; display: flex; flex-direction: column; }
.top { display: flex; justify-content: space-between; align-items: center; }
.brand { font-family: 'Fraunces', serif; font-weight: 800; font-size: 44px; letter-spacing: -.01em; line-height: 1; }
.brand b { color: #a9471f; font-weight: 800; }
.brand small { display: block; font-family: 'DM Sans', sans-serif; font-weight: 700; font-size: 15px; letter-spacing: .2em; color: #66594a; margin-top: 8px; }
.free { font-weight: 700; font-size: 19px; letter-spacing: .06em; text-transform: uppercase; color: #59632c; background: #e7ebd5;
  border-radius: 999px; padding: 11px 22px; }
.main { flex: 1; display: flex; align-items: center; gap: 48px; min-height: 0; }
.text { flex: 1; min-width: 0; }
.cat { font-weight: 700; font-size: 22px; letter-spacing: .12em; text-transform: uppercase; color: #a9471f; margin-bottom: 16px; }
h1 { font-family: 'Fraunces', serif; font-weight: 800; letter-spacing: -.015em; line-height: 1.06; text-wrap: balance; overflow-wrap: anywhere; }
.sub { font-size: 26px; line-height: 1.38; color: #66594a; margin-top: 18px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.tile { flex: none; width: 230px; height: 230px; border-radius: 44px; display: grid; place-items: center; box-shadow: 0 18px 40px rgba(47,38,25,.18); }
.tile svg { width: 128px; height: 128px; }
.foot { height: 78px; margin: 0 -64px; padding: 0 64px; display: flex; align-items: center; justify-content: space-between;
  background: #2b2117; color: #f6ede1; font-size: 22px; }
.foot b { font-weight: 700; letter-spacing: .02em; }
.foot span { color: #f2c14e; font-weight: 700; }
</style></head><body><div class="dots"></div><div class="wrap">
<div class="top"><div class="brand">MiTech<b>Shots</b><small>STUDY GUIDES</small></div><div class="free">100% free · no sign-up</div></div>
<div class="main"><div class="text"><div class="cat" id="cat"></div><h1 id="t"></h1><p class="sub" id="sub"></p></div>
<div class="tile" id="tile"></div></div>
<div class="foot"><b>mitechshots.com</b><span>Free data engineering, cloud and AI learning</span></div>
</div><script>
const LIGHT = ['#f2c14e'];
window.render = async c => {
  document.getElementById('cat').textContent = c.cat;
  const t = document.getElementById('t'); t.textContent = c.title;
  document.getElementById('sub').textContent = c.sub;
  const tile = document.getElementById('tile'); tile.style.background = c.tile;
  const ink = LIGHT.includes(c.tile) ? '#2b2117' : '#ffffff';
  tile.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="' + ink + '" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + c.icon + '</svg>';
  await document.fonts.ready;
  // largest size at which the title fits in three lines (four for very long titles); never clipped
  const sizes = [76, 70, 64, 58, 54, 50, 46, 42, 38, 34];
  const box = document.querySelector('.main');
  for (const s of sizes) {
    t.style.fontSize = s + 'px';
    const lines = Math.round(t.getBoundingClientRect().height / (s * 1.06));
    const fits = document.querySelector('.text').scrollHeight <= box.clientHeight - 8;
    if (lines <= (s > 50 ? 3 : 4) && fits) break;
  }
  const sub = document.getElementById('sub');
  sub.style.display = document.querySelector('.text').scrollHeight > box.clientHeight - 8 ? 'none' : '';
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  return t.style.fontSize;
};
</script></body></html>`;

const tmp = mkdtempSync(join(tmpdir(), 'og-'));
const page = join(tmp, 'card.html');
writeFileSync(page, PAGE);
const port = 9300 + Math.floor(Math.random() * 500);
const edge = spawn(EDGE, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-color-profile=srgb', '--font-render-hinting=none',
  `--remote-debugging-port=${port}`, `--user-data-dir=${join(tmp, 'profile')}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const finish = code => { try { edge.kill(); } catch {} try { rmSync(tmp, { recursive: true, force: true }); } catch {} process.exit(code); };
const watchdog = setTimeout(() => { console.error('og cards: timed out'); finish(2); }, 25 * 60000);

let target;
for (let i = 0; i < 100 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch { await sleep(200); }
}
if (!target) { console.error('og cards: browser did not start'); finish(1); }
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let id = 0; const pend = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });

await send('Emulation.setDeviceMetricsOverride', { width: 1200, height: 630, deviceScaleFactor: 1, mobile: false });
await send('Page.enable');
await send('Page.navigate', { url: 'file:///' + page.replace(/\\/g, '/') });
for (let i = 0; i < 50; i++) {
  const r = await send('Runtime.evaluate', { expression: 'typeof window.render', returnByValue: true });
  if (r.result?.result?.value === 'function') break;
  await sleep(100);
}
let n = 0;
for (const c of todo) {
  const r = await send('Runtime.evaluate', { expression: `render(${JSON.stringify(c)})`, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) { console.error('og cards: failed on', c.key, JSON.stringify(r.result.exceptionDetails).slice(0, 300)); continue; }
  const shot = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: 1200, height: 630, scale: 1 } });
  writeFileSync(join(outDir, c.key + '.png'), Buffer.from(shot.result.data, 'base64'));
  done[c.key] = c.hash; n++;
}
for (const k of Object.keys(done)) if (!cards.some(c => c.key === k)) delete done[k];
writeFileSync(hashFile, JSON.stringify(Object.fromEntries(Object.entries(done).sort()), null, 0) + '\n');
clearTimeout(watchdog);
ws.close();
console.log(`og cards: drew ${n}, ${cards.length - todo.length} unchanged`);
finish(0);
