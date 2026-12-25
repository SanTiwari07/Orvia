// Real calls in installed Chrome: a recorded caller, the real screen, connection and engine, and a scripted agent.
// Usage: node tests/browser/call.mjs, or with the names of some tests after it.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import net from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
import { PYTHON, REMOVE, withoutHangUps } from './machine.mjs';
import { contrast, NEED } from './readable.mjs';

const AXE = readFileSync('node_modules/axe-core/axe.min.js', 'utf8');
const SHOTS = process.env.CALL_SHOTS; // a folder for pictures, if wanted
if (SHOTS) mkdirSync(SHOTS, { recursive: true });
const freePort = () => new Promise((ok) => { const s = net.createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
const stops = new Set();
process.on('exit', () => stops.forEach((f) => f()));

/** Runs in the page. The recording takes the place of the microphone, so macOS is never asked for the real one. */
function recordedCaller(recording) {
  navigator.mediaDevices.getUserMedia = async (asked) => {
    if (!asked.audio.echoCancellation || asked.video) throw new Error('Asked for the wrong thing');
    const ctx = new AudioContext();
    const player = new AudioBufferSourceNode(ctx, { buffer: await ctx.decodeAudioData(Uint8Array.from(atob(recording), (c) => c.charCodeAt(0)).buffer) });
    const out = ctx.createMediaStreamDestination();
    player.connect(out);
    player.start();
    return out.stream;
  };
}

/** A server with its own database and script, and a Chrome that hears that script's recording. */
async function world(scene, { width = 1440, height = width < 700 ? 844 : 900, microphone = 'allowed', change, visitor = false, ...options } = {}) {
  const folder = mkdtempSync(join(tmpdir(), 'call-tests-'));
  const port = await freePort();
  const server = spawn(PYTHON, ['../web/tests/browser/call_server.py', scene, folder, String(port), ...(visitor ? ['visitor'] : [])], { cwd: '../server', env: { ...process.env, ENV_FILE: '/dev/null', PYTHONPATH: '.' } });
  server.stdout.resume(); // nobody reads it, and a full pipe would stop the server
  let log = '';
  server.stderr.on('data', (d) => { log += d; });
  const stop = () => { stops.delete(stop); server.kill(); rmSync(folder, REMOVE); };
  stops.add(stop);

  // Everything goes through this small door, so a test can cut the connection.
  const open = new Set();
  let cut = false;
  const door = net.createServer((from) => {
    if (cut) return from.destroy();
    const to = net.connect(port, '127.0.0.1');
    for (const [a, b] of [[from, to], [to, from]]) { open.add(a); a.pipe(b); a.on('error', () => {}); a.on('close', () => { open.delete(a); b.destroy(); }); }
  });
  await new Promise((ok) => door.listen(0, '127.0.0.1', ok));
  const base = `http://localhost:${door.address().port}`;
  let up = false;
  for (let i = 0; i < 600 && !up; i++) { up = await fetch(`${base}/health`).then((r) => r.ok, () => false); if (!up) await new Promise((ok) => setTimeout(ok, 100)); }
  assert(up, `The server did not start.\n${log}`);

  // These flags make Chrome refuse a microphone by itself. The tests never use the computer's own one.
  const browser = await chromium.launch({ channel: 'chrome', args: ['--use-fake-device-for-media-stream', '--deny-permission-prompts', '--autoplay-policy=user-gesture-required'] });
  const phone = width < 700;
  const context = await browser.newContext({ viewport: { width, height }, isMobile: phone, hasTouch: phone, reducedMotion: 'reduce', ...options });
  const login = /^Owner.*?(\S+)\s+(\S+)$/m.exec(readFileSync(join(folder, 'demo-logins.txt'), 'utf8'));
  if (!visitor) await context.request.post(`${base}/api/sign-in`, { data: { email: login[1], password: login[2] }, headers: { origin: base } });
  const page = await context.newPage();
  const noise = [];
  page.on('pageerror', (e) => noise.push(e.message));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/WebSocket connection|ERR_(CONNECTION|EMPTY|SOCKET)|status of 409|willReadFrequently/.test(m.text()) && noise.push(m.text()));
  // What the browser and server tell each other, with the time. Sound is only counted.
  const told = [];
  page.on('websocket', (ws) => { for (const [event, who] of [['framereceived', 'server'], ['framesent', 'browser']]) ws.on(event, ({ payload }) => told.push(typeof payload === 'string' ? { who, at: Date.now(), ...JSON.parse(payload) } : { who, at: Date.now(), type: 'sound', bytes: payload.length, loud: loudness(payload) })); });
  // Speakers run at 48,000 or 44,100, whichever the computer is set to. Phone tests use the first and wide ones the second, so both are always covered.
  await page.addInitScript((sampleRate) => { const Real = window.AudioContext; window.AudioContext = class extends Real { constructor(o) { super({ ...o, sampleRate }); } }; }, phone ? 48000 : 44100);
  if (microphone === 'allowed') await page.addInitScript(recordedCaller, readFileSync(join(folder, 'caller.wav')).toString('base64'));
  if (change) await page.addInitScript(change);
  await page.goto(`${base}${visitor ? '/demo' : '/agents'}`);
  if (!visitor) await page.getByRole('button', { name: 'Talk to Maya' }).click();
  const screen = page.getByRole('dialog', { name: 'Maya' });
  await screen.getByRole('button', { name: 'Start call' }).waitFor();
  return {
    page, screen, told, base, log: () => log,
    start: () => screen.getByRole('button', { name: 'Start call' }).click(),
    words: () => screen.getByRole('region', { name: 'Captions' }),
    connected: () => screen.getByText('Connected', { exact: true }).first().waitFor({ timeout: 5000 }),
    message: async (type, who = 'server', seconds = 15, nth = 1) => { for (const until = Date.now() + seconds * 1000; Date.now() < until; await new Promise((ok) => setTimeout(ok, 20))) { const all = told.filter((m) => m.type === type && m.who === who); if (all.length >= nth) return all[nth - 1]; } throw new Error(`No "${type}" from the ${who} in ${seconds} seconds. It said: ${told.filter((m) => m.type !== 'sound' && m.type !== 'played').map((m) => `${m.who} ${m.type}`).join(', ')}`); },
    kept: async () => { const [call] = await (await context.request.get(`${base}/api/calls`)).json(); return { ...call, lines: await (await context.request.get(`${base}/api/calls/${call.id}/conversation`)).json() }; },
    cut: () => { cut = true; open.forEach((s) => s.destroy()); },
    join: () => { cut = false; },
    picture: async (name) => { if (SHOTS) await page.screenshot({ path: join(SHOTS, `${name}-${width}.png`) }); },
    check: async () => check(page),
    readable: async () => { const [worst] = await contrast(page, false); assert(worst.ratio >= NEED, `"${worst.text}" is only ${worst.ratio.toFixed(2)}:1`); },
    heard: async () => (await context.request.get(`${base}/heard`)).json(),
    close: async () => { await browser.close(); door.close(); open.forEach((s) => s.destroy()); stop(); assert.deepEqual(noise, []); const wrong = withoutHangUps(log); assert(!/ERROR|Traceback/.test(wrong), wrong); },
  };
}
const loudness = (b) => { let sum = 0; for (let i = 0; i + 1 < b.length; i += 2) sum += b.readInt16LE(i) ** 2; return Math.sqrt(sum / (b.length / 2)); };

/** On every state of the screen: nothing to type in, no sideways scrolling, and no accessibility problem. */
async function check(page) {
  assert.equal(await page.locator('input, textarea, select, [contenteditable]').count(), 0, 'There is something to type in');
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('[role=dialog] *')].every((e) => { const r = e.getBoundingClientRect(); return !r.width || e.closest('svg, .call-shapes, .sr-only') || (r.right <= innerWidth + 1 && r.left >= -1); })), 'Something is wider than the screen');
  if (!await page.evaluate(() => 'axe' in window)) await page.evaluate(AXE);
  const found = await page.evaluate(async () => (await axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] })).violations.flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.target} ${n.any[0]?.message ?? ''}`)));
  assert.deepEqual(found, []);
}
const GREETING = 'Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?';

const tests = {
  'a visitor talks to it without signing in, once it is switched on': async () => {
    const w = await world('talking', { visitor: true });
    // First the page as it looks with the real services, then a whole call with the scripted ones.
    const real = async (route) => route.request().method() === 'GET' ? route.fulfill({ json: { ...await (await route.fetch()).json(), practice: false, voice: 'Temporary voice' } }) : route.continue();
    await w.page.route('**/api/demo', real);
    for (const [width, height] of [[1440, 900], [390, 844]]) {
      await w.page.setViewportSize({ width, height });
      await w.page.reload();
      await w.screen.getByText('Temporary voice').waitFor();
      const before = await w.screen.innerText();
      assert.match(before, /This is a test\. Please don’t share real personal details\./);
      assert.match(before, /the words are deleted when the call ends/);
      await w.check();
      if (SHOTS) await w.page.screenshot({ path: join(SHOTS, `visitor-${width}.png`) });
      await w.readable();
    }
    await w.page.setViewportSize({ width: 1440, height: 900 });
    await w.page.unroute('**/api/demo', real);
    await w.page.reload();
    await w.screen.getByText('Practice, scripted').waitFor();
    await w.start();
    await w.connected();
    await w.words().getByText('Sure, what day and time').waitFor();
    await w.screen.getByRole('button', { name: 'End call' }).click();
    await w.screen.getByRole('heading', { name: 'You ended the call.' }).waitFor();
    assert.equal((await w.page.request.get(`${w.base}/api/calls`)).status(), 401);
    await w.screen.getByRole('button', { name: 'Close' }).click();
    await w.page.waitForURL(`${w.base}/`);
    await w.close();
  },
  'while it is switched off, that page does not exist': async () => {
    const w = await world('silence');
    await w.page.goto(`${w.base}/demo`);
    await w.page.getByRole('heading', { name: 'There’s no page here' }).waitFor();
    assert.equal(await w.page.getByRole('button', { name: /call|talk/i }).count(), 0);
    await w.close();
  },
  'a whole call, from the notice to the result': async () => {
    const w = await world('talking');
    assert.match(await w.screen.innerText(), /This is a test\. Please don’t share real personal details\./);
    assert.match(await w.screen.innerText(), /Preview call/);
    await w.check(); await w.picture('before');
    await w.start();
    await w.connected();
    await w.words().getByText('Hi, this is').waitFor();
    assert(!(await w.words().innerText()).includes('How can I help?'), 'The words came before the sound');
    await w.check(); await w.picture('speaking');
    await w.message('finished', 'browser');
    assert.match(await w.words().innerText(), /How can I help\?/);
    await w.words().getByText("I'd like a haircut").waitFor();
    await w.words().getByText('Sure, what day and time').waitFor();
    await w.picture('talking');
    assert.match(await w.screen.getByRole('timer').innerText(), /^0:\d\d$/);
    await w.screen.getByRole('button', { name: 'End call' }).click();
    await w.screen.getByRole('heading', { name: 'You ended the call.' }).waitFor();
    assert.match(await w.screen.innerText(), /Lasted 0:\d\d/);
    await w.check(); await w.picture('ended');
    const call = await w.kept();
    assert.equal(call.preview, true);
    assert.deepEqual(call.lines.slice(0, 2), [{ who: 'agent', text: GREETING }, { who: 'caller', text: "Hi, I'd like a haircut." }]);
    // The button takes the keyboard, and the screen closes with Escape only now.
    assert.equal(await w.page.evaluate(() => document.activeElement.textContent), 'Call again');
    await w.page.keyboard.press('Escape');
    await w.screen.waitFor({ state: 'detached' });
    await w.close();
  },

  'speaking over the agent stops it, and only heard words stay': async () => {
    const w = await world('interrupting');
    await w.start();
    const stop = await w.message('stop');
    const stopped = await w.message('stopped', 'browser');
    assert(stopped.at - stop.at < 150, `The sound took ${stopped.at - stop.at} ms to stop`);
    const began = w.told.find((m) => m.who === 'browser' && m.type === 'sound' && m.loud > 500);
    assert(stop.at - began.at < 900, `It took ${stop.at - began.at} ms to notice the caller`);
    await w.words().getByText('Sure, what day and time').waitFor();
    const greeting = w.told.filter((m) => m.type === 'lines').at(-1).lines[0].text;
    assert(GREETING.startsWith(greeting) && greeting.length > 5 && greeting.length < GREETING.length - 10, `Kept "${greeting}"`);
    assert.equal(w.told.filter((m) => m.type === 'sound' && m.who === 'server' && m.at > stop.at + 40 && m.at < w.told.find((n) => n.type === 'speaking' && n.turn === stop.turn + 1).at).length, 0, 'Old sound came after the stop');
    const shown = await w.words().innerText();
    assert(!shown.includes('How can I help?'), shown);
    await w.screen.getByRole('button', { name: 'End call' }).click();
    await w.message('ended');
    assert.equal((await w.kept()).lines[0].text, greeting);
    await w.close();
  },

  '"uh-huh" does not stop the agent': async () => {
    const w = await world('uh-huh');
    await w.start();
    await w.message('finished', 'browser');
    assert.equal(w.told.filter((m) => m.type === 'stop').length, 0);
    assert.deepEqual((await w.heard()).unheard, [], 'The sound was never noticed, so this proved nothing');
    assert.equal((await w.message('lines', 'server', 5, 2)).lines[0].text, GREETING);
    await w.close();
  },

  'silence is asked about, but not while muted': async () => {
    const w = await world('silence');
    await w.start();
    await w.message('finished', 'browser');
    const quiet = Date.now();
    const asked = await w.message('speaking', 'server', 12, 2);
    assert(asked.at - quiet > 6500 && asked.at - quiet < 10500, `Asked after ${asked.at - quiet} ms`);
    await w.message('finished', 'browser', 15, 2);
    await w.screen.getByRole('button', { name: 'Mute' }).click();
    await w.screen.getByText('You’re muted').waitFor();
    const count = w.told.filter((m) => m.type === 'speaking').length;
    await w.page.waitForTimeout(9500);
    assert.equal(w.told.filter((m) => m.type === 'speaking').length, count, 'It asked a muted caller');
    await w.close();
  },

  'a noisy street does not interrupt or start a conversation': async () => {
    const w = await world('noise');
    await w.start();
    await w.message('finished', 'browser');
    assert.equal(w.told.filter((m) => m.type === 'stop').length, 0);
    assert.equal((await w.heard()).unheard.length, 1, 'The first noise was never noticed, so this proved nothing');
    await w.message('speaking', 'server', 12, 2); // asks once
    await w.message('finished', 'browser', 12, 2);
    assert.deepEqual([...new Set(w.told.filter((m) => m.type === 'lines').at(-1).lines.map((l) => l.who))], ['agent']);
    assert.deepEqual((await w.heard()).unheard, [], 'The sound was never noticed, so this proved nothing');
    await w.close();
  },

  'two people talking at once are asked again, and nothing is booked': async () => {
    const w = await world('two people');
    await w.start();
    await w.message('finished', 'browser');
    await w.message('finished', 'browser', 30, 2);
    let lines = [];
    for (const until = Date.now() + 5000; lines.length < 2 && Date.now() < until; await new Promise((ok) => setTimeout(ok, 20))) lines = w.told.filter((m) => m.type === 'lines').at(-1).lines; // the server writes the words down just after they were heard
    assert.equal(lines.length, 2);
    assert.equal(lines[1].who, 'agent');
    await w.screen.getByRole('button', { name: 'End call' }).click();
    assert.equal((await w.message('ended')).result?.includes('Booked') ?? false, false);
    await w.close();
  },

  'a lost connection comes back to the same call': async () => {
    const w = await world('silence');
    await w.start();
    const { call } = await w.message('ready');
    await w.message('finished', 'browser');
    w.cut();
    await w.screen.getByText('Trying to reconnect').waitFor();
    await w.check(); await w.picture('lost');
    await w.page.waitForTimeout(1500);
    w.join();
    const again = await w.message('ready', 'server', 8, 2);
    assert.equal(again.call, call);
    assert(again.used >= 5, `The timer went back to ${again.used}`);
    await w.message('finished', 'browser', 15, 2);
    assert.match(await w.words().innerText(), /How can I help\?/);
    await w.screen.getByRole('button', { name: 'End call' }).click();
    await w.message('ended');
    await w.close();
  },

  'a connection that stays lost ends the call': async () => {
    const w = await world('silence');
    await w.start();
    await w.message('played', 'browser', 5, 8); // a second and a half of the greeting
    w.cut();
    await w.screen.getByRole('heading', { name: 'The connection was lost.' }).waitFor({ timeout: 18000 });
    w.join();
    await w.page.waitForTimeout(2500);
    const call = await w.kept();
    assert(GREETING.startsWith(call.lines[0].text) && call.lines[0].text.length < GREETING.length, call.lines[0].text);
    await w.close();
  },

  'the controls work with a keyboard on a wide screen': async () => {
    const w = await world('silence');
    assert.equal(await w.page.evaluate(() => document.activeElement.textContent), 'Start call');
    await w.page.keyboard.press('Enter');
    await w.connected();
    await w.page.keyboard.press('Escape'); // must not hang up by accident
    await w.connected();
    for (const name of ['Captions', 'Mute', 'Keypad']) {
      await w.page.keyboard.press('Tab');
      const now = await w.page.evaluate(() => document.activeElement.getAttribute('aria-label') ?? document.activeElement.textContent);
      assert.equal(now, name);
    }
    await w.page.keyboard.press('Enter');
    await w.page.getByRole('button', { name: '1', exact: true }).waitFor();
    await w.check(); await w.picture('keypad');
    await w.page.getByRole('button', { name: 'Hash' }).focus();
    await w.page.keyboard.press('Enter');
    assert.equal((await w.message('press', 'browser')).digit, '#');
    await w.page.keyboard.press('Escape');
    await w.page.getByRole('button', { name: 'Hash' }).waitFor({ state: 'detached' });
    await w.connected();
    await w.screen.getByRole('button', { name: 'Hide captions' }).click();
    assert.equal(await w.words().count(), 0);
    const middle = await w.page.evaluate(() => { const r = document.querySelector('.call-back .call-card').getBoundingClientRect(); return r.left + r.width / 2 - innerWidth / 2; });
    assert(Math.abs(middle) < 2, `The card is ${middle} pixels from the middle`);
    await w.check(); await w.picture('no-captions');
    await w.screen.getByRole('button', { name: 'Show captions' }).click();
    await w.words().waitFor();
    await w.close();
  },

  'it fits a phone in every state': async () => {
    const w = await world('talking', { width: 390 });
    await w.check(); await w.picture('before');
    await w.start();
    await w.connected();
    await w.words().getByText('Hi, this is').waitFor();
    await w.check(); await w.picture('speaking');
    await w.words().getByText('Sure, what day and time').waitFor();
    await w.picture('talking');
    await w.screen.getByRole('button', { name: 'Keypad' }).click();
    await w.page.getByRole('button', { name: 'Star' }).waitFor();
    await w.check(); await w.picture('keypad');
    await w.page.keyboard.press('Escape');
    await w.screen.getByRole('button', { name: 'Hide captions' }).click();
    await w.check(); await w.picture('no-captions');
    await w.screen.getByRole('button', { name: 'End call' }).click();
    await w.screen.getByRole('heading', { name: 'You ended the call.' }).waitFor();
    await w.check(); await w.picture('ended');
    assert.equal(await w.page.evaluate(() => getComputedStyle(document.querySelector('.call-top i')).backgroundColor), 'rgb(166, 173, 192)', 'It still looks connected');
    await w.close();
  },

  'the words can be read on every state of the screen': async () => {
    const ready = { before: async () => {}, talking: async (w) => { await w.start(); await w.words().getByText('Sure, what day and time').waitFor(); }, keypad: async (w) => { await w.start(); await w.connected(); await w.screen.getByRole('button', { name: 'Keypad' }).click(); await w.page.getByRole('button', { name: 'Star' }).waitFor(); }, ended: async (w) => { await w.start(); await w.message('finished', 'browser'); await w.screen.getByRole('button', { name: 'End call' }).click(); await w.message('ended'); } };
    await Promise.all(Object.values(ready).map(async (reach, i) => { const w = await world('talking', { width: [1440, 390][i % 2] }); await reach(w); await w.readable(); await w.close(); }));
  },

  'the recording reaches the listening service whole, and nothing does while muted': async () => {
    const w = await world('talking');
    await w.start();
    const { at } = await w.message('ready');
    await w.words().getByText("I'd like a haircut").waitFor();
    const { seconds, alike } = await w.heard();
    const passed = (Date.now() - at) / 1000;
    assert(Math.abs(seconds - passed) < 0.5, `${seconds.toFixed(1)} seconds of sound arrived in ${passed.toFixed(1)} seconds`);
    assert(alike > 0.9, `It was ${alike.toFixed(2)} alike`);
    await w.close();

    const m = await world('interrupting');
    await m.start();
    await m.connected();
    await m.screen.getByRole('button', { name: 'Mute' }).click();
    const muted = Date.now();
    await m.message('finished', 'browser');
    assert.equal(m.told.filter((t) => t.who === 'browser' && t.type === 'sound' && t.at > muted + 100 && t.loud > 0).length, 0);
    assert.equal(m.told.filter((t) => t.type === 'stop').length, 0);
    await m.close();
  },

  'nothing jumps when the call starts': async () => {
    for (const width of [1440, 390]) {
      const w = await world('silence', { width });
      const places = () => w.page.evaluate(() => ['.call-back .call-card', '.call-name', '.call-sound canvas'].map((c) => { const r = document.querySelector(c).getBoundingClientRect(); return [r.top, r.height].map(Math.round); }));
      const before = await places();
      await w.start();
      await w.connected();
      assert.deepEqual(await places(), before);
      await w.close();
    }
  },

  'the waveform follows the real sound': async () => {
    const w = await world('talking');
    await w.start();
    await w.connected();
    // How much of the waveform is painted. Quiet dots paint little.
    const painted = () => w.page.evaluate(() => { const c = document.querySelector('.call-sound canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n; });
    const most = async (ms) => { let top = 0; for (const until = Date.now() + ms; Date.now() < until;) top = Math.max(top, await painted()); return top; };
    await w.words().getByText('Hi, this is').waitFor();
    const speaking = await most(600);
    await w.message('finished', 'browser');
    await w.page.waitForTimeout(400);
    const waiting = await most(250);
    await w.words().getByText("I'd like").waitFor();
    assert(speaking > waiting * 1.25, `speaking ${speaking}, waiting ${waiting}`);
    await w.close();
  },

  'a refused microphone is explained, with nothing to type': async () => {
    const w = await world('silence', { microphone: 'refused' });
    assert.match(await w.screen.innerText(), /Your browser will ask to use your microphone/);
    await w.start();
    await w.screen.getByRole('heading', { name: 'Your browser blocked the microphone' }).waitFor();
    assert.equal(await w.page.evaluate(() => document.activeElement.textContent), 'Try again');
    await w.check(); await w.picture('refused');
    assert.equal(w.told.length, 0);
    await w.close();
  },

  'other microphone problems are explained': async () => {
    for (const [change, title, button] of [
      [() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('', 'NotFoundError')); }, 'No microphone was found', 'Try again'],
      [() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('', 'NotReadableError')); }, 'Your microphone is in use', 'Try again'],
    ]) {
      const w = await world('silence', { change, width: 390 });
      await w.start();
      await w.screen.getByRole('heading', { name: title }).waitFor();
      await w.screen.getByRole('button', { name: button }).waitFor();
      await w.check(); await w.picture(title.toLowerCase().replaceAll(' ', '-'));
      await w.close();
    }
  },

  'if the sound stops working, the caller is told instead of hearing nothing': async () => {
    const w = await world('talking', { change: () => { const Real = window.AudioWorkletNode; window.AudioWorkletNode = class extends Real { constructor(...a) { super(...a); if (a[1] === 'speaker') window.speaker = this; } }; } });
    await w.start();
    await w.connected();
    await w.page.evaluate(() => window.speaker.dispatchEvent(new ErrorEvent('processorerror')));
    await w.screen.getByRole('heading', { name: 'The sound stopped working.' }).waitFor({ timeout: 5000 });
    await w.screen.getByRole('button', { name: 'Call again' }).waitFor();
    await w.message('end', 'browser');
    await w.close();
  },

  'a browser that cannot call is told so at once': async () => {
    const w = await world('silence', { change: () => { delete window.AudioWorkletNode; } });
    await w.screen.getByRole('heading', { name: 'This browser can’t make calls' }).waitFor();
    assert.equal(await w.screen.getByRole('button', { name: 'Start call' }).getAttribute('aria-disabled'), 'true');
    await w.close();
  },
};

const asked = process.argv.slice(2);
const queue = Object.entries(tests).filter(([name]) => !asked.length || asked.some((a) => name.includes(a)));
let failed = 0;
// Each call has its own server and its own Chrome. On a busy computer, fewer at once keeps the timing honest: CALLS_AT_ONCE=2
await Promise.all(Array.from({ length: Number(process.env.CALLS_AT_ONCE ?? 4) }, async () => {
  while (queue.length) {
    const [name, run] = queue.shift();
    const from = Date.now();
    try { await run(); console.log('pass', name, `(${((Date.now() - from) / 1000).toFixed(1)} s)`); } catch (e) { failed++; console.log('FAIL', name, '\n    ', String(e.message).split('\n').slice(0, 16).join('\n     ')); }
  }
}));
console.log(failed ? `${failed} failed` : 'all passed');
process.exit(failed ? 1 : 0);
