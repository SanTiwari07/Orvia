// Screenshots for review. Usage: node tests/browser/shots.mjs [1440|390] [path] [name]
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
const [width = '1440', path = '/', name = 'landing'] = process.argv.slice(2);
const phone = Number(width) < 700;
mkdirSync('.review', { recursive: true });
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: Number(width), height: phone ? 844 : 900 }, deviceScaleFactor: phone ? 2 : 1, hasTouch: phone, isMobile: phone });
p.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log('console:', m.text().slice(0, 300)));
p.on('pageerror', (e) => console.log('error:', e.message));
await p.goto(`${process.env.BASE ?? 'http://localhost:5180'}${path}`);
await p.locator('h1').first().waitFor();
await p.evaluate(() => document.fonts.ready);
await p.waitForTimeout(Number(process.env.WAIT ?? 5200));
await p.screenshot({ path: `.review/${name}-${width}-fold.png` });
await p.screenshot({ path: `.review/${name}-${width}.png`, fullPage: true });
console.log('sideways overflow', await p.evaluate(() => document.documentElement.scrollWidth - innerWidth));
await b.close();
