// Measures text contrast against the pixels really behind it, including gradients and shapes.
// Usage: node tests/browser/contrast.mjs
import { browser, open, signedIn } from './open.mjs';
const NEED = 4.5;
let low = 0;
const PAGES = [['/'], ['/sign-in'], ['/admin/sign-in'], ['/report'], ...(signedIn ? [['/settings', 'owner'], ['/settings', 'rose'], ['/settings', 'clinic'], ['/admin', 'admin'], ['/admin/businesses', 'admin'], ['/admin/reports', 'admin'], ['/admin/history', 'admin']] : [])];
const queue = PAGES.flatMap(([path, as]) => (path === '/' ? [1440, 1024, 390] : [1440, 390]).map((width) => [path, width, as]));
const measure = async ([path, width, as]) => {
  const p = await open(path, { width, as, reducedMotion: 'reduce', deviceScaleFactor: 1 });
  await p.evaluate(() => { document.querySelectorAll('details').forEach((d) => { d.open = true; }); scrollTo(0, 0); });
  await p.waitForTimeout(300);
  const texts = await p.evaluate(() => {
    const out = [];
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const n = walk.currentNode, e = n.parentElement;
      if (!n.textContent.trim() || e.closest('.sr-only, .not-focus\\:sr-only, script, style, [aria-disabled=true]')) continue;
      const r = document.createRange(); r.selectNodeContents(n);
      const boxes = [...r.getClientRects()].filter((b) => b.width > 2 && b.height > 2).map((b) => [b.x + scrollX, b.y + scrollY, b.width, b.height]);
      if (boxes.length && e.checkVisibility()) out.push({ text: n.textContent.trim().slice(0, 40), color: getComputedStyle(e).color, boxes });
    }
    return out;
  });
  await p.addStyleTag({ content: '* { color: transparent !important; text-decoration-color: transparent !important; } *, *::before, *::after { transition: none !important; }' });
  const shot = (await p.screenshot({ fullPage: true })).toString('base64');
  const results = await p.evaluate(async ({ shot, texts }) => {
    const img = new Image(); img.src = `data:image/png;base64,${shot}`; await img.decode();
    const c = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height });
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
    const one = new OffscreenCanvas(1, 1).getContext('2d');
    const rgb = (color) => { one.clearRect(0, 0, 1, 1); one.fillStyle = color; one.fillRect(0, 0, 1, 1); return one.getImageData(0, 0, 1, 1).data; };
    const lum = ([r, gr, b]) => [r, gr, b].map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
    return texts.map((t) => {
      const ink = lum(rgb(t.color)); const all = [];
      for (const [x, y, w, h] of t.boxes) {
        const d = g.getImageData(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h))).data;
        for (let i = 0; i < d.length; i += 4 * 7) { const bg = lum([d[i], d[i + 1], d[i + 2]]); all.push((Math.max(bg, ink) + 0.05) / (Math.min(bg, ink) + 0.05)); }
      }
      all.sort((a, b) => a - b);
      return { text: t.text, ratio: all[Math.floor(all.length * 0.02)] };
    }).sort((a, b) => a.ratio - b.ratio);
  }, { shot, texts });
  const bad = results.filter((r) => r.ratio < NEED);
  low += bad.length;
  console.log(`${path} ${width}: ${results.length} texts, lowest ${results[0].ratio.toFixed(2)} ("${results[0].text}")`);
  bad.forEach((r) => console.log(`  too low ${r.ratio.toFixed(2)}: ${r.text}`));
  await p.close();
};
await Promise.all([1, 2, 3].map(async () => { while (queue.length) await measure(queue.shift()); }));
await browser.close();
console.log(low ? `${low} below ${NEED}` : `all text is at least ${NEED}:1`);
process.exit(low ? 1 : 0);
