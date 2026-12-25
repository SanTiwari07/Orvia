// Uses the landing page like a visitor would. Usage: node tests/browser/landing.mjs, or with part of a name to run only those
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
  async 'every button on the card can be clicked, however the card is tilted'() {
    const p = await openCall();
    for (const [x, y] of [[5, 95], [1435, 95], [5, 895], [1435, 895]]) {
      await p.mouse.move(x, y);
      await p.waitForTimeout(900); // the card leans towards the pointer
      const missed = await p.evaluate(() => [...document.querySelectorAll('.call-card button')].filter((b) => { const r = b.getBoundingClientRect(); return [0.2, 0.5, 0.8].some((k) => !b.contains(document.elementFromPoint(r.left + r.width * k, r.top + r.height / 2))); }).map((b) => b.getAttribute('aria-label')));
      assert.deepEqual(missed, [], `pointer at ${x}, ${y}`);
    }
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
      // Wait until the page stands still, as a visitor would have to before reaching the next button. Chrome drops a scroll that starts while another one ends.
      await p.evaluate(() => new Promise((ok) => { let at = -1; const id = setInterval(() => { if (scrollY === at) { clearInterval(id); ok(); } at = scrollY; }, 120); }));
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
    await all[0].locator('p').waitFor({ state: 'hidden', timeout: 3000 }); // it folds away first
  },
  async 'questions grow and fold smoothly, and at once for people who ask for less motion'() {
    // The height of the first answer on every frame. Animations run ten times slower, so a busy computer still sees plenty of frames.
    const heights = async (p) => {
      const chrome = await p.context().newCDPSession(p);
      await chrome.send('Animation.enable');
      await chrome.send('Animation.setPlaybackRate', { playbackRate: 0.1 });
      return p.locator('details').first().evaluate((d) => new Promise((ok) => { const seen = []; d.querySelector('summary').click(); const from = performance.now(); requestAnimationFrame(function look() { seen.push(Math.round(d.getBoundingClientRect().height)); if (performance.now() - from > 3600) ok(seen); else requestAnimationFrame(look); }); }));
    };
    const between = (h) => new Set(h.filter((y) => y > Math.min(h[0], h.at(-1)) + 2 && y < Math.max(h[0], h.at(-1)) - 2)).size;
    const p = await open();
    await p.locator('#questions').scrollIntoViewIfNeeded();
    const [opening, closing] = [await heights(p), await heights(p)];
    assert.ok(between(opening) >= 3 && between(closing) >= 3, `${opening}\n${closing}`);
    assert.equal(closing.at(-1) < opening.at(-1), true);
    const calm = await open('/', { reducedMotion: 'reduce' });
    assert.equal(between(await heights(calm)), 0);
  },
  async 'words stay easy to read while the ribbon passes behind them'() {
    const low = [];
    for (const [width, stops] of [[390, 18], [820, 10], [1440, 16]]) {
      const p = await open('/', { width, deviceScaleFactor: 1 });
      await p.waitForFunction(() => document.documentElement.dataset.ribbon3d === 'on', null, { timeout: 20000 });
      await p.getByRole('button', { name: 'Skip to the result' }).evaluate((e) => e.click());
      await p.evaluate(() => document.querySelectorAll('[data-reveal]').forEach((e) => { e.dataset.seen = 'already'; }));
      await p.waitForTimeout(2200);
      await p.evaluate(() => document.querySelectorAll('main *').forEach((e) => { e.dataset.ink = getComputedStyle(e).color; }));
      await p.addStyleTag({ content: 'main * { color: transparent !important; transition: none !important; }' });
      for (let i = 0; i < stops; i++) {
        await p.evaluate((k) => scrollTo({ top: k * (document.documentElement.scrollHeight - innerHeight), behavior: 'instant' }), i / (stops - 1));
        await p.waitForTimeout(170); // caught on the way between shapes, not only when they have settled
        const shot = (await p.screenshot({ type: 'jpeg', quality: 92 })).toString('base64');
        low.push(...await p.evaluate(async ({ shot, width }) => {
          const img = new Image(); img.src = `data:image/jpeg;base64,${shot}`; await img.decode();
          const g = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height }).getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
          const lum = (c) => c.map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
          const out = [];
          const walk = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_TEXT);
          while (walk.nextNode()) {
            const of = walk.currentNode.parentElement;
            if (!walk.currentNode.textContent.trim() || of.closest('.btn, .sr-only, .control, .sheet, .slip') || !of.checkVisibility()) continue;
            const ink = lum(of.dataset.ink.match(/[\d.]+/g).slice(0, 3).map(Number));
            const range = document.createRange(); range.selectNodeContents(walk.currentNode);
            for (const r of range.getClientRects()) {
              if (r.top < 90 || r.bottom > innerHeight || r.width < 3 || r.left < 0 || r.right > innerWidth) continue;
              const d = g.getImageData(Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.max(1, Math.round(r.height))).data;
              const all = []; for (let j = 0; j < d.length; j += 4 * 17) { const bg = lum([d[j], d[j + 1], d[j + 2]]); all.push((Math.max(bg, ink) + 0.05) / (Math.min(bg, ink) + 0.05)); }
              const worst = all.sort((a, b) => a - b)[Math.floor(all.length * 0.02)];
              if (worst < 4.5) out.push(`${width} at ${Math.round(scrollY)}: ${worst.toFixed(2)} "${walk.currentNode.textContent.slice(0, 40)}"`);
            }
          }
          return out;
        }, { shot, width }));
      }
      await p.close();
    }
    assert.deepEqual(low, []);
  },
  async 'sections arrive once, and nothing is left hidden'() {
    const p = await open();
    const hidden = () => p.evaluate(() => [...document.querySelectorAll('[data-reveal], .step-words, .step-sheet')].filter((e) => getComputedStyle(e).opacity !== '1').length);
    assert.ok(await hidden() > 5, 'nothing was waiting');
    await p.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })); // jump, as the End key does
    await p.waitForFunction(() => [...document.querySelectorAll('[data-reveal]:not(html)')].every((e) => 'seen' in e.dataset), null, { timeout: 5000 });
    await p.waitForTimeout(1500);
    assert.equal(await hidden(), 0);
    const calm = await open('/', { reducedMotion: 'reduce' });
    assert.equal(await calm.evaluate(() => [...document.querySelectorAll('[data-reveal], .step-words, .step-sheet, .hero-words > *')].filter((e) => getComputedStyle(e).opacity !== '1').length), 0);
  },
  async 'the logo is drawn once per visit, within 1.2 seconds'() {
    const p = await open('/', { reducedMotion: 'no-preference' });
    // Timed the moment the logo appears, because on a busy computer the drawing can be over before a test gets to look.
    await p.addInitScript(() => new MutationObserver((_, watch) => {
      const parts = document.getAnimations().filter((a) => /^(ribbon|star)$/.test(a.animationName));
      if (parts.length) { window.drawnIn = Math.max(...parts.map((a) => a.effect.getComputedTiming().endTime)); watch.disconnect(); }
    }).observe(document, { childList: true, subtree: true }));
    await p.evaluate(() => sessionStorage.clear()); // a new visit
    await p.reload();
    await p.locator('h1').waitFor();
    const ms = await p.evaluate(() => window.drawnIn);
    assert.ok(ms > 0 && ms <= 1200, `${ms} ms`);
    await p.waitForFunction(() => !document.querySelector('.logo-ribbon'));
    await p.reload();
    await p.locator('h1').waitFor();
    assert.equal(await p.locator('.logo-ribbon').count(), 0);
  },
  async 'going to another page and back does not draw the logo again'() {
    const p = await open();
    await p.evaluate(() => sessionStorage.clear()); // a new visit
    await p.reload();
    await p.locator('.logo-ribbon').first().waitFor({ state: 'attached' });
    await p.getByRole('link', { name: 'Sign in' }).first().click();
    await p.getByRole('heading', { name: 'Sign in' }).waitFor();
    await p.getByRole('link', { name: /home/ }).click();
    await p.locator('.call-card').waitFor();
    assert.equal(await p.locator('.logo-ribbon').count(), 0);
  },
  async 'each step acts out its example once, and ends complete'() {
    const p = await open();
    const waiting = (i) => p.evaluate((i) => [...document.querySelectorAll('.step-sheet')][i].querySelectorAll('[style*="opacity: 0"]:not([data-passing])').length, i);
    for (let i = 0; i < 4; i++) {
      const sheet = p.locator('.step-sheet').nth(i);
      if (i !== 2) assert.ok(await waiting(i) > 0, `step ${i + 1} was over before anyone saw it`);
      const words = await sheet.innerText();
      await sheet.evaluate((e) => e.scrollIntoView({ block: 'center', behavior: 'instant' }));
      await p.waitForFunction((i) => { const s = [...document.querySelectorAll('.step-sheet')][i]; return [...s.querySelectorAll('[style*="opacity"]')].every((e) => getComputedStyle(e).opacity === ('passing' in e.dataset ? '0' : '1')) && [...s.querySelectorAll('[style*="transform"]')].every((e) => !e.style.transform || e.style.transform === 'none' || e.style.transform === 'rotateY(180deg)'); }, i, { timeout: 9000 });
      assert.equal(await sheet.innerText(), words); // the words were there all along
    }
    assert.match(await p.locator('.step-sheet').nth(3).innerText(), /Priya[\s\S]*Riya[\s\S]*Unknown/);
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(300);
    assert.equal(await waiting(0), 0, 'it started over');
    const calm = await open('/', { reducedMotion: 'reduce' });
    await calm.waitForFunction(() => !document.querySelector('.step-sheet [style*="opacity: 0"]:not([data-passing])'), null, { timeout: 5000 });
  },
  async 'if the animations cannot be loaded, everything can still be read'() {
    const p = await open('/', { block: '**/features-*.js' });
    await p.waitForFunction(() => 'still' in document.documentElement.dataset, null, { timeout: 5000 });
    assert.equal(await p.evaluate(() => [...document.querySelectorAll('.step-sheet *')].filter((e) => getComputedStyle(e).opacity !== '1').length), 0);
    await p.getByRole('link', { name: 'Sign in' }).first().click();
    await p.getByRole('heading', { name: 'Sign in' }).waitFor();
    assert.equal(await p.locator('h1').evaluate((e) => { for (let o = e; o; o = o.parentElement) if (getComputedStyle(o).opacity !== '1') return false; return true; }), true);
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
  async 'leaving while the 3D is still being prepared does no harm'() {
    const p = await open('/', { reducedMotion: 'reduce' }); // no 3D yet
    // Goes to the sign-in page right after the first material starts to be prepared. An error would fail the whole run.
    await p.addInitScript(() => {
      const link = WebGL2RenderingContext.prototype.linkProgram;
      let left = false;
      WebGL2RenderingContext.prototype.linkProgram = function (program) {
        link.call(this, program);
        if (left) return;
        left = true;
        setTimeout(() => { window.leftWhile = document.documentElement.dataset.ribbon3d; document.querySelector('header a[href="/sign-in"]').click(); });
      };
    });
    await p.emulateMedia({ reducedMotion: 'no-preference' });
    await p.reload();
    await p.waitForURL('**/sign-in');
    assert.equal(await p.evaluate(() => window.leftWhile), 'waiting');
    await p.waitForTimeout(1500);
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

// The full call takes 30 seconds, so it starts first and the rest run beside it. Three at a time, because every
// page draws in 3D, and more than that leaves each one waiting for the graphics chip.
await runAll(Object.fromEntries(Object.entries(tests).filter(([name]) => name.includes(process.argv[2] ?? '')).sort(([a], [b]) => b.startsWith('Tuesday') - a.startsWith('Tuesday'))), 3);
