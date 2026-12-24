// Opens the site in installed Chrome and fails the run on any page error or console message.
import { AsyncLocalStorage } from 'node:async_hooks';
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
export const BASE = process.env.BASE ?? 'http://localhost:5180';
export const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--ignore-gpu-blocklist'] });
export const noise = [];
const opened = new AsyncLocalStorage();

/** The demo logins that all.mjs made for this run only. */
export const logins = process.env.LOGINS && Object.fromEntries(readFileSync(process.env.LOGINS, 'utf8').split('\n').filter((l) => /^(Owner|Admin)/.test(l)).map((l) => {
  const [area, , email, password] = l.trim().split(/\s+/);
  return [area.toLowerCase(), { email, password }];
}));
const sessions = {};
/** Signs in once for each side, then every page of that side shares it. */
export const session = (area) => (sessions[area] ??= (async () => {
  const context = await browser.newContext();
  const answer = await context.request.post(`${BASE}${area === 'admin' ? '/admin' : ''}/api/sign-in`, { data: logins[area] });
  if (!answer.ok()) throw new Error(`${area} could not sign in: ${await answer.text()}`);
  return context.storageState();
})());

export async function open(path = '/', { width = 1440, height = width < 700 ? 844 : 900, as, ...options } = {}) {
  const phone = width < 700;
  const context = await browser.newContext({ viewport: { width, height }, isMobile: phone, hasTouch: phone, deviceScaleFactor: phone ? 2 : 1, ...(as && { storageState: await session(as) }), ...options });
  opened.getStore()?.push(context);
  const page = await context.newPage();
  page.on('pageerror', (e) => noise.push(`${path} ${width}: ${e.message}`));
  // Chrome also logs refused requests, such as a wrong password. Those are part of the tests.
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/status of (401|422|429|502)/.test(m.text()) && noise.push(`${path} ${width}: ${m.text()}`));
  await page.goto(BASE + path);
  await page.locator('h1').first().waitFor();
  await page.locator('[aria-busy=true]').first().waitFor({ state: 'detached' });
  return page;
}

export async function runAll(tests, workers = 4) {
  let failed = 0;
  const queue = Object.entries(tests);
  await Promise.all(Array.from({ length: workers }, async () => {
    while (queue.length) {
      const [name, run] = queue.shift();
      const from = Date.now();
      const mine = []; // closed after the test, because a page left open keeps animating and slows the rest
      try { await opened.run(mine, run); console.log('pass', name, `(${((Date.now() - from) / 1000).toFixed(1)} s)`); } catch (e) { failed++; console.log('FAIL', name, '\n    ', String(e.message).split('\n').slice(0, 24).join('\n     ')); }
      await Promise.all(mine.map((c) => c.close()));
    }
  }));
  if (noise.length) { failed++; console.log('FAIL console is not clean\n    ', [...new Set(noise)].join('\n     ')); }
  await browser.close();
  console.log(failed ? `${failed} failed` : 'all passed');
  process.exit(failed ? 1 : 0);
}
