// An owner's ordinary day: Home, a call, someone who needs them, their numbers and their usage.
import assert from 'node:assert/strict';
import { open, runAll } from './open.mjs';

const home = { name: /^Good (morning|afternoon|evening)$/ };

await runAll({
  async 'someone who needs the owner is marked as done, and can be brought back'() {
    const p = await open('/home', { as: 'lake' });
    await p.getByRole('heading', { name: 'Needs you (2)' }).waitFor();
    const karan = p.getByRole('listitem').filter({ hasText: 'Karan' });
    assert.match(await karan.innerText(), /\+91 98000 00002[\s\S]*Wants a refund for order 1042[\s\S]*Leo spoke to them/);
    assert.equal(await karan.getByRole('link', { name: 'Call back' }).getAttribute('href'), 'tel:+919800000002');
    await karan.getByRole('button', { name: 'Mark as done' }).click();
    await p.getByRole('heading', { name: 'Needs you (1)' }).waitFor();
    await p.getByText('Karan').waitFor({ state: 'detached' }); // it fades out first
    await p.getByRole('button', { name: 'Undo' }).click();
    await p.getByRole('heading', { name: 'Needs you (2)' }).waitFor();
    await p.getByText('Karan').waitFor();
  },
  async 'a call shows its result first, and the conversation only when asked for'() {
    const p = await open('/calls', { as: 'lake', width: 390 });
    await p.getByRole('link', { name: '+91 98123 45678' }).click();
    await p.getByRole('heading', { name: /^Booked: haircut, Wednesday/ }).waitFor();
    const asked = [];
    p.on('request', (r) => { if (r.url().includes('/conversation')) asked.push(r.url()); });
    assert.equal(await p.getByText('it\'s Riya').count(), 0);
    assert.equal(asked.length, 0);
    await p.getByRole('button', { name: 'See conversation' }).click();
    await p.getByText('A haircut on Wednesday at eleven, it\'s Riya').waitFor();
    assert.equal(asked.length, 1);
    await p.getByRole('link', { name: 'Calls' }).first().click();
    await p.getByRole('heading', { name: 'Calls' }).waitFor();
  },
  async 'calls that need the owner have their own list, which a link can open'() {
    const p = await open('/calls', { as: 'lake' });
    await p.getByRole('radio', { name: 'Needs you (2)' }).click();
    await p.getByText('Priya').waitFor();
    assert.match(p.url(), /show=needs/);
    await p.reload();
    await p.getByText('Priya').waitFor();
    assert.equal(await p.getByRole('table').count(), 0);
  },
  async 'numbers and usage tell the truth, and never show money'() {
    const p = await open('/numbers', { as: 'lake' });
    await p.getByRole('button', { name: 'Get a number' }).click();
    await p.getByText('Phone calls aren\'t connected yet, so there are no numbers to give out.').waitFor();
    await p.getByRole('link', { name: 'Usage' }).click();
    await p.getByRole('heading', { name: 'By week' }).waitFor();
    const words = await p.locator('main').innerText();
    assert.match(words, /This week/);
    assert.match(words, /Together\s+5/);
    assert.doesNotMatch(words, /\$|₹|cost|price|plan/i);
  },
  async 'a demo number is always called made up'() {
    const p = await open('/numbers', { as: 'owner' });
    await p.getByRole('button', { name: 'Get a number' }).click();
    await p.getByText('A made-up demo number. Nobody can really call it.').waitFor();
    await p.getByRole('button', { name: 'Give back' }).click();
    await p.getByRole('dialog').getByRole('button', { name: 'Give it back' }).click();
    await p.getByRole('heading', { name: 'No numbers yet' }).waitFor();
  },
  async 'a business without an agent is asked to do one thing'() {
    const p = await open('/home', { as: 'baker' });
    await p.getByRole('heading', home).waitFor();
    await p.getByRole('heading', { name: 'Hire your first agent' }).waitFor();
    assert.equal(await p.getByRole('heading', { name: 'Today' }).count(), 0);
  },
  async 'the platform team follows a call without reading it, and needs a reason to read it'() {
    const p = await open('/admin/calls', { as: 'admin' });
    const main = p.locator('main');
    assert.doesNotMatch(await main.innerText(), /Riya|98123|Priya/);
    await main.locator('li', { hasText: 'Lakeside Salon' }).filter({ hasText: 'Took a message' }).first().getByRole('link').click();
    await p.getByRole('heading', { name: 'What it tried' }).waitFor();
    assert.doesNotMatch(await main.innerText(), /Priya|98000/);
    await p.getByRole('button', { name: 'Read conversation' }).click();
    const box = p.getByRole('dialog');
    await box.getByLabel('Reason').fill('short');
    await box.getByRole('button', { name: 'Read it' }).click();
    await box.getByRole('alert').waitFor();
    await box.getByLabel('Reason').fill('The owner reported a wrong message');
    await box.getByRole('button', { name: 'Read it' }).click();
    await p.getByText('can someone call me about a colour').first().waitFor();
    await p.getByRole('link', { name: 'History' }).click();
    await p.getByText('The owner reported a wrong message').waitFor();
  },
  async 'costs add up for each business, and low numbers are pointed out'() {
    const p = await open('/admin/usage', { as: 'admin' });
    await p.getByRole('rowheader', { name: 'Lakeside Salon' }).waitFor();
    await p.getByRole('link', { name: 'Numbers' }).click();
    await p.getByText('New agents can’t go live without one.').waitFor();
  },
  async 'an owner checks the number that calls are passed to'() {
    const p = await open('/settings', { as: 'lake', width: 390 });
    const real = await p.evaluate(() => fetch('/api/business').then((r) => r.json()));
    const asked = [];
    await p.route('**/api/business', (r) => (r.request().method() === 'GET' ? r.fulfill({ json: { ...real, is_demo: false, can_check: true } }) : r.abort()));
    await p.route('**/api/business/verify', (r) => { asked.push(r.request().postDataJSON()); return r.fulfill({ json: {} }); });
    await p.route('**/api/business/verify/code', (r) => { const ok = r.request().postDataJSON().code === '123456'; return r.fulfill(ok ? { json: { ...real, is_demo: false, contact_verified: true, can_check: true } } : { status: 422, json: { message: 'That code isn\'t right, or it\'s too old.', fields: { code: 'x' } } }); });
    await p.reload();
    await p.getByRole('button', { name: 'Call with a code' }).tap();
    const box = p.getByLabel('Code from the call');
    await box.fill('000000');
    await box.press('Enter');
    await p.getByText('That code isn\'t right').waitFor();
    if (process.env.SHOTS_OF) await p.screenshot({ path: `${process.env.SHOTS_OF}/check.png`, fullPage: true });
    await box.fill('123456');
    await p.getByRole('button', { name: 'Check code' }).tap();
    await p.getByText('Verified', { exact: true }).waitFor();
    assert.deepEqual(asked, [{ agree: true }]);
  },
  async 'Talk to Maya goes through Twilio once it is set up, and says so when it cannot connect'() {
    const p = await open('/agents', { as: 'lake', permissions: ['microphone'], block: /twilio\.com/ });
    await p.route('**/api/preview', (r) => r.fulfill({ json: { open: true, why: '', practice: false, voice: 'Through Twilio', twilio: true, dictation: false } }));
    await p.route('**/api/calls/token', (r) => r.fulfill({ status: 409, json: { message: 'Calls through Twilio aren\'t set up yet.' } }));
    await p.reload();
    await p.getByRole('button', { name: 'Talk to Maya' }).click();
    await p.getByText('Call from your browser').waitFor();
    if (process.env.SHOTS_OF) await p.screenshot({ path: `${process.env.SHOTS_OF}/twilio.png` });
    await p.getByRole('button', { name: 'Start call' }).click();
    await p.getByRole('dialog').getByRole('heading', { name: 'Calls through Twilio aren\'t set up yet.' }).waitFor();
    await p.getByRole('button', { name: 'Call again' }).waitFor();
  },
}, 3);
