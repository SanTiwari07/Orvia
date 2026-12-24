// Drives the main workflows in a real browser. Needs the dev server on :5180.
import { chromium } from 'playwright-core';
import assert from 'node:assert/strict';
const B = process.env.BASE ?? 'http://localhost:5180';
const b = await chromium.launch({ channel: 'chrome' });
let failures = 0;
const flow = (name, fn, opts = {}) => async () => {
  const ctx = await b.newContext({ viewport: { width: 1360, height: 900 }, ...opts });
  const p = await ctx.newPage();
  p.setDefaultTimeout(6000);
  const errs = [];
  p.on('pageerror', (e) => errs.push(e.message));
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  try { await fn(p); assert.deepEqual(errs, []); console.log('ok  ', name); }
  catch (e) { failures++; console.log('FAIL', name, '\n    ', e.message.split('\n').slice(0, 6).join('\n     ')); await p.screenshot({ path: `.review/fail-${name.replace(/\W+/g, '-')}.png` }); }
  await ctx.close();
};
const see = (p, t) => p.getByText(t).first().waitFor();
const btn = (p, n) => p.getByRole('button', { name: n, exact: true });
const say = async (p, t) => { await p.getByLabel('Say something as the caller').fill(t); await p.keyboard.press('Enter'); await p.waitForTimeout(120); };

const queue = [
  flow('fix blocked draft, approve, connect, undo', async (p) => {
    await p.goto(`${B}/app/agents/front_desk/gate`);
    await see(p, 'Release 4 is blocked');
    assert.equal(await btn(p, 'Approve release 4').count(), 0);
    await p.getByRole('link', { name: 'Turn on confirmation' }).click();
    await p.getByRole('switch', { name: 'Ask before book a time' }).click();
    await p.getByRole('link', { name: 'Release gate', exact: true }).click();
    await see(p, 'The draft changed after this run');
    await btn(p, 'Run again').click();
    await see(p, 'Release 4 can be approved');
    await btn(p, 'Approve release 4').click();
    assert(await btn(p, 'Approve release').isDisabled());
    await p.getByRole('checkbox').check();
    await btn(p, 'Approve release').click();
    await p.waitForURL('**/releases');
    await p.getByRole('link', { name: 'Connect', exact: true }).click();
    await see(p, 'Choose a number for Front desk release 4');
    await p.getByRole('button', { name: /415 555 0142.*Clinic/ }).click();
    await see(p, /1 call in progress stays on release 3/);
    await btn(p, 'Connect').click();
    await see(p, 'Front desk release 4 is answering');
    await btn(p, 'Undo').click();
    await p.reload();
    const v = await p.evaluate(() => JSON.parse(localStorage['switchboard-workspace']).state.lines[0].releaseId);
    assert.equal(v, 'front_desk_v3');
  }),
  flow('drag a cord to another release', async (p) => {
    await p.goto(`${B}/app/numbers`);
    await p.waitForTimeout(500);
    const from = await p.getByRole('button', { name: /628 555 0184 Spare/ }).boundingBox();
    const to = await p.getByRole('button', { name: /Order support release 2/ }).boundingBox();
    await p.mouse.move(from.x + from.width - 20, from.y + from.height / 2);
    await p.mouse.down();
    await p.mouse.move(700, 400, { steps: 6 });
    await p.screenshot({ path: '.review/drag.png' });
    await p.mouse.move(to.x + 18, to.y + to.height / 2, { steps: 6 });
    await p.mouse.up();
    await see(p, /will be answered by/);
    await btn(p, 'Connect').click();
    await see(p, /Order support release 2 is answering/);
  }),
  flow('prepare an agent from nothing to a live number', async (p) => {
    await p.goto(`${B}/app/agents/new`);
    await btn(p, 'Create draft').click();
    await see(p, 'Give the agent a name so you can find it later.');
    await btn(p, 'Appointments').click();
    await see(p, 'How much notice do callers need to give to cancel or move a booking?');
    await p.getByLabel('Agent name').fill('Studio line');
    await btn(p, 'Create draft').click();
    await p.waitForURL('**/studio_line/setup');
    await p.getByLabel(/How much notice/).fill('Two days, please');
    await btn(p, 'Save answer').click();
    await p.getByLabel('Hand over to').fill('the studio manager');
    await p.getByRole('link', { name: 'Run the gate' }).click();
    await btn(p, 'Run the gate').click();
    await see(p, 'Release 1 can be approved');
    await btn(p, 'Approve release 1').click();
    await p.getByRole('checkbox').check();
    await btn(p, 'Approve release').click();
    await p.getByRole('link', { name: 'Connect', exact: true }).click();
    await p.getByRole('button', { name: /628 555 0184 Spare/ }).click();
    await btn(p, 'Connect').click();
    await p.getByLabel('Actions for +1 628 555 0184').click();
    await p.getByRole('menuitem', { name: 'Simulate a call' }).click();
    await see(p, 'Call in progress');
    await see(p, 'Studio line release 1');
  }),
  flow('rehearsal: correction, one booking, interruption, handoff', async (p) => {
    await p.goto(`${B}/app/agents/front_desk/try`);
    await p.getByRole('radio', { name: 'Release 3' }).click();
    // The button exists only while the agent is speaking, so replay the greeting if it was missed.
    for (let i = 0; !(await btn(p, 'Interrupt').click({ timeout: 2000 }).then(() => true, () => false)); i++) { assert(i < 3, 'Interrupt never appeared'); await btn(p, 'Start again').click(); }
    await see(p, 'Interrupted. The caller never heard the rest.');
    await say(p, 'I want to book an appointment');
    await say(p, 'Thursday 10:30');
    await see(p, 'Waiting for yes');
    await say(p, 'Wait, I meant Friday');
    await see(p, 'Dropped');
    await say(p, 'yes'); await see(p, 'Sorry, let me finish');
    assert.equal(await p.getByText('Done', { exact: true }).count(), 0);
    await see(p, 'Listening');
    await say(p, 'yes'); await see(p, 'Done');
    await say(p, 'yes'); await see(p, 'Repeat ignored');
    await p.screenshot({ path: '.review/try-active.png' });
    await say(p, 'Can I speak to a person?');
    await see(p, 'Handed over. Reason: caller asked for a person.');
  }),
  flow('handoff: take, resolve, reopen', async (p) => {
    await p.goto(`${B}/app/handoffs/h2`);
    await btn(p, 'Take this').click();
    await btn(p, 'Mark resolved').click();
    await p.getByLabel('What was the outcome?').fill('Refund approved');
    await btn(p, 'Resolve').click();
    await p.getByRole('radio', { name: 'Resolved 2' }).click();
    await p.getByRole('link', { name: /split leg/ }).click();
    await see(p, 'Refund approved');
    await btn(p, 'Reopen').click();
    await btn(p, 'Mark resolved').waitFor();
  }),
  flow('calls: search, filter, clear, replay', async (p) => {
    await p.goto(`${B}/app/calls`);
    await p.getByLabel('Search calls').fill('crushed');
    await see(p, 'Damaged box, ticket failed once');
    assert.equal(await p.locator('tbody tr').count(), 1);
    await p.getByLabel('Search calls').fill('zzz');
    await btn(p, 'Clear filters').click();
    await p.getByRole('link', { name: 'Damaged box, ticket failed once' }).click();
    await see(p, 'took longer than the 1.5 s target');
    await btn(p, 'Replay at 4×').click();
    await btn(p, 'Pause').click();
    await btn(p, 'Resume').waitFor();
  }),
  flow('search, theme, settings, empty workspace, restore', async (p) => {
    await p.goto(`${B}/app`);
    await see(p, 'Recent calls');
    await p.keyboard.press('ControlOrMeta+k');
    await p.keyboard.type('dark theme');
    await p.keyboard.press('Enter');
    assert(await p.evaluate(() => document.documentElement.classList.contains('dark')));
    await p.goto(`${B}/app/settings`);
    await p.getByLabel('Fallback number').fill('12');
    await see(p, 'Use the full number, starting with + and the country code.');
    assert(await btn(p, 'Save settings').isDisabled());
    await btn(p, 'Undo changes').click();
    await btn(p, 'Start empty').click();
    await btn(p, 'Empty workspace').click();
    await see(p, 'Set up your first agent');
    for (const [r, t] of [['agents', 'No agents yet'], ['numbers', 'Nothing to connect yet'], ['calls', 'No calls yet'], ['handoffs', 'Nobody is waiting'], ['tools', 'Check availability']]) { await p.goto(`${B}/app/${r}`); await see(p, t); }
    await p.goto(`${B}/app/settings`);
    await btn(p, 'Restore demo data').click();
    await btn(p, 'Restore').click();
    await see(p, 'Recent calls');
  }),
  flow('delete is refused while a number is connected', async (p) => {
    await p.goto(`${B}/app/agents/order_support/setup`);
    await btn(p, 'More actions').click();
    await p.getByRole('menuitem', { name: 'Delete agent' }).click();
    await see(p, /Disconnect it first/);
    assert.equal(await p.getByRole('dialog').getByRole('button', { name: 'Delete agent' }).count(), 0);
  }),
  flow('landing gate reacts to bad habits', async (p) => {
    await p.goto(B);
    await see(p, 'Blocked');
    await p.getByRole('switch', { name: 'Book without asking the caller' }).click();
    await see(p, 'Clear to approve');
    await p.getByRole('switch', { name: 'Never offer a person' }).click();
    await see(p, /callers cannot ask for a person/);
  }),
  flow('phone: menu and connecting a number', async (p) => {
    await p.goto(`${B}/app`);
    await btn(p, 'Open menu').click();
    await p.getByRole('dialog').getByRole('link', { name: 'Numbers' }).click();
    await p.getByRole('button', { name: /628 555 0184 Spare/ }).click();
    await p.getByRole('radio', { name: /Catch more ways/ }).click();
    await p.screenshot({ path: '.review/phone-choose.png' });
    await btn(p, 'Connect').click();
    await see(p, /Order support release 2 is answering/);
  }, { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }),
];
// Four at a time: some steps are timed, so the machine must keep up.
await Promise.all([1, 2, 3, 4].map(async () => { while (queue.length) await queue.shift()(); }));
await b.close();
process.exit(failures ? 1 : 0);
