// Checks anchors after the page's scripts have run: node tools/qa/anchors.mjs <base-url> <page#anchor> ...
// Prints one line per anchor: OK (element exists after rendering) or MISSING.
import { launch } from './cdp.mjs';
const [base, ...targets] = process.argv.slice(2);
const page = await launch();
let bad = 0;
for (const t of targets) {
  const [p, a] = t.split('#');
  await page.goto(base + p.replace(/^\//, '') + '#' + a, 2500);
  const ok = await page.eval(`!!(document.getElementById(${JSON.stringify(decodeURIComponent(a))}) || document.getElementsByName(${JSON.stringify(decodeURIComponent(a))}).length)`);
  if (!ok) bad++;
  console.log((ok ? 'OK      ' : 'MISSING ') + t);
}
page.close();
process.exit(bad ? 1 : 0);
