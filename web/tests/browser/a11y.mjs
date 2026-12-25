// Accessibility check of every page at both widths. Usage: node tests/browser/a11y.mjs
import { readFileSync } from 'node:fs';
import { browser, open, signedIn } from './open.mjs';
const PAGES = [['/'], ['/sign-in'], ['/admin/sign-in'], ['/missing'], ['/report'], ...(signedIn ? [['/home', 'lake'], ['/home', 'baker'], ['/calls', 'lake'], ['/calls?show=needs', 'lake'], ['/numbers', 'lake'], ['/usage', 'lake'], ['/agents', 'owner'], ['/agents', 'rose'], ['/agents', 'baker'], ['/settings', 'owner'], ['/settings', 'rose'], ['/settings', 'clinic'], ['/admin', 'admin'], ['/admin/businesses', 'admin'], ['/admin/reports', 'admin'], ['/admin/calls', 'admin'], ['/admin/calls?show=faults', 'admin'], ['/admin/numbers', 'admin'], ['/admin/usage', 'admin'], ['/admin/history', 'admin']] : [['/design']])];
const queue = PAGES.flatMap(([path, as]) => [[path, 1440, as], [path, 390, as]]);
let found = 0;
const check = async ([path, width, as]) => {
  const p = await open(path, { width, as, reducedMotion: 'reduce' });
  await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; }));
  await p.waitForTimeout(400);
  await p.evaluate(readFileSync('node_modules/axe-core/axe.min.js', 'utf8')); // not a script tag, which the site's own rules block
  const { violations, unsure } = await p.evaluate(async () => {
    const r = await axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] });
    const line = (x) => x.nodes.map((n) => `${x.id}: ${n.target} ${(n.any[0]?.message ?? '').slice(0, 160)}`);
    return { violations: r.violations.flatMap(line), unsure: r.incomplete.flatMap(line) };
  });
  found += violations.length;
  violations.forEach((v) => console.log(`${path} ${width}  ${v}`));
  if (process.env.SHOW_UNSURE) unsure.forEach((v) => console.log(`check by eye: ${path} ${width}  ${v}`));
  await p.close();
};
await Promise.all([1, 2, 3].map(async () => { while (queue.length) await check(queue.shift()); }));
await browser.close();
console.log(found ? `${found} problems` : 'no accessibility problems');
process.exit(found ? 1 : 0);
