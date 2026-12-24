// Accessibility check of every page at both widths. Usage: node tests/browser/a11y.mjs
import { browser, open } from './open.mjs';
let found = 0;
await Promise.all([['/', 1440], ['/', 390], ['/design', 1440], ['/design', 390], ['/missing', 390]].map(async ([path, width]) => {
  const p = await open(path, { width, reducedMotion: 'reduce' });
  await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; }));
  await p.waitForTimeout(400);
  await p.addScriptTag({ path: 'node_modules/axe-core/axe.min.js' });
  const { violations, unsure } = await p.evaluate(async () => {
    const r = await axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] });
    const line = (x) => x.nodes.map((n) => `${x.id}: ${n.target} ${(n.any[0]?.message ?? '').slice(0, 160)}`);
    return { violations: r.violations.flatMap(line), unsure: r.incomplete.flatMap(line) };
  });
  found += violations.length;
  violations.forEach((v) => console.log(`${path} ${width}  ${v}`));
  if (process.env.SHOW_UNSURE) unsure.forEach((v) => console.log(`check by eye: ${path} ${width}  ${v}`));
}));
await browser.close();
console.log(found ? `${found} problems` : 'no accessibility problems');
process.exit(found ? 1 : 0);
