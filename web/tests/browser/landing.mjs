// Uses the landing page like a visitor would. Usage: node tests/browser/landing.mjs
import assert from 'node:assert/strict';
import { open, runAll } from './open.mjs';

const clock = (p) => p.locator('.call-card .tabular-nums').innerText();
const slip = (p) => p.locator('.slip').innerText();
/** Resizes, then waits until the browser has drawn the page at the new width. */
const resize = async (p, width) => {
  await p.setViewportSize({ width, height: 900 });
  await p.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
};
/** The call sits below the first screen and starts when it can be seen. */
const openCall = async (options) => { const p = await open('/', options); await p.locator('.call-card').scrollIntoViewIfNeeded(); return p; };
const inView = (p, sel) => p.locator(sel).evaluate((e) => { const r = e.getBoundingClientRect(); return r.top < innerHeight * 0.6 && r.bottom > 0; });

const tests = {
  async 'the call plays by itself, and pause really pauses'() {
    const p = await openCall();
    await p.getByRole('button', { name: 'Pause', exact: true }).waitFor();
    await p.waitForFunction(() => document.querySelector('.call-card').textContent.includes('AI assistant'), null, { timeout: 12000 });
    await p.getByRole('button', { name: 'Pause', exact: true }).click();
    const before = await p.locator('.call-card').innerText();
    await p.waitForTimeout(1200);
    assert.equal(await p.locator('.call-card').innerText(), before);
    await p.getByRole('button', { name: 'Play', exact: true }).click();
    await p.waitForFunction((t) => document.querySelector('.call-card').innerText !== t, before);
  },
  async 'skip shows the result, play again starts over'() {
    const p = await openCall();
    await p.getByRole('button', { name: 'Skip to the result' }).click();
    assert.match(await slip(p), /Friday, 11 am\s+Booked/);
    assert.match(await p.locator('.call-card').innerText(), /One booking saved/);
    await p.getByRole('button', { name: 'Play again' }).click();
    assert.match(await slip(p), /Listening/);
    assert.equal(await clock(p), '00:00');
  },
  async 'Tuesday is dropped, then only Friday is booked'() {
    const p = await openCall();
    const seen = [];
    for (const want of [/Tuesday\s+Checking/, /Tuesday\s+Request dropped/, /Friday\s+Checking/, /Friday, 11 am\s+Waiting/, /Friday, 11 am\s+Booked/]) {
      await p.waitForFunction((s) => new RegExp(s).test(document.querySelector('.slip').innerText), want.source, { timeout: 25000, polling: 100 });
      seen.push(await slip(p));
    }
    assert.equal(seen.length, 5);
  },
  async 'the call waits while it is off screen'() {
    const p = await openCall();
    await p.waitForFunction(() => document.querySelector('.tabular-nums').textContent === '00:01', null, { timeout: 12000 });
    await p.locator('#questions').scrollIntoViewIfNeeded();
    await p.waitForTimeout(700);
    const at = await clock(p);
    await p.waitForTimeout(1500);
    assert.equal(await clock(p), at);
  },
  async 'every "watch" button brings the card into view and restarts it'() {
    const p = await open();
    for (const [i, b] of (await p.getByRole('button', { name: /^Watch the demo/ }).all()).entries()) {
      await p.getByRole('button', { name: 'Skip to the result' }).evaluate((e) => e.click());
      await b.click();
      await p.waitForFunction(() => { const r = document.querySelector('.call-card').getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight + 40; }, null, { timeout: 5000 });
      assert.match(await slip(p), /Listening/, `button ${i}`);
    }
  },
  async 'menu links go to their sections and mark the current one'() {
    const p = await open();
    for (const [name, id] of [['How it works', '#how'], ['Safety checks', '#safety'], ['Questions', '#questions'], ['Home', '#top']]) {
      await p.getByRole('navigation', { name: 'Main' }).getByRole('link', { name }).click();
      await p.waitForFunction((n) => document.querySelector('nav[aria-label=Main] [aria-current]')?.textContent === n, name, { timeout: 4000 });
      assert.ok(await inView(p, id), name);
    }
  },
  async 'the phone menu opens, goes somewhere and closes'() {
    const p = await open('/', { width: 390 });
    await p.getByRole('button', { name: 'Menu', exact: true }).tap();
    await p.getByRole('dialog').getByRole('link', { name: 'Safety checks' }).tap();
    await p.getByRole('dialog').waitFor({ state: 'detached' });
    await p.waitForTimeout(900);
    assert.ok(await inView(p, '#safety'));
  },
  async 'version 1 is blocked and version 2 is ready, by keyboard too'() {
    const p = await open();
    const box = p.locator('#safety');
    assert.match(await box.innerText(), /Can’t go live/);
    await box.getByRole('radio', { name: 'Version 1' }).focus();
    await p.keyboard.press('ArrowRight', { delay: 60 }); // held briefly, as a person would
    assert.match(await box.innerText(), /Ready to go live/);
    assert.doesNotMatch(await box.innerText(), /Failed/);
  },
  async 'questions open and close'() {
    const p = await open();
    const all = await p.locator('details').all();
    for (const d of all) { await d.locator('summary').click(); assert.ok(await d.locator('p').isVisible()); }
    await all[0].locator('summary').click();
    assert.equal(await all[0].locator('p').isVisible(), false);
  },
  async 'the logo is drawn once per visit, within 1.2 seconds'() {
    const p = await open('/', { reducedMotion: 'no-preference' });
    const ms = await p.evaluate(() => Math.max(...document.getAnimations().filter((a) => /ribbon|star/.test(a.animationName)).map((a) => a.effect.getComputedTiming().endTime)));
    assert.ok(ms > 0 && ms <= 1200, `${ms} ms`);
    await p.waitForFunction(() => !document.querySelector('.logo-ribbon'));
    await p.reload();
    await p.locator('h1').waitFor();
    assert.equal(await p.locator('.logo-ribbon').count(), 0);
  },
  async 'less motion: nothing plays or turns until asked'() {
    const p = await open('/', { reducedMotion: 'reduce' });
    assert.equal(await p.locator('.logo-ribbon').count(), 0);
    assert.match(await slip(p), /Booked/);
    assert.equal(await p.locator('.card-turn').evaluate((e) => getComputedStyle(e).transform), 'none');
    // The still picture takes the place of the 3D layer.
    await p.waitForFunction(() => document.documentElement.dataset.ribbon3d === 'off' && getComputedStyle(document.querySelector('.poster')).opacity === '1');
    await p.waitForTimeout(1800);
    await p.getByRole('button', { name: 'Play again' }).click();
    await p.waitForFunction(() => /Maya, the/.test(document.querySelector('.call-card').textContent), null, { timeout: 8000 });
  },
  async 'keyboard users see where they are'() {
    const p = await open();
    for (let i = 0; i < 26; i++) {
      await p.keyboard.press('Tab');
      const f = await p.evaluate(() => { const e = document.activeElement; const s = getComputedStyle(e); const r = e.getBoundingClientRect(); return { name: e.textContent || e.getAttribute('aria-label'), body: e === document.body, ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2, size: r.width > 0 && r.height > 0 }; });
      if (f.body) break;
      assert.ok(f.ring && f.size, `no visible focus on "${f.name}"`);
    }
  },
  async 'nothing jumps while loading or playing'() {
    for (const width of [1440, 390]) {
      const p = await open('/', { width });
      await p.waitForTimeout(6000);
      const shift = await p.evaluate(() => new Promise((ok) => { let n = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { n += e.value; })).observe({ type: 'layout-shift', buffered: true }); setTimeout(() => ok(n), 200); }));
      assert.ok(shift < 0.01, `${width}: ${shift}`);
    }
  },
  async 'no sideways scrolling from 320 to 1920 pixels'() {
    const p = await open();
    for (const width of [320, 360, 390, 430, 600, 768, 820, 1023, 1024, 1180, 1280, 1440, 1920]) {
      await resize(p, width);
      const over = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      assert.equal(over, 0, `${width}`);
    }
  },
  async 'nothing in the hero is cut off or covered from 320 to 1920 pixels'() {
    const widths = [320, 360, 390, 768, 820, 1023, 1024, 1100, 1199, 1200, 1279, 1280, 1366, 1399, 1400, 1440, 1920];
    const wrong = [];
    // A fresh page for each width, as a visitor would get.
    await Promise.all([1, 2].map(async () => {
      while (widths.length) {
        const width = widths.shift();
        const p = await open('/', { width, reducedMotion: 'reduce', isMobile: false, hasTouch: false, deviceScaleFactor: 1 });
        wrong.push(...await p.evaluate((width) => {
          const box = (e) => e.getBoundingClientRect();
          const at = (s) => box(document.querySelector(s));
          const out = [];
          const slip = at('.slip'), card = at('.call-card'), symbol = at('.rings');
          if (slip.right > width || slip.left < 0) out.push(`${width}: chip cut off`);
          if (card.left < 0 || card.right > width) out.push(`${width}: card cut off`);
          if (slip.left < symbol.right && slip.top < symbol.bottom && slip.bottom > symbol.top) out.push(`${width}: chip covers the symbol`);
          // Shapes and side waveforms must never sit on top of the words.
          const words = document.querySelector('.hero-title').parentElement;
          const walk = document.createTreeWalker(words, NodeFilter.SHOW_TEXT);
          while (walk.nextNode()) {
            const range = document.createRange(); range.selectNodeContents(walk.currentNode);
            for (const r of range.getClientRects()) {
              if (r.width < 4) continue;
              const y = r.top + r.height / 2;
              if (y > innerHeight) continue;
              for (const x of [r.left + 3, r.right - 3]) if (!words.contains(document.elementFromPoint(x, y))) { out.push(`${width}: something covers "${walk.currentNode.textContent.slice(0, 24)}"`); break; }
            }
          }
          return out;
        }, width));
        await p.close();
      }
    }));
    assert.deepEqual(wrong, []);
  },
  async 'the 3D layer starts, never takes a click, and is cleaned up'() {
    const p = await open();
    await p.waitForFunction(() => document.documentElement.dataset.ribbon3d === 'on', null, { timeout: 20000 });
    assert.equal(await p.evaluate(() => document.elementFromPoint(innerWidth - 200, innerHeight / 2).tagName !== 'CANVAS'), true);
    await p.getByRole('link', { name: 'Sign in' }).first().click();
    await p.locator('.ribbon-canvas').waitFor({ state: 'detached' });
    assert.equal(await p.locator('html').getAttribute('data-ribbon3d'), null);
  },
  async 'without WebGL the page still works and shows the still picture'() {
    const p = await open('/', { noWebGL: true });
    await p.waitForFunction(() => document.documentElement.dataset.ribbon3d === 'off');
    assert.equal(await p.locator('.poster').evaluate((e) => getComputedStyle(e).opacity), '1');
    await p.getByRole('button', { name: 'Watch the demo call' }).first().click();
    await p.waitForFunction(() => { const r = document.querySelector('.call-card').getBoundingClientRect(); return r.top > 0 && r.top < innerHeight / 2; });
  },
  async 'a wrong address offers a way back'() {
    const p = await open('/nothing-here');
    await p.getByRole('link', { name: 'Go to the home page' }).click();
    await p.locator('.call-card').waitFor();
  },
};

// The full call takes 30 seconds, so it starts first and the rest run beside it.
await runAll(Object.fromEntries(Object.entries(tests).sort(([a], [b]) => b.startsWith('Tuesday') - a.startsWith('Tuesday'))), 5);
