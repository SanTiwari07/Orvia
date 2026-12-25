// Opens the site in installed Chrome and fails the run on any page error or console message.
import { AsyncLocalStorage } from 'node:async_hooks';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { ANGLE, PYTHON } from './machine.mjs';
export const BASE = process.env.BASE ?? 'http://localhost:5180';
export const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', `--use-angle=${ANGLE}`, '--ignore-gpu-blocklist'] });
export const noise = [];
const opened = new AsyncLocalStorage();

/** The logins and sessions that all.mjs made for this run only. */
const people = process.env.PEOPLE && JSON.parse(readFileSync(process.env.PEOPLE, 'utf8'));
export const logins = people?.logins;
export const signedIn = !!people;

export const signIn = async (p, { email, password }) => {
  await p.getByLabel('Email').fill(email);
  await p.getByLabel('Password', { exact: true }).fill(password);
  await p.getByRole('button', { name: 'Sign in' }).click();
};
/** What the demo admin's authenticator app would show. Each code works once, so this waits when it has to. */
export const adminCode = async () => {
  for (let i = 0; i < 35; i++) {
    const made = spawnSync(PYTHON, ['-m', 'app.cli', 'demo-code'], { cwd: '../server' });
    if (!made.status) return String(made.stdout).trim();
    await new Promise((ok) => setTimeout(ok, 1000));
  }
  throw new Error('No code after 35 seconds');
};

export async function open(path = '/', { width = 1440, height = width < 700 ? 844 : 900, as, noWebGL, block, ...options } = {}) {
  const phone = width < 700;
  const context = await browser.newContext({ viewport: { width, height }, isMobile: phone, hasTouch: phone, deviceScaleFactor: phone ? 2 : 1, ...(as && { storageState: people.sessions[as] }), ...options });
  opened.getStore()?.push(context);
  if (noWebGL) await context.addInitScript(() => { const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : get.call(this, kind, ...rest); }; });
  if (block) await context.route(block, (route) => route.abort());
  const page = await context.newPage();
  page.on('pageerror', (e) => noise.push(`${path} ${width}: ${e.message}`));
  // Chrome also logs refused requests, such as a wrong password. Those are part of the tests.
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/status of (401|409|422|429|502)/.test(m.text()) && !(block && /ERR_FAILED|dynamically imported/.test(m.text())) && noise.push(`${path} ${width}: ${m.text()}`));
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
