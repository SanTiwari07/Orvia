// Measures text contrast against the pixels really behind it, including gradients and shapes.
// Usage: node tests/browser/contrast.mjs
import { browser, open, signedIn } from './open.mjs';
import { contrast, NEED } from './readable.mjs';
let low = 0;
const PAGES = [['/'], ['/sign-in'], ['/admin/sign-in'], ['/report'], ...(signedIn ? [['/home', 'lake'], ['/home', 'baker'], ['/calls', 'lake'], ['/calls?show=needs', 'lake'], ['/numbers', 'lake'], ['/usage', 'lake'], ['/agents', 'owner'], ['/agents', 'rose'], ['/settings', 'owner'], ['/settings', 'rose'], ['/settings', 'clinic'], ['/admin', 'admin'], ['/admin/businesses', 'admin'], ['/admin/reports', 'admin'], ['/admin/calls', 'admin'], ['/admin/calls?show=faults', 'admin'], ['/admin/numbers', 'admin'], ['/admin/usage', 'admin'], ['/admin/history', 'admin']] : [])];
const queue = PAGES.flatMap(([path, as]) => (path === '/' ? [1440, 1024, 390] : [1440, 390]).map((width) => [path, width, as]));
const measure = async ([path, width, as]) => {
  const p = await open(path, { width, as, reducedMotion: 'reduce', deviceScaleFactor: 1 });
  await p.evaluate(() => { document.querySelectorAll('details').forEach((d) => { d.open = true; }); scrollTo(0, 0); });
  await p.waitForTimeout(300);
  const results = await contrast(p);
  const bad = results.filter((r) => r.ratio < NEED);
  low += bad.length;
  console.log(`${path} ${width}: ${results.length} texts, lowest ${results[0].ratio.toFixed(2)} ("${results[0].text}")`);
  bad.forEach((r) => console.log(`  too low ${r.ratio.toFixed(2)}: ${r.text}`));
  await p.close();
};
await Promise.all([1, 2, 3].map(async () => { while (queue.length) await measure(queue.shift()); }));
await browser.close();
console.log(low ? `${low} below ${NEED}` : `all text is at least ${NEED}:1`);
process.exit(low ? 1 : 0);
