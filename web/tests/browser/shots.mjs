// Screenshots every route. Usage: node tests/browser/shots.mjs [desktop|mobile|tablet] [light|dark] [filter]
import { chromium } from 'playwright-core';
const [size = 'desktop', theme = 'light', filter = ''] = process.argv.slice(2);
const view = { desktop: [1440, 900], tablet: [820, 1100], mobile: [390, 844] }[size];
const routes = { landing: '/', overview: '/app', agents: '/app/agents', new: '/app/agents/new', setup: '/app/agents/front_desk/setup', gaps: '/app/agents/building_helpdesk/setup', try: '/app/agents/front_desk/try', gate: '/app/agents/front_desk/gate', releases: '/app/agents/front_desk/releases', numbers: '/app/numbers', calls: '/app/calls', call: '/app/calls/call_1029', live: '/app/calls/call_1039', handoffs: '/app/handoffs', handoff: '/app/handoffs/h1', tools: '/app/tools', settings: '/app/settings', missing: '/app/nope' };
const b = await chromium.launch({ channel: 'chrome' });
const ctx = await b.newContext({ viewport: { width: view[0], height: view[1] }, deviceScaleFactor: size === 'mobile' ? 2 : 1, hasTouch: size === 'mobile', isMobile: size === 'mobile', colorScheme: theme });
const queue = Object.entries(routes).filter(([n]) => n.match(filter));
const shoot = async ([name, url]) => {
  const p = await ctx.newPage();
  p.on('console', (m) => m.type() === 'error' && console.log(name, 'console:', m.text().slice(0, 200)));
  p.on('pageerror', (e) => console.log(name, 'error:', e.message));
  await p.goto(`${process.env.BASE ?? 'http://localhost:5180'}${url}`);
  await p.locator('h1:visible').first().waitFor();
  await p.waitForTimeout(1200);
  const over = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (over > 0) console.log(name, 'overflows by', over);
  await p.screenshot({ path: `.review/${name}-${size}-${theme}.png`, fullPage: true });
  await p.close();
};
await Promise.all([1, 2, 3, 4].map(async () => { while (queue.length) await shoot(queue.shift()); }));
await b.close();
