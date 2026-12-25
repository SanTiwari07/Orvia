// Every browser test, against the built site and the real server with its own throwaway database.
// Started by: python3 run.py test. To run only some parts: node tests/browser/all.mjs app trust
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { PYTHON, REMOVE } from './machine.mjs';

const folder = mkdtempSync(join(tmpdir(), 'browser-tests-'));
const port = await new Promise((ok) => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
const base = `http://localhost:${port}`;
const env = { ...process.env, ENV_FILE: '/dev/null', ANTHROPIC_API_KEY: '', GEMINI_API_KEY: '', DEEPGRAM_API_KEY: '', DATABASE_PATH: join(folder, 'app.db'), PORT: String(port), BIND_ADDRESS: '127.0.0.1', PUBLIC_URL: base };
const python = (command, how) => how(PYTHON, ['-m', 'app.cli', command], { cwd: '../server', env, stdio: ['ignore', 'pipe', 'pipe'] });

const made = python('demo', spawnSync);
if (made.status) throw new Error(String(made.stderr));
const world = spawnSync(PYTHON, ['../web/tests/browser/world.py'], { cwd: '../server', env: { ...env, PYTHONPATH: '.' } });
if (world.status) throw new Error(String(world.stderr));

// Everyone signs in once here, because a code from the authenticator app works only once.
const { password, ...others } = JSON.parse(world.stdout);
const logins = { ...Object.fromEntries(readFileSync(join(folder, 'demo-logins.txt'), 'utf8').split(/\r?\n/).filter((l) => /^(Owner|Admin)/.test(l)).map((l) => { const [who, , email, password] = l.trim().split(/\s+/); return [who.toLowerCase(), { email, password }]; })),
  ...Object.fromEntries(Object.entries(others).map(([who, email]) => [who, { email, password }])) };
const server = python('start', spawn);
server.stdout.resume(); // nobody reads it, and a full pipe would stop the server
let log = '';
server.stderr.on('data', (d) => { log += d; });
const stop = () => { server.kill(); rmSync(folder, REMOVE); };
process.on('SIGINT', () => { stop(); process.exit(1); });

// Made before the first request. Making it stops this program for a moment, and the server may close a waiting connection meanwhile.
const code = String(python('demo-code', spawnSync).stdout).trim();
let up = false;
for (let i = 0; i < 600 && !up; i++) { up = await fetch(`${base}/health`).then((r) => r.ok, () => false); if (!up) await new Promise((ok) => setTimeout(ok, 100)); }
if (!up) { stop(); throw new Error(`The server did not start.\n${log}`); }

const sessions = {};
for (const [who, login] of Object.entries(logins).sort(([a], [b]) => (b === 'admin') - (a === 'admin'))) { // the admin first, while the code is fresh
  const answer = await fetch(`${base}${who === 'admin' ? '/admin' : ''}/api/sign-in`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...login, code: who === 'admin' ? code : '' }) });
  if (!answer.ok) { stop(); throw new Error(`${who} could not sign in: ${await answer.text()}`); }
  const [, name, value] = /^(\w+)=([^;]+)/.exec(answer.headers.get('set-cookie'));
  sessions[who] = { cookies: [{ name, value, domain: 'localhost', path: who === 'admin' ? '/admin' : '/', expires: -1, httpOnly: true, secure: false, sameSite: 'Lax' }], origins: [] };
}
writeFileSync(join(folder, 'people.json'), JSON.stringify({ logins, sessions }));

const run = (file, ...args) => new Promise((ok) => {
  const from = Date.now();
  let out = '';
  const p = spawn(process.execPath, [`tests/browser/${file}.mjs`, ...args], { env: { ...env, BASE: base, PEOPLE: join(folder, 'people.json') } });
  p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; });
  p.on('close', (code) => { console.log(`\n${file} (${((Date.now() - from) / 1000).toFixed(0)} s)\n${out.trim()}`); ok(code); });
});
if (process.env.SHOTS) { const code = await run('shots', ...process.env.SHOTS.split(' ')); stop(); process.exit(code); }
// The animated landing page gets Chrome to itself. Sharing it makes good pages time out. So do the calls, which are about timing.
const asked = process.argv.slice(2);
const codes = [];
for (const group of [['landing'], ['app', 'a11y'], ['trust', 'contrast', 'days'], ['hire'], ['call']]) codes.push(...await Promise.all(group.filter((f) => !asked.length || asked.includes(f)).map((f) => run(f))));
const errors = log.split('\n').filter((l) => /ERROR|Traceback/.test(l));
if (errors.length) console.log(`\nThe server reported errors:\n${log}`);
stop();
process.exit(codes.some(Boolean) || errors.length ? 1 : 0);
