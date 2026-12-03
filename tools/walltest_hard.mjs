// Drives one headless Edge session through several pages to test the sign-in wall.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const root = process.argv[2];
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), 'edge-'));
const edge = spawn(EDGE, ['--headless=new', '--disable-gpu', '--hide-scrollbars', `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`, '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let target;
for (let i = 0; i < 50 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); }
  catch { await sleep(200); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let id = 0; const pending = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async expr => (await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result.result.value;
const size = async (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 600 });
const go = async (page, wait = 6000) => { await send('Page.navigate', { url: root + '/' + encodeURIComponent(page) }); await sleep(wait); };
const state = () => ev(`JSON.stringify({wall: !!document.querySelector('.mt-wall'), slot: (document.getElementById('mt-user')||{}).innerHTML ? document.getElementById('mt-user').innerHTML.slice(0,60) : null, seen: localStorage.getItem('mt_guides_read'), calls: window.__clerkCalls, overflow: document.documentElement.style.overflow})`);
const shot = async out => { const s = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(out, Buffer.from(s.result.data, 'base64')); };

await send('Page.enable');
await size(1440, 900);
const st = () => ev(`JSON.stringify({wall: !!document.querySelector('.mt-wall'), btns: [...document.querySelectorAll('.mt-wall button')].map(b=>b.textContent + (b.disabled?'(disabled)':'')), later: !!document.querySelector('[data-act=later]')})`);
await go('Git Reference.html', 9000);        console.log('guide 1', await st());
await go('Delta Lake Reference.html', 9000); console.log('guide 2', await st());
await send('Page.navigate', { url: root + '/dbt%20Reference.html' }); await sleep(1800);
console.log('guide 3 early', await st());
await sleep(7000);                            console.log('guide 3 ready', await st());
await ev(`document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true}))`);
await ev(`document.querySelector('.mt-wall').click()`); await sleep(400);
console.log('after Esc + backdrop click', await st());
await shot('hard_wall.png');
await ev(`document.querySelector('[data-act=up]').click()`); await sleep(4000);
console.log('top element at centre:', await ev(`(document.elementFromPoint(720, 450)||{}).className+''`));
await shot('hard_signup.png');
await ev(`Clerk.closeSignUp && Clerk.closeSignUp()`); await sleep(1500);
console.log('after closing Clerk', await st());
ws.close(); edge.kill(); process.exit(0);
