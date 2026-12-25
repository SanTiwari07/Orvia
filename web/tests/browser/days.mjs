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
}, 3);
