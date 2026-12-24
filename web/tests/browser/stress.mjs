// Worst-case content at narrow and in-between widths. Reports horizontal overflow and text escaping its box.
import { chromium } from 'playwright-core';
const long = 'Pneumonoultramicroscopicsilicovolcanoconiosis enquiries and appointments desk for the northern region';
const b = await chromium.launch({ channel: 'chrome' });
await Promise.all([320, 768, 1024].map(async (w) => {
  const ctx = await b.newContext({ viewport: { width: w, height: 800 }, reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  await p.goto(`${process.env.BASE ?? 'http://localhost:5180'}/app/settings`);
  // Saving once writes the workspace to storage, where the long values can replace the demo ones.
  await p.getByLabel('Your name').fill('Stress');
  await p.getByRole('button', { name: 'Save settings' }).click();
  await p.waitForFunction(() => localStorage['switchboard-workspace']?.includes('Stress'));
  await p.evaluate((long) => {
    const mod = (s) => { const a = s.agents[0]; a.name = long; a.draft.organisation = long; a.draft.facts[0].value = `${long} `.repeat(5); a.releases[0].note = long; a.draft.boundaries[0].label = long; s.lines[0].label = long; s.handoffs[0].request = `${long} `.repeat(3); s.calls.forEach((c) => { c.topic = long; }); s.settings.name = long; };
    const k = 'switchboard-workspace', w = JSON.parse(localStorage[k]); mod(w.state); localStorage[k] = JSON.stringify(w);
  }, long);
  await p.waitForTimeout(400);
  for (const r of ['app', 'app/agents', 'app/agents/front_desk/setup', 'app/agents/front_desk/try', 'app/agents/front_desk/gate', 'app/agents/front_desk/releases', 'app/agents/new', 'app/numbers', 'app/calls', 'app/calls/call_1029', 'app/handoffs/h1', 'app/tools', 'app/settings', '']) {
    await p.goto(`${process.env.BASE ?? 'http://localhost:5180'}/${r}`);
    await p.locator('h1:visible').first().waitFor();
    await p.waitForTimeout(250);
    if (r === 'app/agents' && !(await p.getByText(long).count())) throw new Error('Long content did not load');
    const o = await p.evaluate(() => { const d = document.documentElement.scrollWidth - innerWidth; if (d <= 0) return null; const e = [...document.querySelectorAll('main *')].filter((x) => x.getBoundingClientRect().right > innerWidth + 1).slice(0, 2).map((x) => x.className?.toString().slice(0, 70)); return `${d}px ${e.join(' | ')}`; });
    if (o) console.log(w, `/${r}`, o);
    if (/app$|agents$|numbers|setup/.test(r)) await p.screenshot({ path: `.review/stress-${w}-${r.replace(/\W/g, '_')}.png` });
  }
  console.log(w, 'done');
}));
await b.close();
