// Every browser test, against the built site and the real server with its own throwaway database.
// Started by: python3 run.py test
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const folder = mkdtempSync(join(tmpdir(), 'browser-tests-'));
const port = await new Promise((ok) => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
const base = `http://localhost:${port}`;
const env = { ...process.env, ENV_FILE: '/dev/null', ANTHROPIC_API_KEY: '', DATABASE_PATH: join(folder, 'app.db'), PORT: String(port), BIND_ADDRESS: '127.0.0.1', PUBLIC_URL: base };
const python = (command, how) => how('../server/.venv/bin/python', ['-m', 'app.cli', command], { cwd: '../server', env, stdio: ['ignore', 'pipe', 'pipe'] });

const made = python('demo', spawnSync);
if (made.status) throw new Error(String(made.stderr));
const server = python('start', spawn);
let log = '';
server.stderr.on('data', (d) => { log += d; });
const stop = () => { server.kill(); rmSync(folder, { recursive: true, force: true }); };
process.on('SIGINT', () => { stop(); process.exit(1); });

let up = false;
for (let i = 0; i < 100 && !up; i++) { up = await fetch(`${base}/health`).then((r) => r.ok, () => false); if (!up) await new Promise((ok) => setTimeout(ok, 100)); }
if (!up) { stop(); throw new Error(`The server did not start.\n${log}`); }

const run = (file) => new Promise((ok) => {
  const from = Date.now();
  let out = '';
  const p = spawn(process.execPath, [`tests/browser/${file}.mjs`], { env: { ...process.env, BASE: base, LOGINS: join(folder, 'demo-logins.txt') } });
  p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; });
  p.on('close', (code) => { console.log(`\n${file} (${((Date.now() - from) / 1000).toFixed(0)} s)\n${out.trim()}`); ok(code); });
});
// The animated landing page gets Chrome to itself. Sharing it makes good pages time out.
const codes = [await run('landing'), ...await Promise.all(['app', 'a11y'].map(run)), await run('contrast')];
const errors = log.split('\n').filter((l) => /ERROR|Traceback/.test(l));
if (errors.length) console.log(`\nThe server reported errors:\n${log}`);
stop();
process.exit(codes.some(Boolean) || errors.length ? 1 : 0);
