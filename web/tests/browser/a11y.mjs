// axe-core audit of every route. Usage: node tests/browser/a11y.mjs [light|dark] [mobile]
import { chromium } from 'playwright-core';
const [theme = 'light', size] = process.argv.slice(2);
const routes = ['', 'app', 'app/agents', 'app/agents/new', 'app/agents/front_desk/setup', 'app/agents/building_helpdesk/setup', 'app/agents/front_desk/try', 'app/agents/front_desk/gate', 'app/agents/front_desk/releases', 'app/numbers', 'app/calls', 'app/calls/call_1029', 'app/handoffs', 'app/tools', 'app/settings'];
const b = await chromium.launch({ channel: 'chrome' });
const ctx = await b.newContext({ colorScheme: theme, reducedMotion: 'reduce', viewport: size ? { width: 390, height: 844 } : { width: 1360, height: 900 } });
let n = 0;
// Four pages at a time keeps the machine responsive and the timings honest.
const queue = [...routes];
const audit = async (r) => {
  const p = await ctx.newPage();
  await p.goto(`${process.env.BASE ?? 'http://localhost:5180'}/${r}`);
  await p.locator('h1:visible').first().waitFor();
  await p.waitForTimeout(900);
  await p.addScriptTag({ path: 'node_modules/axe-core/axe.min.js' });
  const v = await p.evaluate(async () => (await axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] })).violations.map((x) => `${x.id} ×${x.nodes.length}: ${x.nodes[0].target} ${(x.nodes[0].any[0]?.message ?? '').slice(0, 170)}`));
  n += v.length;
  v.forEach((x) => console.log(`${theme}${size ? ' phone' : ''} /${r}  ${x}`));
  await p.close();
};
await Promise.all([1, 2, 3, 4].map(async () => { while (queue.length) await audit(queue.shift()); }));
console.log(theme, size ?? 'desktop', n ? `${n} violations` : 'clean');
await b.close();
