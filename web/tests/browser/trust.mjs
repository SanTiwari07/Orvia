// Security and trust on screen: approvals, suspensions, reports, history, deleting data and what a demo account may not do.
import assert from 'node:assert/strict';
import { adminCode, logins, open, runAll, signIn } from './open.mjs';

const row = (p, name) => p.getByRole('listitem').filter({ has: p.getByRole('heading', { name }) });

await runAll({
  async 'an admin needs a password and a code'() {
    const p = await open('/admin/sign-in');
    assert.equal(await p.getByLabel('Six-digit code').count(), 0);
    await signIn(p, logins.admin);
    const code = p.getByLabel('Six-digit code');
    await code.waitFor();
    assert.equal(await p.evaluate(() => document.activeElement.id), 'code');
    assert.equal(await p.getByRole('alert').count(), 0); // being asked for a code is not a mistake
    assert.equal(await code.getAttribute('autocomplete'), 'one-time-code');
    await code.fill('000000');
    await p.keyboard.press('Enter');
    await p.getByText('That code isn\'t right').waitFor();
    await code.fill(await adminCode());
    await p.keyboard.press('Enter');
    await p.getByRole('heading', { name: 'System' }).waitFor();
  },
  async 'an admin approves a business after seeing who it is'() {
    const p = await open('/admin/businesses', { as: 'admin' });
    const first = await p.getByRole('region', { name: 'All businesses' }).getByRole('listitem').first().innerText();
    assert.match(first, /Waiting for approval|New name to check/); // the ones that need a decision come first
    assert.match(await row(p, 'City Bank Helpline').innerText(), /bank/i);
    const bakery = row(p, 'New Bakery');
    assert.match(await bakery.innerText(), /baker@example\.com/);
    await bakery.getByRole('button', { name: 'Approve' }).click();
    await p.getByRole('dialog').getByRole('button', { name: 'Approve New Bakery' }).click();
    await bakery.getByText('Approved', { exact: true }).waitFor();
  },
  async 'suspending needs a reason, says what it does and shows the reason afterwards'() {
    const p = await open('/admin/businesses', { as: 'admin' });
    const taxis = row(p, 'Night Owl Taxis');
    await taxis.getByRole('button', { name: 'Suspend' }).click();
    const box = p.getByRole('dialog');
    assert.match(await box.innerText(), /signed out[\s\S]*calls/i);
    await box.getByRole('button', { name: 'Suspend Night Owl Taxis' }).click();
    await box.getByRole('alert').waitFor();
    assert.equal(await p.evaluate(() => document.activeElement.id), 'reason');
    await box.getByLabel('Reason').fill('Asked callers for bank codes');
    await box.getByRole('button', { name: 'Suspend Night Owl Taxis' }).click();
    await taxis.getByText('Suspended', { exact: true }).waitFor();
    assert.match(await taxis.innerText(), /Asked callers for bank codes/);
    const h = await open('/admin/history', { as: 'admin' });
    assert.match(await h.locator('main').innerText(), /Business suspended[\s\S]*Asked callers for bank codes/);
  },
  async 'an unclear job waits for a person, with its words and the reason'() {
    const p = await open('/admin/businesses', { as: 'admin', width: 390 });
    const jobs = p.getByRole('region', { name: 'Jobs to check' });
    assert.match(await jobs.innerText(), /Leo[\s\S]*Corner Clinic[\s\S]*Never ask for an OTP unless they are new[\s\S]*isn't clear/);
    await jobs.getByRole('button', { name: 'Refuse' }).tap();
    await p.getByRole('dialog').getByLabel('Reason').fill('New callers must not be asked either');
    await p.getByRole('dialog').getByRole('button', { name: 'Refuse these words' }).tap();
    await jobs.waitFor({ state: 'detached' });
  },
  async 'a visitor reports an agent, and an admin reads and closes it'() {
    const p = await open('/', { width: 390 });
    await p.getByRole('link', { name: 'Report an agent' }).tap();
    await p.getByRole('heading', { name: 'Report an agent' }).waitFor();
    await p.getByRole('button', { name: 'Send report' }).tap();
    await p.getByText('Enter a name or a phone number.').waitFor();
    assert.equal(await p.evaluate(() => document.activeElement.id), 'about');
    await p.getByLabel('Which business or number').fill('Rose Street Salon');
    await p.getByLabel('It pretended to be someone else').check();
    await p.getByLabel('What happened').fill('It said it was from my bank.');
    await p.getByRole('button', { name: 'Send report' }).tap();
    await p.getByRole('heading', { name: 'Thank you' }).waitFor();
    assert.equal(await p.evaluate(() => document.activeElement.tagName), 'H1');

    const a = await open('/admin/reports', { as: 'admin' });
    const mine = a.getByRole('listitem').filter({ hasText: 'It said it was from my bank.' });
    assert.match(await mine.innerText(), /Rose Street Salon[\s\S]*Pretended to be someone else/);
    await mine.getByRole('button', { name: 'Close' }).click();
    await a.getByRole('dialog').getByLabel('What you found').fill('Listened to the call, it was fine');
    await a.getByRole('dialog').getByRole('button', { name: 'Close report' }).click();
    await mine.getByText('Listened to the call, it was fine').waitFor();
  },
  async 'a new business is told it is waiting'() {
    const studio = await open('/settings', { as: 'studio' });
    assert.match(await studio.locator('main').innerText(), /Our team is checking your business[\s\S]*Waiting for approval/);
  },
  async 'a new name waits for an admin while the old one keeps answering'() {
    const p = await open('/settings', { as: 'harbour' });
    const name = p.getByLabel('Business name');
    assert.match(await p.locator('main').innerText(), /Approved/);
    await name.fill('Harbour Bank');
    await p.getByText('Our team checks a new name first. Until then, agents keep answering as Harbour Cafe.').waitFor();
    await p.getByRole('button', { name: 'Save changes' }).click();
    await p.getByText('Waiting for our team to approve this name. Until then, agents keep answering as Harbour Cafe.').waitFor();
    await p.reload();
    await p.getByText('Waiting for our team to approve this name.').waitFor();
    assert.equal(await name.inputValue(), 'Harbour Bank');
    assert.match(await p.getByRole('banner').innerText(), /Harbour Cafe/);

    const a = await open('/admin/businesses', { as: 'admin', width: 390 });
    const cafe = row(a, 'Harbour Cafe');
    assert.match(await cafe.innerText(), /Wants the name Harbour Bank[\s\S]*contains "bank"[\s\S]*New name to check/i);
    await cafe.getByRole('button', { name: 'Refuse name' }).tap();
    await a.getByRole('dialog').getByLabel('Reason').fill('A cafe can’t be called a bank');
    await a.getByRole('dialog').getByRole('button', { name: 'Refuse this name' }).tap();
    await cafe.getByText('New name to check').waitFor({ state: 'detached' });
    await p.reload();
    await p.getByText('We couldn’t approve the last name you asked for: A cafe can’t be called a bank').waitFor();
    assert.equal(await name.inputValue(), 'Harbour Cafe');

    await name.fill('Harbour Kitchen');
    await p.getByRole('button', { name: 'Save changes' }).click();
    await p.getByText('Waiting for our team to approve this name.').waitFor();
    await a.reload();
    await cafe.getByRole('button', { name: 'Approve name' }).tap();
    await a.getByRole('dialog').getByRole('button', { name: 'Approve this name' }).tap();
    await row(a, 'Harbour Kitchen').waitFor();
    await p.reload();
    assert.equal(await name.inputValue(), 'Harbour Kitchen');
    assert.match(await p.getByRole('banner').innerText(), /Harbour Kitchen/);
  },
  async 'a transfer number says it is not verified and what that means'() {
    const p = await open('/settings', { as: 'rose' });
    await p.getByLabel('Name', { exact: true }).fill('Rose');
    await p.getByLabel('Phone number', { exact: true }).fill('+44 7911 123456');
    await p.getByRole('button', { name: 'Save changes' }).click();
    await p.locator('#contact_phone[aria-invalid=true]').waitFor();
    assert.equal(await p.getByText('Not verified').count(), 0);
    await p.getByLabel('Phone number', { exact: true }).fill('98765 43210');
    await p.getByRole('button', { name: 'Save changes' }).click();
    await p.getByText('Settings saved').waitFor();
    assert.equal(await p.getByLabel('Phone number', { exact: true }).inputValue(), '+91 98765 43210');
    await p.getByText('Not verified').waitFor();
    assert.match(await p.locator('main').innerText(), /agents take a message/);
  },
  async 'an owner sees what a caller has before deleting it'() {
    const p = await open('/settings', { as: 'rose', width: 390 });
    await p.getByLabel('Caller’s phone number').fill('98123 45678');
    await p.getByRole('button', { name: 'Find' }).tap();
    const box = p.getByRole('dialog');
    await box.getByText('2 calls').waitFor();
    assert.match(await box.innerText(), /can’t be undone/);
    await box.getByRole('button', { name: 'Cancel' }).tap();
    await p.getByRole('button', { name: 'Find' }).tap();
    await box.getByRole('button', { name: 'Delete everything' }).tap();
    await p.getByText('Deleted').first().waitFor();
    await p.getByRole('button', { name: 'Find' }).tap();
    await p.getByText('Nothing is kept about this number.', { exact: true }).waitFor(); // the result itself, not the message that pops up after deleting
  },
  async 'an owner deletes the account with their password'() {
    const p = await open('/settings', { as: 'leaving' });
    await p.getByRole('button', { name: 'Delete account' }).click();
    const box = p.getByRole('dialog');
    assert.match(await box.innerText(), /can’t be undone/);
    await box.getByLabel('Your password').fill('wrong password');
    await box.getByRole('button', { name: 'Delete Goodbye Cafe' }).click();
    await box.getByRole('alert').waitFor();
    await box.getByLabel('Your password').fill(logins.leaving.password);
    await box.getByRole('button', { name: 'Delete Goodbye Cafe' }).click();
    await p.waitForURL('**/sign-in');
    await p.getByText('Your account and everything in it were deleted.').waitFor();
    await signIn(p, logins.leaving);
    await p.getByText('don\'t match').waitFor();
  },
  async 'a demo account explains what is locked, and everything else works'() {
    const p = await open('/settings', { as: 'owner' });
    for (const label of ['Business name', 'Name', 'Phone number']) assert.equal(await p.getByLabel(label, { exact: true }).getAttribute('readonly'), '', label);
    assert.match(await p.locator('main').innerText(), /demo account/i);
    assert.equal(await p.getByRole('button', { name: 'Delete account' }).count(), 0);
    await p.getByRole('button', { name: 'Save changes' }).click();
    await p.getByText('Settings saved').waitFor();
  },
  async 'the admin menu shows where you are and how much is waiting'() {
    for (const width of [1440, 320]) {
      const p = await open('/admin', { as: 'admin', width });
      const menu = p.getByRole('navigation', { name: 'Admin' });
      assert.equal(await menu.locator('[aria-current=page]').innerText(), 'System');
      await menu.getByRole('link', { name: /Businesses.*waiting/ }).click();
      await p.getByRole('heading', { name: 'Businesses', level: 1 }).waitFor();
      assert.match(await menu.locator('[aria-current=page]').innerText(), /Businesses/);
    }
  },
}, 3);
