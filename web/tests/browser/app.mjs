// Signs in and uses the owner's and the platform team's pages. Run by all.mjs, which starts a server for it.
import assert from 'node:assert/strict';
import { logins, open, runAll, signIn } from './open.mjs';

const PAGES = [['/sign-in'], ['/admin/sign-in'], ['/report'], ['/home', 'lake'], ['/home', 'baker'], ['/calls', 'lake'], ['/calls?show=needs', 'lake'], ['/numbers', 'lake'], ['/usage', 'lake'], ['/agents', 'owner'], ['/agents', 'rose'], ['/agents', 'baker'], ['/settings', 'owner'], ['/settings', 'rose'], ['/admin', 'admin'], ['/admin/businesses', 'admin'], ['/admin/reports', 'admin'], ['/admin/calls', 'admin'], ['/admin/calls?show=faults', 'admin'], ['/admin/numbers', 'admin'], ['/admin/usage', 'admin'], ['/admin/history', 'admin']];

await runAll({
  async 'the icon is a real picture at both addresses'() {
    const p = await open('/report');
    for (const [path, type] of [['/favicon.ico', /icon/], ['/icon.svg', /svg/]]) {
      const got = await p.evaluate(async (path) => { const r = await fetch(path); const picture = new Image(); picture.src = path; await picture.decode(); return { type: r.headers.get('content-type'), wide: picture.naturalWidth }; }, path);
      assert.match(got.type, type);
      assert.ok(got.wide >= 16, `${path} is ${got.wide} wide`);
    }
  },
  async 'an owner signs in from the landing page and signs out'() {
    const p = await open('/');
    await p.getByRole('link', { name: 'Sign in' }).click();
    await signIn(p, logins.owner);
    await p.getByRole('heading', { name: /^Good (morning|afternoon|evening)$/ }).waitFor();
    await p.getByRole('link', { name: 'Settings' }).click();
    await p.getByRole('heading', { name: 'Settings' }).waitFor();
    assert.equal(await p.getByLabel('Business name').inputValue(), 'Glow Hair Salon');
    assert.match(await p.locator('main').innerText(), /Demo business[\s\S]*India \(IST\)/);
    await p.getByRole('button', { name: 'Glow Hair Salon' }).click();
    await p.getByRole('menuitem', { name: 'Sign out' }).click();
    await p.getByRole('heading', { name: 'Sign in' }).waitFor();
    await p.goBack();
    await p.goto(new URL('/settings', p.url()).href);
    await p.waitForURL('**/sign-in');
  },
  async 'a wrong password says what to do and keeps the email'() {
    const p = await open('/sign-in');
    await p.getByRole('button', { name: 'Sign in' }).click();
    assert.equal(await p.getByRole('alert').innerText(), 'Enter your email address.');
    assert.equal(await p.evaluate(() => document.activeElement.id), 'email');
    await signIn(p, { ...logins.owner, password: 'not the password' });
    await p.getByText('That email and password don\'t match. Check both and try again.').waitFor();
    assert.equal(await p.getByLabel('Email').inputValue(), logins.owner.email);
    assert.equal(await p.evaluate(() => document.activeElement.id), 'password');
    await p.getByRole('button', { name: 'Show password' }).click();
    assert.equal(await p.locator('#password').getAttribute('type'), 'text');
  },
  async 'the two sides have separate doors'() {
    const p = await open('/admin/sign-in');
    await signIn(p, logins.owner);
    await p.getByText('don\'t match').waitFor();
    const owner = await open('/settings', { as: 'owner' });
    await owner.goto(new URL('/admin', owner.url()).href);
    await owner.waitForURL('**/admin/sign-in');
    const admin = await open('/admin', { as: 'admin' });
    await admin.goto(new URL('/settings', admin.url()).href);
    await admin.waitForURL('**/sign-in');
  },
  async 'a mistake in a form is explained beside the field'() {
    const p = await open('/settings', { as: 'rose', width: 390 });
    await p.getByLabel('Business name').fill('');
    await p.getByRole('button', { name: 'Save changes' }).tap();
    await p.getByText('Enter your business name.').waitFor();
    assert.equal(await p.evaluate(() => document.activeElement.id), 'name');
  },
  async 'the time zone can be chosen by keyboard'() {
    const p = await open('/settings', { as: 'owner' });
    await p.getByRole('combobox', { name: 'Time zone' }).focus();
    await p.keyboard.press('Enter', { delay: 60 });
    await p.getByRole('option', { name: 'India (IST)' }).waitFor();
    await p.keyboard.press('ArrowDown', { delay: 60 });
    await p.keyboard.press('Enter', { delay: 60 });
    assert.match(await p.getByRole('combobox', { name: 'Time zone' }).innerText(), /Dubai/);
  },
  async 'the System page tells the truth about each part'() {
    const p = await open('/admin', { as: 'admin' });
    const rows = await p.locator('section[aria-label=Parts] li').allInnerTexts();
    assert.deepEqual(rows.map((r) => [r.split('\n')[0], /Connected$|Not connected$|Error$/.exec(r.trim())?.[0]]), [['Database', 'Connected'], ['AI model', 'Not connected'], ['Speech', 'Not connected'], ['Twilio', 'Not connected']]);
    assert.match(rows[1], /Add GEMINI_API_KEY to the \.env file/);
    assert.match(rows[2], /Add DEEPGRAM_API_KEY to the \.env file/);
    assert.match(await p.locator('dl').innerText(), /Free AI requests\s+0 of 200[\s\S]*Free Deepgram credit, in total\s+\$0\.00 of \$200\.00/);
    await p.getByRole('button', { name: 'Check again' }).click();
    await p.getByText('Reading and writing normally.').waitFor();
  },
  async 'when the server stops, the page says so and can recover'() {
    const p = await open('/settings', { as: 'owner' });
    await p.route('**/api/**', (r) => r.fulfill({ status: 502, body: 'Bad gateway' }));
    await p.reload();
    await p.getByText('The server isn’t answering properly').waitFor();
    await p.unroute('**/api/**');
    await p.getByRole('button', { name: 'Try again' }).click();
    await p.getByLabel('Business name').waitFor();
  },
  async 'no sideways scrolling, and nothing jumps while loading'() {
    for (const [path, as] of PAGES) {
      const p = await open(path, { as });
      await p.waitForTimeout(300);
      const shift = await p.evaluate(() => new Promise((ok) => { let n = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { n += e.value; })).observe({ type: 'layout-shift', buffered: true }); setTimeout(() => ok(n), 200); }));
      assert.ok(shift < 0.01, `${path} moved by ${shift}`);
      for (const width of [320, 390, 768, 1023, 1024, 1440]) {
        await p.setViewportSize({ width, height: 900 });
        await p.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
        assert.equal(await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), 0, `${path} at ${width}`);
      }
    }
  },
  async 'keyboard users see where they are'() {
    for (const [path, as] of PAGES) {
      const p = await open(path, { as });
      let stops = 0;
      for (let i = 0; i < 14; i++) {
        await p.keyboard.press('Tab');
        const f = await p.evaluate(() => { const e = document.activeElement, s = getComputedStyle(e); return { name: e.id || e.textContent || e.getAttribute('aria-label'), body: e === document.body, ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 }; });
        if (f.body) break;
        assert.ok(f.ring, `${path}: no visible focus on "${f.name}"`);
        stops++;
      }
      assert.ok(stops >= 3, `${path}: only ${stops} stops`);
    }
  },
}, 4);
