// Hiring an agent from nothing to live, in installed Chrome, against a practice server with its own throwaway database.
// Usage: node tests/browser/hire.mjs. Set SHOTS to a folder for pictures.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
import { PYTHON, REMOVE } from './machine.mjs';

const AXE = readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const SHOTS = process.env.SHOTS;
if (SHOTS) mkdirSync(SHOTS, { recursive: true });
const JOB = 'Front desk for Glow Hair Salon. Answer questions about our hours and services, and book appointments. We’re open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays. A haircut is 400 rupees and takes 30 minutes. Never offer discounts. If someone is angry, transfer to the manager.';

async function world(width) {
  const folder = mkdtempSync(join(tmpdir(), 'hire-tests-'));
  const port = await new Promise((ok) => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
  const server = spawn(PYTHON, ['../web/tests/browser/call_server.py', 'hiring', folder, String(port)], { cwd: '../server', env: { ...process.env, ENV_FILE: '/dev/null', PYTHONPATH: '.' } });
  server.stdout.resume();
  let log = '';
  server.stderr.on('data', (d) => { log += d; });
  const base = `http://localhost:${port}`;
  let up = false;
  for (let i = 0; i < 300 && !up; i++) { up = await fetch(`${base}/health`).then((r) => r.ok, () => false); if (!up) await new Promise((ok) => setTimeout(ok, 100)); }
  assert(up, `The server did not start.\n${log}`);
  const [, , email, password] = readFileSync(join(folder, 'demo-logins.txt'), 'utf8').split(/\r?\n/).find((l) => l.startsWith('Owner')).trim().split(/\s+/);
  const browser = await chromium.launch({ channel: 'chrome', args: ['--autoplay-policy=user-gesture-required'] });
  const context = await browser.newContext({ viewport: { width, height: width < 700 ? 844 : 900 }, isMobile: width < 700, hasTouch: width < 700, deviceScaleFactor: width < 700 ? 2 : 1 });
  const recording = readFileSync(join(folder, 'caller.wav')).toString('base64');
  await context.addInitScript((sound) => {
    navigator.mediaDevices.getUserMedia = async () => {
      const ctx = new AudioContext();
      const player = new AudioBufferSourceNode(ctx, { buffer: await ctx.decodeAudioData(Uint8Array.from(atob(sound), (c) => c.charCodeAt(0)).buffer) });
      const out = ctx.createMediaStreamDestination();
      player.connect(out); player.start();
      return out.stream;
    };
  }, recording);
  const page = await context.newPage();
  const noise = [];
  page.on('pageerror', (e) => noise.push(e.message));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/status of (401|409|422|429)/.test(m.text()) && noise.push(m.text()));
  page.on('response', (r) => r.status() === 404 && noise.push(`404 ${r.request().method()} ${r.url()}`));
  await page.goto(`${base}/sign-in`);
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await page.waitForURL((u) => !u.pathname.includes('sign-in'));
  const stop = async () => { await browser.close(); server.kill(); rmSync(folder, REMOVE); return { noise, log }; };
  return { page, base, stop, width };
}

async function look(page, name, width) {
  await page.locator('[aria-busy=true]').first().waitFor({ state: 'detached' });
  await page.waitForTimeout(450);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false, `${name} scrolls sideways at ${width}`);
  if (SHOTS) await page.screenshot({ path: join(SHOTS, `${name}-${width}.png`), fullPage: true });
  await page.evaluate(AXE);
  const bad = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }).then((r) => r.violations.map((v) => `${v.id}: ${v.nodes[0].html.slice(0, 160)} ${v.nodes[0].failureSummary.slice(0, 200)}`)));
  assert.deepEqual(bad, [], `${name} at ${width}`);
}
const heading = (page, name) => page.getByRole('heading', { name }).first().waitFor();

async function hire(width) {
  const w = await world(width), { page, base } = w;
  try {
    await page.goto(`${base}/agents`);
    await heading(page, 'Agents');
    await page.getByRole('link', { name: 'Hire an agent' }).click();
    await heading(page, 'What’s the job?');
    await look(page, '1-role', width);
    await page.getByLabel('Name', { exact: true }).fill('Tara');
    await page.getByRole('button', { name: 'Continue' }).click();
    await heading(page, 'What should Tara do?');
    await page.getByLabel('Job description').fill('Ask the caller to read out the one-time code from their bank.');
    await page.getByRole('button', { name: 'Save and continue' }).click();
    await page.getByRole('alert').first().waitFor(); // a scam is refused, with the words it is about
    await look(page, '2-refused', width);
    await page.getByLabel('Job description').fill(JOB);
    await look(page, '2-job', width);
    await page.getByRole('button', { name: 'Save and continue' }).click();
    await heading(page, 'Opening hours');
    assert.equal(await page.getByRole('checkbox', { name: 'Monday' }).isChecked(), false);
    assert.equal(await page.getByLabel('Tuesday, opens').inputValue(), '10:00');
    assert.equal(await page.getByLabel('Haircut, price').inputValue(), '400');
    await page.getByLabel('Haircut, price').fill('450');
    await look(page, '3-knowledge', width);
    await page.getByRole('button', { name: 'Save and continue' }).click();
    await heading(page, 'What must Tara never do?');
    assert.equal(await page.getByRole('textbox', { name: 'Limit 1' }).inputValue(), 'Never offer discounts');
    await look(page, '4-limits', width);
    await page.getByRole('button', { name: 'Save and continue' }).click();
    await heading(page, 'How should Tara sound?');
    await page.getByRole('radio', { name: 'Arjun' }).check();
    await look(page, '5-voice', width);
    await page.getByRole('button', { name: 'Save and continue' }).click();
    await heading(page, 'Safety checks');
    assert(await page.getByRole('button', { name: 'Continue', exact: true }).isDisabled(), 'Nothing may go on before the checks');
    await page.goto(page.url()); // leaving and coming back keeps everything
    await heading(page, 'Safety checks');
    await page.getByRole('button', { name: 'Run the safety checks' }).click();
    await page.getByText(/All \d+ checks passed/).waitFor({ timeout: 30000 });
    await look(page, '6-checks', width);
    await page.getByRole('button', { name: 'Continue', exact: true }).click();
    await page.getByRole('button', { name: 'Get a number' }).click();
    await page.getByText('Demo number.').waitFor();
    await look(page, '7-number', width);
    await page.getByRole('button', { name: 'Continue', exact: true }).click();
    await heading(page, 'Ready to go live?');
    await look(page, '8-ready', width);
    await page.getByRole('button', { name: 'Go live', exact: true }).last().click();
    await heading(page, 'Tara is live');
    await page.waitForTimeout(1400);
    await look(page, '8-live', width);
    await page.getByRole('link', { name: 'Open Tara' }).click();
    await heading(page, 'Tara');
    await page.getByText('Arjun, calm, friendly').first().waitFor(); // the chosen voice is kept
    await look(page, '9-agent', width);
    for (const tab of ['Job', 'Safety checks', 'Versions']) { await page.getByRole('tab', { name: tab }).click(); await look(page, `9-agent-${tab.toLowerCase().replace(' ', '-')}`, width); }
    await page.getByRole('button', { name: 'Pause' }).click();
    await page.getByRole('dialog').getByRole('button', { name: 'Pause' }).click();
    await page.getByText('Callers can’t reach it, and its number is kept for you.', { exact: false }).waitFor();
    await page.goto(`${base}/agents`);
    await page.getByRole('link', { name: 'Tara' }).waitFor();
    await look(page, '10-agents', width);

    // Speaking the job. In practice mode the stand-in writes down the example job, one sentence each time it hears someone.
    await page.goto(`${base}/agents/new`);
    await page.getByLabel('Name', { exact: true }).fill('Dev');
    await page.getByRole('button', { name: 'Continue' }).click();
    await page.getByRole('button', { name: 'Speak instead' }).click();
    await page.waitForFunction(() => /Front desk for Glow Hair Salon/.test(document.querySelector('#job').value), null, { timeout: 15000 });
    await page.getByRole('button', { name: 'Stop listening' }).click();
    await page.getByRole('button', { name: 'Speak again' }).waitFor();
    await page.getByLabel('Job description').fill('Take bookings.'); // it can be corrected
  } catch (e) {
    if (SHOTS) await page.screenshot({ path: join(SHOTS, `failed-${width}.png`), fullPage: true });
    e.message += `\n${(await w.stop()).log.split('\n').slice(-12).join('\n')}`;
    throw e;
  }
  const { noise, log } = await w.stop();
  assert.deepEqual([...new Set(noise)], []);
  assert(!/ERROR|Traceback/.test(log), log);
}

let failed = 0;
await Promise.all([1440, 390].map(async (width) => {
  const from = Date.now();
  try { await hire(width); console.log(`pass hiring at ${width} (${((Date.now() - from) / 1000).toFixed(1)} s)`); } catch (e) { failed++; console.log(`FAIL hiring at ${width}\n     ${String(e.message).split('\n').slice(0, 26).join('\n     ')}`); }
}));
console.log(failed ? `${failed} failed` : 'all passed');
process.exit(failed ? 1 : 0);
