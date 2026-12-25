// Screenshots for review, saved in .review. Usage: node tests/browser/shots.mjs /sign-in /settings:owner /admin:admin
// Signed-in pages need the made-up people from all.mjs, so ask it for them: SHOTS="/settings:rose /admin:admin" node tests/browser/all.mjs
import { mkdirSync } from 'node:fs';
import { browser, noise, open } from './open.mjs';
mkdirSync('.review', { recursive: true });
for (const arg of process.argv.slice(2)) {
  const [path, as] = arg.split(':');
  for (const width of [1440, 390]) {
    const p = await open(path, { width, as, reducedMotion: 'reduce' });
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(Number(process.env.WAIT ?? 300));
    await p.screenshot({ path: `.review/${path.slice(1).replaceAll('/', '-') || 'landing'}${as ? `-${as}` : ''}-${width}.png`, fullPage: path !== '/' });
    await p.close();
  }
}
await browser.close();
if (noise.length) console.log(noise.join('\n'));
