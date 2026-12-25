// Screenshots for review, saved in .review. Usage: node tests/browser/shots.mjs /sign-in /settings:owner /admin:admin
// WIDTHS=320,1440 chooses the widths. Anything wider than the screen is listed.
// Signed-in pages need the made-up people from all.mjs, so ask it for them: SHOTS="/settings:rose /admin:admin" node tests/browser/all.mjs
import { mkdirSync } from 'node:fs';
import { browser, noise, open } from './open.mjs';
mkdirSync('.review', { recursive: true });
for (const arg of process.argv.slice(2)) {
  const [path, as] = arg.split(':');
  for (const width of (process.env.WIDTHS ?? '1440,390').split(',').map(Number)) {
    const p = await open(path, { width, as, reducedMotion: 'reduce' });
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(Number(process.env.WAIT ?? 300));
    const wide = await p.evaluate(() => [...document.querySelectorAll('body *')].filter((e) => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1).map((e) => `${e.tagName.toLowerCase()}.${String(e.className).slice(0, 60)} "${e.textContent.slice(0, 30)}" ends at ${Math.round(e.getBoundingClientRect().right)}`));
    if (wide.length) console.log(`${path} ${width} is too wide:\n  ${wide.slice(0, 8).join('\n  ')}`);
    await p.screenshot({ path: `.review/${path.slice(1).replaceAll('/', '-') || 'landing'}${as ? `-${as}` : ''}-${width}.png`, fullPage: path !== '/' });
    await p.close();
  }
}
await browser.close();
if (noise.length) console.log(noise.join('\n'));
